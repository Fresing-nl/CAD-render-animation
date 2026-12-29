"""The great crane of a crane vessel (task 0890c): a round tub at the ship's corner, a ring of rollers, on it the machine house, a tall frame that holds the wires, a lattice boom as long as a tower is high.

``plan(v)`` = every number it is drawn from; the rooms are worked out of the same numbers. Lying at sea the boom rests on a tower of its own. ``lifted`` = the boom's angle at work, ``turned`` = how far it
is turned out over the side then. Along x; its middle at (0, 0), the deck at z = 0.
"""
import math
from types import SimpleNamespace

import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part
from ..model import Model, Move
from ..ship_bridge import person
from ..ship_frame import Field, Number, Option, Thing
from . import platform_units as U

E = np.array
G = "Cranes"
C = "crane"
SLEW, BOOM = "crane_slew", "crane_boom"
#          along the boom, breadth, height  (shares: of the length, of the tub's radius, of k)
STATIONS = ((0.0, 1.62, 1.0), (.085, 1.50, 4.6), (.17, 1.36, 6.4), (.74, 1.00, 6.2), (.82, .88, 5.6), (1.0, .36, 2.6))
TOWER, MAIN, AUX = .66, .80, .925                                       # shares of the boom: where it rests, where the main and the second hooks hang


def radius(v) -> float:
    return 10.6 * (v.lift / 7000) ** .36


def plan(v):
    """All its numbers."""
    p = SimpleNamespace(R=radius(v), side=1 if v.stand == "port" else -1, H=v.high, L=v.reach)
    p.k = p.R / 10.6
    p.bed = p.H + 1.3 * p.k                                             # the ring's top = the turning platform's underside
    p.floor = p.bed + 1.5 * p.k
    p.roof = p.floor + 7.6 * p.k
    p.pin = E([.93 * p.R, 0, p.floor + 1.7 * p.k])
    p.top = E([-.92 * p.R, 0, p.floor + v.mast])
    depth = 6.2 * p.k
    p.rest = math.degrees(math.asin(min(.6, max(-.05, (v.clear + depth / 2 + .5 - p.pin[2]) / (TOWER * p.L)))))
    p.lies = v.lifted < 1
    p.angle = p.rest if p.lies else max(float(v.lifted), p.rest + 3)
    p.turn = 0.0 if p.lies else p.side * float(v.turned)
    a = math.radians(p.angle)
    p.d, p.q = E([math.cos(a), 0, math.sin(a)]), E([-math.sin(a), 0, math.cos(a)])
    p.at = lambda u, y=0.0, h=0.0: p.pin + p.d * u * p.L + p.q * h + E([0, y, 0])
    U = E(STATIONS)
    p.wide = lambda u: float(np.interp(u, U[:, 0], U[:, 1])) * p.R
    p.deep = lambda u: float(np.interp(u, U[:, 0], U[:, 2])) * p.k
    p.foot = E([p.pin[0] + math.cos(math.radians(p.rest)) * TOWER * p.L, 0, 0])
    p.drop = (3.0, 2.4, 2.0) if p.lies else (max(4.0, .26 * p.at(MAIN)[2]), max(4.0, .34 * p.at(AUX)[2]), max(4.0, .42 * p.at(1)[2]))      # how far each hook hangs down
    p.piece = None if p.lies or v.carries == "nothing" else (2.6 * p.R, 1.75 * p.R, 1.75 * p.R)          # length, breadth, height of the module in its hooks
    if p.piece:
        p.sling = .62 * p.piece[0]
        z = p.at(MAIN, 0, -p.deep(MAIN) / 2 - 1.2 * p.k)[2]
        p.drop = (max(5.0, .80 * z - p.piece[2] - p.sling - 6.5 * p.k), *p.drop[1:])
    return p


def _piece(p) -> list:
    """A module of a platform in the main hooks: four slings, floors between columns, tanks and boxes in it. It hangs along the boom."""
    from .loads import _block                                          # (the same module stands on a deck as a load)
    l, w, h = p.piece
    m = _block(SimpleNamespace(long=l, across=w, high=h, bed=l + 1, wide=w))
    main = p.at(MAIN, 0, -p.deep(MAIN) / 2 - 1.2 * p.k)
    eye = main - E([0, 0, p.drop[0] + (1.5 + 1.35 * 3.95) * p.k])        # the bottom of the hooks' bowls
    t = eye - E([0, 0, p.sling + h])
    out = [q.moved(t=tuple(t), node=BOOM) for q in m.parts if q.name != "GRILLAGE"]
    o = .24 * p.wide(MAIN)
    for sy in (-1, 1):
        for sx in (-1, 1):
            a, b = t + E([sx * .40 * l, sy * .42 * w, h]), eye + E([sx * .5 * p.k, sy * o, .25 * p.k])
            out += [PL.tube("CRANE SLING", "rope", [a + [0, d, .9 * p.k], b], .13 * p.k, 5 if K.light() else 8, BOOM) for d in (-.22 * p.k, .22 * p.k)] + [PL.slab("LIFTING EYE", "yellow", a[0] - .7 * p.k, a[0] + .7 * p.k, a[1] - .15 * p.k, a[1] + .15 * p.k, a[2] - .05, a[2] + 1.2 * p.k, .03, BOOM)]
    z = t[2] + h
    return out + rails([(t[0] - l / 2 + .1, -w / 2 + .1, z), (t[0] + l / 2 - .1, -w / 2 + .1, z), (t[0] + l / 2 - .1, w / 2 - .1, z), (t[0] - l / 2 + .1, w / 2 - .1, z), (t[0] - l / 2 + .1, -w / 2 + .1, z)], node=BOOM)


def rails(path, z=1.1, node=SLEW, mat="") -> list:
    """A rail that turns with the crane (units stand still): yellow, as on the photos; one that stands still is bare steel."""
    mat = mat or ("rail" if node == "body" else "yellow")
    if K.light():
        return []
    P, out = E(path, float), []
    if PL.plain():                                                     # (at Normal a round walk's rail has a corner every 2.5 m, a post every 4.5 m)
        keep = [P[0]]
        for i in range(1, len(P) - 1):
            a, b = P[i] - P[i - 1], P[i + 1] - P[i]
            if np.linalg.norm(P[i] - keep[-1]) > 2.5 or a @ b < .8 * np.linalg.norm(a) * np.linalg.norm(b):
                keep.append(P[i])
        P = E([*keep, P[-1]])
    for h in (1.1, .58) if not PL.plain() else (1.1,):
        out.append(PL.tube("GUARD", mat, P + [0, 0, h * z / 1.1], .034, 3 if PL.plain() else 5, node))
    for a, b in zip(P, P[1:]):
        n = max(1, round(float(np.linalg.norm(b - a)) / (4.5 if PL.plain() else 1.8)))
        out += [PL.tube("GUARD", mat, [a + (b - a) * i / n, a + (b - a) * i / n + [0, 0, z]], .030, 4, node, caps=False) for i in range(n + 1)]
    return out


HATCH = (.46, .86)                                                      # m, half the breadth and the depth of an opening a ladder comes up through


def clear(P, holes) -> list:
    """A rectangle (x0, x1, y0, y1) without the openings in it: what is left, in rectangles."""
    out = [tuple(P)]
    for a, b, c, d in holes:
        rest = []
        for x0, x1, y0, y1 in out:
            u, w = max(x0, a), min(x1, b)
            rest += [(x0, x1, y0, y1)] if a >= x1 or b <= x0 or c >= y1 or d <= y0 else [q for q in ((x0, u, y0, y1), (w, x1, y0, y1), (u, w, y0, max(y0, c)), (u, w, min(y1, d), y1)) if q[1] - q[0] > 1e-6 and q[3] - q[2] > 1e-6]
        out = rest
    return out


