#!/bin/bash
# Root-Dateisystem aus Buildroot (rootfs.ubi) in den NAND-Bereich „rootfs“ schreiben.
# Das Board darf dabei NICHT aus dem NAND laufen: vorher mit Root auf der SD-Karte starten
# (U-Boot-Prompt: setenv bootargs ${bootargs_sd}; boot  – oder tools/boot_sd.py).
# Der SSH-Host-Schlüssel des laufenden Systems wird übernommen (sonst passt keys/known_hosts nicht mehr).
# Verwendung: tools/write_nand_rootfs.sh [rootfs.ubi]
set -euo pipefail
cd "$(dirname "$0")/.."
IMG=${1:-buildroot/output/images/rootfs.ubi}
SIZE=$(stat -c %s "$IMG"); SUM=$(sha256sum "$IMG" | cut -c1-64)
ROOT=$(tools/bssh "awk '\$2==\"/\"{print \$3}' /proc/mounts | tail -1")
[ "$ROOT" != ubifs ] || { echo "Board läuft aus dem NAND – erst mit Root auf SD starten"; exit 1; }
echo "Image $IMG: $SIZE Bytes, sha256 $SUM; Board-Root: $ROOT"
tools/bssh "cat > /tmp/rootfs.ubi" < "$IMG"
tools/bssh "set -e
[ \$(sha256sum /tmp/rootfs.ubi | cut -c1-64) = $SUM ]
M=\$(grep '\"rootfs\"' /proc/mtd | cut -d: -f1); N=\${M#mtd}
ubidetach -p /dev/\$M 2>/dev/null || true
ubiformat /dev/\$M -y -q -f /tmp/rootfs.ubi
rm -f /tmp/rootfs.ubi
ubiattach -p /dev/\$M
mkdir -p /tmp/ubi && mount -t ubifs ubi0:rootfs /tmp/ubi
[ -L /tmp/ubi/etc/dropbear ] && rm /tmp/ubi/etc/dropbear   # im Image ein Symlink nach /var/run
mkdir -p /tmp/ubi/etc/dropbear
cp -a /etc/dropbear/. /tmp/ubi/etc/dropbear/
sync; df -h /tmp/ubi | tail -1
umount /tmp/ubi; ubidetach -p /dev/\$M
echo 'NAND-rootfs geschrieben. Neustart: reboot'"
