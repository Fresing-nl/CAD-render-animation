"""The great bridges of a real place (task 1035e): from the gaps ``real_place`` leaves for bridges to ``bridge_plan.Plan``s, and what stands on the ground of a made one as
pieces for the world check. Reads the place, changes nothing. No Blender."""

from __future__ import annotations

import numpy as np

from . import bridge_plan as BP

GREAT = 90.0             # m: shorter ones are 1015a's, unless the map calls them arched, hung or movable
STEP = 2.0
NAMED = {"bascule", "swing", "lift", "drawbridge"}, {"arch", "suspension", "cable-stayed", "truss", "cantilever", "humpback"}
SHIPS = {"ocean": "ocean", "sea": "sea"}


def _tags(pl, b) -> dict:
    """The map's own words for a bridge."""
    m = getattr(getattr(pl, "raw", None), "map", None)
    ids = {f.thing for f in pl.facts_of(b.id) if f.thing}
    return next((dict(t.tags) for t in getattr(m, "things", ()) if t.id in ids), {})


def wet(pl, x, y) -> np.ndarray:
    """The water's level at places, NaN where it is dry."""
    from . import water as W
    x, y = np.asarray(x, float), np.asarray(y, float)
    t = pl.terrain
    X, Y = t.grid(t.whole())
    i = np.rint((x - X[0, 0]) / t.step).astype(int)
    j = np.rint((y - Y[0, 0]) / t.step).astype(int)
    out = np.full(len(x), np.nan)
    ok = (i >= 0) & (j >= 0) & (j < X.shape[0]) & (i < X.shape[1])
    if pl.sea is not None and pl.sea_points is not None:
        k = np.nonzero(ok)[0]
        out[k[np.asarray(pl.sea_points)[j[k], i[k]] & (t.h[j[k], i[k]] < pl.sea)]] = pl.sea
    for b in W.sync(t).bodies:
        r, c = j - b.win[0].start, i - b.win[1].start
        k = np.nonzero(ok & (r >= 0) & (c >= 0) & (r < b.wet.shape[0]) & (c < b.wet.shape[1]))[0]
        k = k[b.wet[r[k], c[k]]]
        out[k] = np.fmax(out[k], b.surface[r[k], c[k]])
    return out


def _stretches(s, on):
    """[(from, to)] where ``on`` holds along ``s``."""
    q = np.diff(np.concatenate([[0], on.astype(int), [0]]))
    return [(float(s[a]), float(s[b - 1])) for a, b in zip(np.nonzero(q > 0)[0], np.nonzero(q < 0)[0])]


def _cross(P, d, Q):
    """[(m along P, m along Q's own piece as a share, piece)] where two lines cross."""
    from . import real_shapes as S
    Q = np.asarray(Q, float)[:, :2]
    i, j, t, u = S.crossings(P[:-1], P[1:], Q[:-1], Q[1:])
    return [(float(d[a] + b * (d[a + 1] - d[a])), int(c), float(e), P[a + 1] - P[a], Q[c + 1] - Q[c]) for a, b, c, e in zip(i, t, j, u)]


