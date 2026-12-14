"""Test tour set "crane_setup": Set up a crane from a STEP – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, MOTION, _camera, _check, _shot, _update, _yard, stop, tour_set


@tour_set("crane_setup", "Set up a crane from a STEP", "lifting/KB-20/KB-20.step",
          added="0.2.161", changed="0.2.370", order=590)
def build_crane_setup(b: Build):
    """Task 0203: the built-in KB-20's bare STEP rigged through Set up a crane's own buttons, by names (the steps of
    a knuckle-boom crane), checked; the Set-up window would open on its Check step."""
    from .. import crane_example, setup_crane
    sc = b.scene
    _yard(b)
    crane_example.rig(sc, "KB-20", check=True, clash=False)
    from .. import ops_setup
    k = setup_crane.step_index("CRANE_KNUCKLE", "check")
    ops_setup.go(sc, k)
    for name in ("Working",):
        if name in sc.fresing.poses:
            from .. import states
            states.apply_pose(sc, name)
    _update()
    _camera(b, "ISO", "Tour crane set-up", lens=35.0, points=_crane_points(sc))
    _shot(b, "@crane_setup")


def _crane_points(scene):
    """Every part's box corners (the camera frames the whole crane)."""
    import numpy as np

    from .. import build
    pts = [np.array(ob.matrix_world) @ np.r_[np.asarray(c, float), 1.0] for ob in build.iter_parts(scene)
           for c in ob.bound_box]
    return np.array([p[:3] for p in pts])


def _check_crane_setup(scene):
    from .. import setup_crane as SC
    cs = SC.settings(scene)
    js = SC.crane_joints(scene)
    roles = sorted({j.role for j in js if j.role != "NONE"})
    _check(len(js) >= 20, f"{len(js)} crane joints (want the KB-20's 21)")
    _check({"slew", "luff", "knuckle", "extension", "hoist", "swing", "outrigger", "jack"} <= set(roles),
           f"roles {roles}")
    _check(cs.hook_set and cs.checked, "the hook point is not set or Check did not run")
    red = [p.text for p in cs.problems if p.severity == "red"]
    _check(not red, "Check: " + "; ".join(red[:2]))
    return f"{len(js)} joints with {len(roles)} roles, hook point set, Check: nothing wrong"


stop("crane_setup", MOTION, "crane_setup", "Set up a crane: KB-20 rigged",
     "The built-in KB-20's bare STEP made a lifting-plan crane through Set up a crane (8 Lifting plan > Equipment > Set "
     "up a crane… > Knuckle-boom crane): its slew, main boom, knuckle, five extensions, hoist with two hook swings and "
     "four stabiliser corners are app joints with their roles (4 Motion > Joints), its two cylinders, poses, masses and "
     "chart are in; the crane stands in its pose 'Working'. Set up a crane… opens the Set-up window on its step "
     "Check: nothing wrong.",
     where="8 Lifting plan > Equipment > Set up a crane…", since="0.2.161", changed="0.2.370", check=_check_crane_setup,
     order=850)
