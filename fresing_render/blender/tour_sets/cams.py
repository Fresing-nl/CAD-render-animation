"""Test tour set "cams": joints that follow by a curve, follow two joints, stop at a limit (task 0857b) – its build and its
stop.

One file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and its stop at their place in
the tour."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _animation, _camera, _check, _look, _shot, _surround, _update, stop, tour_set


@tour_set("cams", "Cams, Geneva, planets", "test_cams.step", added="0.2.659", order=117)
def build_cams(b: Build):
    from .. import follow_example
    sc = b.scene
    _look("PRODUCT")
    follow_example.set_up_test_model(sc)
    _update()
    _surround(b, "FACTORY")
    _camera(b, "FRONT", "Tour view")
    shot = _shot(b, "Tour: cams")
    a = _animation(b, "One shaft, many moves", shot.name)

    def step(kind, joint, start, seconds, name, **kw):
        blk = a.blocks.add()
        blk.kind, blk.joint, blk.start, blk.duration = kind, joint, start, seconds
        for k, v in kw.items():
            setattr(blk, k, v)
        blk.name = name
    step("MOTOR", "Shaft", 0.0, 6.0, "The shaft turns", speed_rpm=20.0)
    step("MOTOR", "Sun", 0.0, 6.0, "The sun turns", speed_rpm=20.0)
    step("JOINT", "Ring", 2.0, 2.0, "The ring joins in", to_angle=math.radians(90.0))
    step("JOINT", "Pusher", 0.0, 2.5, "Push", to_dist=0.1)
    step("JOINT", "Pusher", 3.5, 2.5, "Back", to_dist=0.0)


def _check_cams(scene):
    from .. import follow_example, joints
    worst, lift = 0.0, 0.0
    last = max(2, scene.frame_end)
    for k in range(9):
        scene.frame_set(1 + round(k * (last - 1) / 8))
        _update()
        got = follow_example.test_errors(scene)
        _check(len(got) == 7, f"{len(got)} followers, not 7")
        worst = max(worst, max(got.values()))
        lift = max(lift, joints.get_value(joints.find(scene, "Tappet")))
    _check(lift > 0.03, "the cam did not lift the tappet")
    _check(worst < 0.02, f"a follower stands {worst:.3f} (° / mm) beside where its machine would hold it")
    return f"7 followers, each where its machine would hold it to {worst:.4f} (° / mm)"


stop("cams", MOTION, "cams", "Cam, Geneva wheel, planets",
     "Left: one turning shaft lifts the green rod by its cam (up, a rest, down) and turns the blue Geneva wheel a quarter "
     "once a turn; the wheel stands still in between. Middle: the green carrier turns with the sun, and faster while the "
     "blue ring turns too. Right: the pusher slides on, the steel bolt stops at the plate and waits for it.",
     where="4 Motion > Joints", animation="One shaft, many moves", play=True, check=_check_cams, auto="clip",
     since="0.2.659", order=497)
