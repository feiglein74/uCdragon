#!/bin/sh
# Auf dem Board: Schleifentest auf seriellen Schnittstellen (RX<->TX extern gebrückt).
# Verwendung: sh uart_loop.sh [ttyS1 ttyS2 ...]
for t in ${*:-ttyS1 ttyS2}; do
  d=/dev/$t
  stty -F $d 115200 raw -echo -crtscts clocal 2>/dev/null || { echo "$t: stty fehlgeschlagen"; continue; }
  cat $d > /tmp/rx_$t 2>/dev/null & P=$!
  sleep 0.3
  echo "SCHLEIFE_$t" > $d
  sleep 1
  kill $P 2>/dev/null
  if grep -q "SCHLEIFE_$t" /tmp/rx_$t; then echo "$t: ECHO OK -> Brücke hängt an $t"
  else echo "$t: kein Echo ($(wc -c < /tmp/rx_$t) Bytes empfangen)"; fi
done
