"""Lattice bridge: the road runs through a frame of steel members; the widest are built out from their piers and are tallest there."""

import numpy as np

from .. import bridge_deck as D
from .. import bridge_members as B
from .. import bridge_plan as BP
from ..bridge_members import Z, i_beam, rect
from ..bridge_plan import Number
from .row import Kind

KIND = Kind("truss", "Truss bridge", "A frame of steel members with the road running through it.", 25, 550, share=0.5, around=1.0, paint="green", order=50)


def _out(p):
    """Is it built out from its piers (tall there)?"""
    return bool(p.edits.get("cantilever", p.span > 170))


NUMBERS = [
    Number("high", "Height of the frame in the middle", lambda p: max(p.span / 8.5, 3.2) if not _out(p) else max(p.span / 13, 9.5), lambda p: max(p.span / 16, 2.4), lambda p: max(p.span / 5, 7.5), "span / 8.5 (guess)"),
    Number("tower", "Height of the frame over its piers", lambda p: p.span / 5.2 if _out(p) else p.v["high"], lambda p: p.span / 16 if not _out(p) else p.span / 7, lambda p: p.span / 3.4, "span / 5.2 when built out (Forth: 1/4.7)"),
    Number("side", "Side arms, as a share of the great span", lambda p: 0.42, lambda p: 0.3, lambda p: 0.7, "guess", ""),
]


def room(p):
    q = 0.42 * p.span if _out(p) else 0.0
    return (max(p.edits.get("side", 0.42) * p.span, 0.3 * p.span) if q else 0.0,) * 2


def span(p, need, wet):
    if wet < 60:
        return 0.55 * p.L
    return min(0.5 * p.L, 0.6 * wet) if wet > 300 and need > 100 else 0.9 * wet if wet < 110 else float(np.clip(wet / max(round(wet / 85.0), 1), 50, 110))


def deck(p):
    p.deck.plane = 1.1 if p.span < 200 else 1.6


def _dd(p):
    return float(np.clip(p.deck.half / 6.5, 1.0, 2.4)) + 0.35


def depth(p):
    return _dd(p) + 0.25


def lay(p):
    if _out(p):
        q = p.v["side"] * p.span
        if p.a - q < -0.01 or p.b + q > p.L + 0.01:
            return f"Its side arms need {q:.0f} m on both sides."
        p.supports = [p.a - q, p.a, p.b, p.b + q]
    else:
        p.supports = BP.repeat(p)
    return BP.sides(p, max(p.supports[0], 0.0), min(p.supports[-1], p.L))


LOW = 0.12                       # m the lower chord's middle lies over the kerb: its upper half shows beside the road


