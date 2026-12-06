# uCdragon YL-9G20 – Inbetriebnahme

## Hardware (laut Fotos 2026-12-05)
- Baseboard YL-9G20-DEV-V1.1, Core YL-9G20-CORE-V1.1
- CPU: AT91SAM9G20 Rev. B (DBGU_CIDR = 0x019905A1)
- Versorgung: DC 12V, Kippschalter
- 2x SDRAM (TSOP54, Aufdruck abgeschliffen), ungetestet
- **U4 (NAND, TSOP48): NICHT bestückt** – nur Lötreste
- U6 (SO8, neben J1): **AT45DB321D** (4 MB SPI-DataFlash, Datecode 0820)
- J1 (neben U6): DataFlash-Chip-Select-Enable. **Offen** → DataFlash abgehängt → SAM-BA (JEDEC = FF).
  **Gesteckt** → Board bootet aus DataFlash (SAM-BA verschwindet) – Inhalt noch unbekannt
- U5 (SO8, neben Core-JTAG): I2C-EEPROM auf Adresse 0x50, 2-Byte-Adressierung (>= 24C32), **leer (FF)**
- Anschlüsse: RJ45, USB-Device (Typ B), 2x USB-Host, 3x DB9 (oberste = DEBUG),
  2x SD-Slot, 20-pol. Multi-ICE-JTAG (Base), 10-pol. JTAG (Core), 6 Taster, Poti, Buzzer

## Boot-Zustand
- Board startet im ROM-SAM-BA-Monitor v1.5 (Mar 12 2008), USB 03eb:6124 → /dev/ttyACM0
- SDRAM-Controller nicht initialisiert (MATRIX_EBI_CSA = 0x00010000)

## Tools (tools/)
- `samba_probe.py` – SAM-BA-Version + Chip-ID-Register lesen
- `spi_probe.py [0|1]` – SPI0 über SAM-BA konfigurieren, JEDEC-ID/Status/erste Bytes lesen (nur lesend)
- `twi_probe.py` – I2C-Bus scannen, EEPROMs 0x50-0x57 anlesen (nur lesend)

Aufruf: `python3 -I tools/samba_probe.py`

## Erster erfolgreicher Boot (logs/boot3.log)
- DEBUG-Port: 115200 8N1, Kabel muss gekreuzt sein (Nullmodem)
- Kette: RomBOOT → AT91Bootstrap → U-Boot 1.3.4 (Dec 12 2008) → Linux 2.6.27 (Machine: AT91SAM9G20-EK)
- U-Boot: DRAM 64 MB, NAND fehlt, Ethernet macb0, Autoboot-Countdown 3 s
- DataFlash-Layout (logisch ab 0xD0000000, 528-Byte-Pages, 4325376 Bytes):
  - 0xD0000000–0xD00041FF Bootstrap (RO)
  - 0xD0004200–0xD00083FF Environment
  - 0xD0008400–0xD0041FFF U-Boot (RO)
  - 0xD0042000–0xD0251FFF Kernel (uImage, Load 0x22000000 → 0x20008000)
  - 0xD0252000–0xD041FFFF FS (Inhalt unbekannt)
- Kernel: CPU 396 MHz, MCK 132 MHz, Quarz 18.432 MHz; cmdline `mem=64m console=ttyS0,115200 root=/dev/mtdblock1`
- Treiber vorhanden: 3x USART, MACB, OHCI + usb-storage, at91_udc, gpio-keys, LEDs ds1/ds5, i2c-gpio, WM8731 Audio
- **Kernel panic**: Root-FS auf NAND (mtdblock1) – NAND nicht bestückt

## U-Boot-Umgebung (Original, logs/uboot_info.txt)
```
bootcmd=cp.b 0xD0042000 0x22000000 0x210000; bootm
bootdelay=3
ipaddr=192.168.2.100
serverip=192.168.2.26
ethaddr=11.22.33.44.55.66   (ungültig, Platzhalter)
bootargs=mem=64m console=ttyS0,115200 root=/dev/mtdblock1
```
Befehle u. a.: tftpboot, nfs, dhcp, usb, usbboot, loady/loadb, mtest, saveenv, nand (kein Chip)

## Werkzeuge U-Boot
- `tools/uboot.py stop [log]` – auf Countdown warten und anhalten (dann Board einschalten)
- `tools/uboot.py run "<cmd>" ...` – Befehle am Prompt ausführen
- `tools/dump_dataflash.py <out.bin> [start] [len]` – Flash → RAM → md.l, CRC32-geprüft (~25 min für 4 MB)

