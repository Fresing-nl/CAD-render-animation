"""Test tour set "ring_lift": a closed ring – a scissor lift pushed by a lever and a rod (task 0857f) – its build and its stop.

One file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and its stop at their place in
the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _animation, _camera, _check, _look, _shot, _surround, _update, stop, tour_set


@tour_set("ring_lift", "A closed ring", "test_ring_lift.step", added="0.2.665", order=116)
def build_ring_lift(b: Build):
    from .. import loops_examples
    sc = b.scene
    _look("PRODUCT")
    loops_examples.set_up_test_lift(sc)
    _update()
    _surround(b, "FACTORY")
    _camera(b, "FRONT", "Tour view")
    shot = _shot(b, "Tour: closed ring")
    a = _animation(b, "Up and down", shot.name)
    for k, to in enumerate((18, -18, 0)):
        blk = a.blocks.add()
        blk.kind, blk.joint, blk.start, blk.duration = "JOINT", "Lever", k * 1.5, 1.5
        blk.use_from, blk.to_angle = True, math.radians(to)
        blk.name = f"Lever to {to}°"


def _check_ring_lift(scene):
    from .. import loops, loops_examples
    n = sum(loops.is_worked(j) for j in scene.fresing.joints)
    _check(n == 3, f"{n} joints are worked out, not 3")
    worst, heights = 0.0, []
    last = max(2, scene.frame_end)
    for k in range(9):
        scene.frame_set(1 + round(k * (last - 1) / 8))
        _update()
        got = loops_examples.test_lift_errors(scene)
        worst = max(worst, got["worst"])
        heights.append(got["height"])
    travel = max(heights) - min(heights)
    _check(travel > 30, f"the platform went up and down {travel:.1f} mm only")
    _check(worst < 0.05, f"the ring is {worst:.3f} mm open")
    return f"the platform goes up and down {travel:.0f} mm, the ring closed to {worst:.4f} mm"


stop("ring_lift", MOTION, "ring_lift", "A closed ring: you move one",
     "A lever pushes a rod, the rod pushes a scissor lift, and the platform goes up and down and stays level. Only the "
     "lever has a step in the animation: the two arms and the platform are worked out by the app, so the feet stay in "
     "their slots and the rod keeps its length.",
     where="4 Motion > Closed rings", animation="Up and down", play=True, check=_check_ring_lift, auto="clip",
     since="0.2.665", order=505)
