#!/bin/bash
# Task 0646: the clips – today and the prototype side by side, 480 x 270 each, 48 frames at 12 fps (4 s),
# 12 samples, the app's animation-frame settings (caustics off). One mp4 per edge in tasks/0646/out/.
set -u
cd "$(dirname "$0")/../.."
PY=~/venv/bin/python
OUT=tasks/0646/out
one() {  # name scene view sea protos
  local name=$1 sc=$2 v=$3 sea=$4 pr=$5
  [ -f "$OUT/$name/0048.jpg" ] && return
  mkdir -p "$OUT/$name"
  $PY tasks/0646/render.py --scene "$sc" --view "$v" --sea "$sea" --proto "$pr" --size 480x270 --samples 12 \
      --frames 1-48 --fps 12 --motion --out "$OUT/$name/x.jpg" 2>&1 | grep -E "^RESULT|Error|Traceback" | cut -c1-240
}
pair() {  # edge scene view sea protos
  local e=$1
  [ -f "$OUT/clip_$e.mp4" ] && return
  one "c_${e}_before" "$2" "$3" "$4" ""
  one "c_${e}_after" "$2" "$3" "$4" "$5"
  ffmpeg -loglevel error -y -framerate 12 -i "$OUT/c_${e}_before/%04d.jpg" -framerate 12 -i "$OUT/c_${e}_after/%04d.jpg" \
      -filter_complex "[0:v][1:v]hstack=inputs=2" -c:v libx264 -pix_fmt yuv420p -crf 27 -movflags +faststart \
      "$OUT/clip_$e.mp4"
}
pair quay quay main NORTH_SEA wet,foam,reflect
pair pile pile pile NORTH_SEA wet,foam,nohullfoam
pair hull hull main NORTH_SEA wet,foam,nohullfoam
pair shore shore swash NORTH_SEA shore,light_spec
pair above shore above TROPICAL shore,light_spec
pair under shore under TROPICAL shore,light_spec
