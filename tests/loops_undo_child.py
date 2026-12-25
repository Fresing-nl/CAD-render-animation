"""Task 0857f: real undo / redo of closed rings in a real Blender 5.2.3 (background), started by ``test_loops_app.py``.

    blender -b --factory-startup --python tests/loops_undo_child.py -- <repo> <the ring lift, set up, .blend>
"""
import math
import random
import sys

sys.path.insert(0, sys.argv[sys.argv.index("--") + 1])
import bpy  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import animation, cylinders, joints, loops, loops_examples as X  # noqa: E402

BAD = []
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])


def sc():
    return bpy.context.scene


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)
    if not ok:
        BAD.append(name)


def push(what):
    bpy.ops.ed.undo_push(message=what)


def now():
    for _ in range(2):
        bpy.context.view_layer.update()
    s = sc()
    for coll in (o.data for o in bpy.data.objects if o.type == "MESH"):
        assert coll in set(bpy.data.meshes)
    whole = {t.name for t in s.fresing.loops}
    e = X.test_lift_errors(s)
    held = {"Foot in its slot": e["foot"], "Head in its slot": e["head"], "Push rod": e["rod"]}
    open_ = max((v for k, v in held.items() if k in whole), default=0.0)
    return (tuple((j.name, round(joints.get_value(j), 6), loops.mark(j)) for j in s.fresing.joints), tuple(sorted(whole)),
            animation.has_keys(s), s.fresing.loops_note), open_


def lever(deg):
    j = joints.find(sc(), "Lever")
    if loops.is_worked(j):
        return
    joints.set_value(j, math.radians(deg))


def film():
    s = sc().fresing
    if not len(s.animations):
        b = s.animations.add().blocks.add()
        b.kind, b.joint, b.duration, b.to_angle = "JOINT", "Lever", 1.0, math.radians(12)
    animation.bake(sc(), s.animations[0])


def rod_back():
    c = cylinders.find(sc(), "Push rod")
    if not any(t.rod == c.name for t in sc().fresing.loops):
        loops.add_rod(sc(), c)


DO = [("lever 15", lambda: lever(15)), ("film", film), ("stop", lambda: animation.clear_keys(sc())),
      ("mine", lambda: loops.keep(sc(), "Arm A", True)), ("lever -9", lambda: lever(-9)),
      ("open", lambda: loops.remove(sc(), sc().fresing.loops.find("Push rod"))), ("arm", lambda: lever(4)),
      ("rod", rod_back), ("theirs", lambda: loops.keep(sc(), "Arm A", False)), ("lever 6", lambda: lever(6)), ("film", film)]
push("start")
push("ready")
states = [now()]
for name, fn in DO:
    try:
        fn()
    except RuntimeError as exc:
        print("said:", name, exc)
    push(name)
    states.append(now())
    check("closed_after_" + name.replace(" ", "_"), states[-1][1] < 0.05, states[-1])
check("they_differ", len({s[0] for s in states}) > 6)
at, rnd = len(states) - 1, random.Random(5)
for k in range(70):
    back = rnd.random() < 0.55
    if back and at > 0 and bpy.ops.ed.undo.poll():
        bpy.ops.ed.undo()
        at -= 1
    elif not back and at < len(states) - 1 and bpy.ops.ed.redo.poll():
        bpy.ops.ed.redo()
        at += 1
    else:
        continue
    got = now()
    check(f"step_{k}_{at}", got[0] == states[at][0] and got[1] < 0.05, (got, states[at]))
print("ALL GOOD" if not BAD else f"BAD {BAD}", flush=True)
