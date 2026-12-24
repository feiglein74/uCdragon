"""Board über nSRST zurücksetzen: Bus Pirate 6, IO3 an Multi-ICE Pin 15 (Belegung des CMSIS-DAP-Modus), GND an GND.
Prüft erst den Ruhepegel (muss High sein), zieht dann ~0,3 s auf Low und lässt wieder los (Eingang, HiZ-Modus).
Steht der Bus Pirate im CMSIS-DAP-Binärmodus (OpenOCD), beendet das Skript diesen Modus – OpenOCD vorher schließen.
Verwendung: bp_reset.py [--messen]   (--messen: nur Pegel anzeigen, kein Reset)
"""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bplib import BP

PIN = 3
def open_bp(timeout=10):
    """Port öffnen; nach dem Verlassen eines Binärmodus meldet sich der Bus Pirate am USB neu an -> kurz warten."""
    end = time.time() + timeout
    while True:
        try: return BP()
        except Exception:
            if time.time() > end: raise
            time.sleep(0.5)

bp = open_bp()
try: bp.sync()                                # beendet auch den CMSIS-DAP-Binärmodus (jede Taste beendet ihn)
except Exception: pass
bp.s.close(); time.sleep(2.5)                 # falls der Bus Pirate sich dabei neu anmeldet: abwarten
bp = open_bp()
bp.sync()
volts = [l for l in bp.cmd('v', 2.5).split('\n') if 'V' in l and 'GND' in l][-1].split('\t')
v = float(volts[PIN + 1].rstrip('V'))
print(f'IO{PIN} (nSRST) Ruhepegel: {v:.1f} V')
if v < 2.5:
    sys.exit('nSRST liegt nicht auf High – Leitung nicht angeschlossen oder Board aus. Kein Reset ausgelöst.')
if '--messen' in sys.argv:
    sys.exit(0)
if bp.sync() != 'DIO':
    bp.cmd('m'); bp.cmd('9', 3)
assert bp.sync() == 'DIO', 'DIO-Modus nicht erreicht'
bp.cmd(f'a {PIN}', 0.3)                       # Low
out = bp.cmd(f'@ {PIN}', 0.5)                 # loslassen (Eingang) und lesen
m = re.findall(rf'IO{PIN} set to INPUT: (\d)', out)
bp.cmd('m'); bp.cmd('1', 3)                   # zurück nach HiZ, damit kein Pin getrieben bleibt
print('Reset-Puls gesendet, nSRST danach:', 'High' if m and m[-1] == '1' else f'? ({out.strip()[-40:]!r})')
