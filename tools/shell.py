"""Befehle auf der seriellen Linux-Konsole des Boards ausführen (loggt sich bei Bedarf als root ein).

Verwendung: shell.py "<befehl>" ["<befehl>" ...]
"""
import serial, sys, time

s = serial.Serial('/dev/ttyUSB0', 115200, timeout=0.2)
MARK = '__FERTIG__'


def read_for(sec):
    buf, end = b'', time.time() + sec
    while time.time() < end:
        buf += s.read(4096)
    return buf.decode(errors='replace').replace('\r', '')


def ensure_shell():
    s.reset_input_buffer(); s.write(b'\r')
    out = read_for(1.5)
    if 'login:' in out:
        s.write(b'root\r'); read_for(1.5)
        s.write(b'root\r'); read_for(3)
        s.write(b'\r'); out = read_for(1)
    if '# ' not in out:
        sys.exit(f"Keine Shell gefunden. Letzte Ausgabe: {out[-200:]!r}")


def run(cmd, timeout=60):
    s.reset_input_buffer()
    s.write(f"{cmd}; echo {MARK}\r".encode())
    buf, end = '', time.time() + timeout
    while time.time() < end:
        buf += s.read(4096).decode(errors='replace')
        if buf.count(MARK) >= 2:          # Echo + echte Ausgabe
            break
    text = buf.replace('\r', '')
    body = text.split('\n', 1)[1] if '\n' in text else text
    return body.rsplit(MARK, 1)[0].rstrip()


ensure_shell()
for c in sys.argv[1:]:
    print(f"# {c}")
    print(run(c))