## Recovery
- J1 offen beim Einschalten → SAM-BA über USB (/dev/ttyACM0), danach J1 stecken → DataFlash per SPI erreichbar

## Sicherung (2026-12-05)
- `backup/dataflash_original.bin` – kompletter DataFlash (4325376 Bytes), CRC32 087f7f29 (vom Board bestätigt), schreibgeschützt, + .sha256
- `backup/part_*.bin` – nach Bereichen zerlegt
- Bereich „FS" enthält **kein Dateisystem**, nur Rest eines anderen Kernels (2.6.27 #21, kikkus@kikkus-desktop, Apr 2010)

## MAC-Adresse korrigiert (erster Flash-Schreibzugriff)
- Original `ethaddr=11.22.33.44.55.66` = Multicast-MAC → kein Netzverkehr möglich; U-Boot 1.3.4 verweigert `setenv ethaddr`
- Neue Env `flash/env_mac.bin` (nur ethaddr=02:9a:20:00:00:01 geändert, CRC neu) per loady → `cp.b 21000000 D0004200 4200`
- Rückgelesen: CRC32 959b3af2 = OK. Achtung: cp.b in DataFlash überschreibt den RAM-Quellbereich; `cmp.b` mit DataFlash nicht möglich

## Netzwerk
- Hardware OK (direkt am Laptop: ARP + ICMP in beide Richtungen)
- Am Switch (UniFi, Native VLAN umgestellt): DHCP → 10.0.0.190/24, GW 10.0.0.1
- Laptop im WLAN 10.10.1.178 → TFTP über Router funktioniert (`serverip=10.10.1.178`)
- TFTP-Server bei Bedarf: `sudo atftpd --daemon --no-fork --bind-address 10.10.1.178 --user feig.feig --logfile - /home/feig/uCdragon/tftp`
  (in.tftpd auf diesem System kennt -L nicht)
- U-Boot beantwortet keine Pings von außen (normal)

## Modernes Linux läuft (2026-12-05)
- Buildroot 2026.02.3 in `buildroot/`, Konfig `board/ucdragon_defconfig`, Kernel-Fragment `board/linux.fragment`,
  `board/post-image.sh` (zImage + at91sam9g20ek.dtb → uImage-dtb; Buildroot-APPENDED_UIMAGE scheitert am DTS-Unterordner)
- Kernel 6.19.14 (at91_dt + Fragment), DTB = Atmel at91sam9g20ek, glibc, BusyBox 1.37, Dropbear
- Root-FS: USB-Stick FBG1108230605752, ext4, Label ucdragon-root, `tools/write_stick.sh`
- Start (nur RAM): `tools/netboot.py <log>` → dhcp, tftpboot 22000000 uImage-dtb,
  bootargs `console=ttyS0,115200 root=/dev/sda1 rootwait rw`, bootm 22000000
- Login: root / root (seriell ttyS0 oder SSH, Board 10.0.0.190 per DHCP)
- Erkannt: PHY Davicom DM9161A (RMII), USB OHCI, ADC (iio:device0), gpio-keys
- Offen: Watchdog-Probe -22, WM8731 auf I2C 0x1b antwortet nicht (Audio fehlt), NAND fehlt (erwartet)
- Kernel 5,8 MB → passt **nicht** in DataFlash-Kernelbereich (2 MB)

## Eigener Device Tree `board/dts/ucdragon-yl9g20.dts` (Build: `tools/build_dtb.sh` → tftp/uImage-ucd)
- **SD: Platinen-Buchse „SD Card B" = MCI-Slot A** (PA6–PA11) → mmcblk0, SDHC 4 GB „SU04G" erkannt, 25 MHz 4 Bit
- „SD Card A" vermutl. MCI-Slot B (PA0–PA5 = SPI0-Pins) → nicht genutzt
- EK-LEDs (PA6/PA9) entfernt, da Kollision mit MCI-Slot A
- DataFlash an SPI0 NPCS0 (PA3), MTD-Partitionen bootstrap/uboot-env/uboot/kernel(3,9 MB)
- spi0 ist in at91sam9260.dtsi disabled → im Board-DTS `status = "okay"`
- WM8731/Sound + NAND deaktiviert
- `tools/shell.py "<cmd>"` – Befehle auf der seriellen Linux-Konsole

## ✅ Eigenständiger Start (2026-12-05)
- **DataFlash mtd3 „kernel"** (0xD0042000, 3,9 MB): `uImage-ucd` = Linux 6.19.14 schlank, XZ, + ucdragon-yl9g20.dtb (2,8 MB)
  - alter Kernel 2.6.27 überschrieben → Original in `backup/part_kernel.bin`
