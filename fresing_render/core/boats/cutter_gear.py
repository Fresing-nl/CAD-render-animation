"""What a dredger with a cutter works with (task 0890e3; no Blender): the ladder with its cutter head, suction pipe and pump, the frame that lifts it, its winches, spuds. Metres.

The ladder is drawn level, its hinge at (0, 0, 0), its cutter ahead along +x; who uses it turns it down. Two kinds: a thick tube on a small one, a box of plates with openings on a large one."""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from . import dredge_gear as D, fit as F, plain as PL, ship_kit as K
from ..vehicles.kit import part, rounded
from .cabin import ccw
from .hull import arrays

E = np.array
C, W = D.C, D.W
TUBE = 40.0                                                             # up to this length of hull her ladder is a tube


def strut(a, b, r, n=6) -> list:
    """Boxes round a slanting tube from a to b."""
    P = [E(a, float) + (E(b, float) - a) * t for t in np.linspace(0, 1, n + 1)]
    return [tuple(v for i in range(3) for v in (min(p[i], q[i]) - r, max(p[i], q[i]) + r)) for p, q in zip(P, P[1:])]


def across(name, mat, x, y0, y1, z, r, node="body", n=20):
    return D.cyl(name, mat, (x, y0, z), (x, y1, z), r, n, node)


def cutter(R, node, blades=5, picks=13) -> list:
    """The cutter head, its axis along x, the ring at its back at x = -.62 R, its nose at +.62 R: blades that wind from the ring to the nose, teeth like a saw's on their leading edges."""
    x0, x1 = -.62 * R, .66 * R
    if K.light():
        return [F.outward(F.revolve("CUTTER", W, [(0, x0), (.98 * R, x0), (R, -.2 * R), (.72 * R, .35 * R), (.25 * R, x1), (0, x1)], 9, "x", 30)).moved(node=node)]
    out = [F.outward(F.revolve("CUTTER RING", "funnel", [(.74 * R, x0), (.96 * R, x0), (1.0 * R, x0 + .10 * R), (.97 * R, x0 + .26 * R), (.80 * R, x0 + .26 * R)], D.few(40), "x", 30, closed=True)).moved(node=node)]
    out += [F.outward(F.revolve("CUTTER HUB", "funnel", [(0, .02 * R), (.24 * R, .02 * R), (.34 * R, .30 * R), (.34 * R, .50 * R), (.20 * R, x1 + .05 * R), (0, x1 + .07 * R)], D.few(28), "x", 30)).moved(node=node)]
    n = 5 if PL.plain() else 13
    t = np.linspace(0, 1, n)
    X = x0 + .16 * R + (x1 - x0 - .26 * R) * t
    r = R * (.99 - .64 * t ** 2.4)
    twist = 1.25
    for b in range(blades):
        a = 2 * math.pi * b / blades + twist * t ** 1.15
        w, d = R * (.40 - .16 * t), R * (.13 - .04 * t)                 # how broad (round the axis) and how thick it is
        rows = []
        for i in range(n):
            q = w[i] / max(r[i], .1 * R)
            rows.append([(X[i], rr * math.cos(a[i] + s), rr * math.sin(a[i] + s)) for rr, s in ((r[i], q * .55), (r[i] - d[i] * .55, -q * .45), (r[i] - d[i] * 1.5, -q * .40), (r[i] - d[i], q * .50))])
        V = E(rows).reshape(-1, 3)
        T = [(0, 1, 2), (0, 2, 3), (4 * n - 4, 4 * n - 2, 4 * n - 3), (4 * n - 4, 4 * n - 1, 4 * n - 2)]
        T += [q for i in range(n - 1) for j in range(4) for q in ((4 * i + j, 4 * i + 4 + j, 4 * i + 4 + (j + 1) % 4), (4 * i + j, 4 * i + 4 + (j + 1) % 4, 4 * i + (j + 1) % 4))]
        out.append(F.outward(part("CUTTER BLADE", "funnel", V, E(T), 40, node)))
        m = 5 if PL.plain() else picks                                  # teeth side by side along the blade's edge, each a chisel that points the way it turns and outwards
        for u in np.linspace(.03, .95, m):
            at = lambda A, u=u: float(np.interp(u * (n - 1), np.arange(n), A))       # noqa: E731
            q = at(a) + at(w) / max(at(r), .1 * R) * .55
            p = E([at(X), at(r) * math.cos(q), at(r) * math.sin(q)])
            u1 = min(1.0, u + .02)
            q1 = at(a, u1) + at(w, u1) / max(at(r, u1), .1 * R) * .55
            along = E([at(X, u1), at(r, u1) * math.cos(q1), at(r, u1) * math.sin(q1)]) - p
            if np.linalg.norm(along) < 1e-6:
                along = E([1.0, 0, 0])
            along /= np.linalg.norm(along)
            d_ = E([0, -math.sin(q), math.cos(q)]) * .80 + E([0, math.cos(q), math.sin(q)]) * .55
            d_ -= along * (d_ @ along)
            d_ /= np.linalg.norm(d_)
            e = np.cross(d_, along)
            half = .43 * float(np.linalg.norm(E([X[-1] - X[0], r[0] - r[-1], twist * .7 * R]))) / m
            foot = [p + along * s * half + e * g * .060 * R - d_ * .07 * R for s, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            tip = [p + along * s * half * .80 + e * g * .012 * R + d_ * .15 * R for s, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            T = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7)] + [t for i in range(4) for t in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))]
            out.append(F.outward(part("PICK", C, E([*foot, *tip]), E(T), 20, node)))
    return out


