"""What others on the truck may ask about its body (task 0883h; in a file of its own since 0915)."""
from __future__ import annotations

import math

from ..modular import Fact

AIR, LOWEST = .020, .040                  # free over a tyre; a closed body's lowest edge above the frame


def tyres_up(lay) -> tuple:
    """Where the tyres reach up beside the body's low edge, on a low frame or under a lifted axle: ((from, to, how high above the frame it has to stay clear), …), metres
    behind the body's front wall. Nothing on most trucks, so that their bodies stay one shape."""
    r, out = lay.tyre[0], []
    for k, (x, *_more) in enumerate(lay.xs):
        middle = lay.wheel_z(k) - lay.frame_z
        if middle + r + AIR > LOWEST:
            half, d = math.sqrt((r + AIR) ** 2 - (LOWEST - middle) ** 2), lay.body_front - x
            if d + half > 0 and d - half < lay.bed:
                out.append((round(d - half, 3), round(d + half, 3), round(middle + r + AIR, 3)))
    return tuple(sorted(out))


def over_tyres(lay) -> float:
    """How high above the frame something in one piece along the side has to begin to clear every tyre (below 0: under the frame's edge)."""
    return round(max(lay.wheel_z(k) for k in range(len(lay.xs))) + lay.tyre[0] + AIR - lay.frame_z, 3)


def side_steps(lay) -> tuple:
    """The steps under a closed body's usual side doors: ((wall, "usual" / "deep" / "slim", from, to), …): the usual one where no wheel is below it, else what room there is beside the wheel, or none."""
    if lay.board is None or lay.own("body", lay.body).get("places") is not None:          # (doors set by hand carry their own)
        return ()
    out = []
    for i in lay.board.items:
        if i.sort == "door" and i.wall in ("left", "right"):
            free = any(a <= i.at + .10 and i.end - .10 <= e for a, e, _deep in lay.board.walls[i.wall].under)
            if free or i.step:
                out.append((i.wall, "usual", round(i.at, 3), round(i.end, 3)) if free else (i.wall, *i.step))
    return tuple(out)


FACTS = {
    "tyres_up": Fact("a closed body: where a tyre reaches up beside its low edge: ((from, to, clear up to), …)", tyres_up, ()),
    "clear_from": Fact("how high above the frame something along the whole side has to begin to clear the tyres", over_tyres, -.05),
    "side_steps": Fact("a closed body: the steps under its usual side doors: ((wall, kind, from, to), …)", side_steps, ()),
    "floor": Fact("the body's loading floor above the frame", lambda lay: lay.floor_at, .18),
    "rear_open": Fact("does the body stand open at the rear (its own choice ``open`` is \"rear\" or \"all\")", lambda lay: lay.own("body", lay.body).get("open") in ("rear", "all"), False),
    "wheels": Fact("metres behind the body's front of the axles under it", lambda lay: tuple(round(lay.body_front - x, 4) for x, *_ in lay.xs if lay.body_front - x > -.6), (3.3,)),
    "waist": Fact("the height of the cab's two-colour line above the frame", lambda lay: round(lay.waist() - lay.frame_z, 4), .35)}
