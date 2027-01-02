"""Things on the cab (task 0883a, plain; 0883f makes them). Each stands on a mount of the cab: its own 0 is the mount's middle, z up from the
roof (or from the middle of a mount that looks forward or sideways); ``area`` = what it takes there, across and along."""
from __future__ import annotations

import numpy as np

from ..chassis._kit import Bench
from ..chassis import _steel as steel
from . import _mounts as fix
from ..kit import rbox, revolve
from ..parts import tagged
from ..truck_frame import Number, Thing
from ...lamps import Lamp


def beacons(v, y=.82):
    b = Bench(v)
    n = 20 if v.near else 8
    parts = [revolve("BEACON", "black", [(0, 0), (.075, 0), (.075, .035), (0, .035)][::-1], n, "z").moved(t=(0, y, 0)),
             tagged(revolve("BEACON", "lens_amber", [(0, .15), (.05, .145), (.066, .12), (.07, .035)], n, "z").moved(t=(0, y, 0)), "beacon.L", "lens" if v.near else "face")]
    if v.near:
        parts.append(tagged(revolve("BEACON", "white_lamp", [(0, .11), (.022, .11), (.022, .04)], 10, "z").moved(t=(0, y, 0)), "beacon.L", "source"))
    for side in (-y, y):
        fix.shoe(b, side, .032)
    parts = [p.moved(t=(0, 0, .027)) for p in parts]
    b.pair(parts, [Lamp("beacon.L", "beacon", (0.0, y, .117), (1.0, 0.0, 0.0), .14, .12)])
    return b.done()


def bar(v):
    """A bar with work lamps over the screen."""
    b, n = Bench(v), v.lamps or 4
    x = fix.crossbar(b)
    for k, y in enumerate(np.linspace(-.57, .57, int(n))):
        y = float(y)
        fix.saddle(b, x, y, .21)
        b.block("WORK LAMP", "black", (.085, .15, .12), (x, y, .21), .018)
        b.lamp("WORK LAMP", f"bar_{k + 1}", "work", (.015, .126, .096), (x+.045, y, .21), (1, 0, 0), .004, "lens_white")
        if v.close:
            b.block("LAMP BEZEL", "chrome", (.012, .145, .114), (x+.042, y, .21), .005)
            b.block("LENS SEAL", "rubber", (.010, .136, .106), (x+.045, y, .21), .004)
            for u in (-.04, 0., .04):
                for w in (-.022, .022):
                    cup = revolve("LAMP CELL", "reflector", [(.019, .054), (.018, .054), (.011, .051)], 12, "x")
                    b.add(cup.moved(t=(x, y+u, .21+w)))
            for dy in np.linspace(-.055, .055, 9):
                b.block("COOLING FIN", "black", (.015, .005, .092), (x-.048, y+dy, .21), .002, 1)
    return b.done()


def horns(v):
    b = Bench(v)
    prof = [(0, -.21), (.016, -.21), (.018, .02), (.030, .134), (.062, .21), (.055, .21), (.020, .114), (.0, .110)]
    for y in (-.52, .52):
        b.add(revolve("AIR HORN", "chrome", prof, 24 if v.near else 8, "x").moved(t=(0, y, .093)))
        if v.near:
            b.add(revolve("HORN THROAT", "dark", [(.053, .207), (.019, .138), (0, .138)], 20, "x").moved(t=(0, y, .093)))
        for x in (-.105, .094):
            fix.shoe(b, y, .081, x=x, pipe=True, powered=x < 0)
            if v.close:
                r = .018 if x < 0 else .027
                b.rail("HORN BAND", "steel", [(x-.01, y, .093), (x+.01, y, .093)], r+.003, 16)
    return b.done()


def spoiler(v):
    """A shell on stays. Short roofs have a notch round the hatch."""
    from ..cab_parts._draw import loft, sheet
    b, h, d, w = Bench(v), v.height or .55, v.deep, v.half
    end = min(d, v._got.get("aft", d))
    rows = []
    for y in (-w, -.48, -.40, .40, .48, w):
        front = d if abs(y) > .40 else end
        back = min(-d, front-.04)
        t = np.linspace(0, 1, v.pick(10, 5, 2))
        line = np.column_stack((front+(back-front)*t, .06+(h-.071)*np.sin(t*1.57)))
        rows.append([(x, y, z) for x, z in sheet(line, .009)])
    b.add(loft("ROOF DEFLECTOR", "body", rows, angle=35))
    for y in (-.68, .68):
        for k in (-1, 1):
            fix.shoe(b, y, .05, powered=False, x=k*d*.49)
            b.rail("DEFLECTOR STAY", "steel", [(k*d*.49, y, .044),
                                               (k*d*.85, y, .06+(h-.071)*np.sin((1-k*.85)*.785))], .014)
    b.boxes = [((1.6*d, 2*w, h*.8), (-.2*d, 0, h*.4))]
    return b.done()


