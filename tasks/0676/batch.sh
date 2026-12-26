#!/bin/bash
# task 0676: run render_one.py over a jobs file, one job at a time (4 cores); one RESULT line per job in $LOG
# usage: batch.sh <log.jsonl> <jobs file: one line of render_one.py arguments per job>
LOG=$1; JOBS=$2
cd "$(dirname "$0")/../.."
while read -r line; do
  [ -z "$line" ] && continue
  out=$(echo "$line" | sed -n 's/.*--out \([^ ]*\).*/\1/p')
  [ -f "$out" ] && continue
  FRESING_NO_USAGE=1 FRESING_NO_WELCOME=1 timeout 2400 ~/venv/bin/python tasks/0676/render_one.py $line 2>&1 \
    | grep "^RESULT" | sed 's/^RESULT //' >> "$LOG"
done < "$JOBS"
echo done >> "$LOG.done"
