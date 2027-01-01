"""How a boat stands on a trailer (task 0884h; NumPy, no Blender): its keel carries it, the pads at its sides only hold it upright.

``Hull(points, triangles)`` reads any hull – one of ours, or one the user brought – from its triangles: metres, x = 0 the bow, growing to the stern, y = 0 its
middle, z up. ``under(d, y)`` = the lowest skin over a place. ``hold(...)`` = where a pair of pads goes and which way each looks, ``keel(...)`` = where it can stand on
blocks. ``put(q)`` = the boat's place on a frame that carries keels, and what is in the way in a sentence. ``SHAPES`` = the hulls known by name:
{id: f(length, beam) -> (points, triangles)}; a load says which with ``Load.hull``.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

SHAPES: dict = {}
PAD_OFF = .055                          # a pad's thickness on the hull
NONE = 99.0


class Hull:
    def __init__(self, points, triangles):
        P, T = np.asarray(points, float), np.asarray(triangles, int)
        P = P - [P[:, 0].min(), 0, P[:, 2].min()]
        self.P, self.T = P, T
        self.long, self.half, self.high = float(P[:, 0].max()), float(np.abs(P[:, 1]).max()), float(P[:, 2].max())
        A, B, C = (P[T[:, k]] for k in range(3))
        area = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
        ok = np.abs(area) > 1e-9                                      # (an upright one has nothing under it)
        self._t = A[ok], B[ok], C[ok], area[ok]

    def under(self, d, y) -> np.ndarray:
        """The lowest skin over (d, y), above the keel's lowest point; ``NONE`` where there is no boat."""
        d, y = np.broadcast_arrays(np.asarray(d, float), np.asarray(y, float))
        x, w = d.ravel()[:, None], y.ravel()[:, None]
        A, B, C, area = self._t
        out = np.empty(len(x))
        for k in range(0, len(x), 256):
            p, q = x[k:k + 256], w[k:k + 256]
            u = ((B[:, 0] - p) * (C[:, 1] - q) - (B[:, 1] - q) * (C[:, 0] - p)) / area
            v = ((C[:, 0] - p) * (A[:, 1] - q) - (C[:, 1] - q) * (A[:, 0] - p)) / area
            z = u * A[:, 2] + v * B[:, 2] + (1 - u - v) * C[:, 2]
            hit = (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6)
            out[k:k + 256] = np.where(hit, z, NONE).min(1)
        return out.reshape(d.shape)

    def over(self, d, y) -> np.ndarray:
        """The highest skin over (d, y); -1 where there is no boat."""
        A, B, C = (np.array(a) for a in self._t[:3])
        up = Hull.__new__(Hull)
        for a in (A, B, C):
            a[:, 2] *= -1
        up._t = A, B, C, self._t[3]
        z = up.under(d, y)
        return np.where(z >= NONE, -1.0, -z)

    def beam_at(self, d) -> float:
        """Half its width at ``d``: as far out as there is a boat above."""
        ys = np.linspace(0, self.half, 41)
        z = self.under(np.full(41, d), ys)
        got = np.nonzero(z < NONE)[0]
        return float(ys[got[-1]]) if len(got) else 0.0

    def keel(self, d, reach=.10) -> float:
        """The lowest skin at the middle of the boat."""
        return float(self.under(np.full(3, d), np.array([-reach, 0.0, reach])).min())

    def stands(self, within=.30, step=.1) -> tuple:
        """(from, to) where its keel is low enough to stand on something."""
        ds = np.arange(step / 2, self.long, step)
        z = np.array([self.keel(d) for d in ds])
        got = ds[z < within]
        return (float(got[0]), float(got[-1])) if len(got) else (0.0, self.long)

    def hold(self, d, most: float = 9.0, share: float = .70):
        """((y, z), (up and out as a unit vector: ny, nz)) of the left pad at ``d``: on the hull's bottom, away from its edge. None = the boat is too narrow there."""
        half = self.beam_at(d)
        if half < .40:
            return None
        for y in np.linspace(min(share * half, most), .30, 12):
            z0, z1, z2 = self.under(np.full(3, d), np.array([y - .06, y, y + .06]))
            if max(z0, z1, z2) >= NONE:
                continue
            slope = (z2 - z0) / .12
            if -.2 < slope < 1.7:                                     # (not on a rail, not on the side)
                n = np.array([slope, -1.0]) / math.hypot(slope, 1)    # out of the hull: down and outwards
                return (round(float(y), 3), round(float(z1), 3)), (round(float(n[0]), 4), round(float(n[1]), 4))
        return None


@lru_cache(64)
def hull(key: tuple) -> Hull:
    """The hull of a key (id, length, beam)."""
    return Hull(*SHAPES[key[0]](*key[1:]))


@lru_cache(512)
def held(key: tuple, d: float, most: float, share: float = .70):
    return hull(key).hold(d, most, share)


@lru_cache(512)
def keel_at(key: tuple, d: float) -> float:
    return hull(key).keel(d)


