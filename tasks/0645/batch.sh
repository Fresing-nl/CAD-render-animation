#!/bin/bash
# task 0645: run render_photo.py over a list of jobs, one at a time (4 cores); one RESULT line per job in $LOG
# usage: batch.sh <log.jsonl> <jobs file: one line of render_photo.py arguments per job>
LOG=$1; JOBS=$2
cd "$(dirname "$0")/../.."
while read -r line; do
  [ -z "$line" ] && continue
  case "$line" in \#*) continue;; esac
  out=$(echo "$line" | sed -n 's/.*--out \([^ ]*\).*/\1/p')
  [ -f "$out" ] && continue
  ~/venv/bin/python tasks/0645/render_photo.py $line 2>&1 | grep "^RESULT" | sed 's/^RESULT //' >> "$LOG"
done < "$JOBS"
echo done >> "$LOG.done"
