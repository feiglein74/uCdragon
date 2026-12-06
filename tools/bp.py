"""Bus Pirate 6 Terminal (ttyACM0): Zeilen senden und Antwort ausgeben (ANSI-Codes entfernt).
Verwendung: bp.py "<eingabe>" ["<eingabe>" ...]   (jede Eingabe wird mit Enter abgeschickt)
BP_NOENTER=1: vorher kein leeres Enter senden (wenn ein Menü offen ist); BP_WAIT=<s> Wartezeit je Eingabe
"""
import os, re, serial, sys, time
s = serial.Serial('/dev/ttyACM0', 115200, timeout=0.3)
WAIT = float(os.environ.get('BP_WAIT', '2.5'))

def collect(sec):
    buf, end = b'', time.time() + sec
    while time.time() < end:
        d = s.read(8000)
        if d:
            buf += d
        else:
            time.sleep(0.1)
    t = buf.decode(errors='replace')
    t = re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]', '', t).replace('\r', '')
    return re.sub(r'\n{3,}', '\n\n', t)

if not os.environ.get('BP_NOENTER'):
    s.write(b'\r'); collect(1.0)
for c in sys.argv[1:]:
    s.write(c.encode() + b'\r')
    print(collect(WAIT))
