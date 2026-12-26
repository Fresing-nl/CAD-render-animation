"""Test tour set "hoses": Hoses and a cable – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import math

from ..tour import (  # noqa: F401
    Build, MOTION, _animation, _camera, _check, _flex_over_frames, _joint_step, _look, _shot, _surround, _update,
    stop, tour_set)

HOSES_ANIM = "Arm up and down"


def hoses_motion(a) -> None:
    """The steps of the hoses stop: the arm goes up 18° and down to -8° while the slide goes out and back."""
    _joint_step(a, "Luff", 0.0, 2.0, math.radians(18.0), label="Arm up 18°")
    _joint_step(a, "Slide", 0.5, 2.0, 0.36, slide=True, label="Slide out 360 mm")
    _joint_step(a, "Luff", 2.0, 2.0, math.radians(-8.0), label="Arm down to -8°")
    _joint_step(a, "Slide", 2.5, 1.5, -0.30, slide=True, label="Slide back 660 mm")


@tour_set("hoses", "Hoses and a cable", "test_flex_hoses_a.step", added="0.2.78", changed="0.2.211", order=150)
def build_hoses(b: Build):
    from .. import flex
    sc = b.scene
    _look("PRODUCT")
    made = flex.set_up_test_hoses(sc)
    _check(len(made["items"]) == 4, f"only {len(made['items'])} of the 4 hoses were made")
    _update()
    _surround(b, "FACTORY")
    _camera(b, "ISO", "Tour view")
    shot = _shot(b, "Tour: hoses")
    hoses_motion(_animation(b, HOSES_ANIM, shot.name))


def _check_hoses(scene):
    end, stretch, _chord, moved = _flex_over_frames(scene, "HOSE")
    _check(moved > 0.05, f"the hoses moved only {moved * 1000:.0f} mm: they do not follow the arm")
    _check(end < 1e-4, f"a hose end is {end * 1000:.2f} mm off its fitting")
    _check(stretch < 0.005, f"a hose changed its length by {stretch * 100:.2f} %")
    return f"4 hoses, ends on their fittings to {end * 1000:.3f} mm, length kept to {stretch * 100:.2f} %"


stop("hoses", MOTION, "hoses", "Hoses and a cable follow the arm",
     "The arm goes up and down and the slide travels: the three hydraulic hoses and the hanging cable bend along, "
     "their ends stay on the fittings and none gets longer or shorter.", where="4 Motion > Hoses and drag chains",
     animation=HOSES_ANIM, play=True, since="0.2.78", changed="0.2.211", check=_check_hoses, auto="clip", order=530)
