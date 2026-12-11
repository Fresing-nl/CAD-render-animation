#!/bin/bash
# Task 0646: the light version of the quay pieces – band 16 rows + reflection with 16 rows in the shading + foam –
# timed like extras.sh (960 x 540, 16 samples, twice), and its 1920 picture.
set -u
cd "$(dirname "$0")/../.."
PY=~/venv/bin/python
for name in quay_bft5_lite quay_wall_lite; do
  v=main; [ $name = quay_wall_lite ] && v=wall
  for rep in 1 2; do
    [ -f tasks/0646/out/time/${name}_$rep.jpg ] && continue
    P0646_WET_ROWS=16 P0646_REFL_ROWS=16 $PY tasks/0646/render.py --scene quay --view $v --proto wet,foam,reflect \
      --size 960x540 --samples 16 --out tasks/0646/out/time/${name}_$rep.jpg 2>&1 | grep -E "Error|Traceback"
  done
done
[ -f tasks/0646/out/time/quay_bft5_lite_m_1.jpg ] || for rep in 1 2; do
  P0646_WET_ROWS=16 P0646_REFL_ROWS=16 $PY tasks/0646/render.py --scene quay --view main --proto wet,foam,reflect \
    --size 960x540 --samples 16 --motion --out tasks/0646/out/time/quay_bft5_lite_m_$rep.jpg 2>&1 | grep -E "Error|Traceback"
done
[ -f tasks/0646/out/cost/quay_bft5_lite.jpg ] || P0646_WET_ROWS=16 P0646_REFL_ROWS=16 $PY tasks/0646/render.py --scene quay \
  --view main --proto wet,foam,reflect --size 1920x1080 --samples 24 --out tasks/0646/out/cost/quay_bft5_lite.jpg 2>&1 | grep -E "Error|Traceback"
echo EXTRAS2_DONE
