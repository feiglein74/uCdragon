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
- Anschlüsse: RJ45, USB-Device (Typ B), 2x USB-Host, 3x DB9 (**mittlere** = DEBUG; anfangs fälschlich „oberste“ notiert),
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
- DataFlash an SPI0 **NPCS1 (PC11)** (anfangs fälschlich NPCS0/PA3 angenommen), MTD-Partitionen bootstrap/uboot-env/uboot/kernel(3,9 MB)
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
  - Hardware: S6 schaltet gegen GND (ein Bein GND), Signal führt zur Core-Leiste **J2D Pin 180**;
    Ruhepegel am Signalbein ≈ 1 V (weder Pull-up 3,3 V noch 0 V)
  - Kandidat PA26 (GPIO mit Pull-up, liest dauerhaft Low) ausgeschlossen: Pull-up aus → weiterhin ≈ 1 V
  - Widerstand Signalbein → GND (Board aus): ≈ 35 kΩ
  - Kandidat PC5 (Peripherie, Pull-up an, liest Low) ebenfalls ausgeschlossen: Pull-up aus → weiterhin ≈ 1 V
  - Damit: kein PIO-Pin mit Pull-up erklärt die ≈ 1 V → Quelle liegt außerhalb der PIO-Pull-ups
    (Sonderpin wie JTAG/BMS, anderer Baustein, oder Kriechpfad im Core) → per Software nicht nutzbar
  - Abhilfe falls gewünscht: Drahtbrücke S6-Signalbein → freier GPIO (z. B. PB12/PB13), dann als 6. gpio-key eintragen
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

### Detailfotos Unterseite (`docs/fotos/detail_*.jpg`)

| Bauteil | Aufdruck | Funktion |
|---------|----------|----------|
| U2 | MAX3232ESE | RS232-Pegelwandler 2× TX/RX |
| U3 | MAX3232ESE | RS232-Pegelwandler 2× TX/RX |
| U4 | MAX3243CAI | RS232 mit vollem Modem-Handshake (3 Treiber/5 Empfänger) → passt zu USART0 (ttyS1, RTS/CTS/DTR/DSR/DCD/RI) |
| U5 | 50.000 MHz | RMII-Referenztakt (Oszillator) |
| Y1 | 25.000 MHz | PHY-Quarz DM9161A |
| U10 | XWM8731 (vom Benutzer abgelesen) | Audio-Codec WM8731 (X = Wolfson-Muster/Vorserie) |

## Audio-Codec WM8731 (U10) – Fehlersuche (2026-12-06)

- I²C-Bus i2c-1 (i2c-gpio PA23/PA24): `i2cdetect -y -r 1` → nur 0x50 (Core-EEPROM, UU); **kein Gerät auf 0x1a/0x1b**
- Alte Firmware (2.6.27) enthielt den EK-Treiber `at91sam9g20ek_wm8731` + Meldung „failed to initialise WM8731“ → Codec per I²C wie beim EK vorgesehen
- PB16–PB18 (SSC0 TK/TF/TD → Codec BCLK/DACLRC/DACDAT) lesen trotz Pull-up Low. Laut Datenblatt haben BCLK und DACLRC
  interne Pull-downs (solange ACTIVE=0) → Low an PB16/PB17 ist mit einem versorgten Codec vereinbar; PB18 (DACDAT, kein Pull) offen.
- Datenblatt: `datenblaetter/WM8731_v4.9.pdf` (lokal, nicht im Repo; Kopie von docs.rs, Original-Link bei Cirrus gesperrt)
- Pinbelegung SSOP-28 (Datenblatt S. 5): DBVDD 1, CLKOUT 2, BCLK 3, DACDAT 4, DACLRC 5, ADCDAT 6, ADCLRC 7, HPVDD 8,
  LHPOUT 9, RHPOUT 10, HPGND 11, LOUT 12, ROUT 13, AVDD 14, AGND 15, VMID 16, MICBIAS 17, MICIN 18, RLINEIN 19, LLINEIN 20,
  **MODE 21**, **CSB 22**, SDIN 23, SCLK 24, XTI/MCLK 25, XTO 26, DCVDD 27, DGND 28
- **MODE: 0 = 2-wire (I²C), 1 = 3-wire (SPI); interner Pull-up → offen = SPI!** (Datenblatt S. 45, Tabelle 24)
- CSB im 2-wire-Modus: Low = 0x1a, High/offen (Pull-up) = 0x1b
- Messplan (Board an, gegen GND): DBVDD(1), HPVDD(8), AVDD(14), DCVDD(27) ≈ 3,3 V; MODE(21) muss 0 V sein;
  CSB(22) zeigt die Adresse; SDIN(23)/SCLK(24) Durchgang zu PA23/PA24 (EEPROM SDA/SCL), Board aus

### Ergebnis WM8731 (2026-12-06): Codec funktioniert, Adresse 0x1b, braucht MCLK
- Messung U10: DBVDD/HPVDD/AVDD/DCVDD ok, MODE = 0 V (I²C), CSB = 1,86 V (wird als High gewertet → 0x1b)
- **WM8731 ist write-only** → `i2cdetect -r` findet ihn nie; `i2cdetect -y -q 1 0x10 0x1f` bzw. `i2ctransfer -y 1 w2@0x1b 0x1e 0x00` (Reset)
- **ACK nur mit MCLK**: PCK0 (Hauptoszillator 18,432 MHz) auf PC1 (Peripherie B), 2× reproduziert (mit MCLK ACK, ohne kein ACK)
  - Takt an:  `devmem 0xFFFFFC40 32 0x1` (PCKR0: CSS=MAIN), `devmem 0xFFFFFC00 32 0x100` (SCER PCK0), `devmem 0xFFFFF874 32 0x2` (BSR PC1), `devmem 0xFFFFF804 32 0x2` (PDR PC1)
  - Takt aus: `devmem 0xFFFFFC04 32 0x100` (SCDR), `devmem 0xFFFFF800 32 0x2` (PER PC1)
- Folge: **PC1/AD1 ist MCLK zum Codec**, kein freier ADC-Eingang (die ~1,9 V an AD1 = XTI-Ruhepegel des Codec-Oszillators)
- Fazit: Anbindung wie Atmel-EK (I²C 0x1b, SSC0, PCK0 auf PC1) → EK-Sound-Knoten im DT + ALSA im Kernel sollte reichen

### Sound in Betrieb genommen (2026-12-06, bisher nur per TFTP im RAM getestet)
- Kernel: `board/linux.fragment` → SOUND/SND/SND_SOC + `SND_AT91_SOC_SAM9G20_WM8731` (zieht WM8731_I2C + SSC-PDC);
  `board/linux-slim.fragment` schaltet nur übrige Sound-Treiber (USB/SPI/ARM/DRIVERS) ab
- Kernel-Patch `board/patches/linux/0001-ASoC-wm8731-keep-MCLK-enabled-from-probe-on.patch`
  (Codec ACKt nur mit MCLK; ohne Patch: „wm8731 1-001b: Failed to issue reset: -6“), eingebunden über `BR2_LINUX_KERNEL_PATCH`
- DTS: EK-Sound-Knoten aktiv, PC1-Pinmux (pinctrl_pck0_as_mck) vom Sound- an den Codec-Knoten verschoben
- Ergebnis: `ALSA device list: #0: wm8731 @ AT91SAMG20EK`, `aplay` läuft (MCLK 11,98 MHz, hw_ptr ≈ 48 kHz),
  Register während Wiedergabe ok (R4=0x12 DACSEL, R5=0x00 unmute, R6=0x65 DAC+OUT an, R7=0x42 Master/I²S, R9=1 aktiv)
- Mixer: `amixer sset "Output Mixer HiFi" on; amixer sset Master -- -30dB`
- **Problem: im Kopfhörer an der blauen Buchse nichts zu hören.** Blau = vermutl. Line-In. Aufnahme nicht testbar
  (EK-Maschinentreiber ist `.playback_only = true`). Nächster Schritt: AC-Messung an U10 Pin 9/10 (HP), 12/13 (Line Out)
  und an der blauen Buchse bei 1-kHz-Dauerton (`/tmp/tone1k.wav`, Master 0 dB, Kopfhörer abgezogen)
