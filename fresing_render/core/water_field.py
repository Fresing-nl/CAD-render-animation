"""Where a body's water differs over it (task 1035i, no Blender): a river that changes along its way (``Pick.stops``), another
water that runs into it, and the lee of a bank. ``layout`` = what ``blender/water_look.dress`` takes: (pick, field or None).

Units: metres, degrees (0 = +x, anticlockwise). Hand-over note ``tasks/1035/i-API.md``."""

from __future__ import annotations

import math

import numpy as np

from . import water_kinds as K

MOST = 384              # points of a field along its longer side
LEE = 0.85              # less wind than this somewhere on the water: the lee is drawn


def _rivers(t, sid: str = "") -> list:
    return [r for r in t.stamps if getattr(r, "KIND", "") == "river" and (not sid or r.id != sid)]


def _along(P, X, Y):
    """The share (0 … 1) of the way along the line P of the place nearest to each point."""
    s0 = np.concatenate([[0.0], np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))])
    best, out = np.full(X.shape, np.inf), np.zeros(X.shape)
    for k in range(len(P) - 1):
        a, d = P[k], P[k + 1] - P[k]
        n = float(d @ d)
        if n <= 0.0:
            continue
        u = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / n, 0.0, 1.0)
        q = (X - a[0] - u * d[0]) ** 2 + (Y - a[1] - u * d[1]) ** 2
        near = q < best
        best = np.where(near, q, best)
        out = np.where(near, s0[k] + u * math.sqrt(n), out)
    return out / max(s0[-1], 1e-9)


def _fine(P, step: float):
    """The line with a point every ``step`` m at most."""
    out = [P[:1]]
    for a, b in zip(P[:-1], P[1:]):
        n = max(int(math.ceil(math.hypot(*(b - a)) / step)), 1)
        out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.concatenate(out)


def _wet_at(t, body, x, y):
    rows, cols = body.win
    i = np.rint((np.asarray(x) - t.origin[0]) / t.step).astype(int) - cols.start
    j = np.rint((np.asarray(y) - t.origin[1]) / t.step).astype(int) - rows.start
    ny, nx = body.wet.shape
    ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
    return ok & body.wet[np.clip(j, 0, ny - 1), np.clip(i, 0, nx - 1)]


def comes_in(t, st) -> list:
    """The picked rivers that end in this body, by their stamp: [(river, its pick)]. A river nobody picked a water for
    changes nothing."""
    out = []
    for r in _rivers(t, st.id):
        p = K.read(getattr(r, "look", ""))
        if p is not None and (r.into == st.id or not r.into):
            out.append((r, p))
    return out


def about(t, st) -> str:
    """What a body's water depends on beside its own shape ("" = nothing is picked): a change of it draws it anew."""
    look = getattr(st, "look", "")
    if not look:
        return ""
    return look + "".join(f"|{r.id} {r.look} {r.width:g} {r.points[-1]}" for r, _p in comes_in(t, st))


def _mouths(t, body, st) -> list:
    """(mouth, the way it runs on, width, reach, what is in it) of every river that ends in this body's water."""
    out = []
    for r, p in comes_in(t, st):
        P = _fine(np.asarray(r.points, float)[:, :2], max(t.step, 0.5))
        wet = _wet_at(t, body, P[:, 0], P[:, 1])
        if not wet[-1]:
            continue
        dry = np.nonzero(~wet)[0]
        k = min(int(dry[-1]) + 1 if len(dry) else 0, len(P) - 1)
        a = P[max(k - 4, 0)]
        way = P[min(k + 2, len(P) - 1)] - a
        way = way / max(math.hypot(*way), 1e-9)
        reach = 0.0
        if getattr(st, "KIND", "") == "river":                        # a river takes it along with it
            Q = _fine(np.asarray(st.points, float)[:, :2], max(st.width, 1.0))
            i = int(np.argmin(((Q - P[k]) ** 2).sum(1)))
            run = Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]
            run = run / max(math.hypot(*run), 1e-9)
            way = 0.3 * way + run
            reach = max(20.0 * r.width, 6.0 * st.width)
        out.append((P[k], way, float(r.width), reach, K.along(p, [1.0])[0]))
    return out


