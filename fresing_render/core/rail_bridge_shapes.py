"""The shapes of a railway's bridges (task 0904g): a concrete beam on piers, steel beams, a steel lattice frame, with their abutments, bearings,
walkways and railings. No Blender. Sizes from ``rail_works.Site``; usual proportions that look right, no design.

``build(site, ground, things)`` -> ``rail_work_mesh.Mesh`` in world places. ``ground(x, y)``: heights with everything in it."""

from __future__ import annotations

import math

import numpy as np

from . import rail_profiles as P
from . import rail_works as RW
from .rail_work_mesh import Mesh, angle, i_beam, rect, tube, unit

GAP = 0.02                       # m: half the gap between two spans
SHELF = 0.28                     # m between a pier's top and the beam: plinth and bearing
Z = np.array([0.0, 0.0, 1.0])
RAIL_HIGH = 1.1


def build(s: RW.Site, ground, things=()) -> Mesh:
    m = Mesh(int(s.a * 10) + 17)
    busy = RW.crossed(s, things)
    at = RW.supports(s, busy)
    span = float(np.diff(at).max())
    under = s.under()
    {"concrete": _concrete, "girder": _girders, "truss": _truss}[s.kind.id](m, s, at, under)
    for u in at[1:-1]:
        _pier(m, s, float(u), ground, under)
    for u, way in ((0.0, -1.0), (s.length, 1.0)):
        _abutment(m, s, u, way, ground, under)
    m.info = {"spans": len(at) - 1, "span": span, "at": at}
    return m


def along(s, a: float, b: float, most: float = 2.0, sag: float = 0.004) -> np.ndarray:
    k = np.abs(s.track.line.at(s.m(np.linspace(a, b, 9)))[2]).max()
    d = min(most, math.sqrt(8 * sag / k)) if k > 1e-6 else (b - a if _flat_there(s, a, b) else most)
    return np.linspace(a, b, max(2, int(math.ceil((b - a) / max(d, 0.5))) + 1))


def _flat_there(s, a, b) -> bool:
    u = np.linspace(a, b, 9)
    l, r = s.edges(u)
    z = s.height(u)
    line = lambda v: np.abs(v - np.interp(u, [a, b], [v[0], v[-1]])).max() < 0.003            # noqa: E731
    return line(l) and line(r) and line(z)


def _ends(s, a, b) -> tuple:
    """Where a span's beams begin and end: by the gap to the next one, or in front of the abutment's back wall."""
    r = RW.rest(s.step) + 0.03
    return a + (GAP if a > 0 else r), b - (GAP if b < s.length else r)


def flat(P, n):
    """Places and their left as (n, 3) unit vectors ahead, left."""
    left = np.concatenate([n, np.zeros((len(n), 1))], 1)
    return np.stack([left[:, 1], -left[:, 0], np.zeros(len(left))], 1), left


# --------------------------------------------------------------------------------------------------------------------
# concrete

def deck_edges(s, u):
    l, r = s.edges(u)
    return l + s.beside, r - s.beside


def soles(s, u):
    """The box beam's bottom: (left, right) edges."""
    a, b = deck_edges(s, np.asarray(u, float))
    w = 0.29 * (a - b)
    c = 0.5 * (a + b)
    return c + w, c - w


def _concrete(m, s, at, under):
    zt = -s.base
    for a, b in zip(at, at[1:]):
        u = along(s, *_ends(s, a, b))
        p, _d, n = s.at(u)
        E, W = deck_edges(s, u)
        bl, br = soles(s, u)
        half = []
        for e, bo, sg in ((E, bl, 1.0), (W, br, -1.0)):
            i = e - sg * (RW.WAY + RW.UPSTAND)
            x = [i, i, i + sg * 0.02, e - sg * RW.WAY, e - sg * RW.WAY, e - sg * 0.24, e - sg * 0.24, e, e, e - sg * 0.03, e - sg * 0.16, e - sg * 0.20,
                 bo + sg * 0.55, bo + sg * 0.10, bo - sg * 0.02]
            z = [zt, -0.32, -0.30, -0.30, -0.46, -0.46, -0.34, -0.36, zt - 0.36, zt - 0.40, zt - 0.40, zt - 0.20,
                 zt - 0.46, -under + 0.12, -under]
            half.append((np.stack(np.broadcast_arrays(*x), 1), np.array(z)))
        y = np.concatenate([half[0][0], half[1][0][:, ::-1]], 1)
        z = np.concatenate([half[0][1], half[1][1][::-1]])
        prof = np.stack([y, np.broadcast_to(z, y.shape)], -1)
        m.sweep(p, n, prof, "concrete", along=u, up=np.concatenate([np.arange(15) * 0.35, np.arange(15)[::-1] * 0.35 + 9.0]),
                low=np.clip(np.where(z > zt - 0.45, -0.34 - z, zt - 0.2 - z), 0.0, 4.0))
        for sg, e in ((1.0, E), (-1.0, W)):
            _railing(m, s, u, e - sg * 0.12, -0.35, sg)
    v = np.asarray(at[1:-1], float)
    if len(v):                                             # the joint's steel edge on the walkway
        p, d, n = s.at(v)
        t, left = flat(p, n)
        for e, sg in zip(deck_edges(s, v), (1.0, -1.0)):
            o = p + left * (e - sg * (0.5 * RW.WAY + 0.12))[:, None] + Z * -0.452
            m.boxes(o, t * 0.11, left * 0.28, Z * 0.008, "zinc")


