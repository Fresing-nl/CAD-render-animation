"""The hold of an inland ship (task 0890d): one long box between bow and house, a high coaming round it with the gangways outside, light covers that a small gantry lifts and stacks. Open, one looks
into it and cargo stands on its floor; half open, the covers taken off lie stacked on the others. For liquids a low trunk deck with its pipes instead."""
import math

import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part
from ..cabin import ccw
from ..hull import arrays
from ..model import Model
from ..ship_frame import Deck, Field, Number, Option
from ..ship_goods import trunk

E = np.array
G = "Deck"
WAY = .55                                                                # the gangway beside the coaming
RISE, NEST = .34, .27                                                    # a cover's camber; how much higher the next one of a stack lies


def _k(v) -> float:
    return float(np.clip(v.beam / 11.4, .62, 1.3))


def _box(v) -> tuple:
    """(from, to, half its breadth) of the coaming."""
    return -v.bed / 2 + .35, v.bed / 2 - .35, v.wide / 2 - max(.42, WAY * min(1.0, _k(v)))


def _open(v):
    """(from, to) of what is open."""
    a, b, _w = _box(v)
    if v.cover == "off":
        return a, b
    return (a, a + round(.45 * _count(v)) * (b - a) / _count(v)) if v.cover == "half" else None


def _count(v) -> int:
    a, b, _w = _box(v)
    return max(3, round((b - a) / 5.8))


def _floor(v) -> float:
    return -(v.depth - .55 * _k(v))


def _across(name, mat, P, a, b):
    """An outline [(y, z)] seen along the ship, from x = a to b."""
    from ..hull import m3
    V, T = arrays(m3.CrossSection([ccw(E(P))]).extrude(b - a))
    return part(name, mat, np.stack([V[:, 2] + a, V[:, 0], V[:, 1]], 1), T, 25)


def _seen(v) -> float:
    """The floor one sees: never under the water outside, for a sea in the scene runs on through an open ship. (An empty one floats high: there it is the real floor's depth, nearly.)"""
    return max(_floor(v), .12 - (v.depth - v.draught))


def _cover(v, x0, x1, z, up) -> list:
    """One cover, its skirts over the coaming, cambered, with its ribs across and the eyes the gantry takes it by."""
    w = _box(v)[2] + .10
    y = E([-1, -.62, -.25, .25, .62, 1]) * w
    t = E([0, .55, .92, .92, .55, 0]) * RISE
    P = [(a, z + .10 + b) for a, b in zip(y, t)]
    low = [(w - .03, z - .14), (w - .03, z + .02), *[(a * .985, z + .05 + b) for a, b in list(zip(y, t))[::-1]], (-w + .03, z + .02), (-w + .03, z - .14)]
    out = [(-w, z - .14), *[(a, b) for a, b in P], (w, z - .14), *low]

    got = [_across("HATCH COVER", "alu" if v.metal == "bare" else "upper", out, x0, x1)]
    if not K.light():
        n = max(2, round((x1 - x0) / (.62 if v.close else 1.2)))
        for x in np.linspace(x0 + .05, x1 - .05, n + 1):
            r = [(a, b - .02) for a, b in P] + [(a, b + .055) for a, b in P[::-1]]
            got.append(_across("COVER RIB", "alu" if v.metal == "bare" else "upper", r, x - .035, x + .035))
        got += [PL.rbox("COVER EYE", "steel", (.10, .03, .14), (x, s * .62 * w, z + .10 + .55 * RISE + .10), .01, 0) for x in (x0 + .5, x1 - .5) for s in (-1, 1)]
    del up
    return got


