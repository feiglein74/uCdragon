"""Kernel per TFTP laden und mit Root-FS auf USB-Stick starten (nur RAM, nichts wird geflasht).

Voraussetzung: U-Boot-Prompt aktiv, TFTP-Server läuft.
Verwendung: netboot.py <logdatei> [sekunden_mitschnitt] [kernel_datei] [--wait]
  --wait: erst auf den U-Boot-Countdown warten (Board danach einschalten)
  --root=<gerät>: Root-Dateisystem (Standard /dev/sda1, SD-Karte: /dev/mmcblk0p1)
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uboot import open_port, run, read_until, PROMPT

log = sys.argv[1]
args = [a for a in sys.argv[1:] if not a.startswith('--')]
dur = float(args[1]) if len(args) > 1 else 150
kernel = args[2] if len(args) > 2 else 'uImage-dtb'
root = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--root=')), '/dev/sda1')
s = open_port()
if '--wait' in sys.argv:
    print("Warte auf U-Boot-Countdown ...", flush=True)
    read_until(s, b'Hit any key', 600); s.write(b' '); time.sleep(1)
s.write(b'\x03\r'); time.sleep(1); s.reset_input_buffer()

cmds = [
    "mw.l 0xFFFFFD44 0x00008000",       # Watchdog für diesen Start aus (sonst Reset nach 16 s)
    "setenv autoload no",
    "dhcp",
    "setenv serverip 10.10.1.178",
    f"tftpboot 22000000 {kernel}",
    f"setenv bootargs console=ttyS0,115200 root={root} rootwait rw",
]
for c in cmds:
    print("===", c, flush=True)
    out = run(s, c, PROMPT, timeout=120)
    print(out, flush=True)
    # Ohne erfolgreichen Download nicht booten – sonst startet U-Boot, was noch im RAM liegt
    if c.startswith("tftpboot") and "Bytes transferred" not in out:
        sys.exit("TFTP fehlgeschlagen – Abbruch ohne bootm (Netzwerk/Link prüfen)")

s.write(b"bootm 22000000\r")
with open(log, 'wb') as f:
    end = time.time() + dur
    while time.time() < end:
        d = s.read(4096)
        if d:
            f.write(d); f.flush()
print("Mitschnitt beendet:", log)
