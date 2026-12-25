"""Where the sea meets what stands in it (task 0864a): the wet band and the lace of foam, as numbers. No Blender.

**The wet band.** The drawn sea is a sum of sines (``core/sea.py``), so at any spot and moment both the water's height S
and its "other half" C (the same sum with cosines) are known. Together they say how high the waves run just now
(E = sqrt(S² + C²)) and where in its wave the spot is – and so how long ago the water last stood at a height z above the
still sea: ``since``. Nothing is remembered from picture to picture: any frame, in any order, gives the same band.

    film    1 where the water just was, dying away as it dries (``DRY`` s): a shining sheet
    damp    1 up to the highest crest of the last minute (``reach``), a ragged edge: darker, no shine

Per thing (``blender/water_edge.py`` puts them on the object): ``k`` = how much higher the water climbs on it than out at
sea – a wall wider than a wave throws it back (``wall_factor``), a slim pile lets it pass –, for a ship ``q`` = how much
the water really runs up and down her side, her own heave taken off (``ship_factor``), and ``lift`` = how far a part that
dips has come up out of the water in the last minute / the last seconds (``lifts``).

**The lace of foam** needs only which things go down THROUGH the surface (``makes_foam``) and their skin near the water
(``slab``); the sea's own shader draws it (``blender/water_edge.py``)."""

from __future__ import annotations

import math

import numpy as np

from . import sea as sea_core

DRY = 7.0                    # s in which the shining film dies away to a third
MINUTE = 60.0                # s: the damp band reaches the highest crest of the last minute
WALL_MORE = 0.9              # a wall that throws the whole wave back: the crest in front of it nearly twice as high
WALL_FROM, WALL_FULL = 0.2, 1.0      # x the main waves' length: how wide a thing is that begins / fully does so
SHIP_WALL = 0.35             # … a floating hull does it less: the waves pass under her
THROUGH = (0.3, 0.2)         # m + x Hs: a thing goes down through the surface when it reaches this deep
THIN = 2.0                   # m: a pile slimmer than this and deeper than ``PILE_DEPTH`` x its width gets no foam (0578)
PILE_DEPTH = 1.5
FOAM_WIDTH = 1.6             # m: the lace on the side the waves come from (less behind)
SKIN_UP = 0.93               # faces that lie flatter than this are no wall: no foam along them
ROWS = 36                    # waves the band follows, the strongest: within a tenth of Hs of the drawn water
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


def since(z, S, C, omega: float):
    """s since the water last stood at z (0 = it does now); a height the waves do not reach now: up to one wave."""
    E = np.sqrt(S * S + C * C) + 1e-6
    a = np.arcsin(np.clip(z / E, -1.0, 1.0))
    return np.where(np.asarray(z) <= S, 0.0, np.mod(a - np.arctan2(S, C), 2.0 * math.pi) / omega)


def band(z, S, C, omega: float, top: float, k: float = 1.0, lift=(0.0, 0.0), jag=0.0):
    """(film, damp) at the height z (m above the still water, as the thing lies in still water): 0 … 1 each.

    ``top`` = ``reach`` of the sea; ``jag`` -1 … 1 the ragged edge's noise at the spot."""
    S, C, top = k * S, k * C, k * top
    E = np.sqrt(S * S + C * C) + 1e-6
    zr = z - 0.18 * top * jag                                    # the edge runs up a little here, less there
    soft = 0.10 * top + 0.03
    film = np.exp(-since(zr, S, C, omega) / DRY) * (1.0 - smooth(zr, E - soft, E + soft))
    film = np.maximum(film, 1.0 - smooth(zr, S + lift[1], S + lift[1] + 3.0 * soft))      # just over the water, or just out
    high = np.maximum(top, E) + lift[0]
    damp = 1.0 - smooth(zr, high - 2.0 * soft, high)
    return np.clip(np.where(np.minimum(z, zr) <= S, 1.0, film), 0.0, 1.0), np.clip(np.maximum(damp, film), 0.0, 1.0)


# ---------------------------------------------------------------------------- what stands in it

def wall_factor(width: float, rows, ship: bool = False) -> float:
    """1 … 1.9: how much higher the water climbs on a thing ``width`` m wide than out at sea."""
    if not rows or width <= 0.0:
        return 1.0
    lam = sum(r[0] ** 2 * 2.0 * math.pi / math.hypot(r[1], r[2]) for r in rows) / sum(r[0] ** 2 for r in rows)
    more = WALL_MORE * float(smooth(width / lam, WALL_FROM, WALL_FULL))
    return 1.0 + more * (SHIP_WALL if ship else 1.0)


def ship_factor(length: float, rows) -> float:
    """0.35 … 1: the share of the waves that runs up and down a hull's side: a ship shorter than the waves goes up and
    down with them, a long one lies still while they pass."""
    if not rows or length <= 0.0:
        return 1.0
    e = sum(r[0] ** 2 for r in rows)
    out = 0.0
    for a, kx, ky, _om, _ph in rows:
        x = 0.5 * math.hypot(kx, ky) * length * 0.7
        rides = math.sin(x) / x if x > 1e-6 else 1.0
        out += a * a * (1.0 - max(rides, 0.0)) ** 2
    return max(math.sqrt(out / e), 0.35)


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
