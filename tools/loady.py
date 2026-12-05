"""Datei per YMODEM (U-Boot 'loady') in den RAM laden und per crc32 prüfen.

Voraussetzung: U-Boot-Prompt aktiv. Benötigt 'sb' (lrzsz).
Verwendung: loady.py <datei> <ram_adresse_hex>
"""
import os, subprocess, sys, time, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uboot import open_port, run, read_until, PORT, PROMPT

path, addr = sys.argv[1], int(sys.argv[2], 16)
size = os.path.getsize(path)
local_crc = zlib.crc32(open(path, 'rb').read()) & 0xFFFFFFFF

s = open_port()
s.reset_input_buffer()
s.write(f"loady {addr:X}\r".encode())
read_until(s, b'C', 10)                       # U-Boot wartet auf YMODEM
s.close()

t0 = time.time()
with open(PORT, 'r+b', buffering=0) as tty:
    subprocess.run(['stty', '-F', PORT, '115200', 'raw', '-echo'], check=True)
    r = subprocess.run(['sb', '--ymodem', '-k', path], stdin=tty, stdout=tty)
print(f"sb Rückgabewert {r.returncode}, {size} Bytes in {time.time() - t0:.1f} s")

s = open_port()
time.sleep(0.5)
tail = s.read(4096).decode(errors='replace')
print(tail.strip())
s.write(b'\r'); read_until(s, b'\n' + PROMPT, 5)
out = run(s, f"crc32 {addr:X} {size:X}", PROMPT)
print(out)
board_crc = int(out.split('==>')[1].strip()[:8], 16)
print(f"Lokal {local_crc:08x} / Board {board_crc:08x} → {'OK' if local_crc == board_crc else 'FEHLER'}")
sys.exit(0 if local_crc == board_crc else 1)
