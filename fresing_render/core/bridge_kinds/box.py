"""Box girder built out from its piers in both directions until the arms meet: deep over the piers, thin in the middle."""

import numpy as np

from .. import bridge_deck as D
from .. import bridge_plan as BP
from ..bridge_plan import Number
from .row import Kind

KIND = Kind("box", "Box girder", "A concrete box, deep over its piers and thin in the middle, built out from them.", 40, 330, share=0.46, around=1.9, bends=True, order=10)
NUMBERS = [
    Number("pier", "Depth over the piers", lambda p: p.span / 18, lambda p: p.span / 26, lambda p: p.span / 11, "span / 18 (guide: 1/16 to 1/20)"),
    Number("mid", "Depth in the middle", lambda p: max(p.span / 42, 1.6), lambda p: max(p.span / 60, 1.2), lambda p: p.span / 14, "span / 42 (guide: 1/35 to 1/50)"),
    Number("side", "End spans, as a share of the great one", lambda p: 0.6, lambda p: 0.45, lambda p: 0.85, "0.6 (guide: 0.5 to 0.8)", ""),
]


def span(p, need, wet):
    return max(0.46 * p.L if wet < 60 else min(0.5 * wet, 0.46 * p.L), 0.0) if wet < 400 else 100.0


def depth(p):
    f, t = p.way()
    u = min(max(t - p.mid, p.mid - f, 0.0) / (0.5 * p.span), 1.0)
    return p.v["mid"] + (p.v["pier"] - p.v["mid"]) * u ** 1.8 + 0.02


def deep(p, x):
    """The girder's depth at ``x``."""
    x = np.asarray(x, float)
    S = p.supports
    e = min(p.v["mid"], BP.approach_depth(p))
    d = np.full(x.shape, e)
    for a, b in zip(S, S[1:]):
        k = (x >= a) & (x <= b)
        d[k] = p.v["mid"] + (p.v["pier"] - p.v["mid"]) * np.abs(2 * (x[k] - a) / (b - a) - 1) ** 1.8
    side = 0.5 * p.span
    for c, sg in ((S[0], -1.0), (S[-1], 1.0)):
        u = (x - c) * sg / side
        k = (u > 0) & (u < 1)
        d[k] = e + (p.v["pier"] - e) * (1 - u[k]) ** 1.8
    return d


def lay(p):
    p.supports = BP.repeat(p)
    S = p.supports
    q = p.v["side"] * p.span
    ends = []
    for room, c, sg in ((S[0], S[0], -1.0), (p.L - S[-1], S[-1], 1.0)):
        if room < 0.44 * p.span:
            return f"Its end span would be {room:.0f} m: at least {0.45 * p.span:.0f} m hold the balance."
        ends.append(c + sg * (room if room < 0.85 * p.span else q))
    said = BP.sides(p, max(ends[0], 0.0), min(ends[1], p.L))
    if not said:
        p.piers = sorted(p.piers + [x for x in ends if 1.0 < x < p.L - 1.0])
    return said


def build(w):
    p, m = w.p, w.m()
    S = p.supports
    g = 0.03
    at = np.array(sorted({g, p.L - g, *S, *p.piers}))
    x = []
    for a, b in zip(at, at[1:]):
        n = max((6, 14, 20)[w.fine] if b - a > 0.4 * p.span else 2, len(D.xs(w, a, b)))
        x.append(np.linspace(a, b, n)[:-1])
    x = np.concatenate([*x, [at[-1]]])
    n = D.box(w, m, x, deep(p, x))
    D.roadway(w, m, g, p.L - g, lamps=True)
    ys = D.seats(w, n, p.v["pier"])
    for c in S:
        high = float(w.z(c)) - p.v["pier"] - w.bed(c)
        wet = p.water(c) is not None
        shape = p.v.get("legs") or p.edits.get("legs") or ("vee" if wet and high < 14 and p.span < 130 else "pair" if high > 16 else "wall")
        t = float(np.clip(p.span / (16 if shape != "wall" else 34), 2.0, 9.0))
        top = D.footing(w, m, c, p.v["pier"], ys, thick=t, shape=shape, half=0.50 * p.deck.half)
        if wet and p.ships is not None and abs(c - p.mid) < 0.6 * p.span:
            sg = 1.0 if c < p.mid else -1.0
            D.scale_board(w, m, c + sg * (0.5 * t + 0.2), 0.42 * p.deck.half, sg, p.water(c), 7.0, sg)
    e = BP.approach_depth(p)
    for c in p.piers:
        D.footing(w, m, c, float(deep(p, np.array([c]))[0]), D.seats(w, n, float(deep(p, np.array([c]))[0])))
    d0 = float(deep(p, np.array([0.0]))[0])
    D.abutment(w, m, 0.0, -1.0, d0)
    D.abutment(w, m, p.L, 1.0, float(deep(p, np.array([p.L]))[0]))
    for c in (0.0, p.L):
        D.expansion(w, m, c, True)
    if p.ships is not None:
        z = float(w.z(p.mid))
        D.marks(w, m, p.mid, z - p.v["mid"], z)
    if p.span > 150:
        D.cradle(w, m, S[0] + 0.25 * p.span, float(deep(p, np.array([S[0] + 0.25 * p.span]))[0]) + 0.3)
    return e
