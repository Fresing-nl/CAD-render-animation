"""What a dredger with a cutter works with (task 0890e3; no Blender): the ladder with its cutter head, suction pipe and pump, the frame that lifts it, its winches, spuds. Metres.

The ladder is drawn level, its hinge at (0, 0, 0), its cutter ahead along +x; who uses it turns it down. Two kinds: a thick tube on a small one, a box of plates with openings on a large one."""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from . import cutter_head as CH, dredge_gear as D, fit as F, plain as PL, reeve as RV, ship_kit as K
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


def saddle(x, y, z, r, half, top, node) -> list:
    """What a pipe hangs in: a plate over it with a round bed, lined with rubber, a strap under it. ``z`` = the pipe's middle, ``half`` = half its breadth, ``top`` = where it is welded on."""
    n = 14 if PL.plain() else 30
    P = m3.CrossSection([ccw([(y - half, z), (y + half, z), (y + half * .8, top), (y - half * .8, top)])]) - m3.CrossSection.circle(r + .012, n).translate((y, z))
    V, T = arrays(P.extrude(.12).transform(E([[0, 0, 1.0, x - .06], [1.0, 0, 0, 0], [0, 1.0, 0, 0]])))
    out = [part("PIPE HANGER", W, V, T, 30, node)]
    if not PL.plain():
        t = np.linspace(math.pi, 2 * math.pi, 9)
        out += [D.tube("PIPE STRAP", "steel", [(x, y + half - .02, z + .05), *[(x, y - (r + .02) * math.cos(a), z + (r + .02) * math.sin(a)) for a in t[::-1]][::-1][::-1], (x, y - half + .02, z + .05)], .020, 5, node)]
        out += [D.cyl("STRAP BOLT", "steel", (x, y + g * (half - .03), z - .04), (x, y + g * (half - .03), z + .10), .022, 6, node) for g in (-1, 1)]
    return out


def oil_lanes(p) -> tuple:
    """How far from the middle the oil lines of the ladder pass the line of its hinge, on each side: between its arm and the side wire's wheel."""
    a = (min(.70 * p.k, p.gap - .10 * p.k - .18) + .04 + .10) if p.length >= TUBE else .52 * p.k + .05 + .03 + .06
    b = CH.lane(p) - .06 * p.k - .02
    return a + (b - a) * .27, a + (b - a) * .73


def oil_joint(p) -> float:
    """The radius of the sleeves on the hinge's pins the oil goes through: one half stands still, one turns with the ladder."""
    return .13 * p.k + .055