def _railing(m, s, u, y, z, sg, bars=3, first=True):
    """Posts, a handrail and bars between, along the line ``y`` (per ``u``) at height ``z`` over the rails' tops."""
    a, b = float(u[0]), float(u[-1])
    k = max(1, int(round((b - a) / 1.9)))
    v = np.linspace(a + 0.10, b - 0.10, k + 1)
    p, d, n = s.at(v)
    t, left = flat(p, n)
    yv = np.interp(v, u, y)
    o = p + left * yv[:, None] + Z * z
    m.bars(o, o + Z * (RAIL_HIGH - 0.02), i_beam(0.055, 0.07, 0.007, 0.006), t, "zinc")
    m.boxes(o + Z * 0.008, t * 0.075, left * 0.06, Z * 0.008, "zinc")
    m.bolts(np.concatenate([o + t * 0.055 * i + left * 0.04 * j + Z * 0.016 for i in (1, -1) for j in (1, -1)]), Z, 0.010, 0.014, "zinc")
    for h, sec in [(RAIL_HIGH, tube(0.024, 8))] + [(RAIL_HIGH * (i + 1) / (bars + 1), tube(0.012, 6)) for i in range(bars)]:
        q = o + Z * h
        m.bars(q[:-1], q[1:], sec, Z, "zinc", smooth=True)


# --------------------------------------------------------------------------------------------------------------------
# what it stands on

def carrying(s, u):
    """Where the beams lie at ``u``: (left, right) of the outermost ones, and all of them."""
    u = np.atleast_1d(np.asarray(u, float))
    if s.kind.id == "concrete":
        a, b = soles(s, u)
        return np.stack([a - 0.55, b + 0.55], 1)
    if s.kind.id == "truss":
        l, r = s.edges(u)
        return np.stack([l + s.beside + TRUSS_OUT, r - s.beside - TRUSS_OUT], 1)
    return np.stack([o + sg * girder_half(s) for o in s.lane_offsets(u) for sg in (1, -1)], 1)


def _low(s, ground, u, y0, y1, spread=0.8):
    v, y = np.meshgrid([u - spread, u, u + spread], np.linspace(y0, y1, 4), indexing="ij")
    p, _d, n = s.at(v.ravel())
    q = p[:, :2] + n * y.ravel()[:, None]
    return np.asarray(ground(q[:, 0], q[:, 1]), float)


def _round_end(half, thick, n=7):
    """A wall seen from above with round ends: points (across, along)."""
    w = np.linspace(-0.5 * math.pi, 0.5 * math.pi, n)
    r = 0.5 * thick
    e = np.stack([half - r + r * np.cos(w), r * np.sin(w)], 1)
    return np.concatenate([e, -e])


def _column(m, o, t, left, rings, mat):
    """A piece built up of level rings: [(outline (k, 2) = (across, along), height), …] from below."""
    k = len(rings[0][0])
    V = np.concatenate([o[None] * [1, 1, 0] + left * q[:, :1] + t * q[:, 1:] + Z * h for q, h in rings])
    i, j = np.meshgrid(np.arange(len(rings) - 1), np.arange(k), indexing="ij")
    i, j = i.ravel(), j.ravel()
    side = np.stack([i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j], 1)
    fan = np.stack([np.zeros(k - 2, int), np.arange(1, k - 1), np.arange(2, k)], 1)
    q = rings[0][0]
    ring = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    at = np.stack([np.tile(ring, len(rings)), V[:, 2], np.full(len(V), m.rng.random())], 1)
    m.add(V, [side, fan[:, ::-1], fan + (len(rings) - 1) * k], mat, at, V[:, 2].max() - V[:, 2])