def _web(x0, x1, h0, h1, zb) -> m3.CrossSection:
    """A side plate of a large ladder: from h0 high at its hinge to h1 at its head, closed but for three small slots near its head, where water runs in and out."""
    top = lambda x: zb + h0 + (h1 - h0) * max(0.0, (x - x0) / (x1 - x0) - .82) / .18                # noqa: E731
    c = m3.CrossSection([ccw([(x0, zb), (x1, zb + .16), (x1, top(x1)), (x0 + .82 * (x1 - x0), zb + h0), (x0, zb + h0)])])
    H_ = []
    for t in (.52, .68, .80):
        x = x0 + t * (x1 - x0)
        q = rounded([(x - .36, zb + .46 * h0), (x + .36, zb + .46 * h0), (x + .36, zb + .46 * h0 + .26), (x - .36, zb + .46 * h0 + .26)], .125, 1 if PL.plain() else 5)
        H_.append(m3.CrossSection([ccw(q)]))
    return c - m3.CrossSection.batch_boolean(H_, m3.OpType.Add)


def _upright(cs, y0, y1, name, mat, node):
    """A shape in x and z, from y0 to y1."""
    V, T = arrays(cs.extrude(y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0]))
    return part(name, mat, V, T, 30, node)


FREE = 1.9                                                              # so many times ``k`` ahead of its hinge the ladder is only two arms: the suction pipe comes up between them


def pipe_low(p) -> float:
    """How far under the ladder's middle its suction pipe runs."""
    r = p.pipe + .02
    return -(.62 * p.k + r + .06) if p.length >= TUBE else -(.52 * p.k + r + .10)


