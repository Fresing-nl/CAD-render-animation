"""Prep 0532g: the second end over the quadrant on the invented lay line, set up with the prototype's calls (each one
is meant to become a click). ``build()`` -> names; used by the tests, the measurements and the clip."""
import math, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import bpy, addon_utils
from mathutils import Vector

PIVOT = Vector((1.2, 2.0, 3.7))
AXES = (("Quadrant across", "SLIDE", (0, -1, 0)), ("Quadrant aft", "SLIDE", (-1, 0, 0)),
        ("Quadrant up", "SLIDE", (0, 0, 1)), ("Quadrant tip", "ROTATE", (0, -1, 0)))


def start():
    import tempfile
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = tempfile.mkdtemp()
    assert bpy.ops.fresing.import_step(filepath=ROOT + "/tests/data/test_lay.step", quality="draft") == {"FINISHED"}
    return sc


def part(sc, n):
    from fresing_render.blender import build
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == n)


def pose(sc, **v):
    from fresing_render.blender import joints
    for n, x in v.items():
        n = {"across": "Quadrant across", "aft": "Quadrant aft", "up": "Quadrant up", "tip": "Quadrant tip"}.get(n, n)
        joints.set_value(joints.find(sc, n), x)
    bpy.context.view_layer.update()


def set_up(sc, sea=True):
    from fresing_render.blender import paths, joints, hover, second_end
    made = paths.set_up_lay_line(sc, sea=sea, tracks=bool(os.environ.get("TRACKS")))
    q = part(sc, "QUADRANT.ASM")
    names = []
    for n, kind, ax in AXES:                    # (the last one made carries the quadrant, each rides on the one before)
        joints.create(sc, kind, [q], PIVOT, Vector(ax), name=n)
        names.append(n)
        lo, hi = (-10.0, 60.0) if kind == "SLIDE" else (-math.pi, math.pi)
    bpy.context.view_layer.update()
    a = math.radians(60.0)
    o = PIVOT + Vector((-2.7 * math.sin(a), 0, 2.7 * math.cos(a)))
    ob, _i, loc, _n = hover.cast(sc, bpy.context.evaluated_depsgraph_get(), o, Vector((math.sin(a), 0, -math.cos(a))))
    it = paths.find(sc, made["cable"])
    made["quadrant"] = second_end.add_later(sc, it, ob, loc)
    return made


OFF_AT, LAY_SPEED, TOP = 5.0, 2.5, -3.2      # m paid out when the end comes off; m/s (time-lapse); the lift, m
DEEP, AHEAD = float(os.environ.get("DEEP", -23.0)), float(os.environ.get("AHEAD", 9.0))                     # m: how far down the quadrant goes; how far the vessel goes on meanwhile
LET_GO, END, SETTLE = 20.4, 26.0, float(os.environ.get("SETTLE", 3.0))        # s


def step(a, joint, start, dur, to, kind="SMOOTH"):
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", joint, start, dur, kind, True
    b.to_dist = to


def animate(sc, made, with_end=True):
    """The whole job in 26 s: lay, the end comes off, the quadrant takes the cable, holds the end, goes down, lets go."""
    from fresing_render.blender import paths, second_end, animation
    it = lambda: paths.find(sc, made["cable"])
    second_end.comes_off(sc, it(), OFF_AT)
    pose(sc, across=2.0, aft=4.2, up=TOP)
    i = it()
    res = paths._solve_item(sc, i, paths._rel_now(i, paths._inputs_of(i)[1])[None])
    k = paths._wheel_indices(i).index(made["quadrant"])
    s = res["s"][0] * res["scale"]
    lo, n = int(res["first"][k]), int(res["counts"][k])
    pay = OFF_AT + float(s[lo] + 0.12 * (s[lo + n - 1] - s[lo]))
    made["pay"] = pay
    pose(sc, **{made["joint"]: pay})
    made["held"] = second_end.hold(sc, it(), made["quadrant"])
    pose(sc, across=0, aft=0, up=0, **{made["joint"]: 0.0})
    with paths._quiet(it()):
        it().sea_settle = SETTLE
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.blocks.clear()
    a.name, a.tail = "Second end", 0.0
    T1 = pay / LAY_SPEED
    step(a, made["joint"], 0.0, T1, pay, "LINEAR")
    for n_, t, d, v in (("Quadrant aft", 0.0, 2.5, 4.2), ("Quadrant up", 0.8, 2.7, -9.0), ("Quadrant across", 3.5, 2.0, 2.0),
                        ("Quadrant up", 5.5, 2.0, TOP)):
        step(a, n_, t, d, v)
    t = max(T1, 7.5) + 0.8
    made["lower"] = t
    step(a, "Quadrant up", t, LET_GO - 0.4 - t, DEEP)
    step(a, made["joint"], t, LET_GO - 0.4 - t, pay + AHEAD)
    step(a, "Quadrant up", LET_GO + 1.0, END - LET_GO - 1.0, -6.0)
    if with_end:
        f = int(round(LET_GO * 25)) + 1
        for w in ("a", str(made["quadrant"])):
            paths.let_go(sc, it(), w, f)
    return made
