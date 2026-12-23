#!/bin/bash
# run_app.sh <name> <script> [VAR=value …]: one real-app script in its own settings folder copy, at most 100 s
S=${SCR:-/tmp/claude-0/s/023091025020/scratchpad}/app; n=$1; s=$2; shift 2
rm -rf $S/u_$n; cp -r $S/fr_user $S/u_$n
env "$@" FRESING_NO_WELCOME=1 FRESING_NO_USAGE=1 FRESING_WORKSPACE_START="All functions" BLENDER_USER_RESOURCES=$S/u_$n UITEST_OUT=$S/o_$n \
  timeout ${T:-100} xvfb-run -a -s "-screen 0 1800x1200x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 1800 1200 \
  --app-template fresing_render --enable-event-simulate --python $s > $S/$n.log 2>&1
echo "$n exit $?"; grep -aE "^\[0829c\]|Error|SIGSEGV|crash" $S/$n.log | tail -${L:-8}; rm -rf $S/u_$n