def ladder(p, node, spin, pumped) -> tuple:
    """(parts, where the hoist's ropes hold it from the hinge, the wheels of its side wires [(x, y, z)]) – ``p`` = the ``Plan``; ``pumped``: a pump stands in it."""
    L, R, k, rp = p.ladder, p.cutter, p.k, p.pipe + .02
    big, start = p.length >= TUBE, FREE * p.k
    g = p.gap - .10 * k - .06                                           # it has so much room to each side
    bar = min(.70 * k, g - .12) if big else .52 * k + .05                # (two short pins: the pipe goes through between them)
    out = [across("LADDER HINGE", "steel", 0, *sorted((s * (bar - .055), s * (p.gap + .12))), 0, .13 * k, node) for s in (-1, 1)]
    head = L - .72 * R                                                   # where the shaft comes out of it
    out += [q.moved(t=(L, 0, 0), node=spin) for q in cutter(R, spin)]
    out.append(D.cyl("CUTTER SHAFT", "steel", (head - .5, 0, 0), (L + .1 * R, 0, 0), .20 * R, 18, spin))
    hold = float(np.clip((frame_line(p)[2] + .9 * k - p.hinge[0]) / L, .45, .80)) * L       # under the frame's head, a little ahead
    if K.light():
        h = .62 * k if big else .46 * k
        out += [PL.slab("LADDER", W, 0, head, -.6 * h, .6 * h, -h, h, 0, node), D.cyl("SUCTION PIPE", W, (0, 0, -h - rp), (head - .4, 0, -h - rp), rp, 6, node)]
        return out, (hold, 0.0, h + .3 * k), [(head - 1.2 * R, s * g, 0.0) for s in (-1, 1)]
    if big:
        wide, h0, zb = min(.70 * k, g - .12), 1.42 * k, -.62 * k
        a = head - 1.9 * R
        web = _web(.10 * k, a + .30 * k, h0, 1.0 * k, zb)
        for s in (-1, 1):
            out.append(_upright(web, s * wide - .035, s * wide + .035, "LADDER PLATE", W, node))
        xs = np.linspace(.10 * k, a + .30 * k, 2)
        out += [across("LADDER BOSS", W, 0, s * wide - .035, s * wide + .035, 0, .45 * k, node, 30) for s in (-1, 1)] + [across("LADDER BOSS", C, 0, s * (wide + .04) - .10, s * (wide + .04) + .10, 0, .25 * k, node, 24) for s in (-1, 1)]
        out += [PL.slab("LADDER BOSS", W, 0, .3 * k, s * wide - .035, s * wide + .035, -.44 * k, .44 * k, 0, node) for s in (-1, 1)]
        for z in (zb + .03, zb + h0 - .03):                              # flanges on the plates' edges, four of them, stand out a little
            out += [PL.slab("LADDER FLANGE", W, xs[0], xs[0] + .82 * (xs[1] - xs[0]), s * wide - .14, s * wide + .14, z - .03, z + .03, .005, node) for s in (-1, 1)]
        x_e = xs[0] + .82 * (xs[1] - xs[0])
        out += [PL.slab("LADDER PLATE", W, start, x_e, -wide, wide, z - .02, z + .02, 0, node) for z in (zb + .03, zb + h0 - .03)] + [PL.slab("LADDER FRAME", W, start, start + .04, -wide, wide, zb + .04, zb + h0 - .04, 0, node)]
        xj = .60 * a                                                    # bolted together there; before its head a cover that slopes to both ends
        out += [PL.slab("LADDER JOINT", W, xj + e * .05 - .03, xj + e * .05 + .03, -wide - .17, wide + .17, zb - .10, zb + h0 + .10, .01, node) for e in (-1, 1)]
        out += [D.cyl("JOINT BOLT", "steel", (xj - .13, s * (wide + .11), z), (xj + .13, s * (wide + .11), z), .035, 6, node) for s in (-1, 1) for z in np.linspace(zb + .02, zb + h0 - .02, 0 if PL.plain() else 8)]
        z_ = zb + h0 - .01
        out.append(K.side("LADDER COVER", W, [(a - 3.2 * k, z_), (a - 2.3 * k, z_ + .40 * k), (a - .7 * k, z_ + .40 * k), (a + .25 * k, zb + 1.02 * k), (a - .3 * k, z_ - .30 * k)], -wide + .06, wide - .06, node))
        # its head: a casting that narrows to the shaft's bearing
        out.append(D.beam("LADDER HEAD", W, (a, 0, zb + .5 * h0), (head, 0, 0), 2 * wide - .02, h0 * .96, (0, 1, 0), node, 1.05 * R, .92 * R))
        out += [D.ring("LADDER BEARING", C, head - .04, 0, 0, .50 * R, .10, node, 30)]
        low, top = zb - rp - .06, zb + h0
        out += [PL.slab("PIPE HANGER", W, x - .06, x + .06, -.42 * k, .42 * k, low - .02, zb + .04, .01, node) for x in np.arange(start + .6, a, 2.9 if not PL.plain() else 5.8)]
        x_p = max(.20 * L, 3.3 * k)
        if pumped:                                                      # the pump low in it: its house stands out below, its motor behind it
            out += [across("LADDER PUMP", W, x_p, -.34 * k, .34 * k, low + .10, 1.02 * k, node, 36), across("LADDER PUMP LID", C, x_p, .32 * k, .46 * k, low + .10, .66 * k, node, 30)]
            out += [across("PUMP BOLT", "steel", x_p + .86 * k * math.cos(t), .33 * k, .40 * k, low + .10 + .86 * k * math.sin(t), .04 * k, node, 6) for t in np.arange(0 if PL.plain() else 14) * math.pi / 7]
    else:
        wide = .52 * k + .05                                            # the tube's radius
        a, zb, h0 = head - 1.75 * R, -wide, 2 * wide
        out.append(D.cyl("LADDER", W, (start, 0, 0), (a, 0, 0), wide, 34, node))
        out.append(F.outward(F.revolve("LADDER HEAD", W, [(0, a), (wide, a), (wide * 1.12, a + .05), (wide * 1.12, a + .20), (.50 * R, head - .05), (0, head - .05)], D.few(34), "x", 30)).moved(node=node))
        out += [D.ring("LADDER BEARING", C, head - .05, 0, 0, .56 * R, .08, node, 30)]
        n = 0 if PL.plain() else 9                                      # openings in the head's cone, where the water runs in and out
        slope = E([head - .05 - a - .2, .50 * R - wide * 1.12])
        for row, q in enumerate((.28, .60)):
            c = E([a + .20, wide * 1.12]) + slope * q
            m = E([-slope[1], slope[0]]) / np.linalg.norm(slope)
            for t in (np.arange(n) + .5 * row) * 2 * math.pi / max(1, n):
                e = E([0, math.cos(t), math.sin(t)])
                o = E([c[0], 0, 0]) + e * c[1]
                d = E([m[0], 0, 0]) + e * m[1]
                out.append(D.cyl("HEAD OPENING", "dark", o - d * .03, o + d * .006, .075 * R / .8 * (1 - .25 * row), 14, node))
        out += [D.ring("LADDER FLANGE", W, x, 0, 0, wide * 1.13, .035, node, 34) for x in np.linspace(start + .04, a - .1, max(2, round(a / 6.5)) + 1)]
        # its hinge: two arms from the tube to the shaft
        out += [PL.slab("LADDER ARM", W, -.24 * k, start + 1.1 * k, s * (wide + .02) - .05, s * (wide + .02) + .05, -.26 * k, .26 * k, .03, node) for s in (-1, 1)] + [across("LADDER BOSS", C, 0, s * (wide + .03) - .06, s * (wide + .03) + .06, 0, .25 * k, node, 24) for s in (-1, 1)]
        low, top = -wide - rp - .05, wide
        out += [PL.slab("PIPE HANGER", W, x - .05, x + .05, -.36 * k, .36 * k, low - .02, -wide * .8, .01, node) for x in np.arange(start + .5, a, 2.6 if not PL.plain() else 5.2)]
    # ---- the suction pipe below: from the mouth behind the cutter's ring; between the arms it comes up to a ball right in the line of the hinge, so the hose behind it stays on when the ladder swings
    mouth = E([head - .10 * R, 0, -.58 * R])
    line = D.bend([(0, 0, 0), (1.50 * k, 0, low), (a - .3, 0, low), (a + .75 * R, 0, max(low, mouth[2] - .02)), tuple(mouth)], 1.2 * k, 4)
    out.append(D.tube("SUCTION PIPE", W, line, rp, 28, node))
    out.append(F.outward(F.revolve("PIPE BALL", W, [(rp * 1.14 * math.cos(t), rp * 1.14 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 7 if PL.plain() else 13)], D.few(28), "y", 40)).moved(node=node))
    out += [D.ring("PIPE FLANGE", W, x, 0, low, rp * 1.32, .05, node, 24) for x in np.linspace(start + .06, a - .9, max(2, round(a / 5)) + 1)]
    # ---- on its back: a walk of grating, lines of oil and water, the block of its hoist
    out += [PL.slab("LADDER WALK", "gear", start + .1, a - (3.3 * k if big else .1), -.30 * k, .30 * k, top + .10, top + .14, 0, node)] + [PL.slab("LADDER WALK FOOT", W, x - .03, x + .03, -.28 * k, .28 * k, top - .16, top + .10, 0, node) for x in np.arange(start + .3, a - (3.3 * k if big else .1), 2.0 if not PL.plain() else 4.0)]
    if not PL.plain():
        e_ = a - (3.4 * k if big else .55)                              # oil lines: from the line of the hinge up its arm, along its back, into its head
        for s in (-1, 1):
            for j in range(2):
                y, z = s * (.36 * k + .07 * j), top + .05 - (.05 * j if not big else 0)
                y0 = s * (bar + .20 + .06 * j)
                out.append(D.tube("OIL PIPE", "steel", D.bend([(0, y0, 0), (start * .55, y0, .05), (start + .1, y0, top * .8), (start + .55, y, z), (e_, y, z), (e_ + .16, y, z - .30)], .12, 3), .026, 6, node))
        out += [PL.slab("PIPE CLIP", "steel", x - .02, x + .02, s * .33 * k - .02, s * .33 * k + .22, top - .02, top + .09, 0, node) for x in np.arange(start + .3, e_ - .2, 2.0) for s in (1,)]
    hz = top + .62 * k
    out += [K.side("HOIST LUG", C, [(hold - .55 * k, top - .12), (hold + .55 * k, top - .12), (hold + .18 * k, hz + .16 * k), (hold - .18 * k, hz + .16 * k)], y - .035, y + .035, node) for y in (-.42 * k, .42 * k)]
    out += [across("HOIST PIN", "steel", hold, -.50 * k, .50 * k, hz, .08 * k, node, 14)] + [q for y in (-.20 * k, .20 * k) for q in D.wheel(hold, y, hz, .36 * k, .05 * k, node, "y", "gear")]
    # ---- the wheels of its side wires: a box on each side behind the head, the wheel lies in it
    wires = []
    xw = a - .35 * R
    for s in (-1, 1):
        if big:                                                         # a large wheel upright on its side, a guard round half of it
            y = s * (wide + .34 * k)
            out += [across("SIDE WHEEL", C, xw, y - .06 * k, y + .06 * k, 0, .74 * k, node, 34), *[across("SIDE WHEEL", C, xw, y + e * .06 * k, y + e * .12 * k, 0, .84 * k, node, 34) for e in (-1, 1)], across("SIDE WHEEL PIN", "steel", xw, *sorted((s * wide, y + s * .26 * k)), 0, .16 * k, node, 18)]
            out += [across("SIDE WHEEL HOLE", "dark", xw + .46 * k * math.cos(t), *sorted((y, y + s * .125 * k)), .46 * k * math.sin(t), .13 * k, node, 14) for t in np.arange(0 if PL.plain() else 6) * math.pi / 3]
            wires.append((xw, y, 0.0))
            continue
        y = s * (g - .20 * k)
        out += [PL.slab("SIDE WIRE BOX", C, xw - .46 * k, xw + .46 * k, *sorted((s * wide * .80, s * g)), z - .035, z + .035, .01, node) for z in (-.17 * k, .17 * k)]
        out += [PL.slab("SIDE WIRE BOX", C, xw - .46 * k, xw - .38 * k, *sorted((s * wide * .80, s * g)), -.17 * k, .17 * k, .01, node), D.cyl("SHEAVE", "gear", (xw + .04 * k, y, -.09 * k), (xw + .04 * k, y, .09 * k), .30 * k, 26, node), D.cyl("SHEAVE PIN", "steel", (xw + .04 * k, y, -.24 * k), (xw + .04 * k, y, .24 * k), .07 * k, 12, node)]
        wires.append((xw, s * g, 0.0))
    return out, (hold, 0.0, hz), wires