- `speaker-test` fehlt im Rootfs → Testtöne als WAV auf dem Laptop erzeugen und per `aplay` abspielen
- DataFlash enthält weiterhin den Kernel OHNE Sound (Stand Taster/LEDs)

## Steckverbinder / Pfostenleisten (Übersicht 2026-12-06)

| # | Leiste | Stand |
|---|--------|-------|
| 1 | Image Extend (2×N, unbestückt) | offen – Logic Analyzer |
| 2 | CON4, 2×5, Aufdruck TXD3/RXD3, TXD4/RXD4, TXD5/RXD5 | TTL-UARTs: USART3 = PB10/PB11 (parallel LEDs D3/D4!), USART4 = PA31/PA30, USART5 = PB12/PB13 |
| 3 | AD0–AD3, 2×4, neben Ethernet | **gemessen**: 1 = 3,3 V, 2 = AD0, 3 = GND, 4 = AD1, 5 = 3,3 V, 6 = AD2, 7 = GND, 8 = AD3 (Pin 1 = Pfeil) |
| 4 | Multi-ICE, 20-pol. | ARM-JTAG (Standardbelegung) |
| 5 | JTAG auf Core | JTAG am Core-Modul |
| 6 | BUS Extend | vermutl. EBI-Adress-/Datenbus – offen |
| 7 | GND/RX/TX unter der DEBUG-Buchse | **USART2** (TXD2 = PB8, RXD2 = PB9; parallel LEDs D1/D2) – per GPIO-Schleifentest bestätigt (mit Brücke folgt PB9 dem PB8, ohne nicht). Nicht die Debug-Konsole! TTL oder RS232-Pegel noch offen |

- LEDs D1/D2 (PB8/PB9) liegen auf TXD2/RXD2 (USART2) → LEDs = Aktivitätsanzeigen der UARTs
- Linux aktiv: ttyS0 = DBGU (Konsole), ttyS1 = USART0 (mit Modem-Leitungen), ttyS2 = USART1
- Schleifentests: `tools/uart_loop.sh` (über ttySx, braucht aktiven Treiber) und `tools/uart_pin_loop.sh`
  (per GPIO/devmem, prüft PB8→PB9, PB10→PB11, PB12→PB13, PA31→PA30 – geht auch durch RS232-Wandler)
- #7 an ttyS1/ttyS2: kein Echo; per GPIO: USART2
- SUB-D-Buchsen: mittlere = DEBUG (ttyS0, Konsole); **P2 = ttyS2 = USART1** (PB6/PB7), Echo per Brücke Pin 2↔3 bestätigt;
  verbleibende Buchse vermutlich ttyS1 = USART0 (MAX3243, Modem-Leitungen) – Test offen

## Bus Pirate 6 + Dual-RS232-Plank (2026-12-06)

- Bus Pirate 6: `/dev/ttyACM0` = Terminal (Interface 00), `/dev/ttyACM1` = Binärmodus (Interface 02)
- **Erste Eingabe nach dem Öffnen des Ports bleibt unbeantwortet** → `tools/bplib.py` (`BP.sync()` sendet Enter bis zum Prompt,
  `BP.uart_115200()` richtet UART 115200 8N1 ohne Flusskontrolle + `W 3.3 100` ein). Vorherige „nichts“-Ergebnisse waren deshalb ungültig.
- Syntax: Empfangen mit `{` (async), Senden `[ "TEXT" 0x0d 0x0a ]`; Zeile darf nicht mit `"` beginnen
- Plank: nur **COM2 (Buchse, DCE)** funktioniert mit der aktuellen Firmware; COM1 (Stecker, DTE) hängt an einem eigenen Kanal
- Dragon-SUB-D sind **DTE** (TX Pin 3, RX Pin 2) → zur Plank-COM2 **gerade 1:1** + GND (Pin 5)
- Ergebnis P2 ↔ Bus Pirate: beide Richtungen OK (`tools/bp_uart_test.py ttyS2`), Bus Pirate zieht 9,6 mA;
  bei vertauschtem TX/RX (TX gegen TX) ~76 mA → Stromaufnahme ist ein guter Hinweis auf Fehlverdrahtung
- ttyS2 meldet mit Plank CTS|DSR|CD|RI
- **P2 Handshake geprüft** (per GPIO/devmem + Bus Pirate): RTS1 = PB28 → BP IO6 folgt; BP IO7 (`A 7`/`a 7`) → CTS1 = PB29 folgt.
  P2 führt also TXD/RXD/RTS/CTS/GND. USART1 hat kein DTR/DSR/DCD/RI (nur USART0) – die angezeigten DSR|CD|RI sind Treiber-Standardwerte.
  Gegengeprüft: Datenblatt AT91SAM9G20 (6384DS, „PIO Controller B Multiplexing“): PB28 = RTS1, PB29 = CTS1, PB6/7 = TXD1/RXD1,
  PB8/9 = TXD2/RXD2, PB10/11 = TXD3/RXD3, PB12/13 = TXD5/RXD5, PA31/30 = TXD4/RXD4 (Periph. B).
  Bus Pirate mit Flusskontrolle beschriftet selbst: IO4 = TX, IO5 = RX, **IO6 = CTS (Eingang), IO7 = RTS (Ausgang)**.
  Datenblatt lokal: `datenblaetter/AT91SAM9G20_summary_6384DS.pdf` (Microchip blockiert Direktdownload; Kopie von static.chipdip.ru)
  Für Hardware-Flusskontrolle in Linux fehlt noch im DT: `&usart1 { pinctrl-0 = <&pinctrl_usart1 &pinctrl_usart1_rts &pinctrl_usart1_cts>; }`

### P3 mit Bus Pirate (2026-12-06)
- **P3 = ttyS1 = USART0**: Daten in beide Richtungen OK (`tools/bp_uart_test.py ttyS1`), Bus Pirate 10 mA
  (der frühere Schleifentest mit Brücke Pin 2↔3 lieferte kein Echo – Ursache ungeklärt, durch diesen Test überholt)
- **RTS0 (PB26)**: per US_CR (0xFFFB0000) RTSEN 0x40000 → BP IO6 = 0 V, RTSDIS 0x80000 → 3,3 V (2× reproduziert)
- **CTS0 (PB27)**: BP IO7 `A 7`/`a 7` → PB27-Pinpegel (PIOB_PDSR Bit 27) folgt 1/0 (2× reproduziert); PB29 (P2) bleibt unberührt
  - US_CSR Bit 23 zeigte keine Änderung – Bitposition aus dem Gedächtnis, nicht verifiziert
- DTR0/DSR0/DCD0/RI0 (PB24/PB22/PB23/PB25) sind im Treiber gemuxt, mit der Plank aber nicht testbar (keine BP-IOs dafür) → offen

### Zusammenfassung RS232-Buchsen (2026-12-06)

| Buchse | UART / Linux | Leitungen laut Prozessor-Datenblatt | Pegelwandler | an der Buchse gemessen |
|--------|--------------|--------------------------------------|--------------|------------------------|
| DEBUG (mitte) | DBGU / ttyS0 | TX, RX | MAX3232 | TX, RX (Konsole) |
| P3 | USART0 / ttyS1 | TX, RX, RTS, CTS, **DTR, DSR, DCD, RI** | MAX3243 (3 Treiber / 5 Empfänger = volle DTE) | TX, RX, RTS, CTS |
| P2 | USART1 / ttyS2 | TX, RX, RTS, CTS (USART1/2 haben laut Datenblatt nur RTS/CTS) | MAX3232 | TX, RX, RTS, CTS |

- DTR/DSR/DCD/RI an P3: naheliegend (MAX3243, Treiber hat PB22–PB25 gemuxt), aber **nicht gemessen** → Multimeter/Logic Analyzer an Pin 1/4/6/9
- Weitere UARTs nur TTL: USART2 an #7 (GND/RX/TX), USART3/4/5 an CON4

## Summer / Piezo (2026-12-06)

