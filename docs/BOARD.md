# uCdragon YL-9G20 – Board-Dokumentation

Baseboard **YL-9G20-DEV-V1.1** mit Core-Modul **YL-9G20-CORE-V1.1** (Atmel AT91SAM9G20).
Alles hier ist durch Messung, Test oder Datenblatt belegt – wo nicht, steht es ausdrücklich dabei.
Das ausführliche Protokoll mit allen Zwischenschritten steht in [`NOTIZEN.md`](../NOTIZEN.md).

Stand: 2026-12-06 · Linux 6.19.14 (Buildroot 2026.02.3) · eigener Device Tree [`board/dts/ucdragon-yl9g20.dts`](../board/dts/ucdragon-yl9g20.dts)

---

## Überblick

| Bereich | Stand | Linux |
|---|---|---|
| CPU AT91SAM9G20, 396 MHz, 64 MB SDRAM | läuft | – |
| DataFlash AT45DB321D (4 MB) | Bootloader + Kernel | `/dev/mtd0..3` |
| SD-Karte (Buchse „SD Card B“) | Root-Dateisystem | `/dev/mmcblk0p1` |
| Ethernet (DM9161A, RMII) | DHCP, SSH, NTP | `eth0` |
| 7 serielle Schnittstellen | alle getestet | `ttyS0..6` |
| Taster S1–S5 | Linux-Tasten | `/dev/input/event0` |
| Taster S6 | **erreicht keinen CPU-Eingang** | – |
| LEDs D1–D4 | GPIO **oder** UART-Aktivität (Pins geteilt) – aktueller Kernel: UART-Aktivität | (`/sys/class/leds/d1..4` nur in LED-Variante) |
| Poti / ADC | 10 Bit, 4 Kanäle | `iio:device0` |
| Piezo-Summer | Töne per `beep` | – |
| Audio WM8731 | Treiber + Codec laufen, **am Ausgang noch kein Ton** | ALSA Karte 0 |
| I²C-EEPROM | 0x50, leer | `at24` |
| Echtzeituhr | läuft, **verliert Zeit bei Kaltstart** (Batteriepfad defekt) | `/dev/rtc0` + NTP |
| USB-Host (2× Typ A) | beide Buchsen getestet (Host 0 = usb 1-1, Host 1 = usb 1-2), Full-Speed, Stick ≈ 1 MB/s | `/dev/sdX`, `/dev/ttyACMx`, HID |
| USB-Device | nicht getestet (Gadget-Treiber im Kernel aus) | – |
| Watchdog | Treiber-Probe scheitert (-22) | – |
| NAND (U4) | nicht bestückt | – |

---

## Bauteile

| Ref. | Bauteil | Funktion | Ort |
|---|---|---|---|
| U1 (Core) | AT91SAM9G20 | CPU, Quarz 18,432 MHz | Core oben |
| U2, U3 (Core) | SDRAM (Aufdruck abgeschliffen) | 2× 32 MB | Core oben |
| U4 (Core) | – | NAND-Platz, **unbestückt** | Core oben |
| U6 (Core) | AT45DB321D | SPI-DataFlash 4 MB | Core oben, neben J1 |
| U5 (Core) | I²C-EEPROM ≥ 24C32 | Adresse 0x50, leer | Core, neben JTAG |
| U6 (Base) | Davicom DM9161A (LQFP-48) | Ethernet-PHY | Unterseite, unter dem Core |
| Y1 (Base) | Quarz 25,000 MHz | PHY-Takt | neben U6 |
| U5 (Base) | Oszillator 50,000 MHz | RMII-Referenztakt | neben U6 |
| U2, U3 (Base) | MAX3232ESE | RS232-Wandler 2×TX/RX | Unterseite |
| U4 (Base) | MAX3243CAI | RS232-Wandler 3 Treiber / 5 Empfänger (volle DTE) | Unterseite |
| U10 (Base) | (X)WM8731 (SSOP-28) | Audio-Codec | Unterseite, Ecke Audiobuchse |
| – | passiver Piezo | Summer | rechts unten, Jumper BEEP_EN |

