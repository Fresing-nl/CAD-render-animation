"""Arches of stone, brick or concrete with ground on them (task 0904i): barrels between piers, side walls with a parapet, a ring of stones on both faces. No Blender.

``Style`` = how an arch of one kind looks. ``build(m, s, at, ground, style)`` draws the whole bridge, its piers and its ends too: an arch and what it stands on are one."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import rail_bridge_shapes as B
from . import rail_works as RW
from .rail_work_mesh import unit

Z = B.Z
PARAPET = 0.38                   # m thick
STRING = 0.24                    # m high: the course that stands out under the parapet


@dataclass(frozen=True)
class Style:
    mat: str                     # "stone" | "brick"
    rise: float                  # m an arch rises per m of its opening (0.5: half a circle)
    ring: float                  # m its ring is high
    stones: float                # m along the arch per stone (0: rings of bricks)
    pier: float                  # m a pier is thick at its top per m of span
    batter: float = 0.02         # m a pier widens per m down, each side
    big: int = 0                 # every so many piers a thick one
    trim: str = "stone"          # what the copings and the feet of the arches are made of
    round_: bool = False         # its piers have round noses (in a river)


def beside(s) -> float:
    return max(s.foot + 0.20, 2.75) + PARAPET


def piers_at(s, at, style) -> np.ndarray:
    """How thick every support is at the arches' feet."""
    w = np.full(len(at), max(0.9, style.pier * float(np.diff(at).max())))
    if style.big:
        for i in range(1, len(at) - 1):
            if i % style.big == 0:
                w[i] *= 1.45
    return w


def openings(s, at, style) -> list:
    """[(from, to, rise)] of the arches."""
    w = piers_at(s, at, style)
    r = RW.rest(s.step) + 0.25
    out = []
    for i, (a, b) in enumerate(zip(at, at[1:])):
        a_ = a + (0.5 * w[i] if i else r + 0.5)
        b_ = b - (0.5 * w[i + 1] if i + 2 < len(at) else r + 0.5)
        out.append((a_, b_, style.rise * (b_ - a_)))
    top = max(q[2] for q in out)
    return [(a, b, top) for a, b, _h in out] if len(out) > 1 and style.rise >= 0.45 else out


def curve(a, b, rise, n=20):
    """The arch between two feet: (u, m under its crown), a piece of a circle (half a one stands on straight legs)."""
    half = 0.5 * (b - a)
    f = min(rise, half)
    r = (half * half + f * f) / (2.0 * f)
    w = math.asin(min(half / r, 1.0))
    q = np.linspace(-w, w, n + 1)
    return 0.5 * (a + b) + r * np.sin(q), r - r * np.cos(q)


def soffit(s, u, at, style) -> np.ndarray:
    u = np.asarray(u, float)
    out = np.full(u.shape, 60.0)
    for a, b, rise in openings(s, at, style):
        x, dz = curve(a, b, rise, 40)
        on = (u >= a) & (u <= b)
        out = np.where(on, s.under() + np.interp(u, x, dz), out)
    return out


def feet(s, at, style) -> float:
    """m under the rails where the arches stand on their piers."""
    return s.under() + max(min(h, 0.5 * (b - a)) for a, b, h in openings(s, at, style))


def _edges(s, u):
    return B.deck_edges(s, np.asarray(u, float))


def _strip(m, s, u, y, z, mat, up=None, own=None, low=0.0, turn=1):
    """Faces between two lines: ``y``, ``z`` (2, n) over the work's ``u``."""
    u = np.asarray(u, float)
    p, _d, n = s.at(u)
    k = len(u)
    V = np.concatenate([np.column_stack([p[:, :2] + n * y[j][:, None], p[:, 2] + z[j]]) for j in (0, 1)])
    i = np.arange(k - 1)
    f = np.stack([i, i + 1, i + 1 + k, i + k], 1)
    at = np.column_stack([np.tile(u, 2), np.concatenate([z[0], z[1]]) if up is None else np.concatenate([up[0], up[1]]), np.full(2 * k, m.rng.random() if own is None else own)])
    m.add(V, [f if turn > 0 else f[:, ::-1]], mat, at, np.broadcast_to(low, (2 * k,)) if np.ndim(low) == 0 else np.asarray(low), closed=False)


