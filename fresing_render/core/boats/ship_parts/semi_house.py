"""Where the crew of a half-sunk platform lives (task 0890c): a white block of many floors between the booms, a smaller one on it, the bridge on top, a glazed room that looks aft at the cranes;
in front of it, out over the bow, the helicopter deck on its legs; along the deck's edges the lifeboats in a row.

Pieces: ``steel_house`` (walls with real windows), ``heavy_house._bridge`` (the bridge with its people), ``ship_lifeboat``.
"""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, plain as PL, ship_bridge as SB, ship_kit as K, ship_lifeboat as LB, steel_house as S
from ...vehicles import kit
from ...vehicles.kit import part
from ..cabin import ccw
from ..hull import arrays
from ..model import Model, Move
from ..ship_frame import Field, House, Number, Option, Thing
from . import offshore_crane as O, semi_dress as D
from .heavy_house import BRIDGE, FLOOR, PANES, _bridge

E = np.array
G = "House"
WALK = 1.7                                                             # m of open deck round the upper block


def shape(v):
    """(half length, half breadth, the lower block's top, the upper block (back, front, half breadth), the bridge's deck, the bridge (back, front, half breadth, half its flat front))"""
    l, w, n = v.long / 2, v.wide / 2, int(v.floors)
    up = 2 if n >= 7 else 1
    t0 = (n - 1 - up) * FLOOR
    back, half = -l + (.32 if v.long > 22 else .24) * v.long, w - max(WALK, .14 * v.wide)
    t1 = t0 + up * FLOOR
    front = l - WALK
    return l, w, t0, (back, front, half), t1, (max(back + .6, front - 11.6), front - .6, half - 1.9, .62 * (half - 1.9))


def total(v) -> float:
    return shape(v)[4] + BRIDGE + .81


def _windows(W, v, floors, seed, doors=(), busy=()):
    """``busy`` = [(wall, share of its length, first floor), …]: something hangs or stands before the wall there, no window."""
    big = v.panes == "large"
    for i in range(len(W.P)):
        _o, _u, n, L = W.edge(i)
        for q in range(floors):
            z = q * FLOOR + S.SILL + S.HIGH / 2
            for k, at in ((k, at) for f, k, at in doors if f == i for at in (at,) if k == q):
                W.door(i, at * L, k * FLOOR + .04, .5 if q == 0 else 0)
            shut = [tuple((W.edge(i)[0] + W.edge(i)[1] * at * L)[:2]) for f, k, at in (*doors, *((f, q, at) for f, at, k in busy if q >= k)) if f == i and k == q]
            if n[0] < -.9 and q == 0 and seed == 3:                      # the wall that looks aft: store doors and louvres below
                for at in (.12, .88):
                    W.louvre(i, at * L, .9, 2.3, 1.6)
                continue
            W.row(i, z, seed + 31 * i + 7 * q, shut, (.98, .84) if big else (.66, .80), step=2.7)


def _gallery(x0, x1, y, s, z, d, parts, many, way="x"):
    """An open gallery along a wall, on its brackets, with a rail."""
    a, b = (lambda p, q: (p, y + s * q)) if way == "x" else (lambda p, q: (y + s * q, p)), None       # noqa: E731
    del b
    P = [a(x0, 0), a(x1, 0), a(x1, d), a(x0, d)]
    parts += S.deck_plate(P, z, .10, "deck", "upper")
    q = d - .06
    many += K.guard([(*a(x0 + .05, .1), z), (*a(x0 + .05, q), z), (*a(x1 - .05, q), z), (*a(x1 - .05, .1), z)])
    if K.light():
        return
    for p in np.arange(x0 + .3, x1, 2.9):
        V = E([[*a(p + e, r), h] for e in (-.03, .03) for r, h in ((0, z - .1), (d - .1, z - .1), (d - .1, z - .2), (0, z - .85))])
        T = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)] + [t for i in range(4) for t in ((i, 4 + i, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, (i + 1) % 4))]
        parts.append(F.outward(part("GALLERY BRACKET", "upper", V, E(T), 20)))
    if PL.plain():
        return
    line = lambda name, mat, r, h, t, n: PL.tube(name, mat, [(*a(x0 + .15, r), z - h), (*a(x1 - .15, r), z - h)], t, n, caps=False)      # noqa: E731
    parts += [line("GALLERY PIPE", "steel", d - .28, .275, .07, 8), line("GALLERY PIPE", "red", d - .46, .255, .05, 7)]                  # under it, on the brackets: two pipes and a tray with cables
    parts += [O._beam("CABLE TRAY", (*a(x0 + .15, .42), z - .60), (*a(x1 - .15, .42), z - .60), .05, .24, "body", "steel", (0, 0, 1.0))]
    flat = lambda name, mat, p0, p1, r0, r1, z0, z1: PL.slab(name, mat, *(sorted((p0, p1)) if way == "x" else sorted((y + s * r0, y + s * r1))), *(sorted((y + s * r0, y + s * r1)) if way == "x" else sorted((p0, p1))), z0, z1, 0)      # noqa: E731
    parts.append(flat("GALLERY EDGE", "upper", x0 + .02, x1 - .02, d + .005, d + .035, z - .30, z - .015))
    if x1 - x0 < 14:
        return
    for e in (x0 + .25, x1 - .25 - 3 * 1.45):                          # screens against the wind and the salt at both ends of a long one, inside the rail
        parts.append(flat("WIND SCREEN", "clear", e, e + 3 * 1.45, d - .17, d - .155, z + .16, z + 1.98))
        parts += [flat("WIND SCREEN POST", "upper", e + i * 1.45 - .03, e + i * 1.45 + .03, d - .20, d - .13, z, z + 2.04) for i in range(4)]
        parts += [flat("WIND SCREEN POST", "upper", e, e + 3 * 1.45, d - .19, d - .14, h, h + .05) for h in (z + .13, z + 1.98)]


