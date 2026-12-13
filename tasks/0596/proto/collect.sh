#!/bin/bash
# Task 0596: copies the prototype's pictures into tasks/0596/img (2560 px stills as JPEG, 960 px copies, 100 % crops as PNG)
# usage: bash collect.sh <looks_bpy out dir> [<photo out dir>]
set -e
IMG="$(dirname "$0")/../img"; mkdir -p "$IMG"
for f in "$1"/*.png; do
  b=$(basename "$f" .png)
  case "$b" in
    *_crop*) cp "$f" "$IMG/$b.png" ;;
    *_960) convert "$f" -quality 85 "$IMG/$b.jpg" ;;
    *) convert "$f" -quality 90 "$IMG/$b.jpg" ;;
  esac
done
[ -f "$1/crane_clip.mp4" ] && cp "$1/crane_clip.mp4" "$IMG/"
[ -f "$1/looks_run.json" ] && cp "$1/looks_run.json" "$(dirname "$0")/../results/"
if [ -n "$2" ]; then
  convert "$2/photo_phone.png" -quality 88 "$IMG/photo_phone.jpg"
  convert "$2/photo_phone_960.png" -quality 85 "$IMG/photo_phone_960.jpg"
  cp "$2/photo_pick.json" "$(dirname "$0")/../results/"
fi
ls -la "$IMG" | tail -n +2 | awk '{s+=$5} END {print NR " files, " s/1e6 " MB"}'