def _gantry(v, x, high) -> list:
    """The frame on wheels that lifts the covers: it rolls on the coaming's edge. ``high`` = what it must clear over the coaming."""
    w, z = _box(v)[2] + .02, v.high
    top = z + high
    out = []
    for s in (-1, 1):
        y = s * w
        out += [PL.rbox("GANTRY BEAM", "yellow", (3.4, .22, .26), (x, y, z + .30), .03, 1), PL.rbox("GANTRY BEAM", "yellow", (2.6, .16, .20), (x, y, top - .10), .03, 1)]
        out += [PL.tube("GANTRY LEG", "yellow", [(x + a * 1.35, y, z + .35), (x + a * 1.15, y, top - .1)], .075, 5 if K.light() else 10) for a in (-1, 1)]
        if not K.light():
            out += [PL.cyl("GANTRY WHEEL", "steel", (x + a * 1.4, y - .06, z + .16), (x + a * 1.4, y + .06, z + .16), .15, 16) for a in (-1, 1)] + [PL.tube("GANTRY STAY", "yellow", [(x - 1.3, y, z + .5), (x + 1.15, y, top - .25)], .035, 7)]
    out += [PL.rbox("GANTRY BEAM", "yellow", (.20, 2 * w, .28), (x + a * 1.15, 0, top), .03, 1) for a in (-1, 1)]
    if not K.light():
        out += [PL.rbox("GANTRY MOTOR", "gear", (.55, .4, .42), (x, w - .45, top + .15), .05, 1), PL.tube("GANTRY SHAFT", "steel", [(x, -w + .1, top + .18), (x, w - .6, top + .18)], .03, 7)]
        out += [PL.tube("GANTRY WIRE", "steel", [(x + a * 1.1, s * .62 * w, top - .1), (x + a * 1.1, s * .62 * w, top - .1 - min(.5, high - .7))], .012, 4) for a in (-1, 1) for s in (-1, 1)]
        out += F.ladder((x - 1.62, w + .02, z + .25), (x - 1.30, w + .02, top + .1))
    return out


def _coaming(v, parts, many):
    from ..hull import m3
    a, b, w = _box(v)
    h, t = v.high, .10
    hole = _open(v)
    if hole is None and K.light():
        parts.append(K.slab("COAMING", "upper", a, b, -w, w, 0, h, 0))
        return
    M = m3.CrossSection([[(a, -w), (b, -w), (b, w), (a, w)]]) - m3.CrossSection([[(a + t, -w + t), (b - t, -w + t), (b - t, w - t), (a + t, w - t)]])
    V, T = arrays(M.extrude(h))
    parts.append(part("COAMING", "upper", V, T, 30))
    L = m3.CrossSection([[(a - .10, -w - .10), (b + .10, -w - .10), (b + .10, w + .10), (a - .10, w + .10)]]) - m3.CrossSection([[(a + .14, -w + .14), (b - .14, -w + .14), (b - .14, w - .14), (a + .14, w - .14)]])
    for z0, z1 in ((h - .06, h),):                                         # its broad edge: a rail for the gantry, a step for a foot
        V, T = arrays(L.extrude(z1 - z0).translate([0, 0, z0]))
        parts.append(part("COAMING EDGE", "upper", V, T, 30))
    if not K.light():
        n = max(4, round((b - a) / 1.45))
        X = np.linspace(a + .2, b - .2, n)
        many.append(("rib", {"high": round(h - .1, 1), "tone": "house"}, [(x, s * w, 0, s * math.pi / 2) for x in X for s in (-1, 1)]))
        many.append(("rib", {"high": round(h - .1, 1), "tone": "house"}, [(x, y, 0, g) for y in np.linspace(-w + .5, w - .5, max(3, int(w))) for x, g in ((a, math.pi), (b, 0.0))]))
        z = h * .74                                                       # what a hand holds on the way along
        parts += [PL.tube("HAND RAIL", "steel", [(a + .2, s * (w + .16), z), (b - .2, s * (w + .16), z)], .02, 6) for s in (-1, 1)]
        for q in (.18, .5, .82):                                          # a pipe along the way, valves, a fire hose box, a lamp now and then
            x = a + q * (b - a)
            parts += S.cabinet((x, w + .02, .35), (.55, .20, .62), 90, "red") + S.cabinet((x, -w - .02, .35), (.55, .20, .62), -90, "red" if q == .5 else "upper")
        parts += [PL.tube("DECK PIPE", "upper", [(a + .4, s * (w + .10), .20), (b - .4, s * (w + .10), .20)], .045, 6) for s in (-1, 1)]


def _inside(v, x0, x1, parts):
    """What one sees in the open hold: steel worn bare, frames in its sides, the ladder, the floor."""
    a, b, w = _box(v)
    z = _seen(v)
    lo = (x0 + .1, -w + .1, z)
    y1 = w - .10
    parts += [PL.slab("HOLD FLOOR", "rusty", lo[0], x1 - .02, -y1, y1, z - .05, z, 0)]
    parts += [PL.slab("HOLD WALL", "rusty", lo[0], x1 - .02, *sorted((s * y1, s * (y1 - .03))), z, .02, 0) for s in (-1, 1)]
    parts += [PL.slab("HOLD WALL", "rusty", x, x + .03, -y1, y1, z, .02, 0) for x in (a + .10, b - .13)]
    if not K.light():
        parts += [PL.slab("HOLD SEAM", "gear", x - .02, x + .02, *sorted((s * (y1 - .03), s * (y1 - .045))), z, 0, 0) for x in np.arange(a + 6, x1 - 1, 6.0) for s in (-1, 1)]
        parts += F.ladder((a + .22, .7 * y1, z), (a + .22, .7 * y1, v.high - .05))


