"""Where the sea meets what stands in it (task 0864a): the wet band and the lace of foam, as numbers. No Blender.

**The wet band.** Contact follows measured intersections in part coordinates. The
spectrum estimates below are only for sizing the search around the sea and for
the Build keys of parts dipped into it. They never set the wet height.

**The lace of foam** needs only which things go down THROUGH the surface (``makes_foam``) and their skin near the water
(``slab``); the sea's own shader draws it (``blender/water_edge.py``)."""

from __future__ import annotations

import math

import numpy as np

from . import sea as sea_core

DRY = 7.0                    # s in which the shining film dies away to a third
MINUTE = 60.0                # s: search interval for the broad phase and dipping-part keys
THROUGH = (0.3, 0.2)         # m + x Hs: a thing goes down through the surface when it reaches this deep
THIN = 2.0                   # m: a pile slimmer than this and deeper than ``PILE_DEPTH`` x its width gets no foam (0578)
PILE_DEPTH = 1.5
FOAM_WIDTH = 1.6             # m: the lace on the side the waves come from (less behind)
SKIN_UP = 0.93               # faces that lie flatter than this are no wall: no foam along them
ROWS = 36                    # strongest rows in the old diagnostic (tasks/1037/b)
ROWS_SHARE = 0.002           # rows that together hold less than this share of the energy are left out


# ---------------------------------------------------------------------------- the sea at a spot

def rows_for(rows) -> list:
    """(amp, kx, ky, omega, phase) of the waves the geometry draws, the strongest first; those that together make up
    less than ``ROWS_SHARE`` of the energy are left out."""
    drawn = sorted(sea_core.geometry_rows(rows), key=lambda r: -r[0] * r[0])
    total = sum(r[0] ** 2 for r in drawn)
    out, left = [], total
    for r in drawn:
        if left <= ROWS_SHARE * total:
            break
        out.append((float(r[0]), float(r[3] * r[1]), float(r[3] * r[2]), float(sea_core.row_omega(r)), float(r[4])))
        left -= r[0] ** 2
    return out


def swing(x, y, t, rows):
    """(S, C) at (x, y, t): the water's height and its other half."""
    S = C = 0.0
    for a, kx, ky, om, ph in rows:
        p = kx * x + ky * y - om * t + ph
        S, C = S + a * np.sin(p), C + a * np.cos(p)
    return S, C


def sigma(rows) -> float:
    return math.sqrt(sum(r[0] ** 2 for r in rows) / 2.0)


def mean_omega(rows) -> float:
    """The frequency at which the water crosses its middle height (from the spectrum's zeroth and second moment)."""
    e = sum(r[0] ** 2 for r in rows)
    return math.sqrt(sum(r[0] ** 2 * r[3] ** 2 for r in rows) / e) if e > 0.0 else 1.0


def reach(rows) -> float:
    """m above the still water: the highest crest a spot sees in a minute."""
    if not rows:
        return 0.0
    n = max(MINUTE * mean_omega(rows) / (2.0 * math.pi), 2.0)
    return sigma(rows) * math.sqrt(2.0 * math.log(n))


