"""Swing bridge: the span turns level about a round pier in the water until it lies along the river."""

import numpy as np

from .. import bridge_deck as D
from .. import bridge_members as B
from .. import bridge_plan as BP
from ..bridge_members import Z, tube
from ..bridge_plan import Number
from . import bascule, truss
from .row import Kind

KIND = Kind("swing", "Swing bridge", "The span turns level about a round pier until it lies along the river.", 8, 120, share=0.0, around=1.0, moves=True, paint="green", order=24)
NUMBERS = [
    Number("high", "Height of the frame over the pier", lambda p: max(p.span / 4.2, 6.5) if _lattice(p) else 0.0, lambda p: 2.0 if _lattice(p) else 0.0, lambda p: p.span / 2.0 + 3.0 if _lattice(p) else 0.0, "guess"),
    Number("depth", "Depth of the girder over the pier", lambda p: 1.2 + p.span / 20, lambda p: 0.8 + p.span / 45, lambda p: 2.0 + p.span / 8, "guess"),
    Number("turn", "How far it turns", lambda p: 90.0, lambda p: 60.0, lambda p: 90.0, "across the river", "degrees"),
]


def _lattice(p):
    return bool(p.edits.get("lattice", p.year < 1955))


def _r(p):
    return p.deck.half + 1.4                               # from the middle of the pier to the free way


def room(p):
    q = _r(p)
    one = p.span + 2 * q + 2.5
    left = p.edits.get("pivot", "left" if p.mid >= 0.5 * p.L - 1.0 else "right") != "right"
    return (one, 2.5) if left else (2.5, one)


def _left(p):
    if "pivot" in p.edits:
        return p.edits["pivot"] != "right"
    return p.a >= p.L - p.b


def deck(p):
    if _lattice(p):
        p.deck.plane = 1.1


def span(p, need, wet):
    return max(need * 1.08 + 2.0, 12.0)


def depth(p):
    return (truss._dd(p) if _lattice(p) else p.v["depth"] * 0.6 + 0.4) + 0.05


def lay(p):
    r = _r(p)
    xp = p.a - r if _left(p) else p.b + r
    arm = p.span + r + 0.6
    far = 2 * xp - (xp + arm if _left(p) else xp - arm)
    lo, hi = (far, p.b + 0.6) if _left(p) else (p.a - 0.6, far)
    if lo < 1.9 or hi > p.L - 1.9:
        return f"It turns about a pier in the middle and needs {2 * arm + 4:.0f} m."
    for f, t in p.blocked():
        if f < xp < t:
            return "Its round pier would stand in the ships' way."
    p.supports = [lo, xp, hi]
    return BP.sides(p, lo - 1.6, hi + 1.6)