def ladder(p, node, spin, pumped, aims=(None, None), walk=True) -> tuple:
    """(parts, the hoist's pin in the ladder: where it lies from the hinge, [the side wires' points from their blocks on]) – ``p`` = the ``Plan``; ``pumped``: a pump stands in it; ``aims`` = where the
    side wires go to, starboard and port (None: made fast on the ladder); ``walk``: the rails along its walk stand up."""
    L, R, k, rp = p.ladder, p.cutter, p.k, p.pipe + .02
    big, start = p.length >= TUBE, FREE * p.k
    g = p.gap - .10 * k - .06                                           # it has so much room to each side
    bar = min(.70 * k, g - .12) if big else .52 * k + .05                # (two short pins: the pipe goes through between them)
    out = [across("LADDER HINGE", "steel", 0, *sorted((s * (bar - .055), s * (p.gap + .12))), 0, .13 * k, node) for s in (-1, 1)]
    head = L - .72 * R                                                   # where the shaft comes out of it
    out += [q.moved(t=(L, 0, 0), node=spin) for q in CH.cutter(R, spin)]
    hold = float(np.clip((frame_line(p)[2] + .9 * k - p.hinge[0]) / L, .45, .80)) * L       # under the frame's head, a little ahead
    blocks = [CH.side_block(p, s, aim, node) for s, aim in zip((-1, 1), aims)]
    wires = [b[1] for b in blocks]
    out += [q for b in blocks for q in b[0]]
    if K.light():
        h = .62 * k if big else .46 * k
        low = pipe_low(p)
        out += CH.shaft(R, L, head - .5, node, spin)
        out += [PL.slab("LADDER", W, 0, head, -.6 * h, .6 * h, -h, h, 0, node), D.cyl("SUCTION PIPE", W, (.6 * k, 0, low), (L - .6 * R, 0, max(low, -.6 * R)), rp, 6, node)]
        return out + (CH.pump(p, low, node)[0] if pumped else []), (hold, 0.0, h + .3 * k), wires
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
        x_c = a - 1.62 * R                                               # from here on a cover over what turns the cutter; behind it the bay is open to the oil motors
        bays = [(start, x_e)]
        if pumped:                                                      # and under the pump the bottom is open
            xp, _z, rq = CH.pump_place(p)
            bays = [(start, xp - 1.2 * k), (xp + .9 * k, x_e)]
        out += [PL.slab("LADDER PLATE", W, x0, x1, -wide, wide, zb + .01, zb + .05, 0, node) for x0, x1 in bays] + [PL.slab("LADDER PLATE", W, start, x_e, -wide, wide, zb + h0 - .05, zb + h0 - .01, 0, node), PL.slab("LADDER FRAME", W, start, start + .04, -wide, wide, zb + .04, zb + h0 - .04, 0, node),
                PL.slab("LADDER FRAME", W, x_e - .04, x_e, -wide, wide, zb + .04, zb + h0 - .04, 0, node)]
        xj = .60 * a                                                    # bolted together there: a flange on each half, all round
        for e in (-1, 1):
            x0, x1 = xj + e * .035 - .03, xj + e * .035 + .03
            out += [PL.slab("LADDER JOINT", W, x0, x1, *sorted((s * (wide - .02), s * (wide + .17))), zb - .10, zb + h0 + .10, .005, node) for s in (-1, 1)] + [PL.slab("LADDER JOINT", W, x0, x1, -wide - .17, wide + .17, z - .08, z + .08, .005, node) for z in (zb - .02, zb + h0 + .02)]
        out += [D.cyl("JOINT BOLT", "steel", (xj - .13, s * (wide + .11), z), (xj + .13, s * (wide + .11), z), .035, 6, node) for s in (-1, 1) for z in np.linspace(zb + .02, zb + h0 - .02, 0 if PL.plain() else 8)]
        z_ = zb + h0 - .01
        out.append(K.side("LADDER COVER", W, [(x_c, z_ - .25 * k), (x_c, z_ + .34 * k), (x_c + .12 * k, z_ + .40 * k), (a - .7 * k, z_ + .40 * k), (a + .25 * k, zb + 1.02 * k), (a - .3 * k, z_ - .30 * k)], -wide + .06, wide - .06, node))
        out += CH.drive(R, a - .30 * k, wide, node)
        # its head: a casting that narrows to the shaft's bearing
        out.append(D.beam("LADDER HEAD", W, (a, 0, zb + .5 * h0), (head - .16 * R, 0, 0), 2 * wide - .02, h0 * .96, (0, 1, 0), node, 1.05 * R, .92 * R))
        out += CH.shaft(R, L, head - .20 * R, node, spin)
        low, top = zb - rp - .06, zb + h0
        side = wide
    else:
        wide = .52 * k + .05                                            # the tube's radius
        a, zb, h0 = head - 1.75 * R, -wide, 2 * wide
        out.append(D.cyl("LADDER", W, (start, 0, 0), (a, 0, 0), wide, 34, node))
        out.append(F.outward(F.revolve("LADDER HEAD", W, [(0, a), (wide, a), (wide * 1.12, a + .05), (wide * 1.12, a + .20), (.50 * R, head - .18 * R), (0, head - .18 * R)], D.few(34), "x", 30)).moved(node=node))
        out += CH.shaft(R, L, head - .20 * R, node, spin)
        n = 0 if PL.plain() else 9                                      # openings in the head's cone, where the water runs in and out
        slope = E([head - .18 * R - a - .2, .50 * R - wide * 1.12])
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
        side = .84 * wide
    # ---- the suction pipe below: from its mouth inside the cutter's ring; between the arms it comes up to a ball right in the line of the hinge, so the hose behind it stays on when the ladder swings
    out += CH.mouth(R, L, rp, node)
    zm = max(low, -.60 * R)
    fore = [(a - .45, 0, low), (a + .70 * R, 0, zm), (L - 1.11 * R, 0, zm)]
    if pumped:                                                          # into the eye of the pump, out of its side, past its motor
        xp, zp, _r = CH.pump_place(p)
        got, way = CH.pump(p, low, node)
        out += got
        lines = [[(xp + .52 * k, 0, zp), (xp + 1.6 * k, 0, zp), (xp + 3.4 * k, 0, low), *fore], way]
        clear = (xp - 3.0 * k, xp + 1.5 * k)
    else:
        lines, clear = [[(0, 0, 0), (1.50 * k, 0, low), *fore]], (0, 0)
    out += [D.tube("SUCTION PIPE", W, D.bend(q, max(1.2 * k, 1.75 * rp), 5), rp, 28, node) for q in lines]
    out.append(F.outward(F.revolve("PIPE BALL", W, [(rp * 1.14 * math.cos(t), rp * 1.14 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 7 if PL.plain() else 13)], D.few(28), "y", 40)).moved(node=node))
    xs_ = [x for x in np.arange(start + .6, a - .3, 5.8 if PL.plain() else 2.9) if not clear[0] < x < clear[1]]
    out += [q for x in xs_ for q in saddle(x, 0, low, rp, rp + .09, zb + .04 if big else -wide * .92, node)]
    out += [D.ring("PIPE FLANGE", W, x + g, 0, low, rp * 1.32, .03, node, 24) for x in np.linspace(start + .16, a - .9, max(2, round(a / 5)) + 1) if not clear[0] < x < clear[1] and all(abs(x - q) > .16 for q in xs_) for g in ((-.03, .03) if not PL.plain() else (0,))]
    # ---- on its back: a walk of grating with rails that fold down, lines of oil and water, the block of its hoist
    xw1 = x_c - 1.9 * R if big else a - .1
    out += [PL.slab("LADDER WALK", "gear", start + .1, xw1, -.30 * k, .30 * k, top + .10, top + .14, 0, node)] + [PL.slab("LADDER WALK FOOT", W, x - .03, x + .03, -.28 * k, .28 * k, top - .16, top + .10, 0, node) for x in np.arange(start + .3, xw1, 2.0 if not PL.plain() else 4.0)]
    out += [] if PL.plain() else [PL.slab("LADDER WALK", "dark", x - .012, x + .012, -.29 * k, .29 * k, top + .14, top + .143, 0, node) for x in np.arange(start + .4, xw1 - .1, .9)]
    if walk:
        for x0, x1 in ((start + .5, hold - 1.1 * k), (hold + 1.1 * k, xw1 - .1)):
            if x1 - x0 > 1.5:
                out += [q for s in (-1, 1) for q in rail([(x0, s * .33 * k, top + .08), (x1, s * .33 * k, top + .08)], node)] + [PL.slab("TOE PLATE", "yellow", x0, x1, s * .33 * k - .008, s * .33 * k + .008, top + .10, top + .22, 0, node) for s in (-1, 1)]
    if not PL.plain():                                                  # oil lines: from sleeves on the hinge's pins up its arm, along its back, into its head
        e_ = x_c - 1.5 * R if big else a - .55
        y9 = side - .10 if big else .40 * k
        for s in (-1, 1):
            for j, y0 in enumerate(oil_lanes(p)):                       # (what turns with the ladder is the outer half of each sleeve)
                y, z = s * (y9 - .10 * (1 - j)), top + .055 - (.07 * k if not big else 0)
                y0 *= s
                q = oil_joint(p)
                out.append(across("OIL SLEEVE", "steel", 0, *sorted((y0, y0 + s * .028)), 0, q, node, 16))
                rm = min(.50 * R, wide - .14)                           # (on a large one to the back of the oil motor on its side, on a small one into its head)
                xm = a - .30 * k - 1.66 * R
                last = [(xm - .25, y, z), (xm, s * (.44 * rm + .05 * (2 * j - 1)), z - .10), (xm, s * (.44 * rm + .05 * (2 * j - 1)), .05 + .36 * rm)] if big else [(e_, y, z), (e_ + .25, y * .8, z - .32)]
                out.append(D.tube("OIL PIPE", "steel", D.bend([(q - .02, y0 + s * .014, 0), (start * .62, y0 + s * .014, .05), (start + .1, y0 + s * .014, top * .8), (start + .75, y, z), *last], .12, 3), .013, 6, node))
            out += [PL.slab("PIPE CLIP", "steel", x - .02, x + .02, *sorted((s * (y9 - .15), s * (y9 + .05))), top - (.12 * k if not big else .01), z + .020, 0, node) for x in np.arange(start + 1.0, e_ - .2, 2.0)]
        if big:                                                         # on the outside of its plate a tray with the armoured cables, on the other side the water for the bearing
            z = zb + .74 * h0
            x1 = xp - 1.0 * k if pumped else x_e - .2
            out += [PL.slab("CABLE TRAY", "alu", start + .3, x1, side + .03, side + .13, z - .015, z, 0, node)] + [D.tube("ARMOURED CABLE", "black", [(start + .3, side + q, z + r), (x1, side + q, z + r), *([(x1 + .1, side + q, z - .4), (x1 + .12, side + q, zb - .30), (x1 - .2, side - .24, zb - .30)] if pumped and r > .02 else [])], r, 7, node) for q, r in ((.06, .026), (.105, .014))]
            out += [D.tube("WATER PIPE", "funnel", [(start + .3, -side - .07, z), (a - .3, -side - .07, z), (a, -side + .10, z - .1)], .022, 6, node)] + [PL.slab("PIPE CLIP", "steel", x - .02, x + .02, *sorted((s * (side + .01), s * (side + .14))), z - .05, z - .015, 0, node) for x in np.arange(start + .6, x1, 2.0) for s in (-1, 1)]
    out += CH.guides(p, side, node)
    hz = top + .62 * k
    out += [K.side("HOIST LUG", C, [(hold - .55 * k, top - .12), (hold + .55 * k, top - .12), (hold + .18 * k, hz + .16 * k), (hold - .18 * k, hz + .16 * k)], y - .035, y + .035, node) for y in (-.42 * k, .42 * k)]
    out += [across("HOIST PIN", "steel", hold, -.62 * k, .62 * k, hz, .08 * k, node, 14)] + [q for y in LOWER for q in RV.sheave((hold, y * k, hz), (0, 1, 0), .36 * k, HOIST, .055 * k, node)]
    return out, (hold, 0.0, hz), wires


