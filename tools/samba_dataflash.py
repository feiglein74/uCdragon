"""DataFlash AT45DB321D über den SAM-BA-Monitor des Boot-ROM lesen/schreiben (Rettungsweg, ohne U-Boot/Linux).

Vorbereitung: J1 abziehen, Board einschalten (ROM findet nichts → SAM-BA), dann J1 wieder stecken.
Verbindung: DEBUG-Buchse (/dev/ttyUSB0, 115200) – der Monitor antwortet auch dort, nicht nur über USB.

Verwendung:
  samba_dataflash.py id
  samba_dataflash.py read   <offset> <länge> <datei>
  samba_dataflash.py verify <offset> <datei>
  samba_dataflash.py write  <offset> <datei>      (seitenweise mit eingebautem Löschen, danach Rücklesen)
  samba_dataflash.py erase  <offset> <länge>      (Seiten löschen → FF)
Offsets wie im Chip (0 = Bootstrap, 0x4200 = Environment, 0x8400 = U-Boot, 0x42000 = Kernel); write/erase nur auf
Seitengrenzen (528 Bytes). Tempo: etwa 3 ms pro Byte (Bootstrap 16896 Bytes ≈ 1 min je Richtung).
"""
import sys, time
import serial

PORT = '/dev/ttyUSB0'
PAGE, NPAGES = 528, 8192
PMC, PIOA, PIOC, SPI = 0xFFFFFC00, 0xFFFFF400, 0xFFFFF800, 0xFFFC8000
CS = 1 << 11                                   # PC11 = Chip-Select des DataFlash (über J1), hier als GPIO geführt


class Samba:
    def __init__(self, port=PORT):
        self.s = serial.Serial(port, 115200, timeout=1.0)
        self.s.reset_input_buffer()
        self.s.write(b'N#'); time.sleep(0.5); self.s.reset_input_buffer()      # Binärmodus (antwortet mit \n\r)
        self.s.write(b'V#'); time.sleep(0.3)
        v = self.s.read(100)
        v = v.lstrip(b'\r\n')
        if not v.startswith(b'v1.'):
            sys.exit(f'Kein SAM-BA-Monitor an {port} (Antwort {v!r}). J1 abziehen, Board einschalten, J1 stecken.')
        self.version = v.decode(errors='replace').strip()

    def W(self, a, v):
        self.s.write(b'W%08X,%08X#' % (a, v))

    def R(self, a):
        self.s.write(b'w%08X,#' % a)
        r = self.s.read(4)
        if len(r) != 4:
            raise IOError('Monitor antwortet nicht')
        return int.from_bytes(r, 'little')


class DataFlash:
    def __init__(self, m):
        self.m = m
        m.W(PMC + 0x10, (1 << 2) | (1 << 4) | (1 << 12))       # Takte PIOA, PIOC, SPI0
        m.W(PIOA + 0x70, 0x7); m.W(PIOA + 0x04, 0x7)           # PA0..2 = MISO/MOSI/SPCK
        m.W(PIOC + 0x30, CS); m.W(PIOC + 0x00, CS); m.W(PIOC + 0x10, CS)   # PC11 High, GPIO, Ausgang
        m.W(SPI + 0x00, 0x80); m.W(SPI + 0x00, 0x01)           # Reset, Enable
        m.W(SPI + 0x04, (0xD << 16) | 0x11)                    # Master, MODFDIS, PCS = NPCS1 (nur für CSR1)
        m.W(SPI + 0x34, 0x00004002)                            # Modus 0, SCBR 0x40
        m.R(SPI + 0x08)

    def xfer(self, out, nread=0):
        m = self.m
        m.W(PIOC + 0x34, CS)                                   # CS Low
        res = []
        for b in list(out) + [0] * nread:
            m.W(SPI + 0x0C, b)
            res.append(m.R(SPI + 0x08) & 0xFF)                 # serielle Laufzeit >> SPI-Byte, daher kein Warten nötig
        m.W(PIOC + 0x30, CS)                                   # CS High
        return bytes(res[len(out):])

    def status(self):
        return self.xfer([0xD7], 1)[0]

    def jedec(self):
        return self.xfer([0x9F], 4)

    def wait_ready(self, timeout=2.0):
        end = time.time() + timeout
        while time.time() < end:
            if self.status() & 0x80:
                return
        raise IOError('DataFlash wird nicht fertig (Status %02X)' % self.status())

    @staticmethod
    def addr(page, byte=0):
        a = (page << 10) | byte
        return [(a >> 16) & 0xFF, (a >> 8) & 0xFF, a & 0xFF]

    def read(self, offset, length, progress=True):
        out = b''
        while len(out) < length:
            off = offset + len(out)
            page, byte = divmod(off, PAGE)
            n = min(PAGE - byte, length - len(out))
            out += self.xfer([0x03] + self.addr(page, byte), n)           # seitenweise: kurze Transfers, klarer Fortschritt
            if progress:
                print(f'\r  gelesen {len(out)}/{length}', end='', flush=True)
        if progress:
            print()
        return out

    def write_page(self, page, data):
        assert len(data) == PAGE
        self.xfer([0x82] + self.addr(page) + list(data))                  # Puffer 1 → Seite, mit eingebautem Löschen
        self.wait_ready()

    def erase_page(self, page):
        self.xfer([0x81] + self.addr(page))
        self.wait_ready()


