#!/bin/sh
# zImage + DTB zusammenfügen und als Legacy-uImage für U-Boot 1.3.4 verpacken
set -e
cd "$BINARIES_DIR"
cat zImage at91sam9g20ek.dtb > zImage-dtb
"$HOST_DIR/bin/mkimage" -A arm -O linux -T kernel -C none \
    -a 0x20008000 -e 0x20008000 -n "Linux uCdragon" -d zImage-dtb uImage-dtb
