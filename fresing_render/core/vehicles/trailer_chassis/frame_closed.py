"""Frames that a closed body needs (task 0884e): a thin, low one for high volume, one with a well for steel coils, one whose lower deck lies between the
wheels. x = 0 the king pin, z = 0 the road."""
from __future__ import annotations

import numpy as np

from ..spec import Field, Option
from ..trailer_frame import Axle, Chassis, Deck, Front, Lay
from ._kit import FRONT, Bench, bearers, plate
from .axles import _TYRE
from .frames import _BIG, _SMALL, _ladder, _rail, lay_ladder


# --------------------------------------------------------------------------------------------- high volume
def thin(v):
    s = Bench(v)
    a, b = -v.ahead, v.rear
    _ladder(s, v, a, b)
    return s.ready([(a, b, v.wide / 2, v.floor - .14, v.floor), (1.75, b - .1, .62, max(.55, v.floor - .42), v.floor - .03)])


# --------------------------------------------------------------------------------------------- a well for steel coils
WELL = {"short": 6.30, "usual": 7.23, "long": 8.59}                    # metres (Krone Coil Liner)
DEEP, HALF, TOP = .30, .30, .56                                        # how deep; half its width at the bottom and at the top


def _well(q) -> tuple:
    """(from, to) behind the king pin: over the front of the axles, as the makers have it."""
    long = WELL[q.own("frame", q.F)["well"]]
    rear = q.whole - q.ahead
    a = max(3.05, min(3.6, rear - long - 1.0))
    return round(a, 4), round(min(a + long, rear - .60), 4)


def trough(q) -> tuple:
    if q.own("frame", q.F)["lids"] == "on":
        return ()
    a, b = _well(q)
    return round(a + q.ahead, 4), round(b + q.ahead, 4), DEEP


def coil(v):
    s = Bench(v)
    a, b, z, p, w = -v.ahead, v.rear, v.floor, v.pin + .014, v.wide / 2
    long = WELL[v.well]
    c = max(3.05, min(3.6, b - long - 1.0))
    e = min(c + long, b - .60)
    t = z - .030
    rail, h = _rail(v)
    s.girder([(a + .04, t), (b - .04, t)], [(a + .04, p), (1.75, p), (2.70, t - .46), (b - 1.3, t - .46), (b - .04, t - .26)], .64, .15)
    bearers(s, a + .5 if a > -.5 else 2.25, c - .12, t - .012, 2.40, .55, .085)
    bearers(s, e + .12, b - .2, t - .012, 2.40, .55, .085)
    n = max(2, round((e - c) / (.55 if s.near else 1.65)))
    for d in np.linspace(c, e, n + 1):                                # beside the well the bearers end on its edge
        s.box("CROSS BEARER", s.frame, (d - .025, d + .025), (TOP + .02, 1.20), (t - .097, t - .012), .003, both=True)
    for d0, d1 in ((a + .04, c), (e, b - .04)):
        s.box("FLOOR", "wood", (d0, d1), (-w + .05, w - .05), (t, z), .002, 0)
    s.box("FLOOR", "wood", (c, e), (TOP + .03, w - .05), (t, z), .002, 0, both=True)
    s.box("WELL EDGE", "steel", (c - .03, e + .03), (TOP - .005, TOP + .035), (t - .06, z + .004), .003, both=True)
    s.box("WELL BOTTOM", "steel", (c, e), (-HALF, HALF), (z - DEEP - .020, z - DEEP), .002)
    for k in (1, -1):                                                  # its sloping sides: the coil lies between them
        s.add(plate("WELL SIDE", "steel", [(k * HALF, z - DEEP - .020), (k * TOP, t - .02), (k * TOP, z - .01), (k * (HALF - .01), z - DEEP)], FRONT, s.x(e), s.x(c)))
    for d in (c - .012, e):
        s.box("WELL END", "steel", (d, d + .012), (-TOP, TOP), (z - DEEP - .02, z - .002), .002)
    if s.near:
        for d in np.arange(c + .30, e - .1, .45):
            s.box("WELL POCKET", "dark", (d - .035, d + .035), (TOP + .034, TOP + .10), (z, z + .0012), 0, 0, both=True)
    if v.lids == "on":
        m = max(1, round((e - c) / (.30 if s.near else 1.2)))
        for k in range(m):
            d0, d1 = c + (e - c) * k / m, c + (e - c) * (k + 1) / m
            s.box("WELL LID", "alu", (d0 + .004, d1 - .004), (-TOP + .008, TOP - .008), (z - .032, z - .002), .003, 0)
            if s.near:
                s.box("LID GRIP", "dark", ((d0 + d1) / 2 - .05, (d0 + d1) / 2 + .05), (TOP - .10, TOP - .06), (z - .002, z - .001), 0, 0, both=True)
    s.box("SIDE RAIL", rail, (a + .04, b - .04), (w - .055, w), (z + .012 - h, z + .012), .012, both=True)
    s.box("END RAIL", rail, (a + .005, a + .06), (-w + .056, w - .056), (z - h * .7, z + .011), .010)
    return s.ready([(a, b, w, z - .16, z), (1.75, b - .1, .62, z - .5, z - .03)])


