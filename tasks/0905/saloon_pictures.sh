#!/bin/bash
# The pictures of tasks/0905_page/h (task 0905h): bash tasks/0905/saloon_pictures.sh [name …]   GREY=1: the same without colour. WIDTH, SAMPLES, OUT.
cd "$(dirname "$0")/../.."
OUT=${OUT:-tasks/0905_page/h/img}; W=${WIDTH:-1400}; N=${SAMPLES:-48}; g=${GREY:+--plain}
RED='{"scheme":"line","c1":"RAL 9006","c2":"RAL 3020","wear":0.35}'; IVORY='{"scheme":"broad","c1":"RAL 6005","c2":"RAL 1015","wear":0.3}'; TURQ='{"scheme":"line","c1":"RAL 9016","c2":"RAL 5018","wear":0.2}'
CREAM='{"scheme":"line","c1":"RAL 1015","c2":"RAL 6005","wear":0.4}'; WORN='{"scheme":"line","c1":"RAL 9006","c2":"RAL 3020","wear":0.9}'
in_() { name=$1; shift; [ -n "$ONLY" ] && ! grep -qw "$name" <<<"$ONLY" && return; ~/venv/bin/python tools/saloon_sheet.py "$@" --out "$OUT" --tag "$name" --width "$W" --samples "$N" $g 2>&1 | grep "ready\|: [0-9]* s\|rror"; }
ONLY="$*"
in_ metro rail_metro_mid --outside tunnel --paint "$RED" --set '{"body_people":"few"}' --before rail_metro_mid --after rail_metro_mid --cam 'long -14.9,.30,2.72 -6,-.2,2.0 18' --cam 'seat -9.45,.99,2.30 -7.17,-.48,2.3 17'
in_ metroworn rail_metro_mid --outside tunnel --paint "$WORN" --dirt .5 --set '{"body_people":"none"}' --cam 'near -12.35,-.20,2.05 -12.80,-1.0,1.62 28'
in_ tube rail_metro_tube --outside tunnel --paint "$IVORY" --set '{"body_people":"few"}' --before rail_metro_tube --cam 'end -14.5,.40,2.05 -5,-.15,1.40 17'
in_ tram rail_tram_mid --outside street --paint "$TURQ" --set '{"body_people":"few"}' --before rail_tram_end --after rail_tram_end --cam 'end -5.9,.05,1.95 0,-.05,1.35 17'
in_ tramnight rail_tram_mid --outside street --night --ev 1.6 --paint "$TURQ" --set '{"body_people":"few"}' --before rail_tram_end --after rail_tram_end --eyes seat
in_ oldnight rail_tram_old --outside street --night --ev 2.2 --paint "$CREAM" --set '{"body_people":"few"}' --cam 'long -12.4,.05,2.35 -3,0,1.75 18'
in_ cab rail_tram_end --outside street --paint "$TURQ" --after rail_tram_mid --eyes cab