- **Root-FS: SD-Karte** in Buchse „SD Card B", `/dev/mmcblk0p1` ext4 (ab Sektor 2048, auf 3,4 GB vergrößert)
- **U-Boot-Env** (`flash/env_sdboot.bin`):
  - `bootcmd=cp.b 0xD0042000 0x22000000 0x3DE000; bootm 0x22000000`
  - `bootargs=console=ttyS0,115200 root=/dev/mmcblk0p1 rootwait rw`
  - `netboot=…tftpboot 22000000 uImage-ucd; bootm` → im U-Boot `run netboot` (TFTP-Server nötig)
  - `bootargs_old` = Original-bootargs
- Kernel-Konfig: `board/linux.fragment` + `board/linux-slim.fragment`, `BR2_LINUX_KERNEL_XZ=y`
- Rootfs enthält e2fsprogs, Dropbear, i2c-tools, mtd-utils, usbutils, evtest, libgpiod-Tools, alsa-utils
- SSH: `tools/bssh [cmd]` (Schlüssel `keys/ucdragon_ed25519`, im Rootfs-Overlay `board/overlay/root/.ssh/`)
- Login root/root

### Kernel aktualisieren (aus Linux)
```
tools/build_dtb.sh                                   # nach Kernel-/DTS-Änderung
cat tftp/uImage-ucd | tools/bssh "cat > /tmp/uImage && flashcp -v /tmp/uImage /dev/mtd3"
```
### Rootfs neu auf SD (aus laufendem USB-/Netboot-System, NICHT wenn von SD gebootet)
`gzip -1 -c buildroot/output/images/rootfs.ext2 | tools/bssh "gunzip -c | dd of=/dev/mmcblk0p1 bs=64k"`

### Offen
- Audio WM8731, LEDs, Taster-Zuordnung, ADC/Poti, „Image Extend"-Leiste (Logic Analyzer), Watchdog

## Uhrzeit / RTC (2026-12-05)
- RTC = SAM9G20-RTT + GPBR (rtc-at91sam9, /dev/rtc0). Warmer Neustart: Zeit bleibt erhalten (Software OK)
- **Kaltstart: Zeit geht verloren**, obwohl neue CR1220 (3,2 V) im Halter → Batterie versorgt VDDBU nicht
  (alte Zelle: 2,1 V leer / 1 V belastet). TODO: Strecke Batteriehalter → Core-Modul VDDBU durchmessen
- NTP: BusyBox ntpd (`board/busybox.fragment`), Startskript `board/overlay/etc/init.d/S48ntp`
  (wartet bis 2 min auf Netz, `ntpd -q`, `hwclock -w -u`, dann ntpd-Daemon), Server in `/etc/ntp.conf` (de.pool)
- Zeitzone Europe/Berlin (BR2_TARGET_TZ_INFO), Zeit ca. 30 s nach Kaltstart korrekt
- Auf laufendes Board übertragen per tar über `tools/bssh` (BusyBox-tar ohne -z → `gunzip -c | tar -xf -`)

## ADC / Poti (2026-12-05)

- Treiber `at91_adc` (IIO) läuft mit dem Standard-DT ohne Anpassung: `/sys/bus/iio/devices/iio:device0`
- 10 Bit, Vref 3,3 V, Skala 3,2227 mV/LSB (`in_voltage_scale`)
- **Poti = AD0** (PC0), Bereich roh 1…1018 → 0…3,28 V
- AD1 ≈ 1,9 V, AD2 ≈ 0 V, AD3 ≈ 2,9 V ohne Beschaltung; AD1/AD3 laufen beim Drehen leicht mit
  (vermutlich offene Eingänge → Übersprechen über die S&H-Kapazität)
- Poti ist fest mit AD0 verdrahtet – wirkt OHNE Jumper auf der Leiste
- Pfostenleiste AD0–AD3 (2×4) neben dem LAN-Port: Belegung der zweiten Reihe noch unklar
  (GND/3,3 V für externe Sensoren oder Signalquellen?) → mit Multimeter nachmessen; max. 3,3 V an den Eingängen
- Mitschnitt: `logs/adc_poti.txt` (Spalten AD0 AD1 AD2 AD3, 4 Hz)
- Lesen: `cat /sys/bus/iio/devices/iio:device0/in_voltage0_raw`

## Taster S1–S6 (2026-12-05)

Methode: `tools/gpio_watch.sh` (läuft auf dem Board, pollt PIOx_PDSR per devmem, nur lesend),
Mitschnitte `logs/gpio_taster*.txt`, `logs/gpio_S*.txt`.

