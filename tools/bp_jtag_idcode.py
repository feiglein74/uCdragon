"""IDCODE per JTAG mit dem Bus Pirate 6 im DIO-Modus von Hand auslesen (Bit-Banging über Terminal-Befehle).
Verkabelung (Multi-ICE): IO0=TDI(5) IO1=TMS(7) IO2=TCK(9) IO3=TDO(13) IO4=nTRST(3), VOUT=VTref(1), GND.
Erwartet für AT91SAM9G20 (ARM926EJ-S): 0x0792603F
"""
import re, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from bplib import BP
TDI, TMS, TCK, TDO, TRST = 0, 1, 2, 3, 4
bp = BP()
if bp.sync() != 'DIO':
    bp.cmd('m'); bp.cmd('9', 3)
assert bp.sync() == 'DIO', 'DIO-Modus nicht erreicht'

def setp(pin, v): bp.cmd(('A' if v else 'a') + f' {pin}', 0.35)
def getp(pin):
    m = re.findall(rf'IO{pin} set to INPUT: (\d)', bp.cmd(f'@ {pin}', 0.35))
    return int(m[-1]) if m else None
tms_state = [None]
def clock(tms):
    if tms_state[0] != tms: setp(TMS, tms); tms_state[0] = tms
    setp(TCK, 1); setp(TCK, 0)

setp(TCK, 0); setp(TRST, 1); setp(TDI, 1)
for _ in range(6): clock(1)            # Test-Logic-Reset (IDCODE ist danach geladen)
for t in (0, 1, 0, 0): clock(t)        # Run-Test/Idle -> Select-DR -> Capture-DR -> Shift-DR
bits = []
for i in range(32):
    bits.append(getp(TDO))
    clock(1 if i == 31 else 0)         # beim letzten Bit nach Exit1-DR
clock(1); clock(0)                     # Update-DR -> Run-Test/Idle
print('TDO-Bits (LSB zuerst):', ''.join(str(b) for b in bits))
if None in bits:
    sys.exit('TDO konnte nicht gelesen werden')
idc = sum(b << i for i, b in enumerate(bits))
print(f'IDCODE = 0x{idc:08X}  (Version {idc >> 28:X}, Teil 0x{(idc >> 12) & 0xFFFF:04X}, Hersteller 0x{(idc >> 1) & 0x7FF:03X})')
print('-> ARM926EJ-S erkannt' if idc == 0x0792603F else '-> NICHT der erwartete Wert 0x0792603F')
