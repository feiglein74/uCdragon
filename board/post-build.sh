#!/bin/sh
# Eigene Programme ins Root-Dateisystem bauen (läuft vor dem Erzeugen der Images)
set -e
SRC="$(cd "$(dirname "$0")/.." && pwd)/tools/src"
# beep: Töne auf dem Piezo-Summer (PA26), siehe docs/BOARD.md
"$HOST_DIR/bin/arm-buildroot-linux-gnueabi-gcc" -O2 -o "$TARGET_DIR/usr/bin/beep" "$SRC/beep.c"
chmod 0755 "$TARGET_DIR/usr/bin/beep"
