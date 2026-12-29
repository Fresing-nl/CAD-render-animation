#!/bin/bash
# The pictures of the page tasks/0905_page/d2 (task 0905d2), three at a time, 5 to 10 minutes on 4 cores: bash tasks/0905/city_pictures.sh [only names that match]
cd "$(dirname "$0")/../.."
OUT=$(mktemp -d); IMG=${TOIMG:-tasks/0905_page/d2/img}; PY=~/venv/bin/python
RED='{"scheme":"line","c1":"RAL 9006","c2":"RAL 3020"}'
IVORY='{"scheme":"broad","c1":"RAL 6005","c2":"RAL 1015"}'
TURQ='{"scheme":"line","c1":"RAL 9016","c2":"RAL 5018"}'
CREAM='{"scheme":"halves","c1":"RAL 1015","c2":"RAL 6005"}'
M='rail_metro_end rail_metro_mid -rail_metro_end'
T='rail_tram_end rail_tram_mid rail_tram_short rail_tram_mid -rail_tram_end'
NOSE='5.4,3.6,1.8 -1.2,.2,1.8 38 .62'
MSIDE='-9.4,15,2.0 -9.4,0,1.9 24 .30'
TSIDE='-9.6,11,1.9 -9.6,0,1.75 26 .36'
jobs() { cat <<J
metro|$M --lit --paint '$RED' --cam '11,10,2.4 -8,0,1.8 36 .5'
metro_nose|rail_metro_end --lit --paint '$RED' --cam '$NOSE'
metro_door|rail_metro_mid --lit --paint '$RED' --cam '-7.0,4.6,2.0 -9.6,0,1.9 32 .62'
metro_side|rail_metro_mid --lit --paint '$RED' --cam '$MSIDE'
metro_bogie|rail_metro_mid --paint '$RED' --cam '-1.2,4.1,1.0 -3.2,1.1,.62 40 .6'
metro_couple|rail_metro_end --paint '$RED' --cam '2.6,1.5,1.35 -.1,0,1.0 40 .6'
metro_dusk|rail_metro_end rail_metro_mid --paint '$RED' --dusk --cam '9,9,2.2 -8,0,1.8 36 .5'
metro_window|rail_metro_mid --paint '$RED' --dusk --cam '-7.6,4.2,2.2 -9.4,0,2.0 30 .6'
tube|rail_metro_tube rail_metro_tube --lit --paint '$IVORY' --cam '10,8.5,2.0 -7,0,1.5 34 .5'
tube_nose|rail_metro_tube --lit --paint '$IVORY' --cam '4.8,3.0,1.6 -1.0,.1,1.5 36 .62'
tube_side|rail_metro_tube --lit --paint '$IVORY' --cam '-8.3,14,1.7 -8.3,0,1.5 24 .28'
tube_dusk|rail_metro_tube --paint '$IVORY' --dusk --cam '-5.6,4.0,1.8 -8.0,0,1.7 30 .62'
tram|$T --street --lit --paint '$TURQ' --cam '9,8.5,2.2 -8,0,1.6 36 .48'
tram_nose|rail_tram_end --street --lit --paint '$TURQ' --cam '5.2,3.4,1.7 -1.0,.2,1.75 38 .62'
tram_side|rail_tram_end rail_tram_mid rail_tram_short --street --lit --paint '$TURQ' --cam '$TSIDE'
tram_bellows|rail_tram_end rail_tram_mid --street --lit --paint '$TURQ' --cam '-3.2,4.4,2.0 -5.6,.4,1.8 34 .7'
tram_roof|$T --street --paint '$TURQ' --cam '-6,7.0,7.2 -13.5,0,3.3 38 .55'
tram_dusk|$T --street --paint '$TURQ' --dusk --cam '8,8,2.0 -7,0,1.6 36 .5'
tram_bogie|rail_tram_short --each '{"body_wheels":"open"}' --paint '$TURQ' --cam '-.6,3.4,.9 -2.4,.9,.45 40 .6'
old|rail_tram_old --street --lit --paint '$CREAM' --cam '9,8,2.2 -5.5,0,1.6 34 .5'
old_nose|rail_tram_old --street --lit --paint '$CREAM' --cam '5.0,3.2,1.7 -.8,.2,1.65 36 .62'
old_side|rail_tram_old --street --lit --paint '$CREAM' --cam '-7,13,1.9 -7,0,1.6 24 .30'
old_bogie|rail_tram_old --paint '$CREAM' --cam '-1.6,3.6,.9 -3.5,.9,.45 38 .6'
old_dusk|rail_tram_old --street --paint '$CREAM' --dusk --cam '8,7.4,2.0 -5.0,0,1.6 34 .5'
m_doors|rail_metro_mid --each '{"body_leaves":"outside"}' --lit --paint '$RED' --cam '$MSIDE'
m_inside|rail_metro_mid --each '{"body_inside":"mixed","body_people":"many"}' --paint '$RED' --dusk --cam '-7.6,4.2,2.2 -9.4,0,2.0 30 .6'
m_mask|rail_metro_end --each '{"head_mask":"slim","head_lamps":"round","head_sign":"ring","head_way_out":"yes"}' --lit --paint '$RED' --cam '$NOSE'
t_wheels|rail_tram_end rail_tram_mid rail_tram_short --each '{"body_wheels":"open","body_panes":"single"}' --street --lit --paint '$TURQ' --cam '$TSIDE'
t_mask|rail_tram_end --each '{"head_mask":"slim","head_lamps":"slim","head_eyes":"cameras","head_sign":"tram2"}' --street --lit --paint '$TURQ' --cam '5.2,3.4,1.7 -1.0,.2,1.75 38 .62'
t_inside|rail_tram_mid --each '{"body_inside":"along","body_people":"many"}' --paint '$TURQ' --dusk --cam '-1.6,4.2,2.0 -3.6,0,1.7 32 .6'
p_one|$T --street --lit --paint '{"scheme":"one","c1":"RAL 1021"}' --cam '9,8.5,2.2 -8,0,1.6 36 .48'
p_swoosh|$T --street --lit --paint '{"scheme":"swoosh","c1":"RAL 9016","c2":"RAL 3020"}' --cam '9,8.5,2.2 -8,0,1.6 36 .48'
p_halves|$M --lit --paint '{"scheme":"halves","c1":"RAL 7016","c2":"RAL 2004"}' --cam '11,10,2.4 -8,0,1.8 36 .5'
p_works|$M --dirt .35 --lit --paint '{"scheme":"one","c1":"RAL 5015","wear":"worn"}' --cam '11,10,2.4 -8,0,1.8 36 .5'
near|$T --level near --street --lit --paint '$TURQ' --cam '14,12,2.6 -8,0,1.6 38 .5'
traffic|$T --level light --street --lit --paint '$TURQ' --cam '34,28,4.5 -9,0,1.5 60 .4'
grey|rail_tram_end --grey --cam '5.2,3.4,1.7 -1.0,.2,1.75 38 .62'
J
}
one() { n=${1%%|*}; a=${1#*|}; eval timeout 400 $PY -W ignore tools/coach_sheet.py --dirt .15 $a --out $OUT --tag $n --width 1100 --samples ${SAMPLES:-20} > $OUT/$n.log 2>&1
  f=$(ls $OUT/${n}1*.jpg 2>/dev/null | head -1); [ -n "$f" ] && mv "$f" $IMG/$n.jpg && echo "$n" || { echo "FAILED $n"; tail -3 $OUT/$n.log; }; }
export -f one; export OUT IMG PY SAMPLES
jobs | grep -E "^(${1:-.*})\|" | tr '\n' '\0' | xargs -0 -P 3 -I{} bash -c 'one "$1"' _ {}
