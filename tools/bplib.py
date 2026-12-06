"""Hilfsfunktionen für den Bus Pirate 6 (Terminal auf /dev/ttyACM0).
Wichtig: Die erste Eingabe nach dem Öffnen des Ports bleibt oft unbeantwortet -> sync() sendet Enter, bis ein Prompt kommt.
"""
import re, serial, time

class BP:
    def __init__(self, port='/dev/ttyACM0'):
        self.s = serial.Serial(port, 115200, timeout=0.3)

    def collect(self, sec):
        buf, end = b'', time.time() + sec
        while time.time() < end:
            d = self.s.read(8000); buf += d
            if not d: time.sleep(0.05)
        return re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]', '', buf.decode(errors='replace')).replace('\r', '')

    def sync(self, tries=6):
        """Enter senden, bis ein Prompt ('XYZ>') erscheint; gibt den Modusnamen zurück."""
        for _ in range(tries):
            self.s.write(b'\r')
            m = re.findall(r'(\w+)> *$', self.collect(1.0).rstrip('\x03').rstrip())
            if m: return m[-1]
        raise RuntimeError('Bus Pirate antwortet nicht (kein Prompt)')

    def cmd(self, line, wait=2.0):
        self.s.write(line.encode() + b'\r')
        return self.collect(wait)

    def uart_115200(self):
        """UART 115200 8N1 ohne Flusskontrolle + 3,3-V-Versorgung (100 mA) sicherstellen."""
        if self.sync() != 'UART':
            out = self.cmd('m'); out = self.cmd('3')
            if 'previous settings' in out and '115200' in out and 'flow control: None' in out:
                self.cmd('y')
            else:
                for a in ('n', '115200', '8', '1', '1', '1', '1'):
                    self.cmd(a, 1.5)
        out = self.cmd('W 3.3 100', 3)
        return [l.strip() for l in out.split('\n') if 'Vreg' in l]
