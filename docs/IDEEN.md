# Projektideen für den uCdragon YL-9G20

Als NAS ist das Board zu schwach (USB nur Full-Speed mit etwa 1 MB/s, 64 MB RAM, 100-Mbit-Ethernet).
Seine Stärken: **7 serielle Schnittstellen** (3× RS232, davon P3 mit vollen Modem-Leitungen, 4× TTL),
Ethernet, GPIOs, 4-Kanal-ADC, Taster/LEDs/Summer, geringer Stromverbrauch, aktuelles Linux 6.19.
Details zur Hardware: [BOARD.md](BOARD.md).

Stand: 2026-12-06 – noch keine Idee ausgewählt.

## Besonders passend

### 1. Konsolen-Server fürs Labor
- `ser2net` stellt ttyS1–ttyS6 und USB-Seriell-Geräte (ttyACMx) im Netz bereit (Telnet/SSH)
- Router, Switches und Bastelboards an P2/P3 (RS232) oder CON4/#7 (TTL 3,3 V) anschließen
- P3 hat volle Modem-Leitungen (DTR/DSR/DCD/RI) – ideal für Netzwerkgeräte mit RS232-Konsole
- Aufwand: gering (Buildroot-Paket `ser2net`, Konfigurationsdatei im Overlay)

### 2. Stromzähler auslesen (SML)
- optischer IR-Lesekopf an eine UART (TTL an CON4 oder RS232-Variante an P2/P3)
- SML-Daten dekodieren, per MQTT an Home Assistant / InfluxDB
- Rechenleistung und Schnittstellen reichen locker
- Aufwand: mittel (Lesekopf, SML-Parser, z. B. `libsml`, MQTT-Client)

### 3. GPS-Zeitserver (Stratum 1)
- GPS-Modul an eine UART, PPS-Signal an einen freien GPIO (z. B. AD2-Umfeld oder CON4)
- `chrony` oder `ntpd` mit PPS → Zeit im Heimnetz auf Mikrosekunden genau
- die defekte RTC-Pufferung (Kaltstart verliert die Zeit) spielt dann keine Rolle
- Aufwand: mittel (Kernel: `PPS_CLIENT_GPIO`, DT-Eintrag `pps-gpio`, Buildroot `chrony`)

## Weitere Möglichkeiten

- **Sensor- und Steuerknoten** für die Hausautomation: ADC (AD2/AD3), I²C, 1-Wire per GPIO,
  Taster S1–S5, LEDs, Summer (`beep`), angebunden per MQTT
- **Modbus-/RS485-Gateway** für Heizung, Wechselrichter o. Ä. (RS485-Wandler an eine UART)
- **Netzwerk-JTAG-Adapter**: OpenOCD auf dem Dragon, GPIO-Bitbanging zu anderen Zielboards
- **Lernplattform**: eigene Kernel-Treiber, Device-Tree-Experimente, Bare-Metal-ARM9,
  das alte U-Boot 1.3.4 (2008) durch ein aktuelles U-Boot ersetzen

## Voraussetzungen, die je nach Idee noch fehlen

- Kernel-Treiber für USB-Seriell (FTDI/CH340/CP210x), USB-Netzwerk/WLAN – derzeit nicht im schlanken Kernel
- RTS/CTS von P2 im Device Tree eintragen (für Hardware-Flusskontrolle)
- ~~aktuellen Kernel in den DataFlash schreiben~~ ✓ (Sound + alle 7 UARTs, ohne LEDs D1–D4)