def smooth(v, a, b):
    u = np.clip((np.asarray(v, float) - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


# The wash beyond the mesh is a visual allowance, not a reflected second wave.
RUN_UP = 0.03
SUN_DRY = 120.0             # seconds for damp paint in direct sun
SHADE_DRY = 300.0
HOLD = 20.0                 # keep the fresh crest before it starts drying down


class Contact:
    """One history per column fixed to the painted part. No sea-state estimates.

    Heights along the part are in metres. Only the small wash uses the excursion in
    sea coordinates, so even a rolling ship in flat water cannot manufacture wash.
    Keep the strongest surviving mark per column, with a much shorter-lived one
    for the shine. A falling level uncovers a film, a rising level renews it.
    """

    def __init__(self):
        self.previous = self.current = None
        self.interval = 0.0

    def step(self, water, sea, dt, sun=1.0, spray=None):
        """Seconds since the last picture. Replace a repeated frame, clear on rewind."""
        water, sea = np.asarray(water, float), np.asarray(sea, float)
        if dt < 0:
            self.previous = self.current = None
            self.interval = 0.0
        elif dt > 0:
            self.previous, self.interval = self.current, dt
        dt = self.interval
        if self.previous is None:
            lo, high, film, drops, age = sea, water, water, water, np.zeros_like(water)
        else:
            lo, high, film, drops, age = self.previous
        # A local trough to crest, forgetting old extremes as the sea settles.
        follow = -math.expm1(-dt / HOLD)
        lo = np.minimum(sea, lo + (sea - lo) * follow)
        fresh = water + RUN_UP * (sea - lo)
        dry = SHADE_DRY + (SUN_DRY - SHADE_DRY) * sun
        # After the hold, lose equal fractions of the original exposed height
        # each second. The surface itself is a lower bound at every frame.
        left = np.maximum(dry - np.maximum(age, HOLD), 1e-9)
        age = np.where(fresh >= high, 0.0, age + dt)
        fall = np.clip((age - HOLD) / left, 0.0, dt / left)
        high = np.maximum(fresh, high + (water - high) * np.minimum(1.0, fall))
        drain = math.exp(-dt / DRY)
        film = np.minimum(high, np.maximum(fresh, water + (film - water) * drain))
        drops = water if spray is None else np.maximum(spray, water + (drops - water) * drain)
        self.current = lo, high, film, drops, age
        return water, high, film, np.maximum(0.0, drops - high)


def through(low: float, high: float, hs: float) -> bool:
    """A thing from ``low`` to ``high`` (m over the still water) goes down through the surface – not one that only
    stands on the water or hangs above it, nor one that lies under it."""
    return low < -(THROUGH[0] + THROUGH[1] * hs) and high > 0.0


def makes_foam(low: float, high: float, width: float, hs: float) -> bool:
    """… and is wide enough: no ring round a slim pile that stands on the sea bed (task 0578's rule)."""
    return through(low, high, hs) and not (width < THIN and -low > PILE_DEPTH * max(width, 0.3))


def strength(bft: float) -> float:
    """0 … 1: how much foam the sea makes on what stands in it: a trace in a calm one, a full lace in a gale."""
    return 0.10 + 0.90 * float(smooth(bft, 2.5, 7.0))


def lifts(rows, corners, rate: float, crests: float = 0.0) -> np.ndarray:
    """(n, 2, 4): how far each spot of a part has come up out of the water, as a plane over its own coordinates (x, y, z, 1)
    -> m: [f, 0] in the last minute, [f, 1] in the last seconds, dying away as it dries; 0 for one that was not in it.

    ``rows`` (n, 4): per frame the height of its point p over the still water, ``rows[f] @ (p, 1)``; ``corners`` (c, 3) its
    box; ``crests``: how high the water comes. Compared with the moments its corners were lowest and one every 0.4 s: such a
    moment counts more and more slowly and then less and less, so nothing jumps from one picture to the next."""
    rows = np.asarray(rows, float)
    Z = rows @ np.c_[np.asarray(corners, float), np.ones(len(corners))].T                    # (n, c)
    n = len(Z)
    out, best = np.zeros((n, 2, 4)), np.zeros((n, 2))
    wet = Z < max(crests, 0.0)
    if not wet.any():
        return out
    step = max(int(round(0.4 * rate)), 1)
    d = np.sign(np.diff(Z, axis=0))
    turn = np.zeros(n, bool)
    turn[1:-1] = ((d[1:] > 0) & (d[:-1] <= 0)).any(1)                                         # it starts to rise here
    turn[::step] = True
    turn &= wet.any(1)
    s = np.arange(int(round(MINUTE * rate)) + 1) / rate
    fade = np.stack([np.minimum(1.0, 4.0 * (1.0 - s / MINUTE)), np.exp(-s / DRY) * (s < 5.0 * DRY)], 1)     # (the last 15 s)
    for f in np.flatnonzero(turn):
        up = np.where(wet[f], Z[f:f + len(s)] - Z[f], 0.0).max(1)
        got = up[:, None] * fade[:len(up)]
        better = got > best[f:f + len(up)]
        if not better.any():
            continue
        best[f:f + len(up)] = np.where(better, got, best[f:f + len(up)])
        plane = (rows[f:f + len(up)] - rows[f])[:, None, :] * fade[:len(up), :, None]
        out[f:f + len(up)] = np.where(better[..., None], plane, out[f:f + len(up)])
    if np.abs(out[..., :3]).max() < 1e-5:                         # straight up and down: nothing jumps
        return out
    # a part that rolls and heaves goes from one such moment to another: over most of a second, not from picture to picture
    w = max(int(round(0.8 * rate)) // 2, 1)
    c = np.cumsum(np.concatenate([np.zeros((1, 2, 4)), np.pad(out, ((w, w), (0, 0), (0, 0)), mode="edge")]), 0)
    return (c[2 * w + 1:] - c[:-2 * w - 1]) / (2 * w + 1)


# ---------------------------------------------------------------------------- their skin at the water

def slab(points: np.ndarray, tris: np.ndarray, z0: float, z1: float):
    """The triangles cut to the heights z0 … z1: (points, triangles), those that lie flat left out."""
    P = np.asarray(points, float)[np.asarray(tris, int)]               # (n, 3, 3)
    if not len(P):
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    lo, hi = P[:, :, 2].min(1), P[:, :, 2].max(1)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ln = np.linalg.norm(n, axis=1)
    P = P[(hi > z0) & (lo < z1) & (ln > 1e-10) & (np.abs(n[:, 2]) < SKIN_UP * np.maximum(ln, 1e-12))]
    polys = [P]
    out = []
    inside = (P[:, :, 2].min(1) >= z0) & (P[:, :, 2].max(1) <= z1) if len(P) else np.zeros(0, bool)
    out.append(P[inside])
    for tri in polys[0][~inside]:
        poly = list(tri)
        for sign, h in ((1.0, z0), (-1.0, z1)):
            new = []
            for i, p in enumerate(poly):
                q = poly[(i + 1) % len(poly)]
                a, b = sign * (p[2] - h), sign * (q[2] - h)
                if a >= 0.0:
                    new.append(p)
                if (a > 0.0 > b) or (a < 0.0 < b):
                    new.append(p + (q - p) * (a / (a - b)))
            poly = new
            if len(poly) < 3:
                break
        if len(poly) >= 3:
            out.append(np.array([[poly[0], poly[i], poly[i + 1]] for i in range(1, len(poly) - 1)]))
    T = np.concatenate([o for o in out if len(o)]) if any(len(o) for o in out) else np.zeros((0, 3, 3))
    return T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3)


def section_width(points: np.ndarray) -> float:
    """m: the longest way across the points seen from above."""
    if len(points) < 2:
        return 0.0
    xy = np.asarray(points, float)[:, :2]
    a = np.linspace(0.0, math.pi, 12, endpoint=False)
    d = xy @ np.array([np.cos(a), np.sin(a)])
    return float(np.ptp(d, axis=0).max())
