"""The job of task 0532g on the invented lay line (tests/data/test_lay.step), for tests/test_second_end_checks.py: the
cable is laid, its second end comes off the carousel, the quadrant takes the cable, holds the end, goes down with it and
lets it go. Every step is a call a button makes. Not a test; needs ``bpy``."""

import math
import os

import numpy as np

import bpy
from mathutils import Vector

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PIVOT = Vector((1.2, 2.0, 3.7))                             # the middle of the quadrant's circle where it is parked
AXES = (("Quadrant across", "SLIDE", (0, -1, 0)), ("Quadrant aft", "SLIDE", (-1, 0, 0)),
        ("Quadrant up", "SLIDE", (0, 0, 1)))
OFF_AT, SPEED, FPS = 5.0, 2.5, 25                           # m paid out when the end comes off; m/s (time-lapse)


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def start(folder, step="test_lay.step"):
    import addon_utils
    from fresing_render.blender import flex, lay_stations, paths
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    for m in (flex, paths, lay_stations):
        m.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step), quality="draft") == {"FINISHED"}
    update()
    return sc


def part(sc, name):
    from fresing_render.blender import build
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def cable(sc, made):
    from fresing_render.blender import paths
    return paths.find(sc, made["cable"])


def pose(sc, made, pay=None, across=None, aft=None, up=None):
    from fresing_render.blender import joints
    for n, x in ((made["joint"], pay), ("Quadrant across", across), ("Quadrant aft", aft), ("Quadrant up", up)):
        if x is not None:
            joints.set_value(joints.find(sc, n), x)
    update()


def add_quadrant(sc, made):
    """Three slides for the quadrant, and it joins the cable's line as the wheel the cable reaches later."""
    from fresing_render.blender import hover, joints, second_end
    q = part(sc, "QUADRANT.ASM")
    for n, kind, ax in AXES:
        joints.create(sc, kind, [q], PIVOT, Vector(ax), name=n)
    update()
    a = math.radians(60.0)
    o = PIVOT + Vector((-2.7 * math.sin(a), 0, 2.7 * math.cos(a)))
    ob, _i, loc, _n = hover.cast(sc, bpy.context.evaluated_depsgraph_get(), o, Vector((math.sin(a), 0, -math.cos(a))))
    made["quadrant"] = second_end.add_later(sc, cable(sc, made), ob, loc)
    return made


def line(sc, depth=20.0, diameter=None, tracks=False):
    from fresing_render.blender import paths
    made = paths.set_up_lay_line(sc, depth=depth, tracks=tracks)
    if diameter is not None:
        cable(sc, made).diameter = diameter
        update()
    return add_quadrant(sc, made)


def solved(sc, made):
    """The solve of the pose shown, numbers in metres: (res, points, s)."""
    from fresing_render.blender import paths
    it = cable(sc, made)
    r = paths._solve_item(sc, it, paths._rel_now(it, paths._inputs_of(it)[1])[None])
    m = r["scale"]
    return r, r["points"][0] * m, r["s"][0] * m


def pay_on_quadrant(sc, made, share=0.12):
    """The metres paid out at which the end lies ``share`` along the arc on the quadrant, in the pose shown."""
    from fresing_render.blender import paths
    r, _p, s = solved(sc, made)
    k = paths._wheel_indices(cable(sc, made)).index(made["quadrant"])
    lo, n = int(r["first"][k]), int(r["counts"][k])
    assert r["ok"][0] and r["wrap"][0, k] > 0.0, "the quadrant does not carry the cable in this pose"
    return OFF_AT + float(s[lo] + share * (s[lo + n - 1] - s[lo]))


def fasten(sc, made, across=2.0, aft=4.2, up=-3.2):
    """The end comes off, and is held where it lies on the quadrant in that pose."""
    from fresing_render.blender import second_end
    second_end.comes_off(sc, cable(sc, made), OFF_AT)
    pose(sc, made, pay=0.0, across=across, aft=aft, up=up)
    made["pay"] = pay_on_quadrant(sc, made)
    pose(sc, made, pay=made["pay"])
    made["held"] = second_end.hold(sc, cable(sc, made), made["quadrant"])
    pose(sc, made, pay=0.0, across=0.0, aft=0.0, up=0.0)
    return made


def step(a, joint, start_, dur, to, easing="SMOOTH"):
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", joint, start_, dur, easing, True
    b.to_dist = to
    return b


