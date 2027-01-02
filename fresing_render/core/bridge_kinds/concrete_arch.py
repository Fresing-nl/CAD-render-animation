"""Concrete arch under the road: a flat hollow rib between two rock sides, thin walls or columns on it that carry the road."""

import numpy as np

from .. import bridge_deck as D
from .. import bridge_members as B
from .. import bridge_plan as BP
from ..bridge_plan import Number
from .row import Kind

KIND = Kind("concrete_arch", "Concrete arch", "An arch of concrete under the road, between the firm sides of a valley.", 40, 420, share=0.62, around=1.0, order=40)


def _room(p):
    g = max(float(p.low([p.a])[0]), float(p.low([p.b])[0]))
    wl = [o.level for o in p.over if o.kind == "water" and o.b > p.a and o.a < p.b]
    return float(min(p.road(p.a), p.road(p.b))) - max([g, *[v + 0.5 for v in wl]]) - 1.6 - p.span / 60


def span(p, need, wet):
    """The widest arch whose feet stand low enough on the valley's sides; on flat ground the usual share of the length."""
    best = 0.0
    for s in np.linspace(0.30, 0.80, 26) * p.L:
        a, b = p.mid - 0.5 * s, p.mid + 0.5 * s
        if a <= 0 or b >= p.L:
            break
        g = max(float(p.low([a])[0]), float(p.low([b])[0]))
        if float(min(p.road(a), p.road(b))) - g - 1.6 - s / 60 >= s / 5.2:
            best = float(s)
    return best or KIND.share * p.L


NUMBERS = [
    Number("rise", "Height of the arch", lambda p: min(p.span / 4.6, _room(p)), lambda p: p.span / 10, lambda p: max(p.span / 2.2, 1.0), "span / 4.6 (guess; 1/4 to 1/7)"),
    Number("crown", "Thickness of the arch at its crown", lambda p: p.span / 70 + 0.3, lambda p: p.span / 120 + 0.2, lambda p: p.span / 30 + 0.5, "guess"),
    Number("foot", "Thickness of the arch at its feet", lambda p: p.span / 42 + 0.4, lambda p: p.span / 90 + 0.2, lambda p: p.span / 18 + 0.5, "guess"),
    Number("step", "Distance of the columns", lambda p: float(np.clip(p.span / 11, 5.0, 24.0)), lambda p: 3.0, lambda p: 30.0, "guess"),
]


def _dd(p):
    return float(np.clip(p.v["step"] / 15.0, 0.7, 1.9)) + 0.12


def depth(p):
    f, t = p.way()
    u = min(max(t - p.mid, p.mid - f, 0.0) / (0.5 * p.span), 1.0)
    return _dd(p) + p.v["crown"] + p.v["rise"] * u * u + 0.5 * (p.v["foot"] - p.v["crown"]) * u * u + 0.05


def lay(p):
    r = _room(p)
    if p.v["rise"] > r + 0.01:
        return f"An arch {p.v['rise']:.1f} m high does not fit under the road: there are {max(r, 0):.1f} m."
    p.supports = [p.a, p.b]
    return BP.sides(p, p.a, p.b)


