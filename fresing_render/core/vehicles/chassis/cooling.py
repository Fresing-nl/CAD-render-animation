"""A cooling unit that hangs on the frame's side, for a refrigerated body behind a cab too high for one over it (task 0883g)."""
from __future__ import annotations

import numpy as np

from ..truck_frame import Thing
from ..bodies._fittings import heads
from ..kit import tube
from ._kit import Bench, rbox

LONG = .90


def make(v):
    b = Bench(v)
    b.block("COOLER", "plate_white", (LONG, .56, .60), (-LONG / 2, .94, -.40), .05, 3 if v.close else 2, far=True)
    b.block("COOLER FRAME", "chassis", (LONG - .06, .30, .05), (-LONG / 2, .70, -.08), .006, 1)
    if v.near:
        b.add(rbox("COOLER GRILLE", "black", (LONG - .22, .03, .34), (-LONG / 2, 1.212, -.34), .012, 1))
        for z in np.arange(-.49, -.19, .030 if v.close else .060):
            b.add(rbox("COOLER SLAT", "black", (LONG - .25, .030, .006), (-LONG / 2, 1.230, float(z)), .002, 0))
        b.add(*(rbox("COOLER CATCH", "black", (.08, .02, .04), (x, 1.222, -.60), .006, 1) for x in (-.16, -LONG + .16)), rbox("COOLER SEAM", "dark", (LONG - .02, .004, .003), (-LONG / 2, 1.2195, -.535), 0, 0))
        b.add(rbox("COOLER PANEL", "gloss", (.12, .008, .055), (-LONG / 2, 1.221, -.60), .004, 1), rbox("COOLER PANEL", "mark_green", (.014, .009, .010), (-LONG / 2 + .045, 1.2215, -.60), .001, 0))
        for x in (-.10, -LONG + .10):                                        # the two hangers it is bolted to the frame with
            b.add(rbox("COOLER FRAME", "chassis", (.09, .26, .012), (x, .56, -.055), .003, 1 if v.close else 0), rbox("COOLER FRAME", "chassis", (.09, .012, .20), (x, .445, -.14), .003, 1 if v.close else 0))
        if v.close:
            b.add(heads("SCREW HEADS", "steel", [(x + q, .452, z) for x in (-.10, -LONG + .10) for q in (-.025, .025) for z in (-.09, -.20)], (0, 1, 0), .011, "bolt"))
            for y, r in ((.62, .018), (.66, .012)):                          # the lagged pipes up into the body
                b.add(tube("COOLER PIPE", "black", [(-.20, y + .10, -.16), (-.20, y + .02, -.08), (-.20, y, .0), (-.20, y, .12)], r, 10, spline=4))
    return b.done()


MODULE = Thing("cooler", "Cooling unit under the floor", make, version=2, weight=0, where="side", room=lambda v: LONG, mass=.45, gives=("cooler",), needs=(("cold", "A cooling unit belongs to a refrigerated body"),))
