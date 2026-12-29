"""Ship (number 23, task 0890f): what a big ship does – goes deeper, takes a load, moves a part, stands on her legs, holds a gangway still.
``blender/ship_moves.py`` works her, her load, the tugs and the water out once every step has said its part."""

from __future__ import annotations

from . import PLAY, STATE, Kind, OnTimeLine


def label(b) -> str:
    from .. import ship_moves
    return ship_moves.step_name(b)


def bake(k, b, f0, f1) -> None:
    from .. import ship_moves
    ship_moves.step(k, b, f0, f1)


def draw(context, box, col, scene, a, b) -> None:
    from ..ui_ship_moves import draw_step
    draw_step(context, box, col, scene, b)


def add(context, a, b) -> None:
    from .. import ship_moves
    it = ship_moves.active(context.scene)
    if it is not None:
        b.ship_of = it.name
    b.easing = "SMOOTH"


def _check(scene, b) -> str:
    from .. import ship_moves
    return "" if ship_moves.top_of(scene, ship_moves.get(scene, b.ship_of)) is not None else "pick a ship first"


def _role(_scene, b) -> str:
    return PLAY if b.ship_does in ("IN", "OUT") else STATE


def _track(_scene, b) -> tuple:
    if not b.ship_of:
        return ()
    what = {"IN": "load", "OUT": "load", "REACH": "gangway", "LET_GO": "gangway", "PART": b.ship_part or "part"}.get(b.ship_does, "hull")
    return ("ship", b.ship_of, what)


def _name(b) -> str:
    from .. import ship_moves
    return ship_moves.step_name(b, short=True)


KINDS = (Kind("SHIP", 23, "Big ship", "A big ship goes deeper or comes up, takes a load in or out, moves her ramp, crane or hatches, stands on her legs or holds her gangway still "
              "(4 Motion > Big ships)", "MOD_OCEAN", motion=True, new_duration=15.0, label_of=label, bake=bake, draw=draw, add=add,
              time_line=OnTimeLine(_role, _track, fills=False, check=_check, name_of=_name)),)
