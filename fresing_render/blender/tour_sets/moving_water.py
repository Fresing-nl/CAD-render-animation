"""Test tour set "moving_water": water that moves round a pile, a rock and a wheel (task 0862b) – its build and its stop. The
scene is ``moving_water_bench.set_up``'s, shared with the PC check's scene.moving_water."""

from __future__ import annotations

from ...core import places
from ..tour import ALL, Build, LOOK, _check, _shot, _update, stop, tour_set


@tour_set("moving_water", "Water that moves round parts", "test_crane_a.step", added="0.2.674", changed="0.2.727", order=661)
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


@tour_set("moving_water_harbour", "A barge that moors", "test_crane_a.step", added="0.2.756", order=662)
def build_moving_water_harbour(b: Build):
    """The river with its quay and the plain barge that comes up it, turns and moors (task 0862e)."""
    from .. import moving_water_harbour as MH
    d = MH.set_up(b.scene)
    MH.camera(b.scene)
    _update()
    d["anim"].start_shot = _shot(b, "@moving_water_harbour").name


def _check_harbour(scene):
    from .. import moving_water_harbour as MH
    try:
        return MH.check(scene)
    except ValueError as exc:
        _check(False, str(exc))


stop("moving_water_harbour", LOOK, "moving_water_harbour", "A ship moves the river",
     "Press Build & play. The barge comes up the river with a small wave before her bow and a wake behind her, turns before "
     "the quay and moors beside it. Her waves come back from the quay, and the water comes to rest when she lies still. Click "
     "the barge: the panel says that her hull moves River 1 – the boxes on her deck do not count. The first time through it works "
     "each picture out, so it plays slowly once.",
     where=places.where("FRESING_PT_moving_water"), animation="Barge moors at the quay", play=True, since="0.2.756",
     check=_check_harbour, models=ALL, order=296.96)


@tour_set("moving_water_ford", "Wheels and tracks in water", "test_sea_box.step", added="0.2.759", order=663)
def build_moving_water_ford(b: Build):
    """The van and the tracked test box each have a ford of their own."""
    from .. import moving_water_ford as ford
    a, _, _ = ford.set_up(b.scene)
    ford.camera(b.scene)
    _update()
    a.start_shot = _shot(b, "@moving_water_ford").name


def _check_ford(scene):
    from .. import moving_water_ford as ford
    try:
        return ford.check(scene)
    except ValueError as exc:
        _check(False, str(exc))


stop("moving_water_ford", LOOK, "moving_water_ford", "Wheels and tracks through a ford",
     "Press Build & play. The van crosses 30 cm of water, then the box on tracks crosses 60 cm. Watch the water "
     "running off the tracks and the dark prints behind them. Select a wheel to see how high the water comes.",
     where=places.where("FRESING_PT_moving_water"), animation="Two fords", play=True, since="0.2.759",
     check=_check_ford, models=ALL, order=296.97)