def _entrance(x, y, parts, many):
    """Where the crew comes in from the deck, on the wall that looks aft: a roof over the door on two stays, a mat, a bench, a rack with boots, coats on hooks."""
    if K.light():
        return
    parts += [PL.slab("CANOPY", "upper", x - 1.75, x + .02, y - 1.9, y + 1.9, 2.50, 2.58, 0), PL.slab("CANOPY EDGE", "upper", x - 1.81, x - 1.75, y - 1.96, y + 1.96, 2.42, 2.66, 0)] + [PL.tube("CANOPY STAY", "upper", [(x - 1.55, y + e * 1.7, 2.56), (x + .02, y + e * 1.7, 3.05)], .03, 6) for e in (-1, 1)]
    if PL.plain():
        return
    parts += [PL.slab("DOOR MAT", "rubber", x - 1.5, x - .12, y - .55, y + .55, 0, .025, 0), PL.slab("BENCH", "box_blue", x - .52, x - .10, y + .85, y + 1.85, .42, .47, .01)] + [PL.slab("BENCH LEG", "steel", x - .50, x - .12, y + q, y + q + .04, 0, .43, 0) for q in (.95, 1.70)]
    parts += [PL.slab("BOOT RACK", "red", x - .42, x - .04, y - 1.85, y - .85, z, z + .03, 0) for z in (.10, .42, .74)] + [PL.slab("BOOT RACK", "red", x - .42, x - .04, y + q, y + q + .03, 0, .90, 0) for q in (-1.88, -.85)]
    parts += [PL.rbox("BOOT", "rubber" if i % 3 else "ochre", (.27, .09, .10), (x - .24, y - 1.74 + .115 * i, z + .08), .02, 1) for z in (.10, .42) for i in range(8) if (i + round(10 * z)) % 7]
    parts += [PL.slab("COAT RAIL", "steel", x - .06, x + .02, y + .85, y + 1.85, 1.66, 1.72, 0)] + [PL.rbox("COAT", m, (.12, .26, .85), (x - .11, y + 1.02 + .30 * i, 1.26), .04, 1) for i, m in enumerate(("hivis", "orange", "hivis"))]


def _stairway(x, y, s, z0, n, parts, many):
    """A stair tower against a wall that looks aft: flights to and fro along y, a landing at every turn. ``x`` = the wall, it stands aft of it."""
    if K.light():
        parts.append(PL.slab("STAIR", "upper", x - 2.6, x, *sorted((y, y + s * 5.4)), z0, z0 + n * FLOOR, 0))
        return
    ya, yb = y + s * 1.1, y + s * 4.3
    for i in range(n):
        z = z0 + i * FLOOR
        a, b, xx = (ya, yb, x - .65) if i % 2 == 0 else (yb, ya, x - 1.75)
        parts += K.stair((xx, a, z), (xx, b, z + FLOOR), .95)
        e = 1 if b > a else -1
        xw = x - (.36 if i == n - 1 else .02)                          # (the last one meets the roof's edge)
        parts += S.deck_plate([(x - 2.35, b), (xw, b), (xw, b + e * 1.15), (x - 2.35, b + e * 1.15)], z + FLOOR, .08, "deck", "upper")
        many += K.guard([(x - .1, b + e * 1.1, z + FLOOR), (x - 2.3, b + e * 1.1, z + FLOOR)]) + K.guard([(x - 2.3, b + e * 1.1, z + FLOOR), (x - 2.3, b + e * .05, z + FLOOR)])
    top = z0 + n * FLOOR + 1.1
    parts += [PL.tube("STAIR POST", "upper", [(x - 2.4, q, z0), (x - 2.4, q, top)], .07, 8) for q in (ya - s * 1.1, ya, yb, yb + s * 1.1)]


def _lookout(x, z, w, parts, many):
    """The room of glass at the back of the upper deck: the crane masters' and the ballast men's view of the deck. Its panes look aft and to both sides."""
    d, h = 4.4, 2.8
    parts += [PL.slab("LOOKOUT", "upper", x - d, x + .02, -w, w, z, z + .30, .02), PL.slab("LOOKOUT ROOF", "upper", x - d - .55, x + .02, -w - .35, w + .35, z + h, z + h + .22, .03)]
    if K.light():
        parts.append(PL.slab("LOOKOUT GLASS", "glass", x - d - .02, x, -w, w, z + .9, z + h, 0))
        return
    sill, lean = .85, .45
    parts += [PL.slab("LOOKOUT", "upper", x - d, x - d + .10, -w, w, z + .28, z + sill, .01)] + [PL.slab("LOOKOUT", "upper", x - d, x + .02, *sorted((s * w, s * (w - .10))), z + .28, z + sill, .01) for s in (-1, 1)]
    n = max(4, round(2 * w / 1.7))
    ys = np.linspace(-w + .05, w - .05, n + 1)
    parts.append(part("LOOKOUT GLASS", "clear", E([(x - d + .05, -w + .05, z + sill), (x - d + .05, w - .05, z + sill), (x - d - lean, w - .05, z + h), (x - d - lean, -w + .05, z + h)]), E([(0, 2, 1), (0, 3, 2)]), 30))
    parts += [PL.tube("LOOKOUT POST", "upper", [(x - d + .05, y, z + sill), (x - d - lean, y, z + h)], .06, 6) for y in ys]
    for s in (-1, 1):
        y = s * (w - .05)
        V = E([(x, y, z + sill), (x - d + .05, y, z + sill), (x - d - lean, y, z + h), (x, y, z + h)])
        parts.append(part("LOOKOUT GLASS", "clear", V, E([(0, 1, 2), (0, 2, 3)]) if s < 0 else E([(0, 2, 1), (0, 3, 2)]), 30))
        parts += [PL.tube("LOOKOUT POST", "upper", [(x - q, y, z + sill), (x - q, y, z + h)], .06, 6) for q in (.05, 1.5, 3.0)]
    inside = []
    for a, b in ((-.80 * w, -.12 * w), (.12 * w, .80 * w)):
        inside += SB.console(.0, a, b, 0.0)
    parts += [p.moved(E([[-1.0, 0, 0], [0, -1.0, 0], [0, 0, 1]]), (x - d + .75, 0, z + .30), node=p.node) for p in inside]
    parts += [PL.slab("LOOKOUT LAMP", "room_lamp", x - 2.4, x - 2.1, y - .5, y + .5, z + h - .06, z + h - .01, 0) for y in (-.55 * w, 0, .55 * w)]
    many += [("person", {"pose": "STANDING", "look": 1}, [(x - d + 1.9, -.45 * w, z + .30, math.pi)]), ("person", {"pose": "PANEL", "look": 0}, [(x - d + 1.75, .40 * w, z + .30, math.pi)])]


def _air(x, y, z, s, parts):
    """A box of the air plant on a roof: louvres, two ducts that bend down through the roof."""
    parts += [PL.rbox("AIR PLANT", "upper", (3.0, 1.5, 1.7), (x, y, z + 1.05), .04, 1), PL.slab("AIR PLANT SKID", "gear", x - 1.4, x + 1.4, y - .7, y + .7, z, z + .2, 0)] + F.louvre((x - .4, y + s * .76, z + 1.1), 1.5, 1.0, 90 * s, 6, "gear")
    parts += [PL.tube("AIR DUCT", "steel", F._soft([E(q) for q in ((x + 1.4, y + d, z + 1.35), (x + 2.6, y + d, z + 1.35), (x + 2.6, y + d, z - .02))], .5), .24, 12) for d in (-.36, .36)]
    parts += [PL.tube("DUCT RING", "gear", [(x + 2.6, y + d, z), (x + 2.6, y + d, z + .10)], .32, 12) for d in (-.36, .36)]