def _hold(v):
    parts, many = [], []
    a, b, w = _box(v)
    _coaming(v, parts, many)
    n, o = _count(v), _open(v)
    X = np.linspace(a - .06, b + .06, n + 1)
    first = 0 if o is None else n if v.cover == "off" else round(.45 * n)
    shut = list(range(first, n))
    for i in shut:
        parts += _cover(v, X[i] + (0 if i % 2 else -.10), X[i + 1] + (0 if i % 2 else .10), v.high + .04 + (0 if i % 2 else .12), 0)
    if o is not None:
        _inside(v, *o, parts)
        if v.cover == "half":                                             # what was taken off lies on the next ones, three on each other
            for q in range(first):
                i, up = first + q // 3, q % 3 + 1
                parts += _cover(v, X[i], X[i + 1], v.high + .20 + NEST * up, 0)
            parts += _gantry(v, _stand(v), _tall(v) - v.high)
    y = E([-1, -.62, -.25, .25, .62, 1]) * w                              # plates that shut the bow and stern ends under the camber
    for x in ([a + .02] if o is None else []) + ([b - .08] if v.cover != "off" else []):
        parts.append(_across("COAMING END", "upper", [(-w, v.high - .1), (w, v.high - .1), *[(p, v.high + .12 + r) for p, r in list(zip(y, E([0, .55, .92, .92, .55, 0]) * RISE))[::-1]]], x, x + .06))
    if v.cover == "shut":
        parts += _gantry(v, _stand(v), _tall(v) - v.high)
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _tall(v) -> float:
    return v.high + (2.15 if v.cover == "half" else 1.75)


def _stand(v) -> float:
    """Where the gantry stands."""
    a, b, _w = _box(v)
    p = (b - a) / _count(v)
    return a + p * (round(.45 * _count(v)) + .5) if v.cover == "half" else a + 1.7


def _rooms(v):
    a, b, w = _box(v)
    h, o = v.high, _open(v)
    top = h + .20 + RISE + (3 * NEST + .15 if v.cover == "half" else .12)
    edge = w + .24
    out = [(a - .12, b + .12, s * w - .12 - (.12 if s < 0 else 0), s * w + .12 + (.12 if s > 0 else 0), 0, h) for s in (-1, 1)] + [(a - .12, a + .14, -w, w, 0, h), (b - .14, b + .12, -w, w, 0, h)]
    if v.cover != "off":
        x = _stand(v)
        out += [((o[1] if o else a) - .2, b + .2, -edge, edge, 0, top), (x - 1.75, x + 1.75, -edge, edge, h, _tall(v) + .5)]
    return tuple(out)


def _place(v):
    o = _open(v)
    if o is None:
        return None
    return o[0] + .35, o[1] - .35, _box(v)[2] - .105, _floor(v)


def _holes(v):
    o = _open(v)
    if o is None:
        return ()
    a, b, w = _box(v)
    return ((o[0] + .08, min(o[1], b - .08), -w + .08, w - .08, _floor(v) - .06, .5),)


HOLD = Deck("river_hold", "Hold with sliding covers", _hold, normal=1.6, fine=1.3, weight=.0, asks=("bed", "wide", "beam", "depth", "draught"), least=9, whole=True, ships=(30, 140), size=lambda v: (v.bed, 2 * _box(v)[2] + .5, max(r[5] for r in _rooms(v))), rooms=_rooms, floor=_place,
            holes=_holes, mass=lambda v: .10 * v.bed * v.wide, far="upper", fields=(
                Field("cover", "Covers", (Option("shut", "Shut"), Option("half", "Half of them stacked", .5), Option("off", "Taken off", .6)), True, G),
                Number("high", "Height of the coaming", .5, 3.2, .05, "m", True, G), Field("metal", "Covers' metal", (Option("bare", "Light metal, bare"), Option("paint", "Painted like the house", .5)), True, G)),
            auto={"high": lambda f: .118 * f["beam"]})


