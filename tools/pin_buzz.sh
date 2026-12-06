#!/bin/sh
# Auf dem Board: Pins einer Port-Maske ~2 s lang schnell umschalten (Brummton für passive Piezos), danach Eingang.
# Verwendung: sh pin_buzz.sh <port A|B|C> <maske> [sekunden]
case $1 in A) b=0xFFFFF400;; B) b=0xFFFFF600;; C) b=0xFFFFF800;; *) echo "Port A/B/C"; exit 1;; esac
m=$(($2)); sec=${3:-2}
psr=$(( $(devmem $((b+0x08)) 32) )); osr=$(( $(devmem $((b+0x18)) 32) ))
[ $(( m & ~psr )) = 0 ] && [ $(( m & osr )) = 0 ] || { echo "Abbruch: Pins nicht frei"; exit 1; }
devmem $((b+0x10)) 32 $m
end=$(( $(date +%s) + sec ))
while [ $(date +%s) -lt $end ]; do devmem $((b+0x30)) 32 $m; devmem $((b+0x34)) 32 $m; done
devmem $((b+0x14)) 32 $m
