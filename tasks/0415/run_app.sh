#!/bin/bash
# run_app.sh <user dir> <blend> <out.json> <phases> [knobs...]   (extra env: SIM=1 for event simulation)
U=$1; F=$2; O=$3; shift 3
B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
SIMF=""; [ "${SIM:-0}" = 1 ] && SIMF="--enable-event-simulate"
BLENDER_USER_RESOURCES=$U FRESING_NO_WELCOME=1 FRESING_NO_USAGE=1 timeout 1500 xvfb-run -a -s "-screen 0 1920x1080x24" \
  $B -p 0 0 1920 1080 --app-template fresing_render $SIMF "$F" --python /home/user/w/scripts/m_view.py -- "$O" "$@" > "$O.log" 2>&1
grep "^0415\|Error\|Traceback" "$O.log" | cut -c1-400
