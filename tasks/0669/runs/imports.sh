#!/bin/bash
# Task 0669: the imports of 0552, one at a time (nothing else heavy runs meanwhile), on 0.2.523
export BLENDER_USER_RESOURCES=~/fr_user
B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
cd /home/user/CAD-render-animation
J=/tmp/w/imports.jsonl
S="/tmp/w/stressA/Fresing stress topside.step"
until [ -f "$S" ] && [ -f "/tmp/w/stressB/Fresing stress topside rev B.step" ] && [ -f /tmp/w/ship100k.joints.json ] && [ -f /tmp/w/ship25kB.joints.json ]; do sleep 10; done
sleep 5
# the small source project for Add model from project (the tiny ship, 2,863 parts)
$B -b --python tasks/0669/prep.py -- import /tmp/w/shiptiny.step /tmp/w/src.blend normal /tmp/w/imports_src.jsonl > /tmp/w/imp_src.log 2>&1
for i in 1 2 3; do $B -b --python tasks/0669/prep.py -- import "$S" /tmp/w/stress.blend normal $J > /tmp/w/imp_sn$i.log 2>&1; done
$B -b --python tasks/0669/prep.py -- import "$S" - draft $J > /tmp/w/imp_sd1.log 2>&1
FR0669_KEEP_CACHE=1 $B -b --python tasks/0669/prep.py -- import "$S" - normal $J > /tmp/w/imp_snc.log 2>&1
cp /tmp/w/stress.blend /tmp/w/stress_u.blend; $B -b /tmp/w/stress_u.blend --python tasks/0669/prep.py -- update "/tmp/w/stressB/Fresing stress topside rev B.step" $J > /tmp/w/upd_s1.log 2>&1
$B -b --python tasks/0669/prep.py -- import /tmp/w/ship25k.step /tmp/w/ship25k.blend normal $J > /tmp/w/imp_25.log 2>&1
cp /tmp/w/ship25k.blend /tmp/w/ship25k_u.blend; $B -b /tmp/w/ship25k_u.blend --python tasks/0669/prep.py -- update /tmp/w/ship25kB.step $J > /tmp/w/upd_25.log 2>&1
rm -f /tmp/w/ship25k_u.blend /tmp/w/stress_u.blend
$B -b --python tasks/0669/prep.py -- import /tmp/w/ship100k.step /tmp/w/ship100k.blend normal $J > /tmp/w/imp_100.log 2>&1
echo done > /tmp/w/imports.done