def build(w):
    p, m = w.p, w.m()
    d = p.deck
    k = D.FALL * 0.5 * d.road
    lo, xp, hi = p.supports
    S = hi - xp                                            # both arms are as long
    lat = _lattice(p)
    leaf = w.m("span")
    zz = float(w.z(xp))
    flat = lambda x: np.full(np.shape(x), zz)                                                       # noqa: E731  (what turns is level)
    gap = 0.13 + (0.25 * d.road) ** 2 / (2 * S)            # (its corners pass the straight pieces between the arc's points)
    keep_z, w.z = w.z, flat
    if lat:
        T, H = p.v["high"], max(0.42 * p.v["high"], 3.0)

        def h(x):
            u = np.abs(np.asarray(x, float) - xp) / S
            return H + (T - H) * (1 - u) ** 1.6
        truss._part(w, leaf, lo + 0.95, hi - 0.95, h, 0.95)
        sole = truss._dd(p)
    else:
        x = np.unique(np.concatenate([np.linspace(lo + 0.05, hi - 0.05, (7, 17, 29)[w.fine]), [xp]]))
        u = np.abs(x - xp) / S
        dep = p.v["depth"] * (0.42 + 0.58 * (1 - u) ** 1.6)
        D.box(w, leaf, x, dep, mat="paint")
        sole = p.v["depth"]
    D.roadway(w, leaf, lo + 0.05, hi - 0.05, rails=True, steel=True, lamps=False)
    # the rounded ends: every part of them stays at one distance from the axle
    h_ = d.half + 0.1
    curve = lambda y: S - np.sqrt(np.maximum(S * S - np.minimum(np.abs(y), h_) ** 2, 0.0))            # noqa: E731
    _warp(leaf, lambda V: V[:, 0] - np.sign(V[:, 0] - xp) * curve(V[:, 1]) * np.clip((np.abs(V[:, 0] - xp) - 0.55 * S) / (0.45 * S), 0, 1))
    # the ring it turns on
    r = min(0.86 * d.half, 5.5)
    n = (12, 28, 56)[w.fine]
    zb = zz - sole
    B.loft(leaf, [B.ring(xp, 0, zb - 0.42, r, r, n), B.ring(xp, 0, zb + 0.28, r, r, n)], "steel", smooth=False)
    w.z = keep_z
    top = zb - 0.42 - 0.62
    if w.fine:
        q = np.arange(28) * 2 * np.pi / 28
        A = np.stack([xp + (r - 0.32) * np.cos(q), (r - 0.32) * np.sin(q), np.full(28, zb - 0.42 - 0.26)], 1)
        e = np.stack([np.cos(q), np.sin(q), 0 * q], 1) * 0.24
        m.bars(A - e, A + e, tube(0.24, 14), Z, "rail", smooth=True)
        if w.fine == 2:
            # Roller pins and keeper plates on the fixed race. The bolted
            # cover ring above them belongs to the rotating girder.
            radial = e / .24
            m.bars(A - .30 * radial, A + .31 * radial, tube(.068, 10), Z, "steel")
            m.bolts(A + .31 * radial, radial, .076, .05, "zinc")
            centres = A + .32 * radial + .47 * Z
            leaf.boxes(centres, .035 * radial, .25 * np.cross(Z, radial), .18 * Z, "paint")
            leaf.bolts(np.vstack([centres + .035 * radial + h * Z for h in (-.10, .10)]),
                       np.vstack([radial, radial]), .038, .034, "zinc")
        P = np.stack([xp + (r + 0.12) * np.cos(np.linspace(0, 2 * np.pi, 73)), (r + 0.12) * np.sin(np.linspace(0, 2 * np.pi, 73)), np.full(73, top + 0.16)], 1)
        m.bars(P[:-1], P[1:], tube(0.10, 6), Z, "zinc")
    B.loft(m, [B.ring(xp, 0, top, r + 0.05, r + 0.05, n), B.ring(xp, 0, top + 0.10, r + 0.05, r + 0.05, n)], "steel")
    B.loft(m, [B.ring(xp, 0, top - 0.4, 0.5, 0.5, 12), B.ring(xp, 0, zb - 0.4, 0.5, 0.5, 12)], "steel")
    g = w.bed(xp) - 1.2
    R = max(r + 0.9, 2.4)
    R = min(R, _r(p) - 0.35)
    B.loft(m, [B.ring(xp, 0, g, R + 0.25, R + 0.25, n), B.ring(xp, 0, top - 0.5, R, R, n), B.ring(xp, 0, top - 0.45, R + 0.15, R + 0.15, n), B.ring(xp, 0, top, R + 0.15, R + 0.15, n)],
           "wall" if p.year < 1935 else "concrete")
    w.stands.append(dict(x=float(xp), half=R + 0.25, thick=2 * R + 0.5, top=top, foot=g + 1.2))
    w.move("span", "ROTATE", (xp, 0, zb - 0.42), Z, [(0, 0), (20, 0), (100, p.v["turn"])], words="Span")
    # the piers its ends lie on, and the fixed road's hollow edge
    from .. import bridge_plan
    dep = bridge_plan.approach_depth(p)
    end_dep = truss._dd(p) if lat else p.v["depth"] * 0.42
    for x, way in ((lo, -1.0), (hi, 1.0)):
        z = float(w.z(x))
        e = x + way * 1.6
        i0 = len(m.V)
        a, b = sorted((x + way * gap, e))
        ys = np.linspace(-d.half, d.half, 13)
        for y0, y1 in zip(ys, ys[1:]):
            B.block(m, (x + way * gap, y0, z - k - 0.75), (e, y1, z - k - 0.10), "concrete")
        D.roadway(w, m, a, b, lamps=False, rails=False)
        q = max(1.6 + float(curve(np.array([d.half]))[0]), 1.7)
        _warp(m, lambda V, x=x, way=way: V[:, 0] - way * curve(V[:, 1]) * np.clip(1 - (V[:, 0] - x) * way / 1.6, 0, 1), i0)
        gx = w.bed(x) - 1.2
        ho = d.half + 0.3
        sl = z - end_dep - 0.30
        B.block(m, (x - way * (q * 0.55 + 0.55), -ho, gx), (e, ho, sl), "wall" if p.year < 1935 else "concrete", 0.06)
        B.block(m, (x + way * (gap + 0.02), -ho, sl - 0.01), (e, ho, z - k - 0.74), "wall" if p.year < 1935 else "concrete", 0.04)
        for sg in (-1.0, 1.0):
            B.block(m, (x - way * 0.75, sg * 0.55 * d.half - 0.3, sl), (x - way * 0.2, sg * 0.55 * d.half + 0.3, sl + 0.18), "zinc")
        w.stands.append(dict(x=float(0.5 * (x + e)), half=ho, thick=q + 1.6, top=sl, foot=gx + 1.2))
        if w.fine and p.water(x - way * 2) is not None:
            D.ship_lights(w, m, e - way * 0.6, -(ho + 0.05), z - k, -1.0)
    D.approaches(w, m, lo - 1.6 if lo - 1.6 > 0.8 else 0.0, hi + 1.6 if hi + 1.6 < p.L - 0.8 else p.L, end=dep)
    D.gates(w, lo - 4.0 if lo > 7 else lo - 1.0, hi + 4.0 if hi < p.L - 7 else hi + 1.0)
    # the long guide the open span lies over
    wl = p.water(xp)
    if wl is not None and p.edits.get("fenders") is not False:
        bed = w.bed(xp)
        f = _r(p) - 0.45
        for sg in (-1.0, 1.0):
            y0, y1 = sg * (R + 0.6), sg * (S + 1.5)
            high = float(np.clip(min(2.4, top - wl - 0.6), 0.8, 2.4))
            for way in (-1.0, 1.0):
                B.fender(m, xp + way * (f - 0.28), y0, y1, way, wl, bed, min(high, zb - wl - 1.6) if zb - wl > 2.6 else 0.7)
            B.dolphin(m, xp, y1 + sg * 1.6, wl, bed, 1.0, max(min(2.4, zb - wl - 1.2), 0.6))
    if p.edits.get("house") is not False:
        x = lo - 1.6 - 3.0
        bascule._house(w, m, max(x, 3.2), 1.0, d.half + 0.6, float(w.z(max(x, 3.2))) - k, 1)


def _warp(m, f, start=0):
    for i in range(start, len(m.V)):
        V = np.array(m.V[i], float)
        V[:, 0] = f(V)
        m.V[i] = V
