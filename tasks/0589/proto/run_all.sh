#!/bin/bash
# Task 0589: the prototype's measurements. usage: bash run_all.sh <out dir> <asyncua site-packages> <python with asyncua>
set -u
OUT=$1; LIBS=$2; PY=$3; HERE=$(cd "$(dirname "$0")" && pwd); BPY=~/venv/bin/python
mkdir -p "$OUT"
server_cpu() { awk '{print ($14+$15)/100}' /proc/$1/stat; }
one() {   # name port seconds rate extra-client-args...
  local name=$1 port=$2 secs=$3 rate=$4; shift 4
  $PY "$HERE/plc_server.py" --port $port > "$OUT/$name.server.txt" 2>&1 & local sp=$!
  sleep 8
  local c0; c0=$(server_cpu $sp)
  $BPY "$HERE/plc_client_bpy.py" --url opc.tcp://127.0.0.1:$port --seconds $secs --rate $rate --out "$OUT/$name" \
       --libs "$LIBS" "$@" > "$OUT/$name.client.txt" 2>&1
  local c1; c1=$(server_cpu $sp); kill $sp
  python3 "$HERE/summarize.py" "$OUT/$name/log.json" > "$OUT/$name.summary.json"
  echo "$name server_cpu_s_whole_run $(echo "$c1 - $c0" | bc)" >> "$OUT/server_cpu.txt"
}
one rate60 4850 20 60
one rate30 4851 20 30
one fastest 4852 15 0
one pictures 4853 20 10 --pictures 4
# the dropped link: the server stops after 43 s (~10 s into the client's live run), is started again 7 s later
$PY "$HERE/plc_server.py" --port 4854 --stop-after 43 > "$OUT/drop.server1.txt" 2>&1 &
sleep 8
$BPY "$HERE/plc_client_bpy.py" --url opc.tcp://127.0.0.1:4854 --seconds 30 --rate 30 --out "$OUT/drop" --libs "$LIBS" \
     > "$OUT/drop.client.txt" 2>&1 &
cp=$!
sleep 42   # the server stops at 43 s; it is started again at ~50 s
$PY "$HERE/plc_server.py" --port 4854 > "$OUT/drop.server2.txt" 2>&1 & sp2=$!
wait $cp; kill $sp2
python3 "$HERE/summarize.py" "$OUT/drop/log.json" > "$OUT/drop.summary.json"
echo done
