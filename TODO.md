# TODO – uCdragon YL-9G20

Offene Punkte, groß wie klein. Erledigtes wandert mit Datum nach `NOTIZEN.md` und wird hier gestrichen.
Hardware-Details: [docs/BOARD.md](docs/BOARD.md) · Projektideen: [docs/IDEEN.md](docs/IDEEN.md)

Stand: 2026-12-23 – Kernel und Root-FS im NAND, Rückfall-Kernel im DataFlash, Hardware-Watchdog aktiv, Rettungsweg über SAM-BA getestet.

## Als Nächstes

- [ ] **Zugang absichern:** Root-Passwort ist `root`, SSH lauscht im Netz → Anmeldung nur per Schlüssel
      (Dropbear ohne Passwort-Login, Passwort für die serielle Konsole überdenken). Overlay ändern, Root-Abbild neu aufspielen.
- [ ] **Root schreibgeschützt:** `/` nur lesbar einhängen, eigenes kleines UBI-Volume für Veränderliches
      (SSH-Host-Schlüssel, `/var/lib`, Shell-Verlauf). Dann ist nach Watchdog-Reset/Stromausfall nichts zu reparieren.
- [ ] **Startzeit** (19,5 s bis Login; Messwerte in `NOTIZEN.md`, Abschnitt Watchdog):
  - [ ] `bootdelay` 3 → 1 (−2 s)
  - [ ] Netzwerk-Initialisierung in U-Boot beim normalen Start vermeiden (≈ −3 s) – prüfen, ob das ohne neues U-Boot geht
  - [ ] `nand read` nur so viel wie nötig statt fest 4 MiB
  - [ ] Kernel-Entpacken (XZ, 4,5 s): nur anfassen, wenn der Kernel trotzdem in den DataFlash passt (max. 4055040 Bytes)
- [x] **Länge von `bootcmd` geklärt** (2026-12-24): Grenze 255 Zeichen je Zeile, 256 getippte Zeichen hängen U-Boot auf.
      `bootcmd` hat 216 → vor der nächsten Erweiterung in Teilvariablen zerlegen (`bootcmd=run boot_nand; run boot_df`).

## Rettung und Werkzeuge

- [ ] **Rettungssystem ohne SD-Karte:** kleines System im freien Teil von `nand-kernel` (8 MiB, Kernel belegt 3 MiB), oder zumindest …
- [ ] … **SD-Karte auffrischen:** enthält den Stand 2026-12-23 17:51 (ohne `S15watchdog`); aus `rootfs.ext4` neu schreiben.
- [ ] `tools/dump_dataflash.py`: Watchdog selbst abschalten (`uboot.wdt_off`), sonst Reset nach 16 s.
- [ ] `tools/netboot.py --wait` mit aktivem Watchdog testen (ohne `--wait` ist getestet).
- [ ] `tools/netboot.py`: Standard-Root ist noch `/dev/sda1` (USB-Stick) → auf NAND umstellen oder Option dokumentieren.
- [ ] `tools/samba_dataflash.py`: FTDI-Latenz selbst prüfen/hinweisen (`latency_timer` = 1 macht es ~10× schneller).
- [ ] `tools/write_nand_rootfs.sh` noch einmal komplett durchlaufen lassen (der Host-Schlüssel-Schritt wurde nach dem ersten Lauf korrigiert
      und seitdem nur von Hand ausgeführt).
- [x] Bus Pirate: **nSRST** (Multi-ICE Pin 15) an IO3 + GND (zuerst IO6) → Reset aus der Ferne: `tools/bp_reset.py` (2026-12-23). JTAG komplett verkabelt und per IDCODE geprüft.
- [ ] `tools/uboot.py`: Zeilen ≥ 256 Zeichen ablehnen (U-Boot hängt sonst ohne Meldung, siehe `NOTIZEN.md` 2026-12-24).
- [ ] `tools/samba_probe.py`, `spi_probe.py`, `twi_probe.py`: Port als Parameter (laufen auch über DEBUG `/dev/ttyUSB0`, nicht nur USB).
- [ ] Jumper J1: neuen Jumper mit strammer Feder besorgen (Kontaktproblem am 2026-12-23).