Fotos: [`docs/fotos/`](fotos/) (Ober-/Unterseite, Detailaufnahmen).

---

## Jumper

| Jumper | Funktion |
|---|---|
| **J1** (Core) | DataFlash-Chip-Select. **Gesteckt** = Start aus DataFlash. **Offen** = DataFlash abgehängt → Boot-ROM startet SAM-BA über USB (Notfall-Recovery) |
| **BEEP_EN** | verbindet den Piezo-Treiber mit PA26 |

---

## Anschlüsse und Pinbelegungen

### RS232-Buchsen (SUB-D 9, DTE: TX = Pin 3, RX = Pin 2, GND = Pin 5)

| Buchse | Linux | UART | Leitungen (CPU-Pins) | Pegelwandler | geprüft |
|---|---|---|---|---|---|
| **DEBUG** (mittlere) | ttyS0 | DBGU | TX/RX (PB15/PB14) | MAX3232 | Konsole 115200 8N1 |
| **P3** | ttyS1 | USART0 | TX/RX (PB4/PB5), RTS0 PB26, CTS0 PB27, DTR0 PB24, DSR0 PB22, DCD0 PB23, RI0 PB25 | MAX3243 | Daten, RTS, CTS (Bus Pirate) – DTR/DSR/DCD/RI **nicht gemessen** |
| **P2** | ttyS2 | USART1 | TX/RX (PB6/PB7), RTS1 PB28, CTS1 PB29 | MAX3232 | Daten, RTS, CTS (Bus Pirate) |

- Gegenstelle am PC (ebenfalls DTE) braucht ein **Nullmodem-Kabel** (Pin 2 ↔ 3 gekreuzt).
- USART1 hat laut Datenblatt kein DTR/DSR/DCD/RI. Was Linux dort anzeigt, sind feste Standardwerte des Treibers.
- RTS/CTS von P2 sind im Device Tree noch **nicht** der UART zugeordnet (nur per GPIO getestet).

### TTL-UARTs (3,3 V – nichts mit RS232-Pegel anschließen)

| Leiste | Linux | UART | Pins | geprüft |
|---|---|---|---|---|
| **#7** „GND/RX/TX“ unter der DEBUG-Buchse | ttyS3 | USART2 | TX PB8, RX PB9 | Schleife RX↔TX |
| **CON4** (2×5, neben Image Extend) TXD3/RXD3 | ttyS4 | USART3 | TX PB10, RX PB11 | Schleife |
| CON4 TXD4/RXD4 | ttyS5 | USART4 (DT: `uart0`) | TX PA31, RX PA30 | Schleife |
| CON4 TXD5/RXD5 | ttyS6 | USART5 (DT: `uart1`) | TX PB12, RX PB13 | Schleife |

- Die übrigen 4 Pins von CON4 sind **noch nicht gemessen** (vermutlich GND/3,3 V).
- Achtung: **#7 ist nicht die Debug-Konsole**, obwohl sie direkt darunter sitzt.
- PB8–PB11 sind zugleich die LEDs D1–D4 → **entweder** LEDs **oder** USART2/3 (siehe unten).

### ADC-Leiste AD0–AD3 (2×4, neben Ethernet, Pin 1 = Pfeil)

| Pin | Funktion | Pin | Funktion |
|---|---|---|---|
| 1 | 3,3 V | 2 | **AD0** (PC0) – fest am Poti |
| 3 | GND | 4 | **AD1** (PC1) – zugleich **MCLK 12 MHz** zum Audio-Codec |
| 5 | 3,3 V | 6 | **AD2** (PC2), frei, ≈ 0 V |
| 7 | GND | 8 | **AD3** (PC3), ≈ 3,0 V (auf der Platine hochgezogen, Ursache offen) |

ADC: 10 Bit, Vref 3,3 V, 3,2227 mV pro Schritt. Lesen: `cat /sys/bus/iio/devices/iio:device0/in_voltage0_raw`.
Frei nutzbar ist eigentlich nur AD2 (AD3 eingeschränkt).

### JTAG