def _bearings(m, s, u, zs, half_along=0.24):
    """A plinth and a bearing under every beam; ``zs``: their underside (world), the beam's (world)."""
    ys = carrying(s, u)[0]
    ys = ys[np.isfinite(ys)]
    p, _d, n = s.at(np.array([u]))
    t, left = flat(p, n)
    o = p * [1, 1, 0] + left * ys[:, None]
    a, b = zs
    c = a + 0.55 * (b - a)
    k = len(ys)
    m.boxes(o + Z * (0.5 * (a - 0.03 + c)), t * (half_along + 0.10), left * 0.36, Z * (0.5 * (c - a + 0.03)), "concrete", 0.015)
    m.boxes(o + Z * (c + 0.35 * (b - c)), np.broadcast_to(t * half_along, (k, 3)), left * 0.24, Z * 0.35 * (b - c), "rubber")
    m.boxes(o + Z * (c + 0.85 * (b - c)), np.broadcast_to(t * (half_along + 0.03), (k, 3)), left * 0.27, Z * 0.15 * (b - c) , "steel")


def _pier(m, s, u, ground, under):
    p, _d, n = s.at(np.array([u]))
    t, left = flat(p, n)
    t, left, o = t[0], left[0], p[0]
    ys = carrying(s, u)[0]
    y1, y0 = float(np.nanmax(ys)), float(np.nanmin(ys))
    top = float(o[2]) - under - SHELF
    c, half = 0.5 * (y0 + y1), 0.5 * (y1 - y0) + 0.62
    g = _low(s, ground, u, y0, y1)
    foot = float(g.min()) - 1.2
    high = top - float(g.mean())
    if high < 0.4:
        return
    thick = float(np.clip(0.75 + 0.075 * high, 1.05, 2.4))
    at = o + left * c
    if s.kind.id == "concrete":
        slim = max(half - 0.15, 0.8)
        body, cap = _round_end(slim, thick), _round_end(half + 0.10, thick + 0.30)
        neck = _round_end(half + 0.10, thick + 0.30)
        if high > 2.2:
            _column(m, at, t, left, [(_round_end(slim + 0.012 * high, thick + 0.02 * high), foot), (body, top - 1.15), (cap, top - 0.62), (cap, top - 0.05), (neck * 0.985, top)], "concrete")
        else:
            _column(m, at, t, left, [(cap, foot), (cap, top - 0.05), (cap * 0.985, top)], "concrete")
        if high > 3.0 and slim > 1.2:                      # a shallow field in each face, its edges catch the light
            w = 0.5 * (slim - 0.5 * thick)
            for sg in (1.0, -1.0):
                z0, z1 = float(g.max()) + 0.8, top - 1.6
                if z1 - z0 > 0.8:
                    for i in (-1.0, 1.0):
                        x = at * [1, 1, 0] + left * (i * w) + t * sg * (0.5 * thick + 0.012)
                        m.boxes(x + Z * (0.5 * (z0 + z1)), t * 0.035, left * 0.09, Z * (0.5 * (z1 - z0)), "concrete", 0.03)
    else:                                                  # stone-like, stepped: heavier, with a cap that stands out
        body = _round_end(half, thick + 0.2, 9)
        wide = _round_end(half + 0.022 * high + 0.05, thick + 0.2 + 0.05 * high, 9)
        cap = _round_end(half + 0.14, thick + 0.48, 9)
        _column(m, at, t, left, [(wide, foot), (body, top - 0.45)], "wall")
        _column(m, at, t, left, [(cap * 0.97, top - 0.47), (cap, top - 0.42), (cap, top - 0.05), (cap * 0.98, top)], "concrete")
        if high > 3.0:
            plinth = _round_end(half + 0.34, thick + 0.75, 9)
            _column(m, at, t, left, [(plinth, foot), (plinth, float(g.max()) + 0.55), (plinth * 0.95, float(g.max()) + 0.68)], "wall")
    for du in (-1.0, 1.0) if s.kind.id != "concrete" else (0.0,):
        _bearings(m, s, u + 0.36 * du, (top, float(o[2]) - under), 0.14 if du else 0.30)