def frame_line(p) -> tuple:
    """(y of its feet, y of its legs at the head, how far it leans out over the bow, its height, its legs' radius, x of its feet, x where its stays are fast)"""
    k, big = p.k, p.length >= TUBE
    r = (.27 if not big else .37) * k
    y0 = p.gap + (.5 if p.arm < 2.4 else .37) * p.arm
    return y0, min(y0, max(.80 * p.gap, 1.05 * k)), min((5.6 if big else 5.4) * k, .78 * p.ladder + p.hinge[0] - .9 * k), p.head, r, -(1.0 if not big else 4.9) * k, max(-p.slot + .5, -(13.0 if big else 10.5) * k)


def frame(p, node="body") -> tuple:
    """The frame over the ladder: (parts, where the hoist's ropes leave its head). Two tubes on hinges on the arms of her deck lean far out over the bow to a cross tube with the hoist's wheels,
    one tie between them; wires from its head back to her deck keep it up."""
    k = p.k
    y0, yh, lean, H, r, x0, back = frame_line(p)
    head = E([lean, 0, H])
    out = []
    n = 10 if K.light() else 24
    for s in (-1, 1):
        a, b = E([x0, s * y0, .42 * k]), E([lean, s * yh, H])
        u = (b - a) / np.linalg.norm(b - a)
        out.append(D.tube("FRAME LEG", C, [a, b], r, 24, node))
        out += [PL.slab("FRAME FOOT", C, x0 - .75 * k, x0 + .75 * k, s * y0 - 1.65 * r, s * y0 + 1.65 * r, 0, .06, .01), D.cyl("FRAME PIN", "steel", (x0, s * y0 - 1.6 * r, .42 * k), (x0, s * y0 + 1.6 * r, .42 * k), .11 * k, 14)]
        if K.light():
            continue
        out += [K.side("FRAME EAR", C, [(x0 - .55 * k, .04), (x0 + .55 * k, .04), (x0 + .22 * k, .68 * k), (x0 - .22 * k, .68 * k)], s * y0 + g * 1.38 * r - .035, s * y0 + g * 1.38 * r + .035) for g in (-1, 1)]
        out += [D.cyl("FRAME COLLAR", C, a + u * t, a + u * (t + .10), r * 1.16, 24, node) for t in (.95 * k, np.linalg.norm(b - a) - 1.5 * k)]
        w = E([back, s * (y0 + .25 * k), .28 * k])
        top = head + [-.15 * k, s * (yh + .55 * k), .30 * k]
        out += [D.tube("FRAME WIRE", "black", [w + [0, g * .10 * k, 0], top + [0, g * .10 * k, 0]], .028 * k + .008, 6, node) for g in ((-1, 1) if p.length >= TUBE else (0,))]
        out += [PL.slab("STAY FOOT", C, back - .40 * k, back + .40 * k, w[1] - .26 * k, w[1] + .26 * k, 0, .05, .01), K.side("STAY EAR", C, [(back - .30 * k, .03), (back + .30 * k, .03), (back + .14 * k, .42 * k), (back - .06 * k, .42 * k)], w[1] - .04, w[1] + .04), PL.slab("STAY LUG", C, top[0] - .16 * k, top[0] + .16 * k, top[1] - .16 * k, top[1] + .16 * k, H + .05 * k, H + .40 * k, .02, node)]
        if not PL.plain():
            o = E([-u[2], 0, u[0]]) * (r + .16)                         # a ladder on the back of each leg
            out += [q.moved(node=node) for q in F.ladder(a + u * 1.2 * k + o, b - u * 1.6 * k + o, .34, "workgear")]
    over = yh + .85 * k
    out.append(D.cyl("FRAME HEAD", C, (lean, -over, H), (lean, over, H), r * 1.22, n, node))
    if K.light():
        return out, head + [.10 * k, 0, -.62 * k]
    out += [D.cyl("FRAME HEAD", C, (lean, s * over, H), (lean, s * (over + .05), H), r * 1.32, n, node) for s in (-1, 1)]
    t = .42
    q = E([x0 + (lean - x0) * t, y0 + (yh - y0) * t, .42 * k + (H - .42 * k) * t])
    out += [D.tube("FRAME TIE", C, [q * [1, -1, 1], q], r * .80, 20, node)] + [D.cyl("FRAME COLLAR", C, q * [1, s, 1] - [0, s * (r + .02), 0], q * [1, s, 1] - [0, s * (r + .14), 0], r * 1.05, 20, node) for s in (-1, 1)]
    out += [m for y in (-.20 * k, .20 * k) for m in D.wheel(lean + .10 * k, y, H - .62 * k, .42 * k, .05 * k, node, "y", "gear")]
    out += [K.side("SHEAVE CHEEK", C, [(lean - .34 * k, H), (lean + .46 * k, H), (lean + .30 * k, H - .84 * k), (lean - .10 * k, H - .84 * k)], y - .03, y + .03, node) for y in (-.40 * k, 0.0, .40 * k)]
    out += [across("SHEAVE PIN", "steel", lean + .10 * k, -.46 * k, .46 * k, H - .62 * k, .07 * k, node, 12)]
    return out, head + [.10 * k, 0, -.62 * k]


