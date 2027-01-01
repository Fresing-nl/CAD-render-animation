"""What the shapes of a railway's bridges share (tasks 0904g, 0904i): decks, piers, abutments, bearings, steel beams, walkways and railings. What makes each kind
itself stands in its own file, ``rail_bridge_kinds``; frames of steel in ``rail_bridge_truss``, arches in ``rail_bridge_arches``. No Blender. Sizes from
``rail_works.Site``; usual proportions that look right, no design.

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
    k = s.make
    under = s.under()
    k.build(m, s, at, under, ground)
    if not getattr(k, "piers", False):
        for u in at[1:-1]:
            _pier(m, s, float(u), ground, under)
    if not getattr(k, "ends", False):
        for u, way in ((0.0, -1.0), (s.length, 1.0)):
            abutment(m, s, u, way, ground, k.end_under(s) if hasattr(k, "end_under") else under)
    m.info = {"spans": len(at) - 1, "span": float(np.diff(at).max()), "at": at, "busy": busy, "under": under}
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


def box_deck(m, s, at, under):
    """A smooth concrete box from end to end: walkways, a low wall that holds the stones, railings."""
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


def tray(m, s, a, b, thick=0.35, rail=True):
    """A concrete slab with walkways, the low walls that hold the stones and railings: the deck on beams, on an arch, in stays."""
    zt = -s.base
    u = along(s, a, b)
    p, _d, n = s.at(u)
    E, W = deck_edges(s, u)
    half = []
    for e, sg in ((E, 1.0), (W, -1.0)):
        i = e - sg * (RW.WAY + RW.UPSTAND)
        x = [i, i, i + sg * 0.02, e - sg * RW.WAY, e - sg * RW.WAY, e - sg * 0.24, e - sg * 0.24, e, e, e - sg * 0.03, e - sg * 0.16, e - sg * 0.20, e - sg * 0.95]
        z = [zt, -0.32, -0.30, -0.30, -0.46, -0.46, -0.34, -0.36, zt - 0.30, zt - 0.34, zt - 0.34, zt - 0.20, zt - thick]
        half.append((np.stack(np.broadcast_arrays(*x), 1), np.array(z)))
    y = np.concatenate([half[0][0], half[1][0][:, ::-1]], 1)
    z = np.concatenate([half[0][1], half[1][1][::-1]])
    prof = np.stack([y, np.broadcast_to(z, y.shape)], -1)
    m.sweep(p, n, prof, "concrete", along=u, up=np.concatenate([np.arange(13) * 0.35, np.arange(13)[::-1] * 0.35 + 9.0]), low=np.clip(-0.34 - z, 0.0, 4.0))
    if rail:
        for sg, e in ((1.0, E), (-1.0, W)):
            _railing(m, s, u, e - sg * 0.12, -0.35, sg)
    return u


def _railing(m, s, u, y, z, sg, bars=3, first=True, v=None):
    """Posts, a handrail and bars between, along the line ``y`` (per ``u``) at height ``z`` over the rails' tops; ``v``: where the posts stand."""
    a, b = float(u[0]), float(u[-1])
    k = max(1, int(round((b - a) / 1.9)))
    v = np.linspace(a + 0.10, b - 0.10, k + 1) if v is None else v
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
    f = getattr(s.make, "carrying", None)
    if f is not None:
        return np.asarray(f(s, u), float)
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