| Anschluss | Bemerkung |
|---|---|
| **Multi-ICE** (20-pol., Baseboard, CON1) | ARM-Standard-JTAG – **gemessen** (2026-12-06) |
| **JTAG** (10-pol., Core) | gemessen, eigene Belegung, **Pin 10 = +5 V** |

**Multi-ICE (20-pol.)** – Spannungen gemessen, Belegung entspricht dem ARM-Standard:

| Pin | Signal | gemessen | Core-JTAG | Pin | Signal |
|---|---|---|---|---|---|
| 1 | VTref | 3,3 V | – | 2 | Vsupply 3,3 V (nicht zum Core-JTAG) |
| 3 | nTRST | wie erwartet | 7 | 4 | GND |
| 5 | TDI | wie erwartet | 6 | 6 | GND |
| 7 | TMS | wie erwartet | 5 | 8 | GND |
| 9 | TCK | wie erwartet | 8 | 10 | GND |
| 11 | RTCK | wie erwartet | – | 12 | GND |
| 13 | TDO | wie erwartet | 3 | 14 | GND |
| 15 | nSRST | wie erwartet | – (Weg zum RESET-Taster ungeprüft) | 16 | GND |
| 17 | DBGRQ | wie erwartet | – | 18 | GND |
| 19 | DBGACK | wie erwartet | – | 20 | GND |

**Core-JTAG (10-pol.)** – per Durchgang zur Multi-ICE und Spannungsmessung:

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | 3,3 V | 2 | 3,3 V |
| 3 | TDO | 4 | **0 V, aber kein GND** – vermutl. JTAGSEL (interner Pull-down), nicht belegt |
| 5 | TMS | 6 | TDI |
| 7 | nTRST | 8 | TCK |
| 9 | GND | 10 | **+5 V** (gemessen 5,0002 V) – **nicht mit 3,3-V-Signalen verbinden!** |

**Funktionstest (2026-12-06):** IDCODE über Multi-ICE mit Bus Pirate 6 (DIO-Modus, Bit-Banging, `tools/bp_jtag_idcode.py`)
gelesen: **`0x0792603F`** = ARM926EJ-S (Teil 0x7926, Hersteller 0x01F) – TCK/TMS/TDI/TDO/nTRST funktionieren.
`bluetag jtag` des Bus Pirate fand das Gerät nicht (auch nicht mit `-d`), Ursache unbekannt.

Für volles Debugging: OpenOCD 0.12 mit `target/at91sam9g20.cfg` + JTAG-fähigem Adapter (FT2232H, J-Link).
Ungeeignet, da nur SWD am Stecker: Pitaya-Link (DAPLink v0254, Firmware ohne JTAG) und „CMSIS-DAP_LU“ (jixin.pro,
c251:f001 – Firmware kann JTAG, aber kein TDI/TDO am Stecker). Der ARM926EJ-S hat kein SWD.

### Noch nicht vermessen

| Anschluss | Vermutung |
|---|---|
| **Image Extend** (unbestückt) | Kamera-Schnittstelle ISI (ISI_D0–7 = PB20–27, PCK/VSYNC/HSYNC/MCK = PB28–31, D8–11 = PB10–13) – kollidiert mit USART0-Modemleitungen, RTS1/CTS1 und USART3/5 |
| **BUS Extend** | Adress-/Datenbus des Prozessors |
| USB-Device (Typ B) | nicht getestet (Gadget-Treiber im Kernel aus) |
| blaue Audiobuchse | vermutlich Line-In; am Ausgang ist bisher kein Ton messbar |

---

## Bedienelemente

### Taster

| Taster | Pin | Linux | Bemerkung |
|---|---|---|---|
| S1 | PC6 | BTN_1 | |
| S2 | PC7 | BTN_2 | |
| S3 | PC4 | BTN_3 | Bootloader lässt PC4 auf Peripherie – Device Tree schaltet auf GPIO |
| S4 | PC10 | BTN_4 | wie S3 |
| S5 | PB19 | BTN_5 | |
| S6 | – | – | schaltet gegen GND, Leitung endet an Core-Leiste **J2D Pin 180**, ≈ 1 V / 35 kΩ, an keinem CPU-Pin sichtbar |

