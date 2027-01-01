"""Bascule bridge: one or two leaves turn up about an axle in their pier; a weight behind the axle goes down into the pier's cellar."""

import math

import numpy as np

from .. import bridge_deck as D
from .. import bridge_members as B
from .. import bridge_plan as BP
from ..bridge_members import X, Y, Z, rect, tube
from ..bridge_plan import Number
from .row import Kind

KIND = Kind("bascule", "Bascule bridge", "One or two leaves turn up, a weight behind them goes down into the pier.", 8, 95, share=0.0, around=1.0, moves=True, paint="blue", order=20)
NUMBERS = [
    Number("leaves", "Leaves", lambda p: 1 if p.span < 34 else 2, lambda p: 1 if p.span < 52 else 2, lambda p: 1 if p.span < 16 else 2, "one up to about 34 m (guess)", "", True),
    Number("angle", "How far a leaf turns", lambda p: 84.0 if p.v["leaves"] == 1 else 78.0, lambda p: 55.0, lambda p: 87.0, "from photos", "degrees"),
    Number("depth", "Depth of the leaf at its axle", lambda p: 0.75 + p.span / p.v["leaves"] / 19, lambda p: 0.5 + p.span / p.v["leaves"] / 40, lambda p: 1.0 + p.span / p.v["leaves"] / 8, "guess"),
]
C, DROP = 3.0, 0.62              # m the road goes on behind the axle, the axle under the road


def _leaves(p):
    return int(p.edits.get("leaves", 1 if p.span < 34 else 2))


def _tail(leaf, depth):
    """(how far the weight reaches behind the axle, half its height) for a leaf ``leaf`` m long."""
    t = float(np.clip(0.26 * leaf, 4.2, 9.5))
    return t, min(0.5 * depth + 0.9, 2.1)


def _pit(p, leaf, depth):
    """(front of the cellar's room before the axle, its back behind it, its floor under the axle)"""
    t, h = _tail(leaf, depth)
    reach = math.hypot(t, 2 * h)
    return max(2 * h + 0.5, depth + 0.5), reach + 0.4, reach + 0.5


def _front(p, n):
    leaf = p.span / n + 4.0
    d = 0.75 + p.span / n / 19
    return _pit(p, leaf, max(float(p.edits.get("depth", d)), 0.5))


def room(p):
    n = _leaves(p)
    f, b, _g = _front(p, n)
    one = f + b + 1.6
    rest = 2.0
    left = p.edits.get("pivot", "left") != "right"
    return (one, one) if n == 2 else (one, rest) if left else (rest, one)


def span(p, need, wet):
    return max(need * 1.06 + 1.0, 10.0)


def depth(p):
    return p.v["depth"] + 0.05


def lay(p):
    if p.v["leaves"] != _leaves(p):
        p.v["leaves"] = _leaves(p)
    n = p.v["leaves"]
    f, b, _g = _pit(p, p.span / n + 4.0, p.v["depth"])
    e = f + b + 1.3
    left = p.edits.get("pivot", "left") != "right"
    lo = p.a - (e if n == 2 or left else 1.8)
    hi = p.b + (e if n == 2 or not left else 1.8)
    if lo < -0.01 or hi > p.L + 0.01:
        return f"Its pier with the weight's cellar needs {e:.0f} m beside the opening."
    p.supports = [lo, p.a, p.b, hi]
    return BP.sides(p, max(lo, 0.0), min(hi, p.L))