def animate(sc, made, top=-3.2, deep=-23.0, let_go=20.4, end=26.0, settle=3.0, ahead=0.0, below=-9.0, let_go_frame=None,
            lower=None, rise=2.0):
    """The steps: lay up to the hold; the quadrant aft, down to ``below``, across, up to ``top`` in ``rise`` s; down to ``deep``; let
    go; up again. ``ahead``: the vessel moved on by hand while it goes down (with "Vessel goes on by itself" off)."""
    from fresing_render.blender import paths
    with paths._quiet(cable(sc, made)):
        cable(sc, made).sea_settle = settle
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.blocks.clear()
    a.name, a.tail = "Second end", 0.0
    t1 = made["pay"] / SPEED
    step(a, made["joint"], 0.0, t1, made["pay"], "LINEAR")
    for n, t, d, v in (("Quadrant aft", 0.0, 2.5, 4.2), ("Quadrant up", 0.8, 2.7, below), ("Quadrant across", 3.5, 2.0, 2.0),
                       ("Quadrant up", 5.5, rise, top)):
        step(a, n, t, d, v)
    t = lower if lower is not None else max(t1, 7.5) + 0.8
    made["lower"] = t
    step(a, "Quadrant up", t, let_go - 0.4 - t, deep)
    if ahead:
        step(a, made["joint"], t, let_go - 0.4 - t, made["pay"] + ahead)
    if end - let_go > 1.5:
        step(a, "Quadrant up", let_go + 1.0, end - let_go - 1.0, -6.0)
    made["let_go"] = int(round(let_go * FPS)) + 1 if let_go_frame is None else let_go_frame
    if made["let_go"] >= 0:
        paths.let_go(sc, cable(sc, made), "a", made["let_go"])
    return made


def build(sc, made):
    """Build; {"r": the solve of every frame, "P" (F, n, 3), "s", "tail", "length" in metres, "first", "notes"}."""
    from fresing_render.blender import animation, paths
    got, was = {}, paths._draw

    def draw(scene, item, rel, first, ref=None):
        out = was(scene, item, rel, first, ref)
        if first is not None and item.name == made["cable"]:
            got["r"], got["first"] = paths._STATE["drawn"][item.name][2], first
        return out
    paths._draw = draw
    try:
        info = animation.bake(sc, sc.fresing.animations[sc.fresing.animations_index])
    finally:
        paths._draw = was
    r = got["r"]
    m = r["scale"]
    P, s = r["points"] * m, r["s"] * m
    return {"r": r, "P": P, "s": s, "tail": np.asarray(r.get("tail", np.zeros(len(P)))) * m, "length": s[:, -1] - s[:, 0],
            "drawn": np.linalg.norm(np.diff(P, axis=1), axis=2).sum(axis=1), "first": got["first"],
            "notes": list(info.get("warnings", []))}


def off(a, b):
    """m: the farthest point of line ``b`` from line ``a``."""
    A, d = a[:-1], a[1:] - a[:-1]
    w = np.clip(((b[:, None] - A) * d).sum(2) / np.maximum((d * d).sum(1), 1e-18), 0, 1)
    return float(np.linalg.norm(b[:, None] - A - w[..., None] * d, axis=2).min(1).max())


def apart(a, b):
    return max(off(a, b), off(b, a))


def moves(P, k0=0, k1=None, near=3, exact=0.145):
    """How far the line moves from each moment to the next, for the moments k0 … k1 (the end sliding on is movement along
    the line, not counted here). Quick first – each point against the ``near`` pieces beside its own number, which can
    only read too far –, then the moments that read more than ``exact`` m again against the whole line."""
    k1 = len(P) - 1 if k1 is None else k1
    n = P.shape[1] - 1
    out = np.zeros(k1 - k0)
    for lo in range(k0, k1, 50):
        k = np.arange(lo, min(lo + 50, k1))
        A, d, b = P[k, :-1], P[k, 1:] - P[k, :-1], P[k + 1]
        dd = np.maximum((d * d).sum(2), 1e-18)
        best = np.full(b.shape[:2], np.inf)
        for o in range(-near, near + 1):
            i = np.clip(np.arange(n + 1) + o, 0, n - 1)
            v = b - A[:, i]
            w = np.clip((v * d[:, i]).sum(2) / dd[:, i], 0, 1)
            best = np.minimum(best, ((v - w[..., None] * d[:, i]) ** 2).sum(2))
        out[k - k0] = np.sqrt(best.max(1))
    for k in np.flatnonzero(out > exact):
        out[k] = off(P[k0 + k], P[k0 + k + 1])
    return out


def tube(sc, made):
    """(n, 3): the middle line of the cable as it is drawn now, world metres."""
    from fresing_render.blender import paths
    return np.array(paths.shape_now(sc, cable(sc, made)), dtype=float)
