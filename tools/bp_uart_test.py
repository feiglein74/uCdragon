"""Bus Pirate (UART 115200 8N1, über Dual-RS232-Plank COM2/DCE) <-> Board-ttyS<n> in beide Richtungen testen.
Verwendung: bp_uart_test.py [ttyS2]
"""
import subprocess, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from bplib import BP
tty = sys.argv[1] if len(sys.argv) > 1 else 'ttyS2'
def board(cmd):
    return subprocess.run(['tools/bssh', cmd], capture_output=True, text=True, timeout=15).stdout
bp = BP(); print('Versorgung:', bp.uart_115200())
board(f'stty -F /dev/{tty} 115200 raw -echo -crtscts clocal; (cat /dev/{tty} > /tmp/rx_bp & echo $! > /tmp/rx_bp.pid)')
bp.cmd('{', 1.5)
board(f'echo HALLO_VOM_DRAGON > /dev/{tty}')
seen = bp.collect(2.5)
bp.cmd('}', 1.5)
bp.cmd('[ "HALLO_VOM_BUSPIRATE" 0x0d 0x0a ]', 2.5)
got = board('sleep 1; kill $(cat /tmp/rx_bp.pid); cat /tmp/rx_bp')
print('Dragon -> Bus Pirate:', 'OK' if "'H' 0x48" in seen else 'nichts', '|', ' '.join(seen.split())[-200:])
print('Bus Pirate -> Dragon:', 'OK' if 'HALLO_VOM_BUSPIRATE' in got else 'nichts', '|', repr(got))
