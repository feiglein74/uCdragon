#!/usr/bin/env python3
"""U-Boot-Environment-Abbild für den DataFlash (mtd1) aus einer Textdatei bauen oder ein Abbild anzeigen.

  mkenv.py <env.txt> <env.bin>   – bauen (eine Zeile je Variable `name=wert`, `#` = Kommentar)
  mkenv.py --zeigen <env.bin>    – Inhalt und Prüfsumme eines Abbilds ausgeben

Format (U-Boot 1.3.4, nicht redundant): 4 Bytes CRC32 (little endian) über den Rest, dann `name=wert\\0` …, Ende `\\0\\0`.
Größe 0x4200 = Bereich mtd1. Jeder Wert muss < 256 Zeichen bleiben (CFG_CBSIZE, siehe NOTIZEN.md 2026-12-24).
"""
import struct, sys, zlib

SIZE, MAXLEN = 0x4200, 255


def show(path):
    d = open(path, 'rb').read()
    ok = struct.unpack('<I', d[:4])[0] == zlib.crc32(d[4:])
    print(f"# {path}: {len(d)} Bytes, CRC {'ok' if ok else 'FALSCH'}")
    for e in d[4:].split(b'\0\0')[0].split(b'\0'):
        print(e.decode())
    return 0 if ok else 1


def build(src, dst):
    entries, names = [], set()
    for nr, line in enumerate(open(src, encoding='ascii'), 1):
        line = line.rstrip('\n')
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        name, sep, value = line.partition('=')
        if not sep or not name or not value or ' ' in name:
            sys.exit(f"{src}:{nr}: erwartet name=wert")
        if name in names:
            sys.exit(f"{src}:{nr}: {name} doppelt")
        if len(value) > MAXLEN:
            sys.exit(f"{src}:{nr}: {name} hat {len(value)} Zeichen (höchstens {MAXLEN})")
        names.add(name)
        entries.append(f"{name}={value}".encode('ascii'))
        print(f"{len(value):4d}  {name}")
    data = b'\0'.join(entries) + b'\0\0'
    if len(data) > SIZE - 4:
        sys.exit(f"Environment zu groß: {len(data)} Bytes")
    data = data.ljust(SIZE - 4, b'\0')
    open(dst, 'wb').write(struct.pack('<I', zlib.crc32(data)) + data)
    print(f"{dst}: {SIZE} Bytes")


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--zeigen':
        sys.exit(show(sys.argv[2]))
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build(sys.argv[1], sys.argv[2])
