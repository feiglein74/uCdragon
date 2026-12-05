import serial, sys, time
s = serial.Serial('/dev/ttyACM0', 115200, timeout=0.5)
def cmd(c, n=0):
    s.write(c.encode())
    return s.read(n) if n else None
cmd("N#"); time.sleep(0.1); s.reset_input_buffer()
def W(a, v): cmd("W%08X,%08X#" % (a, v))
def R(a):
    r = cmd("w%08X,#" % a, 4); return int.from_bytes(r, 'little')
PMC, PIOA, PIOC, SPI = 0xFFFFFC00, 0xFFFFF400, 0xFFFFF800, 0xFFFC8000
cs = int(sys.argv[1]) if len(sys.argv) > 1 else 0
W(PMC+0x10, (1<<2)|(1<<4)|(1<<12))          # clocks PIOA, PIOC, SPI0
W(PIOA+0x70, 0x7); W(PIOA+0x04, 0x7)        # PA0..2 = MISO/MOSI/SPCK (periph A)
if cs == 0: W(PIOA+0x70, 0x8); W(PIOA+0x04, 0x8)      # PA3 NPCS0 periph A
else:       W(PIOC+0x74, 1<<11); W(PIOC+0x04, 1<<11)  # PC11 NPCS1 periph B
W(SPI+0x00, 0x80); W(SPI+0x00, 0x01)        # reset, enable
pcs = 0xE if cs == 0 else 0xD
W(SPI+0x04, (pcs<<16) | 0x11)               # master, MODFDIS
W(SPI+0x30+4*cs, 0x0000400A)                # NCPHA, CSAAT, SCBR=0x40 (slow)
def xfer(bs, nread):
    out = []
    for b in list(bs) + [0]*nread:
        W(SPI+0x0C, b)
        for _ in range(50):
            if R(SPI+0x10) & 1: break
        out.append(R(SPI+0x08) & 0xFF)
    W(SPI+0x00, 1<<24)                      # LASTXFER -> CS high
    return out[len(bs):]
print(f"CS{cs} JEDEC ID (0x9F):", " ".join("%02X" % x for x in xfer([0x9F], 4)))
print(f"CS{cs} Status   (0xD7):", " ".join("%02X" % x for x in xfer([0xD7], 1)))
d = xfer([0x03, 0, 0, 0], 64)
print(f"CS{cs} Daten ab 0 :")
for i in range(0, 64, 16): print("   ", " ".join("%02X" % x for x in d[i:i+16]))