def _walk(P, z, node=SLEW, open_=False, holes=()) -> list:
    """A platform: a grating with yellow edges, a rail round it; ``holes`` = (x0, x1, y0, y1) where a ladder comes up through it, with their coaming."""
    out = [PL.slab("CRANE PLATFORM", "gear", *q, z - .10, z, 0, node) for q in clear(P, () if K.light() else holes)]
    if K.light():
        return out
    for a, b, c, d in holes if not PL.plain() else ():
        out += [PL.slab("PLATFORM HATCH", "yellow", *q, z - .12, z + .08, 0, node) for q in ((a - .05, a, c - .05, d + .05), (b, b + .05, c - .05, d + .05), (a, b, c - .05, c), (a, b, d, d + .05))]
    x0, x1, y0, y1 = P
    out += [PL.slab("PLATFORM EDGE", "yellow", *q, z - .22, z + .10, 0, node) for q in ((x0 - .04, x0 + .03, y0, y1), (x1 - .03, x1 + .04, y0, y1), (x0, x1, y0 - .04, y0 + .03), (x0, x1, y1 - .03, y1 + .04))]
    line = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    return out + rails(line if open_ else [*line, line[0]], node=node)


def _ladder(a, b, node=SLEW, way=None) -> list:
    """A cat ladder between two points, leaning as they do. ``way`` = the side one climbs on, (x, y): from 2.2 m up a cage of hoops stands round him there."""
    if K.light():
        return []
    a, b = E(a, float), E(b, float)
    n = max(2, int(np.linalg.norm(b - a) / (.9 if PL.plain() else .33)))
    out = []
    L = float(np.linalg.norm(b - a))
    if way is not None and L > 4 and not PL.plain():
        d, w = (b - a) / L, E([*way, 0.0]) / np.hypot(*way)
        t = np.cross(E([0, 0, 1.0]), w)
        arc = np.linspace(-.1, math.pi + .1, 6)
        ring = lambda u, g: a + d * u + t * .36 * math.cos(g) + w * (.05 + .70 * math.sin(g))                         # noqa: E731
        U = np.linspace(2.2, L - .05, max(2, round((L - 2.2) / 1.35) + 1))
        out = [PL.tube("LADDER CAGE", "rail", [ring(u, g) for g in arc], .022, 3, node, caps=False) for u in U] + [PL.tube("LADDER CAGE", "rail", [ring(U[0], g), ring(U[-1], g)], .016, 3, node, caps=False) for g in (.35, math.pi / 2, math.pi - .35)]
    return out + [PL.tube("LADDER SIDE", "rail", [a + [0, s * .24, 0], b + [0, s * .24, 0]], .03, 4, node) for s in (-1, 1)] + [PL.tube("LADDER RUNG", "rail", [a + (b - a) * i / n + [0, -.24, 0], a + (b - a) * i / n + [0, .24, 0]], .018, 4, node) for i in range(1, n)]


