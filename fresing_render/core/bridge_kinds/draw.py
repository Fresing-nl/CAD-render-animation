"""Dutch draw bridge: a leaf hangs on two rods from balance beams on a gate; beams, rods and leaf turn as one."""

import math

import numpy as np

from .. import bridge_deck as D
from .. import bridge_members as B
from .. import bridge_plan as BP
from ..bridge_members import X, Y, Z, rect, tube
from ..bridge_plan import Number
from .row import Kind

KIND = Kind("draw", "Draw bridge", "A leaf that hangs on rods from two balance beams on a gate, as in the Netherlands.", 4, 24, share=0.0, around=1.0, moves=True, paint="white", order=26)
NUMBERS = [
    Number("leaves", "Leaves", lambda p: _leaves(p), lambda p: 1 if p.span < 15.5 else 2, lambda p: 1 if p.span < 6 else 2, "one up to 12 m (guess)", "", True),
    Number("angle", "How far the leaf turns", lambda p: _most(p), lambda p: 45.0, lambda p: _most(p), "until the balance's weight nears the leaf's rails (worked out)", "degrees"),
    Number("gate", "Height of the gate over the road", lambda p: max(5.4, 0.80 * p.span / p.v["leaves"] + 1.7), lambda p: 4.9, lambda p: 14.0, "high enough for the beams' ends (worked out)"),
]
AHEAD, UNDER, GAP = 0.40, -0.16, 0.05        # the leaf begins this far before its hinge, which lies this far under the road (over it: its heel then swings clear of the fixed edge)


def _leaves(p):
    return int(p.edits.get("leaves", 1 if p.span <= 12.0 else 2))


def _arms(p):
    """The balance beams' two arms: to the rods, to the weight."""
    n = p.v.get("leaves", _leaves(p))
    front = 0.80 * ((p.span if n == 1 else 0.5 * p.span) + (1.03 if n == 1 else 0.53))
    return front, 0.74 * front + 0.55


def _most(p):
    return float(np.clip(math.degrees(math.acos(min(1.62 / _arms(p)[1], 0.7))), 45.0, 82.0))


def room(p):
    return (2.2, 2.2)


def span(p, need, wet):
    """Wide enough that its open leaves lean over no mast in the ships' way."""
    s = max(need + 0.8, 8.0)
    while s < KIND.most:
        n = 1 if s <= 12.0 else 2
        S = (s if n == 1 else 0.5 * s) + 0.5
        th = math.acos(min(1.62 / (0.592 * S + 0.55), 0.7))
        if 0.5 * s - S * math.cos(th) - 0.15 >= 0.5 * need:
            break
        s += 0.2
    return min(s, KIND.most)


def _dep(p):
    return 0.42 + p.span / p.v["leaves"] / 22


def depth(p):
    return _dep(p) + 0.05


def lay(p):
    if p.a < 2.0 or p.b > p.L - 2.0:
        return "Its gate needs 2 m beside the opening."
    p.supports = [p.a, p.b]
    return BP.sides(p, p.a - 1.6 if p.a > 3 else p.a, p.b + 1.6 if p.b < p.L - 3 else p.b)


