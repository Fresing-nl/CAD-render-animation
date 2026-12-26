#!/bin/bash
# Task 0646: (1) the reflection alone at 1920 (a picture for the page); (2) the timing run: every case at 960 x 540,
# 16 samples, frame 36, twice, today and the prototype alternating, nothing else on the machine (times only compare);
# (3) a frame change without a render (playback.py).
set -u
cd "$(dirname "$0")/../.."
PY=~/venv/bin/python
mkdir -p tasks/0646/out/cost tasks/0646/out/time
[ -f tasks/0646/out/cost/quay_wall_reflect.jpg ] || $PY tasks/0646/render.py --scene quay --view wall --proto reflect \
  --size 1920x1080 --samples 24 --out tasks/0646/out/cost/quay_wall_reflect.jpg 2>&1 | grep -E "^RESULT|Error|Traceback" | cut -c1-160
t() {  # name scene view sea protos [frame] [wet rows]
  local name=$1 sc=$2 v=$3 sea=$4 pr=$5 fr=${6:-36} wr=${7:-0} rep
  for rep in 1 2; do
    [ -f "tasks/0646/out/time/${name}_$rep.jpg" ] && continue
    P0646_WET_ROWS=$wr $PY tasks/0646/render.py --scene "$sc" --view "$v" --sea "$sea" --proto "$pr" --size 960x540 \
      --samples 16 --frame "$fr" --out "tasks/0646/out/time/${name}_$rep.jpg" ${MOTION:-} 2>&1 | grep -E "Error|Traceback"
  done
}
for rep in 1; do
  t quay_bft5_today quay main NORTH_SEA ""
  t quay_bft5_all quay main NORTH_SEA wet,foam,reflect
  t quay_bft5_all16 quay main NORTH_SEA wet,foam,reflect 36 16
  t quay_bft5_reflect quay main NORTH_SEA reflect
  t quay_bft5_wet quay main NORTH_SEA wet
  t quay_bft5_foam quay main NORTH_SEA foam
  t quay_wall_today quay wall NORTH_SEA ""
  t quay_wall_all quay wall NORTH_SEA wet,foam,reflect
  t quay_wall_all16 quay wall NORTH_SEA wet,foam,reflect 36 16
  t hull_close_today hull close NORTH_SEA ""
  t hull_close_nostrip hull close NORTH_SEA nohullfoam
  t hull_close_all hull close NORTH_SEA wet,foam,nohullfoam
  t hull_close_all16 hull close NORTH_SEA wet,foam,nohullfoam 36 16
  t pile_close_today pile pile NORTH_SEA ""
  t pile_close_nostrip pile pile NORTH_SEA nohullfoam
  t pile_close_wet pile pile NORTH_SEA wet,nohullfoam
  t pile_close_wet16 pile pile NORTH_SEA wet,nohullfoam 36 16
  t pile_close_foam pile pile NORTH_SEA foam,nohullfoam
  t pile_close_all pile pile NORTH_SEA wet,foam,nohullfoam
  t pile_close_all16 pile pile NORTH_SEA wet,foam,nohullfoam 36 16
  t foot_today pile foot NORTH_SEA "" 1
  t foot_nostrip pile foot NORTH_SEA nohullfoam 1
  t foot_ao pile foot NORTH_SEA foamao,nohullfoam 1
  t shore_today shore main NORTH_SEA ""
  t shore_off shore main NORTH_SEA shore,light_off
  t shore_spec shore main NORTH_SEA shore,light_spec
  P0646_NO_VOLUME=1 t shore_spec_novol shore main NORTH_SEA shore,light_spec
  t under_today shore under TROPICAL ""
  t under_spec shore under TROPICAL shore,light_spec
  t above_today shore above TROPICAL ""
  t above_off shore above TROPICAL shore,light_off
  t above_cycles shore above TROPICAL shore,light_cycles
  t above_mnee shore above TROPICAL shore,light_mnee
  t above_spec shore above TROPICAL shore,light_spec
  P0646_NO_VOLUME=1 t above_spec_novol shore above TROPICAL shore,light_spec
  MOTION=--motion t above_today_m shore above TROPICAL ""
  MOTION=--motion t above_off_m shore above TROPICAL shore,light_off
  MOTION=--motion t above_cycles_m shore above TROPICAL shore,light_cycles
  MOTION=--motion t above_spec_m shore above TROPICAL shore,light_spec
  MOTION=--motion t quay_bft5_today_m quay main NORTH_SEA ""
  MOTION=--motion t quay_bft5_all16_m quay main NORTH_SEA wet,foam,reflect 36 16
done
for a in "quay " "quay wet,foam,reflect" "pile " "pile wet,foam,nohullfoam" "shore " "shore shore,light_spec"; do
  set -- $a; $PY tasks/0646/playback.py --scene $1 --proto "${2:-}" 2>&1 | grep -E "^PLAYBACK|Error|Traceback"
done
echo EXTRAS_DONE