def bull(v):
    b = Bench(v)
    lift = v._got.get("lift_bar", 0.)
    for z in (-.05+lift, .30):
        b.rail("BULL BAR", "stainless", [(.10, -.95, z), (.16, -.6, z), (.16, .6, z), (.10, .95, z)], .032, 12)
    b.pair([rbox("BULL BAR STAY", "stainless", (.14, .03, .40-lift), (.07, .45, .12+lift/2), .008, 1)])
    for y in (-.45, .45):
        fix.plate(b, y, round(-.032+lift, 3), .16)
        b.rail("BULL BAR BRACE", "stainless", [(.055, y, -.032+lift), (.16, y, .30)], .016)
    return b.done()


def boards(v):
    b = Bench(v)
    parts = [rbox("MARKER BOARD", "plate_white", (.02, .42, .42), (.03, .82, 0), .004, 1)]
    for k in (-.14, 0.0, .14):
        parts.append(rbox("MARKER STRIPE", "lens_red", (.004, .42, .07), (.042, .82, k), 0, 0))
    b.pair(parts)
    for y in (-.82, .82):
        for z in (-.123, .123):
            fix.plate(b, y, z, .024)
    return b.done()


def ladder(v):
    b = Bench(v)
    low, high = v._got.get("seats", (-.43, .43))
    for i, x in enumerate((-.14, .14)):
        for j, z in enumerate((low, high)):
            y = v._got.get("skin", (0.,)*4)[2*i+j]
            b.rail("LADDER STANDOFF", "alu", [(x, y-.009, z), (x, .115, z)], .017)
            if v.close:
                b.block("LADDER PAD", "rubber", (.075, .016, .10), (x, y, z), .005, 1)
                b.block("LADDER CLEAT", "alu", (.07, .010, .095), (x, y+.011, z), .004, 1)
                b.add(steel.bolts("LADDER BOLT", "steel", [(x, y+.016, z+d) for d in (-.032, .032)], (0, 1, 0), .014, .008))
        b.rail("LADDER", "alu", [(x, .115, low-.06), (x, .115, high+.06)], .013, 8)
    for z in np.linspace(low, high, 1+round((high-low)/.225)):
        b.rail("LADDER", "alu", [(-.14, .115, float(z)), (.14, .115, float(z))], .010, 6)
    return b.done()


MODULES = (
    Thing("beacons", "Beacons", beacons, version=2, weight=2, where="roof", mount="roof_rear", gives=("beacon",), high=lambda v: .177, area=lambda v: ((-.90, -.74, -.08, .08), (.74, .90, -.08, .08))),
    Thing("light_bar", "Light bar", bar, version=2, weight=2, where="roof", mount="roof_front", fields=(Number("lamps", "Lamps", 2, 6, 1, ""),), high=lambda v: .27, area=lambda v: ((-.755, .755, -.08, .08),)),
    Thing("horns", "Air horns", horns, version=2, weight=1, where="roof", mount="roof_rear", high=lambda v: .155, area=lambda v: ((-.59, -.45, -.22, .22), (.45, .59, -.22, .22))),
    Thing("spoiler", "Roof deflector", spoiler, version=2, weight=2, where="roof", mount="roof_rear", asks=("half", "deep"), grow="height", likes=.55,
          fields=(Number("height", "Height", .20, 1.10, .05),), high=lambda v: v.height or .55, area=lambda v: ((-v.half, v.half, -v.deep, v.deep),)),
    Thing("bull_bar", "Bull bar", bull, version=2, weight=1, where="front", mount="bumper", room=lambda v: .20, area=lambda v: ((-1.0, 1.0, -.15, .30),)),
    Thing("boards_front", "Marker boards", boards, version=2, weight=0, where="front", mount="grille", gives=("marks",), area=lambda v: ((-1.05, -.60, -.22, .22), (.60, 1.05, -.22, .22)), room=lambda v: .06),
    Thing("ladder", "Ladder behind the door", ladder, version=2, weight=1, where="door", mount="door", area=lambda v: ((-.18, .18, -.55, .55),)),
)
