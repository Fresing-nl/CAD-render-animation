"""Test tour set "wading": a machine that drives from the beach into the sea and digs there (task 0874) – its build and its stop.

The plain box on two tracks of tools/make_test_sea_box.py on the app's own beach (``wading_example.set_up``, shared with the PC check's
motion.wading)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set

ANIM = "Into the sea"
SECONDS = 6.0


@tour_set("wading", "Into the sea", "test_sea_box.step", added="0.2.698", changed="0.2.730", order=268)
def build_wading(b: Build):
    from .. import wading_example as X
    got = X.set_up(b.scene, seconds=SECONDS, before=0.1)
    _update()
    cam = _camera(b, "ISO", "Tour view", lens=32.0)
    X.camera(b.scene, got, cam)
    a = got["animation"]
    a.name, a.start_shot = ANIM, _shot(b, "@into_the_sea").name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_wading(scene):
    from .. import wading_example as X
    keep = scene.frame_current
    try:
        got = X.result(scene)
    finally:
        scene.frame_set(keep)
    _check(got["deep"] > 0.4, f"the machine stands in only {got['deep']:.2f} m of water")
    _check(got["gap"] < 0.08, f"a track is {got['gap'] * 1000:.0f} mm off the ground or in it")
    _check(got["trench"] > 0.2, f"the trench under water is only {got['trench']:.2f} m deep")
    _check(got["moved"] > 0.004, "the sea does not move round the machine")
    _check(got["wet"] > 5, f"only {got['wet']} parts are wet")
    return (f"{got['deep']:.1f} m of water, trench {got['trench']:.2f} m deep, the sea moves up to {got['moved'] * 100:.0f} cm round "
            f"it, {got['wet']} parts wet; {got['words']}")


stop("into_the_sea", MOTION, "wading", "From the beach into the sea",
     "Press Build & play and wait until the bars are full. A plain box on two tracks drives from the wet sand into the sea "
     "and lowers the share behind it. The tracks stay on the ground under water, small waves and foam run round them, the share leaves a trench on the sea "
     "bed. What came under water is dark and shines, the tracks carry sand. In 4 Motion > Drive along a path, In the sea: the "
     "line says how deep the water gets and how much room is left under the box's lid. Cut the sea open here shows the tracks and the "
     "share under water.",
     where=places.where("FRESING_PT_drive"), animation=ANIM, play=True, since="0.2.698", check=_check_wading,
     auto="clip", order=678)
