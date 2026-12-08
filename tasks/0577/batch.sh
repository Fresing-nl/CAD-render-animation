#!/bin/bash
# runs the draft of every scene id given, one after the other; logs in <out>/<id>.log
APP=$1; OUT=$2; shift 2
for id in "$@"; do
  if [ -f "$OUT/$id.png" ]; then continue; fi
  timeout 1500 ~/venv/bin/python "$(dirname "$0")/draft.py" "$APP" "$id" "$OUT" > "$OUT/$id.log" 2>&1
  echo "$id exit $? $(grep -o '"render_s": [0-9.]*' "$OUT/$id.log")" >> "$OUT/batch.txt"
done
echo DONE >> "$OUT/batch.txt"
