# uCdragon YL-9G20 – Board-Dokumentation

Baseboard **YL-9G20-DEV-V1.1** mit Core-Modul **YL-9G20-CORE-V1.1** (Atmel AT91SAM9G20).
Alles hier ist durch Messung, Test oder Datenblatt belegt – wo nicht, steht es ausdrücklich dabei.
Das ausführliche Protokoll mit allen Zwischenschritten steht in [`NOTIZEN.md`](../NOTIZEN.md).

Stand: 2026-12-23 · Linux 6.19.14 (Buildroot 2026.02.3) · eigener Device Tree [`board/dts/ucdragon-yl9g20.dts`](../board/dts/ucdragon-yl9g20.dts)

---

## Überblick

| Bereich | Stand | Linux |
|---|---|---|
| CPU AT91SAM9G20, 396 MHz, 64 MB SDRAM | läuft | – |
| DataFlash AT45DB321D (4 MB) | Bootloader + Rückfall-Kernel | `/dev/mtd0..3` |
| NAND K9F1G08U0B (128 MB SLC, U4) | **Kernel + Root-Dateisystem** (UBI/UBIFS) | mtd4 `nand-kernel`, `ubi0:rootfs` auf mtd5 |
| SD-Karte (Buchse „SD Card B“) | Rückfall-Root (Stand 2026-12-23), sonst frei | `/dev/mmcblk0p1` |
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
| Watchdog | **aktiv** (Hardware, 16 s): Bootstrap lässt ihn laufen, U-Boot triggert im `bootcmd`, Linux übernimmt | `/dev/watchdog`, Dienst `S15watchdog` |

---

## Bauteile