def _exhausts(x, y, z, parts, many):
    """The engines' pipes in their casing, black at the top."""
    a, b, h = 2.4, 3.4, 7.2
    parts += [PL.slab("FUNNEL", "funnel", x - a, x + a, y - b, y + b, z, z + h, .25), PL.slab("FUNNEL BAND", "band", x - a - .03, x + a + .03, y - b - .03, y + b + .03, z + .62 * h, z + .80 * h, .1), PL.slab("FUNNEL TOP", "black", x - a - .05, x + a + .05, y - b - .05, y + b + .05, z + h - .5, z + h + .06, .05)]
    for i, (dx, dy, r) in enumerate(((-1.1, -2.2, .42), (-1.1, -.75, .42), (-1.1, .75, .42), (-1.1, 2.2, .42), (.9, -1.6, .26), (.9, 0, .26), (.9, 1.6, .26))):
        q = [(x + dx, y + dy, z + h - .1), (x + dx, y + dy, z + h + 1.5), (x + dx - .25, y + dy, z + h + 2.05), (x + dx - .8, y + dy, z + h + 2.35)]
        parts += [PL.tube("EXHAUST", "steel" if i < 4 else "black", q, r, 7 if K.light() else 18, caps=False), PL.tube("EXHAUST INSIDE", "dark", [E(q[-1]) + (E(q[-2]) - E(q[-1])) * .5, E(q[-1])], r * .93, 7 if K.light() else 14)]
    if K.light():
        return
    for q in (-1.9, 0, 1.9):
        parts += F.louvre((x - a - .02, y + q, z + .9), 1.5, 2.2, 180, 9, "funnel")
    many += K.guard([(x - a + .1, y - b + .1, z + h + .06), (x - a + .1, y + b - .1, z + h + .06)]) + [("hoop", {}, [(x + .5, y + b, z + 3 * i, math.pi / 2) for i in range(2)]), ("ladder_cage", {}, [(x + .5, y + b, z + 3, math.pi / 2)])]


