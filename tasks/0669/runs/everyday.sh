#!/bin/bash
# Task 0669: 0552's everyday driver on the 3 projects, one at a time (after the imports). As 0552's runs2/3/4.sh.
export BLENDER_USER_RESOURCES=~/fr_user
B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
cd /home/user/CAD-render-animation
ev() {  # project sheet out [extra]
  cp "$1" /tmp/w/ev_project.blend
  timeout 7200 xvfb-run -a -s "-screen 0 1800x1200x24" $B /tmp/w/ev_project.blend --app-template fresing_render --enable-event-simulate \
    --python tasks/0669/everyday.py -- "$3" "$2" src=/tmp/w/src.blend $4 > "$3.out" 2>&1
}
ev /tmp/w/stress.blend "/tmp/w/stressA/Fresing stress topside.joints.json" /tmp/w/ev_stress "skip=save_split"
ev /tmp/w/ship25k.blend /tmp/w/ship25k.joints.json /tmp/w/ev_25k "skip=save_split"
ev /tmp/w/ship100k.blend /tmp/w/ship100k.joints.json /tmp/w/ev_100k "nostart=1 skip=save_split"
echo done > /tmp/w/everyday.done
