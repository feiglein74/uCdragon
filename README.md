# uCdragon YL-9G20 – Inbetriebnahme mit modernem Linux

Entwicklungsboard **uCdragon YL-9G20-DEV-V1.1** mit Core-Modul **YL-9G20-CORE-V1.1**
(Atmel AT91SAM9G20, ARM926EJ-S 400 MHz, 64 MB SDRAM, 4 MB DataFlash AT45DB321D).

![Board](docs/fotos/oberseite_2.jpg)

## Stand

- Original-Bootkette (AT91Bootstrap + U-Boot 1.3.4) bleibt erhalten
- **Linux 6.19** (Buildroot 2026.02.3), Kernel aus dem DataFlash, Root-Dateisystem auf SD-Karte
- Ethernet/DHCP, SSH (Dropbear), NTP, USB-Host, SD, DataFlash als MTD, ADC

Ausführliches Protokoll aller Schritte, Befunde und Befehle: **[NOTIZEN.md](NOTIZEN.md)**

## Verzeichnisse

| Pfad | Inhalt |
|---|---|
| `board/` | Buildroot-Defconfig, Kernel-/BusyBox-Fragmente, Device Tree `dts/ucdragon-yl9g20.dts`, Rootfs-Overlay |
| `tools/` | Hilfsskripte: SAM-BA-/SPI-/I²C-Sonden, U-Boot-Steuerung, DataFlash-Dump, YMODEM, Netboot, Shell |
| `flash/` | U-Boot-Environment-Images (`env_mac.bin`, `env_sdboot.bin`) |
| `logs/` | Boot- und U-Boot-Mitschnitte |
| `backup/` | Beschreibung + Prüfsummen der Original-Firmware (Binärdateien nur lokal) |
| `docs/fotos/` | Fotos des Boards |

## Bauen

```sh
git clone --depth 1 -b 2026.02.3 https://gitlab.com/buildroot.org/buildroot.git
cd buildroot
make BR2_DEFCONFIG=$PWD/../board/ucdragon_defconfig defconfig
make
cd .. && tools/build_dtb.sh        # zImage + ucdragon-yl9g20.dtb → tftp/uImage-ucd
```

Hinweis: Die Defconfig enthält derzeit absolute Pfade (`/home/feig/uCdragon/board/...`) – bei anderem
Speicherort anpassen.

## Board-Konsole

DEBUG-Buchse (oberste SUB-D), 115200 8N1, **Nullmodem-Kabel** nötig. Login `root` / `root`.