def build(w):
    p, m = w.p, w.m()
    s, r = p.span, p.v["rise"]
    d = p.deck
    dd = _dd(p)
    old = p.year < 1945
    half = min(0.62 * d.half, d.half - 0.7)
    crown = float(w.z(p.mid)) - dd - 0.5 * p.v["crown"] + 0.05
    line = lambda q: crown - r * (2 * (np.asarray(q, float) - p.mid) / s) ** 2                      # noqa: E731
    thick = lambda q: p.v["crown"] + (p.v["foot"] - p.v["crown"]) * (2 * (np.asarray(q, float) - p.mid) / s) ** 2      # noqa: E731
    n = (12, 30, 56)[w.fine]
    x = np.linspace(p.a, p.b, n + 1)
    rows = ((-0.5 * half - 0.1, half - 0.2), (0.5 * half + 0.1, half - 0.2)) if d.half > 6 or old else ((0.0, 2 * half),)
    for y, wide in rows:
        e = 0.55 * p.v["foot"]                              # its feet reach into their blocks
        xr = np.concatenate([[p.a - e], x, [p.b + e]])
        B.rib(m, np.stack([xr, np.full(n + 3, y), line(xr)], 1), wide, thick(xr), "concrete")
    k = max(4, int(round(s / p.v["step"] / 2)) * 2)
    q = np.linspace(p.a, p.b, k + 1)
    zt = w.z(q) - dd
    zb = line(q) + 0.42 * thick(q)
    t = float(np.clip(s / 160, 0.45, 1.5))
    top = 0.0
    for i, (c, a, b) in enumerate(zip(q, zb, zt)):
        if i in (0, k):
            continue
        if b - a > 0.25:
            for y, wide in rows:
                if old:
                    B.loft(m, [B.ring(c, y, a, 0.5 * t, 0.5 * t + 0.1), B.ring(c, y, b, 0.5 * t, 0.5 * t + 0.1)], "concrete")
                else:
                    B.block(m, (c - 0.5 * t, y - 0.36 * wide, a), (c + 0.5 * t, y + 0.36 * wide, b), "concrete", 0.05)
            if b - a > 1.6:
                B.block(m, (c - 0.62 * t, -half, b - 0.7), (c + 0.62 * t, half, b), "concrete", 0.04)
    if old and w.fine:                                     # small arches between the columns, as they were cast then
        for c0, c1 in zip(q, q[1:]):
            h = min(0.32 * (c1 - c0), 2.2)
            xx = np.linspace(c0, c1, 11)
            u = np.linspace(-1, 1, 11)
            zz = w.z(xx) - dd
            lo = zz - h * (1 - np.sqrt(np.maximum(1 - u * u, 0.0)))
            keep = line(xx) + 0.3 * thick(xx) < zz
            if keep.all():
                for sg in (-1, 1):
                    B.loft(m, [np.array([(a, sg * half - 0.2, b - 0.02), (a, sg * half + 0.2, b - 0.02), (a, sg * half + 0.2, e + 0.1), (a, sg * half - 0.2, e + 0.1)]) for a, b, e in zip(xx, lo, zz)], "concrete")
    g = 0.03
    kf = D.FALL * 0.5 * d.road
    a, b = p.a + g, p.b - g
    if old:
        D.concrete_beams(w, m, list(q), dd, 2.4)
    else:
        e = d.half - 0.02
        prof = [(e, -kf - 0.09), (e, -kf - 0.30), (0.62 * e, -dd), (-0.62 * e, -dd), (-e, -kf - 0.30), (-e, -kf - 0.09)]
        D.strip(w, m, a, b, prof, "concrete")
    D.roadway(w, m, a, b, lamps=True)
    for c, way in ((p.a, -1.0), (p.b, 1.0)):
        z = float(line(c))
        f = float(thick(c))
        y = half + 0.8
        lo = min(w.bed(c), z - f) - 1.5
        prof = np.array([(-0.25 * f - 0.3, lo), (2.0 * f + 1.5, lo), (2.0 * f + 1.5, z + 0.75 * f), (0.55 * f, z + 0.75 * f), (0.05 * f, z + 0.25 * f), (-0.25 * f - 0.3, z - 0.45 * f)])
        B.loft(m, [np.stack([c + way * prof[:, 0], np.full(6, e), prof[:, 1]], 1) for e in (-y, y)], "concrete")
        w.stands.append(dict(x=float(c + way * f), half=y, thick=2.3 * f + 1.8, top=z + 0.75 * f, foot=lo + 1.5))
        if float(w.z(c)) - dd - z - 0.9 * f > 1.0:
            top = D.footing(w, m, c, dd, (-0.5 * half, 0.5 * half), thick=max(1.25 * t, 1.1), shape="twin" if old else "wall", half=half, ground=z + 0.4 * f + 1.5)
        D.expansion(w, m, c, s > 120)
    del top
    D.approaches(w, m, p.a, p.b, end=dd, mat="concrete")
