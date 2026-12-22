"""Test tour set "multi_window": the Multi-crane lift window's lift (task 0611) – its build and its stop.

0610's tandem beam (two AT-100s "West" and "East", a 12 t beam 9 m long on two lift points, 5 m legs) made the way the
window makes it: New multi-crane lift, Nearest crane, the recipe "Tandem" (lift 1.5 m, travel 3 m, set down 0.5 m) into
the lift's draft, Propose, Check. The same numbers as 0613a's ``set_up_beam`` – the same plan.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and each stop
at their place in the tour."""

from __future__ import annotations

import math
import os

from ..tour import (  # noqa: F401
    ALL, Build, DATA, LIFT_VIEW, MOTION, _camera, _check, _shot, _update, _yard, stop, tour_set)

LIFT = "Beam in tandem"
YARD_AT = (0.0, -25.0)         # a clear part of the quay: the yard's skid (test_loads.step) stands at the origin
TANDEM = {"lift_by": 1.5, "dx": 0.0, "dy": 3.0, "turn": 0.0, "set_down": 0.5}


def set_up(scene, limit_by: str = "Test tour", at=(0.0, 0.0)):
    """The window's steps without the window: two AT-100s at (∓6, −10), back to back, in 'Set up', the beam on two
    lift points 4 m either side of its middle, a lift made as New does (each point on its nearest crane), the tandem recipe in the
    draft, the limits entered by ``limit_by``, Propose and Check; ``at``: all of it moved by (x, y) m (the tour's yard
    has its own model at the origin). Returns (load, lift, Propose's result)."""
    import bpy
    import numpy as np
    from mathutils import Vector

    from .. import lifting, lifting_multi, lifting_rig
    from .. import multi_window as MW
    from .. import ops_multi_window as OPS
    lifting.forget()
    lib = os.path.join(DATA, "lifting", "AT-100")
    ax, ay = at
    c1 = lifting.place(bpy.context, lib, (ax - 6.0, ay - 10.0, 0.0), math.pi, "West")
    c2 = lifting.place(bpy.context, lib, (ax + 6.0, ay - 10.0, 0.0), 0.0, "East")
    for c in (c1, c2):
        lifting.apply_pose(scene, c, "Set up")
    ld = lifting.new_box(scene, (9.0, 0.6, 1.0), 12.0, location=(ax, ay, 0.0), name="Beam")
    lifting._update()
    for x in (-4.0, 4.0):
        lifting_rig.add_point(scene, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0.0, 1.0))))
    for p in ld.points:
        p.length = 5.0
    it = lifting_multi.add(scene, ld, [c1, c2], LIFT)
    MW.show(it)
    OPS.auto_holds(scene, it)
    for r in it.cranes:
        r.limit, r.limit_by = 75.0, limit_by
    it.plumb_limit, it.plumb_by = 2.0, limit_by
    MW.use_recipe(scene, it, "TANDEM", **TANDEM)
    pr = MW.propose(scene, it)
    _check(not pr.problems, "Propose: " + "; ".join(pr.problems[:2]))
    lifting_multi.check(scene, it)
    return ld, it, pr


@tour_set("multi_window", "Multi-crane lift window", "test_loads.step", added="0.2.591", changed="0.2.604", order=608)
def build_multi_window(b: Build):
    """Task 0611: the tandem beam on the quayside yard made with the window's steps; its slider at the lift-off event
    (the strip's first chip); the camera from the beam's side with both cranes in the picture."""
    import numpy as np

    from .. import lifting_multi
    from .. import multi_window as MW
    sc = b.scene
    _yard(b)
    _ld, it, _pr = set_up(sc, at=YARD_AT)
    at = MW.lift_off_at(it)
    MW.set_now(sc, it, 50.0 if at is None else at)
    _update()
    pts = []
    for ob in sc.objects:
        if ob.type == "MESH" and ob.visible_get():
            M = np.array(ob.matrix_world)
            pts += [(M @ np.r_[np.asarray(c, float), 1.0])[:3] for c in ob.bound_box]
    _camera(b, LIFT_VIEW, "Tour multi-crane window", lens=35.0, points=np.array(pts))
    _shot(b, "@lifting_multi_window")
    _check(lifting_multi.find(sc, LIFT) is not None, "the lift was not made")


def _check_multi_window(scene):
    """The draft (recipe, numbers, poses) is in the project; Propose made each crane's motions and the slider; Check
    found the lift-off; the strip's curves (played + planned) are there and add up to the beam off the ground."""
    import numpy as np

    from .. import lifting_multi as ML, lifting_multi_table as T
    from .. import multi_window as MW
    it = ML.find(scene, LIFT)
    _check(it is not None, f"no lift '{LIFT}' in the project")
    d = MW.draft(it)
    _check(d["recipe"] == "TANDEM" and abs(d["args"].get("lift_by", 0) - 1.5) < 1e-6,
           f"the draft is {d['recipe']} {d['args']}, not the tandem recipe")
    names = [p.name for _i, p in MW.shown_poses(it)]
    _check(names == ["Lift", "Travel", "Set down"], f"the draft's poses are {names}")
    _check(ML.master_of(scene, it) is not None, "Propose made no slider")
    ev = MW.events_of(it)
    _check(ev and ev[0][2] == "off", f"Check found no lift-off ({ev})")
    if not T.ready(it):
        T.schedule(scene, it, now=True)
    got = T.curves(it)
    _check(got is not None, "the strip has no curves")
    xs, per = got
    total = sum(v[:, 0] for v in per.values())
    off = xs > ev[0][0] + 2.0
    W_kg = float(np.median(total[off]))
    _check(W_kg > 11000.0 and np.all(np.abs(total[off] - W_kg) < 0.02 * W_kg),
           "the cranes' shares do not add up to the beam off the ground")
    plan = sum(v[:, 4] for v in per.values())
    _check(np.isfinite(plan).sum() > 0.8 * len(xs), "the planned (dashed) shares are missing")
    words = ", ".join(f"{e[1]} {e[0]:.0f} %" for e in ev[:3])
    return f"{len(names)} poses, {len(ev)} events ({words}); {W_kg / 1000:.1f} t on {len(per)} cranes"


stop("lifting_multi_window", MOTION, "multi_window", "Multi-crane lift window",
     "Two AT-100s, West and East, stand on the yard with a 12 t beam between them: the lift 'Beam in tandem' made in "
     "8 Lifting plan > Rigging > Multi-crane lift…. Open that window: the page on the left shows the two cranes, each "
     "lift point on its nearest crane, the recipe 'Tandem' (lift 1.5 m, travel 3 m, set down 0.5 m) with its three "
     "poses Lift, Travel, Set down, and the limits entered by 'Test tour'. The strip at the bottom: each crane's share "
     "over the whole slider (solid as played, dashed as planned), the chip 'Off the ground', the red Now line; under "
     "them one lane per crane with its phases. Drag Now: the cranes and the beam move. Drag a phase's end: the lift "
     "says it was touched by hand and Check runs again. Double-click a chip to rename it.",
     where="8 Lifting plan > Rigging > Multi-crane lift…", since="0.2.591", check=_check_multi_window,
     models=ALL, order=814)
