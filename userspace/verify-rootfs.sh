#!/usr/bin/env bash
set -euo pipefail
archive=$1
listing=$(mktemp)
trap 'rm -f "$listing"' EXIT
tar -tf "$archive" | sed 's|^\./||' > "$listing"
for p in usr/bin/puppy usr/bin/retroarch etc/fstab etc/inittab; do
  grep -Fxq "$p" "$listing" || { echo "Missing $p"; exit 1; }
done
if grep -Eq '^etc/init.d/(S01resize-home|S30usb-gadget|S32battery-care|S40alsa|S50dropbear|S90backlight|S99appd|S99triggerhappy)$' "$listing"; then
  echo 'Unexpected active GA36 startup script'; exit 1
fi
grep -E 'usr/lib/libretro/.*_libretro\.so$' "$listing"
echo 'Staging archive validated; not a bootable or flashable image.'