def _abutment(m, s, u, way, ground, under):
    """The wall a dam ends at, with a shelf for the beams, a wall behind them that holds the stones, and shoulders that fall with the slope."""
    th, r_ = RW.thick(s.step), RW.rest(s.step)
    p, _d, n = s.at(np.array([u]))
    t, left = flat(p, n)
    t, left, o = t[0] * -way, left[0], p[0]                 # ``t`` looks under the bridge
    z = float(o[2])
    E, W = (float(v[0]) for v in deck_edges(s, np.array([u])))
    if s.kind.id == "truss":
        E, W = E + 2 * TRUSS_OUT, W - 2 * TRUSS_OUT
    if s.deck == "timber":
        l, r = s.edges(np.array([u]))
        E, W = max(E, float(l[0]) + s.half), min(W, float(r[0]) - s.half)
    zw = z - 0.46 if s.kind.id == "concrete" else z - s.base + 0.30
    g = _low(s, ground, u - way * (r_ + 1.0), W - 1.0, E + 1.0, 0.3)
    foot = float(min(g.min(), z - under - 0.8)) - 1.2
    shelf = z - under - SHELF
    mat = "concrete" if s.kind.id == "concrete" else "wall"

    def block(a, b, y0, y1, z0, z1, mat, edge=0.02):
        c = o * [1, 1, 0] + t * (0.5 * (a + b)) + left * (0.5 * (y0 + y1)) + Z * (0.5 * (z0 + z1))
        m.boxes([c], t * (0.5 * (b - a)), left * (0.5 * (y1 - y0)), Z * (0.5 * (z1 - z0)), mat, edge)
    front = r_ + 0.62
    block(-0.5 * th, front, W - 0.01, E + 0.01, foot, shelf - 0.30, mat)
    block(-0.5 * th, front + 0.08, W - 0.09, E + 0.09, shelf - 0.32, shelf, "concrete")
    down = z - s.sec.down - 0.01
    block(-0.5 * th - 0.25, r_, W, E, shelf - 0.05, down, "concrete")
    if s.deck == "timber":                                 # it holds the last stones before the open timbers
        block(r_ - 0.20, r_, W, E, down - 0.05, z - 0.22, "concrete")
    s_ = z - under - RW.FREE
    fall = max(zw - s_, 0.6)
    for e, sg in ((E, 1.0), (W, -1.0)):                    # shoulders
        out = RW.SLOPE * fall
        A = [(e - sg * 0.32, foot), (e + sg * out, foot), (e + sg * out, s_ + 0.12), (e, zw), (e - sg * 0.32, zw)]
        q = np.array([o * [1, 1, 0] + left * y + Z * h for y, h in A])
        m.plate(q, t, 2 * r_ + 0.10, mat, at=_at(q, left, t, th, m))
        c = [(e + sg * (out + 0.06), s_ + 0.10), (e + sg * (out + 0.06), s_ + 0.30), (e, zw + 0.18), (e - sg * 0.38, zw + 0.18), (e - sg * 0.38, zw - 0.02), (e, zw - 0.02)]
        for part in ([0, 1, 2, 5], [5, 2, 3, 4]):
            q = np.array([o * [1, 1, 0] + left * c[i][0] + Z * c[i][1] for i in part])
            m.plate(q, t, 2 * r_ + 0.24, "concrete")
    _bearings(m, s, u - way * (r_ + 0.30), (shelf, z - under), 0.16)


def _at(q, left, t, th, m):
    k = len(q)
    y = q @ left
    return np.concatenate([np.stack([y, q[:, 2], np.full(k, 0.4)], 1)] * 2)


# --------------------------------------------------------------------------------------------------------------------
# steel beams

def girder_half(s) -> float:
    return 0.5 * s.track.apart + 0.12


def chord(s, a, b, y=0.0):
    """A span's straight beam line: (its two ends (2, 3), ahead, left); ``y`` beside the track, moved to the middle of the bend."""
    p, _d, n = s.at(np.array([a, 0.5 * (a + b), b]))
    q = p + np.concatenate([n, np.zeros((3, 1))], 1) * np.broadcast_to(np.asarray(y, float), 3)[:, None]
    mid = 0.5 * (q[0] + q[2])
    d = (q[1] - mid) * [1, 1, 0] * 0.5
    A, B = q[0] + d, q[2] + d
    t = unit((B - A) * [1, 1, 0])
    return A, B, t, np.array([-t[1], t[0], 0.0])


def plate_girder(m, A, B, t, left, h, top, wide=0.42, stiff=1.5, sides=(1, -1)):
    """A welded beam whose upper edge lies ``top`` over ``A`` … ``B``."""
    off = Z * (top - 0.5 * h)
    m.bars([A + off], [B + off], i_beam(wide, h, 0.036, 0.016), Z, "steel")
    long = float(np.linalg.norm(B - A))
    k = max(2, int(round(long / stiff)))
    f = np.linspace(0.06 / long, 1.0 - 0.06 / long, k + 1)
    o = A + (B - A) * f[:, None] + off
    for sg in sides:
        m.boxes(o + left * sg * (0.25 * wide), t * 0.007, left * (0.235 * wide), Z * (0.5 * h - 0.037), "steel")
    third = A + (B - A) * np.array([0.22, 0.78])[:, None]                    # a second plate on the flanges where the beam works hardest
    m.bars([third[0] + Z * (top - h - 0.012)], [third[1] + Z * (top - h - 0.012)], rect(wide - 0.06, 0.024), Z, "steel")
    return o


