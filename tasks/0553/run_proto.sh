#!/bin/bash
# usage: run_proto.sh <model.step> <out folder> [extra env assignments …] – tasks/0553/proto_pick.py in the real app
M=$1; O=$2; shift 2
mkdir -p "$O"
env "$@" PROTO_MODEL="$M" PROTO_OUT="$O" BLENDER_USER_RESOURCES=$HOME/fr_user FRESING_NO_WELCOME=1 \
  FRESING_WORKSPACE_START="All functions" timeout 3000 xvfb-run -a -s "-screen 0 2560x1440x24" \
  $HOME/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 2560 1440 --app-template fresing_render \
  --enable-event-simulate --python "$(dirname "$0")/proto_pick.py" > "$O/out.log" 2>&1
echo "exit $?"