| Taster | Pin  | Verhalten |
|--------|------|-----------|
| S1     | PC6  | active-low, interner Pull-up |
| S2     | PC7  | active-low, interner Pull-up |
| S3     | PC4  | active-low – Pin steht nach dem Boot auf Peripherie (PSR=0), muss als GPIO beansprucht werden |
| S4     | PC10 | active-low – wie S3 |
| S5     | PB19 | active-low, interner Pull-up |
| S6     | –    | keine Reaktion an PIOA/B/C (auch PA3, PB16–18 geprüft), ADC, WKUP0; in alter Firmware nicht definiert |

- Bestätigt durch die alte Firmware (Linux 2.6.27 aus `backup/part_kernel.bin`): gpio_keys-Tabelle
  „Button 1..5" = PC6, PC7, PC4, PC10, PB19, alle active_low, wakeup=1, Keycodes 257..261 (BTN_1..BTN_5).
- Die EK-Taster aus dem DT (PA30/PA31, gpio-keys „Button 3/4") passen NICHT zu diesem Board.
- PC4/PC10 als GPIO schalten zur Laufzeit: `gpioget -c gpiochip2 -b pull-up 4 10` (danach bleibt PIO-Modus aktiv).
- `gpiomon` auf gpiochip2 scheitert mit „Invalid argument" → Polling per `tools/gpio_watch.sh`.
- Im Leerlauf wackeln PA8 und PA19 (SD/Ethernet) → werden ausgeblendet (Maske 0x00080100).

## LEDs (2026-12-05)

Reihe D1–D4 neben dem Batteriehalter, alle **active-low** (Low = an).

| LED | Pin  | Herkunft der Zuordnung |
|-----|------|------------------------|
| D1  | PB8  | Blinktest (nicht in alter Firmware) |
| D2  | PB9  | Blinktest (nicht in alter Firmware) |
| D3  | PB10 | alte Firmware „ds1", Trigger heartbeat (daher blinkte D3 beim Start der alten Firmware) + Blinktest |
| D4  | PB11 | alte Firmware „ds5", Trigger timer + Blinktest |

- PB8/PB9 bzw. PB10/PB11 sind beim EK USART2/USART3 – hier unbelegt.
- Im DT als gpio-leds `d1`..`d4` (`/sys/class/leds/dN`), D3 mit Trigger heartbeat.
- PB16–PB18 (SSC0 TK/TF/TD) lesen trotz Pull-up Low → extern beschaltet (Audio-Codec?), keine LEDs.

## Device Tree: Taster + LEDs (2026-12-05)

- gpio-keys S1–S5 (BTN_1..BTN_5) und gpio-leds d1–d4 in `board/dts/ucdragon-yl9g20.dts`
- per TFTP getestet: `evtest /dev/input/event0` liefert BTN_1..BTN_5, D3 blinkt im Herzschlag
- S6: kein PIO-Pin, kein ADC-Kanal, kein WKUP0 (SHDW_SR bleibt 0 bei WKMODE0=any) → mit Durchgangsprüfer klären
  - auch als Taster gegen 3,3 V ausgeschlossen: Pull-ups der freien Eingänge per PUDR abgeschaltet
    (A=0xFE400030, B=0xF030300F, C=0xB300), keine Änderung bei Druck (`logs/gpio_S6_nopullup.txt`);
    danach per PUER wiederhergestellt (PUSR vorher/nachher identisch, `logs/pio_state_before_s6.txt`)

## Unterseite der Basisplatine (Fotos `docs/fotos/unterseite_*.jpg`, 2026-12-06)

- **U6 = Ethernet-PHY Davicom DM9161A** (LQFP-48, Aufdruck unleserlich; Linux meldet „Davicom DM9161A“ an Adresse 0),
  mittig unter dem Core-Modul-Bereich. Daneben Y1 25,000 MHz (PHY-Takt) und Oszillator U5 (vermutl. 50 MHz RMII-Referenz),
  darunter Widerstandsfeld R85–R108 (Strapping: PHY-Adresse, RMII, LED-Modus).
- Die drei LAN-LEDs (vermutlich DS1–DS3 neben dem Poti, Vorwiderstände R110–R116) werden direkt vom PHY getrieben, nicht von der CPU.
- U4 = MAXIM MAX3243 (RS232-Pegelwandler für die SUB-D-Buchsen).
- U10 (28-polig, Ecke an den Audiobuchsen) = vermutlich Audio-Codec WM8731 → Kandidat für die I²C-Fehlersuche (0x1b antwortet nicht).
- U2, U3: 14/16-polige SO-Bausteine (Logik/Pegelwandler?), noch nicht identifiziert.
