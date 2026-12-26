#!/bin/bash
# Task 0592: every measurement and picture of the prototype, one after the other (nothing else running), then renders.
cd "$(dirname "$0")"
PY=~/venv/bin/python
mkdir -p out
log() { echo "$(date +%H:%M:%S) $*" >> out/run_all.txt; }
: > out/run_all.txt
$PY make_conveyor.py out/test_conveyor.step > /dev/null && log "model made"
$PY flow.py 200 >> out/run_all.txt
for m in none gn keys dense handler; do s=$(date +%s); $PY show_bpy.py --method $m --save > out/log_$m.txt 2>&1; log "$m x1 $(( $(date +%s)-s )) s exit $?"; done
for spec in "gn 10" "handler 10" "keys 10" "gn 50" "handler 50" "keys 50"; do set -- $spec; s=$(date +%s)
  $PY show_bpy.py --method $1 --copies $2 > out/log_$1_$2.txt 2>&1; log "$1 x$2 $(( $(date +%s)-s )) s exit $?"; done
for spec in "rigid_a 10" "rigid_b 10" "rigid_s20 20"; do set -- $spec; s=$(date +%s)
  $PY rigid_bpy.py --n 200 --substeps $2 --tag $1 --save-track > out/log_$1.txt 2>&1; log "$1 $(( $(date +%s)-s )) s exit $?"; done
s=$(date +%s); $PY rigid_bpy.py --n 200 --tag rigid_free --no-stops --save-track > out/log_rigid_free.txt 2>&1; log "rigid_free $(( $(date +%s)-s )) s exit $?"
$PY -c "import numpy as np; a=np.load('out/rigid_a_track.npz')['T']; b=np.load('out/rigid_b_track.npz')['T']; print('rigid a vs b: max difference', float(np.abs(a-b).max()), 'm')" >> out/run_all.txt
s=$(date +%s); $PY render_bpy.py --still 1578 --size 2560x1440 > out/log_still_wide.txt 2>&1; log "still wide $(( $(date +%s)-s )) s"
s=$(date +%s); $PY render_bpy.py --still 1578 --size 2560x1440 --view close > out/log_still_close.txt 2>&1; log "still close $(( $(date +%s)-s )) s"
s=$(date +%s); $PY render_bpy.py --clip 1500 1700 --size 640x360 --samples 16 > out/log_clip.txt 2>&1; log "clip $(( $(date +%s)-s )) s"
log done
