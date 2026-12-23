"""Test tour set "ball_ends": cylinders with ball ends and rods of one part (task 0857a) – its build and its stop.

One file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and its stop at their place in
the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _animation, _camera, _check, _look, _shot, _surround, _update, stop, tour_set


@tour_set("ball_ends", "Ball ends", "test_ball_ends_a.step", added="next", order=115)
def build_ball_ends(b: Build):
    from .. import ball_pick
    sc = b.scene
    _look("PRODUCT")
    ball_pick.set_up_test_model(sc)
    _update()
    _surround(b, "FACTORY")
    _camera(b, "FRONT", "Tour view")
    shot = _shot(b, "Tour: ball ends")
    a = _animation(b, "Tilt and steer", shot.name)

    def step(joint, start, seconds, to):
        blk = a.blocks.add()
        blk.kind, blk.joint, blk.start, blk.duration = "JOINT", joint, start, seconds
        blk.use_from, blk.to_angle = True, math.radians(to)
        blk.name = f"{joint} to {to}°"
    for joint, to in (("Tilt sideways", (12, -12, 0)), ("Tilt forward", (10, 10, 0)), ("Steer", (22, -22, 0))):
        for k, x in enumerate(to):
            step(joint, float(k), 1.0, x)


def _check_ball_ends(scene):
    from .. import ball_pick, cylinders, joints
    worst, most = 0.0, 0.0
    last = max(2, scene.frame_end)
    for k in range(7):
        scene.frame_set(1 + round(k * (last - 1) / 6))
        _update()
        got = ball_pick.test_errors(scene)
        _check(len(got) == 5, f"{len(got)} cylinders and rods, not 5")
        worst = max(worst, max(got.values()))
        most = max(most, abs(joints.get_value(joints.find(scene, "Tilt sideways"))))
        for c in scene.fresing.cylinders:
            said = cylinders.reach_problem(c, cylinders.stroke_now(scene, c))
            _check(not said, said)
    _check(most > math.radians(5), "the platform did not tilt")
    _check(worst < 0.01, f"a ball is {worst:.3f} mm out of its socket")
    return f"5 cylinders and rods, every ball in its socket to {worst:.4f} mm"


stop("ball_ends", MOTION, "ball_ends", "Ball ends: cylinders and rods that point any way",
     "The platform tilts sideways and forwards at once and its three cylinders follow with a ball at both ends (the one "
     "at the front is telescopic). Beside it an arm swings up and down and pushes a drag link; the two steering arms "
     "swing sideways, with a tie rod between them. Every ball stays in its cup.",
     where="4 Motion > Cylinders", animation="Tilt and steer", play=True, check=_check_ball_ends, auto="clip",
     since="next", order=495)