def leaf(w, part, xp, way, long, depth, angle, lead, barrier=20.0):
    """One leaf that turns about ``xp`` towards ``way``; ``long`` m from the axle to its tip."""
    p = w.p
    d = p.deck
    k = D.FALL * 0.5 * d.road
    m = w.m(part)
    zp = float(w.z(xp)) - k - DROP
    a, b = sorted((xp - way * C, xp + way * (long - 0.03)))
    old = p.year < 1950
    n = max(4, int(round(long / 2.6)))
    nodes = xp + way * np.linspace(0.9, long - 0.35, n + 1)
    tip = max(0.42 * depth, 0.55)
    dep = lambda x: depth + (tip - depth) * np.clip((np.abs(np.asarray(x, float) - xp)) / long, 0, 1) ** 1.3      # noqa: E731
    yc = 0.66 * d.half if d.half > 4 else 0.72 * d.half
    yc = min(yc, d.half - 0.55)
    D.roadway(w, m, a, b, rails=False, steel=True, lamps=False)
    y = d.half - 0.02
    D.strip(w, m, a, b, D.slab(-y, y, -k - 0.20, -k - 0.09), "paint")
    top = -k - 0.20
    x = np.linspace(xp - way * 1.6, xp + way * (long - 0.1), max(8, 2 * n) if w.fine else 5)
    if way < 0:
        x = x[::-1]
    dd = dep(x)
    wide = 0.12 if w.fine else 0.3
    for sg in (-1.0, 1.0):                                 # the two main girders: web and flanges
        q = np.empty((len(x), 4, 2))
        q[:, :, 0] = np.array([-1, 1, 1, -1]) * wide * 0.5 + sg * yc
        q[:, :2, 1], q[:, 2:, 1] = -dd[:, None], top
        D.strip(w, m, x[0], x[-1], q, "paint", x=x)
        if w.fine:
            q = q.copy()
            q[:, :, 0] = np.array([-1, 1, 1, -1]) * 0.26 + sg * yc
            q[:, 2:, 1] = -dd[:, None] + 0.05
            D.strip(w, m, x[0], x[-1], q, "paint", x=x)
            s = nodes if w.fine < 2 else np.linspace(nodes[0], nodes[-1], 2 * n + 1)
            hh = 0.5 * (dep(s) + top) - 0.03
            for o in (-1.0, 1.0):
                P = np.stack([s, np.full(len(s), sg * yc + o * 0.15), w.z(s) - dep(s) + hh + 0.03], 1)
                m.boxes(P, (0.012, 0, 0), Y * 0.09, Z * hh[:, None], "paint")
    s = nodes
    hb = np.minimum(0.72 * dep(s), 0.9)
    for sg in (-1.0, 1.0):                                 # brackets under the footways, tapering out
        P = np.stack([s, np.full(len(s), sg * yc), w.z(s) - k - 0.20], 1)
        for q in P:
            e = d.half - 0.15 - yc
            hh = float(min(0.72 * dep(q[0]), 0.9))
            V = np.array([q, q + Y * sg * e, q + Y * sg * e - Z * 0.22, q - Z * hh])
            m.plate(V, (1.0, 0, 0), 0.05, "paint")
    A = np.stack([s, np.full(len(s), -yc), w.z(s) - k - 0.20 - 0.5 * hb], 1)
    for q, h in zip(A, hb):
        m.bars([q], [q * (1, -1, 1)], B.i_beam(0.22, float(h), 0.02, 0.012) if w.fine else rect(0.1, float(h)), Z, "paint")
    if w.fine:                                             # long ribs of the steel deck
        for v in np.arange(-yc + 0.35, yc - 0.2, 0.62):
            D.strip(w, m, min(s[0], s[-1]), max(s[0], s[-1]), [(v - 0.14, top - 0.0), (v + 0.14, top), (v + 0.08, top - 0.24), (v - 0.08, top - 0.24)], "paint")
    # railings start a little later: behind the axle they would strike the road
    r0 = math.sqrt(max(C * C - (DROP + 1.45) ** 2, 0.25))
    lo, hi = sorted((xp - way * (r0 - 0.05), xp + way * (long - 0.08)))
    for sg in (-1.0, 1.0):
        D.railing(w, m, lo, hi, sg * (d.half - 0.5 * d.edge), -k + 0.22, sg)
        if d.guard > 0.5:
            D.guard_rail(w, m, lo, hi, sg * (0.5 * d.road + 0.32), -k + 0.11, -sg)
    # the tail with its weight, the axle
    t, h = _tail(long, depth)
    zc = zp - 0.15 - h
    c0, c1 = xp - way * (C + 0.12), xp - way * t
    B.block(m, (c0, -yc - 0.45, zc - h), (c1, yc + 0.45, zc + h - 0.15), "paint", 0.05)
    for sg in (-1.0, 1.0):
        B.block(m, (xp + way * 0.5, sg * yc - 0.13, zp - 0.75), (c0 - way * 0.3, sg * yc + 0.13, zp - 0.02), "paint")
    m.bars([(xp, -yc - 0.75, zp)], [(xp, yc + 0.75, zp)], tube(0.24, (6, 12, 20)[w.fine]), Z, "steel", smooth=True)
    if w.fine > 1:
        for sg in (-1, 1):
            # Shaft extension into the fixed bearing in the cheek wall.
            u = sg * Y
            hub = np.array([xp, 0, zp])
            m.bars([hub + (yc + .7) * u], [hub + (d.half + .22) * u], tube(.21, 20), Z, "rail", smooth=True)
    w.move(part, "ROTATE", (xp, 0, zp), Y * -way, [(0, 0), (barrier, 0), (100, angle)], words="Leaf")
    del lead, old
    return zp, yc