def modern(s) -> bool:
    """Whether its piers and ends are plain concrete (else walls of stone or brick)."""
    return getattr(s.make, "PIER", "stone") != "stone"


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
    style = getattr(s.make, "PIER", "stone")
    if style == "columns":                                 # two or more round columns under a beam that sticks out
        k = max(2, int(round(2 * half / 3.2)))
        r0 = float(np.clip(0.42 + 0.022 * high, 0.45, 0.85))
        y = np.linspace(-(half - r0 - 0.15), half - r0 - 0.15, k)
        w = np.linspace(0.0, 2 * math.pi, 17)[:-1]
        for v in y:
            ring = np.stack([v + r0 * np.cos(w), r0 * np.sin(w)], 1)
            _column(m, at, t, left, [(ring, foot), (ring, top - 1.05)], "concrete")
        q = np.array([(-half - 0.15, -r0 - 0.12), (half + 0.15, -r0 - 0.12), (half + 0.15, r0 + 0.12), (-half - 0.15, r0 + 0.12)])
        _column(m, at, t, left, [(q * [0.86, 1.0], top - 1.10), (q, top - 0.62), (q, top)], "concrete")
        z0 = float(g.max())
        q = np.array([(-half, -r0 - 0.30), (half, -r0 - 0.30), (half, r0 + 0.30), (-half, r0 + 0.30)])
        _column(m, at, t, left, [(q, foot), (q, z0 + 0.35), (q * 0.98, z0 + 0.40)], "concrete")
    elif style == "round":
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
            plinth = _round_end(half + 0.34 + 0.022 * high, thick + 0.75 + 0.05 * high, 9)
            _column(m, at, t, left, [(plinth, foot), (plinth, float(g.max()) + 0.55), (plinth * 0.95, float(g.max()) + 0.68)], "wall")
    for du in (-1.0, 1.0) if not getattr(s.make, "WHOLE", False) else (0.0,):
        _bearings(m, s, u + 0.36 * du, (top, float(o[2]) - under), 0.14 if du else 0.30)


def abutment(m, s, u, way, ground, under):
    """The wall a dam ends at, with a shelf for the beams, a wall behind them that holds the stones, and shoulders that fall with the slope."""
    th, r_ = RW.thick(s.step), RW.rest(s.step)
    p, _d, n = s.at(np.array([u]))
    t, left = flat(p, n)
    t, left, o = t[0] * -way, left[0], p[0]                 # ``t`` looks under the bridge
    z = float(o[2])
    E, W = (float(v[0]) for v in deck_edges(s, np.array([u])))
    more = getattr(s.make, "WIDER", 0.0)                    # the frames stand outside the deck
    E, W = E + more, W - more
    if s.deck == "timber":
        l, r = s.edges(np.array([u]))
        E, W = max(E, float(l[0]) + s.half), min(W, float(r[0]) - s.half)
    zw = z - 0.46 if s.deck != "timber" and not s.kind.decks and modern(s) else z - min(s.base, 0.75) + 0.30
    g = _low(s, ground, u - way * (r_ + 1.0), W - 1.0, E + 1.0, 0.3)
    foot = float(min(g.min(), z - under - 0.8)) - 1.2
    shelf = z - under - SHELF
    mat = "concrete" if modern(s) else "wall"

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
    if getattr(s.make, "UPRIGHT", False):                  # the dam's slopes fall beside a wall that reaches the ground
        s_ = min(s_, float(np.median(g)) + 0.15)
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
    _bearings(m, s, u - way * (r_ + getattr(s.make, "SET", 0.30)), (shelf, z - under), 0.16)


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
    m.bars([third[0] + Z * (top - h - 0.012)], [third[1] + Z * (top - h - 0.012)], rect(wide - 0.06, COVER_PLATE), Z, "steel")
    return o


COVER_PLATE = 0.024               # m: under a beam's flange where it works hardest


def girders(m, s, at, under, walks=True):
    h = s.beam() - COVER_PLATE
    for a, b in zip(at, at[1:]):
        span_girders(m, s, *_ends(s, a, b), h, -under + h + COVER_PLATE, walks)


def span_girders(m, s, a, b, h, top, walks=True):
    """One span of steel beams ``h`` high with their upper edge at ``top`` over the rails' tops, two under every track, and its deck."""
    g = girder_half(s)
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
        if len(L) > 1:                                     # wind bracing under the top flanges
            m.bars(L[:-1] + u_, R[1:] + u_, sec, Z, "steel")
            m.bars(L[:-1] + w_, R[1:] + w_, sec, Z, "steel")
    u = along(s, a, b, 1.5)
    if s.deck == "timber":
        timbers(m, s, u)
    else:
        _trough(m, s, u, -s.base)
    if walks:
        _side_walks(m, s, u, top if s.deck == "timber" else -s.base - 0.16)


