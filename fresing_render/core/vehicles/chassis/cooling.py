"""A cooling unit that hangs on the frame's side, for a refrigerated body behind a cab too high for one over it (task 0883g)."""
from __future__ import annotations

import numpy as np

from ..truck_frame import Thing
from ._kit import Bench, rbox

LONG = .90


def make(v):
    b = Bench(v)
    b.block("COOLER", "plate_white", (LONG, .56, .60), (-LONG / 2, .94, -.40), .05, 2, far=True)
    b.block("COOLER FRAME", "chassis", (LONG - .06, .30, .05), (-LONG / 2, .70, -.08), .006, 1)
    if v.near:
        b.add(rbox("COOLER GRILLE", "black", (LONG - .22, .03, .34), (-LONG / 2, 1.212, -.34), .012, 1))
        for z in np.arange(-.48, -.19, .036 if v.close else .072):
            b.add(rbox("COOLER SLAT", "dark", (LONG - .26, .026, .010), (-LONG / 2, 1.230, float(z)), .004, 1 if v.close else 0))
        b.add(rbox("COOLER CATCH", "black", (.08, .02, .04), (-.16, 1.222, -.60), .006, 1), rbox("COOLER CATCH", "black", (.08, .02, .04), (-LONG + .16, 1.222, -.60), .006, 1))
    return b.done()


MODULE = Thing("cooler", "Cooling unit under the floor", make, weight=0, where="side", room=lambda v: LONG, mass=.45, gives=("cooler",), needs=(("cold", "A cooling unit belongs to a refrigerated body"),))