HOIST = .022                                                            # the radius of the ladder's rope
UPPER, LOWER = (.24, -.08), (.08, -.24)                                 # where its wheels stand across the ship, at the frame and at the ladder: the rope changes over on its long way between them


def G_PIN(name, at, half, r, node="body"):
    return across(name, "steel", at[0], at[1] - half, at[1] + half, at[2], r, node, 12)


def head_wheel(p) -> float:
    """The radius of the hoist's wheels in the frame's head, to the middle of the rope."""
    return .42 * p.k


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
        out += [PL.slab("FOOT RIB", C, x0 + g * .34 * k - .012, x0 + g * .34 * k + .012, *sorted((s * y0 + e * (1.38 * r + .03), s * y0 + e * (1.38 * r + .03 + .22 * k))), .05, .26 * k, 0) for g in (-1, 1) for e in (-1, 1)]
        out += [] if PL.plain() else [D.cyl("FOOT BOLT", "steel", (x0 + g * .64 * k, s * y0 + e * 1.42 * r, .05), (x0 + g * .64 * k, s * y0 + e * 1.42 * r, .10), .028, 6) for g in (-1, 1) for e in (-1, 0, 1)]
        out += [D.cyl("FRAME COLLAR", C, a + u * t, a + u * (t + .10), r * 1.16, 24, node) for t in (.95 * k, np.linalg.norm(b - a) - 1.5 * k)]
        # its stays: from a pin in an ear on her deck to a pin in a lug on its head, a socket at each end
        w = E([back, s * (y0 + .25 * k), .28 * k])
        top = head + [-.15 * k, s * (yh + .55 * k), r * 1.22 + .16 * k]
        g_ = (-1, 1) if p.length >= TUBE else (0,)
        rw = .022 * k + .006
        d = (top - w) / np.linalg.norm(top - w)
        for g in g_:
            o = E([0, g * .11 * k, 0])
            out += [D.tube("FRAME WIRE", "black", [w + o, top + o], rw, 6, node)] + RV.socket(w + o, d, rw) + RV.socket(top + o, -d, rw, node)
        half = .11 * k * len(g_) / 2 + .10 * k
        out += [G_PIN("STAY PIN", q, half, .045 * k, n_) for q, n_ in ((w, "body"), (top, node))]
        ys = (0,) if len(g_) > 1 else (-.075 * k, .075 * k)
        out += [PL.slab("STAY FOOT", C, back - .40 * k, back + .40 * k, w[1] - .26 * k, w[1] + .26 * k, 0, .05, .01)] + [K.side("STAY EAR", C, [(back - .30 * k, .03), (back + .30 * k, .03), (back + .12 * k, .40 * k), (back - .10 * k, .40 * k)], w[1] + y - .018, w[1] + y + .018) for y in ys]
        out += [K.side("STAY LUG", C, [(lean - .55 * k, H), (lean + .2 * k, H), (top[0] + .14 * k, top[2] + .12 * k), (top[0] - .14 * k, top[2] + .12 * k)], top[1] + y - .018, top[1] + y + .018, node) for y in ys]
        if not PL.plain():
            o = E([-u[2], 0, u[0]]) * (r + .16)                         # a ladder on the back of each leg
            out += [q.moved(node=node) for q in F.ladder(a + u * 1.2 * k + o, b - u * 1.6 * k + o, .34, "workgear")]
    over = yh + .85 * k
    out.append(D.cyl("FRAME HEAD", C, (lean, -over, H), (lean, over, H), r * 1.22, n, node))
    if K.light():
        return out, head + [.10 * k, 0, -.72 * k]
    out.append(PL.rbox("HEAD BOX", C, (.98 * k, 1.36 * k, .84 * k), (lean + .02 * k, 0, H - .02 * k), .03, 1, node))      # a box round its middle, where the wheels hang
    out += [D.cyl("FRAME HEAD", C, (lean, s * over, H), (lean, s * (over + .05), H), r * 1.32, n, node) for s in (-1, 1)]
    t = .42
    q = E([x0 + (lean - x0) * t, y0 + (yh - y0) * t, .42 * k + (H - .42 * k) * t])
    out += [D.tube("FRAME TIE", C, [q * [1, -1, 1], q], r * .80, 20, node)] + [D.cyl("FRAME COLLAR", C, q * [1, s, 1] - [0, s * (r + .02), 0], q * [1, s, 1] - [0, s * (r + .14), 0], r * 1.05, 20, node) for s in (-1, 1)]
    out += [q.moved(node=node) for q in head_platform(p)] if p.length >= TUBE else []
    x, z, rw = lean + .10 * k, H - .72 * k, head_wheel(p)
    out += [m for y in UPPER for m in RV.sheave((x, y * k, z), (0, 1, 0), rw, HOIST, .055 * k, node)]
    ch = [(lean - .42 * k, H), (lean + .56 * k, H), (x + .30 * k, z - .20 * k), (x + .10 * k, z - .52 * k), (x - .52 * k, z - .62 * k), (x - .54 * k, z - .30 * k)]
    out += [K.side("SHEAVE CHEEK", C, ch, y * k - .014 * k - .006, y * k + .014 * k + .006, node) for y in (-.32, -.16, .08, .32)]
    out += [across("SHEAVE PIN", "steel", x, -.37 * k, .37 * k, z, .07 * k, node, 14), across("DEAD END PIN", "steel", dead_end(p)[0], -.37 * k, -.11 * k, dead_end(p)[2], .035 * k, node, 10)]
    return out, E([x, 0, z])


