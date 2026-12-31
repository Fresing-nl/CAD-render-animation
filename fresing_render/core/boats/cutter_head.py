"""What works at the lower end of the ladder of a dredger with a cutter (task 0890e3, round 2; no Blender): the cutter with teeth one can change, the mouth of the suction pipe inside its ring, what
turns it, the pump in the ladder, the blocks its side wires leave by. Metres, in the ladder's own coordinates: its hinge at (0, 0, 0), its cutter ahead along +x (``cutter_gear.ladder``)."""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from . import dredge_gear as D, fit as F, plain as PL, reeve as RV, ship_kit as K
from ..vehicles.kit import part
from ..vehicles.trailer_parts import loft
from .cabin import ccw
from .hull import arrays

E = np.array
C, W = D.C, D.W
CAST = "worn"                                                           # the dark brown of cast steel that works in the ground


def tapered(name, mat, p, along, out, a0, a1, w0, w1, e0, e1, node) -> object:
    """A block from ``a0`` to ``a1`` along ``out``: ``w`` broad along ``along``, ``e`` thick across both."""
    side = np.cross(out, along)
    V = E([p + out * a + along * s * w / 2 + side * g * e / 2 for a, w, e in ((a0, w0, e0), (a1, w1, e1)) for s, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    T = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7)] + [t for i in range(4) for t in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))]
    return F.outward(part(name, mat, V, E(T), 20, node))


def cutter(R, node, blades=5, picks=13) -> list:
    """The cutter, its axis along x, the ring at its back at x = -.62 R, its nose at +.66 R: arms that wind from the ring to the hub and leave wide openings between them, on their leading edges
    seats, on every seat a tooth. ``R`` = to the points of the teeth."""
    x0, x1 = -.62 * R, .66 * R
    if K.light():
        return [F.outward(F.revolve("CUTTER", CAST, [(0, x0), (.96 * R, x0), (.98 * R, -.2 * R), (.72 * R, .35 * R), (.25 * R, x1), (0, x1)], 9, "x", 30)).moved(node=node)]
    out = [F.outward(F.revolve("CUTTER RING", CAST, [(.76 * R, x0), (.90 * R, x0), (.94 * R, x0 + .08 * R), (.92 * R, x0 + .22 * R), (.79 * R, x0 + .22 * R)], D.few(40), "x", 30, closed=True)).moved(node=node)]
    out += [F.outward(F.revolve("CUTTER HUB", CAST, [(0, .02 * R), (.24 * R, .02 * R), (.32 * R, .26 * R), (.32 * R, .52 * R), (.20 * R, x1 + .03 * R), (0, x1 + .05 * R)], D.few(28), "x", 30)).moved(node=node)]
    if not PL.plain():                                                  # the ring that holds it on its shaft, in two halves
        out += [D.ring("CUTTER NUT", "gear", .005 * R, 0, 0, .27 * R, .03 * R, node, 24)]
    n = 6 if PL.plain() else 15
    t = np.linspace(0, 1, n)
    X = x0 + .10 * R + (x1 - x0 - .22 * R) * t
    r = R * (.93 - .62 * t ** 2.3)
    twist = 1.30
    root = np.exp(-7 * t)                                               # broad and thick where an arm grows out of the ring
    for b in range(blades):
        a = 2 * math.pi * b / blades + twist * t ** 1.15
        w, d = R * (.235 - .075 * t + .16 * root), R * (.125 - .030 * t + .04 * root)      # how broad (round the axis) and how thick it is
        q = w / np.maximum(r, .1 * R)
        rows = [[(X[i], rr * math.cos(a[i] + s), rr * math.sin(a[i] + s)) for rr, s in ((r[i], q[i] * .55), (r[i] - d[i] * .45, -q[i] * .45), (r[i] - d[i] * 1.35, -q[i] * .40), (r[i] - d[i], q[i] * .50))] for i in range(n)]
        V = E(rows).reshape(-1, 3)
        T = [(0, 1, 2), (0, 2, 3), (4 * n - 4, 4 * n - 2, 4 * n - 3), (4 * n - 4, 4 * n - 1, 4 * n - 2)]
        T += [q_ for i in range(n - 1) for j in range(4) for q_ in ((4 * i + j, 4 * i + 4 + j, 4 * i + 4 + (j + 1) % 4), (4 * i + j, 4 * i + 4 + (j + 1) % 4, 4 * i + (j + 1) % 4))]
        out.append(F.outward(part("CUTTER BLADE", CAST, V, E(T), 40, node)))
        # the leading edge as a line; seats at even steps along it, on every second arm half a step further
        edge = E([(X[i], r[i] * math.cos(a[i] + q[i] * .55), r[i] * math.sin(a[i] + q[i] * .55)) for i in range(n)])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))]
        m = 7 if PL.plain() else picks
        gap = s[-1] / (m + .5)
        for j in range(m):
            u = gap * (j + .5 + .5 * (b % 2))
            at = lambda q_: E([np.interp(q_, s, edge[:, i]) for i in range(3)])      # noqa: E731
            p, e_ = at(u), at(min(u + .02, s[-1])) - at(max(u - .02, 0))
            e_ /= np.linalg.norm(e_)
            f = math.atan2(p[2], p[1])
            o = E([0, -math.sin(f), math.cos(f)]) * .86 + E([0, math.cos(f), math.sin(f)]) * .46      # it points the way it turns, and outwards
            o -= e_ * (o @ e_)
            o /= np.linalg.norm(o)
            g = min(.60 * gap, .105 * R)
            out.append(tapered("TOOTH SEAT", CAST, p, e_, o, -.09 * R, .055 * R, g * 1.12, g * .92, .115 * R, .080 * R, node))
            out.append(tapered("PICK", "steel", p, e_, o, .035 * R, .165 * R, g, g * .72, .098 * R, .018 * R, node))
            if not PL.plain():
                out.append(D.cyl("TOOTH PIN", "dark", p + o * .012 * R - e_ * g * .60, p + o * .012 * R + e_ * g * .60, .016 * R, 6, node))
    return out


