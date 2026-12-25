"""Container carrier for a 20 ft container (task 0883h). ISO 668: 6.058 x 2.438 m, 2.591 or 2.896 m high."""
import numpy as np

from ..trailer_bodies import container, twist_locks
from ..truck_frame import Body, Field, Floor, Option
from ._open import GUARDED, ONE_PIECE, SUB, Bed, leaves, mark, strong, subframe

LONG = 6.058
Z = SUB + .08
DOORS = ("CONTAINER DOOR", "DOOR PANEL", "LOCK BAR", "LOCK HANDLE", "LOCK GUIDE")


def cradle(s, L, places, z, style="tube", w=2.50):
    """A frame without a floor: cross beams where the locks are, long tubes outside."""
    subframe(s, .04, L - .04)
    h = w / 2
    for d in places:
        s.box("LOCK BEAM", "chassis", (d - .075, d + .075), (-h, h), (SUB + .001, z - .013), .010)
        if s.near:
            s.box("LOCK BEAM FOOT", "chassis", (d - .11, d + .11), (.33, .46), (SUB - .02, SUB + .012), .004, both=True)
            s.bolts([(d + q, .395, SUB + .012) for q in (-.09, .09)], "z")
    s.box("OUTER RAIL", "chassis", (.02, L - .02), (h - .06, h), (z - .13, z - .03), .012, both=True)
    s.box("END BEAM", "chassis", (L - .06, L), (-h + .061, h - .061), (z - .13, z - .03), .010)
    s.box("END BEAM", "chassis", (0, .06), (-h + .061, h - .061), (z - .13, z - .03), .010)
    mark(s, L, h + .002, z - .092)
    s.tape(.1, L - .1, z - .045, h + .001)


def make(v):
    s, L = Bed(v), v.length
    at = [.03 + .102, .03 + LONG - .102]
    cradle(s, L, at, Z)
    twist_locks(s, at, Z)
    if s.near:                                                                    # corner guides at the front, a step on the left
        s.side_plate("CORNER GUIDE", "chassis", [(-.0, Z - .05), (.022, Z - .05), (.022, Z + .20), (-.0, Z + .14)], (.98, 1.18))
        for d in np.linspace(1.2, L - 1.2, 4):
            s.box("CRADLE MEMBER", "chassis", (d - .03, d + .03), (.44, 1.185), (.04, Z - .05), .005, both=True)
    if v.kind != "none":
        high = 2.896 if v.kind == "high" else 2.591
        n0 = s.count
        container(s, .03, LONG, Z, high)
        leaves(s, n0, DOORS, .03 + LONG - .02, 2.438 / 2 - .10, "body_door", 262.0)
    share = {"body_door_l": 1.0, "body_door_r": 1.0} if v.kind != "none" and v.doors == "open" else None
    return s.finish([(0, L, 1.25, .02, Z - .02)] + ([(.03, .03 + LONG, 1.219, Z, Z + (2.896 if v.kind == "high" else 2.591))] if v.kind != "none" else []), share)


MODULE = Body("container", "Container carrier, 20 ft", make, weight=2, length=(6.15, 7.5, .05, 6.15), asks=("bed",), usual=GUARDED, needs=ONE_PIECE, gives=("container",),
              fields=(Field("kind", "Container", (Option("c20", "20 ft", 4), Option("high", "20 ft, high", 1), Option("none", "None", 1))),
                      Field("doors", "Container doors", (Option("closed", "Closed", 1), Option("open", "Open", 0)))),
              high=lambda v: Z + {"c20": 2.60, "high": 2.905, "none": .22}[v.kind], mass=lambda v: .9 + (2.2 if v.kind != "none" else 0), least=lambda v: 4.0,
              width=lambda v: 2.51 if v.doors == "closed" else 3.0, standing=lambda v: v.doors == "open" and v.kind != "none", reach=lambda v: .06,
              floor=lambda v: Floor(Z, 0.0, -v.length, 2.5, tuple((-d, k * 1.13) for d in (.132, .03 + LONG - .102) for k in (1, -1)), 6.0) if v.kind == "none" else Floor(Z + .15, -.10, -.03 - LONG + .10, 2.33, strong(LONG), 1.0))
