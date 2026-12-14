#!/bin/bash
# Task 0680: the prototype's runs. usage: bash run_all.sh <out dir> <libs with asyncua + websockets> <python with
# asyncua + playwright>. Every server listens on 127.0.0.1 only.
set -u
OUT=$1; LIBS=$2; PY=$3; HERE=$(cd "$(dirname "$0")" && pwd); BPY=~/venv/bin/python
mkdir -p "$OUT"
run() {  # name model logic port panelport seconds scenario [server args] -- [sim args]
  local name=$1 model=$2 logic=$3 port=$4 pport=$5 secs=$6 scen=$7; shift 7
  if [ -n "${ONLY:-}" ] && [[ " $ONLY " != *" $name "* ]]; then return; fi   # ONLY="crane_plc" runs only that
  local sargs=() simargs=(); while [ $# -gt 0 ] && [ "$1" != "--" ]; do sargs+=("$1"); shift; done; [ $# -gt 0 ] && shift
  simargs=("$@"); mkdir -p "$OUT/$name"; local sp=""
  if [ "$logic" = plc ]; then
    $PY "$HERE/plc_server.py" --port $port --model $model --log "$OUT/$name/server.jsonl" "${sargs[@]}" \
      > "$OUT/$name/server.txt" 2>&1 & sp=$!; sleep 3
  fi
  $BPY "$HERE/sim_bpy.py" --model $model --logic $logic --url opc.tcp://127.0.0.1:$port --seconds $secs \
       --out "$OUT/$name" --libs "$LIBS" --panel-port $pport "${simargs[@]}" > "$OUT/$name/sim.txt" 2>&1 & local cp=$!
  sleep 14
  $PY "$HERE/drive_panel.py" --url http://127.0.0.1:$pport/ --scenario $scen --shot "$OUT/$name/panel.png" \
      > "$OUT/$name/drive.txt" 2>&1
  wait $cp; [ -n "$sp" ] && kill $sp
}
run gantry_plc gantry plc 4861 8682 75 gantry
run gantry_own gantry own 4862 8683 75 gantry
run crane_plc crane plc 4863 8684 62 crane --model crane -- --pictures auto
run guard_real gantry plc 4864 8685 30 guard --real
python3 "$HERE/summarize.py" "$OUT"/gantry_plc "$OUT"/gantry_own "$OUT"/crane_plc "$OUT"/guard_real > "$OUT/summary.json"
echo done