def dead_end(p) -> tuple:
    """Where the hoist's rope is made fast on the frame's head, under its cheeks."""
    lean, H = frame_line(p)[2:4]
    return lean + .10 * p.k - .38 * p.k, LOWER[1] * p.k, H - (.72 + .44) * p.k


def hoist(p, drum, hold, whole) -> list:
    """The rope that lifts the ladder: off its drum, over the first wheel in the frame's head, round the first in the ladder, up again, down again, its end fast in the head: four parts carry the
    ladder. ``drum`` = (x, y, z, radius to the rope); ``hold`` = the pin in the ladder; ``whole`` False: only from the drum to the head."""
    k = p.k
    head = frame(p)[1] if K.light() else E([frame_line(p)[2] + .10 * k, 0, frame_line(p)[3] - .72 * k])
    rw = head_wheel(p)
    S = [(drum[0], drum[2], drum[1], drum[3], -1), (head[0], head[2], UPPER[0] * k, rw, -1)]
    if not whole:
        return RV.rope("HOIST ROPE", RV.plane(RV.path([*S, (head[0] + rw * 1.01, head[2] - rw, UPPER[0] * k, 0, 0)]))[:-1], HOIST)
    e = dead_end(p)
    S += [(hold[0], hold[2], LOWER[0] * k, .36 * k, -1), (head[0], head[2], UPPER[1] * k, rw, -1), (hold[0], hold[2], LOWER[1] * k, .36 * k, -1), (e[0], e[2], e[1], 0, 0)]
    P = RV.plane(RV.path(S))
    return RV.rope("HOIST ROPE", P, HOIST) + RV.socket(P[-1], P[-2] - P[-1], HOIST)