def spud(r, long, node) -> list:
    """A spud from its point at (0, 0, 0) up: a tube, a point, a lighter top with holes for a pin."""
    n = 10 if K.light() else 32
    tip = 1.5 * r
    out = [F.outward(F.revolve("SPUD", "worn", [(0, 0), (.24 * r, .04), (r, tip), (r, long - 2.4 * r), (0, long - 2.4 * r)], D.few(n), "z", 30)).moved(node=node)]
    out += [D.cyl("SPUD PAINT", "black", (0, 0, .52 * long), (0, 0, long - 2.4 * r - .01), r + .003, n, node)]       # (the ground never gets there: her paint is still on it)
    out += [D.cyl("SPUD TOP", "white", (0, 0, long - 2.4 * r - .02), (0, 0, long), r * 1.002, n, node)]
    if not K.light():
        out += [across("SPUD HOLE", "dark", 0, -r - .006, r + .006, z, .16 * r + .02, node, 16) for z in np.arange(long - 4.0 * r, long * .55, -5.0 * r)]
        out += [D.cyl("SPUD EDGE", "steel", (0, 0, long - .04), (0, 0, long + .03), r * 1.06, n, node)]
    return out


def laps(x, y, k, laps_=15) -> list:
    """The rope on a winch of ``dredge_gear.hoist_winch``, lap beside lap."""
    r, half, z = .76 * k, .90 * k, 1.12 * k
    q = half / laps_
    prof = [p for i in range(laps_) for p in ((r + .004, -half + 2 * i * q), (r + q * .8, -half + (2 * i + .5) * q), (r + q * .8, -half + (2 * i + 1.5) * q))]
    return [F.outward(F.revolve("WINCH ROPE", "rusty", [(r - .06, -half), *prof, (r - .06, half)], 34, "y", 25)).moved(t=(x, y, z))]


