#!/bin/bash
# Task 0552: after the imports – the everyday driver on the 3 projects, the lay line, the Stress check lines. One at a time.
export BLENDER_USER_RESOURCES=~/fr_user
B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
cd /home/user/CAD-render-animation
X="xvfb-run -a -s -screen\ 0\ 1800x1200x24"
ev() {  # project sheet out [extra]
  cp "$1" /tmp/w/ev_project.blend
  timeout 7200 xvfb-run -a -s "-screen 0 1800x1200x24" $B /tmp/w/ev_project.blend --app-template fresing_render --enable-event-simulate \
    --python tasks/0552/everyday.py -- "$3" "$2" src=/tmp/w/small/src.blend $4 > "$3.out" 2>&1
}
ev /tmp/w/stress.blend "/tmp/w/stressA/Fresing stress topside.joints.json" /tmp/w/ev_stress
ev /tmp/w/ship25k.blend /tmp/w/ship25k.joints.json /tmp/w/ev_25k
ev /tmp/w/ship100k.blend /tmp/w/ship100k.joints.json /tmp/w/ev_100k
echo ev-done > /tmp/w/runs2.stage
# the lay line beside the big models (0532's script as it is)
~/venv/bin/python tasks/0532/make_lay_line.py /tmp/w/lay_line.step > /tmp/w/lay_make.log 2>&1
~/venv/bin/python tasks/0532/run_big.py "/tmp/w/stressA/Fresing stress topside.step" /tmp/w/lay_line.step /tmp/w/lay stress one > /tmp/w/lay_stress.log 2>&1
~/venv/bin/python tasks/0532/run_big.py /tmp/w/ship25k.step /tmp/w/lay_line.step /tmp/w/lay ship25k one > /tmp/w/lay_25k.log 2>&1
echo lay-done > /tmp/w/runs2.stage
# the Stress check's lines (real Blender, background, as the owner's Stress run) without draft / render / web3d / live / update
FRESING_PCCHECK_ONLY=stress.model,stress.import_normal,stress.lists,stress.select,stress.hover,stress.panel,stress.solid,stress.orbit,stress.joint_chain,stress.build,stress.build_again,stress.sea,stress.drag,stress.drag_hidden,stress.joint_show,stress.clash,stress.save,stress.backup,stress.undo \
  ~/venv/bin/python tools/ci_stress.py --blender $B --wheels ~/linux-wheels --out /tmp/w/pcstress > /tmp/w/pcstress.log 2>&1
echo done > /tmp/w/runs2.stage
