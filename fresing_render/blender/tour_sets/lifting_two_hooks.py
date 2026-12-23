"""Test tour set "lifting_two_hooks" (task 0833e): a loader crane's two hooks. The built-in KB-50 on the yard with two boxes:
2 t is lifted on the rope's hook (2 falls, up to 3.8 t), 5 t on the hook fixed to the boom's end; which one hangs there follows
the load. ``set_up_example`` and ``summary`` are shared by the stop and the PC check's line ``lifting.two_hooks``."""

from __future__ import annotations

import os

from ..tour import ALL, DATA, LIFT_VIEW, MOTION, Build, _camera, _check, _shot, _update, _yard, stop, tour_set

CRANE, CRANE_AT = "KB-50", (0.0, 0.0, 0.0)
LIGHT, HEAVY = "Box 2 t", "Box 5 t"
BOXES = ((LIGHT, 2.0, (-4.2, 6.6)), (HEAVY, 5.0, (0.0, 6.8)))          # t, where it stands from the crane (m)
SIZE = (1.6, 1.2, 1.0)


def place(scene):
    """The KB-50 standing on the yard with its stabilisers down."""
    import bpy

    from .. import lifting
    c = lifting.place(bpy.context, os.path.join(DATA, "lifting", CRANE), CRANE_AT, 0.0)
    lifting.apply_pose(scene, c, "Set up")
    _update()
    return c


def set_up_example(scene, crane):
    """The two boxes beside the crane, the heavy one hung on its fixed hook. Returns {box: the hook it was given}."""
    from .. import lifting, lifting_hook_choice as HC, lifting_rig
    at = crane.root.matrix_world.translation
    was = {}
    for name, mass, (x, y) in BOXES:
        ld = lifting.new_box(scene, SIZE, mass, location=(at.x + x, at.y + y, at.z), name=name)
        ld.leg_length = 1.2
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            lifting_rig.add_point(scene, ld, ld.box, (at.x + x + sx * 0.65, at.y + y + sy * 0.45, at.z + SIZE[2]))
        _update()
        HC.follow(scene, crane, ld)
        a = lifting.hook_to(scene, crane, lifting.above_load(scene, ld, rigging=True, crane=crane), ld)
        if not a.ok:
            raise ValueError(f"Above the load ({name}): {a.reason}")
        was[name] = HC.words(crane)
    lifting_rig.hang(scene, crane, ld)
    _update()
    return was


def summary(scene) -> str:
    """Which hook each box gets, what is shown, the line pull; ValueError in words."""
    from .. import lifting, lifting_hook_choice as HC, lifting_rope
    L = lifting.plan(scene)
    c = next((q for q in L.cranes if q.item_name == CRANE), None)
    loads = {ld.name: ld for ld in L.loads}
    if c is None or not {LIGHT, HEAVY} <= set(loads):
        raise ValueError("the KB-50 or a box is gone")
    if [HC.wanted(scene, c, loads[n]) for n in (LIGHT, HEAVY)] != [False, True]:
        raise ValueError("2 t belongs on the rope's hook, 5 t on the fixed one")
    if not HC.in_use(c) or loads[HEAVY].hung_on != c.name:
        raise ValueError("the 5 t box does not hang on the fixed hook")
    rope = lifting_rope.rope_object(c)
    if rope is None or not rope.hide_render:
        raise ValueError("the rope is still shown beside the fixed hook")
    lp = lifting.line_pull(scene, c, 5000.0)
    if "not on the rope" not in lp.message:
        raise ValueError(f"the line pull: {lp.message}")
    ro = lifting.readout(scene, c, loads[HEAVY])
    if isinstance(ro, str) or ro.use is None or ro.use > 1.0:
        raise ValueError(f"the crane use with 5 t: {ro if isinstance(ro, str) else ro.words}")
    return f"{HC.words(c)}; crane use {ro.use * 100:.0f} %"


@tour_set("lifting_two_hooks", "Lifting plan, a loader crane's two hooks", "test_wrap.step", added="next", order=607)
def build_lifting_two_hooks(b: Build):
    """The KB-50 on the yard, a box of 2 t and one of 5 t beside it, the heavy one on the hook at the boom's end."""
    sc = b.scene
    _yard(b)
    c = place(sc)
    try:
        set_up_example(sc, c)
    except ValueError as exc:
        _check(False, str(exc))
    _camera(b, LIFT_VIEW, "Tour lifting two hooks", lens=35.0, points=_points(sc, c))
    _shot(b, "@lifting_two_hooks")


def _points(scene, c):
    import numpy as np

    from .. import lifting
    h = np.asarray(lifting.hook_world(scene, c), float)
    return np.array([h + (0, 0, 2.5), h - (2.0, 0, 3.0), h + (2.0, 0, -3.0), h + (-5.0, 0, -3.0)])


def _check_lifting_two_hooks(scene):
    try:
        return summary(scene)
    except ValueError as exc:
        _check(False, str(exc))


stop("lifting_two_hooks", MOTION, "lifting_two_hooks", "Lifting: a loader crane's two hooks",
     "The KB-50 with two boxes. Its rope runs in 2 falls and its hook carries 3.8 t; the largest loads hang on a second hook, "
     "fixed to the end of the boom. The box of 5 t hangs on that one: no rope is seen, and only the boom raises and lowers it. "
     "Pick the box of 2 t under The load and press Above the load (set the other one down first): the rope's hook comes back "
     "and the fixed one lies on the truck. 8 Lifting plan > Equipment says which hook hangs there – By the load, On the rope or "
     "Fixed.",
     where="8 Lifting plan > Equipment", since="next", check=_check_lifting_two_hooks, setup=None, models=ALL, order=814)