def _girders(m, s, at, under):
    h = s.beam()
    top = -under + h
    g = girder_half(s)
    for a, b in zip(at, at[1:]):
        a, b = _ends(s, a, b)
        u3 = np.array([a, 0.5 * (a + b), b])
        lanes = [o for o in s.lane_offsets(u3) if np.isfinite(o).any()]
        lanes = [np.where(np.isfinite(o), o, np.nanmean(o)) for o in lanes]
        for o in lanes:
            rows = []
            for sg in (1.0, -1.0):
                A, B, t, left = chord(s, a, b, o + sg * g)
                rows.append(plate_girder(m, A, B, t, left, h, top))
            L, R = rows
            k = min(len(L), len(R))
            L, R = L[:k:2], R[:k:2]
            sec = angle(0.10, 0.012)
            u_, w_ = Z * (0.5 * h - 0.16), Z * (-0.5 * h + 0.16)
            m.bars(L + u_, R + w_, sec, Z, "steel")
            m.bars(L + w_, R + u_, sec, Z, "steel")
            m.bars(L + u_, R + u_, sec, Z, "steel")
            m.bars(L + w_, R + w_, sec, Z, "steel")
            if len(L) > 1:                                 # wind bracing under the top flanges
                m.bars(L[:-1] + u_, R[1:] + u_, sec, Z, "steel")
                m.bars(L[:-1] + w_, R[1:] + w_, sec, Z, "steel")
        u = along(s, a, b, 1.5)
        if s.deck == "timber":
            timbers(m, s, u)
        else:
            _trough(m, s, u, -s.base)
        _side_walks(m, s, u, top if s.deck == "timber" else -s.base - 0.16)


def _trough(m, s, u, z, edge=None):
    """A steel deck with upright sides that holds the stones."""
    p, _d, n = s.at(u)
    l, r = s.edges(u)
    e = s.foot + 0.12
    top = -0.30
    y = [l + e + 0.02, l + e + 0.02, l + e, l + e, r - e, r - e, r - e - 0.02, r - e - 0.02]
    h = [z - 0.022, top, top, z, z, top, top, z - 0.022]
    prof = np.stack([np.stack(y, 1), np.broadcast_to(np.array(h), (len(u), 8))], -1)
    m.sweep(p, n, prof, "steel", along=u)
    c = max(2, int(round((u[-1] - u[0]) / 0.6)))
    v = np.linspace(u[0] + 0.08, u[-1] - 0.08, c + 1)
    p, _d, n = s.at(v)
    t, left = flat(p, n)
    l, r = s.edges(v)
    m.bars(p + left * (r - e)[:, None] + Z * (z - 0.10), p + left * (l + e)[:, None] + Z * (z - 0.10), rect(0.014, 0.156), Z, "steel")
    for y, sg in ((l + e + 0.02, 1.0), (r - e - 0.02, -1.0)):
        o = p + left * (y + sg * 0.05)[:, None] + Z * (0.5 * (z + top) - 0.01)
        m.boxes(o, t * 0.006, left * 0.05, Z * (0.5 * (top - z)), "steel")
        f = p + left * (y + sg * 0.04)[:, None] + Z * (top + 0.01)
        m.bars(f[:-1], f[1:], rect(0.15, 0.02), Z, "steel")


def timbers(m, s, u, long=2.7):
    """Bridge timbers across the beams with the rails' plates on them and guard rails between the rails."""
    t = s.track
    a, b = float(u[0]), float(u[-1])
    k = max(1, int(round((b - a) / 0.60)))
    v = a + (np.arange(k) + 0.5) * (b - a) / k
    p, _d, n = s.at(v)
    ahead, left = flat(p, n)
    seat = -t.rail.height - 0.01
    offs = [o for o in s.lane_offsets(v)]
    for o in offs:
        on = np.isfinite(o)
        if not on.any():
            continue
        q, x, y = p[on] + left[on] * o[on][:, None], ahead[on], left[on]
        j = m.rng.uniform(-0.012, 0.012, (len(q), 2))
        c = q + Z * (seat - 0.018 - 0.5 * RW.TIMBER) + y * j[:, :1] * 3 + x * j[:, 1:]
        m.boxes(c, x * 0.12, y * (0.5 * long), Z * (0.5 * RW.TIMBER - 0.002), "timber", 0.008)
        for sg in (1.0, -1.0):
            r = q + y * (sg * 0.5 * t.apart)
            m.boxes(r + Z * (seat - 0.009), x * 0.085, y * 0.18, Z * 0.009, "rail", 0.004)
            m.bolts(np.concatenate([r + x * 0.045 * i + y * d + Z * seat for i in (1, -1) for d in (0.125, -0.125)]), Z, 0.018, 0.035, "rail")
            m.bolts(q + y * (sg * girder_half(s) + 0.17) + Z * (seat - 0.018), Z, 0.02, 0.02, "zinc")
        ring = P.outline(t.rail.id, "far").p                # guard rails: a worn rail on its foot, 0.25 m inside each rail (REF-track.md)
        w = np.concatenate([[a], v[on], [b]]) if on.all() else v[on]
        P_, _d, N_ = s.at(w)
        off = np.interp(w, v[on], o[on])
        for sg in (1.0, -1.0):
            y_ = off + sg * (0.5 * t.gauge - 0.25)
            prof = np.broadcast_to(ring, (len(w), *ring.shape)).copy()
            prof[..., 0] += y_[:, None]
            prof[..., 1] -= 0.004
            m.sweep(P_, N_, prof, "rail", along=w)


