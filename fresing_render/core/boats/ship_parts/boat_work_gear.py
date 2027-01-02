"""What a work boat carries on her deck, made of ``boat_kit``'s pieces (task 0892b): a folding crane on its cradle or at work, a row of crates, a small
container, propellers on open shafts. For any boat of 12 to 45 m."""
import math

import numpy as np

from .. import boat_kit as K, fit as F
from ..boat_kit import box, by, cyl, light
from ..model import Model
from ..ship_frame import Drive, Field, Load, Number, Option, Thing
from ...vehicles import kit
from ...vehicles.kit import tube
from .cranes import X, _stand

BOATS = (12, 45)
E = np.array


# --------------------------------------------------------------------------------------------- the crane
def _crane_at(v):
    """The crane in its own place, seen from amidships: to port its boom lies on the inner side, to starboard the same mirrored."""
    s = v.side or 1
    boom, jib, out = K.Crane.WORK if v.rest == "work" else K.Crane.REST
    return K.Crane((0, 0, 0), v.big, v.turn * s if v.rest == "work" else 0.0, boom, jib, out, fold=-s, detailed=v.level == "full"), s


def _turned(m: Model) -> Model:
    """Half a turn about its foot: the frame tries it this way first."""
    from dataclasses import replace
    R = np.diag([-1.0, -1.0, 1.0])
    flip = lambda a: (-a[0], -a[1], a[2])                                                            # noqa: E731
    return Model([p.moved(R, (0, 0, 0), node=p.node) for p in m.parts], moves={n: replace(q, at=flip(q.at), axis=flip(q.axis)) for n, q in m.moves.items()})


def _crane(v):
    c, s = _crane_at(v)
    parts, moves = c.build()
    parts = parts + c.cradle()
    if not light():                                                                                  # what keeps a load on deck off its foot
        bar = lambda q: tube("CRANE GUARD", "signal", F._soft([(-1.10 * v.big + u, s * (w - .87), h) for u, w, h in q], .08), .038, by(14, 9, 5))       # noqa: E731
        parts += [bar(((0, 0, 0), (0, 0, .62), (.80, 0, .62), (.80, 0, 0))), bar(((0, 0, .62), (0, .60, .62), (0, .60, 0))), bar(((.40, 0, 0), (.40, 0, .62)))]
    return _turned(Model(K.dressed(K.seen(parts)), moves=moves))


def _crane_rooms(v):
    c, s = _crane_at(v)
    k = v.big
    q = c.points(*c.pose[:2])
    tip = q["elbow"] + q["R2"] @ E([c.L2 + c.pose[2], 0])
    a = math.radians(c.pose[3])
    rest = c.points(*c.REST[:2])["elbow"][0]
    out = [(-max(1.2 * k, .78 * k + .3), max(.75 * k, rest + .3 * k), -1.15 * k, .72 * k, 0, max(1.45 * k, 1.42))]                                     # its foot, the levers beside it, the guard
    line = [E([-.35, 1.3]) * k, q["A"], q["A"] + (q["elbow"] - q["A"]) * .5, q["elbow"], (q["elbow"] + tip) / 2, tip]
    for p, r in zip(line, line[1:]):
        b = E([(u * math.cos(a), u * math.sin(a), z) for u, z in (p, r)])
        lo, hi = b.min(0) - .42 * k, b.max(0) + .42 * k
        out.append((lo[0], hi[0], lo[1], hi[1], max(0.0, lo[2]), hi[2]))
    if v.rest == "work":                                                                            # the hook, and the deck under it: nobody stands there
        x, y = tip[0] * math.cos(a), tip[0] * math.sin(a)
        out.append((x - .5, x + .5, y - .5, y + .5, .5, tip[1]))
    if s < 0:                                                                                       # (its box above is the port one's)
        out[0] = (*out[0][:2], -out[0][3], -out[0][2], *out[0][4:])
    return tuple((float(-x1), float(-x0), float(-y1), float(-y0), float(z0), float(z1)) for x0, x1, y0, y1, z0, z1 in out)


def _crane_far(v):
    return [box("CRANE", "crane", (.4 * v.big, .35 * v.big, 2.6 * v.big), (-.45 * v.big, 0, 1.3 * v.big), 0)]


# --------------------------------------------------------------------------------------------- crates in a row before the house
def _crates(v):
    """[(from y, length, colour, lid)]: from both sides towards the middle, as many as leave a way through."""
    out, y = [], -(v.wide / 2 - .89)
    for l, m, lid in ((1.2, "crate", "crate_blue"), (1.2, "crate_tan", "black"), (1.0, "crate", "crate")):
        if y + l < .30:
            out.append((y, l, m, lid))
        y += l + .07
    y = v.wide / 2 - .89
    for l, m, lid in ((1.2, "crate_blue", "crate_blue"), (1.2, "crate", "red")):
        if y - l > .30:
            out.append((y - l, l, m, lid))
        y -= l + .07
    return out


