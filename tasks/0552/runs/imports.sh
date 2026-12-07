#!/bin/bash
# Task 0552: the imports, one at a time (nothing else heavy runs meanwhile)
export BLENDER_USER_RESOURCES=~/fr_user
B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
cd /home/user/CAD-render-animation
J=/tmp/w/imports.jsonl
S="/tmp/w/stressA/Fresing stress topside.step"
for i in 1 2 3; do $B -b --python tasks/0552/prep.py -- import "$S" - draft $J > /tmp/w/imp_sd$i.log 2>&1; done
for i in 1 2 3; do $B -b --python tasks/0552/prep.py -- import "$S" /tmp/w/stress.blend normal $J > /tmp/w/imp_sn$i.log 2>&1; done
FR0552_KEEP_CACHE=1 $B -b --python tasks/0552/prep.py -- import "$S" - normal $J > /tmp/w/imp_snc.log 2>&1
for i in 1 2 3; do cp /tmp/w/stress.blend /tmp/w/stress_u.blend; $B -b /tmp/w/stress_u.blend --python tasks/0552/prep.py -- update "/tmp/w/stressB/Fresing stress topside rev B.step" $J > /tmp/w/upd_s$i.log 2>&1; done
$B -b --python tasks/0552/prep.py -- import /tmp/w/ship25k.step /tmp/w/ship25k.blend normal $J > /tmp/w/imp_25.log 2>&1
cp /tmp/w/ship25k.blend /tmp/w/ship25k_u.blend; $B -b /tmp/w/ship25k_u.blend --python tasks/0552/prep.py -- update /tmp/w/ship25kB.step $J > /tmp/w/upd_25.log 2>&1
$B -b --python tasks/0552/prep.py -- import /tmp/w/ship100k.step /tmp/w/ship100k.blend normal $J > /tmp/w/imp_100.log 2>&1
echo done > /tmp/w/imports.done