def build(m, s, at, ground, style: Style):
    under, zt = s.under(), -s.base
    rows = openings(s, at, style)
    foot = feet(s, at, style)
    w = piers_at(s, at, style)
    mat, trim = style.mat, style.trim
    end = RW.rest(s.step)
    a0, b0 = 0.0 - 0.0, s.length
    # --- the arches' undersides and the side walls over them
    for a, b, rise in rows:
        u, dz = curve(a, b, rise, max(16, 2 * int((b - a) / 1.2)))
        E, W = _edges(s, u)
        zi = -(under + dz)
        ring = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(u), np.diff(dz)))])
        k = len(u)
        p, _d, n = s.at(u)
        V = np.concatenate([np.column_stack([p[:, :2] + n * e[:, None], p[:, 2] + zi]) for e in (W, E)])
        i = np.arange(k - 1)
        at_ = np.column_stack([np.concatenate([W, E]), np.tile(ring, 2), np.full(2 * k, 0.37)])
        m.add(V, [np.stack([i, i + k, i + 1 + k, i + 1], 1)], mat, at_, np.full(2 * k, 3.0), smooth=True, closed=False)
        if min(rise, 0.5 * (b - a)) < foot - under - 1e-6:                 # its straight legs down to the feet
            for q, sg in ((a, 1.0), (b, -1.0)):
                e_, w_ = _edges(s, np.array([q]))
                _leg(m, s, q, float(w_[0]), float(e_[0]), -(under + dz[0]), -foot, mat, sg)
        for e, sg in ((E, 1.0), (W, -1.0)):
            _strip(m, s, u, (e, e), (zi, np.full(k, zt + 0.02)), mat, own=0.5, low=np.concatenate([zt - zi, np.zeros(k)]), turn=-sg)
            _ring(m, s, u, dz, e, sg, under, style)
    # --- the side walls over the piers, and the piers
    solid = [(a0, rows[0][0])] + [(p[1], q[0]) for p, q in zip(rows, rows[1:])] + [(rows[-1][1], b0)]
    for j, (a, b) in enumerate(solid):
        u = np.linspace(a, b, max(2, int((b - a) / 2.0) + 2))
        E, W = _edges(s, u)
        for e, sg in ((E, 1.0), (W, -1.0)):
            _strip(m, s, u, (e, e), (np.full(len(u), -foot), np.full(len(u), zt + 0.02)), mat, own=0.5, low=np.concatenate([np.full(len(u), foot + zt), np.zeros(len(u))]), turn=-sg)
        if 0 < j < len(solid) - 1:
            _pier(m, s, 0.5 * (a + b), b - a, foot, ground, style, w[j] > 1.2 * w[1:-1].min() if len(w) > 2 else False)
    for u_, way in ((0.0, -1.0), (s.length, 1.0)):
        _end(m, s, u_, way, rows[0][0] if way < 0 else s.length - rows[-1][1], foot, ground, style)
    # --- the parapets, their coping, the course that stands out under them
    u = B.along(s, 0.0, s.length, 2.0)
    p, _d, n = s.at(u)
    E, W = _edges(s, u)
    for e, sg in ((E, 1.0), (W, -1.0)):
        i = e - sg * PARAPET
        prof = np.stack([np.stack([v, np.full(len(u), h)], 1) for v, h in ((e, zt), (e, 0.55), (i, 0.55), (i, zt))], 1)
        m.sweep(p, n, prof, mat, along=u, own=0.5, up=np.array([zt, 0.55, 0.55 + PARAPET, 0.55 + PARAPET - zt]))
        o, q = e + sg * 0.07, i - sg * 0.05
        cop = np.stack([np.stack([v, np.full(len(u), h)], 1) for v, h in ((o, 0.54), (o, 0.68), (0.5 * (o + q), 0.74), (q, 0.68), (q, 0.54))], 1)
        m.sweep(p, n, cop, "concrete" if trim == "concrete" else trim, along=u, up=np.array([0.0, .14, .4, .7, .9]))
        c = np.stack([np.stack([v, np.full(len(u), h)], 1) for v, h in ((e - sg * 0.02, zt - STRING), (e + sg * 0.12, zt - STRING + 0.08), (e + sg * 0.12, zt), (e - sg * 0.02, zt + 0.06))], 1)
        m.sweep(p, n, c, trim, along=u, up=np.array([0.0, .1, .3, .5]))
    prof = np.stack([np.stack([v, np.full(len(u), zt)], 1) for v in (E - PARAPET, W + PARAPET)], 1)   # the ground the stones lie on
    m.sweep(p, n, prof, "dark", caps=False, along=u, closed=False, low=np.full(2, 9.0))
    del end