def _sums(p, X, Y, line, mouths, seed: int) -> np.ndarray:
    """What is in the water at each point: n x 5."""
    v = K.along(p, _along(line, X, Y) if line is not None and p.stops else np.zeros(X.shape))
    for i, (at, way, width, reach, theirs) in enumerate(mouths):
        v = K.blend(v, theirs, K.plume(X, Y, at, way, width, reach, seed + 7 * i))
    return v


def _grid(box, step: float, most: int = MOST):
    x0, y0, x1, y1 = box
    cell = max(step, max(x1 - x0, y1 - y0) / (most - 1))
    nx, ny = max(int(round((x1 - x0) / cell)) + 1, 2), max(int(round((y1 - y0) / cell)) + 1, 2)
    return np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)), cell


def layout(t, body, st, toward: float, stands=None):
    """(pick, field or None) of a body on the terrain ``t`` (None: no water is picked for it). ``toward``: where the wind blows
    to. ``stands``: heights (m) of what stands on the ground – trees, houses – as a grid like ``t.h``, for the lee."""
    p = K.read(getattr(st, "look", ""))
    if p is None:
        return None
    rows, cols = body.win
    ox, oy = t.origin
    box = (ox + cols.start * t.step, oy + rows.start * t.step, ox + (cols.stop - 1) * t.step, oy + (rows.stop - 1) * t.step)
    (X, Y), cell = _grid(box, t.step)
    river = getattr(st, "KIND", "") == "river"
    mouths = _mouths(t, body, st)

    def at(a, off):                                                   # the grid's nearest points
        j = np.clip(np.rint((Y - oy) / t.step).astype(int) - off[0], 0, a.shape[0] - 1)
        i = np.clip(np.rint((X - ox) / t.step).astype(int) - off[1], 0, a.shape[1] - 1)
        return a[j, i]
    wet = at(body.wet, (rows.start, cols.start))
    h = at(t.h, (0, 0)).astype(float)
    if stands is not None:
        h = h + at(np.asarray(stands, float), (0, 0))
    surface = np.nan_to_num(at(body.surface, (rows.start, cols.start)).astype(float), nan=float(np.nanmean(body.surface)))
    wind = K.shelter(h, surface, cell, toward)
    lee = bool(wet.any()) and float(wind[wet].min()) < LEE
    if not (lee or mouths or p.stops):
        return p, None
    seed = sum(map(ord, st.id))
    v = _sums(p, X, Y, np.asarray(st.points, float)[:, :2] if river else None, mouths, seed)
    return p, K.field_of(box, X.shape, v, wind if lee else None)


def sea_field(t, p, level: float):
    """The field of a sea ``p`` with the picked rivers that end in it, or None: a river ends in the sea when its last point's
    ground lies under ``level`` (m). It covers what the rivers reach; outside it the sea is as at its edge."""
    mouths = []
    for r, q in comes_in(t, _Sea()):
        P = _fine(np.asarray(r.points, float)[:, :2], max(t.step, 0.5))
        lv = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(r.points)), r.water_levels())
        low = lv <= level + 0.05
        i = np.clip(np.rint((P[:, 0] - t.origin[0]) / t.step).astype(int), 0, t.h.shape[1] - 1)
        j = np.clip(np.rint((P[:, 1] - t.origin[1]) / t.step).astype(int), 0, t.h.shape[0] - 1)
        low |= (t.h[j, i] < level) & (lv < level + 0.5)
        if not low[-1]:
            continue
        dry = np.nonzero(~low)[0]
        k = min(int(dry[-1]) + 1 if len(dry) else 0, len(P) - 1)
        way = P[k] - P[max(k - 6, 0)] if k else P[min(6, len(P) - 1)] - P[0]
        mouths.append((P[k], way, float(r.width), 0.0, K.along(q, [1.0])[0]))
    if not mouths:
        return None
    ends = [(m[0][0] + u * r, m[0][1] + v * r) for m in mouths for r in (max(36.0 * m[2], 120.0),) for u, v in ((-1, -1), (1, 1))]
    lo, hi = np.min(ends, axis=0), np.max(ends, axis=0)
    box = (float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1]))
    (X, Y), _cell = _grid(box, t.step, 2 * MOST)
    return K.field_of(box, X.shape, _sums(p, X, Y, None, mouths, 5), None)


class _Sea:
    id, into, KIND, look = "", "", "sea", ""
