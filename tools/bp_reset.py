"""Board über nSRST zurücksetzen: Bus Pirate 6, IO3 an Multi-ICE Pin 15 (Belegung des CMSIS-DAP-Modus), GND an GND.
Prüft erst den Ruhepegel (muss High sein), zieht dann ~0,3 s auf Low und lässt wieder los (Eingang, HiZ-Modus).
Verwendung: bp_reset.py [--messen]   (--messen: nur Pegel anzeigen, kein Reset)
"""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bplib import BP

PIN = 3
bp = BP()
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