| Ref. | Bauteil | Funktion | Ort |
|---|---|---|---|
| U1 (Core) | AT91SAM9G20 | CPU, Quarz 18,432 MHz | Core oben |
| U2, U3 (Core) | SDRAM (Aufdruck abgeschliffen) | 2× 32 MB | Core oben |
| U4 (Core) | Samsung K9F1G08U0B (TSOP48) | NAND 128 MB SLC, 3,3 V – **nachbestückt 2026-12-23** | Core oben |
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
| **J1** (Core) | DataFlash-Chip-Select. **Gesteckt** = Start aus DataFlash. **Kontakt war 2026-12-23 unzuverlässig** (Board blieb in SAM-BA, Lesefehler, 1 Byte im Kernel verfälscht) → bei Startproblemen zuerst J1 prüfen (bleibt bewusst ein Jumper, Entscheidung 2026-12-23). **Offen** = DataFlash abgehängt → Boot-ROM startet SAM-BA über USB (Notfall-Recovery) |
| **J3** (Core, neben U4) | NAND freischalten: **gesteckt** = NAND erreichbar (U-Boot `NAND: 128 MiB`), offen = Chip antwortet nicht. J3 führt zu **U4 Pin 9 (CE#)** – Chip-Select des NAND, Gegenstück zu J1 (vom Benutzer gemessen 2026-12-23) |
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

#### Doppelbelegung der CON4-Pins (Datenblatt DS60001516A, Tab. 9-2/9-3)

| CON4 | Pin | Peripherie A | Peripherie B | auf dem Board zusätzlich |
|---|---|---|---|---|
| TXD3 | PB10 | **TXD3** | ISI_D8 | **LED D3** |
| RXD3 | PB11 | **RXD3** | ISI_D9 | **LED D4** |
| TXD4 | PA31 | SCK0 (Takt USART0) | **TXD4** | – |
| RXD4 | PA30 | SCK2 (Takt USART2) | **RXD4** | – |
| TXD5 | PB12 | **TXD5** | ISI_D10 | – |
| RXD5 | PB13 | **RXD5** | ISI_D11 | – |

- Jeder Pin ist außerdem als GPIO nutzbar.
- USART4 liegt auf **Peripherie B**. Solange USART4 aktiv ist, fehlen SCK0/SCK2, USART0 und USART2 laufen dann nur asynchron (für RS232 egal).
- ISI_D8–D11 sind die oberen Bits der Kamera-Schnittstelle. Eine 8-Bit-Kamera braucht sie nicht, erst 10/12 Bit kollidiert mit USART3/5. Wie „Image Extend“ belegt ist, ist noch offen.

#### Was die Pins können

- **GPIO** (`gpiochip`/libgpiod): Ein-/Ausgang, Schmitt-Trigger-Eingang, interner Pull-up 40–190 kΩ (typ. 75 kΩ),
  **kein** Pull-down; Multi-Drive (Open-Drain, z. B. für Busse mit externem Pull-up); Glitch-Filter am Eingang.
- **Interrupt**: Pegelwechsel-Interrupt auf jedem Pin. Der SAM9G20 kennt nur „beide Flanken“; nur steigende oder nur fallende Flanke filtert die Software.
- **Elektrisch**: 3,3 V (VDDIOP), V_IL ≤ 0,8 V, V_IH ≥ 2 V, max. **8 mA** je Pin, **nicht 5-V-tolerant**.
- **USART-Funktionen** (nur TXD/RXD herausgeführt): normales UART, IrDA, Manchester. RS485 mit automatischer
  Richtungsumschaltung braucht RTS, das an CON4 nicht anliegt.
- **Bit-Banging** per Linux-Treiber: `i2c-gpio`, `spi-gpio`, `w1-gpio` (1-Wire), `pwm-gpio` (Software-PWM, ungenau),
  `gpio-keys`, `gpio-leds`, `rotary-encoder`.
- **Nicht möglich**: Hardware-PWM, Timer-I/O (TIOA/B) und ADC liegen nicht auf diesen Pins.

### ADC-Leiste AD0–AD3 (2×4, neben Ethernet, Pin 1 = Pfeil)

| Pin | Funktion | Pin | Funktion |
|---|---|---|---|
| 1 | 3,3 V | 2 | **AD0** (PC0) – fest am Poti |
| 3 | GND | 4 | **AD1** (PC1) – zugleich **MCLK 12 MHz** zum Audio-Codec |
| 5 | 3,3 V | 6 | **AD2** (PC2), frei, ≈ 0 V |
| 7 | GND | 8 | **AD3** (PC3), ≈ 3,0 V (auf der Platine hochgezogen, Ursache offen) |

ADC: 10 Bit, Vref 3,3 V, 3,2227 mV pro Schritt. Lesen: `cat /sys/bus/iio/devices/iio:device0/in_voltage0_raw`.
Frei nutzbar ist eigentlich nur AD2 (AD3 eingeschränkt).

#### Doppelbelegung der ADC-Pins (Datenblatt DS60001516A, Tab. 9-4)

| Pin | Peripherie A | Peripherie B | Analog | auf dem Board | nutzbar |
|---|---|---|---|---|---|
| PC0 | – | SCK3 (Takt USART3) | AD0 | **Poti** fest verdrahtet | nur als Poti-Eingang |
| PC1 | – | **PCK0** | AD1 | **MCLK → WM8731** (XTI) | **belegt**, solange Audio läuft |
| PC2 | – | PCK1 (2. Taktausgang) | AD2 | frei | ADC, GPIO oder Taktausgang |
| PC3 | – | SPI1_NPCS3 | AD3 | hochgezogen (≈ 3,0 V, Ursache offen) | nur Quellen, die den Pull-up überstimmen |

- Die Pins werden aus VDDANA (3,3 V) versorgt. Als GPIO gelten dieselben Werte wie oben (Pull-up, 8 mA, nicht 5-V-tolerant).
- AD1 als ADC-Eingang würde den Codec-Takt kurzschließen. Ohne Audio wäre PC1 frei, der WM8731 hängt aber trotzdem an XTI.
- Am Poti (AD0) kann eine externe Quelle an der Leiste nur gegen den Schleifer arbeiten. Für eigene Messungen deshalb AD2 nehmen.
- Wer mehr Analogeingänge braucht, schließt einen externen ADC an, z. B. über I²C (`/dev/i2c-1`) oder `spi-gpio`.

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
| 11 | RTCK | **bleibt 0 V** – folgt TCK nicht, auch nicht bei beschäftigter CPU (BP6-Messung 2026-12-07); vermutl. nicht zur CPU geführt | – | 12 | GND |
| 13 | TDO | wie erwartet | 3 | 14 | GND |
| 15 | nSRST | 3,3 V Ruhe; **Low-Puls löst Board-Reset aus** (BP6-Test 2026-12-07, RomBOOT ~0,3 s nach Loslassen) | – | 16 | GND |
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
`bluetag jtag` des Bus Pirate findet das Gerät **nur, wenn die CPU beschäftigt ist** (z. B. `while :; do :; done &`): im Linux-Idle stoppt der PMC den Prozessortakt (Datenblatt Kap. 25.3), der ARM926 synchronisiert TCK mit diesem Takt → Flanken gehen verloren. Verifiziert 2026-12-07: Pinout TDI=IO0 TDO=IO3 TCK=IO2 TMS=IO1 TRST=IO4, IDCODE 0x0792603F. **Lösung (verifiziert 2026-12-07): Kernel mit `nohlt` booten** — dann findet `bluetag` das Gerät auch im Leerlauf (30/30). RTCK (Pin 11) liegt nicht an, adaptiver Takt ist hier nicht möglich.

Für volles Debugging: OpenOCD 0.12 mit `target/at91sam9g20.cfg` + JTAG-fähigem Adapter (FT2232H, J-Link).
Ungeeignet, da nur SWD am Stecker: Pitaya-Link (DAPLink v0254, Firmware ohne JTAG) und „CMSIS-DAP_LU“ (jixin.pro,
c251:f001 – Firmware kann JTAG, aber kein TDI/TDO am Stecker). Der ARM926EJ-S hat kein SWD.

### Noch nicht vermessen

| Anschluss | Vermutung |
|---|---|
| **Image Extend** (unbestückt) | Kamera-Schnittstelle ISI (ISI_D0–7 = PB20–27, PCK/VSYNC/HSYNC/MCK = PB28–31, D8–11 = PB10–13) – kollidiert mit USART0-Modemleitungen, RTS1/CTS1 und USART3/5 |
| **BUS Extend** (2×25, 2 mm, direkt unter Core-Leiste J2B) | Adress-/Datenbus des Prozessors, vermutlich J2B 1:1 – siehe unten |
| USB-Device (Typ B) | nicht getestet (Gadget-Treiber im Kernel aus) |
| blaue Audiobuchse | vermutlich Line-In; am Ausgang ist bisher kein Ton messbar |

#### Port C / Speicherbus – Registerstand (2026-12-13, laufendes Linux)

| Register | Wert | Bedeutung |
|---|---|---|
| SDRAMC_CR `0xFFFFEA08` | `0xA6339379` | **32-Bit-Bus** (DBW = 0), 9 Spalten, 13 Zeilen, 4 Bänke, CAS 3 → 64 MB |
| EBI_CSA `0xFFFFEF1C` | `0x0001000A` | CS1 = SDRAM, CS3 = NAND (Chip nicht bestückt), **VDDIOM = 3,3 V** |
| PIOC_PSR `0xFFFFF808` | `0x0000FFDD` | PC0–PC15 GPIO außer PC1, PC5; PC16–PC31 Peripherie |
| PIOC_OSR `0xFFFFF818` | `0x00004800` | Ausgänge: PC11, PC14 |
| PIOC_ABSR `0xFFFFF870` | `0x00004802` | PC1 = Peripherie B (PCK0), sonst A |
| PIOC_PDSR `0xFFFFF83C` | `0xFFFFFFDB` | alles High außer PC2, PC5 |

| Pin | belegt durch | frei? |
|---|---|---|
| PC0 | Poti (AD0) | nein |
| PC1 | PCK0 = MCLK WM8731 | nein |
| PC2 | AD2 | ja (ADC-Leiste) |
| PC3 | AD3, hochgezogen | eingeschränkt |
| PC4, PC6, PC7, PC10 | Taster S3, S1, S2, S4 | nein (damit auch TIOB1/2, CTS3 weg) |
| PC5 | A24 (Peripherie A, vom Bootloader gesetzt, Ausgang Low) | vermutlich frei |
| PC8 | – (NCS4 / RTS3 / GPIO) | vermutlich frei |
| PC9 | – (NCS5 / TIOB0 = Timer-Ausgang / GPIO) | vermutlich frei |
| PC11 | Chip-Select DataFlash (SPI0 NPCS1) | **nein** |
| PC12, PC13 | – (IRQ0 / FIQ / GPIO) | vermutlich frei |
| PC14 | NANDCS, von U-Boot als Ausgang gesetzt (NAND fehlt) | vermutlich frei |
| PC15 | – (NWAIT / IRQ1 / GPIO) | vermutlich frei |
| PC16–PC31 | **SDRAM D16–D31** | **nein – tabu** |

- PC4–PC31 hängen an VDDIOM: max. **2 mA** Ausgangsstrom, Pull-up 140–450 kΩ (schwächer als Port A/B).
- Ob und wo PC5, PC8, PC9, PC12–PC15 an BUS Extend liegen, ist **noch nicht gemessen**
  (`tools/gpio_watch.sh` starten, Leistenpins einzeln über 1 kΩ an GND; nie an D0–D31/A0–A22).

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

**Startkette:** Boot-ROM → AT91Bootstrap → U-Boot 1.3.4 (2008) (beide aus dem DataFlash) → Linux 6.19 aus dem NAND, bei Fehler aus dem DataFlash → Root-FS im NAND (UBIFS). Die SD-Karte wird nicht mehr gebraucht.

**DataFlash AT45DB321D** an SPI0 **NPCS1 (PC11)**, 528-Byte-Pages, in U-Boot ab 0xD0000000:

| Bereich | Offset | Größe | Linux |
|---|---|---|---|
| AT91Bootstrap | 0x000000 | 0x4200 | mtd0 (ro) |
| U-Boot-Environment | 0x004200 | 0x4200 | mtd1 |
| U-Boot | 0x008400 | 0x39C00 | mtd2 (ro) |
| Kernel (uImage mit angehängtem DTB) | 0x042000 | 0x3DE000 (3,9 MB) | mtd3 |

**U-Boot-Environment** (aktuell):
```
bootcmd=run boot_nand; run boot_df
boot_nand=run wdt; nand read 0x22000000 0 0x400000; run wdt; bootm 0x22000000
boot_df=run wdt; cp.b 0xD0042000 0x22000000 0x3DE000; run wdt; bootm 0x22000000
wdt=mw.l 0xFFFFFD40 0xA5000001        (Watchdog nachtriggern)
wdtoff=mw.l 0xFFFFFD44 0x00008000
bootdelay=1
bootargs=console=ttyS0,115200 ubi.mtd=rootfs root=ubi0:rootfs rootfstype=ubifs rw
bootargs_sd=console=ttyS0,115200 root=/dev/mmcblk0p1 rootwait rw
netboot=setenv autoload no; dhcp; setenv serverip 10.10.1.178; tftpboot 22000000 uImage-ucd; bootm 22000000
ethaddr=02:9a:20:00:00:01
```
Die Original-MAC 11:22:33:44:55:66 war eine Multicast-Adresse (kein Netzwerk möglich).
U-Boot 1.3.4 lässt `ethaddr` nicht ändern → Environment direkt in den DataFlash geschrieben.

**NAND K9F1G08U0B** (CS3, CE = PC14, R/B = PC13, Software-ECC, 0 Bad Blocks am 2026-12-23):

| Bereich | Offset | Größe | Linux |
|---|---|---|---|
| nand-kernel | 0x0000000 | 8 MiB | mtd4 – Kernel (uImage roh ab Offset 0; U-Boot liest 4 MiB) |
| rootfs | 0x0800000 | 120 MiB | mtd5 – UBI, Volume `rootfs` (UBIFS, 106 MB nutzbar) |

Scheitert `bootm` mit dem NAND-Kernel (Prüfsumme), läuft `bootcmd` weiter und startet den Kernel aus dem DataFlash (getestet 2026-12-23).
Start von der SD-Karte (Rettungssystem): `tools/boot_sd.py` bzw. am U-Boot-Prompt `setenv bootargs ${bootargs_sd}; boot`.
Environment-Abbild: `flash/env_split.bin`, gebaut mit `tools/mkenv.py` aus `flash/env_split.txt` (Vorgänger: `env_wdt.bin`, `env_nandkernel.bin`, `env_nandroot.bin`, `env_sdboot.bin`).

**Watchdog** (seit 2026-12-23): Der Original-Bootstrap schaltete ihn ab (`WDT_MR` ist je Reset nur einmal beschreibbar, Linux kam zu spät).
Im DataFlash liegt jetzt `flash/bootstrap_wdt.bin` (4 Bytes bei 0x1e0 durch NOP ersetzt; Original: `backup/part_bootstrap.bin`).
- Ab Reset laufen 16 s. `bootcmd` triggert vor jedem längeren Schritt nach, Linux übernimmt etwa 5,5 s nach `bootm`
  (`at91sam9_wdt: enabled`), ab `S15watchdog` bedient ihn `watchdog -t 5 -T 15`.
- **Am U-Boot-Prompt setzt das Board nach spätestens 16 s zurück.** Für Handarbeit sofort `run wdtoff` eingeben
  (schaltet den Watchdog bis zum nächsten Reset ab; Linux meldet dann „watchdog is disabled“).
  `tools/uboot.py stop`, `netboot.py`, `boot_sd.py`, `boot_nohlt.py` machen das selbst. `tools/dump_dataflash.py` vorher `uboot.py stop`.
- Getestet: Dienst eingefroren → Reset nach 25 s; U-Boot angehalten → Reset nach 13 s; `RSTC_SR` (0xFFFFFD04) zeigt danach RSTTYP 2 = Watchdog.

**SD-Karte:** Buchse **„SD Card B“ = MCI-Slot A** (PA6–PA11), ohne Karten-Erkennungs-Pin (Polling).
„SD Card A“ liegt vermutlich auf MCI-Slot B (PA0–PA5 = SPI0) und wird nicht genutzt.

**Sicherung der Originalfirmware:** `backup/` (nur lokal, im Repo nur die Prüfsummen).

**Notfall:** J1 abziehen, einschalten → SAM-BA (antwortet auf DEBUG `/dev/ttyUSB0` und über USB), danach J1 stecken.
Dann `tools/samba_dataflash.py` (id / read / verify / write / erase) – schreibt den DataFlash direkt über das Boot-ROM, getestet 2026-12-23.
Original-Bootstrap zurück: `tools/samba_dataflash.py write 0 backup/part_bootstrap.bin` (≈ 2,5 min mit Rücklesen).
Tempo: `echo 1 | sudo tee /sys/bus/usb-serial/devices/ttyUSB0/latency_timer` (sonst ~10× langsamer).

---

## Bedienung

| Aufgabe | Befehl |
|---|---|
| SSH | `tools/bssh [befehl]` (Board 10.0.0.190, Login root/root) |
| serielle Konsole | 115200 8N1 an DEBUG, Nullmodem; `tools/shell.py "<befehl>"` |
| Kernel + DTB bauen | `cd buildroot && make` → `tools/build_dtb.sh` → `tftp/uImage-ucd` |
| Kernel testweise per TFTP (nur RAM) | `tools/netboot.py <log> 90 uImage-ucd --wait --root=/dev/mmcblk0p1`, dann Board neu starten |
| Kernel schreiben | `tools/write_nand_kernel.sh` (NAND), mit `--dataflash` zusätzlich der Rückfall-Kernel im DataFlash |
| Root-Dateisystem neu schreiben | `cd buildroot && make`, dann `tools/boot_sd.py` (Start von SD) und `tools/write_nand_rootfs.sh` |
| Pins beobachten | `tools/gpio_watch.sh` (auf dem Board) |
| UART-Schleifentest | `tools/uart_loop.sh` (über ttyS), `tools/uart_pin_loop.sh` (per GPIO) |
| Bus Pirate 6 ↔ Board | `tools/bp_uart_test.py ttySx` (Bibliothek `tools/bplib.py`) |

TFTP-Server: `sudo atftpd --daemon --no-fork --bind-address 10.10.1.178 --user feig.feig --logfile - tftp/`

---

## Offene Punkte

Die vollständige, gepflegte Liste steht in [`TODO.md`](../TODO.md); hier nur der Hardware-Überblick.

1. **Audio-Ausgang** stumm → Takte/Daten/Ausgänge an U10 mit dem Oszi verfolgen.
2. **Echtzeituhr**: Backup-Versorgung aus der CR1220 kommt nicht an (Batteriepfad zum Core durchmessen).
3. **S6**: Leitung endet an J2D Pin 180 ohne CPU-Verbindung – nur per Drahtbrücke an einen freien GPIO nutzbar.
4. **Image Extend, BUS Extend, restliche CON4-Pins** vermessen (Logic Analyzer).
5. ~~JTAG~~ ✓ Pins funktionieren (IDCODE gelesen). Später evtl.: Debugging mit OpenOCD – geeignet wäre FT2232H, J-Link oder
   Bus Pirate v3 (OpenOCD-Treiber `buspirate`); XGecu T48 nicht (kein OpenOCD-Support). Klein offen: Core-JTAG Pin 4, nSRST-Weg.
6. **USB**: Host-Buchsen ✓; USB-Device (Gadget) testen; Kernel-Treiber für USB-Seriell/-Netzwerk bei Bedarf ergänzen.
7. ~~Watchdog~~ ✓ (2026-12-23, siehe „Watchdog“ unter Speicher und Boot).
8. ~~Kernel im DataFlash~~ ✓ (Sound + 7 UARTs, ohne LEDs, 2026-12-06); offen: RTS1/CTS1 im Device Tree eintragen.
9. ~~`beep` im Rootfs, relative Pfade in der Defconfig~~ ✓ (2026-12-23, `board/post-build.sh`).
