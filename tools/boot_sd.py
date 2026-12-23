"""Board einmalig mit Root auf der SD-Karte starten (Rettungssystem; nichts wird gespeichert).

Startet das laufende Linux neu (oder wartet auf das Einschalten), hält U-Boot an, setzt bootargs nur im RAM
und startet mit dem normalen bootcmd. Verwendung: boot_sd.py [logdatei]
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uboot

BOOTARGS = 'console=ttyS0,115200 root=/dev/mmcblk0p1 rootwait rw'
s = uboot.open_port()
log = open(sys.argv[1], 'ab') if len(sys.argv) > 1 else None
s.write(b'\r'); time.sleep(1.5); out = s.read(65536)
if b'login:' in out:
    s.write(b'root\r'); time.sleep(1.5); s.write(b'root\r'); time.sleep(3); s.read(65536)
    s.write(b'\r'); time.sleep(1); out = s.read(65536)
if out.rstrip().endswith(b'#'):
    s.write(b'reboot\r')
print('warte auf U-Boot-Countdown (ggf. Board einschalten) ...', flush=True)
uboot.read_until(s, b'Hit any key', 300, log)
s.write(b' '); time.sleep(1)
prompt = uboot.find_prompt(s)
uboot.wdt_off(s, prompt)        # Rettungssystem läuft ohne Watchdog
uboot.run(s, f'setenv bootargs {BOOTARGS}', prompt)
for c in sys.argv[2:]:                       # optionale U-Boot-Befehle vor dem Start
    print('===', c); print(uboot.run(s, c, prompt, timeout=120), flush=True)
s.reset_input_buffer(); s.write(b'boot\r')
buf = uboot.read_until(s, b'login:', 180, log)
print([l for l in buf.decode(errors='replace').replace('\r', '').split('\n') if 'VFS' in l or 'Verifying' in l])