def swept(p) -> float:
    """How far the points of its teeth stand from its axis."""
    return 1.05 * p.cutter


def mouth(R, L, rp, node) -> list:
    """The mouth of the suction pipe: from round to a flat shoe that lies low inside the cutter's ring, a shield behind it that stands still while the cutter turns round it. ``L`` = x of the
    cutter's middle."""
    n = 16 if PL.plain() else 28
    t = np.arange(n) * 2 * math.pi / n
    z0 = -.60 * R
    rows = []
    for u in np.linspace(0, 1, 6 if PL.plain() else 9):
        q = min(1.0, u / .72)
        q = q * q * (3 - 2 * q)
        ay, az, zc = rp + (.34 * R - rp) * q, rp + (.18 * R - rp) * q, z0 + .16 * R * q
        rows.append(E([(L - 1.12 * R + .62 * R * u, ay * math.copysign(abs(math.cos(a)) ** (1 - .25 * q), math.cos(a)), zc + az * math.copysign(abs(math.sin(a)) ** (1 - .25 * q), math.sin(a))) for a in t]))
    out = [loft("SUCTION MOUTH", "steel" if not PL.plain() else W, rows, node=node)]
    lip = rows[-1]
    c = lip.mean(0)
    dark = [(lip - c) * .86 + c + [d, 0, 0] for d in (-.01, .012)]
    out.append(loft("MOUTH OPENING", "dark", dark, node=node))
    prof = [(.215 * R, -.80 * R), (.70 * R, -.80 * R), (.70 * R, -.755 * R), (.215 * R, -.755 * R)]
    out.append(F.outward(F.revolve("CUTTER SHIELD", W, prof, D.few(36), "x", 30, closed=True)).moved(t=(L, 0, 0), node=node))
    return out


def shaft(R, L, back, node, spin) -> list:
    """The cutter's shaft and the bearing it turns in: a housing with a bore, a ring of rubber, a cover with studs."""
    r = .20 * R
    out = [D.cyl("CUTTER SHAFT", "steel", (back, 0, 0), (L + .1 * R, 0, 0), r, 20, spin)]
    if K.light():
        return out
    x = L - .80 * R
    ring = lambda n, m, r0, r1, a, b: F.outward(F.revolve(n, m, [(r0, a), (r1, a), (r1, b), (r0, b)], D.few(30), "x", 30, closed=True)).moved(node=node)       # noqa: E731
    out += [ring("LADDER BEARING", C, r + .035 * R, .46 * R, x - .05 * R, x + .07 * R), ring("BEARING RUBBER", "rubber", r + .004, r + .035 * R, x - .05 * R, x + .085 * R)]
    out += [D.cyl("BEARING STUD", "steel", (x + .06 * R, .39 * R * math.cos(t), .39 * R * math.sin(t)), (x + .10 * R, .39 * R * math.cos(t), .39 * R * math.sin(t)), .026 * R, 6, node) for t in np.arange(0 if PL.plain() else 12) * math.pi / 6]
    return out


