"""Test tour set "waycover2": Two way covers – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (  # noqa: F401
    Build, MOTION, _animation, _camera, _check, _joint_step, _look, _ob, _shot, _surround, _update, stop, tour_set)


@tour_set("waycover2", "Two way covers", "test_waycover_c.step", added="0.2.61", changed="0.2.215", order=140)
def build_waycover_two(b: Build):
    from .. import waycover
    sc = b.scene
    _look("PRODUCT")
    waycover.set_up_test_model(sc, carriage=True)
    _surround(b, "ASSEMBLY")
    _camera(b, "ISO", "Tour view")
    shot = _shot(b, "Tour: two way covers")
    a = _animation(b, "Carriage across and back", shot.name)
    _joint_step(a, "X axis", 0.0, 2.0, waycover.TEST_TRAVEL, slide=True)
    _joint_step(a, "X axis", 2.5, 2.0, 0.0, slide=True)


def _check_waycover_two(scene):
    from mathutils import Vector

    def min_x(o):
        return min((o.matrix_world @ Vector(c)).x for c in o.bound_box)

    scene.frame_set(1)
    _update()
    rest = [min_x(_ob(scene, f"COVER.R.{k}")) for k in (1, 4)]
    scene.frame_set(round(1 + 2.0 * 25))
    _update()
    _update()
    mm = [(min_x(_ob(scene, f"COVER.R.{k}")) - r) * 1000 for k, r in zip((1, 4), rest)]
    _check(abs(mm[0] - 200) < 0.1 and abs(mm[1] - 800) < 0.1,
           f"the right cover's sections 1 and 4 moved {mm[0]:.1f} and {mm[1]:.1f} mm, not 200 and 800 mm")
    return "right cover closed: sections 200 … 1000 mm"


stop("waycover2", MOTION, "waycover2", "Two way covers on one axis",
     "A cover on each side of the carriage: as it slides 1000 mm to the right the left cover opens and the right one "
     "closes, every section by its own share; the plates next to the carriage ride on it. And back.",
     where="4 Motion > Way covers", animation="Carriage across and back", play=True,
     check=_check_waycover_two, auto="clip", since="0.2.61", changed="0.2.215", order=520)