def spud(r, long, node) -> list:
    """A spud from its point at (0, 0, 0) up: a tube, a point, a lighter top with holes for a pin."""
    n = 10 if K.light() else 32
    tip = 1.5 * r
    out = [F.outward(F.revolve("SPUD", "worn", [(0, 0), (.24 * r, .04), (r, tip), (r, long - 2.4 * r), (0, long - 2.4 * r)], D.few(n), "z", 30)).moved(node=node)]
    out += [D.cyl("SPUD PAINT", "black", (0, 0, .52 * long), (0, 0, long - 2.4 * r - .01), r + .003, n, node)]       # (the ground never gets there: her paint is still on it)
    out += [D.cyl("SPUD TOP", "white", (0, 0, long - 2.4 * r - .02), (0, 0, long), r * 1.002, n, node)]
    if not K.light():                                                   # red bands on the white, two eyes to lift it out by, two tracks where the collars rub it bright
        h = min(.42, 2.4 * r)
        out += [D.cyl("SPUD BAND", "red", (0, 0, long - q * h - .16), (0, 0, long - q * h - .16 + .5 * h), r + .006, n, node) for q in (.55, 1.65)]
        out += [PL.slab("SPUD EYE", "steel", -.022, .022, *sorted((s * (r - .02), s * (r + .012))), long - .16, long - .02, .004, node) for s in (-1, 1)] + [D.tube("SPUD EYE", "steel", [(.05 * math.cos(t), s * .45 * r, long + .06 + .07 * math.sin(t)) for t in np.linspace(-.6, math.pi + .6, 9)], .016, 6, node) for s in (-1, 1)]
        out += [PL.slab("SPUD TRACK", "steel", *sorted((s * (r - .02), s * (r + .004))), -.12 * r, .12 * r, 2 * tip, .52 * long, 0, node) for s in (-1, 1)] if not PL.plain() else []
        out += [across("SPUD HOLE", "dark", 0, -r - .004, r + .004, z, .16 * r + .02, node, 16) for z in np.arange(long - 4.0 * r, long * .55, -5.0 * r)]
        out += [D.cyl("SPUD EDGE", "steel", (0, 0, long - .04), (0, 0, long + .03), r * 1.06, n, node)]
    return out


