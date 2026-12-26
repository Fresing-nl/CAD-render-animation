"""Test tour set "winch_sea" (task 0858d): what a crane's winch does against the ship's motion. Three of the app's small
knuckle-boom cranes beside each other on its own work vessel in a rough sea, the same lift with the winch Off, Passive and
Active. The scene and its check are ``winch_sea_example.py`` (shared with the PC check). Every number is invented."""

from __future__ import annotations

from ..tour import ALL, MOTION, Build, _animation, _camera, _check, _look, _shot, _update, stop, tour_set

ANIM = "Tour: winch at sea"


@tour_set("winch_sea", "A crane's winch at sea", added="next", order=610)
def build_winch_sea(b: Build):
    from mathutils import Matrix, Vector

    from .. import winch_sea_example as X
    sc = b.scene
    _look("PRODUCT")
    names = X.set_up(sc)
    _update()
    cam = _camera(b, "ISO", "Tour winch at sea", lens=44.0)
    at, look = Vector((0.5, 52.0, 7.0)), Vector((-6.2, 10.0, 4.4))
    cam.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.clip_end = 5000.0
    shot = _shot(b, "Tour: winch at sea")
    an = _animation(b, ANIM, shot.name)
    X.add_lift(sc, an, names)
    an.tail = 12.0


def _check_winch_sea(scene):
    from .. import winch_sea_example as X
    try:
        return X.summary(scene, min(160, scene.frame_end // 2), scene.frame_end)
    except ValueError as exc:
        _check(False, str(exc))


stop("winch_sea", MOTION, "winch_sea", "A crane's winch at sea: Off, Passive, Active",
     "Three small cranes on the app's own work vessel in a rough sea do the same lift. Left the winch is Off: the box goes up and "
     "down with the ship, more than a metre each way. In the middle Passive: a gas spring takes most of it out. Right Active: "
     "the winch pays out and in against the ship's motion and the box nearly stands still – its drum turns all the time. Pick a "
     "crane in 8 Lifting plan > Equipment and look at Winch at sea: one line says how far the hook still moves.",
     where="8 Lifting plan > Equipment > Winch at sea", animation=ANIM, play=True, since="next", check=_check_winch_sea,
     auto="clip", setup=None, models=ALL, order=817)