def build(w):
    p, m = w.p, w.m()
    d = p.deck
    k = D.FALL * 0.5 * d.road
    n = int(p.v["leaves"])
    G = p.v["gate"]
    th = p.v["angle"]
    old = p.year < 1930
    dep = _dep(p)
    left = p.edits.get("pivot", "left") != "right"
    rows = [(p.a, 1.0), (p.b, -1.0)] if n == 2 else [(p.a, 1.0)] if left else [(p.b, -1.0)]
    edges = []
    for i, (x, way) in enumerate(rows, 1):
        xp = x - way * 0.55
        far = p.mid if n == 2 else (p.b + 0.5 if left else p.a - 0.5)
        S = abs(far - xp) - 0.07
        z = float(w.z(xp)) - k
        zp = z - UNDER
        leaf = w.m(f"leaf {i}")
        lv, w.z = w.z, lambda q, v=float(w.z(xp)): np.full(np.shape(q), v)
        a, b = sorted((xp + way * AHEAD, xp + way * S))
        r = 0.5 * d.road
        surf = "timber" if old else "asphalt"
        if old:                                            # planks across, with a kerb of timber
            e = np.arange(a + 0.09, b - 0.05, 0.19)
            leaf.boxes(np.stack([e, 0 * e, np.full(len(e), z - 0.05)], 1), X * 0.088, Y * (d.half - 0.02), Z * 0.045, "timber")
        else:
            D.strip(w, leaf, a, b, D.slab(-r, r, -k - 0.08, -k), surf)
            D.strip(w, leaf, a, b, D.slab(-d.half + 0.02, d.half - 0.02, -k - 0.16, -k - 0.08), "paint")
            D.lines(w, leaf, a, b, z=lambda q, v=z: np.full(np.shape(q), v + 0.0))
        for sg in (-1.0, 1.0):
            D.strip(w, leaf, a, b, D.slab(sg * r, sg * (r + 0.22), -k - 0.08, -k + 0.11), "white" if old else "steel")
            if d.foot > 0.3 and not old:
                D.strip(w, leaf, a, b, D.slab(sg * (r + 0.22), sg * (d.half - 0.1), -k - 0.08, -k + 0.05), "walk")
        ys = np.linspace(-0.86, 0.86, max(3, int(round(d.half / 0.9)))) * d.half
        q = np.linspace(xp + way * AHEAD, xp + way * S, 7)
        dq = dep * (1 - 0.35 * np.abs(q - xp) / S)
        for y in ys:                                       # its long beams
            V = [np.array([(u, y - 0.09, z - 0.16 - h), (u, y + 0.09, z - 0.16 - h), (u, y + 0.09, z - 0.15), (u, y - 0.09, z - 0.15)]) for u, h in zip(q, dq)]
            B.loft(leaf, V, "paint" if not old else "timber")
        for u, h in zip(q[1:-1:2], dq[1:-1:2]):
            B.block(leaf, (u - 0.06, ys[0], z - 0.17 - 0.7 * h), (u + 0.06, ys[-1], z - 0.17), "paint" if not old else "timber")
        yb = d.half + 0.32                                 # the plane of rods and beams
        for y in (ys[0], ys[-1]):                          # it turns on an axle's end at each side, held by iron straps
            h, e = float(dq[0]), y + math.copysign(0.13, y)
            V = [(xp - way * 0.10, zp - 0.10), (xp + way * 0.10, zp - 0.12), (xp + way * 1.15, z - 0.12 - 0.8 * h), (xp + way * 1.15, z - 0.12)]
            B.loft(leaf, [np.array([(a_, e + o_, b_) for a_, b_ in V]) for o_ in (-0.022, 0.022)], "steel")
        xr = xp + way * 0.80 * S
        B.block(leaf, (xr - 0.12, -yb - 0.12, z - 0.42), (xr + 0.12, yb + 0.12, z - 0.18), "steel")
        for sg in (-1.0, 1.0):
            D.railing(w, leaf, *sorted((xp + way * 1.25, xp + way * (S - 0.08))), sg * (d.half - 0.08), -k + 0.03, sg, old=True, high=1.0)
        w.z = lv
        w.move(f"leaf {i}", "ROTATE", (xp, 0, zp), Y * -way, [(0, 0), (20, 0), (100, th)], words="Leaf")
        # the gate
        zt = zp + G
        for sg in (-1.0, 1.0):
            B.block(m, (xp - 0.20, sg * (yb + 0.34) - 0.18, z - 0.5), (xp + 0.20, sg * (yb + 0.34) + 0.18, zt - 0.05), "white", 0.025)
            B.block(m, (xp - 0.32, sg * (yb + 0.34) - 0.30, z - 0.5), (xp + 0.32, sg * (yb + 0.34) + 0.30, z + 0.25), "wall" if old else "concrete", 0.04)
            back = xp - way * 0.42 * G                      # a brace against the pull of the leaf
            m.bars([(back, sg * (yb + 0.34), z - 0.1)], [(xp, sg * (yb + 0.34), z + 0.66 * G)], rect(0.20, 0.20), X, "white")
            u0, u1 = sorted((sg * (d.half - 0.12), sg * (yb + 0.62)))      # the bracket it stands on, held by the deck's edge
            B.loft(m, [np.array([(back - v, sg * (d.half - 0.12), z - 0.62), (back - v, sg * (yb + 0.62), z - 0.30), (back - v, sg * (yb + 0.62), z - 0.06), (back - v, sg * (d.half - 0.12), z - 0.06)]) for v in (-0.34, 0.34)], "steel")
            B.block(m, (back - 0.26, sg * (yb + 0.34) - 0.2, z - 0.07), (back + 0.26, sg * (yb + 0.34) + 0.2, z + 0.10), "steel", 0.02)
            del u0, u1
            xc = xp + way * 0.47                           # the cross beam lies in front: the weight's arms come down behind it
            m.bars([(xc, sg * (yb + 0.34 - 0.1), zt - 1.6)], [(xc, sg * (yb + 0.34 - 1.25), zt - 0.70)], rect(0.16, 0.18), Z, "white")
            B.block(m, (xp, sg * (yb + 0.34) - 0.17, zt - 1.75), (xp + way * 0.63, sg * (yb + 0.34) + 0.17, zt - 0.33), "white", 0.02)
        B.block(m, (xp + way * 0.31, -yb - 0.5, zt - 0.72), (xp + way * 0.63, yb + 0.5, zt - 0.34), "white", 0.02)
        m.bars([(xp, -yb - 0.62, zt)], [(xp, yb + 0.62, zt)], tube(0.075, (6, 10, 16)[w.fine]), Z, "steel", smooth=True)
        for sg in (-1.0, 1.0):
            for e in (0.16, 0.52):
                B.block(m, (xp - 0.13, sg * (yb + e) - 0.05, zt - 0.26), (xp + 0.13, sg * (yb + e) + 0.05, zt + 0.13), "steel")
        # the balance: two beams, tied together at the back by their weight
        bal = w.m(f"balance {i}")
        front, rear = _arms(p)
        rear = min(rear, (G - 0.9) / math.sin(math.radians(th)))
        for sg in (-1.0, 1.0):
            u = np.array([-rear, -0.5 * rear, 0.0, 0.55 * front, front + 0.18])
            h = np.array([0.20, 0.24, 0.27, 0.20, 0.12])
            B.loft(bal, [np.array([(xp + way * a_, sg * yb - 0.10, zt - q_), (xp + way * a_, sg * yb + 0.10, zt - q_), (xp + way * a_, sg * yb + 0.10, zt + q_), (xp + way * a_, sg * yb - 0.10, zt + q_)])
                         for a_, q_ in zip(u, h)], "white")
            if w.fine:                                     # iron straps and the post with its stay rods
                for a_ in (-0.85 * rear, -0.4 * rear, 0.3 * front, 0.7 * front, front):
                    q_ = float(np.interp(a_, u, h)) + 0.012
                    B.block(bal, (xp + way * a_ - 0.05, sg * yb - 0.112, zt - q_), (xp + way * a_ + 0.05, sg * yb + 0.112, zt + q_), "dark")
        B.block(bal, (xp - way * (rear - 0.75), -yb + 0.10, zt - 0.36), (xp - way * (rear + 0.12), yb - 0.10, zt + 0.32), "white", 0.03)
        for f in (0.32, 0.93):
            B.block(bal, (xp + way * (f * front) - 0.09, -yb + 0.10, zt - 0.10), (xp + way * (f * front) + 0.09, yb - 0.10, zt + 0.08), "white")
        A = np.array([(xp + way * f * front, -yb + 0.1, zt) for f in (0.32, 0.93)])
        bal.bars(A, A[::-1] * (1, -1, 1), rect(0.09, 0.09), Z, "white")
        w.move(f"balance {i}", "ROTATE", (xp, 0, zt), Y * -way, [(0, 0), (20, 0), (100, th)], words="Balance beams")
        rod = w.m(f"rods {i}")
        for sg in (-1.0, 1.0):
            lo_ = np.array([xr, sg * yb, zp])
            hi_ = np.array([xr, sg * yb, zt])
            rod.bars([lo_], [hi_], tube(0.032, (4, 8, 12)[w.fine]), X, "dark" if old else "zinc", smooth=True)
            if w.fine:
                for c in (lo_, hi_):
                    rod.bars([c - Y * 0.15], [c + Y * 0.15], tube(0.07, 12), Z, "steel", smooth=True)
                    if w.fine == 2:
                        for side in (-1, 1):
                            v = side * Y
                            rod.bars([c + .14 * v], [c + .18 * v], tube(.095, 16), Z, "zinc")
                            rod.bolts([c + .18 * v], v, .051, .025, "dark")
                if w.fine == 2:
                    for side in (-1, 1):
                        for member, joint in ((leaf, lo_), (bal, hi_)):
                            member.boxes([joint + side * .124 * Y], X * .147, Y * .018, Z * .116, "steel", .014)
                            member.bolts([joint + side * .142 * Y + e * .119 * X for e in (-1, 1)], side * Y, .017, .014, "zinc")
        w.move(f"rods {i}", "ROTATE", (xr, 0, zt), Y * way, [(0, 0), (20, 0), (100, th)], on=f"balance {i}", words="Rods")
        # what it stands on
        g = w.bed(x) - 1.0
        o = yb + 0.95
        edge = xp + way * (AHEAD - GAP)
        back = xp - way * 1.6
        mat = "wall" if p.year < 1950 else "concrete"
        B.block(m, (xp + way * 0.62, -o, g), (back, o, z - dep - 0.42), mat, 0.05)
        B.block(m, (edge, -o, z - dep - 0.43), (back, o, z - 0.09), mat, 0.04)
        end = float(np.clip(back, 0.0, p.L))
        lo_, hi_ = sorted((edge, end))
        D.roadway(w, m, lo_, hi_, lamps=False, rails=False)
        w.stands.append(dict(x=0.5 * (x + back), half=o, thick=2.3, top=z, foot=g + 1.0))
        edges.append(end)
    if n == 1:
        x, way = (p.b, 1.0) if left else (p.a, -1.0)
        z = float(w.z(x)) - k
        g = w.bed(x) - 1.0
        o = d.half + 0.9
        nose = z - 0.16 - 0.65 * dep - 0.06
        mat = "wall" if p.year < 1950 else "concrete"
        B.block(m, (x, -o, g), (x + way * 1.6, o, nose), mat, 0.05)
        B.block(m, (x + way * 0.55, -o, nose - 0.01), (x + way * 1.6, o, z - 0.09), mat, 0.03)
        end = float(np.clip(x + way * 1.6, 0.0, p.L))
        lo_, hi_ = sorted((x + way * 0.53, end))
        D.roadway(w, m, lo_, hi_, lamps=False, rails=False)
        w.stands.append(dict(x=float(x + way * 0.8), half=o, thick=1.6, top=nose, foot=g + 1.0))
        edges.append(end)
    lo_, hi_ = min(edges), max(edges)
    D.approaches(w, m, lo_ if lo_ > 0.8 else 0.0, hi_ if hi_ < p.L - 0.8 else p.L, end=0.9)
    D.gates(w, lo_ - 2.6 if lo_ > 5 else lo_ + 0.3, hi_ + 2.6 if hi_ < p.L - 5 else hi_ - 0.3)
    wl = p.water(p.mid)
    if wl is not None and p.edits.get("fenders") is not False:
        for x, way in ((p.a, 1.0), (p.b, -1.0)):
            for sg in (-1.0, 1.0):
                y0 = sg * (d.half + 1.7)
                B.fender(m, x - way * 0.30, y0, y0 + sg * 7.0, way, wl, w.bed(x), 1.1)
    if p.edits.get("house") is not False:
        from . import bascule
        x, way = rows[0]
        bascule._house(w, m, x - way * 4.4, way, d.half + 0.9, float(w.z(x)) - k - (2.4 if not old else 0.0), 1)
