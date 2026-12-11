"""Test tour set "waycover": Way cover – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (  # noqa: F401
    Build, MOTION, _animation, _camera, _check, _joint_step, _look, _ob, _shot, _surround, _update, stop, tour_set)


@tour_set("waycover", "Way cover", "test_waycover_b.step", added="0.2.47", changed="0.2.215", order=130)
def build_waycover(b: Build):
    from mathutils import Vector

    from .. import joints, waycover
    sc = b.scene
    _look("PRODUCT")
    names = [["COVER.1.PLATE", "COVER.1.FLANGE"], ["COVER.2"], ["COVER.3.PLATE", "COVER.3.FLANGE"], ["COVER.4"],
             ["COVER.5"]]
    axis = joints.create(sc, "SLIDE", [_ob(sc, "CARRIAGE")], Vector((0.2, 0.3, 0.2)), Vector((1, 0, 0)),
                         name="X axis")
    axis.use_limits = True
    axis.slide_min, axis.slide_max = 0.0, waycover.TEST_TRAVEL
    c = waycover.settings(sc)
    c.axis, c.total = "X axis", waycover.TEST_TRAVEL
    for g in names:
        waycover.add_section(sc, [_ob(sc, n) for n in g])
    built, problems = waycover.make(sc)
    _check(built == 5 and not problems, f"the way cover was not made: {problems}")
    _surround(b, "ASSEMBLY")
    _camera(b, "ISO", "Tour view")
    shot = _shot(b, "Tour: way cover")
    a = _animation(b, "X axis out and back", shot.name)
    _joint_step(a, "X axis", 0.0, 2.0, waycover.TEST_TRAVEL, slide=True)
    _joint_step(a, "X axis", 2.5, 2.0, 0.0, slide=True)


def _check_waycover(scene):
    from mathutils import Vector

    def min_x(o):
        return min((o.matrix_world @ Vector(c)).x for c in o.bound_box)

    scene.frame_set(1)
    _update()
    rest = min_x(_ob(scene, "COVER.5"))
    f = round(1 + 2.0 * 25)
    scene.frame_set(f)
    _update()
    _update()
    mm = (min_x(_ob(scene, "COVER.5")) - rest) * 1000
    _check(abs(mm - 1000) < 0.1, f"the last section moved {mm:.1f} mm, not 1000 mm")
    return "5 sections, the last 1000 mm"


stop("waycover", MOTION, "waycover", "Way cover follows the axis",
     "The carriage slides 1000 mm along X on its rails and back; the five folded-sheet cover sections telescope out "
     "and in with it, each by its own share, over the rails and the ball screw.", where="4 Motion > Way covers", animation="X axis out and back", play=True,
     check=_check_waycover, auto="clip", since="0.2.47", changed="0.2.215", order=510)
