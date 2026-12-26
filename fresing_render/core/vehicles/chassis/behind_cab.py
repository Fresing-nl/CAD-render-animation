"""What stands behind the cab (task 0883a, plain). x = 0 its front (the cab's back wall, or the thing before it), z = 0 the frame."""
from __future__ import annotations

import numpy as np

from ..kit import SIDE, plate, rbox, rounded, tube
from ..truck_frame import Thing
from ._kit import Bench


def deflectors(v):
    """Upright panels behind the cab's corners: they lead the air past the gap to the trailer."""
    b, x1, h = Bench(v), -min(.45, v.gap * .4 if v.gap else .3), v.cab_roof - v.frame_z - .35
    o = rounded([(-.02, .05), (x1 + .10, .05), (x1, h), (-.02, h)], [.01, .06, .08, .01], 5 if v.near else 1)
    y = v.cab_width / 2 - .02
    b.pair([plate("SIDE FAIRING", "body", o, SIDE, y - .028, y, .010), rbox("FAIRING STAY", "chassis", (min(.10, -x1), .04, .05), (max(-.05, x1 / 2), y - .04, h / 2), .008, 1)])
    b.boxes = [((-x1, .04, h), (x1 / 2, s * y, h / 2)) for s in (1, -1)]
    return b.done()


def stack(v):
    b, top = Bench(v), v.cab_roof - v.frame_z
    b.rail("EXHAUST", "steel", [(-.16, -.86, .03), (-.16, -.86, top - .16), (-.18, -.86, top - .08), (-.26, -.86, top - .06)], .06, 14)
    b.rail("EXHAUST SHIELD", "chrome", [(-.16, -.86, .10), (-.16, -.86, top - .30)], .105, 20)
    b.block("SILENCER", "steel", (.28, .30, .7), (-.17, -.86, .45), .05)
    return b.done()


def intake(v):
    b, top = Bench(v), v.cab_roof - v.frame_z
    b.block("AIR INTAKE", "black", (.20, .30, top * .72), (-.13, .88, top * .40), .04, 2)
    b.block("AIR INTAKE HOOD", "black", (.24, .40, .32), (-.14, .88, top * .80), .05, 2)
    return b.done()


def rack(v):
    b, h = Bench(v), 1.35
    b.pair([tube("RACK POST", "alu", [(-.20, 1.05, .08), (-.20, 1.05, h)], .03, 8 if v.near else 4)])
    for z in (.25, .8, h):
        b.rail("RACK BAR", "alu", [(-.20, -1.05, z), (-.20, 1.05, z)], .025, 8)
    for y in np.linspace(-.8, .8, 5):
        b.rail("LASHING CHAIN", "galv", [(-.25, float(y), .8), (-.27, float(y) + .05, .30)], .022, 6)
    return b.done()


def spare(v):
    from ..truck_kit import truck_wheel
    from ..wheels import tyre
    b, r = Bench(v), v.tyre_r
    up = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
    for p in [tyre(r, v.tyre_w, v.rim_r + .016, 28 if v.near else 8, False, truck=True), *truck_wheel("steel", v.rim_r, v.tyre_w, v.near)[:2]]:
        b.add(p.moved(up, (-.05 - v.tyre_w / 2, -.45, r + .03)))
    b.block("SPARE WHEEL STAY", "chassis", (.05, .3, .5), (-.03, -.45, r), .01, 1)
    return b.done()


MODULES = (
    Thing("deflectors", "Air deflectors", deflectors, weight=5, where="behind", asks=("gap", "cab_roof", "cab_width", "frame_z"), high=lambda v: v.cab_roof - v.frame_z - .35),
    Thing("stack", "Upright exhaust", stack, weight=2, where="behind", asks=("cab_roof", "frame_z"), room=lambda v: .32, high=lambda v: v.cab_roof - v.frame_z, mass=.12),
    Thing("intake", "Raised air intake", intake, weight=2, where="behind", asks=("cab_roof", "frame_z"), room=lambda v: .28),
    Thing("rack", "Rack for chains and straps", rack, weight=1, where="behind", room=lambda v: .40, high=lambda v: 1.4, mass=.12),
    Thing("spare_up", "Spare wheel, upright", spare, weight=1, where="behind", asks=("tyre_r", "tyre_w", "rim_r"), room=lambda v: v.tyre_w + .08, high=lambda v: 2 * v.tyre_r + .05, mass=.10),
)
