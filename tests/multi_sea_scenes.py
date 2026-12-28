"""Task 0858f, the independent tester's scenes and measures, shared by ``test_lifting_multi_sea_independent_b`` and ``_c``: the drawn
legs are measured in Blender's matrices, not with the app's own functions. Every crane, ship and load is invented."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import sail_scenes as SS  # noqa: E402
import sea_winch_scenes as W  # noqa: E402

NEAR = 0.005


def quiet(scene):
    from fresing_render.blender import winch_sea as WS
    W.update()
    WS.sync(scene)
    W.update()


def example(ashore, mode="ACTIVE"):
    from fresing_render.blender import multi_sea_example as X
    sc = W.new()
    return sc, X.set_up(sc, ashore, mode)


def first(sc, i=0):
    from fresing_render.blender import lifting
    return lifting.plan(sc).multi_lifts[i]


def cranes(sc, it):
    from fresing_render.blender import lifting
    return [lifting.crane_named(sc, r.crane) for r in it.cranes]


def slide(sc, it, pct):
    from fresing_render.blender import lead_motions, lifting_multi as ML
    lead_motions.apply(sc, ML.master_of(sc, it), pct)
    quiet(sc)


def build(sc, it, seconds=12.0, fps=None):
    from fresing_render.blender import animation, multi_sea_example as X
    a = X.film(sc, it, "Film", seconds)
    if fps:
        a.fps = fps
    return animation.bake(sc, a)["warnings"]


def look(sc, it, frames=None):
    """At the frames: {"leg": (n, legs) m every drawn leg is longer than it is, "load": (n, 4, 4), "hook": (n, cranes, 3)}."""
    from fresing_render.blender import lifting_multi as ML, lifting_multi_gear as MG, winch_sea as WS
    legs = [o for o in MG.objects(it) if o.get(MG.KEY) == "leg"]
    ld = ML._load(sc, it)
    js = [WS.hoist(sc, c) for c in cranes(sc, it)]
    out = {"leg": [], "load": [], "hook": []}
    for f in frames or range(1, sc.frame_end + 1):
        sc.frame_set(f)
        out["leg"].append([(o.matrix_world.translation - o.constraints[0].target.matrix_world.translation).length
                           - o.constraints[0].rest_length for o in legs])
        out["load"].append(np.array(ld.box.matrix_world))
        out["hook"].append([np.array(j.motion.matrix_world.translation) for j in js])
    assert legs
    return {k: np.array(v) for k, v in out.items()}


def hangs(sc, it):
    """The rows of ``look`` at which nothing stands under the load, from the lift's own still-sea table (the core's ``resting``)."""
    from fresing_render.blender import joints, lifting_multi as ML
    lift, j = ML.core_lift(sc, it), ML.slider_of(sc, it)
    p = []
    for f in range(1, sc.frame_end + 1):
        sc.frame_set(f)
        p.append(round(100.0 * float(j.motion.matrix_world.translation.length), 1))
    assert joints.find(sc, j.name) is not None
    seen = {x: lift.moment(x).resting / lift.mass for x in set(p) if x < 30.0 or x > 70.0}
    return np.array([i for i, x in enumerate(p) if seen.get(x, 0.0) < 1e-6 and x > 0.0])


def ships(kind):
    """Two barges of the list, "Anna" and "Berta", side by side. ``kind`` "TWO": a crane on each; "ONE": both on Anna; "QUAY": one on
    Anna, one that stays still. A 2.4 t beam on Anna's deck between them, proposed. Returns (scene, lift, Anna's uid, Berta's uid)."""
    from fresing_render.blender import build as B, deck_example as DE, lifting, lifting_multi as ML, lifting_rig as RG
    from fresing_render.blender import multi_sea_example as X, vessel_motion as VM, vessel_sail as VS
    from fresing_render.core import lifting_multi as MM
    W.new()
    a, b = SS.model(), SS.model(x=-44.0, y=15.0 if kind == "TWO" else 40.0)
    sc = bpy.context.scene
    SS.sea(sc, ocean="CUSTOM")
    SS.no_camera(sc)
    ua, ub = VS.add(sc, [a], "Anna").uid, VS.add(sc, [b], "Berta").uid
    decks = {r: max((o for o in B.iter_parts(sc) if B.model_root_of(o) == r), key=lambda o: o.dimensions.x) for r in (a, b)}
    y, on = {"TWO": ((-2.0, 12.0, 4.4), decks[b]), "QUAY": ((-2.0, 12.0, 4.4), None), "ONE": ((-3.0, -3.0, 3.4), decks[a])}[kind]
    names = []
    for x, yy, d in ((18.5, y[0], decks[a]), (10.0, y[1], on)):
        c = lifting.place(bpy.context, DE.item("pedestal"), (x, yy, 5.0), math.radians(90.0 if yy < y[2] else -90.0), on=d)
        names.append(c.name)
        DE.set_to(sc, c, **X.POSE)
        w = c.winch
        w.speed, w.accel, w.delay_known, w.delay, w.modes = 6.0, 5.0, True, 0.05, {"passive", "active", "tension"}
    if kind == "QUAY":
        VM.add_marks(sc, [lifting.crane_named(sc, names[1]).root], "STILL")
    ld = lifting.new_box(sc, (9.4, 0.5, 0.6), 2.4, location=(14.25, y[2], 5.0), name="Beam")
    ld.clearance = 0.0
    W.update()
    for x in (18.5, 10.0):
        RG.add_point(sc, ld, ld.box, (x, y[2], 5.6))
    for p in ld.points:
        p.length = 1.2
    it = ML.add(sc, ld, [lifting.crane_named(sc, n) for n in names], "Lift")
    for p, n in zip(ld.points, names):
        ML.hold(it, p.name, n)
    pr = ML.propose(sc, it, MM.tandem_poses(ML.core_lift(sc, it, with_motions=False), lift_by=1.3, travel=(0.0, 0.8)))
    assert not pr.problems
    return sc, first(sc), ua, ub
