"""A box or a pipe through the dam: the dam and the track go on over it."""

import math

import numpy as np

from .. import rail_bridge_shapes as B
from .. import rail_works as RW
from ..rail_work_row import Kind

KIND = Kind("culvert", "Box or pipe under the dam", "A concrete box, a round pipe or a small brick arch lets a brook or a path through under the dam.", "bridge",
            (("box", "Concrete box"), ("pipe", "Round steel pipe"), ("brick", "Brick arch")), 0.0, "", (0.0, 0.0), least=1.6, most=9.0, years=(1850, 9999),
            countries=("nl", "uk", "us"), for_what=("brook",), wall="brick")
piers = ends = True
WALL = 0.32
Z = B.Z


def beside(s):
    return s.half


def wide(s):
    """m its opening is wide."""
    return max(s.length - 2 * WALL, 0.6)


def cover(s):
    """m from the rails' tops to the opening's upper edge."""
    return s.sec.down + 0.45


def beam(s, span):
    return cover(s) - s.base


def under(s, span):
    return cover(s)


def supports(s):
    return [0.0, s.length]


def high(s, deep=None):
    """m its opening is high, at most: not more than it is wide by a half."""
    return min(max(1.5 * wide(s), 0.8), 4.4) if deep is None else min(max(1.5 * wide(s), 0.8), 4.4, max(deep, 0.6))


def out_to(s):
    """m from the outermost track's middle to its headwalls: where the dam's slope comes down to them."""
    return s.half + 0.25 + RW.SLOPE * (cover(s) + 0.10 - s.sec.down)


def ground(s, q, y, off, on, z, H, out, cut):
    """The dam goes on over it; from its headwalls on out the ground lies at the opening's floor between two walls that fall with the slope."""
    e = out_to(s)
    x = np.abs(q - 0.5 * s.length)
    far = off - e
    floor = np.minimum(H, z - cover(s) - 0.6)
    open_ = on & (far > 0.0) & (x < 0.5 * wide(s) + 0.10)
    return np.where(open_, np.minimum(out, np.maximum(floor, H - 0.6 * np.exp(-np.maximum(far - 8.0, 0.0)))), out)


def build(m, s, at, under_, ground):
    u = 0.5 * s.length
    o, t, left = B.place(s, u)
    z = float(o[2])
    l, r = (float(v[0]) for v in s.edges(np.array([u])))
    e = out_to(s)
    E, W = l + e, r - e
    g = float(np.median(B.ground_at(s, ground, np.full(4, u), np.array([E + 1.5, E + 3.0, W - 1.5, W - 3.0]))))
    roof = z - cover(s)
    h = high(s, roof - g)
    floor = roof - h
    w = 0.5 * wide(s)
    pipe, arch = s.look == "pipe", s.look == "brick"
    mat = "brick" if arch else "concrete"
    if pipe:
        w = min(w, 0.5 * h)
        k = 24
        ang = np.linspace(0, 2 * math.pi, k + 1)
        n = max(2, int((E - W) / 0.09))
        y = np.linspace(E + 0.25, W - 0.25, min(n, 260))
        rr = w + 0.016 * np.cos(np.linspace(0, 2 * math.pi * (E - W) / 0.15, len(y)))
        P = o + left * y[:, None, None] + t * (rr[:, None] * np.cos(ang))[..., None] + Z * (roof - z - w + rr[:, None] * np.sin(ang))[..., None]
        i, j = np.meshgrid(np.arange(len(y) - 1), np.arange(k), indexing="ij")
        i, j = i.ravel(), j.ravel()
        F = np.stack([i * (k + 1) + j, i * (k + 1) + j + 1, (i + 1) * (k + 1) + j + 1, (i + 1) * (k + 1) + j], 1)
        m.add(P.reshape(-1, 3), [F], "zinc", smooth=True, closed=False)
        ring = [(math.cos(a_) * w, roof - w + math.sin(a_) * w) for a_ in np.linspace(math.pi, 0, 13)]
        ring = [(-w, floor)] + ring + [(w, floor)] if roof - 2 * w > floor + 0.05 else ring
        floor = min(floor, roof - 2 * w)
    elif arch:
        rise = min(w, 0.5 * h)
        rad = (w * w + rise * rise) / (2 * rise)
        a0 = math.asin(min(w / rad, 1.0))
        q = np.linspace(-a0, a0, 13)
        ring = [(-w, floor)] + [(rad * math.sin(v), roof - rad + rad * math.cos(v)) for v in q] + [(w, floor)]
    else:
        f = 0.18
        ring = [(-w, floor), (-w, roof - f), (-w + f, roof), (w - f, roof), (w, roof - f), (w, floor)]
    if not pipe:                                           # its inside
        P = np.array([[o * [1, 1, 0] + left * y + t * a_ + Z * b_ for a_, b_ in ring] for y in np.linspace(E, W, 9)])
        n, k = P.shape[:2]
        i, j = np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing="ij")
        i, j = i.ravel(), j.ravel()
        F = np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], 1)
        run = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(np.array(ring), axis=0).T))])
        a_ = np.stack([np.repeat(np.linspace(0, E - W, n), k), np.tile(run, n), np.full(n * k, 0.4)], 1)
        m.add(P.reshape(-1, 3), [F], mat, a_, np.full(n * k, 2.0), closed=False)
    m.boxes([np.array([*(o + left * 0.5 * (E + W))[:2], floor - 0.14])], t * (w + 0.1), left * (0.5 * (E - W) + 2.4), Z * 0.15, "concrete")
    top = roof + 0.45
    half = 0.5 * s.length + 0.35
    for y, sg in ((E, 1.0), (W, -1.0)):                    # the headwalls, a coping, walls beside the way out
        c = o * [1, 1, 0] + left * (y + sg * 0.12)
        low = floor - 0.7
        side = [(-half, low), (-w, low), (-w, top), (-half, top)]
        for part in (side, [(-a_, b_) for a_, b_ in side]):
            _slab(m, c, t, left, part, 0.22, mat)
        crown = [q for q in ring if q[1] > floor + 0.02]
        for p, q in zip(crown, crown[1:]):
            if abs(q[0] - p[0]) > 1e-6:
                _slab(m, c, t, left, [(p[0], p[1]), (q[0], q[1]), (q[0], top), (p[0], top)], 0.22, mat)
        m.boxes([c + Z * (top + 0.07)], t * (half + 0.06), left * 0.30, Z * 0.09, "stone" if arch else "concrete", 0.015)
        long = float(np.clip(RW.SLOPE * (top - floor - 0.3), 0.6, 5.0))
        for q in (1.0, -1.0):
            x = q * (w + 0.18 if not pipe else min(w + 0.25, half - 0.16))
            P = [(0.0, low), (long, low), (long, floor + 0.35), (0.0, top)]
            A = np.array([c + t * x + left * sg * a_ + Z * b_ for a_, b_ in P])
            m.plate(A, t, 0.32, mat, at=np.concatenate([np.array([(a_, b_, .4) for a_, b_ in P])] * 2))
            m.bars([A[3] + Z * 0.05], [A[2] + Z * 0.05], B.rect(0.40, 0.12), Z, "stone" if arch else "concrete")


def _slab(m, c, t, left, ring, half, mat):
    q = np.array([c + t * a + Z * b for a, b in ring])
    m.plate(q, left, 2 * half, mat, at=np.concatenate([np.array([(a, b, 0.5) for a, b in ring])] * 2))

