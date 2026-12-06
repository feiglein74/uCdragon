#!/bin/sh
# Auf dem Board ausführen: PIO-Pinzustände (PDSR) von PIOA/B/C pollen und Änderungen ausgeben.
# Verwendung: sh gpio_watch.sh <sekunden> [maskeA maskeB maskeC]  (Masken = zu ignorierende Bits)
DUR=${1:-30}; MA=$((${2:-0})); MB=$((${3:-0})); MC=$((${4:-0}))
rd() { echo $(( $(devmem $1 32) )); }
pa=$(rd 0xFFFFF43C); pb=$(rd 0xFFFFF63C); pc=$(rd 0xFFFFF83C)
printf "START A=%08x B=%08x C=%08x\n" $pa $pb $pc
end=$(( $(date +%s) + DUR ))
while [ $(date +%s) -lt $end ]; do
  a=$(rd 0xFFFFF43C); b=$(rd 0xFFFFF63C); c=$(rd 0xFFFFF83C)
  da=$(( (a ^ pa) & ~MA )); db=$(( (b ^ pb) & ~MB )); dc=$(( (c ^ pc) & ~MC ))
  if [ $((da|db|dc)) != 0 ]; then
  for P in A B C; do
    eval d=\$d$(echo $P | tr ABC abc); eval v=\$$(echo $P | tr ABC abc)
    i=0; while [ $i -lt 32 ]; do
      if [ $(( (d >> i) & 1 )) = 1 ]; then echo "$(date +%T) P$P$i -> $(( (v >> i) & 1 ))"; fi
      i=$((i+1)); done
  done
  fi
  pa=$a; pb=$b; pc=$c
done
echo ENDE