def _side_walks(m, s, u, z, brackets=True, inner=None, wide=0.80):
    """A grating walkway beside the outermost track on both sides, on brackets, and planks between the tracks."""
    a, b = float(u[0]), float(u[-1])
    k = max(1, int(round((b - a) / 1.5)))
    v = np.linspace(a + 0.06, b - 0.06, k + 1)
    p, _d, n = s.at(v)
    t, left = flat(p, n)
    l, r = s.edges(v)
    if inner is None:
        inner = 1.48 if s.deck == "timber" else s.foot + 0.20
    zg = (-0.20 if s.deck == "timber" else -0.30) - 0.02
    for e, sg in ((l, 1.0), (r, -1.0)):
        i, o = e + sg * inner, e + sg * (inner + wide)
        A, B = p + left * i[:, None], p + left * o[:, None]
        w = p + left * (e + sg * (girder_half(s) + 0.02))[:, None]
        if brackets:
            m.bars(w + Z * (zg - 0.09), B + Z * (zg - 0.09), i_beam(0.07, 0.10, 0.008, 0.006), Z, "steel")
            m.bars(w + Z * (min(z, zg - 0.3) - 0.35), B + Z * (zg - 0.13) - left * sg * 0.12, angle(0.07, 0.009), Z, "steel")
        q = 0.5 * (A + B) + Z * (zg - 0.018)
        m.bars(q[:-1] + t[:-1] * 0.006, q[1:] - t[1:] * 0.006, rect(wide - 0.03, 0.032), Z, "zinc")
        for d in (0.02, wide - 0.02):                      # the panels' upright edge
            c = p + left * (e + sg * (inner + d))[:, None] + Z * (zg + 0.02)
            m.bars(c[:-1], c[1:], rect(0.008, 0.12), Z, "zinc")
        _railing(m, s, np.linspace(a, b, len(v)), np.interp(np.linspace(a, b, len(v)), v, o + sg * 0.03), zg - 0.12, sg, 2)


# --------------------------------------------------------------------------------------------------------------------
# the lattice bridge

TRUSS_OUT = 0.30                 # m from the free room beside the track to the middle of a frame


def truss_shape(s, long: float) -> tuple:
    """(panels, how high its frames are from the lower chord's middle to the upper one's)."""
    high = float(np.clip(long / 7.5, 7.0, 11.5))
    n = max(4, 2 * int(round(long / (0.95 * high) / 2 * 1.0)))
    while long / n > 8.5:
        n += 2
    return n, high