def drive(R, x1, wide, node) -> list:
    """What turns the cutter: a round gearbox in the ladder, two oil motors on its back, feet to the ladder's plates. ``x1`` = its front face."""
    r = min(.50 * R, wide - .14)
    out = [D.cyl("CUTTER GEARBOX", "ochre", (x1 - .90 * R, 0, .05), (x1, 0, .05), r, 30, node), D.cyl("CUTTER GEARBOX", "ochre", (x1 - .30 * R, 0, .05), (x1 - .22 * R, 0, .05), r * 1.09, 30, node), D.cyl("CUTTER GEARBOX", "ochre", (x1 - .98 * R, 0, .05), (x1 - .90 * R, 0, .05), r * 1.07, 30, node)]
    out += [PL.slab("GEARBOX FOOT", W, x1 - .70 * R, x1 - .50 * R, s * r * .9 if s > 0 else -wide, wide if s > 0 else -r * .9, -.16, .16, .01, node) for s in (-1, 1)]
    for s in (-1, 1):
        y, z = s * .44 * r, .05 + .22 * r
        out += [D.cyl("CUTTER MOTOR", "gear", (x1 - 1.62 * R, y, z), (x1 - .97 * R, y, z), .36 * r, 20, node), D.cyl("CUTTER MOTOR", "steel", (x1 - 1.70 * R, y, z), (x1 - 1.62 * R, y, z), .20 * r, 12, node)]
        if not PL.plain():
            out += [PL.rbox("MOTOR VALVE", "gear", (.34 * R, .26 * r, .20 * r), (x1 - 1.30 * R, y, z + .42 * r), .015, 1, node)]
    return out


# ------------------------------------------------------------------------------------------------- the pump in the ladder
def pump_place(p) -> tuple:
    """(x of its middle, z of its axis, its radius)"""
    return max(.26 * p.ladder, 8.0 * p.k), -(.62 * p.k + p.pipe + .08) - .12 * p.k, .83 * p.k