- **Piezo-Summer an PA26** (= TIOA0, Timer/Counter 0 Ausgang A laut Datenblatt), freigeschaltet über Jumper **BEEP_EN**
- **Passiver** Piezo: Dauer-High/-Low erzeugt nur ein Klicken, Ton braucht eine Frequenz
- Gefunden per Gruppensuche über alle freien GPIOs (`tools/pin_group_toggle.sh`, `tools/pin_buzz.sh`):
  Port A → PA26–29 → PA26/27 → PA26; Gegenprobe PA27 stumm
- PA26 liest im Ruhezustand trotz Pull-up Low → vermutl. Basiswiderstand eines Treibertransistors
- Software-Brummen: `sh tools/pin_buzz.sh A 0x04000000 3` (auf dem Board, devmem-Schleife, ein paar hundert Hz)
- **TC0 (TIOA0) ist NICHT nutzbar**: TCB0 Kanal 0+1 = Linux-Clocksource, Kanal 2 = Clockevent (`tc_clkevt`)
  → kein Hardware-PWM über TIOA0, kein pwm-beeper ohne Umbau der Systemtimer
- **`beep`** (`tools/src/beep.c`, Cross-Build mit `buildroot/output/host/bin/arm-buildroot-linux-gnueabi-gcc -O2`):
  schaltet PA26 über /dev/mem mit Busy-Wait-Timing (CLOCK_MONOTONIC), Aufruf `beep <Hz>:<ms> ...` (0 Hz = Pause),
  setzt PA26 danach wieder auf Eingang. Liegt auf dem Board unter /usr/bin/beep (nur SD, nicht im Overlay).
  Test: C-Dur-Tonleiter `beep 523:300 587:300 659:300 698:300 784:300 880:300 988:300 1047:600` – klingt sauber

## ADC-Leiste AD0–AD3 (2×4, neben Ethernet) – gemessen 2026-12-06

| Pin | Funktion | Pin | Funktion |
|-----|----------|-----|----------|
| 1 (Pfeil) | 3,3 V | 2 | AD0 = PC0, fest am Poti |
| 3 | GND | 4 | AD1 = PC1 = **MCLK 12 MHz zum Codec** (mit Sound-Kernel per Oszi gemessen) |
| 5 | 3,3 V | 6 | AD2 = PC2, ≈ 0 V |
| 7 | GND | 8 | AD3 = PC3, ≈ 3,0 V |

- Muster 3,3 V – Signal – GND – Signal: gedacht für externe Sensoren/Potis
- Frei nutzbar: AD2; AD3 eingeschränkt (wird auf der Platine auf ≈ 3,0 V gezogen – Ursache offen); AD0 = Poti, AD1 = MCLK
- MCLK am Pin 4 bestätigt außerdem: der Codec-Takt liegt auf der Leitung (Sound-Fehlersuche)

## Alle 7 UARTs aktiv (2026-12-06, per TFTP im RAM getestet)

DTS: `&usart2`, `&usart3`, `&uart0`, `&uart1` mit `status = "okay"`; gpio-leds D1–D4 entfernt (Pins = TXD2/RXD2/TXD3/RXD3,
LEDs flackern jetzt bei Datenverkehr, D3-Heartbeat entfällt).

| Linux | UART | Pins | Anschluss | Test |
|-------|------|------|-----------|------|
| ttyS0 | DBGU | PB14/PB15 | DEBUG (RS232) | Konsole |
| ttyS1 | USART0 | PB4/PB5 + Modem | P3 (RS232) | Bus Pirate, Daten+RTS/CTS |
| ttyS2 | USART1 | PB6/PB7 + PB28/PB29 | P2 (RS232) | Bus Pirate, Daten+RTS/CTS |
| ttyS3 | USART2 | PB8/PB9 | #7 GND/RX/TX | Schleife RX↔TX: Echo OK |
| ttyS4 | USART3 | PB10/PB11 | CON4 TXD3/RXD3 | Schleife: Echo OK |
| ttyS5 | USART4 (DT: uart0) | PA31/PA30 | CON4 TXD4/RXD4 | Schleife: Echo OK |
| ttyS6 | USART5 (DT: uart1) | PB12/PB13 | CON4 TXD5/RXD5 | Schleife: Echo OK |

- Aliase serial0..6 kommen aus at91sam9260.dtsi (feste ttyS-Nummern)
- CON4: 6 Signalpins bestätigt; die übrigen 4 Pins (vermutl. GND/3,3 V) noch nicht gemessen
- Pegel CON4/#7: TTL 3,3 V laut Aufdruck/Pins (nicht separat gemessen) – nur TTL-Adapter/Bus-Pirate-IOs anschließen

## JTAG-Test (2026-12-06)
- Bus Pirate 6 an Multi-ICE: IO0=TDI(5), IO1=TMS(7), IO2=TCK(9), IO3=TDO(13), IO4=nTRST(3), VOUT=VTref(1, 3,2 V), GND(4); PSU aus
- `bluetag jtag -c 5` und `-c 5 -d`: „No JTAG devices found“
- Handbetrieb im DIO-Modus (`tools/bp_jtag_idcode.py`, `A/a <pin>` setzen, `@ <pin>` lesen): **IDCODE 0x0792603F** = ARM926EJ-S ✓
- **2026-12-07 Ursache geklärt:** Linux-Idle stoppt den Prozessortakt (PMC, Datenblatt Kap. 25.3); ARM926 synchronisiert TCK mit CLK → bluetag-Flanken gehen verloren.
  Mit beschäftigter CPU (`while :; do :; done &` auf der Konsole) findet Standard-`bluetag jtag -c 5`: TDI=IO0 TDO=IO3 TCK=IO2 TMS=IO1 TRST=IO4, IDCODE 0x0792603F (Atmel).
