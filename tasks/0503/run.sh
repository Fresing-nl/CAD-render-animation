#!/bin/bash
# Study 0503: run the real-app driver (web machine set-up of CLAUDE.md section 4). $1 = out folder, then options.
OUT=${1:-/tmp/0503_drive}; shift
mkdir -p "$OUT"
BLENDER_USER_RESOURCES=~/fr_user timeout ${TIMEOUT:-900} xvfb-run -a -s "-screen 0 2560x1440x24" \
  ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 2560 1440 --app-template fresing_render \
  --enable-event-simulate --python "$(dirname "$0")/drive.py" -- "$OUT" "$@" > "$OUT/blender.log" 2>&1
grep "^\[0503\] \(PASS\|FAIL\|ERROR\|FAILS\|done\|gave\)" "$OUT/blender.log"
