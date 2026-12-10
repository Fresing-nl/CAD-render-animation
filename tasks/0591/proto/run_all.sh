#!/bin/bash
# Task 0591: the whole prototype, as measured for the report (Claude Code on the web, 4 cores, bpy 5.2.3).
#   bash tasks/0591/proto/run_all.sh <work folder>
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
W="${1:-/tmp/robot0591}"
mkdir -p "$W"
PY=~/venv/bin/python
$PY "$HERE/make_robot.py" "$W/test_robot.step"           # the invented cell (STEP, ~15 s)
$PY "$HERE/make_program.py" "$HERE/program"              # teach the points: pick_place.src / .dat
$PY "$HERE/singularity.py"                              # wrist line-up, numeric IK from cold
$PY "$HERE/read_axes.py"                                # the robot's numbers from its six axes
$PY "$HERE/bake_bpy.py" --step "$W/test_robot.step" --out "$W/out" --pictures --gif   # import, joints, bake, measure, pictures