def check_chip(df):
    j, st = df.jedec(), df.status()
    print(f'JEDEC {j.hex(" ")}  Status {st:02X}')
    if j[:2] != b'\x1f\x27' or (st & 0x3C) != 0x34:
        sys.exit('Kein AT45DB321D erkannt – J1 gesteckt? (FF = Chip nicht angewählt)')
    if st & 0x01:
        sys.exit('Chip steht auf 512-Byte-Seiten – dieses Skript rechnet mit 528')
    if st & 0x02:
        sys.exit('Sektorschutz aktiv – Abbruch')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    op, a = sys.argv[1], sys.argv[2:]
    num = lambda x: int(x, 0)
    m = Samba(); print('SAM-BA', m.version)
    df = DataFlash(m); check_chip(df)
    if op == 'id':
        return
    offset = num(a[0])
    if op == 'read':
        open(a[2], 'wb').write(df.read(offset, num(a[1]))); print('gespeichert:', a[2])
    elif op == 'verify':
        want = open(a[1], 'rb').read(); got = df.read(offset, len(want))
        bad = [i for i in range(len(want)) if want[i] != got[i]]
        print('IDENTISCH' if not bad else f'ABWEICHUNG: {len(bad)} Bytes, erste bei +{bad[0]:#x}')
        sys.exit(1 if bad else 0)
    elif op in ('write', 'erase'):
        if offset % PAGE:
            sys.exit('Offset muss auf einer Seitengrenze liegen (Vielfaches von 528)')
        if op == 'write':
            data = open(a[1], 'rb').read()
            data += b'\xff' * (-len(data) % PAGE)
        else:
            data = b'\xff' * (num(a[1]) + (-num(a[1]) % PAGE))
        first, n = offset // PAGE, len(data) // PAGE
        if first + n > NPAGES:
            sys.exit('Bereich reicht über das Chipende hinaus')
        print(f'{op}: Seiten {first}..{first + n - 1} ({len(data)} Bytes ab {offset:#x})')
        for i in range(n):
            chunk = data[i * PAGE:(i + 1) * PAGE]
            for attempt in range(3):
                if op == 'write':
                    df.write_page(first + i, chunk)
                else:
                    df.erase_page(first + i)
                if df.read((first + i) * PAGE, PAGE, progress=False) == chunk:
                    break
                print(f'\n  Seite {first + i}: Rücklesen falsch, Versuch {attempt + 2}')
            else:
                sys.exit(f'\nSeite {first + i} lässt sich nicht korrekt schreiben – ABBRUCH')
            print(f'\r  Seite {i + 1}/{n} ok', end='', flush=True)
        print('\nfertig, jede Seite zurückgelesen')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
