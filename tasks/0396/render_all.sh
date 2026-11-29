#!/bin/bash
# Study 0396: every picture and clip of the pick page (Cycles on the processor, the web machine). ~1 h.
set -u
cd "$(dirname "$0")/../.."
PY=~/venv/bin/python
R="$PY tasks/0396/proto_blender.py"
what=${1:-all}
if [[ $what == all || $what == types ]]; then
  for t in NORTH_SEA ATLANTIC BALTIC HARBOUR FJORD TROPICAL STORM GLASSY LAKE SHALLOW RIVER; do
    $R still $t --mode mix --out type_${t,,} 2>&1 | grep -E "Error|Saved"
  done
fi
if [[ $what == all || $what == methods ]]; then
  for m in sines fft mix; do $R still NORTH_SEA --mode $m --out method_$m 2>&1 | grep -E "Error|Saved"; done
fi
if [[ $what == all || $what == controls ]]; then
  O="--res 640x360 --samples 32"
  c() { $R still NORTH_SEA --mode mix $O --out ctl_$1 --set "${@:2}" 2>&1 | grep -E "Error|Saved"; }
  c base
  c hs1 hs=1.0
  c hs35 hs=3.5
  c tp5 tp=5.0
  c tp95 tp=9.5
  c spread2 spread=2
  c spread40 spread=40
  c gamma1 gamma=1
  c gamma7 gamma=7
  c swell_beam swell_toward=90
  c swell_head swell_toward=180
  c depth8 depth=8
  c chop0 chop=0
  c chop1 chop=1
  c rogue rogue=2.2
fi
if [[ $what == all || $what == clips ]]; then
  for t in NORTH_SEA STORM GLASSY; do
    $R clip $t --mode mix --seconds 6 --res 640x360 --samples 16 --out clip_${t,,} 2>&1 | grep -E "Error|wrote"
  done
fi