def _leg(m, s, u, y0, y1, z0, z1, mat, sg):
    """An upright face under an arch's end, across the bridge."""
    o, t, left = B.place(s, u)
    V = np.array([o + left * y0 + Z * z1, o + left * y1 + Z * z1, o + left * y1 + Z * z0, o + left * y0 + Z * z0])
    f = np.array([(0, 1, 2, 3)])
    at = [(y0, z1, .5), (y1, z1, .5), (y1, z0, .5), (y0, z0, .5)]
    m.add(V, [f[:, ::-1] if sg > 0 else f], mat, at, np.full(4, 3.0), closed=False)
    del t


def _ring(m, s, u, dz, e, sg, under, style):
    """The stones round an arch on one face: separate ones, the middle one larger, or rings of bricks."""
    d = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(u), np.diff(dz)))])
    long = d[-1]
    if style.stones:
        k = 2 * int(round(long / style.stones / 2)) + 1
        v = np.linspace(0.0, long, k + 1)
        gap, part = 0.006, 2
    else:
        k = max(4, int(long / 1.6))
        v = np.linspace(0.0, long, k + 1)
        gap, part = 0.0, 4
    mat = style.trim if style.stones else style.mat
    for i in range(k):
        x = np.linspace(v[i] + gap, v[i + 1] - gap, part)
        key = style.stones and i == k // 2
        h = style.ring * (1.22 if key else 1.0)
        su, sz = np.interp(x, d, u), -(under + np.interp(x, d, dz))
        a, b = np.maximum(x - 0.04, 0.0), np.minimum(x + 0.04, long)
        tu, tz = np.interp(b, d, u) - np.interp(a, d, u), -(np.interp(b, d, dz) - np.interp(a, d, dz))
        g = np.hypot(tu, tz)
        nu, nz = -tz / g, tu / g                             # out of the arch: up at its crown
        U = np.concatenate([su - nu * 0.008, (su + nu * h)[::-1]])
        H = np.concatenate([sz - nz * 0.008, (sz + nz * h)[::-1]])
        p, _d, n = s.at(U)
        y = np.interp(U, u, e)
        rows = [np.column_stack([p[:, :2] + n * (y + sg * o)[:, None], p[:, 2] + H]) for o in (-0.05, 0.075 if key else 0.05)]
        q = len(U)
        j = np.arange(q)
        c = np.arange(part - 1)
        cap = np.stack([c, c + 1, q - 2 - c, q - 1 - c], 1)
        side = np.stack([j, (j + 1) % q, (j + 1) % q + q, j + q], 1)
        if style.stones:
            at = np.tile([0.39 + 0.78 * m.rng.integers(0, 60), 0.18 + 0.72 * m.rng.integers(0, 60), 0.5], (2 * q, 1)) + np.tile(np.column_stack([x[[0, -1, -1, 0]] - x[0], np.zeros(4), np.zeros(4)]) * 0.10, (2, 1))
        else:                                                # bricks on edge, pointing at the middle
            at = np.tile(np.column_stack([np.concatenate([np.zeros(part), np.full(part, h)]), np.concatenate([x, x[::-1]]), np.full(q, 0.5)]), (2, 1))
        m.add(np.concatenate(rows), [cap, cap[:, ::-1] + q, side], mat, at, np.full(2 * q, 1.5), closed=True)


