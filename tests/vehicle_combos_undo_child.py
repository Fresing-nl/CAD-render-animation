"""Task 0938: trailers by chance with the user's things on them, with real undo / redo in a real Blender (background), started by
``test_vehicle_combos_keep.py``.

    blender -b --factory-startup --python tests/vehicle_combos_undo_child.py -- <repo> <folder with manifold3d> <seed> <how many>
"""
import random
import sys
import traceback

ROOT, LIBS, SEED, MANY = sys.argv[sys.argv.index("--") + 1:]
sys.path[:0] = [ROOT, LIBS]
import bpy  # noqa: E402
from mathutils import Euler, Matrix  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import transporter as TR, vehicle_combos as VC, vehicle_sets as VS, vehicles as V, workspaces  # noqa: E402

rnd = random.Random(int(SEED))
THINGS = ("part", "van", "lamp", "camera", "keyed", "looks", "held")


def sc():
    return bpy.context.scene


def ob(name):
    return bpy.data.objects[name]


def push(what):
    bpy.context.view_layer.update()
    bpy.ops.ed.undo_push(message=what)


def thing(kind, name, on):
    """One thing of the user's: on the trailer, or only tied to it."""
    if kind == "van":
        o = V.add(sc(), V.SP.new("van", design="van_city"), name=name)
    else:
        data = {"part": lambda: bpy.data.meshes["Part"], "lamp": lambda: bpy.data.lights.new(name, "POINT"), "camera": lambda: bpy.data.cameras.new(name)}
        o = bpy.data.objects.new(name, data[kind]() if kind in data else None)
        sc().collection.objects.link(o)
    at = Matrix.Translation([rnd.uniform(-9, 0), rnd.uniform(-1, 1), rnd.uniform(1, 3)]) @ Euler([rnd.uniform(-3, 3) for _ in range(3)]).to_matrix().to_4x4()
    if kind == "looks":
        o.constraints.new("TRACK_TO").target = on
        return o.name
    if kind == "held":
        c = o.constraints.new("CHILD_OF")
        c.target, c.inverse_matrix = on, Matrix.Rotation(rnd.uniform(-1, 1), 4, "X")
    else:
        o.parent = on
        if rnd.random() < .5:
            o.matrix_parent_inverse = Matrix.Rotation(rnd.uniform(-1, 1), 4, "Z")
    o.matrix_basis = at
    if kind == "keyed":
        o.keyframe_insert("location", frame=1)
        o.location.x += 1.0
        o.keyframe_insert("location", frame=101)
    return o.name


def state(top, things):
    """How everything stands to the trailer – and that nothing points at something that is gone."""
    bpy.context.view_layer.update()
    back, out = ob(top).matrix_world.inverted(), {}
    for kind, n in things:
        o = ob(n)
        c = o.constraints[0] if len(o.constraints) else None
        out[n] = (V.of(o.parent) == ob(top) if o.parent is not None else c.target == ob(top) or V.of(c.target) == ob(top),
                  None if kind == "looks" else [v for row in back @ o.matrix_world for v in row], len(o.children_recursive), kind != "keyed" or o.animation_data.action is not None)
    return out


def same(a, b):
    return a.keys() == b.keys() and all(q[0] and b[n][0] and q[2:] == b[n][2:] and
                                        (q[1] is None or max(abs(u - v) for u, v in zip(q[1], b[n][1])) < 1e-3) for n, q in a.items())


def check(what, k, was, now, more=True):
    if not (same(was, now) and more):
        print(f"FAIL {k} {what}\n  {was}\n  {now}", flush=True)
        raise SystemExit(1)


def one(k):
    bed = k % 5 == 4                                                # every fifth: a transporter with things on its bed
    name = f"Mine {k}"
    if bed:
        top = TR.add(sc(), lines=rnd.choice((4, 5)), at=(0.0, 60.0, 0.0), name=name).top           # (not on the tractor)
        on = TR.part_of(top, "body")
    else:
        kind = rnd.choice(("semi_curtain", "semi_flat", "semi_long"))
        top = on = V.add(sc(), V.SP.new(kind), (-30.0 + rnd.uniform(-3, 3), rnd.uniform(-9, 9), 0.0), rnd.uniform(-.5, .5), name, parts=rnd.random() < .3)
    name = top.name
    things = [(q, thing(q, f"{q} {k}", on)) for q in rnd.sample(THINGS, 3)]
    was = state(name, things)
    push("made")
    steps = [(name, was)]

    def step(what):
        now = state(name, things)
        check(what, k, was, now)
        push(what)
        steps.append(now)
    choices = {"lines": rnd.choice((6, 7))} if bed else {"dirt": rnd.uniform(0, 1)} if rnd.random() < .5 else {"state": "HAZARD"}
    sp = V.SP.change(V.spec(ob(name)), **choices)
    if rnd.random() < .5:
        _n, words = VS.change_all(sc(), [(ob(name), sp)])
        assert not words, words
    else:
        V.become(sc(), ob(name), sp) if bed or "lines" not in choices else None
    step("changed")
    if not bed:
        VC.couple(sc(), ob("Tractor"), ob(name))
        step("coupled")
        VC.uncouple(sc(), VC.living(sc())[0])
        step("uncoupled")
    n = len(steps)
    for i in range(n - 2, -1, -1):
        bpy.ops.ed.undo()
        check(f"undo to {i}", k, was, state(name, things), len(VC.living(sc())) == int(not bed and i == 2))
    for i in range(1, n):
        bpy.ops.ed.redo()
        check(f"redo to {i}", k, was, state(name, things), len(VC.living(sc())) == int(not bed and i == 2))
    if bed:
        TR.remove(sc(), TR.of(sc(), ob(name)))
    else:
        rig = VC.rig_of(sc(), ob(name))
        VC.VR.take_off(sc(), rig)
        V.remove(sc(), ob(name))
    bpy.data.batch_remove([o for _q, n in things for o in [ob(n), *ob(n).children_recursive]])
    push("cleared")


try:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register() if not hasattr(bpy.types.Scene, "fresing") else None
    bpy.context.preferences.edit.undo_steps = 32
    workspaces.use_all(sc())
    bpy.data.meshes.new("Part").from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 1, 3)])
    bpy.data.meshes["Part"].use_fake_user = True
    VC.ready(sc(), V.add(sc(), V.SP.new("truck", body="tractor"), name="Tractor"))
    push("tractor")
    for k in range(int(MANY)):
        one(k)
    print(f"DONE {MANY}", flush=True)
except Exception:  # noqa: BLE001 - told to the test
    print("FAIL", traceback.format_exc(), flush=True)
