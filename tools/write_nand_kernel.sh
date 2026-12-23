#!/bin/bash
# Kernel (tftp/uImage-ucd) in den NAND-Bereich „nand-kernel“ schreiben und zurücklesen.
# Mit --dataflash zusätzlich in den DataFlash (mtd „kernel“, Rückfall-Kernel für U-Boot).
# Verwendung: tools/write_nand_kernel.sh [--dataflash] [uImage]
set -euo pipefail
cd "$(dirname "$0")/.."
DF=0; [ "${1:-}" = --dataflash ] && { DF=1; shift; }
IMG=${1:-tftp/uImage-ucd}
SIZE=$(stat -c %s "$IMG"); SUM=$(sha256sum "$IMG" | cut -c1-64)
[ "$SIZE" -le $((0x400000)) ] || { echo "Kernel > 4 MiB: bootcmd (nand read … 0x400000) anpassen"; exit 1; }
echo "Kernel $IMG: $SIZE Bytes, sha256 $SUM"
tools/bssh "cat > /tmp/uImage" < "$IMG"
tools/bssh "set -e
[ \$(sha256sum /tmp/uImage | cut -c1-64) = $SUM ]
M=\$(grep '\"nand-kernel\"' /proc/mtd | cut -d: -f1)
flash_erase -q /dev/\$M 0 0
nandwrite -q -p /dev/\$M /tmp/uImage
R=\$(nanddump -q --bb=skipbad /dev/\$M 2>/dev/null | head -c $SIZE | sha256sum | cut -c1-64)
[ \$R = $SUM ] && echo \"NAND (\$M): geschrieben und zurückgelesen, ok\" || { echo \"NAND: Rücklesen FALSCH (\$R)\"; exit 1; }
if [ $DF = 1 ]; then
  [ $SIZE -le $((0x3DE000)) ] || { echo 'Kernel zu groß für den DataFlash (max. 4055040)'; exit 1; }
  K=\$(grep '\"kernel\"' /proc/mtd | cut -d: -f1)
  flashcp /tmp/uImage /dev/\$K
  R=\$(head -c $SIZE /dev/\$K | sha256sum | cut -c1-64)
  [ \$R = $SUM ] && echo \"DataFlash (\$K): geschrieben und zurückgelesen, ok\" || { echo \"DataFlash: Rücklesen FALSCH (\$R)\"; exit 1; }
fi
rm -f /tmp/uImage"