# --------------------------------------------------------------------------------------------- a lower deck between the wheels
SLAB, HOUSE = .17, .84                                                 # metres: how thick the low floor is; half its width between the wheels (inside 1.61)


def lay_sunk(q):
    rear = q.whole - q.ahead
    return Lay((Deck(q.front_d, q.neck, q.neck_z, "neck"), Deck(q.neck, rear, q.floor, "bed")), rear, q.group(rear), ())


def sunk(v):
    """It has no beams: a flat hollow floor, narrow between the wheels; the walls of the body carry."""
    s = Bench(v)
    a, r, z, w, t = v.neck, v.rear, v.floor, v.wide / 2, v.tyre_r + .10
    lo = z - SLAB
    first, last = v.axles[0] - t, v.axles[-1] + t
    for d0, d1, y in ((a, first, w - .035), (first, last, HOUSE), (last, r - .01, w - .035)):
        s.box("LOW FLOOR", s.frame, (d0, d1), (-y, y), (lo, z - .012), .006)
        s.box("FLOOR", "wood", (d0, d1), (-y + .03, y - .03), (z - .012, z), 0, 0)
        for q in np.arange(d0 + .25, d1 - .1, .5) if s.near else ():
            s.box("FLOOR RIB", s.frame, (q - .03, q + .03), (-y + .05, y - .05), (lo - .022, lo + .004), .003)
    s.box("LAMP CARRIER", s.frame, (r - .10, r + .010), (.38, .52), (lo - .04, z - .02), .006, both=True)
    return s.ready([(a, r, w, lo, z)])


def sunk_neck(v):
    s = Bench(v)
    n, t, p, w = v.neck, v.neck_z - .010, v.pin + .015, v.wide / 2
    s.girder([(-v.ahead + .04, t), (n, t)], [(-v.ahead + .04, p), (n - .5, p), (n, p - .10)], .55)
    s.side_plate("NECK", s.frame, [(n - .7, t), (n + .10, t), (n + .10, v.floor - .02), (n - .02, v.floor - SLAB), (n - .06, .62), (n - .7, p + .005)], (.52, .58), bevel=.004)
    bearers(s, -v.ahead + .4, n - .2, t - .008, v.wide - .12)
    s.box("NECK DECK", "wood", (-v.ahead + .02, n), (-w + .04, w - .04), (t - .004, v.neck_z), 0, 0)
    s.box("NECK WALL", s.frame, (n - .02, n + .006), (-w + .04, w - .04), (v.floor - SLAB + .02, v.neck_z - .02), .004)
    return s.ready([(-v.ahead, n, w, v.neck_z - .12, v.neck_z), (n - .1, n, w, v.floor - SLAB, v.neck_z)])


