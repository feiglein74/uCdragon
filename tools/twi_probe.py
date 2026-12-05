"""I2C-Bus (TWI) über SAM-BA scannen und ggf. erste Bytes eines EEPROMs lesen (nur lesend)."""
import serial, time

s = serial.Serial('/dev/ttyACM0', 115200, timeout=0.5)
s.write(b"N#"); time.sleep(0.1); s.reset_input_buffer()

def W(a, v): s.write(("W%08X,%08X#" % (a, v)).encode())
def R(a):
    s.write(("w%08X,#" % a).encode()); return int.from_bytes(s.read(4), 'little')

PMC, PIOA, TWI = 0xFFFFFC00, 0xFFFFF400, 0xFFFAC000
W(PMC + 0x10, (1 << 2) | (1 << 11))            # Takt PIOA, TWI
pins = (1 << 23) | (1 << 24)                   # PA23 TWD, PA24 TWCK (Periph A)
W(PIOA + 0x50, pins)                           # Open-Drain
W(PIOA + 0x70, pins); W(PIOA + 0x04, pins)
W(TWI + 0x00, 0x80)                            # SWRST
W(TWI + 0x00, 0x24)                            # MSDIS, MSEN -> Master
W(TWI + 0x10, (0 << 16) | (0xFF << 8) | 0xFF)  # langsamer Takt

def probe(addr, nbytes=0, iaddr=0, iasize=1):
    """Lesezugriff; liefert Bytes oder None bei NACK."""
    W(TWI + 0x04, (addr << 16) | (1 << 12) | (iasize << 8))  # MREAD, IADRSZ
    W(TWI + 0x0C, iaddr)
    n = max(nbytes, 1)
    out = []
    W(TWI + 0x00, 0x03 if n == 1 else 0x01)    # START (+STOP bei 1 Byte)
    for i in range(n):
        for _ in range(100):
            sr = R(TWI + 0x20)
            if sr & (1 << 8):                  # NACK
                return None
            if sr & (1 << 1): break            # RXRDY
        else:
            return None
        if i == n - 2: W(TWI + 0x00, 0x02)     # STOP vor letztem Byte
        out.append(R(TWI + 0x30) & 0xFF)
    for _ in range(100):
        if R(TWI + 0x20) & 1: break            # TXCOMP
    return out

found = [a for a in range(0x08, 0x78) if probe(a) is not None]
print("I2C-Geräte:", " ".join("0x%02X" % a for a in found) or "keine")
for a in found:
    if 0x50 <= a <= 0x57:
        for ias in (1, 2):
            d = probe(a, 32, 0, ias)
            print(f"  0x{a:02X} ab 0 (Adresse {ias} Byte):",
                  " ".join("%02X" % x for x in d) if d else "-")