def pump(p, low, node) -> tuple:
    """(parts, the way of the pipe from its outlet aft to the hinge) – its eye looks ahead at the suction pipe, its motor sits behind it on the same axis, the outlet leaves it low at its side, turns
    aft and runs past the motor."""
    k, rp = p.k, p.pipe + .02
    x, z, r = pump_place(p)
    h = max(.30 * k, rp + .05)                                          # half its breadth along the axis
    y1, zo = rp + .72 * k, z - (r - rp) + .02                           # the outlet's pipe beside the motor
    way = [(x, 0, zo), (x, y1, zo), (.52 * x + .2 * k, y1, zo), (.30 * x, 0, low), (1.50 * k, 0, low), (0, 0, 0)]
    if K.light():
        return [D.cyl("LADDER PUMP", W, (x - h, 0, z), (x + h, 0, z), r, 12, node)], way
    # the casing: a spiral that grows round the wheel until it is as deep as the pipe, there it leaves
    t = np.linspace(0, 2 * math.pi, 20 if PL.plain() else 44)
    rs = r * (.80 + .20 * t / (2 * math.pi))                            # grows until it points straight down
    pts = [(rs[i] * math.sin(-t[i] + math.pi) * -1, rs[i] * math.cos(-t[i] + math.pi)) for i in range(len(t))]
    cs = m3.CrossSection([ccw([(-a, b) for a, b in pts])]) + m3.CrossSection([ccw([(0, -r + .01), (.34 * k, -r + .03), (.34 * k, -r + 2 * rp * .98), (0, -r + 2 * rp)])])
    V, T = arrays(cs.extrude(2 * h).transform(E([[0, 0, 1.0, x - h], [1.0, 0, 0, 0], [0, 1.0, 0, z]])))
    out = [part("LADDER PUMP", W, V, T, 30, node)]
    out += [F.outward(F.revolve("PUMP COVER", "gear", [(rp, x + h), (.70 * r, x + h), (.66 * r, x + h + .07 * k), (rp * 1.18, x + h + .22 * k), (rp * 1.18, x + h + .30 * k), (rp, x + h + .30 * k)], D.few(34), "x", 25, closed=True)).moved(t=(0, 0, z), node=node)]
    out += [F.outward(F.revolve("PUMP COVER", W, [(0, x - h), (.72 * r, x - h), (.62 * r, x - h - .08 * k), (.24 * r, x - h - .20 * k), (0, x - h - .20 * k)], D.few(34), "x", 25)).moved(t=(0, 0, z), node=node)]
    out += [] if PL.plain() else [D.cyl("PUMP BOLT", "steel", (x - h - .10 * k, .67 * r * math.cos(a), z + .67 * r * math.sin(a)), (x - h + .01, .67 * r * math.cos(a), z + .67 * r * math.sin(a)), .030 * k, 6, node) for a in np.arange(12) * math.pi / 6]
    out += [D.cyl("PUMP BOLT", "steel", (x + h - .01, .63 * r * math.cos(a), z + .63 * r * math.sin(a)), (x + h + .10 * k, .63 * r * math.cos(a), z + .63 * r * math.sin(a)), .030 * k, 6, node) for a in np.arange(0 if PL.plain() else 12) * math.pi / 6]
    out += [D.cyl("PIPE FLANGE", W, (x + h + .24 * k, 0, z), (x + h + .34 * k, 0, z), rp * 1.34, 26, node), D.cyl("PUMP OUTLET", W, (x, .30 * k, zo), (x, .40 * k, zo), rp * 1.36, 26, node)]
    if not PL.plain():                                                  # a cover on its side to look into it, a plug at its lowest point
        yc = -.95 * r
        out += [PL.slab("PUMP HATCH", "gear", x - .20 * k, x + .20 * k, yc - .055 * k, yc + .06 * k, z - .15 * k, z + .15 * k, .02, node)] + [D.cyl("PUMP BOLT", "steel", (x + g * .155 * k, yc - .10 * k, z + h_ * .105 * k), (x + g * .155 * k, yc, z + h_ * .105 * k), .022 * k, 6, node) for g in (-1, 1) for h_ in (-1, 1)]
    # its motor behind it, on a bed that hangs from the ladder's plates
    a1, rm = x - h - .20 * k, .40 * k
    a0 = a1 - 2.15 * k
    out += [D.cyl("PUMP COUPLING", "steel", (a1 - .30 * k, 0, z), (a1, 0, z), .15 * k, 18, node), D.cyl("PUMP MOTOR", "steel_blue", (a0, 0, z), (a1 - .28 * k, 0, z), rm, 28, node), D.cyl("PUMP MOTOR", "steel_blue", (a0 - .10 * k, 0, z), (a0, 0, z), rm * .80, 24, node)]
    out += [D.cyl("MOTOR FIN", "steel_blue", (q, 0, z), (q + .03, 0, z), rm * 1.10, 24, node) for q in np.linspace(a0 + .12 * k, a1 - .55 * k, 4 if PL.plain() else 11)]
    top = -.62 * k
    out += [PL.slab("MOTOR BED", W, q - .04, q + .04, -.66 * k, .66 * k, z - .12 * k, top + .03, .01, node) for q in (a0 + .25 * k, a1 - .72 * k)] + [PL.slab("MOTOR BED", W, a0 + .1 * k, a1 - .55 * k, s * .52 * k - .05, s * .52 * k + .05, top - .10, top + .02, 0, node) for s in (-1, 1)]
    out += [PL.slab("PUMP BED", W, x - .04, x + .04, *sorted((s * .60 * k, s * .70 * k)), z + .1 * k, top + .03, 0, node) for s in (-1, 1)]
    return out, way


# ------------------------------------------------------------------------------------------------- the side wires' blocks
ROPE = .022                                                             # the radius of her side wires


def lane(p) -> float:
    """How far from the middle her side wires run down the ladder: beside its hinge's bearing."""
    return p.gap - .17 - .056 * p.k


def idler(p) -> float:
    """From the hinge's line to the middle of a side wire that runs under its wheel there."""
    return .27 * p.k


def block_radius(p) -> float:
    return (.62 if p.length >= 40 else .40) * p.k


def block_at(p) -> float:
    """x along the ladder where a side wire meets the wheel of its block."""
    R = p.cutter
    return p.ladder - (2.97 if p.length >= 40 else 2.80) * R


