#!/bin/sh
# Auf dem Board: Gruppe freier GPIO-Pins gemeinsam 2 s High, 2 s Low schalten, danach wieder Eingang.
# Verwendung: sh pin_group_toggle.sh <maskeA> <maskeB> <maskeC>
# Bricht ab, wenn ein Pin der Gruppe nicht im PIO-Modus ist oder bereits Ausgang ist.
MA=$(($1)); MB=$(($2)); MC=$(($3))
for P in A:0xFFFFF400:$MA B:0xFFFFF600:$MB C:0xFFFFF800:$MC; do
  n=${P%%:*}; r=${P#*:}; b=${r%%:*}; m=${r#*:}
  psr=$(( $(devmem $((b+0x08)) 32) )); osr=$(( $(devmem $((b+0x18)) 32) ))
  [ $(( m & ~psr )) = 0 ] || { printf "Abbruch: Port %s Pins 0x%x nicht im PIO-Modus\n" $n $((m & ~psr)); exit 1; }
  [ $(( m & osr )) = 0 ]  || { printf "Abbruch: Port %s Pins 0x%x sind schon Ausgang\n" $n $((m & osr)); exit 1; }
done
set_all() { off=$1; devmem $((0xFFFFF400+off)) 32 $MA; devmem $((0xFFFFF600+off)) 32 $MB; devmem $((0xFFFFF800+off)) 32 $MC; }
set_all 0x30; set_all 0x10; echo "$(date +%T) HIGH"; sleep 2      # SODR, OER
set_all 0x34; echo "$(date +%T) LOW"; sleep 2                       # CODR
set_all 0x14; echo "$(date +%T) wieder Eingang"                     # ODR