def _make(v):
    parts, many, moves, lamps = [], [], {}, []
    l, w, t0, (xb, xf, wu), t1, br = shape(v)
    lamps.append(S.rooms_lit(parts, (0, 0, 4)))
    n0, n1 = round(t0 / FLOOR), round((t1 - t0) / FLOOR)
    # the lower block, the corners at the bow cut off
    c = .10 * v.wide
    P = [(-l, -w), (l - .6 * c, -w), (l, -w + c), (l, w - c), (l - .6 * c, w), (-l, w)]
    W = S.Walls(P, 0, t0 - .22)
    aft = next(i for i in range(6) if W.edge(i)[2][0] < -.9)
    sides = [i for i in range(6) if abs(W.edge(i)[2][1]) > .9]
    o, u, _n, La = W.edge(aft)
    at = lambda y: float((y - o[1]) / (u[1] * La))                       # noqa: E731
    ys, wide = -.36 * w, 5.4                                           # the stair tower on the aft wall: a door on every landing; two pipes and a trunk beside it
    land = lambda i: ys + (4.3 + .62 if i % 2 == 0 else 1.1 - .62)      # noqa: E731
    yt = max(.16 * w, ys + wide + .5)
    doors = [(aft, 0, at(-.52 * w)), *((aft, i + 1, at(land(i))) for i in range(n0 - 1)), *((aft, q, at(s * .52 * w)) for q in range(2, n0, 2) for s in (-1, 1)), *((i, q, .5) for i in sides for q in range(0, n0, 2))]
    _windows(W, v, n0, 3, doors, [*((aft, at(q), 1) for q in np.arange(ys + .4, ys + wide, 1.3)), (aft, at(yt + .3), 1), (aft, at(yt + 1.5), 1)])
    parts += W.parts()
    many += W.many
    parts += S.dress(W, n0, FLOOR, 4, thin=True)
    parts += S.deck_plate(S.offset(P, .35), t0, .30)
    Q = ccw(P)
    R = [tuple(q) for q in S.offset(Q, .22)]                           # the roof's rail, open where the stair arrives
    k = next(i for i in range(len(R)) if max(R[i][0], R[(i + 1) % len(R)][0]) < -l)
    R, yg = R[k + 1:] + R[:k + 1], land(n0 - 1)
    e = 1 if R[-1][1] > R[0][1] else -1
    many += K.guard([(-l - .22, yg - e * .62, t0), *((*q, t0) for q in R), (-l - .22, yg + e * .62, t0)])
    # the upper block
    U = S.Walls([(xb, -wu), (xf, -wu), (xf, wu), (xb, wu)], t0, t1 - .22)
    aftu = next(i for i in range(4) if U.edge(i)[2][0] < -.9)
    _windows(U, v, 0, 5)
    for i in range(4):
        for q in range(n1):
            L = U.edge(i)[3]
            shut = [tuple((U.edge(i)[0] + U.edge(i)[1] * .5 * L)[:2])] if i == aftu and q == n1 - 1 else []
            z = t0 + q * FLOOR + S.SILL + S.HIGH / 2
            if i == aftu and q == n1 - 1:                              # (the glazed room stands here)
                continue
            U.row(i, z, 50 + 31 * i + 7 * q, shut, (.98, .84) if v.panes == "large" else (.66, .80), step=2.7)
    for i in (q for q in range(4) if abs(U.edge(q)[2][1]) > .9):
        U.door(i, .22 * U.edge(i)[3], t0 + .04)
    parts += U.parts()
    many += U.many
    parts += S.dress(U, n1, FLOOR, 9)
    top = [(xb - .3, -wu - .3), (xf + 1.0, -wu - .3), (xf + 1.0, wu + .3), (xb - .3, wu + .3)]
    parts += S.deck_plate(top, t1 + .06, .34)
    many += K.guard([(xb - .2, -wu - .2, t1 + .06), (xf + .9, -wu - .2, t1 + .06), (xf + .9, wu + .2, t1 + .06), (xb - .2, wu + .2, t1 + .06), (xb - .2, -wu - .2, t1 + .06)])
    _bridge(v, parts, many, lamps, moves, at=(*br, t1 + .06))
    for q in parts:                                                    # lamps that light it by day too: one looks in from the deck and the helicopter
        q.mat = "room_lamp" if q.name == "CEILING LAMP" else q.mat
    zl = t1 - FLOOR
    _lookout(xb, zl, .62 * wu, parts, many)
    if n1 > 1 and not K.light():                                      # it stands on legs over the lower roof
        parts += [PL.tube("LOOKOUT LEG", "upper", [(xb - 4.0, y, t0), (xb - 4.0, y, zl + .05)], .16, 12) for y in np.linspace(-.55 * wu, .55 * wu, 4)]
    # galleries and stairs
    for q in range(2, n0, 2):
        _gallery(-w + .3, -.42 * w, -l, -1, q * FLOOR, 1.5, parts, many, "y")
        _gallery(.42 * w, w - .3, -l, -1, q * FLOOR, 1.5, parts, many, "y")
        for s in (-1, 1):
            _gallery(-l + 1.0, l - .6 * c - 1.0, s * w, s, q * FLOOR, 1.25, parts, many)
    _stairway(-l, ys, 1, 0, n0, parts, many)
    _entrance(-l, -.52 * w, parts, many)
    if not K.light():                                                  # what hangs beside the windows on the galleries; people who walk there
        for i in sides:
            o, u, n, _L = W.edge(i)
            sy = 1 if n[1] > 0 else -1
            for q in range(2, n0, 2):
                shut = [(o[0] + u[0] * a, b + .62) for a, b, c, e in W.spots.get(i, ()) if abs(c - (q * FLOOR + 1.4)) < e + .55]
                X = []
                for x in np.arange(-l + 2.6 + .4 * q, l - .6 * c - 2.0, .35):
                    if (not X or x - X[-1] > 2.7) and all(abs(x - a) > b for a, b in shut):
                        X.append(float(x))
                D.gallery(X, sy * (w + .02), sy, q * FLOOR, many)
    # on the lower roof, behind the upper block
    xr = (-l + xb) / 2
    _exhausts(-l + 3.4, -w + 5.2, t0, parts, many)
    if not K.light():
        for y, r in ((w - 3.6, 1.7), (w - 8.0, 1.2)):                  # domes on their feet
            parts += [PL.cyl("DOME FOOT", "upper", (xr, y, t0), (xr, y, t0 + 1.7), .45, 18)] + F.dome((xr, y, t0 + 1.7), r, 2 * r)
        many += [("fan", {"wide": 1.4, "high": 1.7}, [(-l + 2.2, y, t0, 0.0) for y in (.30 * w, .44 * w)]), ("container", {"long": 6.06, "tone": "white"}, [(-l + 3.6, .12 * w, t0, 0.0)])]
        for y in (-w + 11.0, -w + 12.0, .02 * w):
            parts += F.vent((-l + 1.4, y, t0), 1.0, .16, 180)
        kept = [(-l + .5, -l + 6.6, -w + 1.2, -w + 9.4), (xr - 2.2, xr + 2.2, w - 10.0, w - 1.4), (-l + .4, -l + 7.4, .12 * w - 1.6, .12 * w + 1.6), (-l + .6, -l + 3.4, .30 * w - 1.2, .44 * w + 1.2), (-l, -l + 2.4, yg - 2.2, yg + 2.2), (-l, -l + 2.2, -w + 10.4, -w + 12.6), (-l, -l + 2.2, .02 * w - .8, .02 * w + .8), (xb - 4.5, xb - 3.5, -.6 * wu, .6 * wu)]
        upper = [q * wu for q in (-.72, -.30, .30, .72)] if br[0] - xb > 8.4 else []
        D.roof(-l, xb - .2, -w, w, t0, many, 11, kept, house=True)
        D.roof(xb + .4, br[0] - 1.8, -wu, wu, t1 + .06, many, 23, [(xb + .4, xb + 6.4, y - 1.4, y + 1.4) for y in upper], house=True)      # (never before the bridge: it looks over this deck)
        for y in upper:
            _air(xb + 2.4, y, t1 + .06, 1 if y > 0 else -1, parts)
        for s in (-1, 1):                                              # the air plant on both wings: boxes with louvres, ducts that bend down through the roof
            free, y = w - wu, s * (wu + w) / 2
            for x in np.arange(xb + 4.0, xf - 14.0, 9.5):
                if free < 3.6:
                    break
                _air(x, y, t0, s, parts)
        for s in (-1, 1):
            parts += F.raft((xf - 4.0, s * (wu + 1.1), t0), 0) + F.raft((xf - 6.0, s * (wu + 1.1), t0), 0)
            parts += F.lifebuoy((xf - 9.0, s * (wu + .02), t0 + 1.3), (0, s, 0)) + S.cabinet((xf - 11.0, s * wu, t0 + .7), (.8, .28, 1.1), 90 * s, "red")
            parts += S.pipes([(-l + 1.0, s * (w + .06), 0), (-l + 1.0, s * (w + .06), t0 - .4)], .07, 4, .20, "upper", (-1, 0, 0))
        parts += [PL.slab("CABLE TRAY", "gear", -l - .22, -l - .02, yt, yt + .5, .3, t0 - .3, 0), PL.slab("TRUNK", "upper", -l - .55, -l + .02, yt + .9, yt + 2.0, 3.4, t0 - .3, .03)]
    for s in (-1, 1):
        lamps.append(F.flood(parts, f"flood.deck.{s}", (-l - .15, s * .8 * w, t0 - .7), (-1, 0, -.7), .6, .45))
        lamps.append(F.nav(parts, "side.L" if s > 0 else "side.R", "side_red" if s > 0 else "side_green", (br[1] - 1.5, s * (wu + .55), t1 + .9), d=.26, h=.32, board=True))
        parts.append(PL.slab("LAMP ARM", "upper", br[1] - 1.9, br[1] - 1.1, *sorted((s * (wu + .2), s * (wu + .75))), t1 + .60, t1 + .68, 0))
    return PL.trimmed(Model(PL.finer(S._joined(parts), {"WALL LAMP": .6, "LIFEBUOY": .5}), (), lamps, moves, [((l + .06, 0, .60 * t0), (1, 0, 0), .9 * w, .36 * t0)], (), K.gather([q for q in many if q[2]])))


def _rooms(v):
    l, w, t0, (xb, _xf, wu), t1, br = shape(v)
    x0, x1, hb, _hf = br
    H = total(v)
    return ((-l - 2.7, l + .5, -w - .5, w + .5, 0, t0 + 1.2), (-l + .5, l + .5, -w - 1.5, w + 1.5, 2 * FLOOR - 1.2, t0 + 1.2), (-l + .8, -l + 6.0, -w + 1.6, -w + 8.8, t0, t0 + 10.2), (-l, xb, .05 * w, w - .2, t0, t0 + 5.4), (-l, xb, -w + 8.8, .1 * w, t0, t0 + 2.8),
            (xb - 6.0, l + .6, -wu - 1.9, wu + 1.9, t0, t1 + 1.3), (x0 - 1.25, x1 + 2.65, -hb - 2.35, hb + 2.35, t1, H - .18), (x1 - 2.4, x1 + 2.65, -hb - 2.35, hb + 2.35, t1, H + 1.9), (x0 - 1.25, x0 + .3, -hb - 2.35, hb + 2.35, t1, H + 1.4),
            *(((xb + 1.0, _xf - 8.0, *sorted((s * wu, s * (w - .3))), t0, t0 + 2.3) for s in (-1, 1)) if w - wu >= 3.6 else ()), (xb, x0 - 1.25, -wu, wu, t1, t1 + 2.8),    # the air plant
            *((x0 - 1.25, x1 + 2.65, *sorted((s * (hb + 2.35), s * (hb - .3))), t1, H + 1.4) for s in (-1, 1)))


