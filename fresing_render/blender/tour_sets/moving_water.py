"""Test tour set "moving_water": water that moves round a pile, a rock and a wheel (task 0862b) – its build and its stop. The
scene is ``moving_water_bench.set_up``'s, shared with the PC check's scene.moving_water."""

from __future__ import annotations

from ...core import places
from ..tour import ALL, Build, LOOK, _check, _shot, _update, stop, tour_set


@tour_set("moving_water", "Water that moves round parts", "test_crane_a.step", added="0.2.674", changed="0.2.685", order=661)
def build_moving_water(b: Build):
    """The test terrain's river with a pile and a rock standing in it and a wheel that drives through."""
    from .. import moving_water_bench as MB
    d = MB.set_up(b.scene)
    MB.camera(b.scene)
    _update()
    d["anim"].start_shot = _shot(b, "@moving_water").name


def _check_moving_water(scene):
    from .. import moving_water_bench as MB
    try:
        return MB.check(scene)
    except ValueError as exc:
        _check(False, str(exc))


stop("moving_water", LOOK, "moving_water", "Water moves round your parts",
     "Press Build & play. The river rises before the pile and the rock and flows round them, and the wheel that drives "
     "through throws drops and leaves foam and brown stirred-up water behind it. The pile, the rock and the wheel stay dark "
     "and wet up to where the water was. No line shows where the moving water meets the river. Select the "
     "pile, press on it and drag it in the river: the water follows while you drag. The first time through it works each "
     "picture out, so it plays slowly once; the bar in the panel shows how far it is.",
     where=places.where("FRESING_PT_moving_water"), animation="Wheel through the river", play=True, since="0.2.674",
     check=_check_moving_water, models=ALL, order=296.95)