def _crate_row(v):
    parts = []
    for y, l, m, lid in _crates(v):
        if v.level == "full" and y < 0 and y+l > -.90:
            l = -.90-y
            if l < .12:
                continue
        parts += K.crate((0, y + l / 2, 0), .95, l, .74, m, lid)
    if v.near:
        w, z = v.wide / 2 - 4.64, .775                                                               # (its breadth as first drawn: 9.28 m)
        Y = lambda q: q + math.copysign(w, q) if abs(q) >= 2 else q + w * q / 2                      # noqa: E731
        parts += K.strap([(.49, -Y(3.95), .30), (.495, -Y(3.75), .36), (.495, -Y(2.2), .40), (.495, -.55, .36), (.49, -.20, .10)])
        parts += [tube("BOAT HOOK", "alu", [(.1, -Y(3.6), z + .03), (-.15, -.75, z + .04)], .016, 8), tube("BOAT HOOK", "orange", [(-.2, -Y(3.4), z + .02), (.15, -.9, z + .03)], .014, 8), box("TOOL BOX", "red", (.24, .46, .22), (-.08, Y(1.45), z + .11), .02),
                  tube("TOOL BOX", "black", [(-.08, Y(1.45) - .1, z + .22), (-.08, Y(1.45) - .1, z + .26), (-.08, Y(1.45) + .1, z + .26), (-.08, Y(1.45) + .1, z + .22)], .010, 6)]
        parts += [cyl("DRUM", "crate_blue", (.1, Y(2.55), z), (.1, Y(2.55), z + .34), .13, bevel=.03), cyl("DRUM", "white", (-.18, Y(2.75), z), (-.18, Y(2.75), z + .30), .10, bevel=.02)]
        parts += K.coil((0, -Y(2.9), z - .01), .24, 4, .030, "rope_new", 11)
    return Model(K.dressed(K.seen(parts)))


# --------------------------------------------------------------------------------------------- a small container on its feet
def _across(v):
    return int(v.count) if v.wide >= 2.64 * v.count and v.bed >= 3.0 else 1 if v.wide >= 2.46 and v.bed >= 3.0 else 0


def _container(v):
    parts, n = [], _across(v)
    for i in range(n):
        y = (i - (n - 1) / 2) * 2.64
        parts += K.blocky(F.container((0, y, .05), turn=180, mat=("box", "orange")[i % 2]), "CONTAINER CASTING", "CONTAINER POST")
        if not light():
            parts += [box("CONTAINER FOOT", "steel", (.18, .18, .05), (u * 1.40, y + w * 1.13, .025), .004) for u in (-1, 1) for w in (-1, 1)]
    return Model(K.dressed(K.seen(parts)))


# --------------------------------------------------------------------------------------------- what drives her
def _shafts(v):
    """A propeller on a long open shaft held by brackets under each hull, its rudder behind it."""
    parts, moves = [], {}
    for x, y, z, r, _top in v.spots:
        s, n, k = (1 if y >= 0 else -1), "p" if y > 0 else "s" if y < 0 else "m", r / .47
        with kit.at_level("close" if K.close() else "light"):
            got, mv = F.propeller((x, y, z), r, 4, "prop_" + n, hand=s)
        parts += got
        moves.update(mv)
        parts += F.shaft((x + .13 * k, y, z + .01 * k), (x + 5.08 * k, y, z + .63 * k), .05 * k, ((.10, ((0, .16 * k, .62 * k), (0, -.16 * k, .62 * k))), (.55, ((0, .14 * k, .20 * k), (0, -.14 * k, .20 * k)))))
        got, mv = F.rudder((x - .80 * k, y, z + .55 * k), 1.12 * k, .72 * k, .11 * k, "rudder_" + n)
        parts += got
        moves.update(mv)
    return Model(K.dressed(K.seen(parts)), moves=moves)


def _shaft_rooms(v):
    return tuple((x - 1.4 * r / .47, x + 5.2 * r / .47, y - 1.1 * r, y + 1.1 * r, z - 1.12 * r, max(z + .75 * r / .47, top + .2)) for x, y, z, r, top in v.spots)


MODULES = (
    Thing("work_crane", "Folding deck crane with a winch", _crane, full=True, where="crane", asks=("side",), most=2, ships=BOATS, weight=0, likes=.876, over=True, size=lambda v: (1.9, 1.52, 3.3 * v.big), rooms=_crane_rooms, far="crane",
          distant=_crane_far, limits=(30000, 8800, 1050), mass=lambda v: 1.35 * v.big ** 2.5, high=lambda v: 1.5 * v.big,
          fields=(_stand("port"), X, Number("big", "Size", .7, 1.5, .02, "", True, "Cranes"), Field("rest", "It is", (Option("folded", "Folded on its cradle"), Option("work", "At work", 0)), True, "Cranes"),
                  Number("turn", "At work: turned from the bow outwards", -90, 150, 1, "°", True, "Cranes")), auto={"big": lambda f: 1.0, "turn": lambda f: 62.0}),
    Thing("crate_row", "Row of crates before the house", _crate_row, full=True, where="edge", ships=BOATS, weight=0, likes=0, size=lambda v: (1.02, v.wide - .9, 1.15), far="box", limits=(9000, 3400, 170),
          mass=lambda v: .09 * len(_crates(v)), spots=lambda v, room: ((room[0] + .52, 0.0, (1, 1)),), fields=(Number("wide", "Breadth", 4, 14, .01, "m", True, "On deck"),), auto={"wide": lambda f: f["wide"]}),
    Load("work_container", "Small container on its feet", _container, ships=BOATS, weight=0, once=True, asks=("bed", "wide"), fields=(Number("count", "How many", 1, 3, 1, "", True, "Load"),), auto={"count": lambda f: 1},
         size=lambda v: (2.99 if _across(v) else 0.0, 2.64 * _across(v) - .2, 2.66), mass=lambda v: 2.4 * _across(v), limits=(9000, 2600, 60)),
    Drive("open_shafts", "Propellers on open shafts, rudders behind them", _shafts, ships=BOATS, weight=0, asks=("spots",), what="prop", count=lambda v: 2, rooms=_shaft_rooms, mass=lambda v: .35 * len(v.spots), high=lambda v: .01,
          limits=(16000, 2600, 340)),
)