MODULE = House("semi_house", "Block of many floors, bridge on top", _make, normal=1.35, fine=1.1, places=("fore",), ships=(60, 260), weight=0, share=0, rooms=_rooms, size=lambda v: (v.long, v.wide, total(v)),
               roof=lambda v: (shape(v)[5][0] + .3, shape(v)[5][1] - 2.55, shape(v)[5][2] - .3, total(v) - .17), eye=lambda v: (shape(v)[5][1], shape(v)[4] + 1.8), high=lambda v: .45 * total(v), mass=lambda v: .085 * v.long * v.wide * total(v) + 60,
               fields=(Number("floors", "Floors with the bridge", 5, 12, 1, "", True, G), Number("wide", "Breadth", 18, 60, .1, "m", True, G), Number("long", "Length", 16, 40, .1, "m", True, G), PANES),
               auto={"floors": lambda f: float(np.clip(round(.041 * f["length"]), 6, 9)), "wide": lambda f: float(np.clip(.50 * f["beam"], 24, 46)), "long": lambda f: float(np.clip(min(.125 * f["length"], math.floor(10 * f["bed"]) / 10), 17, 27))})


# ------------------------------------------------------------------------------------------------- the helicopter deck
def _pad(v):
    """(its middle, its height, its half size)"""
    r = v.across / 2
    return r - v.over_house, v.high, r


def _flat(c, z, mat, name):
    V, T = arrays(c.extrude(.012).translate([0, 0, z]))
    return part(name, mat, V, T, 30)


def _painted(v, x, z, r, C, ring) -> list:
    """What else is on a helicopter deck: plates with gaps, points to tie down to, the net over the ring, corners hatched yellow and black, the largest weight and size in figures, boards at its edge, hoses."""
    out = [PL.slab("HELIDECK SEAM", "dark", x + t, x + t + .022, -(r if abs(t) < .41 * r else r - (abs(t) - .41 * r)) + .1, (r if abs(t) < .41 * r else r - (abs(t) - .41 * r)) - .1, z - .01, z + .004, 0) for t in np.arange(-r + 1.0, r - .5, 2.4) if not PL.plain()]
    if PL.plain():
        return out
    for g in np.arange(.52 * r, .95 * r, .20 * r):
        n = max(8, round(2 * math.pi * g / 3.2))
        out += [PL.cyl("TIE DOWN", "steel", (x + g * math.cos(a), g * math.sin(a), z - .01), (x + g * math.cos(a), g * math.sin(a), z + .008), .09, 8) for a in (np.arange(n) + .5) * 2 * math.pi / n]
    s = .60 * r                                                        # the net: ropes both ways, 20 cm apart as a look, its hem of rope
    out += [part("LANDING NET", "net", E([(x - s, -s, z + .012), (x + s, -s, z + .012), (x + s, s, z + .012), (x - s, s, z + .012)]), E([(0, 1, 2), (0, 2, 3)]), 0), PL.tube("LANDING NET ROPE", "rope", [(x - s, -s, z + .02), (x + s, -s, z + .02), (x + s, s, z + .02), (x - s, s, z + .02)], .022, 5, closed=True)]
    band = C.offset(-.60, m3.JoinType.Miter) - C.offset(-1.5, m3.JoinType.Miter)
    for i in range(12):                                                # the sector no helicopter comes from, on the ship's side
        y = (i - 5.5) * .5
        out.append(_flat(band ^ m3.CrossSection.square((3.0, .5), True).translate((x - r, y)), z + .001, "yellow" if i % 2 else "black", "HELIDECK HATCHING"))
    d = f"{2 * r:.0f}"
    out += F.letters(d, 1.0, lambda a, b: ((x - .78 * r - b, a, z + .003), (0, 0, 1)), "white", "HELIDECK FIGURES", step=.6) + F.letters("12t", 1.2, lambda a, b: ((x + .70 * r + b, -.36 * r - a, z + .003), (0, 0, 1)), "white", "HELIDECK FIGURES", step=.6)
    return [q for q in out if len(q.T)]


