# Sicherung des Original-DataFlash (nur lokal)

Die Binärdateien liegen **nicht** im Repository (Hersteller-Firmware). Zur Überprüfung einer lokalen Kopie:

| Datei | Größe | Prüfsumme |
|---|---|---|
| `dataflash_original.bin` | 4 325 376 Bytes | CRC32 `087f7f29` (vom Board per U-Boot bestätigt), SHA256 siehe `dataflash_original.bin.sha256` |

Bereiche (AT45DB321D, 528-Byte-Pages, logisch ab `0xD0000000`):

| Datei | Offset | Länge | Inhalt |
|---|---|---|---|
| `part_bootstrap.bin` | 0x000000 | 0x4200 | AT91Bootstrap (3460 Bytes belegt) |
| `part_env.bin` | 0x004200 | 0x4200 | U-Boot-Environment (Original, MAC 11:22:33:44:55:66) |
| `part_uboot.bin` | 0x008400 | 0x39C00 | U-Boot 1.3.4 (Dec 12 2008) |
| `part_kernel.bin` | 0x042000 | 0x210000 | uImage Linux 2.6.27 (Aug 2009) |
| `part_fs.bin` | 0x252000 | 0x1CE000 | kein Dateisystem – Rest eines Kernels 2.6.27 #21 (Apr 2010) |

Wiederherstellen: J1 offen → SAM-BA (USB 03eb:6124), oder aus Linux per `flashcp` auf `/dev/mtdN`.
