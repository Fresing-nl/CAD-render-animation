"""Test tour set "test_drive": Test drive with one click (task 0916a) – the car on the drive ground, as Start driving makes it."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set


@tour_set("test_drive", "Test drive", added="next", order=618)
def build_test_drive(b: Build):
    from mathutils import Vector

    from .. import test_drive as TD
    ob = TD.furnish(b.scene, "car", "drive")
    _update()
    cam = _camera(b, "ISO", "Tour view")
    look = ob.matrix_world.translation + Vector((8.0, 0.0, 0.5))
    at = look + Vector((-19.0, -9.0, 5.5))
    m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = at
    cam.matrix_world = m
    _shot(b, "Tour: test drive")


def _check_test_drive(scene):
    from .. import test_drive as TD
    _check(TD.now(scene) == ("car", "drive") and TD.driven(scene) is not None, "the car of the test drive is not in the project")
    got = TD.test_check(scene)
    _check(got["keys"] > 9.0 and got["controller"] > 9.0,
           f"made keys drove it {got['keys']:.1f} m, a made-up controller {got['controller']:.1f} m of 10 m each")
    _check(got["high"] < 0.01, f"it left the flat lane by {got['high'] * 1000.0:.0f} mm")
    return f"{len(TD.vehicles())} vehicles; the car: {got['keys']:.0f} m with keys, {got['controller']:.0f} m with a made-up controller"


stop("test_drive", MOTION, "test_drive", "Test drive: at the wheel with one click",
     "The car stands on the drive ground. 1. Press Back to the start: you sit at the wheel. 2. Drive with the arrow keys or a game "
     "controller: the figure of eight, the bay between the cones, the plank deck, the gravel road over the hill. 3. H = back to the "
     "start, V = another vehicle (in a new project). 4. Enter keeps the drive, then Add to animation and Build & play. "
     "In your own project it begins with Test drive….",
     where=places.where("FRESING_PT_drive"), shot="Tour: test drive", since="next", check=_check_test_drive, order=989.7)
