"""What stands on and beside the house (task 0890a): the mast with radars and lamps, domes, a helideck, lifeboats in their davits."""
import math

import numpy as np

from .. import fit as F, ship_kit as K
from ...vehicles.kit import tube
from ..model import Model, Move
from ..ship_frame import Number, Thing, shifted
from .deck_things import _boat

G = "On the house"


def _mast(v):
    h = v.high
    r = .035 * h + .05
    parts = [tube("MAST", "house", [(s * .11 * h - .08 * h, t * .10 * h, 0), (-.02 * h, t * .035 * h, h * .92)], r, 6 if K.light() else 12) for s, t in ((1, 0), (-1, 1), (-1, -1))]
    parts += [K.slab("MAST SHELF", "house", -.05 * h - a, .22 * h, -.14 * h, .14 * h + b, z, z + .07, .02) for z, a, b in ((.42 * h, .06 * h, .11 * h), (.66 * h, 0, 0))]
    parts += [K.slab("MAST YARD", "house", -.04 * h, .02 * h, -.30 * h, .30 * h, .86 * h, .86 * h + .10, .02)]
    moves = {}
    k = float(np.clip(h / 5.5, .5, 1.6))
    for n, (z, l) in enumerate(((.42 * h, 2.4 * k), (.66 * h, 1.8 * k))):
        got, mv = F.radar((.13 * h, 0, z + .07), l, f"radar_{n + 1}")
        parts += got
        moves.update(mv)
    for s in (-1, 1):
        parts += F.whip((-.02 * h, s * .28 * h, .86 * h + .1), .35 * h) + F.dome((-.02 * h, s * .20 * h, .86 * h + .10), .16 * k, .2 * k)
    parts += F.horn((.10 * h, .1 * h, .42 * h + .1))
    lamps = [F.nav(parts, "masthead", "masthead", (.03 * h, 0, .93 * h), d=.2, h=.25), F.nav(parts, "anchor", "round_white", (-.02 * h, 0, h), d=.18, h=.22)]
    for i, (kind, n) in enumerate((("round_red", "ram.low"), ("round_white", "ram.mid"), ("round_red", "ram.high"))):
        lamps.append(F.nav(parts, n, kind, (-.03 * h, .22 * h, .50 * h + .9 * i), function="ram", d=.16, h=.2))
    parts.append(tube("LAMP POLE", "house", [(-.06 * h, .22 * h, .42 * h), (-.06 * h, .22 * h, .50 * h + 2.1)], .03, 5))
    for s in (-1, 1):
        lamps.append(F.flood(parts, f"flood.mast.{s}", (-.10 * h, s * .1 * h, .40 * h), (-1, 0, -1), .35, .25))
    return Model(parts, lamps=lamps, moves=moves)


MAST = Thing("mast", "Mast with radars", _mast, where="top", likes=.8, ships=(18, 500), weight=4, size=lambda v: (.5 * v.high + .4, .62 * v.high, 1.25 * v.high), mass=lambda v: .05 * v.high ** 2, high=lambda v: .45 * v.high, over=True, gives=("mast",),
             rooms=lambda v: ((-.25 * v.high - .2, .25 * v.high + .2, -.30 * v.high, .30 * v.high, .03, 1.25 * v.high),), fields=(Number("high", "Height", 2, 24, .1, "m", True, G),), auto={"high": lambda f: float(np.clip(min(1.5 + .042 * f["length"], (1.2 if f["bed"] > 3 else 2) * f["bed"] - .9), 2.5, 15))})


def _domes(v):
    r = v.across / 2
    parts = []
    for s in (-1, 1):
        parts += [F.cyl("DOME FOOT", "house", (0, s * 1.5 * r, 0), (0, s * 1.5 * r, .7 * r), .35 * r, 8 if K.light() else 18), *F.dome((0, s * 1.5 * r, .65 * r), r, 2.0 * r)]
    return Model(parts)


DOMES = Thing("domes", "Satellite domes", _domes, where="top", ships=(40, 500), weight=2, size=lambda v: (v.across + .1, 2.6 * v.across, 1.8 * v.across), mass=lambda v: .4, fields=(Number("across", "Breadth", .6, 5, .1, "m", True, G),), auto={"across": lambda f: float(np.clip(min(.012 * f["length"], f["bed"] - .25), .6, 3))})