def pier(w, xp, way, long, depth, wall=0.8):
    """The hollow pier with the cellar the weight goes down into. Returns (its front, its back)."""
    p, m = w.p, w.m()
    d = p.deck
    k = D.FALL * 0.5 * d.road
    f, b, low = _pit(p, long, depth)
    h = d.half + 0.18
    z = float(w.z(xp)) - k
    zp = z - DROP
    fl = zp - low
    g = min(w.bed(xp), w.bed(xp - way * b), w.bed(xp + way * f), fl - 0.8) - 1.0
    fr, bk = xp + way * (f + wall), xp - way * (b + 0.4)
    top = float(w.z(xp + way * f)) - float(D_leaf(depth, f, long)) - 0.12
    o = h + 0.75
    B.block(m, (fr, -o, g), (xp + way * f, o, top), "concrete", 0.06)                  # the front wall the leaf lies on
    B.block(m, (xp - way * b, -o, g), (bk, o, z - 0.42), "concrete", 0.04)             # the back wall
    for sg in (-1.0, 1.0):
        B.block(m, (fr, sg * h, g), (bk, sg * o, z + 0.02), "concrete", 0.05)
        B.block(m, (xp - 0.6, sg * h, z + 0.02), (xp + 0.6, sg * o, z + 0.06), "steel")
        if w.fine == 2:
            # Removable end cap on the outside of the trunnion bearing.
            centre = np.array([xp, sg * o, zp])
            u = sg * Y
            m.boxes([centre], X * .56, Y * .05, Z * .53, "steel", .025)
            for start, end, radius, mat in ((.04, .12, .48, "paint"), (.12, .14, .37, "rubber"), (.14, .20, .34, "zinc")):
                m.bars([centre + start * u], [centre + end * u], tube(radius, 32), Z, mat, smooth=True)
            a = np.arange(12) * np.pi / 6
            m.bolts(centre + u * .12 + .425 * (np.cos(a[:, None]) * X + np.sin(a[:, None]) * Z), u, .036, .04, "zinc")
    B.block(m, (xp + way * f, -h, g), (xp - way * b, h, fl), "concrete")
    edge = xp - way * (math.sqrt(C * C + (DROP + 0.26) ** 2) + 0.03)
    q = min(0.40 + 0.03 * d.half, 0.9)
    lo, hi = sorted((edge, bk))
    B.block(m, (lo, -h, z - 0.09 - q), (hi, h, z - 0.09), "concrete")                    # the road over the cellar
    w.stands.append(dict(x=0.5 * (fr + bk), half=o, thick=abs(fr - bk), top=top, foot=g + 1.0))
    if w.fine:                                             # timber on its corners, a lamp row for boats
        wl = p.water(xp + way * (f + wall + 1.0))
        if wl is not None:
            for sg in (-1.0, 1.0):
                D.ship_lights(w, m, fr - way * 0.4, sg * (o - 0.4), z + 0.02, sg)
            B.block(m, (fr, -o + 0.2, wl + 0.2), (fr + way * 0.14, o - 0.2, wl + 0.55), "timber")
            for y in np.linspace(-o + 0.5, o - 0.5, 7):
                B.block(m, (fr, y - 0.14, wl - 1.6), (fr + way * 0.24, y + 0.14, wl + 1.3), "timber", 0.02)
            D.scale_board(w, m, fr + way * 0.02, o - 1.0, way, wl, max(top - wl, 0.6), way)
    return fr, bk, edge