Alle active-low, interner Pull-up, Zuordnung identisch mit der Originalfirmware. Test: `evtest /dev/input/event0`.

### LEDs (Reihe neben dem Batteriehalter, alle active-low)

| LED | Pin | geteilt mit |
|---|---|---|
| D1 | PB8 | TXD2 |
| D2 | PB9 | RXD2 |
| D3 | PB10 | TXD3 (Originalfirmware: Heartbeat) |
| D4 | PB11 | RXD3 |

Mit aktivem USART2/3 flackern die LEDs bei Datenverkehr und sind nicht als `gpio-leds` verfügbar.

### Summer

- **Passiver Piezo an PA26**, Jumper **BEEP_EN**. Dauerpegel erzeugt nur ein Klicken, ein Ton braucht eine Frequenz.
- PA26 ist zwar TIOA0, aber Timer-Block 0 ist der Linux-Systemtimer → kein Hardware-PWM.
- Töne mit [`tools/src/beep.c`](../tools/src/beep.c) (GPIO über `/dev/mem`, genaues Timing):
  `beep 523:300 587:300 659:300 698:300 784:300 880:300 988:300 1047:600` (Hz:ms, 0 Hz = Pause).

---

## I²C (i2c-gpio, PA23 = SDA, PA24 = SCL → `/dev/i2c-1`)

| Adresse | Gerät |
|---|---|
| 0x50 | EEPROM auf dem Core (leer) |
| 0x1b | WM8731 – **nur beschreibbar** (`i2cdetect -r` findet ihn nie, `-q` schon) und **antwortet nur mit laufendem MCLK** |

---

## Audio (WM8731, U10)

Anbindung wie beim Atmel-Evaluationsboard: I²C 0x1b, Audio-Daten über SSC0 (PB16 TK0 → BCLK, PB17 TF0 → DACLRC, PB18 TD0 → DACDAT),
MCLK = PCK0 auf PC1 (12 MHz). Pinbelegung des Codecs (SSOP-28): DBVDD 1, BCLK 3, DACDAT 4, DACLRC 5, HPVDD 8, LHPOUT 9, RHPOUT 10,
LOUT 12, ROUT 13, AVDD 14, VMID 16, MODE 21 (0 V = I²C), CSB 22 (High → 0x1b), SDIN 23, SCLK 24, XTI/MCLK 25, DCVDD 27.

- Kernel: ALSA/ASoC + `SND_AT91_SOC_SAM9G20_WM8731` + Patch
  [`board/patches/linux/0001-…`](../board/patches/linux/) (MCLK ab Probe an, sonst „Failed to issue reset: -6“).
- Gemessen: Versorgung ok, MODE = 0 V, CSB = 1,86 V, MCLK 12 MHz liegt an.
- `aplay` läuft (48 kHz), Register plausibel – **trotzdem kein Ton** an der blauen Buchse.
  Nächster Schritt: Oszi an U10 Pin 3/5 (BCLK/DACLRC), 4 (DACDAT), 9/12 (Ausgänge).
- Mixer: `amixer sset "Output Mixer HiFi" on; amixer sset Master -- -30dB`. `speaker-test` fehlt → WAV abspielen.

---

## Speicher und Boot

**Startkette:** Boot-ROM → AT91Bootstrap → U-Boot 1.3.4 (2008) → Linux 6.19 → Root-FS auf SD.

**DataFlash AT45DB321D** an SPI0 **NPCS1 (PC11)**, 528-Byte-Pages, in U-Boot ab 0xD0000000:

| Bereich | Offset | Größe | Linux |
|---|---|---|---|
| AT91Bootstrap | 0x000000 | 0x4200 | mtd0 (ro) |
| U-Boot-Environment | 0x004200 | 0x4200 | mtd1 |
| U-Boot | 0x008400 | 0x39C00 | mtd2 (ro) |
| Kernel (uImage mit angehängtem DTB) | 0x042000 | 0x3DE000 (3,9 MB) | mtd3 |

