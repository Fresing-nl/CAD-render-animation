"""The site dumper whose driver turns round with seat, wheel and pedals (task 0891f, round 2): he looks at the tub while he tips and over the hood while he drives."""
from __future__ import annotations

from dataclasses import replace

from .. import earth_kit as X
from ..earth_kit import K, drawn, few, math, near, np, pick
from ..kit import Model
from ._kit import Arm, Bench, Move, Node, Put, Rig, Shape
from .dumper_cabs import SITE, place
from .earth_cabs import driver
from .site_dumper_tubs import ASKS, MODULES as TUBS

LOOK = Move("look", "Driver's place turned round", 0.0, 180.0, "°", 5.0)
AHEAD = .10                                                           # the ring lies this far before the seat's middle: seat, wheel and pedals pass the panes with the same room


@drawn
def turning_seat(v):
    """Seen from its ring's middle on the floor: the plate that turns, on it the seat, the leaning column with the wheel, the box with the lever."""
    b, m = Bench(v), Model([])
    n = pick(48, 20, 8)
    b.add(X.revolve("TURNING RING", "castiron", [(0, 0), (.33, 0), (.33, .016), (0, .016)], n, "z", 40), X.revolve("TURNING PLATE", "blackpaint", [(0, .012), (.52, .012), (.54, .020), (.54, .032), (.53, .040), (0, .040)], n, "z", 40))
    if near():
        b.add(X.slab("STEP TREAD", "rubber", K.circle(0, 0, .50, pick(40, 16, 8)), X.K.FLAT, .038, .045, 0))
        b.add(*few([X.screw((.515 * math.cos(a), .515 * math.sin(a), .040), (0, 0, 1), .008, "zinc", washer=False) for a in np.radians(range(0, 360, 45))]))
    driver(m, -AHEAD, 0.0, .042, foot=.42)
    b.out += m.parts
    b.boxes = [((.5, .5, .75), (-AHEAD, 0, .45))]
    return b.done()


def turned(i):
    tub = next(q for q in TUBS if q.id == i)

    def rig(v, base) -> Rig:
        r = tub.rig(v, base)
        at = (v.seat[0] + AHEAD, v.seat[1], v.floor + .012)
        return Rig([*r.moves, LOOK], [*r.nodes.values(), Node("driver", "Driver's place", "body", at, "z", lambda p, _at: p["look"])], [*r.puts, Put("turning_seat", {}, "driver", at, "cab")], r.rams, r.lines, r.head, r.marks, r.feels)
    return replace(tub, id=i + "_dual", label=tub.label + ", the driver's place turns", weight=2, asks=(*ASKS, "seat", "floor"), rig=rig, moves=(*tub.moves, LOOK))


MODULES = (turned("site_turntable"), turned("site_tub"), place("turning_cab", "Cab, the driver's place in it turns", replace(SITE, lever=None)), Shape("turning_seat", "Driver's place that turns", turning_seat, asks=()))