## Kernel / Device Tree

- [ ] RTS1/CTS1 (PB28/PB29) für P2 im Device Tree eintragen (Hardware-Flusskontrolle; Pins sind gemessen).
- [ ] USB-Device-Port (Gadget) testen – Treiber im Kernel aus.
- [ ] Kernel-Treiber für USB-Seriell (FTDI/CH340/CP210x) und USB-Netzwerk bei Bedarf (siehe IDEEN.md).
- [ ] `nand-on-flash-bbt` abwägen (schnellerer Start, dafür schreibt der Kernel eine Bad-Block-Tabelle in den Chip).
- [ ] LEDs D1–D4: Variante mit `gpio-leds` statt USART2/3 als zweite DTB bereitstellen?
- [ ] Kernel > 4 MiB: bräuchte anderes `bootcmd` und passt nicht mehr als Rückfall in den DataFlash – erst entscheiden, wenn nötig.

## Hardware – offen oder ungemessen

- [ ] **Audio-Ausgang stumm:** Takte/Daten/Ausgänge an U10 mit dem Oszi verfolgen (Pin 3/5, 4, 9/12); blaue Buchse = Line-In?
- [ ] **Echtzeituhr** verliert bei Kaltstart die Zeit: Batteriepfad CR1220 → VDDBU am Core durchmessen.
- [ ] **S6:** Leitung endet an J2D Pin 180 ohne CPU-Verbindung → Drahtbrücke an freien GPIO (z. B. PB12/PB13), dann als 6. Taster.
- [ ] **Image Extend**, **BUS Extend**, restliche 4 Pins von **CON4** vermessen (Logic Analyzer / `tools/gpio_watch.sh`).
- [ ] P3: DTR/DSR/DCD/RI (PB24/PB22/PB23/PB25) an der Buchse messen.
- [ ] AD3 (PC3) wird auf ≈ 3,0 V gezogen – Ursache finden.
- [ ] Buchse „SD Card A“ (vermutlich MCI-Slot B = SPI0-Pins) klären.
- [ ] Core-JTAG Pin 4 (vermutlich JTAGSEL) und RTCK-Weg klären.
- [ ] Bus Pirate am USB-Host des Boards: Terminal liefert 0 Bytes – Ursache offen.

## Größere Vorhaben

- [ ] **Aktuelles U-Boot** (UBI, eigener Watchdog-Treiber, `saveenv`, MAC änderbar, kein 256-Zeichen-Limit). Rettungsweg ist erprobt.
- [x] **OpenOCD über Bus Pirate 6** (CMSIS-DAP-Firmware, `board/openocd/ucdragon-bp6.cfg`): `reset halt`, Speicher lesen, Einzelschritt ok (2026-12-23).
- [x] OpenOCD: GDB-Sitzung und schneller Takt (4/8 MHz) am U-Boot-Prompt getestet (2026-12-23).
- [x] OpenOCD: Anhängen an laufendes Linux mit `nohlt` (10/10), Debug-Block wird beim Beenden zurückgesetzt (2026-12-23).
- [x] `tools/bp_reset.py` mit IO3 getestet, auch aus dem CMSIS-DAP-Modus heraus (2026-12-23).
- [x] OpenOCD: ~~klären, warum `halt` erst nach einem `reset halt` funktioniert~~ (geklärt: erste Untersuchung bei schlafender CPU, `jtag_init` setzt jetzt vorher zurück).
- [ ] **Projekt auswählen** aus [docs/IDEEN.md](docs/IDEEN.md) – naheliegend: Konsolen-Server (`ser2net`) mit den 7 seriellen Schnittstellen.

## Noch nicht getestet (bewusst festgehalten)

- [ ] Watchdog bei echtem Kernel-Absturz (bisher nur per gesperrten Interrupts simuliert; kein SysRq im schlanken Kernel).
- [ ] Verhalten bei defektem NAND-Root (kein automatischer Rückfall auf SD – nur von Hand über `bootargs_sd`).
- [ ] Rückschreiben des Original-Bootstraps im Ernstfall (Schreiben/Lesen über SAM-BA ist getestet, der konkrete Fall nicht).