def walled(m, s, a, b, y, floor, under, xs, highs, corner=1.0, walk=True):
    """A span between two high plate girders whose middles stand ``y`` m beside the outermost tracks: cross beams ``floor`` high between them, the deck on those.
    ``xs`` (0 … 1 along), ``highs``: how high they are; ``corner``: how round their upper ends are."""
    l, r = s.edges(np.array([a, 0.5 * (a + b), b]))
    ztop = -under + floor + 0.02
    rows = []
    for v, sg in ((l + y, 1.0), (r - y, -1.0)):
        A, C, t, left = chord(s, a, b, np.full(3, v.max() if sg > 0 else v.min()))
        _wall_girder(m, A + Z * (-under), C + Z * (-under), t, left * sg, xs, highs, corner)
        rows.append((A, C, t, left * sg))
    (A, C, t, out), (D, E, _t, _o) = rows
    long = float(np.linalg.norm(C - A))
    k = max(3, int(round(long / 2.6)))
    f = np.linspace(0.25 / long, 1.0 - 0.25 / long, k + 1)[:, None]
    p, q = A + (C - A) * f - out * 0.01, D + (E - D) * f + out * 0.01
    h = floor - 0.05
    m.bars(q + Z * (ztop - 0.5 * h), p + Z * (ztop - 0.5 * h), i_beam(0.26, h, 0.024, 0.014), Z, "steel")
    high = np.interp(f[:, 0], xs, highs) - under
    for w, sg in ((p, -1.0), (q, 1.0)):                    # knees from the floor up the girders' inside
        up = np.minimum(high - 0.30, ztop + 1.5)
        for j in range(0, len(w)):
            if up[j] - ztop < 0.4:
                continue
            P3 = np.array([w[j] + out * sg * 0.03 + Z * ztop, w[j] + out * sg * 0.34 + Z * ztop, w[j] + out * sg * 0.10 + Z * up[j], w[j] + out * sg * 0.03 + Z * up[j]])
            m.plate(P3, t, 0.014, "steel")
    sec = angle(0.10, 0.012)
    low = Z * (ztop - h - 0.03)
    m.bars(p[:-1] + low, q[1:] + low, sec, Z, "steel")
    m.bars(q[:-1] + low, p[1:] + low, sec, Z, "steel")
    v = along(s, a, b, 1.5)
    if s.deck == "timber":                                 # long beams between the cross beams, their tops level with them
        for o in s.lane_offsets(np.array([a, 0.5 * (a + b), b])):
            if not np.isfinite(o).any():
                continue
            o = np.where(np.isfinite(o), o, np.nanmean(o))
            for sg in (1.0, -1.0):
                F, G, t2, _l = chord(s, a, b, o + sg * girder_half(s))
                w = F + (G - F) * f
                w = np.vstack([F[None] + t2 * 0.02, w, G[None] - t2 * 0.02])
                m.bars(w[:-1] + t2 * 0.008 + Z * (ztop - 0.19), w[1:] - t2 * 0.008 + Z * (ztop - 0.19), i_beam(0.24, 0.38, 0.022, 0.012), Z, "steel")
        timbers(m, s, v)
    else:
        _trough(m, s, v, -s.base)
    if walk:                                               # a walkway outside the left one
        n = max(2, int(round(long / 1.8)))
        f = np.linspace(0.1 / long, 1 - 0.1 / long, n + 1)[:, None]
        w = A + (C - A) * f + out * 0.03 + Z * (-0.30)
        o = w + out * 0.98
        m.bars(w - Z * 0.09, o - Z * 0.09, i_beam(0.07, 0.10, 0.008, 0.006), Z, "steel")
        m.bars(w - Z * 0.75, o - Z * 0.14 - out * 0.08, angle(0.07, 0.009), Z, "steel")
        c = 0.5 * (w + o) - Z * 0.024 + out * 0.08
        m.bars(c[:-1] + t * 0.006, c[1:] - t * 0.006, rect(0.78, 0.032), Z, "zinc")
        ch = o + out * 0.04 - Z * 0.085
        m.bars(ch[:-1], ch[1:], rect(0.075, 0.09), Z, "steel")
        q = ch + Z * 0.045
        m.bars(q, q + Z * 1.13, i_beam(0.055, 0.07, 0.007, 0.006), t, "zinc")
        for z_, r_ in ((1.14, 0.024), (0.78, 0.012), (0.42, 0.012)):
            m.bars(q[:-1] + Z * z_, q[1:] + Z * z_, tube(r_, 8 if r_ > 0.02 else 6), Z, "zinc", smooth=True)