# ------------------------------------------------------------------------------------------------- for liquids
END_INSET = .4    # how far each end of the trunk comes in at its top, metres


def _trunk(v) -> tuple:
    a, b, w = _box(v)
    return a, b, w


def _tanker(v):
    """A tank deck: the raised trunk with its hatches, pipes along the middle, the cross pipes where the hoses go on, a walkway over all of it, vents, valves with their wheels."""
    a, b, w = _trunk(v)
    k, h = _k(v), v.high
    parts, many = [], []
    parts += [K.side("TRUNK DECK", "deck", [(a, 0), (b, 0), (b - END_INSET, h), (a + END_INSET, h)], -w, w)]
    n = max(3, round((b - a) / 11))
    X = np.linspace(a, b, n + 1)
    xm = (a + b) / 2
    if K.light():
        parts += [K.slab("CARGO PIPES", "gear", a + 1, b - 1, -.6, .6, h + .3, h + .6, 0), K.slab("MANIFOLD", "gear", xm - 1, xm + 1, -w - .3, w + .3, h + .4, h + .8, 0)]
        return Model(parts)
    m = max(8, round((b - a) / 1.5))
    many.append(("rib", {"high": round(max(.5, h - .05), 1), "tone": "house"}, [(x, s * w, 0, s * math.pi / 2) for x in np.linspace(a + .6, b - .6, m) for s in (-1, 1)]))
    pipes = [y * .36 for y in range(-int(v.lines) // 2 + 1, int(v.lines) // 2 + 1)]
    for j, y in enumerate(pipes):
        y -= .18
        r = .105 if j % 2 else .13
        parts.append(PL.tube("CARGO PIPE", "silver", [(a + 1.2, y, h + .42), (b - 1.2, y, h + .42)], r, 12))
        parts += [PL.cyl("PIPE FLANGE", "steel", (x - .03, y, h + .42), (x + .03, y, h + .42), r + .07, 12) for x in np.arange(a + 3.1 + .4 * (j % 3), b - 2, 6.0)]
    for x in np.arange(a + 2, b - 1, 3.0):
        parts += [PL.rbox("PIPE STAND", "gear", (.10, .36 * len(pipes) + .3, .08), (x, 0, h + .24), .01, 0)] + [PL.rbox("PIPE STAND", "gear", (.10, .08, .22), (x, s * .16 * len(pipes), h + .11), .01, 0) for s in (-1, 1)]
    for j, x in enumerate(np.linspace(xm - .5 * len(pipes) * .8, xm + .5 * len(pipes) * .8, len(pipes))):       # the cross pipes: a valve and a blind flange at each end
        parts.append(PL.tube("CARGO PIPE", "silver", [(x, -w + .25, h + .78), (x, w - .25, h + .78)], .12, 12))
        parts.append(PL.cyl("PIPE RISER", "silver", (x, pipes[j] - .18, h + .42), (x, pipes[j] - .18, h + .78), .11, 12))
        for s in (-1, 1):
            parts += [PL.cyl("PIPE FLANGE", "steel", (x, s * (w - .27), h + .78), (x, s * (w - .19), h + .78), .21, 14), PL.rbox("VALVE", "red", (.26, .24, .30), (x, s * (w - .85), h + .80), .05, 1), PL.cyl("VALVE STEM", "steel", (x, s * (w - .85), h + .9), (x, s * (w - .85), h + 1.25), .025, 6),
                      PL.tube("VALVE WHEEL", "red", [(x + .17 * math.cos(q), s * (w - .85) + .17 * math.sin(q), h + 1.25) for q in np.linspace(0, 2 * math.pi, 12, endpoint=False)], .016, 5, closed=True)]
    parts += [PL.slab("DRIP TRAY", "gear", xm - .45 * len(pipes) - .4, xm + .45 * len(pipes) + .4, *sorted((s * (w - .05), s * (w - 1.2))), h + .22, h + .42, .02) for s in (-1, 1)]
    for i in range(n):                                                    # each tank: a hatch, a sight glass, a vent with its hood, a cleaning port
        x = (X[i] + X[i + 1]) / 2
        if abs(x - xm) < 1.5:
            x += 2.6
        for s in (-1, 1):
            y = s * .60 * w
            parts += [PL.cyl("TANK HATCH", "gear", (x, y, h), (x, y, h + .62), .46, 22), PL.cyl("TANK HATCH LID", "upper", (x, y, h + .62), (x, y, h + .72), .54, 22, bevel=.04), PL.rbox("TANK HATCH ARM", "steel", (.9, .08, .06), (x + .2, y, h + .76), .01, 0)]
            parts += [PL.cyl("TANK VENT", "upper", (x - 1.7, y, h), (x - 1.7, y, h + 1.9), .07, 10), PL.cyl("TANK VENT HOOD", "red", (x - 1.7, y, h + 1.86), (x - 1.7, y, h + 2.12), .16, 14, r2=.10), PL.cyl("CLEANING PORT", "steel", (x + 1.8, y * 1.2, h), (x + 1.8, y * 1.2, h + .16), .22, 14)]
    y = .18 * len(pipes) + .55                                            # the walkway beside the pipes, its rail
    parts += [PL.slab("WALKWAY", "steel", a + .6, b - .6, y, y + .75, h + .10, h + .15, 0)]
    many += K.guard([(a + .6, y + .78, h + .12), (xm - .5 * len(pipes) - 1, y + .78, h + .12)]) + K.guard([(xm + .5 * len(pipes) + 1, y + .78, h + .12), (b - .6, y + .78, h + .12)])
    for s in (-1, 1):                                                     # a small hose crane on each side at the cross pipes
        x = xm + .5 * len(pipes) + 1.6
        if s > 0:
            parts += [PL.cyl("HOSE CRANE", "crane", (x, s * (w - 1.0), h), (x, s * (w - 1.0), h + 2.9 * k), .11, 14), PL.tube("HOSE CRANE", "crane", [(x, s * (w - 1.0), h + 2.85 * k), (x + 3.2 * k, s * (w - 1.3), h + 3.15 * k)], .08, 10), PL.tube("HOSE CRANE STAY", "steel", [(x, s * (w - 1.0), h + 1.4 * k), (x + 1.6 * k, s * (w - 1.15), h + 2.95 * k)], .05, 8),
                      PL.tube("HOSE CRANE WIRE", "steel", [(x + 3.1 * k, s * (w - 1.3), h + 3.1 * k), (x + 3.1 * k, s * (w - 1.3), h + 1.6)], .012, 4)]
            parts += [PL.tube("HOSE", "rubber", [(x + 3.1 * k + (i - 9) * .28, s * (w - 1.3), h + .16 + .02 * (i % 2)) for i in range(18)], .10, 8)]
    for q in (.12, .88):
        x = a + q * (b - a)
        parts += S.cabinet((x, w - .3, h), (.6, .3, .9), 90, "red") + S.cabinet((x, -w + .3, h), (.6, .3, .9), -90, "red")
    parts += [PL.tube("DECK PIPE", "red", [(a + .4, -w + .15, h + .18), (b - .4, -w + .15, h + .18)], .05, 6)]
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _liquid(v):
    a, b, w = _trunk(v)
    return trunk(v.inside, b - a, .84 * v.wide, _floor(v) + .25, v.high - .2, (a + b) / 2,
                 shoulder=0., end_slope=END_INSET / v.high, across=2 * w, side_slope=0.)


TANKS = Deck("river_tanks", "Tank deck of an inland tanker", _tanker, cargo=_liquid, normal=1.6, fine=1.2, weight=.0, asks=("bed", "wide", "beam", "depth"), least=12, whole=True, ships=(38, 140), size=lambda v: (v.bed, 2 * _box(v)[2] + .3, v.high + 3.3 * _k(v)),
             rooms=lambda v: ((_box(v)[0], _box(v)[1], -_box(v)[2] - .15, _box(v)[2] + .15, 0, v.high + 1.3), ((_box(v)[0] + _box(v)[1]) / 2 - 3, (_box(v)[0] + _box(v)[1]) / 2 + 9, -_box(v)[2], _box(v)[2], 0, v.high + 3.3 * _k(v))), floor=lambda v: None, mass=lambda v: .09 * v.bed * v.wide, far="deck",
             fields=(Number("lines", "Pipes beside each other", 2, 8, 1, "", True, G), Number("high", "Height of the trunk", .3, 1.6, .05, "m", True, G), Field("inside", "In the tanks", (Option("oil", "Oil"), Option("petrol", "Petrol", .5), Option("empty", "Nothing", .3)), True, G)), auto={"lines": lambda f: 3 + round(f["beam"] / 5), "high": lambda f: .062 * f["beam"]})
MODULES = (HOLD, TANKS)
