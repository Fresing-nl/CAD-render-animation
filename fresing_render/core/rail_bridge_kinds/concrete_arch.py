"""A wide concrete arch under the deck, with walls that stand on it."""

import numpy as np

from .. import rail_bridge_shapes as B
from .. import rail_works as RW
from ..rail_work_row import Kind

KIND = Kind("concrete_arch", "Concrete arch", "One wide arch of concrete springs from the valley's sides, thin walls on it carry the deck: for a deep valley.", "bridge",
            (("weathered", "Weathered concrete"), ("new", "New concrete")), 0.0, "", (0.0, 0.0), least=35.0, most=240.0, years=(1900, 9999), countries=("ch", "es", "at"),
            for_what=("dip",))
PIER, WHOLE, piers = "round", True, True
DECK = 0.55


def _arch(s):
    """(from, to, rise, thick at the crown)."""
    side = 0.0 if s.length < 60.0 else 0.13 * s.length
    a, b = side + RW.rest(s.step) + 1.2, s.length - side - RW.rest(s.step) - 1.2
    return a, b, 0.27 * (b - a), float(np.clip((b - a) / 70.0, 0.7, 2.4))


def beam(s, span):
    return DECK + _arch(s)[3]


def end_under(s):
    return s.base + DECK


def carrying(s, u):
    a, b = B.soles(s, u)
    return np.stack([a - 0.4, b + 0.4], 1)


def supports(s):
    return [0.0, s.length]


def _line(s, u):
    """The arch's middle under the rails' tops, and how thick it is (along the upright)."""
    a, b, rise, th = _arch(s)
    x = np.clip((np.asarray(u, float) - a) / (b - a) * 2 - 1, -1.0, 1.0)
    return s.base + DECK + 0.5 * th - 0.02 + rise * (0.86 * x * x + 0.14 * x ** 4), th * (1.0 + 0.55 * x * x)


def soffit(s, u, at):
    a, b, _r, _t = _arch(s)
    z, th = _line(s, u)
    u = np.asarray(u, float)
    return np.where((u > a) & (u < b), z + 0.62 * th, s.base + DECK)


def build(m, s, at, under, ground):
    a, b, rise, th = _arch(s)
    e0, e1 = B._ends(s, 0.0, s.length)
    B.tray(m, s, e0, e1, DECK)
    long = b - a
    u = np.linspace(a, b, max(28, int(long / 2.0)))
    p, _d, n = s.at(u)
    E, W = B.deck_edges(s, u)
    c, half = 0.5 * (E + W), np.minimum(0.5 * (E - W) - 0.75, 9.0)
    grow = 1.0 + 0.10 * np.abs(2 * (u - a) / long - 1)
    z, t_ = _line(s, u)
    ribs = 2 if long > 70.0 and float(half.max()) > 2.6 else 1          # a wide one is two ribs with beams between
    w = half * grow
    for k in range(ribs):
        y0, y1 = (c - w, c + w) if ribs == 1 else ((c + 0.28 * w, c + w) if k == 0 else (c - w, c - 0.28 * w))
        prof = np.stack([np.stack([y0, -z - 0.5 * t_], 1), np.stack([y1, -z - 0.5 * t_], 1), np.stack([y1, -z + 0.5 * t_], 1), np.stack([y0, -z + 0.5 * t_], 1)], 1)
        m.sweep(p, n, prof, "concrete", along=u, up=np.array([0.0, 2.0, 3.0, 5.0]), low=np.array([1.2, 1.2, 0.0, 0.0]))
    gap = float(np.clip(long / 9.0, 4.5, 12.0))
    k = max(2, int(round(long / gap)))
    k += k % 2
    v = np.linspace(a, b, k + 1)
    more = [x for x in np.arange(a - gap, e0 + 2.0, -gap)] + [x for x in np.arange(b + gap, e1 - 2.0, gap)]
    for x in [*v, *more]:                                  # thin walls from the arch (or the ground) up to the deck
        o, t, left = B.place(s, x)
        e_, w_ = (float(q[0]) for q in B.deck_edges(s, np.array([x])))
        top = float(o[2]) - s.base - DECK + 0.02
        on = a - 0.01 <= x <= b + 0.01
        zz, tt = _line(s, np.array([x]))
        inside = a + 0.5 < x < b - 0.5
        foot = float(o[2] - zz[0] + 0.3 * tt[0]) if inside else float(B._low(s, ground, x, w_, e_).min()) - 1.2
        if top - foot < 0.5:
            continue
        hw = min(0.5 * (e_ - w_) - 0.85, 8.8)
        B.block(m, o + left * (0.5 * (e_ + w_)), t, left, 0.17 + 0.004 * (top - foot) if inside else 0.40, hw, foot, top, "concrete", 0.03)
        m.boxes([np.array([*(o + left * (0.5 * (e_ + w_)))[:2], top - 0.16])], t * 0.36, left * (hw + 0.25), B.Z * 0.15, "concrete", 0.03)
        if ribs == 2 and inside:
            m.boxes([np.array([*(o + left * (0.5 * (e_ + w_)))[:2], float(o[2] - zz[0])])], t * 0.35, left * hw * 0.9, B.Z * (0.40 * tt[0]), "concrete", 0.02)
        del on
    for x, way in ((a, -1.0), (b, 1.0)):                   # what the arch pushes against
        o, t, left = B.place(s, x)
        zz, tt = _line(s, np.array([x]))
        zf = float(o[2] - zz[0])
        g = float(B._low(s, ground, x, -float(w[0]), float(w[0]), 1.5).min())
        hw = float(w[0]) + 0.7
        long_ = 0.9 + 0.8 * float(tt[0])
        B.block(m, o + t * way * (long_ - 0.9), t, left, long_, hw, min(g, zf - 0.8 * float(tt[0])) - 1.5, zf + 0.75 * float(tt[0]), "concrete", 0.06)