def _truss(m, s, at, under):
    zl = -under + 0.42                                      # the lower chord's middle
    for a, b in zip(at, at[1:]):
        a, b = _ends(s, a, b)
        long = b - a
        n, high = truss_shape(s, long)
        u3 = np.array([a, 0.5 * (a + b), b])
        l, r = s.edges(u3)
        e = s.beside + TRUSS_OUT
        big = float(np.clip(long / 130.0, 0.34, 0.75))
        frames = []
        for y, sg in ((l + e, 1.0), (r - e, -1.0)):
            A, B, t, left = chord(s, a, b, np.full(3, y.max() if sg > 0 else y.min()))
            f = np.linspace(0.0, 1.0, n + 1)[:, None]
            lo = A + (B - A) * f + Z * zl
            up = lo + Z * high
            frames.append((lo, up, t, left * sg))
            _frame(m, lo, up, t, left * sg, big)
        (Ll, Lu, t, _), (Rl, Ru, _t, _) = frames
        across = unit(Ll[0] - Rl[0])
        fb = s.beam() - 0.10
        ztop = -s.base - (0.18 if s.deck == "ballast" else 0.0) - zl
        o1, o2 = Rl + Z * (ztop - 0.5 * fb), Ll + Z * (ztop - 0.5 * fb)      # cross beams, long beams between them under every track
        m.bars(o1, o2, i_beam(0.34, fb, 0.030, 0.016), Z, "steel")
        for v in np.linspace(-0.4, 0.4, 5):
            c = 0.5 * (o1 + o2) + (o2 - o1) * v
            for sg in (1, -1):
                m.boxes(c + t * sg * 0.085, t * 0.07, across * 0.006, Z * (0.5 * fb - 0.032), "steel")
        u = np.linspace(a, b, n + 1)
        lanes = s.lane_offsets(u)
        p, _d, nn = s.at(u)
        _t2, left = flat(p, nn)
        for o in lanes:
            o = np.where(np.isfinite(o), o, np.nanmean(o)) if np.isfinite(o).any() else None
            if o is None:
                continue
            for sg in (1.0, -1.0):
                q = p + left * (o + sg * girder_half(s))[:, None] + Z * (zl + ztop - 0.31)
                m.bars(q[:-1] + t * 0.01, q[1:] - t * 0.01, i_beam(0.26, 0.60, 0.022, 0.012), Z, "steel")
                for f in (0.25, 0.5, 0.75):
                    c = q[:-1] + (q[1:] - q[:-1]) * f
                    m.boxes(np.concatenate([c + left[:-1] * 0.065, c - left[:-1] * 0.065]), t * 0.005, across * 0.055, Z * 0.277, "steel")
        sec = angle(0.13, 0.014)
        low = Z * (ztop - fb - 0.02)
        m.bars(Rl[:-1] + low, Ll[1:] + low, sec, Z, "steel")                  # wind bracing below
        m.bars(Ll[:-1] + low, Rl[1:] + low, sec, Z, "steel")
        U1, U2 = Lu[1:-1], Ru[1:-1]                                          # … and above: struts, crosses, sway frames
        d = 0.5 * big
        m.bars(U1, U2, i_beam(0.22, 0.30, 0.014, 0.010), Z, "steel")
        m.bars(U1[:-1] + Z * 0.05, U2[1:] + Z * 0.05, i_beam(0.15, 0.15, 0.010, 0.008), Z, "steel")
        m.bars(U2[:-1] + Z * 0.05, U1[1:] + Z * 0.05, i_beam(0.15, 0.15, 0.010, 0.008), Z, "steel")
        room = 6.35
        drop = min(high + zl - room, 1.7)
        if drop > 0.5:
            for x, y in ((U1[1:-1], U2[1:-1]),):
                if len(x):
                    m.bars(x - Z * drop, y - Z * drop, i_beam(0.16, 0.18, 0.012, 0.008), Z, "steel")
                    c = 0.5 * (x + y)
                    m.bars(x - Z * drop, c - Z * 0.12, angle(0.10, 0.012), Z, "steel")
                    m.bars(y - Z * drop, c - Z * 0.12, angle(0.10, 0.012), Z, "steel")
        for i, j in ((0, 1), (n, n - 1)):                                     # the portal: a frame in the plane of the end posts
            pl, pr = Lu[j] - Ll[i], Ru[j] - Rl[i]
            f = min((room + 0.15 - zl) / high, 0.94)
            q1, q2 = Ll[i] + pl * f, Rl[i] + pr * f
            nrm = unit(np.cross(unit(pl), across))
            m.bars([q1], [q2], i_beam(0.24, 0.34, 0.016, 0.010), unit(pl), "steel")
            top1, top2 = Lu[j] - pl * 0.02, Ru[j] - pr * 0.02
            k = max(2, int(round(np.linalg.norm(top1 - top2) / max(1.2 * np.linalg.norm(top1 - q1), 0.8))))
            w = np.linspace(0, 1, 2 * k + 1)[:, None]
            zig = np.where(np.arange(2 * k + 1)[:, None] % 2 == 0, q1 + (q2 - q1) * w, top1 + (top2 - top1) * w)
            m.bars(zig[:-1], zig[1:], angle(0.11, 0.012), nrm, "steel")
            for q, v, sg in ((q1, pl, -1.0), (q2, pr, 1.0)):                   # knees
                e_ = unit(v)
                P3 = np.array([q - e_ * 0.10 + across * sg * 0.10, q - e_ * 1.15 + across * sg * 0.12, q - e_ * 0.10 + across * sg * 1.15])
                m.plate(P3, nrm, 0.016, "steel")
        v = along(s, a, b, 1.5)
        if s.deck == "timber":
            timbers(m, s, v)
        else:
            _trough(m, s, v, -s.base)
        _outside_walk(m, frames)