def _wall_girder(m, A, C, t, out, xs, highs, corner):
    """A plate girder with its lower edge from ``A`` to ``C``, round upper ends, flanges, stiffeners and rows of rivets."""
    long = float(np.linalg.norm(C - A))
    x, h = np.asarray(xs, float) * long, np.asarray(highs, float)
    d = (C - A) / long
    c = min(corner, 0.8 * h[0], 0.3 * long)
    w = np.linspace(0.0, 0.5 * math.pi, 7)
    line = [(c - c * math.cos(v), h[0] - c + c * math.sin(v)) for v in w] + list(zip(x[1:-1], h[1:-1])) + [(long - c + c * math.sin(v), h[-1] - c + c * math.cos(v)) for v in w]
    line = np.array(line)
    ring = np.vstack([[(0.0, 0.0), (long, 0.0)], line[::-1]])
    mid_ = np.array([0.5 * long, 0.4 * h[0]])
    inner = ring - np.sign(ring - mid_) * 0.012               # (the web ends inside its flanges: no two faces in one place)
    P = A + d * inner[:, :1] + Z * inner[:, 1:]
    m.plate(P, out, 0.018, "steel", at=np.concatenate([np.column_stack([ring, np.full(len(ring), 0.5)])] * 2))
    wide = 0.44
    q = A + d * line[:, :1] + Z * line[:, 1:]
    q0 = np.vstack([A[None], q, C[None]])
    s_ = unit(np.diff(q0, axis=0))
    up = np.cross(s_, out)
    mid = 0.5 * (A + C) + Z * 0.3 * h.max()
    up = np.where((((q0[:-1] + q0[1:]) * 0.5 - mid) * up).sum(1)[:, None] < 0, -up, up)
    m.bars(q0[:-1] - up * 0.018 - s_ * 0.006, q0[1:] - up * 0.018 + s_ * 0.006, rect(wide, 0.036), up, "steel")
    m.bars([A + Z * 0.018], [C + Z * 0.018], rect(wide, 0.036), Z, "steel")
    k = max(3, int(round(long / 1.35)))
    f = np.linspace(0.22, long - 0.22, k + 1)
    top = np.interp(f, line[:, 0], line[:, 1])
    for sg in (1.0, -1.0):
        o = A + d * f[:, None] + out * (sg * 0.105) + Z * (0.5 * top)[:, None]
        m.boxes(o, d * 0.007, out * 0.095, Z * (0.5 * top - 0.05)[:, None], "steel")
        r = np.arange(0.15, long - 0.1, 0.16)
        zz = np.interp(r, line[:, 0], line[:, 1]) - 0.11
        side = out * (sg * 0.009)
        m.boxes([0.5 * (A + C) + side + out * sg * 0.006 + Z * 0.115], d * (0.5 * long - 0.02), out * 0.006, Z * 0.078, "steel")
        m.bolts(np.concatenate([A + d * r[:, None] + side + out * sg * 0.012 + Z * 0.115, A + d * r[:, None] + side + Z * zz[:, None]]), out * sg, 0.019, 0.015)
    return line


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
        c = q + Z * (seat - RW.PLATE - 0.5 * RW.TIMBER) + y * j[:, :1] * 3 + x * j[:, 1:]
        m.boxes(c, x * 0.12, y * (0.5 * long), Z * 0.5 * RW.TIMBER, "timber", 0.008)
        for sg in (1.0, -1.0):
            r = q + y * (sg * 0.5 * t.apart)
            m.boxes(r + Z * (seat - 0.5 * RW.PLATE), x * 0.085, y * 0.18, Z * 0.5 * RW.PLATE, "rail")
            m.boxes(np.concatenate([r + x * 0.045 * i + y * d + Z * (seat + 0.015) for i in (1, -1) for d in (0.125, -0.125)]), np.tile(x * 0.014, (4, 1)), np.tile(y * 0.017, (4, 1)), Z * 0.017,
                    "rail")                                # square spikes
            m.bolts(q + y * (sg * girder_half(s) + 0.17) + Z * (seat - RW.PLATE), Z, 0.02, 0.02, "zinc")
        ring = P.outline(t.rail.id, "far").p                # guard rails: a worn rail on its foot, 0.25 m inside each rail (REF-track.md)
        w = along(s, a, b, 4.0) if on.all() else v[on]
        P_, _d, N_ = s.at(w)
        off = np.interp(w, v[on], o[on])
        for sg in (1.0, -1.0):
            y_ = off + sg * (0.5 * t.gauge - 0.25)
            prof = np.broadcast_to(ring, (len(w), *ring.shape)).copy()
            prof[..., 0] += y_[:, None]
            prof[..., 1] -= 0.004
            m.sweep(P_, N_, prof, "rail", along=w)


