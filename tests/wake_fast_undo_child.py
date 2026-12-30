"""Task 0838d: REAL undo of a fast boat's Speed in a real Blender (background; Blender as a Python module keeps no undo stack).
Started by ``tests/test_wake_fast_undo.py``:  blender -b --factory-startup --python tests/wake_fast_undo_child.py -- <repo> <site-packages>

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end."""

import os
import sys

REPO, LIBS = sys.argv[sys.argv.index("--") + 1:][:2]
sys.path.insert(0, REPO)
sys.path.append(LIBS)                               # (the test's own packages: the vehicles need manifold3d)

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import build, vessel_motion as VM, wake_fast as WF  # noqa: E402

FAILED = []


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def push(msg):
    bpy.ops.ed.undo_push(message=msg)


def state():
    """Speed, the hollow is there, how many sprays, there is a rig, how far it leans."""
    bpy.context.view_layer.update()
    sea, rig = WF._sea(), VM.rig("vessel")
    return (round(sc().fresing.weather.vessel_speed, 2), sea is not None and sea.modifiers.get(WF.MOD) is not None,
            len(WF._sprays()), rig is not None, round(rig.matrix_world.to_3x3().col[0].z, 4) if rig is not None else 0)


bpy.ops.fresing.import_step(filepath=os.path.join(REPO, "tests", "data", "test_thrusters.step"), quality="draft")
root = build.model_roots(sc())[0]
root.matrix_basis = Matrix.Scale(0.25, 4) @ root.matrix_basis
bpy.context.view_layer.update()
s = sc().fresing
s.water_level, s.background, s.weather.bow = 1.0, "SEA", "POS_X"
s.vessel_work.mode, s.weather.vessel_speed = "AHEAD", 6.0
push("slow")
want = [state()]
for kn in (25.0, 40.0):
    sc().fresing.weather.vessel_speed = kn
    want.append(state())
    push(f"{kn} knots")
sc().fresing.vessel.enabled = True
push("vessel motion")
check("made", [w[1:4] for w in want] == [(False, 0, False), (True, 1, True), (True, 1, True)], want)
for turn in range(3):
    for k in (2, 1, 0):
        bpy.ops.ed.undo()
        got = state()
        check(f"undo_{turn}_{k}", got == want[k], (got, want[k]))
    for k in (1, 2):
        bpy.ops.ed.redo()
        got = state()
        check(f"redo_{turn}_{k}", got == want[k], (got, want[k]))
    bpy.ops.ed.redo()
    check(f"motion_{turn}", sc().fresing.vessel.enabled and VM.rig("vessel") is not None)
    for f in (1, 30, 60):                       # it plays on
        sc().frame_set(f)
print(f"DONE {len(FAILED)}", flush=True)