def over_of(pl, line, half, cls="", skip="") -> list:
    """What a bridge along ``line`` crosses: waters, streets, railways and the lower bridges (``skip``: its own name)."""
    from . import roads as R
    P = np.asarray(line, float)[:, :2]
    d = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    s = np.linspace(0.0, d[-1], max(int(d[-1] / STEP), 8) + 1)
    x, y = np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])
    out = []
    w = wet(pl, x, y)
    for a, b in _stretches(s, np.isfinite(w)):
        if b - a >= 2.0:
            out.append(BP.Over("water", a, b, float(np.nanmax(w[(s >= a) & (s <= b)])), cls))
    end = min(6.0, 0.1 * d[-1])
    for r in R.roads(pl.terrain):
        q = r.bounds()
        if q[2] < x.min() or q[0] > x.max() or q[3] < y.min() or q[1] > y.max():
            continue
        t, o, past, near = r.locate(x, y, far=60.0)
        on = near & (np.abs(o) < 0.5 * r.width + 0.5) & (np.abs(past) < 0.5) & (s > end) & (s < d[-1] - end)
        for a, b in _stretches(s, on):
            if b - a < 0.5 * d[-1]:
                k = (s >= a) & (s <= b)
                out.append(BP.Over("road", a - 1.0, b + 1.0, float(np.max(r.z_centre(t[k])))))
    mine = float(np.min(np.asarray(line, float)[[0, -1], 2]))

    def way(kind, Q, wide, level):
        for at, j, u, p, q in _cross(P, d, Q):
            n = np.hypot(*p) * np.hypot(*q)
            sin, cos = abs(p[0] * q[1] - p[1] * q[0]) / max(n, 1e-9), abs(p @ q) / max(n, 1e-9)
            k = (0.5 * wide + half * cos) / max(sin, 0.2) + 1.0
            if end < at < d[-1] - end:
                out.append(BP.Over(kind, max(at - k, 0.1), min(at + k, d[-1] - 0.1), level(at, j, u)))
    for Q, h in getattr(pl.raw, "rails", ()):
        if len(Q) > 1:
            way("rail", Q, 2.0 * h, lambda at, j, u: float(pl.terrain.height(np.interp(at, d, P[:, 0]), np.interp(at, d, P[:, 1]))))
    for b in getattr(pl, "bridges", ()):
        low = float(np.mean(b.levels))
        if b.id != skip and low < mine and len(b.points) > 1:
            way("rail" if b.rail else "road", b.points, b.width, lambda at, j, u, z=low: z)
    return out


def of_place(pl, *, edits=None, country="", seed=0, least=GREAT, ships=None) -> list:
    """[Plan] for the bridges of ``pl`` that are great ones: ``least`` m and longer, or of a named kind. ``edits``: {bridge's key: what the user chose}; ``ships``: {key: waterway
    class}. A plan that cannot be built keeps its ``reason``: that gap stays as it is."""
    out = []
    for b in getattr(pl, "bridges", ()):
        if b.rail:
            continue
        P = np.asarray(b.points, float)
        if len(P) < 2:
            continue
        L = float(np.hypot(*np.diff(P[:, :2], axis=0).T).sum())
        tags = _tags(pl, b)
        named = tags.get("bridge:movable") in NAMED[0] or tags.get("bridge:structure") in NAMED[1]
        mine = dict((edits or {}).get(b.id, {}))
        if L < least and not named and not mine.get("kind"):
            continue
        d = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))])
        z = np.interp(d, [0.0, d[-1]], b.levels)
        if "width" not in tags and "lanes" not in tags:
            tags["width"] = b.width
        if b.path and "highway" not in tags:
            tags["highway"] = "footway"
        line = np.column_stack([P[:, :2], z])
        t = pl.terrain
        out.append(BP.plan(b.id, line, tags, over_of(pl, line, 0.5 * b.width, (ships or {}).get(b.id, ""), b.id), ground=lambda x, y, t=t: t.height(np.asarray(x, float), np.asarray(y, float)),
                           country=country, seed=seed, edits=mine))
    return out


def pieces(b) -> list:
    """A built bridge's feet as ``world_check.Piece``s (they may stand in water: that is what piers do)."""
    from . import world_check as wc
    out = []
    for i, s in enumerate(b.stands, 1):
        (x, y), t = s["at"], s["turn"]
        h, k = s["half"], 0.5 * s["thick"]
        c, n = np.cos(t), np.sin(t)
        ring = tuple((float(x + u * c - v * n), float(y + u * n + v * c)) for u, v in ((-k, -h), (k, -h), (k, h), (-k, h)))
        out.append(wc.Piece(f"{b.name}/foot {i}", "pier", at=(float(x), float(y), float(s["foot"])), height=float(max(s["top"] - s["foot"], 0.1)), outline=ring, allow=("water", "pose", "spacing", "buried", *(("street",) if s["end"] else ()))))
    return out
