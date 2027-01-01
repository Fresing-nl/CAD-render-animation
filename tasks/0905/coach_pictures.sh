#!/bin/bash
# The pictures of the page tasks/0905_page/d1 (task 0905d1), three at a time, 5 to 10 minutes on 4 cores: bash tasks/0905/coach_pictures.sh [only names that match]
cd "$(dirname "$0")/../.."
OUT=$(mktemp -d); IMG=${TOIMG:-tasks/0905_page/d1/img}; PY=~/venv/bin/python
CORNER='11,10,2.4 -8,0,1.9 36 .5'
R='rail_regional_end rail_regional_mid -rail_regional_end'
ORANGE='{"scheme":"halves","c1":"RAL 7035","c2":"RAL 2003"}'
LILAC='{"scheme":"broad","c1":"RAL 4005","c2":"RAL 9016"}'
TURQ='{"scheme":"line","c1":"RAL 9016","c2":"RAL 5018"}'
GREEN='{"scheme":"broad","c1":"RAL 6018","c2":"RAL 9010"}'
NIGHT='{"scheme":"line","c1":"RAL 4007","c2":"RAL 1015"}'
jobs() { cat <<J
regional|$R --paint '$GREEN' --cam '$CORNER'
intercity|rail_intercity_end rail_intercity_mid -rail_intercity_end --paint '$ORANGE' --cam '$CORNER'
double|rail_double_end rail_double_mid -rail_double_end --paint '$LILAC' --cam '11,10,2.4 -8,0,2.1 36 .5'
fast|rail_fast_end rail_fast_mid rail_fast_mid --paint '$TURQ' --cam '13,10,2.4 -8,0,1.9 36 .5'
fast_power|rail_fast_power rail_fast_shared_end rail_fast_shared_mid --paint '$TURQ' --cam '13,10,2.4 -8,0,1.9 36 .5'
hauled|rail_electric rail_coach rail_coach --cam '18,13,3.0 -14,0,1.8 40 .5'
night|rail_coach_cab rail_sleeper rail_sleeper --paint '$NIGHT' --cam '16,13,3.0 -14,0,1.8 40 .5'
diesel|rail_diesel_car --paint '$ORANGE' --cam '$CORNER'
light|rail_light_end rail_light_power -rail_light_end --paint '$GREEN' --cam '$CORNER'
side|rail_intercity_mid --paint '$ORANGE' --cam '-13.3,17,2.0 -13.3,0,2.0 24 .28'
double_side|rail_double_mid --paint '$LILAC' --cam '-13.5,17,2.3 -13.5,0,2.3 24 .30'
nose|rail_regional_end --paint '$GREEN' --cam '5.6,3.6,1.8 -1.6,.2,1.9 38 .62'
nose_tall|rail_double_end --paint '$LILAC' --cam '5.6,3.6,1.9 -1.6,.2,2.2 36 .62'
nose_slope|rail_intercity_end --paint '$ORANGE' --cam '5.6,3.8,1.8 -2.0,.2,1.9 38 .62'
nose_fast|rail_fast_end --paint '$TURQ' --cam '6,4.6,1.8 -3.0,.2,1.8 38 .62'
nose_flat|rail_coach_cab --paint '$NIGHT' --cam '6.0,3.6,1.8 -1.2,.2,1.9 38 .62'
window|rail_regional_end --paint '$GREEN' --cam '-10.4,4.4,2.0 -11.2,0,1.8 32 .62'
door|rail_regional_end --paint '$GREEN' --cam '-5.0,4.6,1.9 -6.6,0,1.8 30 .75'
bogie|rail_coach --cam '-1.6,4.3,1.1 -3.7,1.0,.72 40 .6'
bogie_power|rail_regional_end --paint '$GREEN' --cam '-1.6,4.2,1.0 -3.4,1.0,.66 40 .6'
between|rail_coach rail_coach --cam '-23.4,4.4,1.9 -26.4,.4,1.8 34 .75'
roof|rail_regional_end rail_regional_mid --paint '$GREEN' --cam '-16,7.6,7.4 -25,0,3.7 38 .55'
dusk|rail_regional_end rail_regional_mid --paint '$GREEN' --dusk --cam '9,9,2.2 -8,0,1.9 36 .5'
dusk_window|rail_intercity_mid --paint '$ORANGE' --dusk --cam '-10.4,4.2,2.2 -12.0,0,2.1 30 .6'
dusk_night|rail_sleeper --paint '$NIGHT' --dusk --cam '-10.0,4.6,2.3 -13.0,0,2.2 32 .55'
dusk_rear|rail_regional_mid -rail_regional_end --paint '$GREEN' --dusk --cam '-44,8,2.2 -31,0,1.9 38 .5'
c_dining|rail_intercity_mid --each '{"body_inside":"dining","body_people":"many"}' --paint '$ORANGE' --dusk --cam '-10.4,4.2,2.2 -12.0,0,2.1 30 .6'
c_first|rail_intercity_mid --each '{"body_inside":"first"}' --paint '$ORANGE' --dusk --cam '-10.4,4.2,2.2 -12.0,0,2.1 30 .6'
c_single|rail_coach --cam '-13.3,17,2.0 -13.3,0,2.0 24 .28'
c_small|rail_coach --each '{"body_panes":"small"}' --cam '-13.3,17,2.0 -13.3,0,2.0 24 .28'
c_skirt|rail_coach --each '{"body_panes":"band","body_skirt":"full"}' --cam '-13.3,17,2.0 -13.3,0,2.0 24 .28'
c_grilles|rail_coach --each '{"body_panes":"grilles"}' --cam '-13.3,17,2.0 -13.3,0,2.0 24 .28'
c_mask|rail_regional_end --each '{"head_mask":"slim","head_lamps":"slim","head_sign":"special"}' --paint '$GREEN' --cam '5.6,3.6,1.8 -1.6,.2,1.9 38 .62'
c_cover|rail_fast_end --each '{"head_cover":"shut","head_lamps":"slim"}' --paint '$TURQ' --cam '6,4.6,1.8 -3.0,.2,1.8 38 .62'
p_works|rail_regional_end --dirt .35 --paint '{"scheme":"one","c1":"RAL 1021","wear":"worn"}' --cam '$CORNER'
p_one|rail_regional_end --paint '{"scheme":"one","c1":"RAL 3020"}' --cam '$CORNER'
p_swoosh|rail_regional_end --paint '{"scheme":"swoosh","c1":"RAL 9016","c2":"RAL 5015"}' --cam '$CORNER'
p_halves|rail_regional_end --paint '{"scheme":"halves","c1":"RAL 7016","c2":"RAL 2004"}' --cam '$CORNER'
near|$R --level near --paint '$GREEN' --cam '16,14,2.8 -10,0,1.8 40 .5'
traffic|$R --level light --paint '$GREEN' --cam '40,34,5 -12,0,1.8 60 .4'
grey|rail_regional_end --grey --cam '5.6,3.6,1.8 -1.6,.2,1.9 38 .62'
J
}
one() { n=${1%%|*}; a=${1#*|}; eval timeout 400 $PY -W ignore tools/coach_sheet.py --dirt .15 $a --out $OUT --tag $n --width 1100 --samples ${SAMPLES:-20} > $OUT/$n.log 2>&1
  f=$(ls $OUT/${n}1*.jpg 2>/dev/null | head -1); [ -n "$f" ] && mv "$f" $IMG/$n.jpg && echo "$n" || { echo "FAILED $n"; tail -3 $OUT/$n.log; }; }
export -f one; export OUT IMG PY SAMPLES
jobs | grep -E "^(${1:-.*})\|" | tr '\n' '\0' | xargs -0 -P 3 -I{} bash -c 'one "$1"' _ {}