def stub(v):
    """A short arm and an air bag in the wheel house, the wheel on it; the king pin steers it by a rod."""
    s = Bench(v)
    z, y = v.tyre_r - .012, HOUSE + .02
    s.tube("AXLE", "castiron", [(0, y, z), (0, v.track - .1, z)], .06, 10, both=True)
    if s.near:
        s.side_plate("SWING ARM", s.frame, [(-.46, z + .02), (-.40, z + .10), (0, z + .08), (.12, z), (0, z - .07), (-.42, z - .06)], (y - .02, y + .03), bevel=.004)
        s.tube("STEER ROD", "steel", [(-.40, y + .10, z + .02), (.02, y + .12, z + .02)], .016, 6, both=True)
    return s.ready()


_THIN = ("445/45R19.5", *_SMALL)
MODULES = (
    Chassis("ladder_low", "Level bed, thin and low", thin, weight=2, asks=("ahead", "rear", "floor", "wide", "pin", "edge", "axles", "front_lines", "tyre_r", "paint"), lay=lay_ladder, numbers={"length": (8.0, 13.7, .01, 13.6), "floor": (1.02, 1.20, .01, 1.06)}, lines=(1, 4), over=.12,
            over_pin=.07, tyres=_THIN, gives=("floor", "level"), usual={"stand": "square", "coupling_z": .99, "body": "curtain", "tyre": "445/45R19.5"}, close=False),
    Chassis("coil", "Level bed with a well for steel coils", coil, weight=1, asks=("ahead", "rear", "floor", "wide", "pin", "edge", "paint"), lay=lay_ladder, trough=trough,
            fields=(Field("well", "Length of the well", (Option("usual", "7.23 m", 3), Option("long", "8.59 m", 1), Option("short", "6.30 m", 1))), Field("lids", "Lids on the well", (Option("on", "On", 2), Option("off", "Off", 1)))),
            numbers={"length": (10.0, 13.7, .01, 13.6), "floor": (1.15, 1.50, .01, 1.30)}, lines=(2, 4), over=.19, tyres=_BIG, gives=("floor", "level", "well"), girder=.64,
            usual={"stand": "square", "body": "curtain", "under": ()}, close=False),
    Chassis("sunk", "Lower deck between the wheels", sunk, weight=.6, asks=("neck", "rear", "floor", "wide", "axles", "tyre_r", "paint"), lay=lay_sunk, numbers={"length": (9.0, 14.0, .01, 13.7), "floor": (.28, .45, .01, .30)}, fronts=("sunk",),
            axle=("stub",), tyres=("385/65R22.5", "385/55R22.5"), lines=(1, 3), over=.05, legs=lambda q: q.neck_z - .10, girder=HOUSE, under=lambda q: .13, out=.09, marks=lambda q, d: (q.neck_z - .06, 0.0) if d < q.neck else (.80, 0.0),
            nose=lambda q: {"head_z": q.neck_z + .10, "lamp_z": q.neck_z + .06, "lamp_y": 1.10}, gives=("floor", "sunk", "spine"),
            usual={"body": "box_low", "ahead": 1.35, "guards": "none", "lamps": "small", "steering": "led", "steered": 2, "overhang": 2.6, "legs_at": 1.75, "left": (), "right": (), "under": ()}, close=False),
    Front("sunk", "A short neck, the lower deck close behind it", sunk_neck, weight=.4, asks=("ahead", "neck", "neck_z", "floor", "pin", "wide", "paint"), length=(2.10, 3.20, .01, 2.30), deck=(1.20, 1.45, 1.29), clear=lambda q: q.neck - .10, legs_to=.30, close=False),
    Axle("stub", "Short arms beside a low deck", stub, weight=.3, asks=(*_TYRE, "track", "paint"), track=lambda t, w: (round(w / 2 - t.w / 2 - .03, 4), 0.0), guards=False, close=False),
)
