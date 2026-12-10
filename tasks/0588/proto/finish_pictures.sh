#!/bin/bash
# 2560 px PNG -> JPG (quality 88) + a 100 % crop of the corner (1000 x 700 px, no scaling)
cd "$(dirname "$0")/../img"
for f in *.png; do
  b="${f%.png}"
  convert "$f" -quality 88 "$b.jpg"
  case "$b" in *wide*) ;; *) convert "$f" -crop 1000x700+800+250 +repage -quality 90 "${b}_crop100.jpg";; esac
  rm "$f"
done
ls -la