def side_block(p, s, aim, node) -> tuple:
    """The block by which a side wire leaves the ladder: a wheel in a fork that turns about the wire's own line, so that it lies in the plane of the wire before and behind it. ``aim`` = where the wire
    goes to (None: lifted, its end is made fast on an arm behind the block). -> (parts, the wire's points from the block on, its direction at the end)"""
    k, r, x = p.k, block_radius(p), block_at(p)
    T0 = E([x, s * lane(p), -idler(p)])
    v = E([0, s, 0.0]) if aim is None else E(aim, float) - T0
    n = v * [0, 1, 1]
    n /= np.linalg.norm(n)
    m = np.cross(E([1.0, 0, 0]), n)
    end = (-1.9 * r - .5 * k, 2 * r) if aim is None else (v[0], float(np.linalg.norm(v[1:])))
    P = RV.plane(RV.path([(-1.0 * k, 0, 0, 0, 0), (0, r, 0, r, 1), (*end, 0, 0, 0)]), T0, (1.0, 0, 0), m, n)
    if K.light():
        return [RV.sheave(T0 + n * r, m, r, ROPE, .05 * k, node)[0]], P, None
    M = np.column_stack([E([1.0, 0, 0]), n, m])                         # the block's own drawing: x ahead, y towards the way the wire leaves, z across the wheel
    if np.linalg.det(M) < 0:
        M[:, 2] *= -1
    h = .055 * k
    own = RV.sheave((0, r, 0), (0, 0, 1), r, ROPE, h, node)
    b0, b1 = -r - .62 * k, -r - .16 * k                                 # the sleeve it turns in, round the wire
    out_line = [(b1 - .08 * k, -.17 * k), (b1 + .10 * k, -.17 * k), (.10 * r, r - .34 * k), (.30 * r, r - .10 * k), (.30 * r, r + .16 * k), (-.25 * r, r + .22 * k), (b1 - .08 * k, .20 * k)]
    for g in (-1, 1):
        own.append(K.plate("SIDE BLOCK", C, out_line, g * (h + .035) - .018, g * (h + .035) + .018, node))
    own += [D.cyl("SIDE BLOCK PIN", "steel", (0, r, -h - .10 * k), (0, r, h + .10 * k), .10 * k, 16, node)]
    own += [F.outward(F.revolve("SIDE BLOCK", C, [(.055 * k, b1 - .10 * k), (.185 * k, b1 - .10 * k), (.185 * k, b1 + .02 * k), (.055 * k, b1 + .02 * k)], D.few(24), "x", 30, closed=True)).moved(node=node)]
    parts = [q.moved(M, T0, node=node) for q in own]
    prof = [(.150 * k, b0), (.24 * k, b0), (.24 * k, b1 - .11 * k), (.055 * k, b1 - .11 * k), (.055 * k, b0 + .06 * k), (.150 * k, b0 + .06 * k)]
    parts.append(F.outward(F.revolve("BLOCK SLEEVE", C, prof, D.few(26), "x", 30, closed=True)).moved(t=T0, node=node))
    parts.append(PL.slab("BLOCK BRACKET", W, x + b0 + .04 * k, x + b1 - .14 * k, *sorted((s * .50 * k, s * (lane(p) - .17 * k))), T0[2] - .16 * k, T0[2] + .20 * k, .01, node))
    if aim is None:                                                     # an arm the wire's end is pinned to
        e = P[-1]
        parts.append(PL.slab("WIRE ARM", W, e[0] - .10 * k, e[0] + .10 * k, *sorted((s * .55 * k, e[1] + s * .12 * k)), T0[2] - .20 * k, T0[2] - .055 * k, .01, node))
        parts += RV.socket(e, P[-2] - e, ROPE, node, (0, 0, 1.0))
    return parts, P, None


def guides(p, side, node) -> list:
    """What carries a side wire along the ladder: arms with a roller under it and a finger over it. ``side`` = how far from the middle its plate or its tube is there."""
    k, y0, z = p.k, lane(p), -idler(p)
    x1 = block_at(p) - block_radius(p) - 1.7 * k
    out = []
    rr = .115 * k
    for x in np.linspace(1.9 * k + .9, x1, 2 if PL.plain() else 4 if x1 > 14 else 3):
        for s in (-1, 1):
            ya, yb = side - .04, y0 + .16 * k
            zr = z - ROPE - rr
            out += [PL.slab("WIRE GUIDE", W, x + g * .13 * k - .009, x + g * .13 * k + .009, *sorted((s * ya, s * yb)), zr - .10 * k, z + .12 * k, 0, node) for g in (-1, 1)]
            out += [D.cyl("GUIDE ROLLER", "steel", (x, s * (y0 - .12 * k), zr), (x, s * (y0 + .12 * k), zr), rr, 14, node), D.cyl("GUIDE FINGER", "steel", (x - .15 * k, s * (y0 - .02 * k), z + .085 * k), (x + .15 * k, s * (y0 - .02 * k), z + .085 * k), .022 * k, 8, node)]
    return out