def D_leaf(depth, f, long):
    tip = max(0.42 * depth, 0.55)
    return depth + (tip - depth) * min(f / long, 1.0) ** 1.3


def build(w):
    p, m = w.p, w.m()
    d = p.deck
    k = D.FALL * 0.5 * d.road
    n = int(p.v["leaves"])
    dep = p.v["depth"]
    left = p.edits.get("pivot", "left") != "right"
    full = p.span / n
    f, b, _low = _pit(p, full + 4.0, dep)
    ends = []
    rows = [(p.a, 1.0), (p.b, -1.0)] if n == 2 else [(p.a, 1.0)] if left else [(p.b, -1.0)]
    for i, (x, way) in enumerate(rows, 1):
        xp = x - way * (f + 0.8)
        far = p.mid if n == 2 else (p.b + 0.7 if left else p.a - 0.7)
        long = abs(far - xp)
        leaf(w, f"leaf {i}", xp, way, long, dep, p.v["angle"], i == 1)
        fr, bk, edge = pier(w, xp, way, full + 4.0, dep)
        lo, hi = sorted((edge, bk))
        end = max(p.supports[0], 0.0) if way > 0 else min(p.supports[3], p.L)
        lo, hi = (max(end, 0.0), edge) if way > 0 else (edge, min(end, p.L))
        D.roadway(w, m, lo, hi, lamps=False, rails=True, guard=False)
        ends.append((edge, end, way))
        o = d.half + 0.18 + 0.75
        _house(w, m, xp - way * 2.2, way, o, float(w.z(xp)) - k, i)
    if n == 1:                                             # the pier its nose lies on
        x, way = (p.b, 1.0) if left else (p.a, -1.0)
        tip = max(0.42 * dep, 0.55)
        z = float(w.z(x)) - k
        e = x + way * 1.8
        nose = float(w.z(x)) - tip * 1.06 - 0.12
        g = w.bed(x) - 1.0
        o = d.half + 0.5
        cut = x + way * 0.73
        B.block(m, (x, -o, g), (e, o, nose), "concrete", 0.05)
        B.block(m, (cut + way * 0.06, -o, nose - 0.01), (e, o, z - 0.10), "concrete", 0.04)
        for sg in (-1.0, 1.0):
            B.block(m, (x + way * 0.06, sg * min(0.66 * d.half, d.half - 0.55) - 0.3, nose), (x + way * 0.6, sg * min(0.66 * d.half, d.half - 0.55) + 0.3, nose + 0.09), "zinc")
        lo, hi = sorted((cut + way * 0.05, float(np.clip(e, 0, p.L))))
        if hi - lo > 0.1:
            D.roadway(w, m, lo, hi, lamps=False, rails=False)
        w.stands.append(dict(x=0.5 * (x + e), half=o, thick=1.8, top=nose, foot=g + 1.0))
        ends.append((cut, float(np.clip(e, 0, p.L)), -way))
        wl = p.water(x - way)
        if w.fine and wl is not None:
            for sg in (-1.0, 1.0):
                D.ship_lights(w, m, x + way * 0.42, sg * (o - 0.3), z, sg, foot=nose - 0.02)
            for y in np.linspace(-o + 0.5, o - 0.5, 6):
                B.block(m, (x, y - 0.14, wl - 1.6), (x - way * 0.24, y + 0.14, wl + 1.0), "timber", 0.02)
    lo = min(min(a, b) for a, b, _ in ends)
    hi = max(max(a, b) for a, b, _ in ends)
    D.approaches(w, m, lo if lo > 0.8 else 0.0, hi if hi < p.L - 0.8 else p.L, end=1.0)
    D.gates(w, lo - 3.0 if lo > 6 else lo + 1.2, hi + 3.0 if hi < p.L - 6 else hi - 1.2)
    _guides(w, m)