def _outside_walk(m, frames):
    """Outside the left frame: a walkway on brackets from the cross beams."""
    lo, _up, t, out = frames[0]
    n = len(lo)
    f = np.linspace(0, n - 1, 3 * (n - 1) + 1)
    i = np.minimum(f.astype(int), n - 2)
    c = lo[i] + (lo[i + 1] - lo[i]) * (f - i)[:, None] + Z * 0.62
    m.bars(lo + out * 0.2 + Z * 0.45, lo + out * 1.18 + Z * 0.53, i_beam(0.10, 0.16, 0.010, 0.007), Z, "steel")
    m.bars(lo + out * 0.2 + Z * -0.12, lo + out * 1.02 + Z * 0.46, angle(0.08, 0.010), Z, "steel")
    q = c + out * 0.70
    m.bars(q[:-1] + t * 0.005, q[1:] - t * 0.005, rect(0.88, 0.035), Z, "zinc")
    for y in (0.24, 1.16):
        m.bars((c + out * y)[:-1] + Z * 0.03, (c + out * y)[1:] + Z * 0.03, rect(0.008, 0.14), Z, "zinc")
    k = max(1, int(round(np.linalg.norm(lo[-1] - lo[0]) / 1.9)))
    g = np.linspace(0, 1, k + 1)[:, None]
    o = c[0] + (c[-1] - c[0]) * g + out * 1.19 + Z * -0.10
    m.bars(o, o + Z * 1.2, i_beam(0.055, 0.07, 0.007, 0.006), t, "zinc")
    for h, r in ((1.2, 0.024), (0.82, 0.012), (0.46, 0.012)):
        m.bars(o[:-1] + Z * h, o[1:] + Z * h, tube(r, 8 if r > 0.02 else 6), Z, "zinc", smooth=True)


def _box_member(m, A, B, w, h, up):
    """A closed member: two sides that stand out over its plates, as riveted and welded frames have them."""
    m.bars(A, B, i_beam(w, h, 0.10 * h, 0.72 * w), up, "steel")


def _frame(m, lo, up, t, out, big):
    """One frame: chords, sloping end posts, uprights, sloping members, plates and bolts where they meet. ``out``: away from the track."""
    n = len(lo) - 1
    _box_member(m, [lo[0] - t * 0.25], [lo[-1] + t * 0.25], big, big * 1.12, out)
    _box_member(m, [up[1] - t * 0.1], [up[-2] + t * 0.1], big, big * 1.12, out)
    _box_member(m, [lo[0], lo[-1]], [up[1], up[-2]], big, big * 1.08, out)
    slim = 0.68 * big
    m.bars(lo[1:-1], up[1:-1], i_beam(0.75 * slim, big * 0.92, 0.024, 0.014), out, "steel")          # uprights
    A, B = [], []
    for i in range(1, n - 1):                              # sloping members: towards the middle downwards, a W over the middle
        a, b = (up[i], lo[i + 1]) if i < n / 2 else (lo[i], up[i + 1])
        A.append(a)
        B.append(b)
    if A:
        m.bars(A, B, i_beam(slim, big * 0.92, 0.030, 0.016), out, "steel")
    for row, ids, down in ((lo, range(0, n + 1), 1.0), (up, range(1, n), -1.0)):
        for i in ids:
            w = big * (1.75 if 0 < i < n else 1.45)
            h = big * 2.1
            c = row[i]
            shape = np.array([(-w, -0.56 * big), (w, -0.56 * big), (w, 0.55 * h), (0.62 * w, h), (-0.62 * w, h), (-w, 0.55 * h)]) * [1, down]
            if i in (0, n) and down > 0:
                sg = 1.0 if i == 0 else -1.0
                shape = np.array([(-0.8 * big, -0.56 * big), (w * 1.2, -0.56 * big), (w * 1.2, 0.5 * big), (w, h), (0.35 * big, h), (-0.8 * big, 0.6 * big)]) * [sg, 1]
            for side in (1.0, -1.0):
                q = c + out * side * (0.56 * big + 0.011) + t * shape[:, :1] + Z * shape[:, 1:]
                m.plate(q, out, 0.022, "steel")
                gx, gz = np.meshgrid(np.linspace(-0.82, 0.82, 7) * w, np.array([-0.40, -0.14, 0.14, 0.40]) * big, indexing="ij")
                hx, hz = np.meshgrid(np.array([-0.36, -0.12, 0.12, 0.36]) * w, np.linspace(0.72 * big, 0.92 * h, 4), indexing="ij")
                x = np.concatenate([gx.ravel(), hx.ravel()])
                z = np.concatenate([gz.ravel(), hz.ravel()]) * down
                if i in (0, n):
                    ok = _inside(np.stack([x, z], 1), shape, 0.05)
                    x, z = x[ok], z[ok]
                m.bolts(c + out * side * (0.56 * big + 0.022) + t * x[:, None] + Z * z[:, None], out * side, 0.021, 0.018)


def _inside(p, ring, room=0.0):
    e = np.roll(ring, -1, 0) - ring
    area = float((ring[:, 0] * np.roll(ring[:, 1], -1) - np.roll(ring[:, 0], -1) * ring[:, 1]).sum())
    v = p[:, None] - ring[None]
    c = (e[None, :, 0] * v[..., 1] - e[None, :, 1] * v[..., 0]) / np.linalg.norm(e, axis=1)[None]
    return ((c if area > 0 else -c) > room).all(1)
