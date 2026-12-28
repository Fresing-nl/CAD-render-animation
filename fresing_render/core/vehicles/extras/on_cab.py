"""Things on the cab (task 0883a, plain; 0883f makes them). Each stands on a mount of the cab: its own 0 is the mount's middle, z up from the
roof (or from the middle of a mount that looks forward or sideways); ``area`` = what it takes there, across and along."""
from __future__ import annotations

import numpy as np

from ..chassis._kit import Bench
from ..kit import rbox, revolve
from ..parts import tagged
from ..truck_frame import Number, Thing
from ...lamps import Lamp


def beacons(v):
    b = Bench(v)
    n, y = 20 if v.near else 8, .82
    parts = [revolve("BEACON", "black", [(0, 0), (.075, 0), (.075, .035), (0, .035)][::-1], n, "z").moved(t=(0, y, 0)),
             tagged(revolve("BEACON", "lens_amber", [(0, .15), (.05, .145), (.066, .12), (.07, .035)], n, "z").moved(t=(0, y, 0)), "beacon.L", "lens" if v.near else "face")]
    if v.near:
        parts.append(tagged(revolve("BEACON", "white_lamp", [(0, .11), (.022, .11), (.022, .04)], 10, "z").moved(t=(0, y, 0)), "beacon.L", "source"))
    b.pair(parts, [Lamp("beacon.L", "beacon", (0.0, y, .09), (1.0, 0.0, 0.0), .14, .12)])
    return b.done()


def bar(v):
    """A bar with work lamps over the screen."""
    b, n = Bench(v), v.lamps or 4
    b.rail("LIGHT BAR", "stainless", [(0, -.80, .10), (0, .80, .10)], .03, 12)
    b.pair([rbox("LIGHT BAR FOOT", "stainless", (.05, .05, .12), (0, .74, .05), .008, 1)])
    for k, y in enumerate(np.linspace(-.62, .62, int(n))):
        b.block("WORK LAMP", "black", (.07, .15, .13), (.02, float(y), .19), .02)
        b.lamp("WORK LAMP", f"bar_{k + 1}", "work", (.015, .12, .10), (.06, float(y), .19), (1, 0, 0), .004, "lens_white")
    return b.done()


def horns(v):
    b = Bench(v)
    prof = [(0, -.21), (.016, -.21), (.018, .02), (.030, .134), (.062, .21), (.055, .21), (.0, .126)]
    for y in (-.12, .12):
        b.add(revolve("AIR HORN", "chrome", prof, 20 if v.near else 6, "x").moved(t=(0, y, .075)), rbox("HORN FOOT", "chrome", (.05, .03, .07), (-.05, y, .03), .005, 1))
    return b.done()


def spoiler(v):
    """An air deflector on the roof."""
    from ..kit import SIDE, plate, rounded
    b, h, d, w = Bench(v), v.height or .55, v.deep, v.half
    o = rounded([(-d, 0), (d, 0), (.55 * d, h * .45), (-.60 * d, h), (-d, h)], [.01, .04, .15, .08, .02], 6 if v.near else 1)
    b.add(plate("ROOF DEFLECTOR", "body", o, SIDE, -w, w, .03 if v.near else 0))
    b.boxes = [((1.6 * d, 2 * w, h * .8), (-.2 * d, 0, h * .4))]
    return b.done()


def bull(v):
    b = Bench(v)
    for z in (-.05, .30):
        b.rail("BULL BAR", "stainless", [(.10, -.95, z), (.16, -.6, z), (.16, .6, z), (.10, .95, z)], .032, 12)
    b.pair([rbox("BULL BAR STAY", "stainless", (.14, .03, .40), (.07, .45, .12), .008, 1)])
    return b.done()


def boards(v):
    b = Bench(v)
    parts = [rbox("MARKER BOARD", "plate_white", (.02, .42, .42), (.03, .82, 0), .004, 1)]
    for k in (-.14, 0.0, .14):
        parts.append(rbox("MARKER STRIPE", "lens_red", (.004, .42, .07), (.042, .82, k), 0, 0))
    b.pair(parts)
    return b.done()


def ladder(v):
    b = Bench(v)
    for x in (-.14, .14):
        b.rail("LADDER", "alu", [(x, .010, -.55), (x, .010, .55)], .013, 8)
    for z in np.linspace(-.45, .45, 5):
        b.rail("LADDER", "alu", [(-.14, .010, float(z)), (.14, .010, float(z))], .010, 6)
    return b.done()


MODULES = (
    Thing("beacons", "Beacons", beacons, weight=2, where="roof", mount="roof_rear", gives=("beacon",), high=lambda v: .15, area=lambda v: ((-.90, -.74, -.08, .08), (.74, .90, -.08, .08))),
    Thing("light_bar", "Light bar", bar, weight=2, where="roof", mount="roof_front", fields=(Number("lamps", "Lamps", 2, 6, 1, ""),), high=lambda v: .27, area=lambda v: ((-.80, .80, -.08, .08),)),
    Thing("horns", "Air horns", horns, weight=1, where="roof", mount="roof_rear", high=lambda v: .14, area=lambda v: ((-.22, .22, -.24, .24),)),
    Thing("spoiler", "Roof deflector", spoiler, weight=2, where="roof", mount="roof_rear", asks=("half", "deep"), grow="height", likes=.55,
          fields=(Number("height", "Height", .20, 1.10, .05),), high=lambda v: v.height or .55, area=lambda v: ((-v.half, v.half, -v.deep, v.deep),)),
    Thing("bull_bar", "Bull bar", bull, weight=1, where="front", mount="bumper", room=lambda v: .20, area=lambda v: ((-1.0, 1.0, -.15, .30),)),
    Thing("boards_front", "Marker boards", boards, weight=0, where="front", mount="grille", gives=("marks",), area=lambda v: ((-1.05, -.60, -.22, .22), (.60, 1.05, -.22, .22)), room=lambda v: .06),
    Thing("ladder", "Ladder behind the door", ladder, weight=1, where="door", mount="door", area=lambda v: ((-.16, .16, -.55, .55),)),
)