def _part(w, m, a, b, h, wide, slope=(True, True)):
    """One frame from ``a`` to ``b`` with its heights ``h(x)`` at the nodes, its bars from side to side, its road's beams.
    ``slope``: at that end the top comes down to the bearing in a heavy sloping member; else a post of the caller's stands there."""
    p = w.p
    dd = _dd(p)
    k = D.FALL * 0.5 * p.deck.road
    yc = p.deck.cable
    hm = float(np.max(h(np.linspace(a, b, 9))))
    f = float(np.clip(0.95 * min(hm, 14.0), 4.0, 13.0))
    n = max(4, int(round((b - a) / f / 2)) * 2)
    x = np.linspace(a, b, n + 1)
    big = float(np.clip((b - a) / 190.0 + 0.18, 0.34, 1.15)) * wide
    zl = w.z(x) - k + LOW
    zu = zl + h(x)
    for i, yes in zip((0, -1), slope):
        if yes:
            zu[i] = zl[i]
    riveted = p.year < 1955
    pat = "warren" if p.year >= 1955 else "pratt"
    for sg in (-1.0, 1.0):
        lo = np.stack([x, np.full(n + 1, sg * yc), zl], 1)
        up = lo.copy()
        up[:, 2] = zu
        bars = [q for j, q in enumerate(B.web(n, pat)) if not (j == 0 and slope[0] or j == n - 1 and slope[1])]
        B.lattice(m, lo, up, bars, big, "paint", riveted=riveted, posts=None if pat == "pratt" else np.arange(1, n), shut=False)
    D.floor(w, m, x, yc, dd, plate="concrete" if p.year < 1960 else "steel")
    s2 = i_beam(0.8 * big, 0.8 * big, 0.08 * big, 0.08 * big) if w.fine else rect(0.5 * big, 0.7 * big)
    thin = rect(0.34 * big, 0.34 * big)
    ok = np.nonzero(zu - w.z(x) > 5.9)[0]
    if len(ok) > 1:                                        # bars overhead from side to side, crosses between them, frames that stand in the road's way less than a lorry
        A, C = (np.stack([x[ok], np.full(len(ok), v), zu[ok]], 1) for v in (-yc, yc))
        m.bars(A, C, s2, Z, "paint")
        B.crosses(m, A, C, thin, "paint")
        if w.fine:
            for i in ok[1:-1]:
                e = min(zu[i] - w.z(x[i]) - 5.3, 2.4)
                if e > 0.9:
                    L_, R = np.array([x[i], -yc, zu[i] - e]), np.array([x[i], yc, zu[i] - e])
                    m.bars([L_], [R], thin, Z, "paint")
                    q = np.linspace(-yc, yc, 2 * max(2, int(yc / 2.0)) + 1)
                    zz = np.where(np.arange(len(q)) % 2 == 0, zu[i], zu[i] - e)
                    V = np.stack([np.full(len(q), x[i]), q, zz], 1)
                    m.bars(V[:-1], V[1:], thin, Z, "paint")
        for i, sg in ((ok[0], -1), (ok[-1], 1)):           # the portal at both ends: a deep frame
            q = np.array([x[i], 0.0, zu[i] - 0.75])
            m.boxes([q], (0.02, 0, 0), (0, yc, 0), (0, 0, 0.72), "paint")
    A, C = (np.stack([x, np.full(n + 1, v), zl - 0.1], 1) for v in (-yc, yc))
    if w.fine:
        B.crosses(m, A - Z * (dd - k - 0.35), C - Z * (dd - k - 0.35), thin, "paint")
    return x


