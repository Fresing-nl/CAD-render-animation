#!/bin/bash
export BLENDER_USER_RESOURCES=${RES:-$HOME/fr_user} FRESING_NO_WELCOME=1 FRESING_NO_USAGE=1 FRESING_WORKSPACE_START="All functions" OUT=$1 STRESS=$2
timeout ${TMO:-170} xvfb-run -a -s "-screen 0 1200x800x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 1200 800 --app-template fresing_render --enable-event-simulate --python r1.py > $1.log 2>&1
grep -a "R1\]\|Error\|error" $1.log | head -60
