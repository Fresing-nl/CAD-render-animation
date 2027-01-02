"""Frames of round timber close to each other: the old way over a valley where wood was cheap."""

import numpy as np

from .. import rail_bridge_shapes as B
from .. import rail_works as RW
from ..rail_work_mesh import rect, tube
from ..rail_work_row import Kind

KIND = Kind("trestle", "Timber trestle", "Frames of round timber every few metres with thick beams on them, as mines and forest lines were built.", "bridge",
            (("old", "Grey old wood"), ("tar", "Tarred, dark"), ("fresh", "Fresh wood")), 4.6, "Between frames", (3.0, 7.0), decks=("timber", "ballast"), least=6.0,
            years=(1870, 1940), countries=("ca", "us", "au"), for_what=("dip", "brook"), posts="past")
piers = ends = True
CAP = 0.36


def beam(s, span):
    return 0.44 + CAP


def beside(s):
    return (s.foot + 0.25) if s.deck == "ballast" else 2.35


def supports(s):
    k = max(1, int(round(s.length / s.span)))
    return np.linspace(0.0, s.length, k + 1)


def carrying(s, u):
    l, r = s.edges(np.atleast_1d(np.asarray(u, float)))
    return np.stack([l + 1.2, r - 1.2], 1)


def build(m, s, at, under, ground):
    Z = B.Z
    zs = -s.base - (0.18 if s.deck == "ballast" else 0.0)  # the beams' tops
    r0 = RW.rest(s.step)
    a, b = B._ends(s, 0.0, s.length)
    sites_ = np.concatenate([[r0 + 0.35], at[1:-1], [s.length - r0 - 0.35]])
    # beams along: three beside each other under each rail
    n = len(sites_) - 1
    for i in range(n):
        x, y = (a if i == 0 else sites_[i]), (b if i == n - 1 else sites_[i + 1])
        u3 = np.array([x, 0.5 * (x + y), y])
        for o in s.lane_offsets(u3):
            if not np.isfinite(o).any():
                continue
            o = np.where(np.isfinite(o), o, np.nanmean(o))
            for sg in (1.0, -1.0):
                for d in (-0.24, 0.0, 0.24):
                    A, C, t, left = B.chord(s, x, y, o + sg * 0.5 * s.track.apart + d)
                    h = Z * (zs - 0.22)
                    q = t * (0.004 if n > 1 else 0.0)
                    m.boxes([0.5 * (A + C) + h], 0.5 * (C - A) - q, left * 0.105, Z * 0.22, "timber", 0.012)
    rows = []
    for u in sites_:                                       # the frames
        o, t, left = B.place(s, u)
        l, r = (float(v[0]) for v in s.edges(np.array([u])))
        z = float(o[2]) + zs - 0.44
        e, w = l + 1.75, r - 1.75
        c, half = 0.5 * (e + w), 0.5 * (e - w)
        m.boxes([o * [1, 1, 0] + left * c + Z * (z - 0.5 * CAP)], t * 0.17, left * (half + 0.35), Z * 0.5 * CAP, "timber", 0.012)
        k = max(4, int(round(2 * half / 1.15)) + 1)
        y = np.linspace(1.0, -1.0, k)
        lean = np.where(np.abs(y) > 0.99, 1 / 6.0, np.abs(y) / 14.0) * np.sign(y)
        top = o * [1, 1, 0] + left * (c + y * (half - 0.05))[:, None] + Z * (z - CAP)
        g = B.ground_at(s, ground, np.full(k, u), c + y * half)
        for _k in range(2):
            deep = np.maximum(z - CAP - g, 0.0)
            g = B.ground_at(s, ground, np.full(k, u), c + y * half + lean * deep)
        deep = z - CAP - g + 1.0
        foot = top + left * (lean * deep)[:, None] - Z * deep[:, None]
        m.bars(foot, top, tube(0.165, 10), t, "timber", smooth=True)
        levels = np.arange(z - CAP - 0.35, float(g.max()) + 0.4, -3.9)
        prev = None
        row = [(top, foot, deep)]
        for h in levels:                                   # girts across on both faces, and crosses between them
            f = (z - CAP - h) / deep
            p0, p1 = top[0] + (foot[0] - top[0]) * f[0], top[-1] + (foot[-1] - top[-1]) * f[-1]
            for d in (0.215, -0.215):
                m.bars([p0 + left * 0.45 + t * d], [p1 - left * 0.45 + t * d], rect(0.09, 0.24), Z, "timber")
            if prev is not None:
                m.bars([prev[0] + t * 0.30], [p1 + t * 0.30], rect(0.08, 0.22), t, "timber")
                m.bars([prev[1] - t * 0.30], [p0 - t * 0.30], rect(0.08, 0.22), t, "timber")
            m.bolts(np.concatenate([[p0 + t * 0.26, p1 + t * 0.26], [p0 - t * 0.26, p1 - t * 0.26]]), np.array([t, t, -t, -t]), 0.03, 0.02, "rail")
            prev = (p0, p1)
            row.append((h, p0, p1))
        rows.append((row, t, left))
    for (p, _t, _l), (q, _t2, _l2) in zip(rows, rows[1:]):  # girts from frame to frame, and a brace in some of the fields
        for (h, a0, a1), (h2, b0, b1), j in zip(p[2:], q[2:], range(20)):
            m.bars([a0, a1], [b0, b1], rect(0.10, 0.24), Z, "timber")
            del h, h2, j
    for i in range(0, len(rows) - 1, 3):
        p, q = rows[i][0], rows[i + 1][0]
        for (ha, a0, a1), (hb, b0, b1) in zip(p[1:], q[2:]):
            out = rows[i][2]
            m.bars([a0 + out * 0.20, a1 - out * 0.20], [b0 + out * 0.20, b1 - out * 0.20], rect(0.08, 0.22), out, "timber")
            del ha, hb
    for u, way in ((r0 - 0.02, 1.0), (s.length - r0 + 0.02, -1.0)):     # planks that hold the dam at both ends
        o, t, left = B.place(s, u)
        l, r = (float(v[0]) for v in s.edges(np.array([u])))
        z = float(o[2])
        g = float(B._low(s, ground, u + way, r - 3.0, l + 3.0).min())
        f = z - s.sec.down - 0.02
        h = np.arange(f - 0.13, max(g, f - 6.0) - 0.6, -0.27)
        fall = f - h
        half = l + s.half + 0.10 + RW.SLOPE * fall
        hr = -r + s.half + 0.10 + RW.SLOPE * fall
        c = o * [1, 1, 0] + left * (0.5 * (half - hr))[:, None] - t * way * 0.5 * r0 + Z * h[:, None]
        m.boxes(c, t * (0.5 * r0), left * (0.5 * (half + hr))[:, None], Z * 0.132, "timber", 0.012)
    v = B.along(s, a, b, 1.5)
    if s.deck == "timber":
        B.timbers(m, s, v, 3.0)
        B._side_walks(m, s, v, zs, brackets=True, inner=1.62, wide=0.62)
    else:
        B._trough(m, s, v, -s.base)