def _ring_of(half, thick, nose, n=6):
    """A pier seen from above: (across, along); with round noses where it stands in a river."""
    if not nose:
        a, b = half, 0.5 * thick
        return np.array([(-a, -b), (a, -b), (a, b), (-a, b)])
    w = np.linspace(-0.5 * math.pi, 0.5 * math.pi, n)
    r = 0.5 * thick
    e = np.stack([half + 0.9 * r * np.cos(w), r * np.sin(w)], 1)
    return np.concatenate([e, -e])


def _pier(m, s, u, thick, foot, ground, style, big):
    o, t, left = B.place(s, u)
    e, w = (float(v[0]) for v in _edges(s, np.array([u])))
    half, c = 0.5 * (e - w), 0.5 * (e + w)
    top = float(o[2]) - foot
    g = B._low(s, ground, u, w, e, 0.5 * thick)
    base = float(g.min()) - 1.3
    q = o + left * c
    high = max(top - base, 0.5)
    trim = style.trim
    nose = style.round_
    out = 0.20 if big else 0.0
    rows = lambda f, up=0.0: _ring_of(half + out + f, thick + 2 * f + up, nose)                      # noqa: E731
    B._column(m, q, t, left, [(rows(style.batter * high), base), (rows(0.0), top - 0.02)], style.mat)
    B._column(m, q, t, left, [(rows(0.04), top - 0.34), (rows(0.13), top - 0.26), (rows(0.13), top - 0.04), (rows(0.02), top + 0.02)], trim)       # where the arches stand
    if float(top - g.max()) > 2.5:
        z = float(g.max())
        f = style.batter * (top - z) + 0.16
        B._column(m, q, t, left, [(rows(f + 0.10), base), (rows(f), z + 0.70), (rows(f - 0.12), z + 0.84)], trim)                                  # its foot
    if big:                                                  # a thick one goes on as a pillar on both faces
        for sg, y in ((1.0, e), (-1.0, w)):
            B.block(m, o + left * (y + sg * 0.06), t, left, 0.5 * thick - 0.02, 0.16, top, float(o[2]) + 0.54, style.mat, 0.0)


def _end(m, s, u, way, long, foot, ground, style):
    """What holds the dam at an end: a thick wall under the last arch's foot, and walls beside the slopes that fall with them."""
    o, t, left = B.place(s, u)
    t = t * -way                                             # looks under the bridge
    e, w = (float(v[0]) for v in _edges(s, np.array([u])))
    z = float(o[2])
    top = z - foot
    g = B._low(s, ground, u - way * (long + 0.5), w - 1.0, e + 1.0, 0.4)
    base = min(float(g.min()), top - 0.4) - 1.3
    mid = o + t * (0.5 * (long - 0.02 - 0.8)) + left * (0.5 * (e + w))
    B.block(m, mid, t, left, 0.5 * (long - 0.02 + 0.8), 0.5 * (e - w) - 0.005, base, top + 0.01, style.mat, 0.0)
    c = o + t * (long + 0.04) + left * (0.5 * (e + w))
    B.block(m, c, t, left, 0.13, 0.5 * (e - w) + 0.10, top - 0.26, top + 0.0, style.trim, 0.02)
    zw, low = z - s.base + 0.30, float(np.median(g))
    fall = max(zw - low, 0.6)
    th = 0.55
    for y, sg in ((e, 1.0), (w, -1.0)):                      # wings: the slope lies against them
        run = RW.SLOPE * fall + 0.4
        P = [(y - sg * 0.30, base), (y + sg * run, base), (y + sg * run, low + 0.25), (y, zw), (y - sg * 0.30, zw)]
        q = np.array([o * [1, 1, 0] + t * 0.10 + left * a + Z * h for a, h in P])
        m.plate(q, t, 2 * th, style.mat, at=B._at(q, left, t, th, m))
        for a, b in (((y + sg * (run + 0.05), low + 0.33), (y, zw + 0.08)), ((y, zw + 0.08), (y - sg * 0.35, zw + 0.08))):
            A, C = (o * [1, 1, 0] + t * 0.10 + left * a_ + Z * h for a_, h in (a, b))
            d = unit(C - A)
            m.bars([A - d * 0.02], [C + d * 0.02], B.rect(2 * th + 0.14, 0.20), Z, style.trim)
