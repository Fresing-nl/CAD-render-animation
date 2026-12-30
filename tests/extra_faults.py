"""Task 1015a: what must hold for the bridges, quays, fences and gardens of every place, whatever the map – one list of faults in
words (empty = fine)."""

from __future__ import annotations

import json

import numpy as np

from fresing_render.core import area_pieces as A
from fresing_render.core import extra_pieces as X
from fresing_render.core import real_shapes as P
from fresing_render.core import road_junctions as J
from fresing_render.core import roads as R
from fresing_render.core import terrain as T


def points_of(m) -> np.ndarray:
    """What is drawn as points no more than about half a metre apart: corners, middles, along the edges."""
    at = np.cumsum(m.total) - m.total
    out = [m.co]
    for n in (3, 4):
        k = np.nonzero(m.total == n)[0]
        if len(k):
            q = m.co[m.loops[at[k][:, None] + np.arange(n)]]
            out.append(q.mean(1))
            for f in (0.25, 0.5, 0.75):
                out.append((q * (1 - f) + np.roll(q, -1, 1) * f).reshape(-1, 3))
    return np.vstack(out)


def in_streets(t, q, skip=(), by: float = 0.03) -> list:
    """[(street or crossing, a point in it)] of points that stand on a street's surface (up to 3.9 m over it)."""
    out = []
    lo, hi = q.min(0), q.max(0)
    for r in R.roads(t):
        x0, y0, x1, y1 = r.bounds()
        if r.id in skip or x0 > hi[0] or x1 < lo[0] or y0 > hi[1] or y1 < lo[1]:
            continue
        s, o, a, near = r.locate(q[:, 0], q[:, 1], far=r.edge + 1.0)
        k = near & (a <= 0.0) & (s > 0.1) & (s < r.line().length - 0.1) & (np.abs(o) < r.edge - by)
        k[k] = q[k, 2] < r.section(s[k], o[k]) + 3.9
        if k.any():
            out.append((r.id, tuple(q[k][0].round(2).tolist())))
    for j in J.junctions(t):
        geo = j._try() if j.ribbon else None
        if geo is None:
            continue
        k = np.hypot(q[:, 0] - geo.C[0], q[:, 1] - geo.C[1]) < geo.core + 2.0
        if k.any():
            on = geo.cover(q[k, 0], q[k, 1], by) & (q[k, 2] < t.height(q[k, 0], q[k, 1]) + 3.9)
            if on.any():
                out.append((j.id, tuple(q[k][on][0].round(2).tolist())))
    return out


def faults(pl, extras, shapes=None) -> list:
    t, out = pl.terrain, []
    tracks = [(np.asarray(q), h) for q, h in pl.raw.rails if len(q) > 1]
    wet = np.zeros(t.h.shape, bool) if pl.sea is None else t.h < pl.sea - 0.3
    from fresing_render.core import water as W
    for b in W.sync(t).bodies:
        wet[b.win] |= b.wet
    g = P.Grid.of(t)
    decks = []
    for st in X.pieces(t):
        m = (shapes or {}).get(st.id) or X.shape(t, st)
        if m is None and isinstance(st, X.Garden) and st.style == "none" and not st.path and not st.shed:
            continue                                         # (an open lawn: nothing to draw)
        if m is None or not len(m.co):
            out.append(f"{st.id} is not drawn")
            continue
        if not np.isfinite(m.co).all() or not np.isfinite(m.uv).all() or m.loops.max() >= len(m.co):
            out.append(f"{st.id}: its shape is broken")
            continue
        q = points_of(m)
        x0, y0, x1, y1 = t.rect
        if (q[:, 0] < x0 - 1).any() or (q[:, 0] > x1 + 1).any() or (q[:, 1] < y0 - 1).any() or (q[:, 1] > y1 + 1).any():
            out.append(f"{st.id} reaches out of the square")
        for name, p in in_streets(t, q):
            out.append(f"{st.id} stands in {name} at {p}")
        for line, half in tracks:
            low = q[q[:, 2] < t.height(q[:, 0], q[:, 1]) + 4.5]
            if len(low) and (X._to_line(low[:, 0], low[:, 1], line.tolist(), 5.0) < half - 1.1).any():
                out.append(f"{st.id} stands on the rails")
        if isinstance(st, X.Bridge) and st.carries != "jetty":
            r = st.road()
            for s in st.piers:
                p = r.place(np.full(3, s), np.array([-0.7, 0.0, 0.7]) * r.edge)
                j, i = g.cell(p[:, 0], p[:, 1])
                if wet[j, i].any():
                    out.append(f"{st.id}: a pier in the water")
            for d in decks:
                s, o, a, near = d.road().locate(*r.line().xy[2:-2].T, far=30.0)
                k = near & (a <= 0) & (np.abs(o) < st.half + d.half)
                z = np.interp(np.arange(len(r.line().xy))[2:-2], np.linspace(0, len(r.line().xy) - 1, len(st.levels)), st.levels)
                if (k & (np.abs(d.road().z_centre(s) - z) < 1.5)).any():
                    out.append(f"{st.id} and {d.id} stand in each other")
            decks.append(st)
        elif isinstance(st, (X.Garden, X.Barrier, A.Fence)):
            j, i = g.cell(m.co[:, 0], m.co[:, 1])
            if wet[j, i].mean() > 0.03:
                out.append(f"{st.id} stands in the water")
        again = T.stamp_from_data(json.loads(json.dumps(st.to_data())))
        if again.to_data() != st.to_data():
            out.append(f"{st.id} is not the same when it is read back")
    ids = [s.id for s in t.stamps]
    if len(set(ids)) != len(ids):
        out.append("two pieces have one name")
    if not np.isfinite(t.h).all():
        out.append("the ground is broken")
    return out
