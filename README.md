# uCdragon YL-9G20 – Inbetriebnahme mit modernem Linux

Entwicklungsboard **uCdragon YL-9G20-DEV-V1.1** mit Core-Modul **YL-9G20-CORE-V1.1**
(Atmel AT91SAM9G20, ARM926EJ-S 400 MHz, 64 MB SDRAM, 4 MB DataFlash AT45DB321D).

![Board](docs/fotos/oberseite_2.jpg)

## Stand

- Original-Bootkette (AT91Bootstrap + U-Boot 1.3.4) bleibt erhalten
- **Linux 6.19** (Buildroot 2026.02.3), Kernel und Root-Dateisystem (UBIFS) im nachbestückten NAND, Rückfall-Kernel im DataFlash, SD-Karte als Rettungssystem
- Ethernet/DHCP, SSH (Dropbear), NTP, USB-Host, SD, DataFlash als MTD
- 7 serielle Schnittstellen, Taster, LEDs, Poti/ADC, Piezo-Summer, Audio-Codec (Ausgang noch stumm)

**Board-Dokumentation mit allen Pinbelegungen: [docs/BOARD.md](docs/BOARD.md)**
Offene Punkte: [TODO.md](TODO.md) · Projektideen: [docs/IDEEN.md](docs/IDEEN.md)
Ausführliches Protokoll aller Schritte, Befunde und Befehle: [NOTIZEN.md](NOTIZEN.md)

## Verzeichnisse

| Pfad | Inhalt |
|---|---|
| `board/` | Buildroot-Defconfig, Kernel-/BusyBox-Fragmente, Kernel-Patches `patches/linux/`, Device Tree `dts/ucdragon-yl9g20.dts`, Rootfs-Overlay |
| `tools/` | Hilfsskripte: SAM-BA-/SPI-/I²C-Sonden, DataFlash-Rettung über SAM-BA (`samba_dataflash.py`), U-Boot-Steuerung, DataFlash-Dump, YMODEM, Netboot, Shell, GPIO-/UART-Tests, Bus Pirate; `tools/src/beep.c` |
| `flash/` | U-Boot-Environment-Images (aktuell `env_split.bin`, Quelle `env_split.txt`, Bau mit `tools/mkenv.py`; älter: `env_wdt.bin`, `env_nandkernel.bin`, `env_nandroot.bin`, `env_sdboot.bin`, `env_mac.bin`), `bootstrap_wdt.bin` (Bootstrap mit laufendem Watchdog) |
| `logs/` | Boot- und U-Boot-Mitschnitte |
| `backup/` | Beschreibung + Prüfsummen der Original-Firmware (Binärdateien nur lokal) |
| `docs/BOARD.md` | Board-Dokumentation: Bauteile, Jumper, Anschlüsse, Pinbelegungen |
| `docs/IDEEN.md` | Projektideen, wofür sich das Board eignet |
| `docs/fotos/` | Fotos des Boards (ohne Metadaten) |

## Bauen

```sh
git clone --depth 1 -b 2026.02.3 https://gitlab.com/buildroot.org/buildroot.git
cd buildroot
make BR2_DEFCONFIG=$PWD/../board/ucdragon_defconfig defconfig
make
cd .. && tools/build_dtb.sh        # zImage + ucdragon-yl9g20.dtb → tftp/uImage-ucd
```

Die Defconfig verweist relativ auf `../board/` – Buildroot muss also als `buildroot/` im Projektverzeichnis liegen.
Ergebnis: `buildroot/output/images/rootfs.ubi` (NAND) und `rootfs.ext4` (SD/USB). Aufspielen:
`tools/write_nand_kernel.sh [--dataflash]`, sowie `tools/boot_sd.py` + `tools/write_nand_rootfs.sh`.

## Board-Konsole

DEBUG-Buchse (mittlere SUB-D), 115200 8N1, **Nullmodem-Kabel** nötig. Login `root` / `root`.
