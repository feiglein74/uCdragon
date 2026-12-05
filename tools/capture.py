"""Serielle Konsole mitschneiden: capture.py <port> <baud> <sekunden> <logdatei> [enter]"""
import serial, sys, time
port, baud, dur, log = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
s = serial.Serial(port, baud, timeout=0.2)
end = time.time() + dur
with open(log, 'wb') as f:
    while time.time() < end:
        d = s.read(4096)
        if d: f.write(d); f.flush()
    if len(sys.argv) > 5:          # am Ende Enter senden, Prompt abholen
        s.write(b"\r"); time.sleep(2); f.write(s.read(4096))
