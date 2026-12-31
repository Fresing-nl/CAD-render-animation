"""What a tram's body without wheels stands on (task 0905h): under the passage a plate from the carrying body's end beam with a round seat and its pin; over it, on that pin, the arm of the body that
hangs. Each half belongs to its own body, both turn about the pin. x = 0 the pin, the body begins ``reach`` behind it; z = 0 the rail. Placed by ``train_space.pieces``."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import SIDE, TOP, rbox, revolve, rounded
from ..modular import Fact
from ..train_frame import Shape
from . import gear_parts as G
from ._look import LIMITS, Look, drawn

B = "chassis"
FACTS = {"carries": Fact("tram_joint: does this body carry the other one", lambda lay: False, True)}
SEAT = .095                                                  # the round bearing's radius
LOW, SPLIT, HIGH = .098, .136, .170                          # the lower plate's underside, where the halves meet, the upper one's top: the bellows' frame begins at .175


@drawn
def joint(v):
    s, x, n = Look(v, LIMITS["end"]), -v.reach, v.pick(20, 8, 4)
    w = .55
    if not v.near:
        s.box("END BEAM", B, (x - .118, x - .002), (-w, w), (LOW + .004, .204), 0, 0)
        s.box("JOINT ARM", B, (x - .11, .10), (-.16, .16), (LOW if v.carries else SPLIT, SPLIT if v.carries else HIGH), 0, 0)
        return s.ready()
    # the beam across under the body's end, the arm from it to the pin: wide at its root, round about the pin
    s.put(M.slab("END BEAM", B, rounded([(x - .118, LOW + .004), (x - .002, LOW + .004), (x - .002, .204), (x - .118, .204)], .010, v.pick(3, 1, 1)), SIDE, -w, w, v.pick(.003, 0, 0), seg=1))
    r = SEAT + .022
    a = math.degrees(math.atan2(.300 - r, -x))
    out = np.array([(x - .010, -.300), *M.arc(0, 0, r, -90 - a * .8, 90 + a * .8, n), (x - .010, .300)])
    z0, z1 = (LOW, SPLIT - .012) if v.carries else (SPLIT + .010, HIGH)
    s.put(M.slab("JOINT ARM", "castiron", out, TOP, z0, z1, v.pick(.004, 0, 0), holes=() if v.carries else [M.arc(0, 0, .0355, 0, 360, v.pick(32, 12, 6) + 1)[:-1]], seg=1))
    if v.carries:                                           # the seat the other one turns on, the pin through both with its nut below
        s.put(revolve("JOINT SEAT", "worn", [(.034, z1 - .001), (SEAT, z1 - .001), (SEAT, SPLIT - .002), (SEAT - .006, SPLIT), (.034, SPLIT)], v.pick(40, 14, 8), "z"),
              revolve("JOINT PIN", "zinc", [(0, LOW - .012), (.024, LOW - .012), (.034, LOW - .002), (.034, HIGH + .001), (0, HIGH + .001)], v.pick(28, 10, 6), "z"))
    else:                                                   # its own ring, the rubber that keeps the dirt out
        s.put(revolve("JOINT RING", "castiron", [(.036, SPLIT + .001), (SEAT, SPLIT + .001), (SEAT, z0 + .001), (.036, z0 + .001)], v.pick(40, 14, 8), "z"),
              revolve("JOINT GAITER", "rubber", [(SEAT + .001, SPLIT - .009), (SEAT + .008, SPLIT - .009), (SEAT + .016, SPLIT - .003), (SEAT + .009, SPLIT + .002), (SEAT + .016, SPLIT + .007), (SEAT + .008, SPLIT + .0105), (SEAT + .001, SPLIT + .0105)][:: 1], v.pick(44, 16, 8), "z", closed=True))
    if v.close:                                             # ribs in the corner of beam and arm, the bolts of the beam under the body
        for y in (.27, .10, -.10, -.27):
            tri = [(x - .004, z1 - .001), (x + .110, z1 - .001), (x - .004, .168)] if v.carries else [(x - .004, LOW + .008), (x + .110, z0 + .001), (x - .004, z0 + .001)]
            s.put(M.slab("JOINT RIB", B, tri, SIDE, y - .005, y + .005, 0))
        for y in (-.48, -.36, .36, .48):
            s.put(rbox("BEAM LUG", B, (.05, .06, .034), (x - .140, y, .203), .002, 0), *M.bolt((x - .146, y, .186), (0, 0, -1), .014))
        if v.full:
            s.put(*G.bead([(x + .001, -.290, z1 + .001), (x + .001, .290, z1 + .001)]), *G.bead([(x + .001, -.290, z0 - .001), (x + .001, .290, z0 - .001)]))
            if v.carries:                                   # grease goes to the seat through a pipe from the side; the lock plate that keeps the pin
                s.put(*G.cable([(x - .06, .50, LOW - .004), (x + .02, .42, LOW - .012), (x + .16, .20, LOW - .008), (-.10, .055, LOW - .007), (-.055, .030, LOW - .006)], .004, ("hose", "hose"), mat="copper", name="GREASE PIPE", n=7),
                      M.slab("LOCK PLATE", "zinc", M.rect(-.045, -.016, .045, .016, .004, 1), TOP, LOW - .018, LOW - .012, .001, seg=1), *(p for k in (1, -1) for p in M.bolt((k * .034, 0, LOW - .017), (0, 0, -1), .008, washer=False)))
    s.boxes.append(((.2 - x, .5, HIGH - LOW), ((x + .1) / 2 - .05, 0, (HIGH + LOW) / 2)))
    return s.ready()


MODULES = (Shape("tram_joint", "Bearing between two bodies of a tram", joint, full=True, asks=("reach", "carries")),)
