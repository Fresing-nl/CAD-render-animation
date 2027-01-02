"""The mast on a work ship's bridge (task 0890e1): slim enough that a crane's boom lies beside it – a white tower with a platform, radars, yards, domes."""
import math

import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K, steel_house as S
from ..model import Model
from ..ship_frame import Number, Thing

E = np.array


def _mast(v):
    h = v.high
    parts, lamps, moves = [], [], {}
    w, u = 1.15, .55
    legs = .42 * h
    foot = [(-1.0, -w), (1.0, -w), (1.0, w), (-1.0, w)]
    if K.light():
        parts += [O.beam("MAST", "upper", (0, 0, 0), (0, 0, legs), 1.8, 1.8, 1.1, 1.1), PL.cyl("MAST", "upper", (0, 0, legs), (0, 0, h), .22, 6), *F.dome((-1.0, 0, legs), .8, 1.6)]
    else:
        parts += [O.beam("MAST LEG", "upper", (x, y, 0), (.45 * x, .45 * y, legs), .42, .42, .34, .34) for x, y in foot]          # an open tower one walks through
        parts += [PL.slab("MAST HEAD", "upper", -.75, .75, -.80, .80, legs - 1.5, legs, .08, seg=2), PL.slab("MAST PLATFORM", "upper", -1.6, 1.9, -1.9, 1.9, legs, legs + .10, .02)]
        parts += O.railing([(1.85, -1.85, legs + .1), (1.85, 1.85, legs + .1), (-1.55, 1.85, legs + .1), (-1.55, -1.85, legs + .1), (1.85, -1.85, legs + .1)], 1.05, 1.2)
        parts += O.lattice("MAST", "upper", (0, 0, legs), (0, 0, .90 * h), (u * 1.9, u * 1.9), (.55, .55), max(4, int(.5 * h / .9)), .055, up=(1, 0, 0))
        parts += O.cage_ladder((-.62, 0, legs + .2), (-.42, 0, .86 * h), (-1, 0, 0))
        for z, y in ((.62 * h, 1.7), (.78 * h, 1.25)):                  # yards with whips, sensors
            parts += [PL.tube("MAST YARD", "upper", [(0, -y, z), (0, y, z)], .06, 8)] + [PL.tube("MAST YARD", "upper", [(0, s * y * .9, z), (0, s * .2, z - .6)], .035, 6) for s in (-1, 1)]
            parts += [q for s in (-1, 1) for q in F.whip((0, s * y, z), 1.5, .016)] + [PL.cyl("SENSOR", "white", (0, s * y * .6, z), (0, s * y * .6, z + .28), .09, 10) for s in (-1, 1)]
        ring = np.linspace(0, 2 * math.pi, 13)
        parts += [PL.tube("MAST CROWN", "upper", [(.75 * math.cos(q), .75 * math.sin(q), .90 * h + g) for q in ring[:-1]], .04, 6, closed=True) for g in (0, .7)] + [PL.tube("MAST CROWN", "upper", [(.75 * math.cos(q), .75 * math.sin(q), .90 * h), (.75 * math.cos(q), .75 * math.sin(q), .90 * h + .7)], .03, 4) for q in ring[:-1:2]] + [PL.tube("MAST CROWN", "upper", [(0, 0, .90 * h), (.75 * math.cos(q), .75 * math.sin(q), .90 * h)], .03, 4) for q in ring[:-1:3]]
        for x, y, r in ((-1.0, 1.35, .42), (-1.0, -1.35, .42)):
            parts += F.dome((x, y, legs + .1), r, 2.0 * r)
        parts += F.horn((1.7, .4, legs + .55))
    for i, (z, x, L) in enumerate(((legs + .5, 1.35, 3.4), (.56 * h + .4, .95, 2.4))):
        n = f"radar_{i + 1}"
        got, mv = F.radar((x, 0, z), L, n)
        if K.light():
            # One bracket reaches from the pole to the scanner even when the small feet go.
            parts += [PL.slab(f"RADAR BED {i + 1}", "upper", 0, x + .10, -.12, .12, z + .14, z + .345, 0)]
            parts += [q for q in got if q.name == "RADAR SCANNER"]
        else:
            parts += got + [PL.slab("RADAR BED", "upper", x - .75 if i else x - .5, x + .30, -.30, .30, z - .12, z, .02), PL.tube("RADAR POST", "upper", [(x, 0, z - .5), (x, 0, z)], .12, 8)]
        moves.update(mv)
    lamps += [F.nav(parts, "masthead", "masthead", (.55, 0, .84 * h), d=.24, h=.3), F.nav(parts, "anchor", "round_white", (0, 0, h + .15), d=.2, h=.25)]
    parts.append(PL.tube("LAMP POLE", "upper", [(0, 0, .88 * h), (0, 0, h)], .05, 6))
    for kind, n, z in (("round_red", "ram.low", .0), ("round_white", "ram.mid", .9), ("round_red", "ram.high", 1.8)):
        lamps.append(F.nav(parts, n, kind, (-.25, 1.25, .78 * h + .3 + z), function="ram", d=.18, h=.22))
    parts.append(PL.tube("LAMP POLE", "upper", [(-.4, 1.25, .78 * h), (-.4, 1.25, .78 * h + 2.4)], .035, 5))
    return O.lean(Model(S._joined(parts), lamps=lamps, moves=moves))


MODULE = Thing("work_mast", "Slim mast with radars", _mast, version=2, limits=(12000, 1800, 400), normal=1.8, where="top", likes=.5, ships=(40, 260), weight=0, size=lambda v: (4.0, 3.9, v.high + 1.3), mass=lambda v: 4, high=lambda v: .45 * v.high, over=True, gives=("mast",),
               rooms=lambda v: ((-1.75, 1.95, -1.95, 1.95, .02, v.high + 1.6), (-.3, 3.1, -1.75, 1.75, .42 * v.high + .2, .56 * v.high + 1.6)), fields=(Number("high", "Height", 5, 18, .1, "m", True, "On the house"),), auto={"high": lambda f: float(np.clip(.085 * f["length"], 6, 13))})
