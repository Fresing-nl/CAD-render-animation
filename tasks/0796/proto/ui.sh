#!/bin/bash
# ui.sh <case> <out folder> – the real Blender window under xvfb
export FR0796_CASE=$1 FR0796_OUT=$2 OMP_NUM_THREADS=1 BLENDER_USER_RESOURCES=$(mktemp -d)
timeout ${T:-115} xvfb-run -a -s "-screen 0 1280x800x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 1280 800 --enable-event-simulate --python "$(dirname "$0")/ui_live.py" > $2.log 2>&1
r=$?; grep -E "^(PASS|FAIL|DONE)|Error" $2.log; rm -rf "$BLENDER_USER_RESOURCES"; exit $r
