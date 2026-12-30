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


def side_steps(lay) -> tuple:
    """The steps under a closed body's usual side doors: ((wall, "deep" or "slim", from, to), …). None where a wheel stands."""
    if lay.board is None or lay.own("body", lay.body).get("places") is not None:          # (doors set by hand carry their own)
        return ()
    return tuple((i.wall, *i.step) for i in lay.board.items if i.step)


FACTS = {
    "tyres_up": Fact("a closed body: where a tyre reaches up beside its low edge: ((from, to, clear up to), …)", tyres_up, ()),
    "side_steps": Fact("a closed body: the steps under its usual side doors", side_steps, ()),
    "floor": Fact("the body's loading floor above the frame", lambda lay: lay.floor_at, .18),
    "rear_open": Fact("does the body stand open at the rear (its own choice ``open`` is \"rear\" or \"all\")", lambda lay: lay.own("body", lay.body).get("open") in ("rear", "all"), False)}