- **bluetag liest IDCODE unzuverlässig (2026-12-07):** 30 Scans mit beschäftigter CPU → nur 4/30 korrekt, Fehler immer an Bitwechseln (TDO zu spät, TCK-Low-Phase ~40 ns). Mit 1 µs Mindest-Low-Phase (BP-Firmware-Fix, lokal) 30/30. Pinbelegung war immer richtig.
- **`nohlt` löst das Idle-Problem (2026-12-07):** einmalig gebootet mit `setenv bootargs … nohlt` (ohne saveenv) → `/proc/cmdline` enthält nohlt, `top` zeigt 83 % idle, trotzdem `bluetag jtag -c 5` 30/30 mit IDCODE 0x0792603F **ohne Endlosschleife** (BP6-Firmware mit TDO-Settle-Fix #347). Zum Debuggen am laufenden Linux: mit `nohlt` booten.
- **Boot-Fenster gemessen (2026-12-07, ohne nohlt, bluetag in Dauerschleife ab `reboot`):** RomBOOT/U-Boot/Countdown/Kernel-Start bis ~17 s: immer gefunden; 17–20 s (Treiber-Init): gemischt; ab ~20 s (Leerlauf, Login-Prompt bei 24 s): nie mehr (0/123). Skript: Bus-Pirate-Session `boot_window.py`.
- **nSRST (Multi-ICE Pin 15) funktioniert (2026-12-07):** an BP6 IO6, Ruhepegel 3,3 V; DIO `a 6` (~0,2 s Low), dann `@ 6` (loslassen) → Konsole: RomBOOT, U-Boot startet. Damit ist `reset halt` (OpenOCD) möglich.
- **OpenOCD-Weg (Stand 2026-12-07, noch nicht gebaut):** BP5/6 kann OpenOCD noch nicht; Plan: OCD-Untermodus im BP-Binärmodus `legacy4third` (OpenOCD-Treiber `buspirate`). Für dieses Board nötig: `reset halt` über nSRST (funktioniert), TCK nach Reset ≤ ~5 kHz (32-kHz-Takt), feste Rate statt RTCK (`adapter speed 0` aus `board/at91sam9g20-ek.cfg` geht hier nicht). Details in der buspirate-Skill `references/jtag.md`.
- **RTCK (Multi-ICE Pin 11) gemessen 2026-12-07:** BP6 DIO, TCK=IO2 von Hand getaktet, RTCK an IO5 gepollt (20 ms Auflösung, 3 s Timeout): RTCK bleibt konstant 0, Leerlauf wie beschäftigte CPU, obwohl bluetag mit beschäftigter CPU funktioniert → RTCK am Stecker nicht nutzbar (Core-JTAG hat keinen RTCK-Pin; Verbindung zur CPU ungeprüft). Adaptiver Takt an diesem Board daher nicht möglich. Skript: Bus-Pirate-Session, `rtck_measure.py`.
  Langsamer TCK allein (Versuchs-Firmware, 5 kHz) half nicht. Datenblätter/ARM-TRMs in `datenblaetter/`. Nach `bluetag` immer `m hiz` (BP hält Pins sonst getrieben).
- Adapter geprüft: Pitaya-Link (0d28:0204, DAPLink 0254) → „CMSIS-DAP: JTAG not supported“;
  CMSIS-DAP_LU (jixin.pro, c251:f001) → Firmware meldet JTAG, Stecker hat aber nur 3V3/GND/TXD/RXD/5V/SWD/SCL/RST → kein TDI/TDO
- OpenOCD 0.12 installiert, `target/at91sam9g20.cfg` (erwartet _CPUTAPID 0x0792603f)

## USB-Host-Test (2026-12-06)
- Kernel: OHCI (at91_ohci, Full-Speed 12 Mbit/s), usb-storage, HID (Tastatur/Maus/Joystick), cdc-acm.
  Nicht im Kernel: USB-Seriell (FTDI/CH340/CP210x), USB-Netzwerk/WLAN, USB-Audio, Webcam, Bluetooth, Gadget (USB-Device-Port)
- **Host 0 = usb 1-1**, **Host 1 = usb 1-2** (Aufdruck → Kernel-Port); beide gleichzeitig nutzbar
- USB-Stick (090c:1000, 2 GB) an Host 1: erkannt, ro gemountet, Lesen 10 MB in 10,6 s ≈ **1 MB/s**
- Bus Pirate 6 an Host 0: erkannt, cdc_acm → ttyACM0/ttyACM1, dazu usb-storage (sdb, 97,9 MB);
  die Speicher-Kapazität geht kurz darauf auf 0 (verhält sich am Laptop genauso → Bus-Pirate-Verhalten)
- Terminal des Bus Pirate vom Board aus (cat/printf, offenes fd, microcom): **0 Bytes Antwort** – Ursache ungeklärt

## DataFlash aktualisiert (2026-12-06 14:40)
- mtd3 ← `tftp/uImage-ucd` (Build 13:08, Kernel #5): Sound (WM8731 + Patch), Taster S1–S5, **alle 7 UARTs (ttyS0–6)**, **ohne gpio-leds D1–D4**
- sha256 Image = sha256 Flash-Rücklesung = 79281d6b80be8465b2bf5260d6eb915d48511a88fcaf78b9a7a92e2efa9995b0
- Neustart aus DataFlash geprüft: ttyS0–ttyS6, ALSA-Karte 0 (wm8731), gpio-keys vorhanden, keine LEDs in /sys/class/leds
- Ältere Notiz „DataFlash enthält weiterhin den Kernel OHNE Sound“ ist damit überholt

## NAND bestückt, Startproblem durch J1 (2026-12-23)
- **U4 bestückt: Samsung K9F1G08U0B** (128 MB SLC, 3,3 V, TSOP48, Datecode 312; erwartete ID `EC F1 00 95 40`)
- Danach startete das Board nicht mehr: nur `RomBOOT`, dann SAM-BA-Monitor auf DEBUG (115200, `V#` → `v1.5 Mar 12 2008`),
  SDRAMC_CR auf Reset-Wert → AT91Bootstrap lief nie. **Ursache war nicht der NAND**, sondern **Kontaktproblem am Jumper J1**:
  CPU trieb PC11 auf 0 V, an U6 Pin 4 (CS) lagen ≈ 1,7 V (schwebend). J1 neu gesteckt → Board bootet wieder bis zum Login.
- Boot-Reihenfolge des ROM (Datenblatt DS60001516A Kap. 12): Serial-/DataFlash NPCS0 → NPCS1 → NAND → SD → SAM-BA.
  Ein leerer NAND kann den DataFlash-Start also nicht verdrängen.
- Diagnose ohne USB: der SAM-BA-Monitor antwortet auch auf DBGU (`/dev/ttyUSB0`); `tools/samba_probe.py`/`spi_probe.py` laufen damit,
  wenn man den Port anpasst. Im Fehlerfall liefert der DataFlash JEDEC `FF FF FF FF` (eine gültige ID wurde mit dem Skript noch nie gelesen).
- NAND-Read-ID über SAM-BA (CS3, CE = PC14, CLE = A22, ALE = A21 wie Atmel-EK) lieferte nur `FF` – **J3 (neben U4) war dabei offen**;
  Funktion von J3 noch nicht gemessen (Vermutung: CE# des NAND, analog zu J1). U4 Pin 7 (R/B#) und Pin 8 (RE#) = 3,3 V.
- Offen: J3 durchmessen (U4 Pin 9 CE#, Pin 19 WP#, Pin 12/37 VCC), stecken, `NAND:`-Zeile in U-Boot prüfen, NAND im Device Tree aktivieren.
- **J3 gesteckt → U-Boot: `NAND: 128 MiB`**, `nand info`: „NAND 128MiB 3,3V 8-bit, sector size 128 KiB“ – Chip und Lötung funktionieren.
- Kaltstart mit J3 lief bis Linux durch; beim anschließenden `reboot` aber `Verifying Checksum ... Bad Data CRC` (Log `logs/nand_j3_boot.txt`).
  Am U-Boot-Prompt liest der gesamte DataFlash danach nur noch `FF` (auch 0xD0000000), obwohl Sekunden vorher Bootstrap, U-Boot und
  uImage-Header korrekt gelesen wurden → DataFlash fällt **während des Betriebs** aus, gleiches Bild wie beim J1-Kontaktfehler. RAM stabil
  (zwei Kopien identisch, CRC32 76a592a9 = 0x3DE000 × FF).
- Weiter am U-Boot-Prompt: U6 Pin 4 (CS) im Ruhezustand 3,3 V (also verbunden). Von Hand per `mw`/`md` auf SPI0 (CS als GPIO PC11):
  JEDEC `9F` → `FF`, Sekunden später Status `D7` → **`B4`** (gültig für AT45DB321D), danach liest U-Boot wieder korrekt:
  Kernel-Daten-CRC 040c926b = uImage-Header, ganzer Bereich 1e761a78 = `tftp/uImage-ucd` + FF. **Inhalt des DataFlash ist unversehrt.**
  Zwischendurch gesendetes `AB` (Resume from Deep Power-Down) hat nicht sofort gewirkt → eher **Wackelkontakt im CS-/SPI-Pfad (J1)** als Schlafmodus.
- Mit `bootm 0x22000000` aus dem RAM gestartet; unter Linux 6× `head -c 2919627 /dev/mtd3 | sha256sum` über 30 s: immer 79281d6b… (= Soll),
  mtd0 = `backup/part_bootstrap.bin`. Linux erkennt „AT45DB321x … (OTP)“, die JEDEC-ID funktioniert also grundsätzlich.
- PIO_ABSR liegt auf Offset **0x78** (0x70/0x74 = ASR/BSR, nur schreibbar); in U-Boot PIOC_ABSR = 0x800 (PC11 = Peripherie B).
- TODO: J1-Jumper ersetzen oder Stifte fest brücken; Leseschleife laufen lassen und dabei an J1/U6 klopfen.
- **J1 als Ursache bestätigt (Leseschleife mit Summer, 17:20–17:30):** `/tmp/rl.sh` liest 128 KB aus mtd3, vergleicht sha256, piept bei Fehler.
  Beim Bewegen des J1-Jumpers 649 Fehler in ~6,5 min, teils minutenlang nur `FF` (Hash b5a41c375876), teils verfälschte Daten.
  Nach Zurechtbiegen des Jumpers (17:28:54) fehlerfrei. Der Jumper ist damit nur provisorisch – besser Stifte verlöten/Drahtbrücke.

## NAND in Linux (2026-12-23, Kernel #6 per TFTP im RAM)
- NAND vorher in U-Boot komplett gelesen (8 × 16 MB, `nand read` + `crc32`): **alles `FF`, `nand bad` leer** – Chip ist fabrikneu/leer.
- DTS: `&nand_controller` aktiv, `nand-on-flash-bbt` entfernt (Kernel schreibt beim Start nichts), EK-Partitionen ersetzt durch eine
  Partition `nand` (mtd4, 128 MiB). Kernel: `MTD_RAW_NAND`, `MTD_NAND_ATMEL`, `MTD_NAND_ECC_SW_HAMMING` (linux-slim.fragment); UBI/UBIFS noch aus.
- Bootmeldung: `nand: Samsung NAND 128MiB 3,3V 8-bit`, ID 0xEC/0xF1, SLC, Erase 128 KiB, Page 2048, OOB 64; keine Bad Blocks gemeldet.
  Log: `logs/linux_boot_nand.txt`. Build-Log: `logs/buildroot_build_nand.log`.
- `tftp/uImage-ucd` = neuer NAND-Kernel (2954701 Bytes, **nur per TFTP getestet, nicht im DataFlash**);
  `tftp/uImage-ucd-flash-20261206` = Stand im DataFlash (sha256 79281d6b…).
- **DataFlash mtd3: 1 Byte verfälscht** (nach dem J1-Wackeln festgestellt, vorher 17:13 noch korrekt): Offset 0x3bf2c in mtd3
  (Page 977 des Chips) liest stabil 0x48 statt 0xC9 (nur Bits 1→0). Folge: uImage-CRC falsch → **Start aus dem DataFlash scheitert
  mit „Bad Data CRC“**, bis mtd3 neu geschrieben ist. mtd0 (Bootstrap) unverändert.
- **DataFlash mtd3 ← `tftp/uImage-ucd` (Kernel #6 mit NAND), 2026-12-23 ~17:45:** `flashcp` ok, 3× zurückgelesen,
  sha256 42565f63ac8587b113fbc362a209d2b593e78435d5263eb3c9299b93fb040096 = Image. Das verfälschte Byte ist damit überschrieben.
- Eigenständiger Neustart aus dem DataFlash geprüft (`logs/linux_boot_nand_flash.txt`): U-Boot `Verifying Checksum ... OK`,
  Kernel #6, `mtd4 "nand"` vorhanden. TFTP-Server (atftpd) lief dafür auf dem Laptop.
- Offen: J1 dauerhaft verlöten; `docs/BOARD.md` auf NAND/J3 aktualisieren; Nutzung des NAND festlegen (UBI/UBIFS im Kernel aktivieren, Partitionen).

## Root-Dateisystem im NAND (UBI/UBIFS), 2026-12-23 – bisher nur per TFTP getestet
- Ziel: unabhängig von der SD-Karte. NAND-Aufteilung im DTS: `nand-kernel` 8 MiB (mtd4, reserviert/leer), `rootfs` 120 MiB (mtd5, UBI).
- Kernel #7: zusätzlich `MTD_UBI`, `UBIFS_FS`; `tftp/uImage-ucd` = 3076509 Bytes (passt in mtd3, max. 4055040). **Noch nicht im DataFlash** (dort Kernel #6).
- Angelegt aus laufendem System (Root auf SD): `ubiformat -y /dev/mtd5; ubiattach -p /dev/mtd5; ubimkvol /dev/ubi0 -N rootfs -m;
  mount -t ubifs ubi0:rootfs /tmp/ubi; mount --bind / /tmp/src; cp -a /tmp/src/. /tmp/ubi/` → 6 MB belegt, 95 MB frei, 0 Bad Blocks, LEB 129024.
- Start mit Root im NAND (bootargs nur im RAM): `console=ttyS0,115200 root=ubi0:rootfs rootfstype=ubifs ubi.mtd=rootfs rootwait rw`
  → `VFS: Mounted root (ubifs filesystem)`, Login-Prompt. Aufruf: `tools/netboot.py <log> 60 uImage-ucd --wait "--root=ubi0:rootfs rootfstype=ubifs ubi.mtd=rootfs"`.
  Logs: `logs/linux_boot_ubi_sd.txt`, `logs/linux_boot_ubi_nand.txt`.
- U-Boot-Env im DataFlash unverändert (Root = SD). Für dauerhaften NAND-Start fehlen: Kernel #7 nach mtd3, bootargs im Env ändern.

## ✅ Eigenständiger Start mit Root im NAND (2026-12-23 ~18:00)
- mtd3 ← `tftp/uImage-ucd` (Kernel #7, UBI/UBIFS), sha256 9d6dd0549471d5036b13b0195d64268a38358085492d5a2f536b5d122141b3f3, 3× zurückgelesen.
- mtd1 ← `flash/env_nandroot.bin` (sha256 7724ca3d…, 3× zurückgelesen): `bootargs=console=ttyS0,115200 ubi.mtd=rootfs root=ubi0:rootfs rootfstype=ubifs rw`,
  alter Wert als `bootargs_sd`; sonst unverändert. mtd0/mtd2 vor und nach dem Schreiben = Sicherung.
- Neustart ohne Eingriff (`logs/linux_boot_nandroot_standalone.txt`): `Verifying Checksum ... OK`, `VFS: Mounted root (ubifs filesystem)`, SSH ok.
- Rückfall auf SD: am U-Boot-Prompt `setenv bootargs ${bootargs_sd}; boot`. SD-Inhalt = Stand 2026-12-23 17:51.
- Rootfs-Update künftig: im laufenden System Dateien ersetzen (tar über `tools/bssh`), nicht mehr `dd` auf die SD. Ein UBIFS-Image aus Buildroot gibt es noch nicht.
- **J3 = U4 Pin 9 (CE#)**, vom Benutzer per Durchgang gemessen: J3 schaltet das Chip-Select des NAND (wie J1 beim DataFlash).
- **Entscheidung (Benutzer, 2026-12-23): J1 und J3 bleiben Jumper**, werden nicht verlötet (Notausgang SAM-BA / Boot-Wahl bleibt erhalten).
  Bei Startproblemen (nur `RomBOOT`, `Bad Data CRC`, UBIFS-Fehler) zuerst die Jumper prüfen. Kontakttest: Leseschleife mit Summer
  (sha256 über `head -c 131072 /dev/mtd3`, bei Abweichung `beep`), dabei am Jumper wackeln.
- Offen: ggf. Kernel zusätzlich in `nand-kernel` ablegen.

## Rootfs reproduzierbar + Kernel im NAND (2026-12-23 abends)
- `board/ucdragon_defconfig`: Pfade relativ (`$(TOPDIR)/../board/…`), `BR2_ROOTFS_POST_BUILD_SCRIPT` = `board/post-build.sh`
  (baut `tools/src/beep.c` nach `/usr/bin/beep`), UBIFS (LEB 0x1f800, min. I/O 0x800, max. 2048 LEBs) + UBI (PEB 0x20000, Sub-Page 512).
  `make` erzeugt `rootfs.ubi` (8,9 MB). Erster Bau dauerte ~17 min (Host-Werkzeuge für mkfs.ubifs), Log `logs/buildroot_build_ubifs.log`.
- Vergleich laufendes System ↔ `output/target` (md5 aller Dateien): identisch bis auf Laufzeitdateien (`/etc/dropbear/…host_key`,
  `.ash_history`, `seed.credit`, `crond.reboot`) und `/etc/shadow` (anderes Salt). Es gab also keine Handänderungen außer `beep`.
- `tools/write_nand_rootfs.sh`: `rootfs.ubi` per `ubiformat -f` nach mtd `rootfs`, übernimmt den SSH-Host-Schlüssel. Nur möglich, wenn das
  Board NICHT aus dem NAND läuft → `tools/boot_sd.py` (bootargs für SD nur im RAM). Durchgeführt; danach Start aus dem NAND ok, `beep` vorhanden.
  Stolperstein: im Image ist `/etc/dropbear` ein Symlink nach `/var/run/dropbear` → vor dem Kopieren entfernen (im Skript behoben).
- `tools/write_nand_kernel.sh [--dataflash]`: uImage nach mtd `nand-kernel` (`flash_erase` + `nandwrite -p`), Rücklesen per `nanddump`.
  U-Boot 1.3.4 liest den von Linux geschriebenen Kernel fehlerfrei (`nand read 0x22000000 0 0x400000`, crc32 e93e1aa3 = Image) –
  Software-ECC beider Seiten ist also kompatibel.
- Rückfall getestet: `run`-Variable mit `bootm` auf ungültiges Image → „Wrong Image Format“, **Folgebefehle laufen weiter**.
- mtd1 ← `flash/env_nandkernel.bin` (sha256 3c6a1240…, 3× zurückgelesen):
  `bootcmd=nand read 0x22000000 0 0x400000; bootm 0x22000000; cp.b 0xD0042000 0x22000000 0x3DE000; bootm 0x22000000`, alter Wert als `bootcmd_df`.
- Neustart ohne Eingriff (`logs/linux_boot_nandkernel_standalone.txt`): `NAND read … OK`, `Verifying Checksum ... OK`, Root = UBIFS.
  Der Kernel im DataFlash (mtd3, #7, sha256 9d6dd054…) bleibt als Rückfall; bei Kernel-Updates beide schreiben (`--dataflash`).
- Grenze: `bootcmd` liest fest 4 MiB; größere Kernel brauchen ein angepasstes Environment und passen nicht mehr in den DataFlash.

## Watchdog – Ursache der Probe -22 (2026-12-23)
- Linux: `at91_wdt fffffd40.watchdog: watchdog is disabled` → -22. `WDT_MR` (0xFFFFFD44) = 0x00008000 (WDDIS). Das Register ist nach
  einem Reset **nur einmal beschreibbar** → Linux kann den Watchdog nicht mehr einschalten.
- Verursacher: **AT91Bootstrap**, `backup/part_bootstrap.bin` Offset 0x1dc/0x1e0: `mov r3,#0x8000; str r3,[r2,#-699]` (r2 = 0xFFFFFFFF → 0xFFFFFD44).
  In U-Boot 1.3.4 kein Zugriff gefunden.
- Reset-Standard wäre 0x3FFF2FFF: Watchdog an, 16 s, Reset. Bootzeiten ab Reset (gemessen, Kernel aus NAND): U-Boot-Banner 0,6 s,
  Countdown 3,4 s, NAND read 5,6 s, Starting kernel 8,2 s, Kernel startet 12,7 s (XZ-Entpacken ≈ 4,5 s), **WDT-Probe 13,7 s**, Root 14,4 s, Login 19,5 s.
  Ohne Nachtriggern in U-Boot blieben nur 2,3 s Reserve (Rückfallpfad über DataFlash würde es reißen).
- Idee: Bootstrap-Befehl bei 0x1e0 durch NOP ersetzen, in `bootcmd` mit `mw.l 0xFFFFFD40 0xA5000001` nachtriggern, Watchdog im DTS aktivieren,
  BusyBox-`watchdog` als Dienst. Noch nicht umgesetzt (Eingriff in mtd0).

## ✅ Hardware-Watchdog aktiv (2026-12-23 ~19:15)
- Boot-ROM schaltet den Watchdog nur auf dem SAM-BA-Pfad ab (Datenblatt Kap. 12, Schritt 15); beim normalen Start war es der Bootstrap.
- **Rettungsweg zuerst gebaut und getestet:** `tools/samba_dataflash.py` (SPI über SAM-BA-Monitor an DBGU, CS als GPIO PC11, je Seite `0x82` + Rücklesen).
  Im SAM-BA (J1 ab → einschalten → J1 stecken): JEDEC 1f 27 01 00, Bootstrap gelesen = Sicherung; Kopie auf Seiten 8160–8191 (leeres Chipende)
  geschrieben, verglichen, wieder gelöscht (FF). Lesen 16896 Bytes: 4,5 min mit FTDI-Latenz 16 ms, ~1 min mit `latency_timer` = 1.
- **Bootstrap:** `flash/bootstrap_wdt.bin` = Original mit NOP (`e1a00000`) bei 0x1e0; nur Seite 0 über SAM-BA geschrieben, ganzer Bereich verglichen.
  Reset aus dem Monitor: `WFFFFFD00,A5000005#`. Danach in U-Boot `WDT_MR` = 0x3FFF2FFF (läuft).
- **Environment** `flash/env_wdt.bin` (sha256 8149936d…, 3× zurückgelesen): Nachtriggern (`mw.l 0xFFFFFD40 0xA5000001`) in `bootcmd`,
  `bootcmd_df`, `netboot`; neu `wdtoff=mw.l 0xFFFFFD44 0x00008000`. `bootcmd` ist 216 Zeichen lang (Grenze vermutl. 256 – nicht verlängern ohne Test).
- **Linux:** kein Kernel-/DTS-Umbau nötig (Knoten war aktiv). `at91sam9_wdt: enabled (heartbeat=15 sec, nowayout=0)`, `WDT_MR` = 0x1FFF2FFF
  (von Linux gesetzt: 16 s, Reset, kein Idle-Halt). Dienst `board/overlay/etc/init.d/S15watchdog` (`watchdog -t 5 -T 15`), auf dem Board installiert,
  `rootfs.ubi` neu gebaut (noch nicht neu aufgespielt – nicht nötig).
- **Tests:** normaler Neustart ohne Zwischen-Reset; `killall -STOP watchdog` → Reset nach 24,8 s; U-Boot angehalten → Reset nach 12,6 s;
  `RSTC_SR` danach 0x00010200 (Watchdog-Reset). Log `logs/linux_boot_wdt.txt`.
- Werkzeuge schalten den Watchdog bei U-Boot-Sitzungen ab (`uboot.wdt_off`): `uboot.py stop`, `netboot.py`, `boot_sd.py`, `boot_nohlt.py`.
  Von Hand: innerhalb von 16 s `run wdtoff`.
- Bus Pirate: Vout sieht 3,2 V vom Board, aber IO0/IO1/IO4/IO6 (TDI/TMS/nTRST/nSRST) sind offen (per Pull-up-Test) → JTAG derzeit nicht verkabelt.

## Watchdog: Rückfallpfad und hängender Kernel getestet (2026-12-23 abends)
- **Rückfall auf DataFlash-Kernel unter Watchdog:** NAND-Kernel mit 1 verfälschtem Byte (Offset 0x100000) geschrieben, Neustart:
  Countdown 3,5 s · NAND read 5,7 s · `Bad Data CRC` 7,9 s · DataFlash-Kernel geprüft 11,3 s (Kopieren + CRC ≈ 3,4 s) · Starting kernel 11,7 s ·
  Linux übernimmt Watchdog 17,2 s · Login 22,8 s – **kein Zwischen-Reset**. Log `logs/boot_wdt_fallback_dataflash.txt`.
  Danach `tools/write_nand_kernel.sh` → NAND-Kernel wieder korrekt (sha256 9d6dd054… in mtd4 und mtd3).
- **Hängender Kernel:** `devmem 0xFFFFF124 32 0xFFFFFFFF` (AIC_IDCR, alle Interrupts gesperrt) → Konsole tot, **Reset nach 15,9 s**,
  `RSTC_SR` = 0x00010200 (Watchdog), System kommt von selbst hoch. UBIFS meldet beim Start `recovery needed` / `recovery completed` – sauber.
  (`/proc/sysrq-trigger` gibt es im schlanken Kernel nicht.)

## Skripte mit Watchdog-Abschaltung getestet (2026-12-23)
- `tools/uboot.py stop`: hält an, schaltet den Watchdog ab; 25 s am Prompt ohne Reset, `WDT_MR` = 0x00008000.
- `tools/netboot.py` (ohne `--wait`, Root im NAND): DHCP, TFTP (3076509 Bytes), Start bis Login; Linux: „watchdog is disabled“, `S15watchdog`: „nicht aktiv“.
  Log `logs/netboot_wdt_test.txt`. Aufruf für NAND-Root: `tools/netboot.py <log> 45 uImage-ucd "--root=ubi0:rootfs rootfstype=ubifs ubi.mtd=rootfs"`.
- `tools/boot_sd.py`: Start mit Root auf SD (ext4), bleibt ohne Watchdog oben. Log `logs/boot_sd_wdt_test.txt`.
- `tools/boot_nohlt.py`: scheiterte zuerst, weil es eine angemeldete Shell voraussetzte (tippte `reboot` in den Login-Prompt) – meldet sich jetzt
  selbst an; danach ok (`/proc/cmdline` mit `nohlt`).
- Danach normaler Neustart: Watchdog wieder aktiv.

## Reset über Bus Pirate (2026-12-23)
- BP6 IO6 an Multi-ICE Pin 15 (nSRST), Ruhepegel 3,3 V. `tools/bp_reset.py` (prüft erst den Pegel, dann ~0,3 s Low im DIO-Modus, zurück nach HiZ;
  `--messen` nur Pegel). Test: `RomBOOT` erscheint, ein Neustart, Login ~20 s später, `RSTC_SR` = 0x00010400 (RSTTYP 4 = User-Reset),
  Watchdog-Dienst läuft, UBIFS-Recovery sauber. Das Skript braucht ~11 s bis zum Puls (Bus-Pirate-Terminal).
- Übrige BP-Leitungen: IO0/IO1/IO4 offen, IO2 3,2 V. **IO3 steckte vorher fälschlich auf Pin 15 (nSRST)** statt auf Pin 13 (TDO) – daher die 3,3 V –
  und ist jetzt abgezogen (Angabe des Benutzers). JTAG ist nicht verkabelt; vor einem JTAG-Test alle Leitungen neu nach Tabelle stecken. `TODO.md` angelegt (alle offenen Punkte).
- **JTAG neu verkabelt und geprüft (2026-12-23 ~19:55):** BP6 IO0=TDI(5), IO1=TMS(7), IO2=TCK(9), IO3=TDO(13), IO4=nTRST(3), IO6=nSRST(15),
  Vout=VTref(1). Ruhepegel: TDI 2,9 V, TMS 3,0 V, TCK 3,0 V, nTRST 3,2 V, nSRST 3,3 V; TDO 0 V/hochohmig (folgt dem BP-Pull-up).
  `tools/bp_jtag_idcode.py` bei beschäftigter CPU: **IDCODE 0x0792603F** ✓. Danach BP wieder in HiZ.

## Bus Pirate 6 als OpenOCD-Adapter (CMSIS-DAP), 2026-12-23 abends
- **Firmware:** eigener Build `feat/uart-tap` + PR #340 (CMSIS-DAP, upstream noch offen), lokaler Zweig `test/uart-tap-pr340` in
  `~/BusPirate5-firmware`, Abbild `~/bp-builds/bus_pirate6_uarttap8_pr340_20261223.uf2`. Aufgespielt über `$` (Bootloader) + Kopieren aufs Laufwerk.
  Zurück: `bus_pirate6_uarttap8_20261218.uf2`. UART-Tap in der Kombination nicht getestet.
- **Verkabelung (fest im CMSIS-DAP-Modus):** IO2 nTRST(3), IO7 TDI(5), IO5 TMS(7), IO6 TCK(9), IO4 TDO(13), IO3 nSRST(15), Vout(1), GND.
  Ruhepegel gemessen: nTRST 3,2 V, nSRST 3,3 V, TMS/TCK 3,0 V, TDI 2,9 V, TDO 0 V. `tools/bp_reset.py` auf IO3 umgestellt (so noch nicht getestet).
- **Start:** am BP `binmode` → 9 (CMSIS-DAP), danach keine Taste; `openocd -f board/openocd/ucdragon-bp6.cfg -c init -c ucd_connect`.
- **Befunde:**
  - Linux im Leerlauf: Scan-Kette liefert nur Nullen (auch mit Lastschleife auf dem Board), `init` kann die CPU nicht untersuchen →
    `ucd_connect` (Reset, dann `jtag arp_init` + `arp_examine`, solange Boot-ROM/U-Boot laufen).
  - `reset halt` hält per Vector Catch bei PC 0 an, meldet bei 5 kHz aber meist „timed out while waiting for target halted“ (Einlesen dauert
    > 1 s). CPU steht trotzdem → `ucd_reset_halt` wartet mit `wait_halt 5000`. Was wie ein hängendes Board aussah (nur `RomBOOT`), war die
    angehaltene CPU nach dem Ende von OpenOCD.
  - Getestet: Halt bei PC 0, Boot-ROM lesen (0x100000: ea000014 …), `WDT_MR` 0x3FFF2FFF, `RSTC_SR` 0x00010401, `step` → PC 0x58,
    **25 s angehalten ohne Watchdog-Reset**, `resume` → Board startet normal bis Login. Log `logs/openocd_bp6_reset_halt.txt`.
  - `halt` im laufenden U-Boot (PC 0x23f058d8) und `step` ebenfalls ok.
  - Jeder Reset durch OpenOCD erscheint auf der Konsole mit zusätzlichen `RomBOOT`-Zeilen (OpenOCD setzt vor dem eigentlichen Reset die Kette zurück).
- Nicht getestet: GDB, schneller Takt (`ucd_fast`) nach PLL-Start, Anhängen an Linux mit `nohlt`, Flashen über JTAG.

## OpenOCD über BP6: schneller Takt und GDB getestet (2026-12-23 spät)
- **Schneller Takt** (CPU am U-Boot-Prompt angehalten, PLL läuft, Watchdog aus): 64 KiB U-Boot-Code ab 0x23f00000 je 2× gelesen und mit
  `backup/part_uboot.bin` verglichen – **0 Abweichungen** bei 1 MHz (6,8 s, 9,5 KiB/s), 4 MHz (4,0 s, 16 KiB/s), 8 MHz (3,6–3,9 s, 17 KiB/s).
  Schreiben: 16 KiB Zufallsdaten nach 0x22000000 bei 4 MHz (15,6 KiB/s), zurückgelesen identisch, `crc32` in U-Boot nach `resume` gleich.
  → 4 MHz als Arbeitstakt (`ucd_fast`); 8 MHz bringt kaum mehr. Zum Flashen/Laden großer Abbilder ist das zu langsam (3 MB ≈ 3 min).
- **GDB** (`gdb-multiarch` aus dem Firmware-Container `wyatt3arp/buspirate_v5plus`, `--network host`): Register, Disassembly
  (PC 0x23f09944 = Warteschleife auf DBGU-Empfang), Speicher lesen/schreiben, 3× `stepi`, `hbreak` + `continue` trifft, danach läuft
  U-Boot weiter. Log `logs/gdb_bp6_uboot.txt`. Auf dem Laptop selbst ist kein ARM-GDB installiert.
- **Wichtig:** `halt` am U-Boot-Prompt lief ins Leere („Halt timed out“), solange in der OpenOCD-Sitzung noch kein `reset halt`
  gelungen war (auch mit `arm7_9 dbgrq enable`, auch bei 5 kHz). Nach einmal `reset halt` + `resume` klappt `halt` dort sofort.
  ~~Ursache nicht geklärt.~~ **Geklärt, siehe nächster Abschnitt** (der „reset halt“-Schritt war nur zufällig wirksam).

## OpenOCD über BP6: Verbindungsfehler geklärt, DCC-Downloads (2026-12-23 nachts)
- **Ursache der unzuverlässigen Halts:** Startet OpenOCD, während Linux im Leerlauf ist, liefert die Scan-Kette Nullen; die erste
  Untersuchung meldet `Embedded ICE version 0` / `unknown EmbeddedICE version`. Danach funktionieren `halt` und `reset halt` in dieser
  Sitzung nicht mehr verlässlich – auch nicht nach erneutem `arp_examine`. Startete OpenOCD dagegen, während Boot-ROM/U-Boot liefen
  (z. B. weil das Board vom vorigen Versuch noch angehalten war), ging alles. Das erklärt sämtliche Fehlversuche des Abends.
  (Schluss aus dem Muster von ~12 Sitzungen; im OpenOCD-Quelltext nicht nachgelesen.)
- **Abhilfe in `board/openocd/ucdragon-bp6.cfg`:** eigenes `jtag_init`, das vor der ersten Untersuchung nSRST+nTRST pulst → `Embedded ICE
  version 6`. `init` startet das Board damit immer neu; ohne Reset: `-c "set UCD_ATTACH 1"` vor `-f` (nur bei laufender CPU, ungetestet).
  Test aus dem Linux-Leerlauf: `init`, 9 s warten, `halt` → sofort angehalten, ohne vorheriges `reset halt`.
- Takt nach Reset von 5 auf **3 kHz** gesenkt (Grenze 32768 Hz / 6 = 5,4 kHz), `ucd_reset_halt` mit 3 Versuchen und 8 s Wartezeit.
  7 von 7 Verbindungen in Folge beim ersten Versuch (die liefen allerdings alle bei arbeitender CPU, siehe oben).
- **DCC-Downloads** (256 KiB Zufallsdaten nach 0x22000000, 4 MHz, Anfang und Ende zurückgelesen, `crc32` in U-Boot gleich):
  Standard 16,7 s (15,4 KiB/s) · `fast_memory_access` 16,2 s (15,8) · beides 5,7 s (45,1) · nur `dcc_downloads` 6,0 s (42,8 KiB/s).
  `verify_image` 0,2 s. → `arm7_9 dcc_downloads enable` steht jetzt in der Konfiguration. Lesen bleibt bei ~16 KiB/s.

## OpenOCD über BP6: Anhängen an laufendes Linux, Falle beim Beenden (2026-12-23 nachts)
- **Falle:** Nach einer Sitzung mit `reset halt` bleibt der Haltepunkt am Reset-Vektor im Debug-Block scharf (nSRST/Software-Reset
  löschen ihn nicht). Folge: `reboot` unter Linux → „Restarting system“, dann nichts mehr. Per JTAG nachgesehen: CPU angehalten bei
  PC 0 („breakpoint“), `RSTC_SR` 0x00010300 (Software-Reset). Der Watchdog pausiert im Debug-Zustand → Board steht bis zum nächsten
  JTAG-Zugriff oder Aus/Ein. **Der Watchdog schützt in diesem Fall also nicht.**
- **Abhilfe:** `ucd_release` als `pre_shutdown_commands` in der Konfiguration: angehaltene CPU fortsetzen, dann nTRST pulsen.
  nTRST allein gab die angehaltene CPU nicht frei. Geprüft: nach Sitzungsende funktioniert `reboot` aus Linux wieder (2×).
  Gilt nur, wenn OpenOCD ordentlich mit `shutdown` endet – nach `kill -9`/Absturz einmal `openocd -f … -c init -c shutdown`.
- **Anhängen ohne Reset** (`-c "set UCD_ATTACH 1"` vor `-f`, Linux mit `nohlt` über `tools/boot_nohlt.py`): `Embedded ICE version 6`,
  10/10 × `halt` (PC 0xc05eef7c–0xc05eefa8, Leerlaufschleife), 16 KiB Kernelcode ab 0xc0008000 bei 4 MHz gelesen = md5 des auf dem
  Board über `/dev/mem` gelesenen Bereichs, `mdw phys 0x20008000` = e321f0d3 (= `devmem`), `resume`, danach SSH jedes Mal erreichbar.
- **`tools/bp_reset.py` mit IO3 getestet (2026-12-23):** aus HiZ: Reset nach 11,4 s, ein `RomBOOT`, `RSTC_SR` 0x00010400 (User-Reset).
  Aus dem CMSIS-DAP-Binärmodus scheiterte es zuerst (`/dev/ttyACM0` fehlt): Beim Verlassen des Binärmodus meldet sich der BP am USB neu an
  (Kernel-Log: disconnect + neu). Skript wartet das jetzt ab → aus dem CMSIS-DAP-Modus: Reset nach 15,9 s, ok. Der BP steht danach in HiZ;
  für OpenOCD wieder `binmode` → 9.

## U-Boot 1.3.4: Länge von Befehlszeilen ausgemessen (2026-12-24)

Am Prompt mit Testvariablen gemessen (`echo`-Befehle, Watchdog aus):

- **Getippte Zeile: höchstens 255 Zeichen** (`CFG_CBSIZE` = 256). 100 … 255 Zeichen werden vollständig übernommen
  (`setenv t` + 246 Zeichen gespeichert). **Bei 256 Zeichen hängt U-Boot nach Enter** – keine Fehlermeldung, kein Prompt, zweimal
  reproduziert (300 und 256 Zeichen). Da der Watchdog am Prompt abgeschaltet ist, hilft nur ein Reset (`tools/bp_reset.py`).
  → Skripte dürfen nie Zeilen ≥ 256 Zeichen senden.
- **`run` mit einem Befehl von 200/240/244 Zeichen:** läuft vollständig durch.
- **Variablen-Ersetzung:** jeder Einzelbefehl (zwischen `;`) wird nach dem Ersetzen **stillschweigend auf 255 Zeichen gekürzt**
  (`echo ${x}${x}${x}` mit 100 Zeichen je `x` gibt 250 statt 300 aus), die folgenden Befehle laufen weiter. Kein Absturz.
- **Verkettung:** `run a; run b` und `run a b` mit je 200+ Zeichen funktionieren. Das ist der Ausweg, wenn `bootcmd` wächst:
  in Teilvariablen zerlegen (`bootcmd=run boot_nand; run boot_df`).
- Nicht gemessen: eine *gespeicherte* Variable ≥ 256 Zeichen (lässt sich am Prompt nicht eingeben, nur über ein Env-Abbild).
  Im U-Boot-Abbild steht dafür die Meldung `## Command too long!`; die Grenze liegt also vermutlich ebenfalls bei 255.
- Stand: `bootcmd` 216 Zeichen (Reserve 39), `netboot` 189 Zeichen.

## Environment: `bootcmd` zerlegt, `bootdelay` 1 (2026-12-24)

- Neu `tools/mkenv.py`: baut das Environment-Abbild (CRC32 + `name=wert\0…`, 0x4200 Bytes) aus einer Textdatei, prüft je Wert ≤ 255 Zeichen;
  `--zeigen` gibt ein Abbild aus. Gegenprobe: `env_wdt.bin` aus seinem eigenen Inhalt bitgleich nachgebaut.
- `flash/env_split.txt` → `flash/env_split.bin` (sha256 1ea5d3a0…): `bootcmd=run boot_nand; run boot_df`, neu `boot_nand`, `boot_df`
  (ersetzt `bootcmd_df`), `wdt` (Nachtriggern, statt des ausgeschriebenen `mw.l`), `netboot` mit `run wdt`, `bootdelay=1`. Längster Wert: `netboot` 126 Zeichen.
- Vorab im RAM getestet: `boot_nand` mit ungültigem Image → „Wrong Image Format“, `run boot_df` läuft danach an, Linux startet aus dem DataFlash.
  Der Rückfall funktioniert also auch über verschachtelte `run`.
- mtd1 ← `env_split.bin` per `flashcp`, 3× zurückgelesen; mtd0/mtd2 vorher und nachher unverändert.
- Neustart ohne Eingriff (`logs/boot_env_split.txt`), Zeiten ab `RomBOOT`: U-Boot-Banner 0,6 s · Countdown 3,4 s · NAND read 4,2 s ·
  Starting kernel 6,8 s · Kernel startet 11,2 s · Watchdog-Treiber 12,2 s · Root 13,0 s · **Login 18,0 s** (vorher 19,5 s). Ein `RomBOOT`,
  `WDT_MR` = 0x1FFF2FFF, Watchdog-Dienst läuft.
- `tools/uboot.py stop` erwischt das 1-s-Fenster weiterhin (3/3).
- Nicht wiederholt: Rückfall auf den DataFlash-Kernel bei laufendem Watchdog mit dem neuen Environment (Logik im RAM geprüft, Zeiten sind eher kürzer).
- Auffällig: Zwischen Banner (0,6 s) und Countdown (3,4 s) liegen weiter 2,8 s – das ist die Netzwerk-Initialisierung, nächster Punkt der Startzeit.
