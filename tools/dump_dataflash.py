"""DataFlash per U-Boot in RAM kopieren und über 'md.l' seriell auslesen, CRC32-geprüft.

Voraussetzung: U-Boot-Prompt ist aktiv (tools/uboot.py stop).
Verwendung: dump_dataflash.py <ausgabe.bin> [start_hex] [länge_hex]
"""
import sys, time, zlib, re, struct
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from uboot import open_port, run, find_prompt

out = sys.argv[1]
SRC = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0xD0000000
LEN = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x420000
RAM = 0x21000000
CHUNK = 0x1000                      # Bytes je md-Aufruf

s = open_port()
P = find_prompt(s)
print("Kopiere Flash → RAM ...", flush=True)
run(s, f"cp.b {SRC:X} {RAM:X} {LEN:X}", P, timeout=120)
crc_line = run(s, f"crc32 {RAM:X} {LEN:X}", P, timeout=60)
m = re.search(r'==>\s*([0-9a-fA-F]{8})', crc_line)
board_crc = int(m.group(1), 16)
print(f"CRC32 auf dem Board: {board_crc:08x}", flush=True)

line_re = re.compile(r'^([0-9a-f]{8}):((?: [0-9a-f]{8}){1,4})', re.M)
import os
part = out + '.part'
data = bytearray(open(part, 'rb').read()) if os.path.exists(part) else bytearray()
data = data[:len(data) - len(data) % CHUNK]
if data: print(f"Setze fort ab {len(data):#x}", flush=True)
pf = open(part, 'wb'); pf.write(data); pf.flush()
t0 = time.time(); start = len(data)
for off in range(start, LEN, CHUNK):
    n = min(CHUNK, LEN - off)
    for attempt in range(5):
        txt = run(s, f"md.l {RAM + off:X} {n // 4:X}", P, timeout=60)
        block = bytearray()
        exp = RAM + off
        ok = True
        for a, words in line_re.findall(txt):
            if int(a, 16) != exp: ok = False; break
            for w in words.split():
                block += struct.pack('<I', int(w, 16))
            exp += 16
        if ok and len(block) == n:
            data += block; pf.write(block); pf.flush(); break
        print(f"  Wiederhole @ {off:#x} (Versuch {attempt + 1})", flush=True)
    else:
        sys.exit(f"Abbruch bei Offset {off:#x}")
    if (off // CHUNK) % 32 == 0:
        el = time.time() - t0; done = off + n
        print(f"  {done / LEN * 100:5.1f} %  ({done // 1024} KiB, Rest ca. {el / max(done - start, 1) * (LEN - done) / 60:.1f} min)", flush=True)

pf.close(); open(out, 'wb').write(data); os.remove(part)
crc = zlib.crc32(data) & 0xFFFFFFFF
print(f"Lokale CRC32: {crc:08x} → {'OK, Sicherung fehlerfrei' if crc == board_crc else 'FEHLER'}")
