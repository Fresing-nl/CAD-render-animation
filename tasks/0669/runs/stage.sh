#!/bin/bash
# Task 0669: the runs after the container restart (14 Dec 08:00), each stage < 2 h, one at a time.
#   bash stage.sh A|B1|B2|C1|C2|D
export BLENDER_USER_RESOURCES=~/fr_user
B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
cd /home/user/CAD-render-animation
ev() {  # project sheet out [extra]
  cp "$1" /tmp/w/ev_project.blend
  timeout 6600 xvfb-run -a -s "-screen 0 1800x1200x24" $B /tmp/w/ev_project.blend --app-template fresing_render --enable-event-simulate \
    --python tasks/0669/everyday.py -- "$3" "$2" src=/tmp/w/src.blend $4 > "$3.out" 2>&1
}
nf() {  # project sheet out
  cp "$1" /tmp/w/nf_project.blend
  timeout 5400 xvfb-run -a -s "-screen 0 1800x1200x24" $B /tmp/w/nf_project.blend --app-template fresing_render --enable-event-simulate \
    --python tasks/0669/newfeatures.py -- "$3" "$2" > "$3.out" 2>&1
}
S="/tmp/w/stressA/Fresing stress topside.joints.json"
case "$1" in
  A)  ev /tmp/w/ship25k.blend /tmp/w/ship25k.joints.json /tmp/w/ev_25k_b "only=camera_curve,queue,sea,settings,save"
      nf /tmp/w/stress.blend "$S" /tmp/w/nf_stress ;;
  R)  # 14 Dec: the stress drag again alone (47 ms in the first run?), and multicrane + sling after the script's fix
      ev /tmp/w/stress.blend "$S" /tmp/w/ev_stress_drag "only=drag,build"
      cp /tmp/w/stress.blend /tmp/w/nf_project.blend
      timeout 3600 xvfb-run -a -s "-screen 0 1800x1200x24" $B /tmp/w/nf_project.blend --app-template fresing_render --enable-event-simulate \
        --python tasks/0669/newfeatures.py -- /tmp/w/nf_stress_b "$S" only=multicrane,sling > /tmp/w/nf_stress_b.out 2>&1 ;;
  B1) ev /tmp/w/ship100k.blend /tmp/w/ship100k.joints.json /tmp/w/ev_100k "only=drag,undo_after_drag,joint_create,structure_click,click_view,joint_row,xviews" ;;
  B2) ev /tmp/w/ship100k.blend /tmp/w/ship100k.joints.json /tmp/w/ev_100k_b "nostart=1 only=build,add_from_project,hand_keys,camera_curve,queue,sea,settings,save" ;;
  C1) nf /tmp/w/ship25k.blend /tmp/w/ship25k.joints.json /tmp/w/nf_25k ;;
  C2) nf /tmp/w/ship100k.blend /tmp/w/ship100k.joints.json /tmp/w/nf_100k ;;
  D)  # the import from a kept Normal cache (0552's order: the Normal imports just before it)
      $B -b --python tasks/0669/prep.py -- import "/tmp/w/stressA/Fresing stress topside.step" - normal /tmp/w/imports2.jsonl > /tmp/w/imp_sn4.log 2>&1
      FR0669_KEEP_CACHE=1 $B -b --python tasks/0669/prep.py -- import "/tmp/w/stressA/Fresing stress topside.step" - normal /tmp/w/imports2.jsonl > /tmp/w/imp_snc2.log 2>&1 ;;
esac
echo "stage $1 done"