def laps(x, y, k, laps_=15) -> list:
    """The rope on a winch of ``dredge_gear.hoist_winch``, lap beside lap."""
    r, half, z = .76 * k, .90 * k, 1.12 * k
    q = half / laps_
    prof = [p for i in range(laps_) for p in ((r + .004, -half + 2 * i * q), (r + q * .8, -half + (2 * i + .5) * q), (r + q * .8, -half + (2 * i + 1.5) * q))]
    return [F.outward(F.revolve("WINCH ROPE", "rusty", [(r - .06, -half), *prof, (r - .06, half)], 34, "y", 25)).moved(t=(x, y, z))]


def winch_ends(x, y, k, way=1) -> list:
    """What else is on a winch of ``dredge_gear.hoist_winch``: a brake on the shaft's free end, ribs on the motor, the clamp that holds the rope's end at a flange."""
    z, xm, zm = 1.12 * k, x - way * 1.05 * k, .97 * k
    out = [across("BRAKE DISC", "steel", x, y + 1.245 * k, y + 1.285 * k, z, .44 * k, n=26), PL.slab("BRAKE CALIPER", "red", x - .17 * k, x + .17 * k, y + 1.20 * k, y + 1.355 * k, z + .27 * k, z + .52 * k, .01)]
    out += [across("MOTOR FIN", "gear", xm, y + q * k, y + (q + .03) * k, zm, .37 * k, n=20) for q in np.linspace(-.55, .22, 6)]
    out += [PL.slab("ROPE CLAMP", "steel", x - .13 * k, x + .13 * k, y + 1.0 * k - .002, y + 1.03 * k, z + .36 * k, z + .50 * k, .004)] + [across("CLAMP BOLT", "steel", x + g * .07 * k, y + 1.0 * k, y + 1.06 * k, z + .43 * k, .025 * k, n=8) for g in (-1, 1)]
    return out


