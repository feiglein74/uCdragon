#!/bin/bash
# Root-Dateisystem auf den USB-Stick schreiben (nur den freigegebenen Stick!)
# Verwendung: sudo tools/write_stick.sh <rootfs.ext4>
set -euo pipefail
ID=/dev/disk/by-id/usb-USB_Flash_Disk_FBG1108230605752-0:0
IMG=${1:?rootfs.ext4 angeben}

[ -e "$ID" ] || { echo "Freigegebener Stick (FBG1108230605752) nicht gefunden"; exit 1; }
DEV=$(readlink -f "$ID")
NAME=$(basename "$DEV")
[ "$(cat /sys/block/$NAME/removable)" = 1 ] || { echo "$DEV ist kein Wechselmedium"; exit 1; }
SIZE=$(( $(cat /sys/block/$NAME/size) * 512 ))
[ "$SIZE" -lt $((4 * 1024**3)) ] || { echo "$DEV größer als 4 GB – Abbruch"; exit 1; }
if grep -q "^$DEV" /proc/mounts; then umount "$DEV"?* ; fi

echo "Schreibe auf $DEV ($((SIZE / 1024**2)) MiB, Stick FBG1108230605752)"
wipefs -a "$DEV"
echo 'type=83' | sfdisk -q "$DEV"          # eine Linux-Partition über den ganzen Stick
partprobe "$DEV"; udevadm settle
dd if="$IMG" of="${DEV}1" bs=4M conv=fsync status=progress
e2fsck -fy "${DEV}1" || [ $? -le 1 ]
resize2fs "${DEV}1"
e2label "${DEV}1" ucdragon-root
sync
lsblk -o NAME,SIZE,FSTYPE,LABEL "$DEV"
