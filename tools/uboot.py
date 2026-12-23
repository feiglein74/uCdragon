"""U-Boot über die serielle Konsole steuern.

Verwendung:
  uboot.py stop [logdatei]          – auf Countdown warten (Board einschalten!), Autoboot anhalten
  uboot.py run "<befehl>" [...]     – Befehl(e) am U-Boot-Prompt ausführen, Ausgabe zeigen
"""
import serial, sys, time

PORT, BAUD, PROMPT = '/dev/ttyUSB0', 115200, b'U-Boot> '


def open_port(baud=BAUD):
    return serial.Serial(PORT, baud, timeout=0.2)


def read_until(s, marker, timeout, sink=None, at_end=None):
    """Lesen bis marker. Prompts (beginnen mit \\n) müssen am Ende stehen, sonstiger Text irgendwo."""
    if at_end is None: at_end = marker.startswith(b'\n')
    buf, end = b'', time.time() + timeout
    while time.time() < end:
        d = s.read(4096)
        if d:
            buf += d
            if sink: sink.write(d); sink.flush()
            if at_end:
                if buf.endswith(marker) or buf.endswith(b'\r' + marker.lstrip(b'\n')):
                    return buf                # nur echtes Prompt-Ende (nach \n oder \r)
            elif marker in buf[-len(marker) - len(d):]:
                return buf
    raise TimeoutError(f"{marker!r} nicht gesehen. Letzte Ausgabe: {buf[-300:]!r}")


WDT_OFF = 'mw.l 0xFFFFFD44 0x00008000'     # WDT_MR = WDDIS; nur einmal je Reset schreibbar
WDT_KICK = 'mw.l 0xFFFFFD40 0xA5000001'


def wdt_off(s, prompt):
    """Hardware-Watchdog für diesen Start abschalten (sonst Reset nach 16 s am Prompt).
    Der Bootstrap lässt ihn seit 2026-12-23 laufen; Linux meldet danach „watchdog is disabled“."""
    run(s, WDT_OFF, prompt)


def find_prompt(s):
    """Prompt-Text ermitteln (z. B. 'U-Boot> ' oder 'uCdragon> ')."""
    s.reset_input_buffer(); s.write(b'\r')
    time.sleep(0.5)
    out = s.read(4096).replace(b'\r', b'').split(b'\n')
    return out[-1] if out and out[-1] else PROMPT


def run(s, cmd, prompt, timeout=30, sink=None):
    s.reset_input_buffer()
    s.write(cmd.encode() + b'\r')
    out = read_until(s, b'\n' + prompt, timeout, sink)
    text = out.decode(errors='replace').replace('\r', '')
    lines = text.split('\n')
    return '\n'.join(lines[1:-1])          # Echo und Prompt entfernen


if __name__ == '__main__':
    s = open_port()
    if sys.argv[1] == 'stop':
        log = open(sys.argv[2], 'ab') if len(sys.argv) > 2 else None
        read_until(s, b'Hit any key', 300, log)
        s.write(b' ')
        time.sleep(1)
        p = find_prompt(s); wdt_off(s, p)
        print("Autoboot angehalten, Watchdog für diesen Start aus. Prompt:", p)
    elif sys.argv[1] == 'run':
        prompt = find_prompt(s)
        for c in sys.argv[2:]:
            print(f"=== {c}")
            print(run(s, c, prompt))
