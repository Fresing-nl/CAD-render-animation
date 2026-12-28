"""Test tour set "multi_sea" (task 0858f): a beam between a crane on a vessel and one on a quay, in a rough sea. The scene and its
check are ``multi_sea_example.py`` (shared with the PC check, whose line plays the lift with both cranes on the vessel too)."""

from __future__ import annotations

from ..tour import ALL, MOTION, Build, _animation, _camera, _check, _look, _shot, _update, stop, tour_set

ANIM = "Tour: ship and quay"


@tour_set("multi_sea", "Ship's crane and quay crane on one load", added="next", order=612)
def build_multi_sea(b: Build):
    from mathutils import Matrix, Vector

    from .. import multi_sea_example as X
    sc = b.scene
    _look("PRODUCT")
    it = X.set_up(sc, True, by="Test tour")
    _update()
    cam = _camera(b, "ISO", "Tour ship and quay", lens=32.0)
    at, look = Vector((17.0, 31.0, 9.5)), Vector((-2.6, 13.2, 5.2))
    cam.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.clip_end = 5000.0
    shot = _shot(b, "Tour: ship and quay")
    X.play(it, _animation(b, ANIM, shot.name))


def _check_multi_sea(scene):
    from .. import multi_sea_example as X
    it = next((x for x in scene.fresing.lifting.multi_lifts if x.name == X.QUAY), None)
    _check(it is not None, "the lift is gone")
    try:
        return X.summary(scene, it)
    except ValueError as exc:
        _check(False, str(exc))


stop("multi_sea", MOTION, "multi_sea", "Ship's crane and quay crane on one load",
     "A small crane on the app's own work vessel and one on a quay lift one beam in a rough sea. The vessel's winch is on Active: it "
     "holds its hook against her motion, so the beam stays nearly level; sideways both hooks still move against each other and "
     "the beam goes along. Open the lift's slider in the 3D view's Lead motions: the line under the shares says how far the two "
     "hooks move against each other. Set the vessel's crane to Off (8 Lifting plan > Equipment > Winch at sea) and it turns red.",
     where="8 Lifting plan > Rigging > Multi-crane lift…", animation=ANIM, play=True, since="next", check=_check_multi_sea,
     auto="clip", setup=None, models=ALL, order=818)
