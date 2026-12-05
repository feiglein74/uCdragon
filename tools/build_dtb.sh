#!/bin/bash
# board/dts/ucdragon-yl9g20.dts kompilieren, an zImage hängen, uImage-ucd nach tftp/ legen
set -euo pipefail
cd "$(dirname "$0")/.."
K=buildroot/output/build/linux-6.19.14
O=buildroot/output/images
TMP=$(mktemp)
cpp -nostdinc -undef -D__DTS__ -x assembler-with-cpp -I $K/include -I $K/arch/arm/boot/dts/microchip \
    -I $K/scripts/dtc/include-prefixes board/dts/ucdragon-yl9g20.dts -o "$TMP"
$K/scripts/dtc/dtc -q -I dts -O dtb -o $O/ucdragon-yl9g20.dtb "$TMP"
rm -f "$TMP"
cat $O/zImage $O/ucdragon-yl9g20.dtb > $O/zImage-ucd
buildroot/output/host/bin/mkimage -A arm -O linux -T kernel -C none -a 0x20008000 -e 0x20008000 \
    -n "Linux uCdragon" -d $O/zImage-ucd tftp/uImage-ucd >/dev/null
chmod a+r tftp/uImage-ucd
ls -l tftp/uImage-ucd
