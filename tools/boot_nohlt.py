"""uCdragon einmalig mit 'nohlt' booten (kein saveenv). Nutzt tools/uboot.py aus dem uCdragon-Projekt."""
import sys, time
sys.path.insert(0, '/home/feig/uCdragon/tools')
import uboot

s = uboot.open_port()
log = open('/tmp/boot_nohlt.log', 'ab')

# 1. Linux-Shell: reboot
s.write(b'\r'); time.sleep(1.5); out = s.read(65536)
if b'login:' in out:                      # noch nicht angemeldet
    s.write(b'root\r'); time.sleep(1.5); s.write(b'root\r'); time.sleep(3); s.read(65536)
s.write(b'reboot\r')
print('reboot gesendet, warte auf U-Boot-Countdown ...', flush=True)

# 2. Countdown abfangen
uboot.read_until(s, b'Hit any key', 120, log)
s.write(b' '); time.sleep(1)
prompt = uboot.find_prompt(s)
print('U-Boot-Prompt:', prompt, flush=True)
uboot.wdt_off(s, prompt)

# 3. bootargs nur im RAM ergänzen
old = uboot.run(s, 'printenv bootargs', prompt).strip()
print('alt:', old, flush=True)
args = old.split('=', 1)[1]
if 'nohlt' not in args:
    args += ' nohlt'
uboot.run(s, f'setenv bootargs {args}', prompt)
print('neu:', uboot.run(s, 'printenv bootargs', prompt).strip(), flush=True)

# 4. booten, auf Login warten, einloggen
s.reset_input_buffer(); s.write(b'boot\r')
uboot.read_until(s, b'login:', 180, log)
s.write(b'root\r'); time.sleep(1.5); s.write(b'root\r'); time.sleep(3); s.read(65536)
s.write(b'cat /proc/cmdline; sleep 3; top -b -n1 | sed -n 2p\r'); time.sleep(6)
print(s.read(65536).decode(errors='replace').replace('\r', ''), flush=True)