def _helideck(v):
    """Eight-sided, on a frame of tubes; a safety net round it. It stands forward of the bridge, over everything."""
    r, z, d = v.across / 2, v.lift, _forward(v)
    P = [(r / math.cos(math.pi / 8) * math.cos(a), r / math.cos(math.pi / 8) * math.sin(a)) for a in math.pi / 8 + np.arange(8) * math.pi / 4]
    parts = [K.plate("HELIDECK", "deck", P, z, z + .35), K.plate("HELIDECK EDGE", "house", [(x * 1.004, y * 1.004) for x, y in P], z - .5, z + .02)]
    t = np.linspace(0, 2 * math.pi, 16 if K.light() else 48, endpoint=False)
    parts.append(tube("HELIDECK CIRCLE", "yellow", [(.5 * r * math.cos(a), .5 * r * math.sin(a), z + .355) for a in t], .22, 4, closed=True, flat=.05))
    parts += [K.slab("HELIDECK H", "white", -1.6, 1.6, y - .25, y + .25, z + .34, z + .365, 0) for y in (-1.0, 1.0)] + [K.slab("HELIDECK H", "white", -.25, .25, -1.0, 1.0, z + .34, z + .364, 0)]
    f = .52 * r
    parts += [tube("HELIDECK FRAME", "house", [(x * .5 - d, y, 0), (x, y * 1.3, z - .5)], .16, 5 if K.light() else 9) for x in (-f, f) for y in (-min(f, v.roof / 2 - .5), min(f, v.roof / 2 - .5))]
    parts += [tube("HELIDECK FRAME", "house", [(-f, s * f, z - .6), (f, s * f, z - .6)], .14, 5 if K.light() else 9) for s in (-1, 1)] + [tube("HELIDECK FRAME", "house", [(s * f, -f, z - .6), (s * f, f, z - .6)], .14, 5 if K.light() else 9) for s in (-1, 1)]
    if not K.light():
        Q = [(x * (1 + 1.4 / r), y * (1 + 1.4 / r), z + .30) for x, y in P]
        parts += [tube("HELIDECK NET", "rail", Q, .04, 5, closed=True)] + [tube("HELIDECK NET", "rail", [(a[0] * (1 - q) + b[0] * q, a[1] * (1 - q) + b[1] * q, z), (c[0] * (1 - q) + d[0] * q, c[1] * (1 - q) + d[1] * q, z + .3)], .03, 4) for a, b, c, d in zip(P, P[1:] + P[:1], Q, Q[1:] + Q[:1]) for q in (0, .33, .67)]
    return shifted(Model(parts), (d, 0, 0))


def _forward(v):
    """How far the deck reaches forward of its foot: what stands behind it on the roof stays free of it."""
    return .36 * v.across + 1.6


HELIDECK = Thing("helideck", "Helicopter deck", _helideck, asks=("roof",), where="top", likes=1.0, over=True, ships=(60, 400), weight=.4, size=lambda v: (v.across * .28, v.across + 3, v.lift + .8), mass=lambda v: .12 * v.across ** 2, high=lambda v: v.lift, far="deck",
                 rooms=lambda v: ((_forward(v) - .5 * v.across - 1.5, _forward(v) + .5 * v.across + 1.5, -.5 * v.across - 1.5, .5 * v.across + 1.5, v.lift - .8, v.lift + .4), (-.14 * v.across, _forward(v) + .28 * v.across, -.4 * v.across, .4 * v.across, 0, v.lift - .5)),
                 fields=(Number("across", "Breadth", 12, 32, .1, "m", True, G), Number("lift", "Over the roof", 1.5, 25, .1, "m", True, G)), auto={"across": lambda f: float(np.clip(.8 * f["beam"], 15, 23)), "lift": lambda f: 3.0})


def _davits(v):
    l = v.long
    w, h = .32 * l, .36 * l
    parts = F.turned(_boat(l, node="lifeboat"), t=(0, .15, .75 * h))
    for x in (-.36 * l, .36 * l):
        parts += [tube("DAVIT", "house", F._soft([(x, -.5 * w - .15, .0), (x, -.5 * w - .15, 1.65 * h), (x, .15, 1.75 * h)], .5), .13, 5 if K.light() else 10), tube("DAVIT WIRE", "steel", [(x, .15, 1.72 * h), (x, .15, 1.05 * h)], .025, 4)]
        parts.append(K.slab("DAVIT CRADLE", "house", x - .12, x + .12, -.5 * w - .2, .35 * w, .0, .22 * h, .02))
    parts.append(K.slab("BOAT DECK", "deck", -.5 * l, .5 * l, -.5 * w - .25, .1 * w, -.1, .02, 0))
    return Model(parts, moves={"lifeboat": Move((0, .15, .75 * h), (0, 0, -1), "slide", 0, 30, title="Lifeboat")})


LIFEBOATS = Thing("lifeboats", "Lifeboats at both sides", _davits, where="beside", pair=True, over=True, ships=(45, 400), weight=2, size=lambda v: (v.long, .32 * v.long + .6, .66 * v.long), mass=lambda v: .12 * v.long ** 2, far="orange", fields=(Number("long", "Length", 4.5, 13, .1, "m", True, G),),
                  auto={"long": lambda f: float(np.clip(min(.05 * f["length"], .8 * f["bed"] + 2), 5, 8.5))})
MODULES = (MAST, DOMES, HELIDECK, LIFEBOATS)