def _helideck(v):
    """A deck of eight sides on beams and leaning legs, out over the bow: a white edge, the yellow ring to come down on, the H, a net round it, green lamps, foam guns, a wind bag, two stairs."""
    x, z, r = _pad(v)
    q = r / math.cos(math.pi / 8)
    P = [(x + q * math.cos(a), q * math.sin(a)) for a in math.pi / 8 + np.arange(8) * math.pi / 4]
    parts, many, lamps = [], [], []
    parts += [K.plate("HELIDECK", "deck", P, z - .30, z), K.plate("HELIDECK EDGE", "upper", S.offset(P, .10), z - .62, z - .05)]
    C = m3.CrossSection([ccw(P)])
    ring = lambda a, b, n=64: (m3.CrossSection.circle(a, n) - m3.CrossSection.circle(b, n)).translate((x, 0))          # noqa: E731
    n = 20 if K.light() else 64
    parts.append(_flat(C.offset(-.25, m3.JoinType.Miter) - C.offset(-.55, m3.JoinType.Miter), z, "white", "HELIDECK LINE"))
    parts.append(_flat(ring(.5 * r + .5, .5 * r - .5, n), z, "yellow", "HELIDECK CIRCLE"))
    H = m3.CrossSection.batch_boolean([m3.CrossSection.square((.75, 4.0), True).translate((d, 0)) for d in (-1.125, 1.125)] + [m3.CrossSection.square((3.0, .75), True)], m3.OpType.Add)
    parts.append(_flat(H.rotate(90).translate((x, 0)), z, "white", "HELIDECK H"))
    if not K.light():
        parts += _painted(v, x, z, r, C, ring)
    # beams under it, legs from the ship's edge
    n = 3 if K.light() else 7
    for y in np.linspace(-.8 * r, .8 * r, n):
        e = r if abs(y) < .41 * r else r - (abs(y) - .41 * r)
        parts.append(PL.slab("HELIDECK BEAM", "upper", x - e + .3, x + e - .3, y - .14, y + .14, z - 1.35, z - .45, 0))
    for d in (-.55, 0, .55):
        parts.append(PL.slab("HELIDECK BEAM", "upper", x + d * r - .16, x + d * r + .16, -.86 * r, .86 * r, z - 1.95, z - 1.2, 0))
    m = 6 if K.light() else 14
    B = .62 * r
    for s in (-1, 1):
        A = [(-.9, s * B, 0), (-.9, s * .25 * B, 0)]
        for (a, b, c_), d in zip(A, (.55, .55)):
            parts.append(PL.tube("HELIDECK LEG", "upper", [(a, b, .05 * z), (x + d * r, b * 1.15, z - 1.6)], .34, m))
            parts.append(PL.tube("HELIDECK LEG", "upper", [(a, b, .52 * z), (x - .0 * r, b * 1.15, z - 1.6)], .26, m))
            parts.append(PL.tube("HELIDECK LEG", "upper", [(a, b, 0), (a, b, z - 1.3)], .36, m))
            parts.append(PL.slab("HELIDECK FOOT", "upper", a - .75, a + .75, b - .75, b + .75, 0, .12, .02))
            del c_
        parts += [PL.tube("HELIDECK LEG", "upper", [(-.9, s * B, h * z), (-.9, s * .25 * B, h * z)], .18, m) for h in (.35, .68)]
    parts += [PL.tube("HELIDECK LEG", "upper", [(-.9, -B, h * z), (-.9, B, (h + .30) * z)], .16, m) for h in (.35,)] + [PL.tube("HELIDECK LEG", "upper", [(-.9, B, .35 * z), (-.9, -B, .65 * z)], .16, m)]
    f = lambda t: E([x + (.55 * r) * t + (-.9 - x) * (1 - t), 0, .05 * z + (z - 1.6 - .05 * z) * t])                       # noqa: E731
    parts += [PL.tube("HELIDECK LEG", "upper", [f(t) + [0, -B * (1 + .15 * t), 0], f(t) + [0, B * (1 + .15 * t), 0]], .17, m) for t in (.42, .74)]
    if K.light():
        return Model(parts)
    # the net round it, leaning a little up; its arms
    O = S.offset(P, 1.55)
    I = S.offset(P, .10)
    I = np.roll(I, -int(np.argmin(np.hypot(*(I - O[0]).T))), 0)
    parts.append(PL.tube("HELIDECK NET", "rail", [(*o, z + .10) for o in O], .045, 6, closed=True))
    mid = (E(O) + E(I)) / 2
    parts.append(PL.tube("HELIDECK NET", "rail", [(*o, z - .06) for o in mid], .018, 4, closed=True))
    k = 4 if PL.plain() else 5
    arms = []
    for a, b, c_, d in zip(I, np.roll(I, -1, 0), O, np.roll(O, -1, 0)):  # mesh in frames between them
        Q = E([(*a, z - .20), (*b, z - .20), (*d, z + .10), (*c_, z + .10)])
        parts.append(part("HELIDECK MESH", "net", Q, E([(0, 1, 2), (0, 2, 3)]), 0))
    for a, b, c_, d in zip(I, np.roll(I, -1, 0), O, np.roll(O, -1, 0)):
        for i in range(k):
            t = i / k
            arms.append(PL.tube("HELIDECK NET", "rail", [(*(a + (b - a) * t), z - .20), (*(c_ + (d - c_) * t), z + .10)], .035, 4))
    parts += arms
    # lamps round the edge, flood lights low at it
    k = 0
    for a, b in zip(P, P[1:] + P[:1]):
        for t in (.17, .5, .83):
            a_, b_ = E(a), E(b)
            c_ = a_ + (b_ - a_) * t
            c_ = c_ + (E([x, 0]) - c_) * .012
            lamps.append(F.nav(parts, f"heli.{k}", "round_green", (*c_, z + .13), d=.16, h=.12))
            if PL.plain():                                             # (its shelf of 25 cm is seen only up close)
                parts.pop()
            k += 1
    for i in (0, 3, 5):                                                # foam guns at three corners, on stands beside the deck
        c_ = E(P[i]) + (E(P[i]) - E([x, 0])) / np.linalg.norm(E(P[i]) - E([x, 0])) * .75
        g = (E([x, 0]) - c_) / np.linalg.norm(E([x, 0]) - c_)
        parts += [PL.cyl("FOAM GUN", "red", (*c_, z - .9), (*c_, z + .15), .12, 12), PL.tube("FOAM GUN", "red", [(*c_, z + .15), (*(c_ + g * .9), z + .24)], .09, 10), PL.slab("FOAM STAND", "gear", c_[0] - .7, c_[0] + .7, c_[1] - .7, c_[1] + .7, z - .95, z - .88, 0)]
    wb = (x - .55 * r, 1.02 * r + 1.4)
    parts += [PL.tube("WIND BAG POST", "white", [(*wb, z - 1.4), (*wb, z + 3.6)], .06, 8), PL.tube("WIND BAG", "orange", [(wb[0], wb[1], z + 3.4), (wb[0] - 1.6, wb[1] + .3, z + 3.2), (wb[0] - 2.6, wb[1] + .5, z + 2.9)], [.38, .28, .16], 12)]
    parts.append(PL.tube("WIND BAG POST", "white", [(wb[0], .85 * r, z - 1.4), (*wb, z - 1.4)], .06, 8))
    # two stairs down to the deck, to and fro
    n = max(2, int(round((z - .9) / 2.9)))
    h = (z - .9) / n
    for s in (-1, 1):
        y0 = s * (.80 * r)
        for i in range(n):
            a, b = (y0, y0 + s * 2.9) if i % 2 == 0 else (y0 + s * 2.9, y0)
            xx = -.75 if i % 2 == 0 else -1.75
            parts += K.stair((xx, a, i * h), (xx, b, (i + 1) * h), .9)
            e = 1 if b > a else -1
            parts += S.deck_plate([(-2.3, b), (-.25, b), (-.25, b + e * 1.05), (-2.3, b + e * 1.05)], (i + 1) * h, .08, "gear", "upper", .03)
            many += K.guard([(-2.25, b + e * .02, (i + 1) * h), (-2.25, b + e * 1.0, (i + 1) * h), (-.25, b + e * 1.0, (i + 1) * h)])
        parts += [PL.tube("STAIR POST", "upper", [(-2.35, q, 0), (-2.35, q, n * h + 1.0)], .07, 8) for q in (y0 - s * 1.0, y0 + s * 3.9)] + [PL.tube("STAIR POST", "upper", [(-.22, q, 0), (-.22, q, n * h)], .07, 8) for q in (y0 - s * 1.0, y0 + s * 3.9)]
    parts += [PL.slab("FIRE POINT", "red", -2.2, -1.2, s * .55 * r - .5, s * .55 * r + .5, 0, 1.4, .03) for s in (-1, 1)]
    return PL.trimmed(Model(PL.finer(S._joined(parts), {"LAMP ROUND_GREEN": .4}), lamps=lamps, many=K.gather(many)))


