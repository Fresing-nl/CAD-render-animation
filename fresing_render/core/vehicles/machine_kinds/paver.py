"""Asphalt pavers on tracks (task 0891g): 10 t for paths and 19 t for roads. Sizes: ``tasks/0891/REF-machines.md`` g."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Plan


def b(long, width, top, r, shoe, floor, full, hopper, wide, big):
    """``width`` = over the tracks, ``full`` = as it drives, ``hopper`` = its sides open, ``wide`` = the screed slid out; ``big`` = against the 19 t's."""
    return {"wheelbase": long, "width": width, "top": top, "rear": -long - 1.08 * r - .02, "r1": r, "w1": shoe, "floor": floor, "full": full, "hopper": hopper, "wide": wide, "big": big}


SIZES = (Klass("10", "10 t", 10.2, b(2.05, 1.62, 3.50, .30, .26, 1.22, 1.85, 3.35, 3.40, .82), 2), Klass("19", "19 t", 19.4, b(2.75, 2.195, 3.86, .33, .305, 1.42, 2.55, 3.265, 5.00, 1.0), 3))


def plan(g) -> Plan:
    s = g.big
    x0 = g.rear                                                       # the platform's end
    room = (1.45 * s, round(max(g.full, g.width + .22 * s), 2) - .06)
    seat = (x0 + room[0] / 2, 0.0)
    return Plan(x0, 1.57 * s, .20 * s, g.floor, 2.05 * s + .04, seat, room, (-.95 * s, 0.0, .52 * s), .9 * s, 1.57 * s, exhaust=(-.62 * s, .55 * s, 2.02 * s, 1), solids=((x0, 1.5 * s, g.full / 2, 0.0, g.floor, False),))


MODULE = Machine("paver", "Paver", None, kind=("paver", "Paver"), sizes=SIZES, plan=plan, steers=("skid",),
                 has={"body": ("paver", "paver_old"), "drive": ("diesel",), "run": ("paver_tracks",), "place": ("paver_deck",), "arm": ("screed",), "extra": ("paver_hopper",)},
                 usual={"size": "19", "things": ("beacon",)}, colour="RAL 2011", about="Takes asphalt from a truck into its hopper and lays it down flat and hot, as wide as its screed.",
                 starts={"paver_19t": ("Paver, 19 t", {}), "paver_10t": ("Paver, 10 t", {"size": "10"}), "paver_old": ("Paver of the nineties, 19 t", {"body": "paver_old"})})
