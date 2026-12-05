import serial, sys, time
s = serial.Serial('/dev/ttyACM0', 115200, timeout=0.5)
def cmd(c, n=200):
    s.reset_input_buffer()
    s.write(c.encode()); time.sleep(0.15)
    return s.read(n)
print("N#   ->", cmd("N#"))
print("V#   ->", cmd("V#"))
def rd(addr):
    r = cmd("w%08X,#" % addr, 4)
    return int.from_bytes(r, 'little') if len(r) == 4 else r
for name, a in [("DBGU_CIDR", 0xFFFFF240), ("DBGU_EXID", 0xFFFFF244),
                ("PMC_MCKR", 0xFFFFFC30), ("CKGR_PLLAR", 0xFFFFFC28),
                ("SDRAMC_CR", 0xFFFFEA08), ("MATRIX_EBI_CSA", 0xFFFFEF1C)]:
    v = rd(a); print(f"{name:15s} @0x{a:08X} = " + (f"0x{v:08X}" if isinstance(v,int) else repr(v)))
