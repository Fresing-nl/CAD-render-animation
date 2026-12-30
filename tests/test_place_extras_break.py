"""Task 1015a, the independent tester's file: maps meant to break the bridges, tunnels, quays, fences and gardens of a real
place, with a check of its own (``wrong``) that looks at what is DRAWN: every face of every piece as points 0.3 m apart against
the streets' own drawn ribbons, the houses' outlines, the water, the rails and each other. A failing test shows a fault of the
code. Everything is invented. No Blender, no network."""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]

import make_test_places as made  # noqa: E402
import test_nasty_maps as N  # noqa: E402
from fresing_render.core import area_pieces as A  # noqa: E402
from fresing_render.core import extra_pieces as X  # noqa: E402
from fresing_render.core import place_fit as PF  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402
from fresing_render.core import water as W  # noqa: E402

CELL = 0.25


# ---------------------------------------------------------------------------------------------------- the check's tools

def spots(co, loops, total, step=0.3) -> np.ndarray:
    """Points on every face, no more than ``step`` m apart."""
    at, tri = np.cumsum(total) - total, []
    for n in np.unique(total).tolist():
        k = at[total == n]
        tri += [loops[np.column_stack([k, k + j, k + j + 1])] for j in range(1, n - 1)]
    p = co[np.vstack(tri)].astype(float)
    e = np.stack([np.linalg.norm(p[:, (i + 1) % 3] - p[:, i], axis=1) for i in range(3)], 1)
    i = e.argmax(1)
    r = np.arange(len(p))
    a, b, c = p[r, i], p[r, (i + 1) % 3], p[r, (i + 2) % 3]
    long = np.maximum(e.max(1), 1e-9)
    high = np.linalg.norm(np.cross(b - a, c - a), axis=1) / long
    n, m = np.ceil(long / step).astype(int) + 1, np.ceil(high / step).astype(int) + 1
    out = []
    for key in np.unique(n * 100000 + m).tolist():
        k = n * 100000 + m == key
        u, v = (w.ravel() for w in np.meshgrid(np.linspace(0, 1, key // 100000), np.linspace(0, 1, key % 100000)))
        q = (1 - v)[None, :, None] * (a[k][:, None] + u[None, :, None] * (b - a)[k][:, None]) + v[None, :, None] * c[k][:, None]
        out.append(q.reshape(-1, 3))
    return np.vstack(out)


class Sheet:
    """The square in cells of 0.25 m."""

    def __init__(self, rect):
        self.x, self.y = rect[0] - 2, rect[1] - 2
        self.shape = (int((rect[3] - rect[1] + 4) / CELL) + 1, int((rect[2] - rect[0] + 4) / CELL) + 1)

    def cell(self, x, y):
        return (np.clip(((np.asarray(y) - self.y) / CELL).astype(int), 0, self.shape[0] - 1),
                np.clip(((np.asarray(x) - self.x) / CELL).astype(int), 0, self.shape[1] - 1))

    def top(self, q) -> np.ndarray:
        out = np.full(self.shape, -np.inf, np.float32)
        np.maximum.at(out, self.cell(q[:, 0], q[:, 1]), q[:, 2])
        return out

    def ring(self, ring) -> tuple:
        """The cells inside an outline (flat rows, columns)."""
        ring = np.asarray(ring, float)
        (j0, j1), (i0, i1) = (np.sort(v) for v in self.cell(*np.array([ring.min(0), ring.max(0)]).T))
        j, i = (v.ravel() for v in np.meshgrid(np.arange(j0, j1 + 1), np.arange(i0, i1 + 1), indexing="ij"))
        k = inside(self.x + (i + 0.5) * CELL, self.y + (j + 0.5) * CELL, ring)
        return j[k], i[k]


def inside(x, y, ring) -> np.ndarray:
    out = np.zeros(np.shape(x), bool)
    for (ax, ay), (bx, by) in zip(ring, np.roll(ring, -1, 0)):
        if ay != by:
            out ^= ((ay > y) != (by > y)) & (x < ax + (y - ay) * (bx - ax) / (by - ay))
    return out


def shrunk(m, n=1) -> np.ndarray:
    m = m.copy()
    for _ in range(n):
        s = m.copy()
        s[1:] &= m[:-1]
        s[:-1] &= m[1:]
        s[:, 1:] &= m[:, :-1]
        s[:, :-1] &= m[:, 1:]
        m = s
    return m


def apart(q, line, by=5.0) -> bool:
    return bool((q[:, :2].min(0) > np.max(line, 0) + by).any() or (q[:, :2].max(0) < np.min(line, 0) - by).any())


def line_far(x, y, line) -> np.ndarray:
    d = np.full(np.shape(x), np.inf)
    for a, b in zip(np.asarray(line, float)[:-1], np.asarray(line, float)[1:]):
        e = b - a
        u = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / max(e @ e, 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - u * e[0], y - a[1] - u * e[1]))
    return d


def where(q) -> str:
    return "({:.1f}, {:.1f}, {:.1f})".format(*q)


def least(what: str, q, n: int = 3) -> list:
    return [f"{what} at {where(q[len(q) // 2])} ({len(q)} points)"] if len(q) >= n else []


# ----------------------------------------------------------------------------------------------------------- the check

def wrong(got, draw=None) -> list:
    """Every fault of a finished place, in words."""
    pl, t = got.place, got.place.terrain
    out: list = []
    sheet = Sheet(t.rect)
    ways = [spots(m["co"], np.concatenate([np.asarray(m["faces"]).ravel(), np.asarray(m.get("tris", ())).ravel()]).astype(int),
                  np.array([4] * len(m["faces"]) + [3] * len(m.get("tris", ()))), 0.2) for m in got.ribbons.values()]
    street = sheet.top(np.vstack(ways)) if ways else np.full(sheet.shape, -np.inf, np.float32)
    on = shrunk(np.isfinite(street), 1)
    house = np.zeros(sheet.shape, bool)
    for h in pl.raw.houses:
        house[sheet.ring(h.ring)] = True
    house = shrunk(house, 1)
    wet = np.zeros(t.h.shape, bool) if pl.sea is None else t.h < pl.sea - 0.05
    for b in W.sync(t).bodies:
        wet[b.win] |= b.wet
    deep = shrunk(wet, 1)

    def in_water(q):
        i, j = (np.clip(np.rint((q[:, a] - t.origin[a]) / t.step).astype(int), 0, wet.shape[1 - a] - 1) for a in (0, 1))
        return deep[j, i]
    if not np.isfinite(t.h).all():
        return ["the ground is broken"]
    # the ground over a street
    j, i = (v.ravel()[::7] for v in np.nonzero(shrunk(on, 2)))
    x, y = sheet.x + (i + 0.5) * CELL, sheet.y + (j + 0.5) * CELL
    k = np.asarray(t.height(x, y)) > street[j, i] + 0.12
    if k.sum() >= 6 or any(isinstance(st, A.Quay) for st in X.pieces(t)):      # (only what these pieces did to it)
        meta, arrays = t.to_data()
        ours = {st.id for st in X.pieces(t)}
        bare = T.Terrain.from_data({**meta, "stamps": [v for v in meta["stamps"] if v["id"] not in ours]}, arrays)
        was, now = np.asarray(bare.height(x, y)), np.asarray(t.height(x, y))
        k &= now > was + 0.05
        out += least("the ground sinks away under a street", np.column_stack([x, y, now - was])[
            (now < was - 0.4) & (was > street[j, i] - 0.5) & ~np.isin(np.arange(len(x)), _mouths(t, x, y))], 6)
    out += least("the ground lies over a street", np.column_stack([x, y, street[j, i]])[k], 6)
    lawns = np.zeros(sheet.shape, np.int32)
    solid: dict = {}
    all_ = X.pieces(t)
    by = {}
    for n, st in enumerate(all_):
        m = got.pieces.get(st.id)
        if m is None or not len(m.total):
            if not (isinstance(st, X.Garden) and st.style == "none" and not st.path and not st.shed):
                out.append(f"{st.id} is not drawn")
            continue
        if not (np.isfinite(m.co).all() and np.isfinite(m.uv).all()) or m.loops.max() >= len(m.co):
            out.append(f"{st.id}: broken numbers")
            continue
        q = spots(m.co, m.loops, m.total)
        by[st.id] = q
        jetty = isinstance(st, X.Bridge) and st.carries == "jetty"
        x0, y0, x1, y1 = t.rect
        out += least(f"{st.id} reaches out of the square", q[(q[:, 0] < x0 - .3) | (q[:, 0] > x1 + .3) | (q[:, 1] < y0 - .3) | (q[:, 1] > y1 + .3)])
        c = sheet.cell(q[:, 0], q[:, 1])
        g = np.asarray(t.height(q[:, 0], q[:, 1]), float)
        up = q[:, 2] - street[c]
        k = on[c] & (up > 0.06) & (up < 4.0)
        if isinstance(st, X.TunnelMouth):                      # (over its own street it is a roof: 4.5 m free)
            k &= up < 3.9
        if isinstance(st, X.Bridge):                           # (where it meets its street they touch)
            r = st.road()
            s = r.locate(q[:, 0], q[:, 1], far=1e9)[0]
            k &= np.minimum(s, r.line().length - s) > 1.2
        out += least(f"{st.id} stands in a street", q[k], 6)
        out += least(f"{st.id} stands in a house", q[house[c] & (q[:, 2] > g - 0.1)])
        for line, _half in pl.raw.rails:
            if len(line) > 1 and not apart(q, line):
                near = line_far(q[:, 0], q[:, 1], line) < 1.45
                out += least(f"{st.id} stands on the rails", q[near & (q[:, 2] > g - 0.05) & (q[:, 2] < g + 4.6)])
        for line, wide, rail in pl.raw.strips:
            if not rail and len(line) > 1 and wide > 1.0 and not isinstance(st, A.Quay) and not apart(q, line):
                near = line_far(q[:, 0], q[:, 1], line) < wide / 2 - 0.25
                ends = np.minimum(np.hypot(*(q[:, :2] - line[0]).T), np.hypot(*(q[:, :2] - line[-1]).T)) < 1.5
                flat = np.asarray([k in ("slabs", "planks", "deck") for k in m.looks]) if isinstance(st, X.Garden) else None
                hit = near & ~ends & (q[:, 2] > g + (0.12 if flat is not None else 0.05)) & (q[:, 2] < g + 2.2)
                out += least(f"{st.id} stands in a path", q[hit])
        if isinstance(st, (X.Garden, X.Barrier, A.Fence, X.TunnelMouth)):
            out += least(f"{st.id} stands in water", q[in_water(q)])
        if isinstance(st, X.Bridge) and not jetty:
            r = st.road()
            for s in st.piers:
                p = r.place(np.full(5, s), np.linspace(-0.7, 0.7, 5) * r.edge)
                out += least(f"{st.id}: a pier in water", np.column_stack([p, p[:, 0] * 0])[in_water(p)], 1)
            L = r.line().length
            s = np.arange(1.5, max(L - 1.5, 1.6), 0.5)
            for o in (-0.8, 0.0, 0.8):
                p = r.place(s, np.full(len(s), o * r.edge))
                z = r.z_centre(s)
                k = np.asarray(t.height(p[:, 0], p[:, 1])) > z + 0.15
                out += least(f"{st.id}: the ground comes through its deck", np.column_stack([p, np.asarray(t.height(p[:, 0], p[:, 1])) - z])[k], 2)
            z = r.z_centre(np.linspace(0, L, 200))
            rise = np.abs(np.diff(z)).max() / (L / 199)
            if rise > 0.2:
                out.append(f"{st.id} is as steep as {rise:.0%}")
            for e, s in ((0, 0.0), (1, L)):                      # joined at both ends: no step, no gap
                p = r.place(np.array([s]), np.zeros(1))[0]
                z = float(r.z_centre(np.array([s]))[0])
                if min(p[0] - x0, x1 - p[0], p[1] - y0, y1 - p[1]) < 3.5:
                    continue
                if st.carries == "path":
                    a = np.linspace(0, 6.3, 16)
                    d = np.asarray(t.height(p[0] + 1.3 * np.cos(a), p[1] + 1.3 * np.sin(a)), float)
                    d = float(d[np.abs(d - z).argmin()])
                else:
                    a, b = np.meshgrid(np.arange(-0.75, 0.8, CELL), np.arange(-0.75, 0.8, CELL))
                    v = street[sheet.cell(p[0] + a.ravel(), p[1] + b.ravel())]
                    v = v[np.isfinite(v)]
                    if not len(v):
                        if draw is not None and _ways_at(draw, p) < 2:       # (the map has no street there either)
                            continue
                        out.append(f"{st.id}: no street at its end {where((*p, z))}")
                        continue
                    d = float(v[np.abs(v - z).argmin()])
                if abs(d - z) > 0.3:
                    out.append(f"{st.id}: a step of {z - d:+.2f} m at its end {where((*p, z))}")
        if isinstance(st, X.Garden):
            c = sheet.ring(st.outline)
            hit = lawns[c]
            for k in np.unique(hit[hit > 0]).tolist():
                if (hit == k).sum() * CELL ** 2 > 1.0:
                    out.append(f"{st.id} lies on {all_[k - 1].id}: {(hit == k).sum() * CELL ** 2:.1f} m²")
            lawns[c] = n + 1
            own = [h.ring for h in pl.raw.houses if np.hypot(*(np.mean(h.ring, 0) - st.door[:2])) < 14
                   and line_far(*np.array(st.door[:2])[:, None], np.vstack([h.ring, h.ring[:1]])).min() < 1.0]
            other = house.copy()
            for r in own:                                        # (its own house stands in it)
                other[sheet.ring(r)] = False
            yards = on & ~house
            for what, mask in (("a street", yards), ("a house", other)):
                if mask[c].sum() * CELL ** 2 > 0.5:
                    out.append(f"{st.id}: its lawn lies in {what} at {where((*st.outline[0], 0))}: {mask[c].sum() * CELL ** 2:.1f} m²")
        # what stands where, in cubes of 0.3 m
        up = q[q[:, 2] > g + 0.15]
        if isinstance(st, A.Quay):                                 # (two quays that go on into each other share the joint's face)
            up = up[~_at_joint(st, up)]
        solid[st.id] = np.unique(np.floor(up / 0.3).astype(np.int64) @ np.array([1, 1 << 20, 1 << 40]))
        if isinstance(st, X.Garden) and st.shed:                 # a shed in its own hedge
            out += _shed(st)
    kind = {s.id: s for s in all_}
    ids = list(solid)
    box = {k: (by[k].min(0), by[k].max(0)) for k in ids}
    for a, u in enumerate(ids):
        for v in ids[a + 1:]:
            if (box[u][1] < box[v][0]).any() or (box[v][1] < box[u][0]).any():
                continue
            if all(getattr(kind[k], "carries", "") == "jetty" for k in (u, v)):
                continue
            n = len(np.intersect1d(solid[u], solid[v], assume_unique=True))
            lines = all(isinstance(kind[k], (X.Barrier, A.Fence)) for k in (u, v))
            if n > (80 if lines else 12):                        # (two fences may meet at a corner)
                out.append(f"{u} and {v} stand in each other ({n} cubes of 0.3 m)")
    for st in all_:                                              # the map's fences through a garden, a garden round a pier
        if not isinstance(st, X.Garden):
            continue
        for k in ids:
            if k != st.id and not isinstance(kind[k], X.Garden) and (box[k][1][:2] > np.min(st.outline, 0)).all() \
                    and (box[k][0][:2] < np.max(st.outline, 0)).all():
                q = by[k]
                mid = np.mean(st.outline, 0)
                ring = mid + (np.array(st.outline) - mid) * 0.9
                q = q[inside(q[:, 0], q[:, 1], ring)]
                out += least(f"{k} stands in {st.id}", q[q[:, 2] > np.asarray(t.height(q[:, 0], q[:, 1])) + 0.1])
    ids = [s.id for s in t.stamps]
    if len(set(ids)) != len(ids):
        out.append("two pieces have one name")
    out += kept(got)
    if draw is not None:
        out += named(got, draw)
    return out


def _ways_at(draw, p) -> int:
    m = made._new(1)
    draw(m)
    near = {n for q, n in m.nodes.items() if math.dist(q, p) < 0.5}
    return sum(bool(near & set(ids)) for ids, tags in m.ways if "highway" in tags)


def _mouths(t, x, y) -> np.ndarray:
    """The points beside a tunnel's mouth or a bridge's end: there the ground goes down on purpose."""
    near = np.zeros(len(x), bool)
    for st in X.pieces(t):
        if isinstance(st, (X.TunnelMouth, X.Bridge)):
            near |= line_far(x, y, st.road().line().xy[::4]) < 12
    return np.nonzero(near)[0]


def _at_joint(st, q):
    """Which points lie on the face an own end shares with the quay it meets."""
    on = np.zeros(len(q), bool)
    for m, end, back in ((st.meets[0], st.points[0], st.points[1]), (st.meets[1], st.points[-1], st.points[-2])):
        if m:
            a, b = np.subtract(end, back), np.subtract(m, end)
            n = a / np.hypot(*a) + b / np.hypot(*b)
            on |= np.abs((q[:, :2] - end) @ (n / np.hypot(*n))) < 0.31
    return on


def _shed(g) -> list:
    x, y, turn, w, d = g.shed
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    a, b = (v.ravel() for v in np.meshgrid(np.linspace(-w / 2, w / 2, 9), np.linspace(-d / 2, d / 2, 9)))
    px, py = x + a * c - b * s, y + a * s + b * c
    out = [f"{g.id}: its shed stands in its {g.style}"] if g.style != "none" and any(
        line_far(px, py, e).min() < g.thick / 2 for e in g.edges) else []
    return out + ([] if inside(px, py, np.array(g.outline)).all() else [f"{g.id}: its shed stands outside of it"])


def kept(got) -> list:
    """Saved and read back it is the same."""
    t = got.place.terrain
    text = T.store_text(t)
    u = T.from_store(text)
    out = [f"{a.id} is not the same when it is read back" for a, b in zip(t.stamps, u.stamps) if a.to_data() != b.to_data()]
    if len(t.stamps) != len(u.stamps):
        out.append("pieces are lost when it is read back")
    if np.abs(np.asarray(t.h) - np.asarray(u.h)).max() > 1e-4:
        d = np.abs(np.asarray(t.h) - np.asarray(u.h))
        j, i = np.unravel_index(d.argmax(), d.shape)
        out.append(f"the ground is {d.max():.2f} m off when it is read back at ({t.origin[0] + i * t.step:.0f}, {t.origin[1] + j * t.step:.0f})")
    try:
        json.dumps([s.to_data() for s in t.stamps], allow_nan=False)
    except ValueError:
        out.append("a number that is none in the saved data")
    return out


def named(got, draw, strict=False) -> list:
    """Every bridge and tunnel of the map is there or named with a reason; ``strict``: each end of a tunnel."""
    m = made._new(1)
    draw(m)
    at = {n: p for p, n in m.nodes.items()}
    t = got.place.terrain
    x0, y0, x1, y1 = t.rect
    said = [n for rows in got.extras.left.values() for n, _w in rows]
    notes = " | ".join(got.notes)
    out = []
    lines = [r.line().xy for r in PF.drawn(t) if hasattr(r, "line")] + [s for s, _w, _r in got.place.raw.strips]
    decks = [s.road().line().xy for s in t.stamps if isinstance(s, X.Bridge) and s.carries != "jetty"]
    mouths = [np.array(s.points)[-1] for s in t.stamps if isinstance(s, X.TunnelMouth)]
    for ids, tags in m.ways:
        if tags.get("bridge", "no") == "no" and tags.get("tunnel", "no") == "no" or not ("highway" in tags or "railway" in tags):
            continue
        p = np.array([at[n] for n in ids], float)
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        mid = np.array([np.interp(run[-1] / 2, run, p[:, a]) for a in (0, 1)])
        if run[-1] < 1 or not (x0 < mid[0] < x1 and y0 < mid[1] < y1):
            continue
        name = tags.get("name", "")
        if "tunnel" in tags:
            ends = [e for e in (p[0], p[-1]) if x0 + 3 < e[0] < x1 - 3 and y0 + 3 < e[1] < y1 - 3]
            miss = [e for e in ends if not any(np.hypot(*(e - q)) < 3 for q in mouths)]
            if (miss if strict else len(miss) == len(ends) > 0) and name not in said:
                out.append(f"tunnel {name}: no mouth at {[tuple(float(c) for c in e) for e in miss]} and it is not named")
            continue
        if any(line_far(mid[0], mid[1], q) < 5 for q in decks + lines):
            continue
        if name not in said:
            out.append(f"bridge {name}: neither built nor named")
        elif name and name not in notes and len(said) <= 3:
            out.append(f"bridge {name}: not in the notes")
    return out


# ------------------------------------------------------------------------------------------------------ maps by chance

STREETS = ("primary", "secondary", "tertiary", "residential", "residential", "unclassified", "service")
FENCES = (dict(barrier="fence"), dict(barrier="fence", fence_type="chain_link"), dict(barrier="wall"), dict(barrier="hedge"),
          dict(barrier="wall", material="stone", height="3"), dict(barrier="fence", fence_type="palisade"), dict(barrier="city_wall"))


def chance(seed: int):
    """(draw, ground): a town by chance – what is bridged, how, and what stands beside it."""
    c = random.Random(9000 + seed)
    slope, hills = c.choice((0.0, 0.0, 0.01, 0.03)), [(c.uniform(-180, 180), c.uniform(-180, 180), c.uniform(30, 70), c.uniform(-6, 14))
                                                      for _ in range(c.choice((0, 0, 2, 4)))]

    def ground(x, y):
        return 20 + slope * x + sum(h * np.exp(-((x - a) ** 2 + (y - b) ** 2) / r ** 2) for a, b, r, h in hills)

    def draw(m):
        r = random.Random(seed)
        # what lies below, west to east
        base = r.uniform(-25, 25)
        way = made.curve([(-190, base + r.uniform(-20, 20)), (-60, base), (60, base + r.uniform(-8, 8)), (190, base + r.uniform(-20, 20))], 4)
        below = r.choice(("street", "street", "rail", "river", "canal", "two"))
        if below in ("street", "two"):
            m.street(way, r.choice(STREETS[:3]), name="Below")
        if below in ("rail", "two"):
            up = 0 if below == "rail" else 16
            for k in range(r.choice((1, 2))):
                m.way([(x, y + up + 5 * k) for x, y in way], railway="rail")
        wide = r.uniform(12, 45)
        if below in ("river", "canal"):
            m.area([(x, y - wide / 2) for x, y in way] + [(x, y + wide / 2) for x, y in way[::-1]], natural="water", water=below)
            if below == "canal":
                m.way([(x, y + wide / 2) for x, y in way], man_made="quay")
                m.area([(-190, base + 30), (190, base + 30), (190, base + 90), (-190, base + 90)], landuse="harbour")
        # the bridges over it, south to north
        n = 0
        for x in sorted(r.sample(range(-150, 151, 60), 3)):
            half, side, bend = r.uniform(22, 60), r.choice((0, 0, 0, 8.0, 11.0, 14.0)), r.choice((0, 0, 10, 25))
            what = r.choice(("tertiary", "secondary", "residential", "residential", "footway", "cycleway", "rail"))
            for k in range(2 if side else 1):
                n += 1
                xx = x + side * k
                pts = [(xx, base - half), (xx + bend, base), (xx, base + half)] if bend else [(xx, base - half), (xx, base + half)]
                if bend:
                    pts = made.curve(pts, 4)
                tags = dict(railway="rail") if what == "rail" else dict(highway=what)
                m.way(pts, bridge="yes", layer=r.choice((1, 1, 1, 2, 3)), name=f"Span {n}", **tags)
                south, north = (xx + r.uniform(-15, 15), -185), (xx + r.uniform(-15, 15), 185)
                for a, b, w in ((south, pts[0], "South"), (pts[-1], north, "North")):
                    if r.random() < 0.9:
                        m.way([a, b], name=f"{w} {n}", **tags)
                if r.random() < 0.35 and not side and what != "rail":          # a crossing at its end, or just after
                    y = base + half + r.choice((0, 0, 5, 12))
                    if y > base + half:
                        m.ways.pop() if m.ways[-1][1].get("name") == f"North {n}" else None
                        m.way([pts[-1], (xx, y), north], name=f"North {n}", **tags)
                    m.street([(xx - 24, y - r.uniform(-9, 9)), (xx, y), (xx + 24, y + r.uniform(-9, 9))], "residential", name=f"Cross {n}")
                m.streets += [(np.array([south, pts[0], pts[-1], north]), 6.0)]
        m.streets += [(np.array(way), wide / 2 + 6)]
        # streets of their own, houses along them, fences and paths anywhere
        if r.random() < 0.6:
            a, y = r.uniform(-140, 60), r.choice((-1, 1)) * r.uniform(105, 160)
            L = r.uniform(20, 70)
            m.street([(-190, y), (a, y)], "tertiary", name="Down")
            m.street([(a, y), (a + L, y)], "tertiary", name="Tunnel", tunnel="yes", layer=-1)
            m.street([(a + L, y), (190, y)], "tertiary", name="Out")
        for k in range(r.choice((1, 1, 2))):
            y = r.choice((-1, 1)) * r.uniform(108, 165)
            q = [(-190, y), (r.uniform(-50, 50), y + r.uniform(-25, 25)), (190, y + r.uniform(-25, 25))]
            m.street(q, r.choice(STREETS[3:]), name=f"Row {k}")
            m.houses(q, every=r.choice((15, 19, 25)), back=r.choice((9, 13, 18)))
        for k in range(r.choice((0, 1, 2))):
            m.put(m.box(r.uniform(-170, 170), r.uniform(-170, 170), 11, 8, r.uniform(0, 3)), building="house")
        for k in range(r.choice((4, 8, 12))):
            x, y, a, L = r.uniform(-180, 180), r.uniform(-180, 180), r.uniform(0, 6.3), r.uniform(1, 90)
            q = [(x, y), (x + L * math.cos(a), y + L * math.sin(a))]
            q += [(q[1][0] - L / 2 * math.sin(a), q[1][1] + L / 2 * math.cos(a))] if r.random() < 0.5 else []
            m.way(q, **r.choice(FENCES))
            if r.random() < 0.4:
                m.way([(x + r.uniform(-30, 30), y - 40), (x + r.uniform(-30, 30), y + 40)], highway="footway")
        if r.random() < 0.4:
            m.area(made.ring(r.uniform(-150, 150), r.uniform(-150, 150), r.uniform(10, 40), 14, 0.7, 0.2, r), natural="water")
    return draw, ground


# ---------------------------------------------------------------------------------------------------------- worst cases

def span(m, x=0.0, a=-30.0, b=30.0, name="Span", far=185.0, **tags):
    """A street with a bridge from (x, a) to (x, b)."""
    m.street([(x, -far), (x, a)], "tertiary", name=name + " south")
    m.street([(x, a), (x, b)], "tertiary", name=name, bridge="yes", **{"layer": 1, **tags})
    m.street([(x, b), (x, far)], "tertiary", name=name + " north")


def under(m, y=0.0, what="secondary"):
    m.street([(-185, y), (185, y)], what, name="Under")


def row(m, y, n=8, back=13.0, x0=-70.0, w=9.0, every=17.0, side=1):
    """A street with ``n`` houses along it."""
    m.street([(-185, y), (185, y)], "residential", name=f"Row {y:.0f}")
    for k in range(n):
        m.area(m.box(x0 + every * k, y + side * back, w, 8), building="house")


def ends_on_a_slanted_crossing(m):
    under(m, 0, "residential")
    m.street([(0, -185), (0, -70)], "tertiary", name="South")
    m.street([(0, -70), (0, 70)], "tertiary", name="Span", bridge="yes", layer=1)
    m.street([(-108.8, 19.3), (0, 70), (108.8, 120.7)], "tertiary", name="Slant")


def ends_on_a_crossing(m):
    under(m, 0, "residential")
    m.street([(0, -185), (0, -45)], "tertiary", name="South")
    m.street([(0, -45), (0, 45)], "tertiary", name="Span", bridge="yes", layer=1)
    m.street([(-120, 45), (0, 45), (120, 45)], "tertiary", name="Top")


def crossing_right_after(m):
    under(m)
    span(m)
    m.street([(-100, 36), (100, 36)], "residential", name="No node")


def over_a_bridge(m):
    m.way([(-185, 0), (185, 0)], railway="rail")
    span(m, 0, -40, 40, "Low")
    m.street([(-185, 4), (-60, 4)], "tertiary", name="High west")
    m.street([(-60, 4), (60, 4)], "tertiary", name="High", bridge="yes", layer=2)
    m.street([(60, 4), (185, 4)], "tertiary", name="High east")


def four_side_by_side(m):
    under(m)
    for k in range(4):
        span(m, -18 + 11.0 * k, name=f"Span {k}")


def footbridges_beside_a_bridge(m):
    under(m)
    span(m)
    for x in (-6.0, 6.5):
        m.way([(x, -90), (x, -30)], highway="footway")
        m.way([(x, -30), (x, 30)], highway="footway", bridge="yes", layer=1, name=f"Walk {x:.0f}")
        m.way([(x, 30), (x, 90)], highway="footway")


def bridge_over_a_house(m):
    under(m)
    span(m)
    m.area(m.box(0, 20, 9, 8), building="house")


def bridge_with_a_bend(m):
    under(m)
    m.street([(-20, -185), (-20, -40)], "tertiary", name="South")
    m.street([(-20, -40), (-20, 0), (20, 0.5), (20, 40)], "tertiary", name="Span", bridge="yes", layer=1)
    m.street([(20, 40), (20, 185)], "tertiary", name="North")


def two_named_as_one(m):
    m.area([(-185, -70), (185, -70), (185, 70), (-185, 70)], natural="water")
    m.street([(0, -185), (0, -80)], "tertiary", name="South")
    m.street([(0, -80), (0, 0)], "tertiary", name="First half", bridge="yes", layer=1)
    m.street([(0, 0), (0, 80)], "tertiary", name="Second half", bridge="yes", layer=1)
    m.street([(0, 80), (0, 185)], "tertiary", name="North")


def quay_under_a_footbridge(m):
    m.area([(-185, -12), (185, -12), (185, 12), (-185, 12)], natural="water", water="canal")
    m.way([(-180, 12), (180, 12)], man_made="quay")
    for y0, y1, t in ((-90, -24, {}), (-24, 24, dict(bridge="yes", layer=1, name="Walk")), (24, 90, {})):
        m.way([(0, y0), (0, y1)], highway="footway", **t)


def quay_and_low_land(m):
    m.area([(-100, -10), (100, -10), (100, 10), (-100, 10)], natural="water", name="Basin")
    m.way([(-98, 10), (98, 10)], man_made="quay")


def canal_with_a_low_bank(m):
    m.area([(-150, -8), (150, -8), (150, 14), (-150, 14)], natural="water", water="canal", name="Canal")
    m.way([(-148, 14), (148, 14)], man_made="quay")
    m.street([(-185, -60), (185, -60)], "residential", name="Low street")
    m.way([(-140, -10.6), (140, -10.6)], barrier="hedge")


def canal_with_a_street_beside_it(m):
    m.area([(-150, -9), (150, -9), (150, 10), (-150, 10)], natural="water", water="canal", name="Canal")
    m.way([(-148, 10), (148, 10)], man_made="quay")
    m.street([(-185, -15), (185, -15)], "residential", name="Bank street")
    m.way([(-140, -10.5), (140, -10.5)], barrier="hedge")


def low_bank(x, y):
    return 10.0 - 4.0 * np.clip((-y - 11.5) / 1.5, 0, 1) * (y > -120)


def quay_past_a_bridge(m):
    """A footbridge that starts on the quay: the wall and its berth go through it."""
    m.area([(-150, 0), (150, 0), (150, 24), (-150, 24)], natural="water", water="canal", name="Canal")
    m.way([(-140, 0), (140, 0)], man_made="quay")
    m.way([(0, -90), (0, -20)], highway="footway")
    m.way([(0, -20), (0, 44)], highway="footway", bridge="yes", layer=1, name="Walk")
    m.way([(0, 44), (0, 90)], highway="footway")


def quay_with_a_siding(m):
    m.area([(-100, 0), (100, 0), (100, 60), (-100, 60)], natural="water", name="Dock")
    m.way([(-100, 0), (100, 0)], man_made="quay")
    m.way([(0, -100), (0, 3)], railway="rail")


def low_land(x, y):
    return 10.0 - 2.0 * np.clip((-y - 14) / 6.0, 0, 1)


def quay_of_two_points(m):
    m.area([(-60, 0), (60, 0), (60, 60), (-60, 60)], natural="water")
    m.way([(-20, 0), (-8, 0)], man_made="quay")
    m.way([(20, 0), (21, 0)], man_made="quay")
    m.way([(30, -20), (31, -60)], man_made="quay")                 # (on dry land)
    row(m, -25, 4, back=17, x0=-40)


def quay_with_rails_and_a_street(m):
    m.area([(-100, 0), (100, 0), (100, 60), (-100, 60)], natural="water")
    m.area([(-185, -60), (185, -60), (185, 0), (-185, 0)], landuse="port")
    m.area([(-60, -1), (-30, -1), (-30, 40), (-60, 40)], man_made="pier")
    m.way([(-100, 0), (100, 0)], man_made="quay")
    m.way([(-45, -100), (-45, 30)], railway="rail")
    m.street([(30, -100), (30, 5)], "service", name="Slip", width="4")
    m.area(m.box(70, 0, 14, 10), building="yes")


def ring_fence(m):
    under(m, 0, "residential")
    for k, (what, r) in enumerate((("fence", 40), ("wall", 45), ("hedge", 50))):
        m.way(made.ring(-60 + 60 * k, 0, r, 20) + made.ring(-60 + 60 * k, 0, r, 20)[:1], barrier=what)
    m.way([(-60, 60), (-60, -60)], highway="footway")


def fence_across_a_slanted_street(m):
    m.street([(-75, -130), (75, 130)], "residential", name="Slant")
    m.way([(-8, 0), (8, 0)], barrier="fence", fence_type="chain_link")
    m.way([(-60, -96), (-60, -112)], barrier="wall")


def thick_wall_beside_a_house(m):
    under(m, 0, "residential")
    m.area(m.box(0, 40, 14, 10), building="industrial")
    m.way([(-20, 18), (0, 38)], barrier="city_wall")


def hedge_over_a_street_into_a_house(m):
    under(m, 0, "residential")
    m.area(m.box(100, 10.58, 10, 10), building="industrial")
    m.way([(100, -15), (100, 20)], barrier="hedge")


def fences_of_no_length(m):
    under(m, 0, "residential")
    m.way([(20, 20), (21, 20)], barrier="hedge")
    m.way([(30, 20), (30.2, 20)], barrier="wall")
    m.way([(40, 20), (40, 20)], barrier="fence")
    m.way([(-60, 20), (-20, 60), (-20, 20), (-60, 60)], barrier="fence")          # (it crosses itself)
    m.way([(-120, 20), (-80, 60), (-80, 20), (-120, 60), (-120, 20)], barrier="hedge")
    m.way([(60, 20), (90, 20), (60, 20)], barrier="wall")                          # (there and back)
    m.way([(60, 40), (90, 40)], barrier="hedge", height="1e9")


def fence_through_gardens(m):
    row(m, 0)
    m.way([(-80, 20.5), (70, 20.5)], barrier="fence", fence_type="chain_link")
    m.way([(-20, 14), (-23, 60)], barrier="hedge")


def backs(m):
    """Two rows of houses back to back."""
    row(m, -25, 8, x0=-70)
    row(m, 30, 8, x0=-64, side=-1)


def houses_that_touch(m):
    row(m, 0, 10, w=17.0)
    row(m, 60, 10, w=8.0, every=9.5)
    row(m, -60, 6, back=8.5, side=-1)


def houses_at_the_edge(m):
    m.street([(-185, 170), (185, 170)], "residential", name="Edge")
    for k in range(9):
        m.area(m.box(-186 + 46.5 * k, 183, 9, 8), building="house")
    m.area(sq(100, 60, 30), natural="water")
    m.street([(-20, 60), (66, 60)], "residential", name="Pond lane")
    m.area(m.box(100, 60, 9, 9), building="house")
    m.area(m.box(66, 74, 9, 9), building="house")


def tunnel_under_a_street(m):
    m.street([(-185, 0), (-60, 0)], "tertiary", name="West")
    m.street([(-60, 0), (60, 0)], "tertiary", name="Tunnel", tunnel="yes", layer=-1)
    m.street([(60, 0), (185, 0)], "tertiary", name="East")
    m.street([(-54, -120), (-54, 120)], "residential", name="On top")


def tunnel_with_one_mouth(m):
    m.street([(-185, 0), (-30, 0)], "tertiary", name="West")
    m.street([(-30, 0), (30, 0)], "tertiary", name="Tunnel", tunnel="yes", layer=-1)
    m.street([(30, 0), (185, 0)], "tertiary", name="East")
    m.street([(60, -100), (60, 100)], "residential", name="Side")


def tunnel_under_a_house(m):
    m.street([(-185, 0), (-30, 0)], "tertiary", name="West")
    m.street([(-30, 0), (30, 0)], "tertiary", name="Tunnel", tunnel="yes", layer=-1)
    m.street([(30, 0), (185, 0)], "tertiary", name="East")
    m.area(m.box(-25, 0, 9, 9), building="house")
    m.way([(-50, -30), (-50, 30)], barrier="fence")
    m.way([(-28, -30), (-28, 30)], barrier="hedge")


def many_left_open(m):
    under(m)
    for k in range(5):
        x = -140 + 60 * k
        m.street([(x, -9), (x, 9)], "residential", name=f"Hump {k}", bridge="yes", layer=1)
        m.street([(x, 9), (x, 30)], "residential", name=f"To {k}")


def jetties(m):
    m.area([(-150, 0), (150, 0), (150, 90), (-150, 90)], natural="water")
    m.way([(0, -5), (0, 40)], man_made="pier")
    m.way([(-20, 20), (20, 20)], man_made="pier")
    m.way([(60, -5), (60, 40), (90, 40), (90, -5)], man_made="pier")
    m.way([(-60, 30), (-60, 60)], man_made="pier")
    m.area([(-100, -1), (-80, -1), (-80, 30), (-100, 30)], man_made="pier")
    row(m, -30, 6)
    m.way([(-150, -2), (150, -2)], barrier="wall")


def ridge(x, y):
    return 14.0 * np.clip((62.0 - np.abs(x)) / 6.0, 0.0, 1.0)


def sq(x, y, r):
    return N.sq(x, y, r)


CASES = {f.__name__: (f, None) for f in (
    ends_on_a_slanted_crossing, ends_on_a_crossing, crossing_right_after, over_a_bridge, four_side_by_side,
    footbridges_beside_a_bridge, bridge_over_a_house, bridge_with_a_bend, two_named_as_one, quay_under_a_footbridge,
    quay_of_two_points, quay_with_rails_and_a_street, ring_fence, fence_across_a_slanted_street, fences_of_no_length, hedge_over_a_street_into_a_house, thick_wall_beside_a_house,
    fence_through_gardens, backs, houses_that_touch, houses_at_the_edge, tunnel_with_one_mouth, tunnel_under_a_house,
    many_left_open, jetties, canal_with_a_street_beside_it, quay_past_a_bridge, quay_with_a_siding)}
CASES["quay_and_low_land"] = quay_and_low_land, low_land
CASES["canal_with_a_low_bank"] = canal_with_a_low_bank, low_bank
CASES["tunnel_under_a_street"] = tunnel_under_a_street, ridge


_done: dict = {}


def work(draw, ground=None, gardens=True):
    return PF.work_out(lambda: N.make(draw, ground), gardens=gardens)


def by_chance(seed):
    """(draw, the place), made once."""
    if seed not in _done:
        draw, ground = chance(seed)
        _done[seed] = draw, work(draw, ground)
    return _done[seed]


# ----------------------------------------------------------------------------------------------------------- the tests

SEEDS = (0, 4, 6, 7, 10, 11, 12, 14, 15, 20, 21, 22, 23, 25, 28, 32, 38, 39, 40, 56)


def none(bad: list) -> None:
    if bad:
        pytest.fail(f"{len(bad)} faults: " + "; ".join(bad[:12]), pytrace=False)


@pytest.mark.parametrize("name", N.MAPS)
def test_the_ten_nasty_maps(name):
    draw, ground = N.MAPS[name]
    none(wrong(work(draw, ground), draw))


@pytest.mark.parametrize("seed", SEEDS)
def test_maps_by_chance(seed):
    draw, got = by_chance(seed)
    none(wrong(got, draw))


@pytest.mark.parametrize("name", CASES)
def test_worst_cases(name):
    draw, ground = CASES[name]
    none(wrong(work(draw, ground), draw))


@pytest.mark.parametrize("name", ("tunnel_with_one_mouth", "tunnel_under_a_house"))
def test_a_tunnel_end_without_a_mouth_is_named(name):
    draw, ground = CASES[name]
    none(named(work(draw, ground), draw, strict=True))


@pytest.mark.parametrize("seed", (11, 14))
def test_the_same_map_gives_the_same_pieces(seed):
    draw, ground = chance(seed)
    a, b = by_chance(seed)[1], work(draw, ground)
    assert [s.to_data() for s in a.place.terrain.stamps] == [s.to_data() for s in b.place.terrain.stamps]
    assert np.array_equal(a.place.terrain.h, b.place.terrain.h) and a.notes == b.notes
    assert all(np.array_equal(a.pieces[k].co, b.pieces[k].co) for k in a.pieces) and a.pieces.keys() == b.pieces.keys()


def test_no_gardens_when_they_are_off():
    draw, ground = chance(14)
    got = work(draw, ground, gardens=False)
    assert not got.extras.gardens and not any(isinstance(s, X.Garden) for s in got.place.terrain.stamps)
    none(wrong(got, draw))