@lru_cache(256)
def lowest(key: tuple, y0: float, y1: float) -> float:
    """The lowest skin over a beam or a row of wheels between ``y0`` and ``y1``, beside the fin; the whole boat long."""
    h = hull(key)
    ds, ys = np.meshgrid(np.linspace(.05 * h.long, .995 * h.long, 40), np.linspace(y0, y1, 5))
    return float(h.under(ds, ys).min())


@lru_cache(256)
def forward(key: tuple, z: float) -> float:
    """How far behind the bow the whole boat stays higher than ``z`` above its keel: that much may stand out over a neck."""
    h = hull(key)
    ds = np.linspace(.02, h.long, 90)
    Z = h.under(*np.meshgrid(ds, np.linspace(-.6, .6, 7))).min(0)
    low = np.nonzero(Z < z)[0]
    return float(ds[low[0]]) - .04 if len(low) else h.long


def beside(q) -> tuple:
    """(inner, outer side of its beams, their top, the wheels' inner side) of a frame that carries keels."""
    w = q.width / 2
    return w - .655, w - .535, q.F.beams, w - .045 - q.tyre.w


def rests(q, least: float) -> float:
    """How high the keel stands when nobody says it: the boat's bottom clear of beams and wheels."""
    key = key_of(q)
    if key is None:
        return least
    y0, y1, top, wheel = beside(q)
    want = max(top + .05 - lowest(key, y0, y1), 2 * q.tyre.r + .09 - lowest(key, wheel, q.width / 2))
    return max(least, math.ceil(want * 100 - 1e-6) / 100)


def key_of(q):
    """The key of the boat this trailer carries, None when it carries none."""
    return q.L.hull(q.own("load", q.L)) if q.L.make is not None and q.L.hull is not None else None


def pulls(q) -> float:
    """How far a road trailer is pulled out for the boat on it: as long as it needs, in steps."""
    key = key_of(q)
    if key is None:
        return 0.0
    lo = max(q.neck + .06 - forward(key, q.F.neck_top(q) + .08 - q.floor), -q.ahead + .15)
    long = q.auto("length", q.F.numbers["length"][3])
    short = lo + hull(key).long - (long - q.ahead + q.F.behind)
    return float(min(q.F.pull[0], math.ceil(short / q.F.pull[2] - 1e-6) * q.F.pull[2])) if short > 0 else 0.0


def put(q) -> None:
    """Where the boat stands on the frame ``q`` (a ``trailer_space.Layout``): ``q.load_at``; what does not fit is said."""
    from .modular import small
    key, m2 = key_of(q), lambda x: f"{x:.2f} m"
    h, what, z = hull(key), small(q.L.label), q.floor
    a0, a1 = q.at.seat
    if not a1 > a0:
        return
    k0, k1 = h.stands()
    ahead = forward(key, q.F.neck_top(q) + .08 - z) if q.semi else k0
    lo = max(a0 - ahead, (-q.ahead + .15) if q.semi else .55 * q.front_d)
    lo = max(lo, a0 - k0)
    hi = min(q.rear + q.F.behind - h.long, a1 + .05 - (k1 if k1 - k0 < .5 * h.long else k0 + .6 * (k1 - k0)))
    ax = sum(q.at.axles) / len(q.at.axles)
    want = (.70 * ax if q.semi else ax - .05 * h.long) - h.long / 2
    if lo > hi + 1e-6:
        q.clash(f"The boat ({what}) is {m2(h.long)} long; this frame carries {m2(max(0.0, h.long - (lo - hi)))}", "load", "load_length", "length", "pull", "frame", "neck")
    q.load_at = (round(min(max(want, lo), max(hi, lo)), 4), round(z, 4))
    y0, y1, top, wheel = beside(q)
    need = rests(q, 0.0)
    if z < need - 1e-6:
        q.clash(f"The boat ({what}) would lie on the beams and wheels: its keel stands {m2(z)} high, it needs {m2(need)}", "floor", "load", "load_width", "tyre", "frame", "width")
    if k1 - k0 < .5 * h.long and q.F.lay is not None and h.half < y1:
        q.clash(f"The boat ({what}) is too narrow for its beams", "load", "width")


def pairs(long: float, lo: float, hi: float, wheels=(), n=None) -> tuple:
    """Where its pairs of pads stand, between ``lo`` and ``hi`` (metres behind the bow): about every 2.6 m, none beside a wheel [(from, to)]."""
    a, b = max(lo, .20 * long), min(hi, .92 * long)
    n = int(n) if n else max(2, min(6, round((b - a) / 2.6) + 1))
    out = []
    for d in np.linspace(a, b, n):
        for p, q in wheels:
            if p < d < q:
                d = p if d - p < q - d or q > b else q
        if a - .01 <= d <= b + .01 and all(abs(d - e) > .6 for e in out):
            out.append(round(float(d), 3))
    return tuple(out)