**U-Boot-Environment** (aktuell):
```
bootcmd=cp.b 0xD0042000 0x22000000 0x3DE000; bootm 0x22000000
bootargs=console=ttyS0,115200 root=/dev/mmcblk0p1 rootwait rw
netboot=setenv autoload no; dhcp; setenv serverip 10.10.1.178; tftpboot 22000000 uImage-ucd; bootm 22000000
ethaddr=02:9a:20:00:00:01
```
Die Original-MAC 11:22:33:44:55:66 war eine Multicast-Adresse (kein Netzwerk möglich).
U-Boot 1.3.4 lässt `ethaddr` nicht ändern → Environment direkt in den DataFlash geschrieben.

**SD-Karte:** Buchse **„SD Card B“ = MCI-Slot A** (PA6–PA11), ohne Karten-Erkennungs-Pin (Polling).
„SD Card A“ liegt vermutlich auf MCI-Slot B (PA0–PA5 = SPI0) und wird nicht genutzt.

**Sicherung der Originalfirmware:** `backup/` (nur lokal, im Repo nur die Prüfsummen).

**Notfall:** J1 abziehen → SAM-BA über USB (`/dev/ttyACM0`), danach J1 stecken.

---

## Bedienung

| Aufgabe | Befehl |
|---|---|
| SSH | `tools/bssh [befehl]` (Board 10.0.0.190, Login root/root) |
| serielle Konsole | 115200 8N1 an DEBUG, Nullmodem; `tools/shell.py "<befehl>"` |
| Kernel + DTB bauen | `cd buildroot && make` → `tools/build_dtb.sh` → `tftp/uImage-ucd` |
| Kernel testweise per TFTP (nur RAM) | `tools/netboot.py <log> 90 uImage-ucd --wait --root=/dev/mmcblk0p1`, dann Board neu starten |
| Kernel in DataFlash schreiben | `cat tftp/uImage-ucd \| tools/bssh "cat > /tmp/uImage && flashcp -v /tmp/uImage /dev/mtd3"` |
| Pins beobachten | `tools/gpio_watch.sh` (auf dem Board) |
| UART-Schleifentest | `tools/uart_loop.sh` (über ttyS), `tools/uart_pin_loop.sh` (per GPIO) |
| Bus Pirate 6 ↔ Board | `tools/bp_uart_test.py ttySx` (Bibliothek `tools/bplib.py`) |

TFTP-Server: `sudo atftpd --daemon --no-fork --bind-address 10.10.1.178 --user feig.feig --logfile - tftp/`

---

## Offene Punkte

1. **Audio-Ausgang** stumm → Takte/Daten/Ausgänge an U10 mit dem Oszi verfolgen.
2. **Echtzeituhr**: Backup-Versorgung aus der CR1220 kommt nicht an (Batteriepfad zum Core durchmessen).
3. **S6**: Leitung endet an J2D Pin 180 ohne CPU-Verbindung – nur per Drahtbrücke an einen freien GPIO nutzbar.
4. **Image Extend, BUS Extend, restliche CON4-Pins** vermessen (Logic Analyzer).
5. ~~JTAG~~ ✓ Pins funktionieren (IDCODE gelesen). Später evtl.: Debugging mit OpenOCD – geeignet wäre FT2232H, J-Link oder
   Bus Pirate v3 (OpenOCD-Treiber `buspirate`); XGecu T48 nicht (kein OpenOCD-Support). Klein offen: Core-JTAG Pin 4, nSRST-Weg.
6. **USB**: Host-Buchsen ✓; USB-Device (Gadget) testen; Kernel-Treiber für USB-Seriell/-Netzwerk bei Bedarf ergänzen.
7. **Watchdog** (Probe -22).
8. ~~Kernel im DataFlash~~ ✓ (Sound + 7 UARTs, ohne LEDs, 2026-12-06); offen: RTS1/CTS1 im Device Tree eintragen.
9. `beep` ins Rootfs-Overlay aufnehmen; absolute Pfade in `board/ucdragon_defconfig` relativ machen.
