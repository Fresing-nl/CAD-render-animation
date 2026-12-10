#!/bin/bash
# Task 0587: the stress model read by the STEP reader as an import runs it (helpers: all cores but one), today vs the
# two prototypes of tube_mesh.rings; twice each, cache folder new every time. Prints the reader's own seconds.
#   bash tasks/0587/time_import.sh <stress.step> <work dir>
STEP=$1; W=$2; R=$(cd "$(dirname "$0")/../.." && pwd)
mkdir -p "$W"
for rep in 1 2; do
  for how in "" numpy rust; do
    rm -rf "$W/c"
    FRESING_0587_RINGS=$how ~/venv/bin/python "$R/fresing_render/importer/step_reader.py" "$STEP" "$W/c" > "$W/log.txt" 2>&1
    python3 - "$W/log.txt" "${how:-today}" <<'PY'
import json, sys
st = [json.loads(l) for l in open(sys.argv[1]) if l.startswith("{")][-1].get("stats", {})
print(f"{sys.argv[2]:6} total {st.get('seconds_total')} s  mesh {st.get('seconds_mesh')} s  read {st.get('seconds_read')} s  helpers {st.get('mesh_helpers')}")
PY
  done
done
