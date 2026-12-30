"""Test tour set "winch_sea" (task 0858d): what a crane's winch does against the ship's motion. Three of the app's small
knuckle-boom cranes beside each other on its own work vessel in a rough sea, the same lift with the winch Off, Passive and
Active. The scene and its check are ``winch_sea_example.py`` (shared with the PC check). Every number is invented."""

from __future__ import annotations

from ..tour import ALL, MOTION, Build, _animation, _camera, _check, _look, _shot, _update, stop, tour_set

ANIM = "Tour: winch at sea"


@tour_set("winch_sea", "A crane's winch at sea", added="0.2.694", changed="0.2.728", order=610)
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
    X.limits(sc)


def _check_winch_sea(scene):
    from .. import winch_sea_example as X
    try:
        return X.summary(scene, min(160, scene.frame_end // 2), scene.frame_end)
    except ValueError as exc:
        _check(False, str(exc))


stop("winch_sea", MOTION, "winch_sea", "A crane's winch at sea",
     "Three small cranes on the app's own work vessel in a rough sea do the same lift. Left the winch is Off: the box goes up and "
     "down with the ship, more than a metre each way. In the middle Passive: a gas spring takes most of it out. Right Active: "
     "the winch pays out and in against the ship's motion and the box nearly stands still – its drum turns all the time. Pick a "
     "crane in 8 Lifting plan > Equipment and look at Winch at sea: one line says how far the hook still moves.",
     where="8 Lifting plan > Equipment > Winch at sea", animation=ANIM, play=True, since="0.2.694", check=_check_winch_sea,
     auto="clip", setup=None, models=ALL, order=817)


def _checks_setup(scene):
    """The Active crane picked and its lift checked along the path: the table stands in the panel."""
    from .. import lifting, lifting_path as LP, winch_sea_example as X
    X.limits(scene)
    c = lifting.active_crane(scene)
    ld = next(x for x in lifting.plan(scene).loads if x.hung_on == c.name)
    LP.use_animation(scene, ANIM)
    LP.check(scene, c, ld, build=scene.fresing.anim_baked != ANIM)


def _check_ship_checks(scene):
    from .. import winch_sea_example as X
    try:
        return X.check_summary(scene, ANIM)[0]
    except ValueError as exc:
        _check(False, str(exc))


# task 0858e: the ship's six rows of the same lift
stop("ship_checks", MOTION, "winch_sea", "A ship crane's checks",
     "The same three cranes; the one with its winch on Active is picked and its lift is checked along the path. Under the rows "
     "you know stand six for the ship, from Chart at sea to Load's swing, each at its worst moment in ten minutes of this sea. "
     "Left at the hook is green: the hook moves ±0.13 m and ±0.4 m is entered. Chart at sea is red: this small crane has no "
     "chart for waves of 4.4 m. Crane use is never green here, as its chart is for still water. Pick the crane with its winch "
     "Off, press Check along the path again: Left at the hook turns red.",
     where="8 Lifting plan > Lift path & checks", animation=ANIM, since="0.2.728", check=_check_ship_checks,
     setup=_checks_setup, models=ALL, order=818)