def _guides(w, m):
    """Guide walls and piles in the water before the piers, up and down the river."""
    p = w.p
    if p.edits.get("fenders") is False:
        return
    h = p.deck.half
    for x, way in ((p.a, 1.0), (p.b, -1.0)):
        wl = p.water(x + way)
        if wl is None:
            continue
        g = w.bed(x)
        x0 = x - way * 0.30
        long = float(np.clip(0.8 * p.span, 9.0, 26.0))
        for sg in (-1.0, 1.0):
            y0 = sg * (h + 1.3)
            B.fender(m, x0, y0, y0 + sg * long, way, wl, g, 2.4)
            B.dolphin(m, x0 - way * 0.9, y0 + sg * (long + 2.4), wl, g, 0.9, 2.9)


def _house(w, m, x, way, o, z, i):
    """The keeper's room beside the road on a stem of its own, or on the pier."""
    p = w.p
    if p.edits.get("house") is False:
        return
    old = p.year < 1945
    sides = (1.0, -1.0) if old and p.v.get("leaves") == 2 else ((1.0,) if i == 1 else ())
    a, b = (2.0, 1.7) if old else (2.5, 2.0)
    for sg in sides:
        y = sg * (o + b + 0.35)
        g = w.bed(x) - 1.0
        fl = z + (0.1 if old else 2.6)
        s = 1.0 if old else 0.62
        B.block(m, (x - a * s, y - b * s, g), (x + a * s, y + b * s, fl - 0.3), "wall" if old else "concrete", 0.05)
        B.block(m, (x - a - 0.15, y - b - 0.15, fl - 0.35), (x + a + 0.15, y + b + 0.15, fl), "concrete", 0.04)
        B.house(m, x, y, fl, a, b, 3.0, "paint", old, look=(0.0, float(sg)))
        if not old and w.fine:                             # a stair to it from the footway
            n = 13
            u = np.arange(n) / (n - 1)
            P = np.stack([x - way * (a + 0.2 + 3.4 * (1 - u)), np.full(n, sg * (o + 0.75)), z + 0.1 + (fl - z - 0.1) * u], 1)
            m.boxes(P, (0.16, 0, 0), Y * 0.5, Z * 0.02, "zinc")
            for e in (-0.5, 0.5):
                m.bars([P[0] + Y * e - Z * 0.1], [P[-1] + Y * e - Z * 0.1], rect(0.05, 0.22), Z, "zinc")
                m.bars([P[0] + Y * e + Z * 1.0], [P[-1] + Y * e + Z * 1.0], tube(0.025, 6), Z, "zinc")
                m.bars(P[::3] + Y * e, P[::3] + Y * e + Z * 1.0, tube(0.02, 6), Y, "zinc")
            m.bars([P[0] - Z * 0.1], [(P[0][0], P[0][1], g)], rect(0.2, 0.2), Y, "concrete")
        w.stands.append(dict(x=float(x), half=b * s, thick=2 * a * s, top=fl, foot=g + 1.0, y=float(y)))
