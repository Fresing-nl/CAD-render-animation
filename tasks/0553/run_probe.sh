#!/bin/bash
# usage: run_probe.sh <model.step> <out folder> [extra env assignments …]
# runs tasks/0553/probe_clicks.py in the real app (settings folder ~/fr_user from tools/web_install_app.py)
M=$1; O=$2; shift 2
mkdir -p "$O"
env "$@" PROBE_MODEL="$M" PROBE_OUT="$O" BLENDER_USER_RESOURCES=$HOME/fr_user FRESING_NO_WELCOME=1 \
  FRESING_WORKSPACE_START="All functions" timeout 3000 xvfb-run -a -s "-screen 0 2560x1440x24" \
  $HOME/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 2560 1440 --app-template fresing_render \
  --enable-event-simulate --python "$(dirname "$0")/probe_clicks.py" > "$O/out.log" 2>&1
echo "exit $?"