def _side_walks(m, s, u, z, brackets=True, inner=None, wide=0.80):
    """A grating walkway beside the outermost track on both sides, on brackets."""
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
        q = 0.5 * (A + B) + Z * (zg - 0.024)
        m.bars(q[:-1] + t[:-1] * 0.006, q[1:] - t[1:] * 0.006, rect(wide - 0.03, 0.032), Z, "zinc")
        for d in (0.02, wide - 0.02):                      # the panels' upright edge
            c = p + left * (e + sg * (inner + d))[:, None] + Z * (zg + 0.02)
            m.bars(c[:-1], c[1:], rect(0.008, 0.12), Z, "zinc")
        c = p + left * (o + sg * 0.045)[:, None] + Z * (zg - 0.085)              # a channel along the brackets' ends: the posts stand on it (task 0904i)
        m.bars(c[:-1], c[1:], rect(0.075, 0.09), Z, "steel")
        _railing(m, s, v, o + sg * 0.045, zg - 0.04, sg, 2, v=v)


# --------------------------------------------------------------------------------------------------------------------
# for the kinds' own files

def lattice(m, A, B, across, wide, high, panel, big=0.16, sec=0.10, mat="steel", ends=True):
    """A lattice member from ``A`` to ``B`` (3,): four corner bars ``wide`` (along ``across``) x ``high`` apart, crosses on its four sides."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    d = unit(B - A)
    x = np.asarray(across, float)
    x = unit(x - (x @ d) * d)
    y = np.cross(d, x)
    long = float(np.linalg.norm(B - A))
    k = max(1, int(round(long / panel)))
    f = np.linspace(0.0, 1.0, k + 1)[:, None]
    row = {}
    for i in (-1, 1):
        for j in (-1, 1):
            row[i, j] = A + (B - A) * f + x * (0.5 * wide * i) + y * (0.5 * high * j)
            m.bars([row[i, j][0]], [row[i, j][-1]], angle(big, 0.09 * big + 0.006), x + y * 0.2, mat)
    for a, b, nrm in (((-1, -1), (1, -1), y), ((-1, 1), (1, 1), y), ((-1, -1), (-1, 1), x), ((1, -1), (1, 1), x)):
        p, q = row[a], row[b]
        i = np.arange(k)
        z0 = np.where((i % 2 == 0)[:, None], p[:-1], q[:-1])
        z1 = np.where((i % 2 == 0)[:, None], q[1:], p[1:])
        m.bars(z0, z1, rect(sec, 0.012), nrm, mat)
        w = slice(None) if ends else slice(1, -1)
        m.bars(p[w], q[w], rect(sec, 0.012), nrm, mat)


def ground_at(s, ground, u, y):
    """The ground's height at places ``u`` along and ``y`` left of the work."""
    u, y = np.broadcast_arrays(np.atleast_1d(np.asarray(u, float)), np.asarray(y, float))
    p, _d, n = s.at(u.ravel())
    q = p[:, :2] + n * y.ravel()[:, None]
    return np.asarray(ground(q[:, 0], q[:, 1]), float).reshape(u.shape)


def place(s, u, y=0.0, z=None):
    """((3,) at ``u``, ``y`` left, ``z`` in the world (None: the rails' tops); ahead; left)."""
    p, _d, n = s.at(np.array([float(u)]))
    t, left = flat(p, n)
    o = p[0] + left[0] * y
    if z is not None:
        o = np.array([o[0], o[1], z])
    return o, t[0], left[0]


def block(m, o, t, left, along_, across, z0, z1, mat, edge=0.02):
    """An upright block round ``o``: half its length along and across, from ``z0`` to ``z1`` (world)."""
    m.boxes([np.array([o[0], o[1], 0.5 * (z0 + z1)])], t * along_, left * across, Z * (0.5 * (z1 - z0)), mat, edge)