def stand(x, y, z, r, k, foot=0.0) -> list:
    """What carries a pipe over her deck: a broad plate across it, narrow under the pipe, with a rib, on a foot, a strap over the pipe. ``z`` = the pipe's middle, ``r`` its radius."""
    w, u, zt = .30 * k + .06, r * .80, z - .62 * r
    P = m3.CrossSection([ccw([(y - w, foot), (y + w, foot), (y + u, zt), (y - u, zt)])]) - m3.CrossSection.circle(r + .004, 40 if not PL.plain() else 20).translate((y, z))
    V, T = arrays(P.extrude(.05).transform(E([[0, 0, 1.0, x - .025], [1.0, 0, 0, 0], [0, 1.0, 0, 0]])))
    out = [part("PIPE STAND", "funnel", V, T, 30), K.side("PIPE STAND", "funnel", [(x - .20 * k, foot), (x + .20 * k, foot), (x + .05, z - r - .03), (x - .05, z - r - .03)], y - .02, y + .02), PL.slab("STAND FOOT", "funnel", x - .24 * k, x + .24 * k, y - w - .05, y + w + .05, foot, foot + .03, 0)]
    return out + ([] if PL.plain() else [D.tube("PIPE STRAP", "steel", [(x, y + (r + .014) * math.cos(t), z + (r + .014) * math.sin(t)) for t in np.linspace(-.5, math.pi + .5, 13)], .022, 5)])


def rail(path, node="body", h=1.05) -> list:
    """The rail of a working pontoon: slim posts with two wires, along [(x, y, z)] corners."""
    if K.light():
        return []
    P, out, done = [E(p, float) for p in path], [], set()
    for a, b in zip(P, P[1:]):
        n = max(1, math.ceil(float(np.linalg.norm(b - a)) / 1.55))
        for q in (a + (b - a) * i / n for i in range(n + 1)):
            key = tuple(q.round(3))
            if key not in done:
                done.add(key)
                out.append(D.cyl("RAIL POST", "funnel", q, q + [0, 0, h], .024, 8, node))
    return out + [D.tube("RAIL WIRE", "rail", [p + [0, 0, z] for p in P], .010, 5, node) for z in (.55, h - .02)]
