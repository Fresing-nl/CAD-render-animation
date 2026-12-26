"""Test tour set "ship_cranes" (task 0858c): two of the five built-in cranes for ships on the app's own work vessel – the knuckle-boom
crane for work under water at her side, the A-frame over her stern. What the stop checks is shared with the PC check
(``ship_crane_example.check``). Every crane and number is invented."""

from __future__ import annotations

import math

from ..tour import ALL, MOTION, Build, _animation, _camera, _check, _joint_step, _look, _shot, _update, stop, tour_set

ANIM = "Tour: cranes for ships"


@tour_set("ship_cranes", "Cranes for ships", added="next", order=610)
def build_ship_cranes(b: Build):
    """SK-100 and AF-25 placed on the vessel's deck, vessel motion on: the boom slews over the side and the hook goes down, the
    A-frame tilts out over the stern with its hook held level."""
    from mathutils import Matrix, Vector

    from .. import lifting, ship_crane_example as SX, vessel_motion as VM
    sc = b.scene
    _look("PRODUCT")
    k, a = SX.on_own_vessel(sc)
    SX.set_to(sc, k, **{"Main_boom": 62.0, "Knuckle": -70.0, "Hoist": 3000.0, "Slew": 50.0})
    SX.set_to(sc, a, Tilt=-18.0, Hoist=3500.0)
    VM.settings(sc).enabled = True
    VM.changed(sc)
    _update()
    cam = _camera(b, "ISO", "Tour ship cranes", lens=32.0)
    at, look = Vector((40.0, 46.0, 17.0)), Vector((-6.0, 3.0, 7.0))
    cam.matrix_world = Matrix.Translation(at) @ (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.clip_end = 5000.0
    shot = _shot(b, "Tour: cranes for ships")
    names = {c.item_name: lifting.prefix(c) for c in (k, a)}
    an = _animation(b, ANIM, shot.name)
    _joint_step(an, names["AF-25"] + "Tilt", 0.5, 5.0, math.radians(38.0), label="Tilt out over the stern")
    _joint_step(an, names["SK-100"] + "Slew", 1.0, 4.0, math.radians(90.0), label="Slew over the side")
    _joint_step(an, names["SK-100"] + "Hoist", 5.0, 3.0, 9.0, slide=True, label="Hook down to the water")


def _check_ship_cranes(scene):
    from .. import lifting, ship_crane_example as SX
    cranes = list(lifting.plan(scene).cranes)
    _check(sorted(c.item_name for c in cranes) == ["AF-25", "SK-100"], "a crane is gone")
    try:
        return "; ".join(SX.check(scene, c) for c in cranes)
    except ValueError as exc:
        _check(False, str(exc))


stop("ship_cranes", MOTION, "ship_cranes", "Cranes for ships",
     "Two of the five cranes for ships that come with the app, on its own work vessel: SK-100, a 100 t knuckle-boom crane for work "
     "under water with a big winch on its boom, and AF-25, a 25 t A-frame at the stern. The A-frame tilts out and its hook stays level; "
     "the other crane slews over the side and lowers its hook. The other three have a straight boom on a pedestal: SC-10, SC-50 and "
     "SC-150. All five are in 8 Lifting plan > Equipment > Place…, under Cranes for ships; every number is a SAMPLE.",
     where="8 Lifting plan > Equipment > Place…", animation=ANIM, play=True, since="next", check=_check_ship_cranes, auto="clip",
     setup=None, models=ALL, order=817)