def _beam(name, a, b, w, h, node=SLEW, mat=C, up=(0, 1.0, 0)):
    """A box beam from a to b, ``w`` broad along ``up``, ``h`` the other way; w, h = a number or (at a, at b)."""
    a, b = E(a, float), E(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = E(up, float) - d * float(np.dot(up, d))
    s /= np.linalg.norm(s)
    t = np.cross(d, s)
    w, h = (q if isinstance(q, (tuple, list)) else (q, q) for q in (w, h))
    V = E([c + s * i * w[j] / 2 + t * k * h[j] / 2 for j, c in enumerate((a, b)) for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    T = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)] + [q for i in range(4) for q in ((i, 4 + i, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, (i + 1) % 4))]
    return F.outward(part(name, mat, V, E(T), 20, node))


# ------------------------------------------------------------------------------------------------- what stands still
def _tub(p, many) -> list:
    n = 14 if K.light() else 36 if PL.plain() else 72
    R, H, k = p.R, p.H, p.k
    out = [PL.cyl("CRANE PEDESTAL", "topside", (0, 0, 0), (0, 0, H - .9 * k), 1.07 * R, n, r2=R), PL.cyl("CRANE FLANGE", "topside", (0, 0, H - .9 * k), (0, 0, H), 1.05 * R, n), PL.cyl("CRANE RING", "gear", (0, 0, H), (0, 0, p.bed), .99 * R, n)]
    if n > 20 and not PL.plain():
        out[0] = F.cyl("CRANE PEDESTAL", "topside", (0, 0, 0), (0, 0, H - .9 * k), 1.07 * R, n, r2=R)
    if K.light():
        return out
    m = 18 if PL.plain() else 36
    for i in range(m):                                                 # upright stiffeners; the rollers in the ring
        a = 2 * math.pi * (i + .5) / m
        c, s = math.cos(a), math.sin(a)
        out.append(_beam("CRANE PEDESTAL RIB", (1.075 * R * c, 1.075 * R * s, .05), (1.02 * R * c, 1.02 * R * s, H - .9 * k), .10, .34, "body", "topside", (-s, c, 0)))
        if PL.plain():
            continue
        out.append(PL.cyl("CRANE RING ROLLER", "steel", (.96 * R * c, .96 * R * s, H + .62 * k), (1.03 * R * c, 1.03 * R * s, H + .62 * k), .42 * k, 14))
    z = H - 1.0 * k                                                     # a walk round it under the ring, on brackets
    q = np.linspace(0, 2 * math.pi, 37 if not PL.plain() else 25)
    ring = E([(1.21 * R * math.cos(a), 1.21 * R * math.sin(a)) for a in q[:-1]])
    out.append(S.extruded("CRANE PEDESTAL WALK", "gear", ring, z - .10, z))
    out.append(PL.tube("CRANE PEDESTAL EDGE", "yellow", [(*r, z - .04) for r in ring], .09, 5, closed=True))
    line = [(1.20 * R * math.cos(a), 1.20 * R * math.sin(a), z) for a in q]
    lads = [-p.side * g - .16 for g in (.35, 2.75)]                     # two ladders up to it, outside its edge: there the rail is open
    r, half = 1.20 * R, .55 / (1.20 * R)
    stops = sorted(a % (2 * math.pi) for a in lads)
    for a0, a1 in zip(stops, [*stops[1:], stops[0] + 2 * math.pi]):
        q = np.linspace(a0 + half, a1 - half, max(3, round((a1 - a0) * r / (6.0 if PL.plain() else 4.2)) + 1))
        many += K.guard([(r * math.cos(a), r * math.sin(a), z) for a in q])
    for a in lads:
        at = (1.225 * R * math.cos(a), 1.225 * R * math.sin(a))
        Z = [*np.arange(.05, z + 1.1 - 3, 3.0), z + 1.1 - 3]
        many += [("hoop", {}, [(*at, float(q), a) for q in Z]), ("ladder_cage", {}, [(*at, float(q), a) for q in Z if q > 2.0] + ([(*at, z + 1.1 - 3, a)] if z > 4.3 and len(Z) < 2 else []))]
        for q in np.arange(2.4, z - 1, 2.6):                           # stays to the tub
            for d in (-.21, .21):
                b = E([math.cos(a), math.sin(a), 0]), E([-math.sin(a), math.cos(a), 0])
                out.append(PL.tube("LADDER STAY", "rail", [b[0] * (1.0 * R) + b[1] * d + [0, 0, q], b[0] * (1.225 * R + .12) + b[1] * d + [0, 0, q]], .02, 4, caps=False))
    for g in (.35, 2.75):                                              # doors at its foot, lamps over them
        a = -p.side * g
        c, s = math.cos(a), math.sin(a)
        r = 1.075 * R
        out += [p_.moved(E([[c, -s, 0], [s, c, 0], [0, 0, 1]]), (r * c, r * s, 0)) for p_ in (PL.slab("CRANE DOOR", "upper", -.12, .10, -.55, .55, .25, 2.35, .03), PL.slab("DOOR RIM", "yellow", -.12, .07, -.66, .66, .16, 2.46, .01), PL.slab("CRANE DOOR LAMP", "white", 0, .22, -.25, .25, 2.7, 2.84, 0))]
    return out


def _rest(p, clear, many) -> list:
    """The tower the boom lies on at sea: two legs of plate, a saddle between them, stairs up, lamps."""
    k, x = p.k, p.foot[0]
    w = p.wide(TOWER) / 2 + .9 * k
    lx, t = 3.0 * k, 1.5 * k
    out, up = [], 3.6 * k
    for s in (-1, 1):
        y = s * (w + t / 2)
        for e in (-1, 1):                                              # two posts a side, braced; a plate at the top where the boom leans
            xc = x + e * (lx - .8 * k)
            out.append(PL.slab("BOOM REST", "crane", xc - .8 * k, xc + .8 * k, y - t / 2, y + t / 2, 0, clear + up, .05))
            out.append(PL.slab("BOOM REST FOOT", "topside", xc - .8 * k - .5, xc + .8 * k + .5, y - t / 2 - .5, y + t / 2 + .5, 0, .9, .03))
            if not K.light():
                out += [PL.slab("BOOM REST RIB", "crane", xc - .8 * k - .07, xc + .8 * k + .07, y - t / 2 - .07, y + t / 2 + .07, z, z + .18, 0) for z in np.arange(3.2, clear - 3.0 * k, 3.1)]
        out.append(PL.slab("BOOM REST", "crane", x - lx + .1, x + lx - .1, y - .38 * t, y + .38 * t, clear - 2.4 * k, clear + up - .05, .04))
        m = 3
        h = (clear - 2.4 * k) / m
        for i in range(m):
            e = 1 if i % 2 else -1
            out.append(PL.tube("BOOM REST BRACE", "crane", [(x - e * (lx - 1.4 * k), y, i * h + .8), (x + e * (lx - 1.4 * k), y, (i + 1) * h - .2)], .34 * k, 6 if K.light() else 14))
            if i:
                out.append(PL.slab("BOOM REST BEAM", "crane", x - lx + .8 * k, x + lx - .8 * k, y - .30 * t, y + .30 * t, i * h - .35 * k, i * h + .35 * k, .03))
        if not K.light():
            out += [PL.slab("BOOM REST PAD", "timber", x - .8 * lx, x + .8 * lx, *sorted((s * (w - .30), s * (w + .20 * t))), clear + .4, clear + up - .3, .02)]
            out += F.lifebuoy((x + lx - .8 * k, s * (w + t + .11), 1.5), (0, s, 0))
    out += [PL.slab("BOOM REST BEAM", "crane", x - .8 * lx, x + .8 * lx, -w, w, clear - 2.2 * k, clear - .5, .05), PL.slab("BOOM REST PAD", "timber", x - .7 * lx, x + .7 * lx, -.8 * w, .8 * w, clear - .5, clear, .03)]
    if K.light():
        return out
    for s in (-1, 1):                                                  # a brace either side below the saddle
        out += [_beam("BOOM REST BRACE", (x, s * w, .42 * clear), (x, 0, clear - 2.0 * k), .8 * k, .8 * k, "body", "crane", (1.0, 0, 0))]
    out.append(PL.slab("BOOM REST BEAM", "crane", x - .6 * lx, x + .6 * lx, -w, w, .42 * clear - .6 * k, .42 * clear + .5 * k, .04))
    # stairs on the side that looks at the deck, floor by floor
    s = -p.side
    y0, n = s * (w + t), max(3, int(clear / 3.0))
    h = clear / n
    for i in range(n):
        way = 1 if i % 2 else -1
        out += K.stair((x - way * 1.05 * lx * .8, y0 + s * .75, i * h), (x + way * 1.05 * lx * .8, y0 + s * .75, (i + 1) * h), .9)
        xa = x + way * lx * .84
        out += [PL.slab("STAIR LANDING", "gear", *sorted((xa, xa + way * 1.3)), *sorted((y0, y0 + s * 1.35)), (i + 1) * h - .10, (i + 1) * h, 0)]
        many += K.guard([(xa, y0 + s * 1.30, (i + 1) * h), (xa + way * 1.25, y0 + s * 1.30, (i + 1) * h), (xa + way * 1.25, y0 + s * .05, (i + 1) * h)])
    for q in (-1, 1):                                                  # a platform beside the saddle, with its rail
        y = q * (w + t)
        out += [PL.slab("CRANE PLATFORM", "gear", x - lx, x + lx, *sorted((y, y + q * 1.3)), clear - .10, clear, 0)] if q != s else []
        many += K.guard([(x - lx, y, clear), (x - lx, y + q * 1.25, clear), (x + lx, y + q * 1.25, clear), (x + lx, y, clear)]) if q != s else []
    return out


# ------------------------------------------------------------------------------------------------- what turns
def _drum(x, y0, y1, z, r, node=SLEW) -> list:
    n = 12 if K.light() else 28
    out = [PL.cyl("CRANE ROPE DRUM", "rope", (x, y0, z), (x, y1, z), .80 * r, n, node)] + [PL.cyl("CRANE DRUM FLANGE", "winch", (x, y - .07, z), (x, y + .07, z), r, n, node) for y in (y0, y1, (y0 + y1) / 2)]
    if not K.light():
        out += [PL.slab("CRANE DRUM STAND", "winch", x - .8 * r, x + .8 * r, y + e * .32 - .12, y + e * .32 + .12, z - 1.05 * r, z + .35 * r, .03, node) for y, e in ((y0, -1), (y1, 1))]
        out += [PL.cyl("CRANE DRUM GEAR", "winch", (x, y1 + .5, z), (x, y1 + 1.0, z), .55 * r, 24, node), PL.cyl("CRANE DRUM MOTOR", "band", (x + .3 * r, y1 + 1.0, z), (x + .3 * r, y1 + 2.1, z), .24 * r, 18, node)]
    return out


def _house(p, v) -> list:
    """The platform and the machine house on it, round at the back: its weight holds the load."""
    R, k, z0, z1, B = p.R, p.k, p.floor, p.roof, 1.24 * p.R
    m = 7 if K.light() else 15 if PL.plain() else 29
    a0 = math.pi - math.acos(.30)                                       # the round back begins here
    arc = [(B * math.cos(a), B * math.sin(a)) for a in np.linspace(a0, 2 * math.pi - a0, m)]
    bed = [(1.08 * R, -.98 * R), (1.08 * R, .98 * R), (-.2 * R, 1.14 * R), *arc, (-.2 * R, -1.14 * R)]
    out = [S.extruded("CRANE BED", C, bed, p.bed, z0, SLEW)]
    W = [(-.16 * R, -arc[0][1]), (-.16 * R, arc[0][1]), *arc]
    out += [S.extruded("CRANE HOUSE", "hull", W, z0 - .05, z1, SLEW, 24), S.extruded("CRANE HOUSE ROOF", "upper", S.offset(W, .14), z1 - .02, z1 + .22, SLEW)]
    if K.light():
        return out
    out.append(S.extruded("CRANE HOUSE BAND", "band", S.offset(W, .05), z0 + .62 * (z1 - z0), z0 + .92 * (z1 - z0), SLEW, 24))
    P = E([arc[0], *arc, arc[-1]])
    out += rails([(x * .985, y * .985, z1 + .22) for x, y in arc] + [(-.19 * R, -arc[0][1] * .985, z1 + .22), (-.19 * R, arc[0][1] * .985, z1 + .22), (arc[0][0] * .985, arc[0][1] * .985, z1 + .22)])
    # its front wall: doors, louvres; louvres and doors round the back
    for y in (-.62 * R, .62 * R):
        out += [q.moved(node=SLEW) for q in (PL.slab("CRANE DOOR", "upper", -.17 * R, -.16 * R + .10, y - .5, y + .5, z0 + .05, z0 + 2.15, .03), PL.slab("DOOR RIM", "yellow", -.17 * R, -.16 * R + .07, y - .6, y + .6, z0, z0 + 2.27, .01))]
    for y in (-.30 * R, 0.0, .30 * R):
        out += [q.moved(node=SLEW) for q in F.louvre((-.16 * R + .02, y, z0 + .9), .42 * R, .45 * (z1 - z0), 0, 9, "upper")]
    for a in np.linspace(a0 + .30, 2 * math.pi - a0 - .30, 6):
        out += [q.moved(node=SLEW) for q in F.louvre(((B + .02) * math.cos(a), (B + .02) * math.sin(a), z0 + .9 * k), 2.6 * k, 2.6 * k, math.degrees(a), 9, "hull")]
    # what it lifts, on its round back and nothing else: letters bent round the wall
    text = f"{int(round(v.lift / 100) * 100)} T"
    zt, h = z0 + .66 * (z1 - z0), .22 * (z1 - z0)
    out += [q.moved(node=SLEW) for q in F.letters(text, h, lambda s, t: ((-(B + .05) * math.cos(s / B), -(B + .05) * math.sin(s / B), zt + t), (-math.cos(s / B), -math.sin(s / B), 0)), "black", "CRANE PLATE")]
    # on the roof: fans, exhausts, boxes, a small service crane
    for x, y, r in ((-.45 * R, -.55 * R, .8), (-.45 * R, -.25 * R, .8), (-.45 * R, .55 * R, .8), (-.75 * R, .30 * R, .6)):
        out += [PL.cyl("CRANE FAN", "upper", (x, y, z1 + .2), (x, y, z1 + 1.3 * k), r * k, 20, SLEW), PL.cyl("CRANE FAN", "dark", (x, y, z1 + 1.3 * k), (x, y, z1 + 1.32 * k), .86 * r * k, 20, SLEW)]
    for y in (-.12 * R, .02 * R):
        out.append(PL.tube("CRANE EXHAUST", "steel", [(-.95 * R, y, z1 + .1), (-.95 * R, y, z1 + 2.8 * k), (-.95 * R - .7 * k, y, z1 + 3.4 * k)], .28 * k, 14, SLEW))
    out += [PL.slab("DECK BOX", "yellow", -.62 * R, -.40 * R, .06 * R, .22 * R, z1 + .2, z1 + 1.4, .04, SLEW)]
    # the bed's edge: a walk along both sides with its rail, lamps under it
    for s in (-1, 1):
        out += rails([(1.05 * R, s * .95 * R, z0), (-.15 * R, s * 1.11 * R, z0)])
        out.append(PL.tube("PLATFORM EDGE", "yellow", [(1.08 * R, s * .98 * R, z0 - .1), (-.2 * R, s * 1.14 * R, z0 - .1)], .09, 5, SLEW))
    return out


def _gear_on_bed(p, v) -> list:
    """What makes a machine house look used: ribs on its walls, trays, a caged ladder up to the roof, flood lamps at the roof's edge, hydraulic packs and a small winch on the bed, two of the crew. Only at Close-up."""
    if K.light() or PL.plain():
        return []
    R, k, z0, z1, B = p.R, p.k, p.floor, p.roof, 1.24 * p.R
    a0 = math.pi - math.acos(.30)
    h, out = z1 - z0, []

    def put(parts, x, y, z, turn=0.0):
        c, s = math.cos(turn), math.sin(turn)
        return [q.moved(E([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), (x, y, z), node=SLEW) for q in parts]
    n = 26
    for i in range(n):                                                  # ribs, every other one deep
        a = a0 + .06 + (2 * math.pi - 2 * a0 - .12) * i / (n - 1)
        out += put([PL.slab("CRANE HOUSE RIB", "hull", -.02, .14 if i % 2 else .09, -.05, .05, .05, .60 * h, 0)], B * math.cos(a), B * math.sin(a), z0, a)
    for q, t, mat in ((.615, .10, "yellow"), (.03, .08, "yellow")):
        A = np.linspace(a0 + .02, 2 * math.pi - a0 - .02, 19)
        out.append(PL.tube("CRANE HOUSE BAR", mat, [((B + .08) * math.cos(a), (B + .08) * math.sin(a), z0 + q * h) for a in A], t, 5, SLEW))
    for i, a in enumerate(np.linspace(a0 + .45, 2 * math.pi - a0 - .45, 5)):       # flood lamps over the deck, on arms at the roof's edge
        out += put([PL.tube("CRANE LAMP ARM", "yellow", [(-.5, 0, .2), (.75, 0, .55)], .05, 5), PL.rbox("CRANE LAMP", "gear", (.34, .70, .42), (.85, 0, .40), .03, 1), PL.slab("CRANE LAMP GLASS", "ceiling_lamp", .72, .98, -.28, .28, .165, .185, 0)], B * math.cos(a), B * math.sin(a), z1)
        del i
    y = p.side * .93 * R                                               # the way up to the roof, on the front wall
    xw = -.16 * R
    out += [q for q in _ladder((xw + .22, y, z0), (xw + .22, y, z1 + 1.25), way=(1.0, 0))]
    out += [PL.slab("CRANE TRAY", "steel", xw + .02, xw + .26, -.88 * R, .88 * R, z0 + .80 * h, z0 + .80 * h + .04, 0, SLEW)] + [PL.tube("CRANE CABLE", "black", [(xw + .08 + .06 * i, -.86 * R, z0 + .80 * h + .07), (xw + .08 + .06 * i, .86 * R, z0 + .80 * h + .07)], .025, 4, SLEW, caps=False) for i in range(3)]
    out += [PL.tube("CRANE PIPE", m, F._soft([E(q) for q in ((xw + .15, yy, z0 + .78 * h), (xw + .15, yy, z0 + .5), (xw + 1.1, yy, z0 + .5), (xw + 1.1, yy, z0 + .1))], .25), r, 8, SLEW) for yy, m, r in ((-.78 * R, "red", .09), (-.75 * R, "red", .07), (.79 * R, "gear", .11), (.44 * R, "red", .08))]
    s = p.side                                                         # beside the drums, on the side without the cabin
    w = SimpleNamespace(tone="red")
    out += put(U._power(w).parts, .18 * R, s * .80 * R, z0, math.radians(-4) * s) + put(U._power(SimpleNamespace(tone="box")).parts, .68 * R, s * .82 * R, z0, math.pi - math.radians(4) * s)
    out += put(U._bottles(w).parts, .98 * R, s * .30 * R, z0, math.pi / 2) + put(U._hydrant(w).parts, -.12 * R, -s * .90 * R, z0)
    for x, yy, t, pose, wears in ((.44 * R, s * .70 * R, -s * 1.4, "POINTING", "OFFSHORE"), (.93 * R, -s * .56 * R, 2.4, "STANDING", "OFFSHORE")):
        out += put(person(pose, 1, wears, True), x, yy, z0, t)
    return out


def _works(p) -> list:
    """The drums before the house, open to the weather: the boom's and the hooks'."""
    R, k, z = p.R, p.k, p.floor
    out = []
    for x, r, w in ((.10 * R, 1.55, .50), (.42 * R, 1.35, .44), (.68 * R, 1.05, .36)):
        out += _drum(x, -w * R, (w - .16) * R, z + 1.1 * r * k, r * k)
    return out


def _cabin(p) -> list:
    """The driver's cabin, high on the corner that sees the hook: glass all round, a seat, the driver."""
    R, k = p.R, p.k
    s = -p.side
    x0, x1, y0, y1 = .62 * R, .62 * R + 4.4, *sorted((s * .99 * R, s * .99 * R + s * 2.9))
    z = p.floor + 2.6
    out = [PL.slab("CRANE CAB", "upper", x0, x1 - .3, y0, y1, z, z + .22, .03, SLEW), PL.slab("CRANE CAB ROOF", "upper", x0 - .1, x1 + .35, y0 - .1, y1 + .1, z + 2.75, z + 2.95, .04, SLEW)]
    if K.light():
        return out + [PL.slab("CRANE CAB GLASS", "glass", x0, x1, y0, y1, z + .2, z + 2.75, 0, SLEW)]
    ym = (y0 + y1) / 2
    out += [PL.slab("CRANE CAB", "upper", x0, x0 + .1, y0, y1, z, z + 2.75, .01, SLEW)] + [PL.slab("CRANE CAB", "upper", x0, x0 + 1.4, y - .05, y + .05, z, z + 2.75, .01, SLEW) for y in (y0 + .05, y1 - .05)]
    out += [PL.slab("CRANE CAB", "upper", x0 + 1.4, x1 - .25, y - .05, y + .05, z + .2, z + .85, .01, SLEW) for y in (y0 + .05, y1 - .05)]
    front = [(x1 - .30, z + .2), (x1, z + .9), (x1 + .22, z + 2.75)]
    for (xa, za), (xb, zb) in zip(front, front[1:]):
        out.append(part("CRANE CAB GLASS", "clear", E([(xa, y0 + .06, za), (xa, y1 - .06, za), (xb, y1 - .06, zb), (xb, y0 + .06, zb)]), E([(0, 1, 2), (0, 2, 3)]), 30, SLEW))
        out += [PL.tube("CRANE CAB POST", "upper", [(xa, y, za), (xb, y, zb)], .05, 6, SLEW) for y in (y0 + .05, ym, y1 - .05)] + [PL.tube("CRANE CAB POST", "upper", [(xb, y0, zb), (xb, y1, zb)], .045, 6, SLEW)]
    for y, o in ((y0 + .05, 1), (y1 - .05, 0)):
        V = E([(x0 + 1.4, y, z + .85), (x1 - .03, y, z + .85), (x1 + .20, y, z + 2.75), (x0 + 1.4, y, z + 2.75)])
        out.append(part("CRANE CAB GLASS", "clear", V, E([(0, 1, 2), (0, 2, 3)]) if o else E([(0, 2, 1), (0, 3, 2)]), 30, SLEW))
        out.append(PL.tube("CRANE CAB POST", "upper", [(x0 + 2.8, y, z + .8), (x0 + 2.8, y, z + 2.75)], .045, 6, SLEW))
    if not PL.plain():
        inside = F.seat((x1 - 1.7, ym, z + .22), 0) + [PL.rbox("CRANE CONSOLE", "dark", (.6, .22, .8), (x1 - 1.45, ym + q, z + .62), .04, 1) for q in (-.45, .45)] + [PL.slab("CRANE SCREEN", "display", x1 - .75, x1 - .71, ym + q - .24, ym + q + .24, z + 1.35, z + 1.68, 0) for q in (-.95, .95)] + [PL.tube("CRANE LEVER", "black", [(x1 - 1.35, ym + q, z + 1.0), (x1 - 1.3, ym + q, z + 1.25)], .025, 6) for q in (-.45, .45)]
        inside += [q.moved(t=(x0 + 1.75, ym + .75, z + .22), node=q.node) for q in person("STANDING", 1)]
        out += [q.moved(node=SLEW) for q in inside]
    out += [_beam("CRANE CAB ARM", (x, s * .90 * R, p.floor + .1), (x, s * (.99 * R + 1.2), z), .3, .3) for x in (x0 + .5, x1 - 1.2)] + [_beam("CRANE CAB ARM", (x, s * .90 * R, p.floor + .2), (x, s * .99 * R + s * .2, z), .3, .3) for x in (x0 + .5, x1 - 1.2)]
    yl = s * (.99 * R + .55)
    out += _walk((x0 - 1.9, x0 - .02, y0, y1), z + .1, holes=((x0 - 1.80, x0 - .95, yl - HATCH[0], yl + HATCH[0]),)) + _ladder((x0 - 1.70, yl, p.floor), (x0 - 1.70, yl, z + 1.1))
    return out


def _frame(p) -> list:
    """The frame that holds the boom's wires: upright legs at the back, leaning ones from the front, cross beams, landings with ladders, the sheaves at the top."""
    R, k, zt = p.R, p.k, p.top[2]
    xt = p.top[0]
    w0, w1 = .74 * R, .40 * R
    out = []
    back = lambda t, s: E([-.98 * R + (xt + .98 * R) * t, s * (w0 + (w1 - w0) * t), p.roof + (zt - p.roof) * t])            # noqa: E731
    front = lambda t, s: E([.66 * R + (xt + .5 * k - .66 * R) * t, s * (w0 + (w1 - w0) * t), p.floor + (zt - p.floor) * t])          # noqa: E731
    for s in (-1, 1):
        out += [_beam("CRANE FRAME", back(0, s) - [0, 0, .3], back(1, s), (1.25 * k, 1.0 * k), (1.35 * k, 1.1 * k)), _beam("CRANE FRAME", front(0, s) - [0, 0, .1], front(1, s), (1.35 * k, 1.05 * k), (1.7 * k, 1.2 * k))]
    levels = (.30, .52, .73, .90)
    for t in levels:
        out += [_beam("CRANE FRAME BEAM", front(t, -1), front(t, 1), .9 * k, .9 * k, up=(0, 0, 1.0)), _beam("CRANE FRAME BEAM", back(t, -1), back(t, 1), .7 * k, .7 * k, up=(0, 0, 1.0))]
    if not K.light():
        for a, b in zip((.02, *levels), levels):
            for s in (-1, 1):
                out.append(PL.tube("CRANE FRAME BRACE", C, [front(a, s), back(b, s)], .24 * k, 5 if PL.plain() else 8, SLEW))
            out.append(PL.tube("CRANE FRAME BRACE", C, [back(max(a, .02), -1), back(b, 1)], .20 * k, 4 if PL.plain() else 8, SLEW))
            out.append(PL.tube("CRANE FRAME BRACE", C, [back(max(a, .02), 1), back(b, -1)], .20 * k, 4 if PL.plain() else 8, SLEW))
        s = -p.side
        foot = lambda t, off: front(t, 0) + [.5 * k + off, 0, .5 * k]    # noqa: E731
        last = E([front(0, 0)[0] + .5 * k + 1.4, s * (w0 - 1.6 * k), p.floor])
        for i, t in enumerate(levels):                                 # landings before the leaning legs, a caged ladder from each up through the next, by turns at two places
            q = foot(t, 0)
            y = w0 + (w1 - w0) * t + 1.1 * k
            yl = s * (w0 + (w1 - w0) * t - (1.6 + 1.3 * (i % 2)) * k)
            last[1] = yl
            up = q + [.75, yl, 0]
            out += _walk((q[0], q[0] + 2.2, -y, y), q[2], holes=((up[0] - .14, up[0] - .14 + HATCH[1], yl - HATCH[0], yl + HATCH[0]),)) + _ladder(last, up + [0, 0, 1.1], way=(1.0, 0))
            last = E([q[0] + .75, 0, q[2]])
    # the head
    out += [_beam("CRANE FRAME HEAD", (xt + d * k, -w1 - .9 * k, zt), (xt + d * k, w1 + .9 * k, zt), 1.9 * k, .8 * k, up=(0, 0, 1.0)) for d in (-.75, .95)]
    n = 6 if K.light() else 12 if PL.plain() else 20
    for y in np.linspace(-w1 * .85, w1 * .85, n):
        out.append(PL.cyl("CRANE SHEAVE", "gear", (xt + .1 * k, y - .10, zt + .5 * k), (xt + .1 * k, y + .10, zt + .5 * k), 1.15 * k, 18, SLEW))
    if not K.light():
        out += _walk((xt - 2.6 * k, xt - 1.2 * k, -w1 - 1.4 * k, w1 + 1.4 * k), zt + .6 * k) + _walk((xt + 1.5 * k, xt + 2.7 * k, -w1 - 1.4 * k, w1 + 1.4 * k), zt - .6 * k)
        out += [PL.tube("CRANE POLE", "rail", [(xt - 1.6 * k, 0, zt + .6 * k), (xt - 1.6 * k, 0, zt + 5.0 * k)], .08, 6, SLEW)]
        # the wires from the drum up behind to the head
        out += [PL.tube("CRANE WIRE", "steel", [(.10 * R, y, p.floor + 2.9 * k), (xt + 1.0 * k, y * .8, zt + .1 * k)], .07, 4, SLEW) for y in (-.25 * R, -.15 * R, .06 * R, .16 * R)]
    return out


# ------------------------------------------------------------------------------------------------- the boom
def _boom(p) -> list:
    k, light, out = p.k, K.light(), []
    # chords through all its stations
    U = [u for u, _w, _h in STATIONS]
    cen = lambda u, i, j: p.at(u, i * p.wide(u) / 2, j * p.deep(u) / 2)                     # noqa: E731
    r = .40 * k
    for i in (-1, 1):
        for j in (-1, 1):
            out.append(PL.tube("CRANE BOOM", C, [cen(u, i, j) for u in U], [r * (1.1 - .45 * u) for u in U], 5 if light else 12, BOOM))
    n = 7 if light else max(12, round(.74 * p.L / (5.6 * k)))
    t = np.linspace(.085, .84, n + 1)
    for a, (u0, u1) in enumerate(zip(t, t[1:])):                       # braces on its four sides, a cross in the middle of its depth now and then
        f = 1 if a % 2 else -1
        for i in (-1, 1):
            out.append(PL.tube("CRANE BOOM BRACE", C, [cen(u0, i, -f), cen(u1, i, f)], .19 * k, 4 if light or PL.plain() else 8, BOOM))
            out.append(PL.tube("CRANE BOOM BRACE", C, [cen(u0, -f, i), cen(u1, f, i)], .17 * k, 4 if light or PL.plain() else 8, BOOM))
        if not light:
            out += [PL.tube("CRANE BOOM BRACE", C, [cen(u1, -1, i), cen(u1, 1, i)], .15 * k, 4 if PL.plain() else 7, BOOM) for i in (-1, 1)] + [PL.tube("CRANE BOOM BRACE", C, [cen(u1, i, -1), cen(u1, i, 1)], .15 * k, 4 if PL.plain() else 7, BOOM) for i in (-1, 1)]
    for i in (-1, 1):                                                  # its heels: plates that close on the pins
        y = i * p.wide(0) / 2
        out += [_beam("CRANE BOOM HEEL", p.at(-.006, y), p.at(.085, i * p.wide(.085) / 2), (1.1 * k, .9 * k), (1.6 * k, p.deep(.085) + .6 * k), BOOM), PL.cyl("CRANE PIN", "steel", p.pin + [0, y - 1.1 * k, 0], p.pin + [0, y + 1.1 * k, 0], .55 * k, 16, BOOM)]
        if not light and not PL.plain():                               # ribs across the plate, a lip along its edges
            deep = lambda u: 1.6 * k + (p.deep(.085) - 1.0 * k) * (u + .006) / .091                                   # noqa: E731
            mid = lambda u: y + (i * p.wide(.085) / 2 - y) * (u + .006) / .091                                        # noqa: E731
            half = lambda u: .55 * k - .10 * k * (u + .006) / .091                                                   # noqa: E731
            for e in (-1, 1):
                out += [_beam("CRANE BOOM RIB", p.at(u, mid(u) + e * (half(u) + .05), -.46 * deep(u)), p.at(u, mid(u) + e * (half(u) + .05), .46 * deep(u)), .16, .10, BOOM) for u in np.linspace(.016, .078, 6)]
                out += [_beam("CRANE BOOM RIB", p.at(.004, mid(.004) + e * (half(.004) + .05), g * .47 * deep(.004)), p.at(.084, mid(.084) + e * (half(.084) + .05), g * .47 * deep(.084)), .20, .12, BOOM) for g in (-1, 1)]
                out.append(PL.cyl("CRANE PIN PLATE", C, p.pin + [0, mid(0) + e * half(0), 0], p.pin + [0, mid(0) + e * (half(0) + .14), 0], .85 * k, 24, BOOM))
        for e in (-.82, .82):                                          # the ears that hold the pin
            out.append(PL.slab("CRANE EAR", C, p.pin[0] - 1.1 * k, p.pin[0] + .9 * k, y + e * k - .18 * k, y + e * k + .18 * k, p.floor - .05, p.pin[2] + .9 * k, .03, SLEW))
    # its head: closed with plates, red at the end
    for a, b, mat in ((.84, .94, C), (.94, 1.0, "red")):
        for i in (-1, 1):
            V = E([p.at(u, i * (p.wide(u) / 2 + .32 * k * g), j * p.deep(u) / 2) for g in (1, .8) for u, j in ((a, -1), (b, -1), (b, 1), (a, 1))])
            T = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)] + [q for m in range(4) for q in ((m, 4 + m, 4 + (m + 1) % 4), (m, 4 + (m + 1) % 4, (m + 1) % 4))]
            out.append(F.outward(part("CRANE BOOM HEAD", mat, V, E(T), 20, BOOM)))
        for j in (-1, 1):
            V = E([p.at(u, i * p.wide(u) / 2, j * (p.deep(u) / 2 + .30 * k * g)) for g in (1, .8) for u, i in ((a, -1), (b, -1), (b, 1), (a, 1))])
            out.append(F.outward(part("CRANE BOOM HEAD", mat, V, E(T), 20, BOOM)))
    if not light:                                                      # a walk along the inside of the boom, with its rails; landings outside it
        y = .22 * p.wide(.5)
        low = lambda u, yy, h: p.at(u, yy, -p.deep(u) / 2 + .55 * k + h)                     # noqa: E731
        q = [u for u in U if .08 < u < .85]
        V = E([low(u, y + e, h) for u in q for e, h in ((-.45, 0), (.45, 0), (.45, -.08), (-.45, -.08))])
        T = [(0, 1, 2), (0, 2, 3)] + [c for m in range(len(q) - 1) for g in range(4) for c in ((4 * m + g, 4 * m + 4 + g, 4 * m + 4 + (g + 1) % 4), (4 * m + g, 4 * m + 4 + (g + 1) % 4, 4 * m + (g + 1) % 4))]
        out.append(F.outward(part("CRANE BOOM WALK", "gear", V, E(T), 20, BOOM)))
        out += [PL.tube("GUARD", "yellow", [low(u, y + e, h) for u in q], .034, 4, BOOM) for e in (-.45, .45) for h in ((1.1, .55) if not PL.plain() else (1.1,))]
        out += [PL.tube("GUARD", "yellow", [low(u, y + e, 0), low(u, y + e, 1.1)], .028, 4, BOOM, caps=False) for u in np.linspace(q[0], q[-1], max(12, round(p.L / (9 if PL.plain() else 2.6)))) for e in (-.45, .45)]
        for u in (.40, MAIN + .02, AUX + .02):                         # landings on top, where a rope guide or a sheave wants looking after
            w, d = p.wide(u) / 2 + 1.0 * k, .010
            V = E([p.at(u + a * d, i * w, p.deep(u) / 2 + .62 * k + h) for h in (0, -.10) for a, i in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            out.append(F.outward(part("CRANE PLATFORM", "gear", V, E([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)] + [c for m in range(4) for c in ((m, 4 + m, 4 + (m + 1) % 4), (m, 4 + (m + 1) % 4, (m + 1) % 4))]), 20, BOOM)))
            ring = [p.at(u + a * d, i * w, p.deep(u) / 2 + .62 * k) for a, i in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
            out += [PL.tube("GUARD", "yellow", [c + p.q * h for c in ring], .036, 4, BOOM) for h in ((1.1,) if PL.plain() else (.55, 1.1))] + [PL.tube("GUARD", "yellow", [c, c + p.q * 1.1], .036, 4, BOOM) for a_, b_ in zip(ring, ring[1:]) for c in ((a_,) if PL.plain() else (a_, (a_ + b_) / 2))]
        for u in (.25, .5, .72):                                       # rollers that carry the hoist wires along its top
            out.append(PL.cyl("CRANE ROLLER", "gear", p.at(u, -.30 * p.wide(u), p.deep(u) / 2 + .25 * k), p.at(u, .30 * p.wide(u), p.deep(u) / 2 + .25 * k), .22 * k, 12, BOOM))
    return out


def _hook(p, at, drop, size, falls, prongs, mat="yellow", ys=(0.0,)) -> list:
    """Sheaves at the boom, falls of wire, a block of plates and sheaves, the hook under it."""
    out, light = [], K.light()
    for y in ys:
        a = at + E([0, y, 0])
        w = .26 * falls * size
        out += [PL.cyl("CRANE SHEAVE", "gear", a + [0, q - .09 * size, 0], a + [0, q + .09 * size, 0], .95 * size, 18, BOOM) for q in (np.linspace(-w, w, 2 if light else min(falls, 4) if PL.plain() else falls))]
        b = a - E([0, 0, drop])
        for q in np.linspace(-w, w, 2 if light else falls):
            out += [PL.tube("CRANE WIRE", "steel", [a + [d * .95 * size, q, 0], b + [d * .78 * size, q, 0]], .045 * max(1, size), 4, BOOM) for d in (-1, 1)]
            out.append(PL.cyl("CRANE BLOCK SHEAVE", "gear", b + [0, q - .08 * size, 0], b + [0, q + .08 * size, 0], .80 * size, 16, BOOM))
        out += [PL.rbox("CRANE HOOK BLOCK", mat, (1.9 * size, .10 * size, 2.0 * size), tuple(b + E([0, s * (w + .20 * size), -.20 * size])), .03, 1, BOOM) for s in (-1, 1)]
        out.append(PL.rbox("CRANE HOOK BLOCK", mat, (1.5 * size, 2 * w + .5 * size, 1.1 * size), tuple(b - E([0, 0, 1.35 * size])), .06, 1, BOOM))
        c = b - E([0, 0, 1.9 * size])
        out.append(PL.cyl("CRANE SWIVEL", "steel", c, c - E([0, 0, .7 * size]), .34 * size, 16, BOOM))
        c = c - E([0, 0, 1.55 * size])
        for i in range(prongs):
            for m in (1, -1) if prongs > 1 else (1,):
                g = math.pi / 2 * i
                e = E([math.cos(g) * m, math.sin(g) * m, 0])
                P = [c + E([0, 0, .9 * size]), *[c + e * (.62 * size - .62 * size * math.cos(h)) - E([0, 0, .62 * size * math.sin(h) * 1.05]) for h in np.linspace(0, 3.5, 5 if light else 11)]]
                out.append(PL.tube("CRANE HOOK", "steel", P, [.32 * size, *np.interp(np.linspace(0, 1, len(P) - 1), [0, .5, 1], [.32 * size, .36 * size, .12 * size])], 10, BOOM))
    return out


def _gear(p) -> list:
    """The hooks and the wires: to the main and the second sheaves along the boom, and those that hold the boom."""
    k, out = p.k, []
    w = .24 * p.wide(MAIN)
    main, aux, tip = p.at(MAIN, 0, -p.deep(MAIN) / 2 - 1.2 * k), p.at(AUX, 0, -p.deep(AUX) / 2 - .9 * k), p.at(1.0, 0, 0) + p.d * 1.5 * k
    out += _hook(p, main, p.drop[0] * 1.0 + 1.5 * k, 1.35 * k, 7, 2, ys=(-w, w)) + _hook(p, aux, p.drop[1] + 1.0 * k, .85 * k, 4, 1) + _hook(p, tip, p.drop[2] + .6 * k, .45 * k, 2, 1, "red")
    out += [_beam("CRANE BOOM HEAD", p.at(MAIN, y, -p.deep(MAIN) / 2 + .2 * k), main + [0, y, .0], 3.4 * k, .5 * k, BOOM) for y in ((-1.95 * w, -.05 * w, .05 * w, 1.95 * w) if not K.light() else (0.0,))]
    out += [_beam("CRANE BOOM HEAD", p.at(AUX, y, -p.deep(AUX) / 2 + .2 * k), aux + [0, y, .0], 1.9 * k, .3 * k, BOOM) for y in (-1.1 * k, 1.1 * k)] + [_beam("CRANE BOOM HEAD", p.at(.985, y), tip + [0, y, 0], 1.2 * k, .2 * k, BOOM) for y in (-.45 * k, .45 * k)]
    # the wires that hold the boom: from the frame's head to sheaves on the boom, then stays on to its end
    a, u = p.top + E([.1 * k, 0, .5 * k]), .765
    n = 2 if K.light() else 6 if PL.plain() else 10
    hold = p.at(u, 0, p.deep(u) / 2 + 1.5 * k)
    for y in sorted(i * q * p.R for i in (-1, 1) for q in np.linspace(.20, .33, n // 2)):                             # (in two bundles, so that one looks through between them)
        yb = y * 1.0
        out.append(PL.tube("CRANE STAY WIRE", "steel", [a + [0, y, 1.1 * k], hold + E([0, yb, 0]) + p.q * .8 * k], .085, 4, SLEW))
        if n > 6:
            out.append(PL.tube("CRANE STAY WIRE", "steel", [a + [0, y, -1.0 * k], hold + E([0, yb, 0]) - p.q * .6 * k], .085, 4, SLEW))
        out.append(PL.cyl("CRANE SHEAVE", "gear", hold + [0, yb - .09, 0], hold + [0, yb + .09, 0], .9 * k, 18, BOOM))
    out += [_beam("CRANE BOOM BRACKET", p.at(u - .012, y, p.deep(u) / 2 - .1 * k), hold + E([0, y, 0]), 1.6 * k, .28 * k, BOOM) for y in (-.40 * p.R, -.13 * p.R, .13 * p.R, .40 * p.R)]
    if not K.light():
        for y in (-.26 * p.R, -.20 * p.R, .20 * p.R, .26 * p.R):       # the hoist wires along the top of the boom
            q = min(abs(y), .24 * p.wide(.72)) * math.copysign(1, y)
            out.append(PL.tube("CRANE WIRE", "steel", [E([.42 * p.R, y, p.floor + 2.6 * k]), p.at(.085, y, p.deep(.085) / 2 + .55 * k)], .055, 4, SLEW))
            out.append(PL.tube("CRANE WIRE", "steel", [p.at(.085, y, p.deep(.085) / 2 + .55 * k), p.at(.17, y, p.deep(.17) / 2 + .5 * k), p.at(.74, q, p.deep(.74) / 2 + .5 * k), p.at(MAIN, q, p.deep(MAIN) / 2 + .5 * k)], .055, 4, BOOM))
    return out


# ------------------------------------------------------------------------------------------------- the whole
def _turned(q, p):
    c, s = math.cos(math.radians(p.turn)), math.sin(math.radians(p.turn))
    return q.moved(E([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), (0, 0, 0), node=q.node)


def _make(v):
    p = plan(v)
    many = []                                                          # (rails that stand still are the ship's own, repeated)
    still, up, lamps = _tub(p, many), [], []
    if v.tower == "yes" or p.lies:
        still += _rest(p, v.clear, many)
    up += _house(p, v) + _gear_on_bed(p, v) + _works(p) + _cabin(p) + _frame(p) + _boom(p) + _gear(p) + (_piece(p) if p.piece else [])
    # lamps: red at the top of the frame and at the boom's end; floodlights at the frame look down on the deck and the hook
    red = [F.nav(up, "frame", "round_red", tuple(p.top + E([-1.6 * p.k, 0, 5.3 * p.k])), d=.3, h=.4), F.nav(up, "boom", "round_red", tuple(p.at(1.0, 0, p.deep(1.0) / 2 + .8)), d=.3, h=.4)]
    if not K.light():
        z = p.floor + .52 * (p.top[2] - p.floor)
        red += [F.flood(up, f"flood.{s}", (.24 * p.R + 1.4, s * .55 * p.R, z), (.75, s * .12, -.66), .7, .5) for s in (-1, 1)]
    for q in up:
        if q.lamp or q.name.startswith("LAMP"):
            q.node = BOOM if q.lamp.startswith("boom") or float(np.linalg.norm(q.V.mean(0) - p.at(1.0))) < 6 else SLEW
    if p.turn:
        up = [_turned(q, p) for q in up]
        from dataclasses import replace
        c, s = math.cos(math.radians(p.turn)), math.sin(math.radians(p.turn))
        R = E([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        red = [replace(m, at=tuple(R @ E(m.at)), **({"aim": tuple(R @ E(m.aim))} if hasattr(m, "aim") else {})) for m in red]
        pin, axis = tuple(R @ p.pin), tuple(R @ E([0, -1.0, 0]))
    else:
        pin, axis = tuple(p.pin), (0, -1, 0)
    lamps += red
    out = [0.0, 180.0] if p.side > 0 else [-180.0, 0.0]                 # outwards over the side as far as over the stern; inboard stand the house and the other crane
    moves = {SLEW: Move((0, 0, p.bed), (0, 0, 1), "turn", out[0] - p.turn, out[1] - p.turn, title="Crane: slew"), BOOM: Move(pin, axis, "turn", (0.0 if p.lies else 22.0 - p.angle), 80.0 - p.angle, on=SLEW, title="Crane: boom")}
    return PL.trimmed(Model(S._joined([*still, *up]), lamps=lamps, moves=moves, many=K.gather(many)))


def _rooms(v):
    p = plan(v)
    R, k = p.R, p.k
    out = [*((-a * R, a * R, -b * R, b * R, 0, p.H) for a, b in ((1.24, .43), (1.16, .80), (.95, .95), (.80, 1.16), (.43, 1.24))), (-1.42 * R - 2.9, 1.42 * R + 2.9, -1.42 * R - 2.9, 1.42 * R + 2.9, p.H, p.roof + 4.0 * k)]
    if v.tower == "yes" or p.lies:
        w, x = p.wide(TOWER) / 2 + 2.4 * k, p.foot[0]
        s = -p.side
        lx = 3.0 * k
        out.append((x - lx - 1.6, x + lx + 1.6, *sorted((-s * (w + 1.4), s * (w + 1.5))), 0, v.clear + 3.7 * k))
    c, s = math.cos(math.radians(p.turn)), math.sin(math.radians(p.turn))

    def box(points, more):
        P = E([(x * c - y * s, x * s + y * c, z) for x, y, z in points])
        lo, hi = P.min(0) - more, P.max(0) + more
        return lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]
    n = 7
    zt = p.top[2]
    for i in range(3):                                                 # the frame, in steps
        t = i / 3
        x1 = .66 * R + (p.top[0] - .66 * R) * t + 3.2 * k + 2.4
        y = .74 * R + (.40 - .74) * R * t + 2.2 * k + .4
        za, zb = p.roof + (zt - p.roof) * t, p.roof + (zt - p.roof) * (t + 1 / 3) + (6.2 * k if i == 2 else 0)
        out.append(box([(x, yy, z) for x in (p.top[0] - 3.2 * k, x1) for yy in (-y, y) for z in (za, zb)], .05))
    for i in range(n):
        a, b = i / n, (i + 1) / n
        w, h = (max(p.wide(a), p.wide(b)) / 2 + 1.2 * k + .1), max(p.deep(a), p.deep(b), p.deep((a + b) / 2)) / 2
        P = [p.at(u, y, z) for u in (a, b) for y in (-w, w) for z in (-h - .6 * k, h + (.7 * k + 1.3 if i < n - 2 else 2.8 * k))]
        q = box(P, .1)
        if i >= n - 2:                                                 # the hooks hang from here
            at = p.at(MAIN, 0, -p.deep(MAIN) / 2) if i == n - 2 else p.at(AUX, 0, -p.deep(AUX) / 2)
            low = min(float(at[2]) - (p.drop[0] + 9.6 * k if i == n - 2 else max(p.drop[1] + 6.4 * k, 0)), (float(p.at(1.0)[2]) - p.drop[2] - 3.4 * k) if i == n - 1 else 1e9)
            q = (*q[:4], min(q[4], low), q[5] + 1.0)
        if i == n - 1:
            q = (q[0] - 3 * k * abs(min(0, c)) , q[1] + 3.0 * k * max(0, c) + .1, q[2] - 3 * k * max(0, -s), q[3] + 3 * k * max(0, s), q[4], q[5] + 1.0)
        out.append(q)
    if p.piece:
        l, w, h = p.piece
        a = p.at(MAIN, 0, -p.deep(MAIN) / 2 - 1.2 * k)
        z = a[2] - p.drop[0] - (1.5 + 1.35 * 3.95) * k
        out.append(box([(a[0] + i * l / 2, j * w / 2, q) for i in (-1, 1) for j in (-1, 1) for q in (z - p.sling - h, a[2])], .3))
    return tuple(tuple(float(e) for e in q) for q in out)


def _hung(p) -> float:
    return 900 * p.k ** 3 if p.piece else 0.0


def _mass(v):
    p = plan(v)
    return 3600 * p.k ** 2.4 + 9.0 * v.reach * p.k ** 1.6 + _hung(p)


def _away(v):
    """The boom's own weight at its middle, the load at the sheaves it hangs from: it swings, so it pulls there."""
    p = plan(v)
    c, s = math.cos(math.radians(p.turn)), math.sin(math.radians(p.turn))
    return tuple((float(q[0] * c), float(q[0] * s), float(q[2]), t) for q, t in ((p.at(.45), 9.0 * v.reach * p.k ** 1.6), (p.at(MAIN, 0, -p.deep(MAIN) / 2 - 1.2 * p.k), _hung(p))) if t)


STAND = Field("stand", "Stands", (Option("starboard", "Starboard side"), Option("port", "Port side")), True, G)
MODULE = Thing("offshore_crane", "Great offshore crane", _make, where="crane", most=2, near="aft", ways=lambda side: ((1, 1),), ships=(110, 260), over=True, weight=0, fine=2.4, normal=2.5, far="crane",
               size=lambda v: (2.46 * radius(v), 2.46 * radius(v), v.high + v.mast), rooms=_rooms, mass=_mass, away=_away, high=lambda v: v.high + 9 * radius(v) / 10.6,
               fields=(STAND, Number("x", "From the middle of the ship", -200, 200, .1, "m", True, G), Number("lift", "Lifts", 1500, 12000, 100, "t", True, G), Number("reach", "Boom", 60, 170, 1, "m", True, G), Number("high", "Height of the tub", 4, 25, .5, "m", True, G),
                       Number("mast", "Height of the frame that holds the boom", 20, 80, 1, "m", True, G), Number("lifted", "Boom lifted, 0 = in its rest", 0, 80, 1, "°", True, G), Number("turned", "Turned out over the side, when lifted", 0, 180, 5, "°", True, G),
                       Field("carries", "In its hooks, when lifted", (Option("nothing", "Nothing"), Option("module", "A module of a platform")), True, G), Number("clear", "Boom at rest, above the deck", 12, 40, .5, "m", True, G), Field("tower", "Tower the boom rests on", (Option("yes", "Stays on deck"), Option("no", "Only while the boom lies on it")), True, G)),
               auto={"lift": lambda f: float(np.clip(round(7000 * (f["length"] / 201.6) ** 2.6, -2), 1500, 10000)), "reach": lambda f: float(np.clip(.67 * f["length"], 60, 150)), "high": lambda f: float(np.clip(.046 * f["length"], 5, 12)),
                     "mast": lambda f: float(np.clip(.25 * f["length"], 24, 62)), "clear": lambda f: float(np.clip(.135 * f["length"], 16, 30)), "lifted": lambda f: 0.0, "turned": lambda f: 0.0})
