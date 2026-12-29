"""Task 0857f, the independent test: edits at random, then undo and redo to and fro, in a real Blender (started by
``test_loops_independent.py``).

    blender -b --factory-startup --python tests/loops_undo_random_child.py -- <repo> <a machine with rings, .blend>
"""
import random
import sys

sys.path.insert(0, sys.argv[-2])
import bpy  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import animation, joints, loops, states  # noqa: E402

bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
rnd = random.Random(5)


def now():
    """Values, marks, ties, keys and every part's place."""
    for _ in range(2):
        bpy.context.view_layer.update()
    s = bpy.context.scene
    return (tuple((j.name, round(joints.get_value(j), 5), loops.mark(j)) for j in s.fresing.joints),
            tuple(t.name for t in s.fresing.loops), animation.has_keys(s),
            tuple(tuple(round(x, 4) for x in o.matrix_world.translation) for o in s.objects if o.type == "MESH"))


def edit():
    s = bpy.context.scene
    js, k = s.fresing.joints, rnd.choice(("move", "move", "far", "keep", "untie", "build", "pose", "rename", "limits"))
    users = [j for j in js if not j.follows and not loops.is_worked(j)]
    try:
        if k in ("move", "far") and not animation.has_keys(s):
            j = rnd.choice(users)
            joints.set_value(j, rnd.uniform(-1, 1) * (.5 if j.kind == "ROTATE" else .03) * (8 if k == "far" else 1))
        elif k == "keep":
            loops.keep(s, rnd.choice(loops.rows(s))[0], rnd.random() < .5)
        elif k == "untie" and len(s.fresing.loops) > 1:
            loops.remove(s, 0)
        elif k == "build" and animation.has_keys(s):
            animation.clear_keys(s)
        elif k == "build":
            a = s.fresing.animations.add()
            b = a.blocks.add()
            b.kind, b.joint, b.duration, b.to_angle = "JOINT", users[0].name, .5, .3
            animation.bake(s, a)
        elif k == "pose":
            states.save_pose(s, "P")
        elif k == "rename":
            j = rnd.choice(list(js))
            j.name += "x"
        elif k == "limits":
            j = rnd.choice(users)
            j.use_limits = not j.use_limits
    except RuntimeError as exc:
        k += f" (refused: {exc})"
    return k


bpy.ops.ed.undo_push(message="Ready")
seen, did = [now()], ["Ready"]
for _ in range(25):
    did.append(edit())
    now()
    bpy.ops.ed.undo_push(message=did[-1][:40])
    seen.append(now())
i, bad = len(seen) - 1, 0
for step in range(60):
    d = rnd.choice((-1, -1, 1)) if step < 45 else -1
    if not 0 <= i + d < len(seen):
        continue
    (bpy.ops.ed.undo if d < 0 else bpy.ops.ed.redo)()
    i += d
    got = now()
    if got != seen[i]:
        bad += 1
        print("BAD", "undo" if d < 0 else "redo", "to", i, did[i], got[:3], "was", seen[i][:3])
print("ALL GOOD" if not bad else f"{bad} BAD", did, flush=True)