def _helideck_rooms(v):
    x, z, r = _pad(v)
    return ((-2.45, -.05, -.80 * r - 4.1, .80 * r + 4.1, 0, z + .4), (-1.3, x + r, -.85 * r, .85 * r, .3, z - .8), (x - r - 1.9, x + r + 1.9, -r - 2.6, r + 2.6, z - 2.0, z + 3.7))


def _seen(f) -> float:
    """So high that the bridge looks out over it and sees the water from two ship's lengths, at most 500 m, before the bow on (SOLAS V/22) – with a tenth to spare."""
    usual = float(np.clip(.115 * f["length"], 11, 25))
    if not f["up"]:
        return usual
    eye, out = f["up"] - BRIDGE + 1.0, (28.0 if f["length"] > 190 else 25.0 if f["length"] > 150 else 22.0) + 5.7
    return round(float(np.clip(min(usual, eye - out * (f["tall"] + eye) / (.9 * min(500.0, 2 * f["length"]) + 14.0)), 6, 25)), 1)


HELIDECK = Thing("bow_helideck", "Helicopter deck out over the bow", _helideck, where="bow", asks=("up", "tall"), ships=(60, 260), weight=0, fine=2.0, normal=3.4, over=True, far="deck", size=lambda v: (2.5, 2 * (.80 * v.across / 2 + 4.1), v.high + 3.7), rooms=_helideck_rooms,
                 mass=lambda v: .14 * v.across ** 2, high=lambda v: .8 * v.high, fields=(Number("across", "Across", 18, 32, .5, "m", True, "Bow and stern"), Number("high", "Height over the deck", 6, 40, .1, "m", True, "Bow and stern"), Number("over_house", "Reaches back over the deck", 0, 12, .5, "m", True, "Bow and stern")),
                 auto={"across": lambda f: 28.0 if f["length"] > 190 else 25.0 if f["length"] > 150 else 22.0, "high": _seen, "over_house": lambda f: .5})


# ------------------------------------------------------------------------------------------------- the lifeboats in a row
BOAT = 4.4                                                             # from the middle of the strip on deck to the boats' middle: 3.1 m outside her side


LEAN = math.radians(33.0)                                              # how steep a slide is


def _slides(v):
    """The other way: closed boats side by side on slides that point out over the sea and down; let go, a boat runs off and drives away. Each on two rails over a frame that reaches out from the deck's edge, a landing with
    a ladder beside its stern."""
    s = 1 if v.side == "port" else -1
    light, l, n = K.light(), v.long, int(v.boats)
    k = l / 8.2
    parts, moves, lane = [], {}, _step(v)
    d, up = E([0, math.cos(LEAN), -math.sin(LEAN)]), E([0, math.sin(LEAN), math.cos(LEAN)])
    top = E([0, 1.45, 1.45 + l * math.sin(LEAN)])                      # where the rails begin
    run = l * 1.06
    M = np.stack([d, E([-1.0, 0, 0]), up], 1)        # the boat's own x runs down the rails
    for i in range(n):
        x = (i - (n - 1) / 2) * lane - .35                             # (beside each boat, forward of it, the landing)
        node, o = f"lifeboat_{i + 1}", E([x, 0, 0])
        at = o + top + d * (.02 * l + .5 * l) + up * (1.47 * k + .23)
        parts += [p.moved(M, at, node=node) for p in LB.boat(l, node, number=2 * i + (2 if s > 0 else 1))]
        moves[node] = Move(tuple(at * E([s, 1, 1])), tuple(d), "slide", 0, 1.1 * l, title=f"Lifeboat {i + 1} {'to port' if s > 0 else 'to starboard'}: down its slide")
        for e in (-1, 1):
            w = o + E([e * .62 * k, 0, 0])
            a, b = w + top, w + top + d * run
            parts += [O._beam("BOAT SLIDE", a, b, .26, .34, "body", "crane"), O._beam("BOAT SLIDE RUNNER", a + up * .19, b + up * .19, .10, .05, "body", "steel")]
            if light:
                continue
            for t in (.02, .36, .70):                                  # its legs down to the beam, crossed
                q = a + d * run * t
                if q[2] > .5:
                    parts.append(O._beam("BOAT SLIDE LEG", (q[0], q[1], .0), q, .20, .20, "body", "crane", (1.0, 0, 0)))
            q0, q1 = a + d * run * .02, a + d * run * .36
            parts.append(PL.tube("BOAT SLIDE BRACE", "crane", [(q0[0], q0[1], .1), tuple(q1 - up * .1)], .06, 7))
        yo = float((top + d * run)[1])                                 # the frame: two beams out from the deck's edge, deep struts under them
        for e in (-1, 1):
            xb = x + e * .62 * k
            parts += [PL.slab("BOAT SLIDE BEAM", "topside", xb - .16, xb + .16, 1.0, yo + .1, -.42, .02, 0), O._beam("BOAT SLIDE STRUT", (xb, 1.28, -1.95), (xb, .72 * yo, -.40), .24, .24, "body", "topside", (1.0, 0, 0))]
        if light:
            continue
        cradle = [top + d * (.02 * l + .5 * l + q * l) for q in (-.30, .05, .26)]
        for c in cradle:                                               # saddles that carry her, under the keel's two sides
            parts += [PL.tube("BOAT SLIDE CROSS", "crane", [tuple(o + c + E([-.62 * k, 0, 0]) - up * .05), tuple(o + c + E([.62 * k, 0, 0]) - up * .05)], .08, 8)]
            parts += [O._beam("BOAT SADDLE", o + c + E([e * .42 * k, 0, 0]) + up * .20, o + c + E([e * .72 * k, 0, 0]) + up * (.23 + .20 * k), .22, .10, node, "rubber", tuple(d)) for e in (-1, 1)]
        h = o + top + d * -.10 + up * .38                                # the hook that holds her by the stern, its red handle
        parts += [O._beam("BOAT HOOK POST", o + top - d * .12, o + top - d * .12 + up * .62, .20, .24, "body", "crane", (1.0, 0, 0)), PL.tube("BOAT SLIDE CROSS", "crane", [tuple(o + top + E([-.62 * k, 0, 0]) - d * .12), tuple(o + top + E([.62 * k, 0, 0]) - d * .12)], .09, 8), PL.tube("BOAT HOOK", "steel", [tuple(h), tuple(h + d * .62 * k), tuple(h + d * .74 * k + up * .14)], .05, 8), PL.tube("BOAT HOOK HANDLE", "red", [tuple(h + E([.10, 0, 0])), tuple(h + E([.18, -.35, .28]))], .03, 6)]
        # the landing beside her stern door: a grating on four posts, its rail, a ladder up
        zl = float(top[2]) - .35
        xa, xb, ya, yb = x + .20 * l + .16, x + lane - .20 * l - .16, 1.15, 1.15 + 2.3
        parts += S.deck_plate([(xa, ya), (xb, ya), (xb, yb), (xa, yb)], zl, .10, "gear", "yellow", .03) + O.rails([(xb - .06, ya + .75, zl), (xb - .06, yb - .06, zl), (xa + .06, yb - .06, zl)], 1.05, "body") if xb - xa > .6 else []
        if xb - xa > .6:
            parts += [PL.tube("BOAT STAGE LEG", "crane", [(q, r, 0), (q, r, zl - .08)], .06, 8) for q in (xa + .10, xb - .10) for r in (ya + .10, yb - .10)] + O._ladder(((xa + xb) / 2, ya - .02, 0), ((xa + xb) / 2, ya - .02, zl + 1.0), "body", (0, -1.0))
    a = n * lane / 2
    parts += S.deck_plate([(-a, 1.0), (a, 1.0), (a, 3.9), (-a, 3.9)], .03, .06, "gear", "yellow", .02)
    if not light:
        parts += O.rails([(-a + .05, 1.35, .03), (-a + .05, 3.85, .03)], 1.0, "body") + O.rails([(a - .05, 1.35, .03), (a - .05, 3.85, .03)], 1.0, "body")
    if s < 0:                                                           # (the ship turns it over to her other side: so its numbers can be read there)
        parts = [p.moved(np.diag([-1.0, 1.0, 1.0]), node=p.node) for p in parts]
    return PL.trimmed(Model(S._joined(parts), moves=moves))


