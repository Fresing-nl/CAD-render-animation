#!/bin/bash
export BLENDER_USER_RESOURCES=~/fr_user
B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
cd /home/user/CAD-render-animation
ev() {
  cp "$1" /tmp/w/ev_project.blend
  timeout 7200 xvfb-run -a -s "-screen 0 1800x1200x24" $B /tmp/w/ev_project.blend --app-template fresing_render --enable-event-simulate \
    --python tasks/0552/everyday.py -- "$3" "$2" src=/tmp/w/small/src.blend $4 > "$3.out" 2>&1
}
ev /tmp/w/ship100k.blend /tmp/w/ship100k.joints.json /tmp/w/ev_100k_b "only=build,camera_curve,queue,sea,settings,save nostart=1"
ev /tmp/w/stress.blend "/tmp/w/stressA/Fresing stress topside.joints.json" /tmp/w/ev_stress_b "only=build,camera_curve,queue,settings"
echo done > /tmp/w/runs3.done
