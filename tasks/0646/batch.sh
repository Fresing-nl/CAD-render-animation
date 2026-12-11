#!/bin/bash
# Task 0646: every still and clip of the study, one after another (4 threads each, the web machine's 4 cores).
# Stills 1920 x 1080, 24 samples, frame 36 (1.5 s); results.jsonl gets one line per render.
#   bash tasks/0646/batch.sh stills | clips | light | all
set -u
cd "$(dirname "$0")/../.."
PY=~/venv/bin/python
OUT=tasks/0646/out
S=1920x1080
N=24
r() {  # name scene view sea protos [extra args]
  local name=$1 sc=$2 v=$3 sea=$4 pr=$5; shift 5
  [ -f "$OUT/$name.jpg" ] && return
  $PY tasks/0646/render.py --scene "$sc" --view "$v" --sea "$sea" --proto "$pr" --size $S --samples $N \
      --out "$OUT/$name.jpg" "$@" 2>&1 | grep -E "^RESULT|Error|Traceback" | cut -c1-240
}
clip() {  # name scene view sea protos
  local name=$1 sc=$2 v=$3 sea=$4 pr=$5; shift 5
  [ -f "$OUT/$name.mp4" ] && return
  mkdir -p "$OUT/$name"
  $PY tasks/0646/render.py --scene "$sc" --view "$v" --sea "$sea" --proto "$pr" --size 640x360 --samples 12 \
      --frames 1-60 --fps 12 --motion --out "$OUT/$name/x.jpg" "$@" 2>&1 | grep -E "^RESULT|Error|Traceback" | cut -c1-240
  ffmpeg -loglevel error -y -framerate 12 -i "$OUT/$name/%04d.jpg" -c:v libx264 -pix_fmt yuv420p -crf 26 \
      -movflags +faststart "$OUT/$name.mp4"
}
mkdir -p $OUT
what=${1:-all}
if [ "$what" = stills ] || [ "$what" = all ]; then
  r quay_calm_before quay main HARBOUR ""
  r quay_calm_after quay main HARBOUR wet,foam,reflect
  r quay_bft5_before quay main NORTH_SEA ""
  r quay_bft5_after quay main NORTH_SEA wet,foam,reflect
  r quay_wall_before quay wall NORTH_SEA ""
  r quay_wall_after quay wall NORTH_SEA wet,foam,reflect
  r hull_before hull main NORTH_SEA ""
  r hull_after hull main NORTH_SEA wet,foam,nohullfoam
  r hull_close_before hull close NORTH_SEA ""
  r hull_close_after hull close NORTH_SEA wet,foam,nohullfoam
  r pile_before pile main NORTH_SEA ""
  r pile_after pile main NORTH_SEA wet,foam,nohullfoam
  r pile_close_before pile pile NORTH_SEA ""
  r pile_close_after pile pile NORTH_SEA wet,foam,nohullfoam
  r foot_before pile foot NORTH_SEA "" --frame 1
  r foot_after pile foot NORTH_SEA wet,foam,nohullfoam --frame 1
  r foot_after_ao pile foot NORTH_SEA foamao,nohullfoam --frame 1
  r shore_before shore main NORTH_SEA ""
  r shore_after shore main NORTH_SEA shore,light_spec
  r swash_before shore swash NORTH_SEA ""
  r swash_after shore swash NORTH_SEA shore,light_spec
  r under_before shore under TROPICAL ""
  r under_after shore under TROPICAL shore,light_spec
fi
if [ "$what" = light ] || [ "$what" = all ]; then
  r above_before shore above TROPICAL ""
  r above_off shore above TROPICAL shore,light_off
  r above_cycles shore above TROPICAL shore,light_cycles
  r above_mnee shore above TROPICAL shore,light_mnee
  r above_spec shore above TROPICAL shore,light_spec
  # the same as an animation frame would be rendered (the app's MOTION settings: caustics off)
  r above_off_motion shore above TROPICAL shore,light_off --motion
  r above_cycles_motion shore above TROPICAL shore,light_cycles --motion
  r above_spec_motion shore above TROPICAL shore,light_spec --motion
  r above_spec_ns shore above NORTH_SEA shore,light_spec
fi
if [ "$what" = clips ] || [ "$what" = all ]; then
  clip c_quay_before quay main NORTH_SEA ""
  clip c_quay_after quay main NORTH_SEA wet,foam,reflect
  clip c_shore_after shore swash NORTH_SEA shore,light_spec
  clip c_light_after shore above TROPICAL shore,light_spec
  clip c_pile_after pile pile NORTH_SEA wet,foam,nohullfoam
fi
