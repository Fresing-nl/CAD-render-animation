#!/bin/bash
# Task 0669: the new features since 0.2.389 on the 3 projects, one at a time (after everyday.sh).
export BLENDER_USER_RESOURCES=~/fr_user
B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
cd /home/user/CAD-render-animation
nf() {  # project sheet out
  cp "$1" /tmp/w/nf_project.blend
  timeout 5400 xvfb-run -a -s "-screen 0 1800x1200x24" $B /tmp/w/nf_project.blend --app-template fresing_render --enable-event-simulate \
    --python tasks/0669/newfeatures.py -- "$3" "$2" > "$3.out" 2>&1
}
nf /tmp/w/stress.blend "/tmp/w/stressA/Fresing stress topside.joints.json" /tmp/w/nf_stress
nf /tmp/w/ship25k.blend /tmp/w/ship25k.joints.json /tmp/w/nf_25k
nf /tmp/w/ship100k.blend /tmp/w/ship100k.joints.json /tmp/w/nf_100k
echo done > /tmp/w/newfeatures.done
