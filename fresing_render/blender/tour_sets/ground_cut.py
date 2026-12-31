"""Test tour set "ground_cut": Look into the ground (task 0869b) – its build and its stops.

An invented cable trencher (test_ground_cut.step, tools/make_test_ground_cut.py) on a grassy terrain; the ground opens beside
it while it drives (``ground_cut_example.set_up_test``, shared with the PC check's motion.ground_cut)."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set


@tour_set("ground_cut", "Look into the ground", "test_ground_cut.step", added="0.2.694", order=619)
def build_ground_cut(b: Build):
    """The trencher's joints, a terrain, the ground cut open along with it, the film "Look into the trench"."""
    from mathutils import Matrix

    from .. import ground_cut_example as X
    sc = b.scene
    X.set_up_test(sc)
    _update()
    cam = _camera(b, "ISO", "Tour view")
    eye, look = X.camera_place()
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    shot = _shot(b, "Tour: look into the ground")
    a = sc.fresing.animations[X.ANIMATION]
    a.start_shot = shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    _update()


def _check_film(scene):
    from .. import ground_cut_example as X
    keep = scene.frame_current
    try:
        scene.frame_set(scene.frame_start)
        shut = X.result(scene)["open"]
        scene.frame_set(scene.frame_end)
        got = X.result(scene)
    finally:
        scene.frame_set(keep)
    _check(shut < 0.05, f"the ground is {shut:.1f} m open at the start, not shut")
    _check(10.5 < got["open"] < 11.5, f"the ground is {got['open']:.1f} m open at the end, not 11 m")
    _check(1.8 < got["deep"] < 2.0, f"the slot is {got['deep']:.2f} m deep, not about 1.9 m")
    _check(got["over"] == 0 and got["cut"] > 20, f"{got['over']} pieces of the ground hang over the opening")
    _check(got["behind"] > 0.05, "the cut goes through a cable or the chain")
    _check(1.7 < got["line"] < 1.9, f"the depth line says {got['line']:.2f} m for the cable, not about 1.8 m")
    _check(not got["words"], "; ".join(got["words"]))
    return f"open from 0 to {got['open']:.1f} m, slot {got['deep']:.2f} m deep, the cables and the chain whole in front"


stop("ground_cut", MOTION, "ground_cut", "The earth cut open",
     "Press Build & play. The trencher drives and the ground beside it slides open: you see the layers, the chain and the "
     "cables whole in the slot, a scale in metres and the line that says how deep the cable lies. In the panel, click "
     "another ground and another style of the marks. It shows how it works; it is no calculation.",
     where=places.where("FRESING_PT_ground_cut"), animation="Look into the trench", play=True, since="0.2.694", check=_check_film,
     order=989.7)
