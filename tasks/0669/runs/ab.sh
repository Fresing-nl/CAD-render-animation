#!/bin/bash
# Task 0669: the same projects, the same drag script, in 0.2.389 (0552's version, its own settings folder) and in
# 0.2.523 – background Blender, one at a time. Is the higher per-update floor the app or the machine?
B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
cd /home/user/CAD-render-animation
for v in 389 523; do
  if [ $v = 389 ]; then U=~/fr_user389; else U=~/fr_user; fi
  for p in stress ship25k; do
    if [ $p = stress ]; then S="/tmp/w/stressA/Fresing stress topside.joints.json"; else S=/tmp/w/$p.joints.json; fi
    cp /tmp/w/$p.blend /tmp/w/prof/ab.blend
    BLENDER_USER_RESOURCES=$U timeout 1200 $B -b /tmp/w/prof/ab.blend --python tasks/0669/drag_profile.py -- "$S" /tmp/w/prof/ab_${v}_$p.txt > /tmp/w/prof/ab_${v}_$p.out 2>&1
    echo "$v $p: $(head -1 /tmp/w/prof/ab_${v}_$p.txt)"
  done
done
