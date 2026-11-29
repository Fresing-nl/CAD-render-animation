#!/bin/bash
# pmp.sh <user> <blend> <out> <phase> [knobs] - poor man's profiler: 40 gdb stacks of the main thread during the loop
U=$1; F=$2; O=$3; PH=$4; shift 4
/home/user/w/scripts/run_app.sh $U $F $O $PH "$@" &
until [ -f "$O.go" ]; do sleep 1; done
sleep 2
PID=$(pgrep -x blender | head -1)
rm -f "$O.stacks"; cat /proc/$PID/maps > "$O.maps"
for i in $(seq 1 60); do
  gdb -batch -p $PID -ex "set pagination off" -ex "thread apply all bt 40" 2>/dev/null | grep -v "^\[New\|^\[Thread\|^$" >> "$O.stacks"
  echo "=====SAMPLE" >> "$O.stacks"
  sleep 0.2
done
wait