def build(w):
    p, m = w.p, w.m()
    S = p.supports
    d = p.deck
    k = D.FALL * 0.5 * d.road
    H, T = p.v["high"], p.v["tower"]
    out = _out(p)
    g = 0.12
    if out:
        def h(x):
            x = np.asarray(x, float)
            v = np.full(x.shape, H)
            inn = (x >= S[1]) & (x <= S[2])
            u = np.abs(2 * (x[inn] - p.mid) / p.span)
            v[inn] = H + (T - H) * u ** 1.7
            u = np.clip((x[~inn] - S[0]) / (S[1] - S[0]), 0, 1)
            right = x[~inn] > S[2]
            u = np.where(right, np.clip((S[3] - x[~inn]) / (S[3] - S[2]), 0, 1), u)
            v[~inn] = 0.72 * H + (T - 0.72 * H) * u ** 1.4
            return v
        for i, (a, b) in enumerate(zip(S, S[1:])):
            _part(w, m, a, b, h, 1.25, slope=(i == 0, i == 2))
        big = 1.45 * float(np.clip(p.span / 190.0 + 0.18, 0.34, 1.15))
        for c in S[1:3]:                                   # the heaviest members of all: the posts over the piers
            z = float(w.z(c)) - k + LOW
            for sg in (-1.0, 1.0):
                A, C = np.array([[c, sg * d.cable, z - 0.5 * big]]), np.array([[c, sg * d.cable, z + T + 0.45 * big]])
                if w.fine > 1:
                    B.laced(m, A, C, 1.35 * big, 1.05 * big, B.Y, "paint", 1.6 * big)
                else:
                    m.bars(A, C, rect(1.35 * big, 1.05 * big), B.Y, "paint")
        parts = [(S[0] + g, S[-1] - g)]
    else:
        curved = p.span > 62 and H > 7.0
        for a, b in zip(S, S[1:]):
            def h(x, a=a, b=b):
                u = np.abs(2 * (np.asarray(x, float) - 0.5 * (a + b)) / (b - a))
                return H * (1 - 0.34 * u ** 2) if curved else np.full(np.shape(x), H)
            _part(w, m, a + g, b - g, h, 1.0)
        parts = [(a + g, b - g) for a, b in zip(S, S[1:])]
    for a, b in parts:
        D.roadway(w, m, a, b, lamps=False)
        for sg in (-1.0, 1.0) if p.edits.get("lamps") is not False else ():
            for q in np.arange(a + 9.0, b - 5, 27.0):
                y = sg * (d.cable - 0.9)
                z = float(w.z(q)) + 5.1
                if (H if not out else H) + float(w.z(q)) - k > z + 0.4:
                    B.block(m, (q - 0.12, y - 0.3, z), (q + 0.12, y + 0.3, z + 0.1), "zinc", 0.02)
                    B.block(m, (q - 0.09, y - 0.26, z - 0.012), (q + 0.09, y + 0.26, z), "lamp")
                    m.bars([(q, y + sg * 0.25, z + 0.06)], [(q, sg * d.cable, z + 0.06)], rect(0.05, 0.05), Z, "zinc")
                    w.lamps.append((q, y, z - 0.1))
    dd = _dd(p)
    old = p.year < 1925
    for c in S:
        D.expansion(w, m, c, p.span > 150)
        if 1.0 < c < p.L - 1.0:
            big = out and c in S[1:3]
            D.footing(w, m, c, dd, (-d.cable, d.cable), thick=float(np.clip(p.span / (26 if big else 34), 1.8, 9.0)), shape="wall", half=d.cable + 1.1)
            zs = float(w.z(c)) - dd                         # shoes that bring the frames' load down to the bearings
            t = float(np.clip(p.span / 190.0 + 0.18, 0.34, 1.15))
            top_ = float(w.z(c)) - k + LOW - 0.3 * t
            for sg in (-1.0, 1.0):
                for u in ((0.0,) if big else (-0.62, 0.62)) if out or c not in (S[0], S[-1]) else ((0.62,) if c == S[0] else (-0.62,)):
                    v = 1.5 * t if big else 0.42
                    B.loft(m, [B.ring(c + u, sg * d.cable, zs + e, v * f, 0.62 * t * f + 0.12) for e, f in ((0.0, 1.0), (0.10, 1.0))] + [B.ring(c + u, sg * d.cable, top_, 0.55 * v, 0.5 * t)], "paint")
                    if w.fine and big:                      # ribs on its sides
                        for q in (-0.5, 0.0, 0.5):
                            B.block(m, (c + q * v - 0.03, sg * d.cable - 0.62 * t - 0.10, zs + 0.08), (c + q * v + 0.03, sg * d.cable + 0.62 * t + 0.10, 0.5 * (zs + top_)), "paint")
            if p.water(c) is not None and p.ships is not None:
                sg = 1.0 if c < p.mid else -1.0
                D.scale_board(w, m, c + sg * (0.5 * float(np.clip(p.span / 26, 1.8, 9.0)) + 0.25), 0.5 * d.cable, sg, p.water(c), 7.0, sg)
    del old
    a, b = max(S[0], 0.0), min(S[-1], p.L)
    D.approaches(w, m, a if a > 1 else 0.0, b if b < p.L - 1 else p.L, end=dd, step=None)
    if p.ships is not None:
        z = float(w.z(p.mid))
        D.marks(w, m, p.mid, z - dd, z)
    if p.span > 160:
        D.cradle(w, m, p.mid + 0.2 * p.span, dd)