def _row(v):
    """``boats`` closed boats one behind the other at the edge, their davits on a stage outside the deck's edge, clear of the gallery below; drawn for its own side and mirrored back, so that the numbers on them can be read."""
    if v.way == "slides":
        return _slides(v)
    s = 1 if v.side == "port" else -1
    parts, moves, step = [], {}, v.long + 2.3
    n = int(v.boats)
    for i in range(n):
        x = (i - (n - 1) / 2) * step
        node = f"lifeboat_{i + 1}"
        got, mid = LB.on_davits(v.long, x, s * BOAT, s, 3.4, node, 2 * i + (2 if s > 0 else 1), out=True)
        parts += got
        moves[node] = Move(tuple(mid * E([1, s, 1])), (0, 0, -1), "slide", 0, 34, title=f"Lifeboat {i + 1} {'to port' if s > 0 else 'to starboard'}")
        moves.update(LB.falls(v.long, x, BOAT, 3.4, node))                 # (mirrored back below: as its own at)
    a, y0, y1 = n * step / 2, 1.0, BOAT - .163 * v.long - .10                          # the stage: gratings on beams from the deck's edge, struts under it, rails where no boat hangs
    parts += S.deck_plate([(-a, y0), (a, y0), (a, y1), (-a, y1)] if s > 0 else [(-a, -y1), (a, -y1), (a, -y0), (-a, -y0)], .02, .10, "gear", "yellow", .03)
    X = [(i - (n - 1) / 2) * step + q * v.long for i in range(n) for q in (-.405, .385)]
    parts += [PL.slab("BOAT STAGE BEAM", "topside", x - .12, x + .12, *sorted((s * 1.25, s * (y1 - .05))), -.36, -.08, 0) for x in X] + [PL.tube("BOAT STAGE STRUT", "topside", [(x, s * 1.28, -1.35), (x, s * (y1 - .25), -.3)], .09, 5 if K.light() else 10) for x in X]
    if not K.light():
        parts += O.rails([(-a + .05, s * 1.35, .02), (-a + .05, s * (y1 - .06), .02)], 1.0, "body") + O.rails([(a - .05, s * 1.35, .02), (a - .05, s * (y1 - .06), .02)], 1.0, "body")
        for i in range(n + 1):
            x0, x1 = max(-a + .05, (i - n / 2) * step - step / 2 + .47 * v.long), min(a - .05, (i - n / 2) * step + step / 2 - .47 * v.long)
            parts += O.rails([(x0, s * (y1 - .06), .02), (x1, s * (y1 - .06), .02)], 1.0, "body")
    if not PL.plain() and not K.light():                               # three boats of them: their small gear a little coarser than on a ship with one
        fine = {"LIFEBOAT": .5, "LIFEBOAT HOOK": .5, "LIFEBOAT HATCH": .5, "LIFEBOAT LINE": .3, "LIFEBOAT FENDER": .5, "LIFEBOAT LEDGE": .5, "LIFEBOAT TAPE": .5, "LIFEBOAT EYE": .25, "LIFEBOAT HATCH SEAL": .4, "PROPELLER BLADE": .4, "LIFEBOAT RING": .5}
        parts = [kit.thinned(p, fine[p.name]) if p.name in fine and len(p.T) > 40 else p for p in parts]
    if s < 0:
        parts = [p.moved(np.diag([1.0, -1.0, 1.0]), node=p.node) for p in parts]
    return PL.trimmed(Model(S._joined(parts), moves=moves))


def _step(v) -> float:
    """Metres of deck's edge for each boat."""
    return .40 * v.long + 1.55 if v.way == "slides" else v.long + 2.3


def _row_rooms(v):
    a = v.boats * _step(v) / 2
    if v.way == "slides":
        out = 1.45 + 1.10 * v.long * math.cos(LEAN)
        return ((-a - .3, a + .3, .9, out + .5, 0, 3.2 + v.long * math.sin(LEAN) + 2.4), (-a - .1, a + .1, 1.0, out + .1, -2.05, 0))
    return ((-a - .3, a + .3, .9, BOAT + 1.75, 0, 7.3), (-a, a, 1.2, BOAT - 1.4, -2.05, 0))


SIDE = Field("side", "Side", (Option("port", "Port side"), Option("starboard", "Starboard side")), True, "On deck")
ROW = Thing("boat_row", "Lifeboats in a row", _row, where="edge", likes=.93, most=2, over=True, ships=(60, 260), weight=0, fine=4.0, normal=3.4, far="orange", size=lambda v: (v.boats * _step(v), 2.6, 6.8), rooms=_row_rooms,
            mass=lambda v: 9.0 * v.boats, fields=(SIDE, Number("x", "From the middle of the ship", -200, 200, .1, "m", True, "On deck"), Number("boats", "Boats", 1, 6, 1, "", True, "On deck"), Number("long", "Length of a boat", 6.5, 12, .1, "m", True, "On deck"), Field("way", "How they go to sea", (Option("davits", "On ropes from davits"), Option("slides", "Down slides, bow first")), True, "On deck")),
            auto={"boats": lambda f: 3 if f["length"] > 190 else 2, "long": lambda f: 9.6 if f["length"] > 150 else 8.4})
MODULES = (MODULE, HELIDECK, ROW)