def valves(x0, y, k) -> list:
    """The block of valves that feeds the winches, over the oil pipes behind them: levers with blue handles, two gauges under hoops, a short pipe down to each line."""
    b = .46
    out = [PL.slab("VALVE BLOCK", "gear", x0 - .03, x0 + .21, y - b, y + b, .30, .52, .01)] + [PL.slab("VALVE FOOT", "gear", x0 - .10, x0 - .03, y + s * b - .03, y + s * b + .03, 0, .50, 0) for s in (-1, 1)]
    out += [D.cyl("OIL PIPE", "steel", (x0 + .09 * i, y - .2 + .2 * i, .10), (x0 + .09 * i, y - .2 + .2 * i, .31), .020, 6) for i in range(3)]
    for i, u in enumerate(np.linspace(-.36, .12, 5)):
        t = (0, .05, 0, -.05, 0)[i]
        out += [D.cyl("VALVE STEM", "steel", (x0 + .09, y + u, .51), (x0 + .09 + t, y + u, .70), .008, 6), D.cyl("VALVE HANDLE", "steel_blue", (x0 + .09 + t, y + u, .68), (x0 + .09 + 1.4 * t, y + u, .76), .017, 8)]
    for u in (.27, .39):
        out += [D.cyl("GAUGE STEM", "steel", (x0 + .09, y + u, .51), (x0 + .09, y + u, .60), .009, 6), D.cyl("GAUGE", "dark", (x0 + .07, y + u, .64), (x0 + .11, y + u, .64), .048, 16), D.cyl("GAUGE FACE", "white", (x0 + .062, y + u, .64), (x0 + .071, y + u, .64), .040, 16)]
    return out + [D.tube("GAUGE HOOP", "steel", [(x0 + .09, y + .20, .51), (x0 + .09, y + .20, .74), (x0 + .09, y + .455, .74), (x0 + .09, y + .455, .51)], .008, 6)]


def head_platform(p) -> list:
    """Where the ladders on the frame's legs end: a floor of grating from leg to leg, from which one gets at the hoist's wheels; rails before and behind it, open where the rope from the drum passes."""
    k = p.k
    y0, yh, lean, H, r, x0, _b = frame_line(p)
    a, b = E([x0, y0, .42 * k]), E([lean, yh, H])
    u = (b - a) / np.linalg.norm(b - a)
    x, y, z = (float(c) for c in b - u * 2.15 * k)
    X0, X1, w = x - .72, x + .10, y - .80 * r
    out = [PL.slab("HEAD FLOOR", "gear", X0, X1, -w, w, z - .05, z, 0)] + [PL.slab("HEAD FLOOR EDGE", "workgear", e - .02, e + .02, -w, w, z - .12, z + .10, 0) for e in (X0, X1)]
    out += [PL.slab("FLOOR ARM", "workgear", X0 - .02, X1 + .02, *sorted((s * (w - .02), s * (w + .10))), z - .14, z - .05, 0) for s in (-1, 1)]
    g = .42 * k
    for e in (X0, X1):
        for s in (-1, 1):
            P = [(e, s * (w - .06), z), (e, s * g, z)]
            out += [D.cyl("FLOOR POST", "workgear", c, (c[0], c[1], z + 1.05), .020, 8) for c in P] + [D.tube("FLOOR RAIL", "workgear", [(c[0], c[1], z + h) for c in P], .017, 6) for h in (.55, 1.05)]
        out.append(D.tube("FLOOR CHAIN", "steel", [(e, t * g, z + .55 - .06 * (1 - t * t)) for t in np.linspace(-1, 1, 9)], .009, 5))
    return out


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
