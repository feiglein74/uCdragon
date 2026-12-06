#!/bin/sh
# Auf dem Board: prüft per GPIO, welches TX/RX-Pinpaar extern gebrückt ist (auch durch RS232-Wandler hindurch).
# TX-Pin wird kurz Ausgang (High/Low), RX-Pin gelesen. Danach TX wieder Eingang.
pair() { # name base txbit rxbit
  n=$1; b=$2; tx=$((1<<$3)); rx=$((1<<$4))
  devmem $((b+0x00)) 32 $((tx|rx))   # PER: PIO-Modus
  devmem $((b+0x14)) 32 $rx           # ODR: RX Eingang
  devmem $((b+0x64)) 32 $rx           # PUER: Pull-up an RX
  devmem $((b+0x10)) 32 $tx           # OER: TX Ausgang
  res=""
  for lvl in 1 0 1 0; do
    if [ $lvl = 1 ]; then devmem $((b+0x30)) 32 $tx; else devmem $((b+0x34)) 32 $tx; fi
    sleep 0.05
    v=$(( ($(devmem $((b+0x3C)) 32) & rx) != 0 )); res="$res$lvl>$v "
  done
  devmem $((b+0x14)) 32 $tx           # ODR: TX zurück auf Eingang
  echo "$n: $res"
}
[ -e /sys/class/leds/d3/trigger ] && echo none > /sys/class/leds/d3/trigger
pair "USART2 PB8->PB9  " 0xFFFFF600 8 9
pair "USART3 PB10->PB11" 0xFFFFF600 10 11
pair "USART5 PB12->PB13" 0xFFFFF600 12 13
pair "USART4 PA31->PA30" 0xFFFFF400 31 30
echo "(Paar folgt, wenn RX = TX bzw. invertiert über alle 4 Schritte)"
