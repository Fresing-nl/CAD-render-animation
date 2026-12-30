"""Land between the streets (1020c). MapData and the Place made from it -> ordinary pieces.

No Blender, new shapes or saved state. See tasks/1020/LAND-API.md for the local frames
and how to keep a user's changes. The terrain grid decides ownership, even in a hole
or where two parcels overlap. Never cut the input terrain or change its plants here.
"""
from __future__ import annotations

import json
import math
import random
import zlib
from pathlib import Path

import numpy as np

from . import geo, real_place, real_roads, real_shapes as P, real_water

RULES = json.loads(Path(__file__).with_name("place_land_rules.json").read_text(encoding="utf-8"))
USES = {"farmland": "field"}


def _runs(a):
    """Pairs of indices enclosing each run of true points. Stop is exclusive."""
    return np.flatnonzero(np.diff(a, prepend=False, append=False)).reshape(-1, 2)


def _patch(a, r0, c0):
    d = np.diff(a.astype(np.int8), axis=1, prepend=np.int8(0), append=np.int8(0))
    r, i = np.nonzero(d == 1)
    j = np.nonzero(d == -1)[1]
    return np.column_stack((r + r0, i + c0, j + c0)).tolist()


def mask(t, piece):
    """The terrain points of a patch at its current position and turn."""
    out = np.zeros(t.shape, bool)
    x, y, angle, length, width = piece["frame"]
    scale = np.array(piece["size"][:2]) / [length, width]
    if [x, y] == piece["place"] and angle == piece["turn"] and np.all(scale == 1):
        for r, i, j in piece["runs"]:
            out[r, i:j] = True
        return out
    # Inverse sampling leaves no gaps when a patch is enlarged.
    old = out.copy()
    for r, i, j in piece["runs"]:
        old[r, i:j] = True
    X, Y = t.grid(t.whole())
    a, b = X - piece["place"][0], Y - piece["place"][1]
    c, s = math.cos(piece["turn"]), math.sin(piece["turn"])
    u, v = (a*c + b*s) / scale[0], (b*c - a*s) / scale[1]
    c, s = math.cos(angle), math.sin(angle)
    X, Y = x + c*u - s*v, y + s*u + c*v
    g = P.Grid.of(t)
    left, bottom, right, top = g.rect
    return old[g.cell(X, Y)] & (X >= left) & (X <= right) & (Y >= bottom) & (Y <= top)


def _outlines(th, arrays, rect):
    """Close clipped map ways at the terrain boundary as the maker does."""
    rings = arrays[:len(th.rings)]
    parts = []
    for line in arrays[len(th.rings):]:
        for q, _ in P.clip_line(line, rect):
            if len(q) < 2:
                continue
            x0, y0, x1, y1 = rect
            if all(min(x-x0, x1-x, y-y0, y1-y) <= 1e-6 for x, y in (q[0], q[-1])):
                parts.append(q)
            elif len(q) >= 3:
                rings.append(q)
    return rings + P.close_on_border(parts, rect)


class _Ground:
    def __init__(self, pl, m):
        self.t = t = pl.terrain
        self.g = g = P.Grid.of(t)
        self.owner = np.zeros(g.shape, np.int32)
        self.wet = np.zeros(g.shape, bool)
        if pl.sea_points is not None:
            self.wet |= pl.sea_points
        if pl.sea is not None:
            self.wet |= t.h < pl.sea
        busy = np.zeros(g.shape, bool)
        lines, land = {}, []
        xy = real_place._xy_all(m, geo.Local(pl.lat, pl.lon))
        for th in m.things:
            a = xy[id(th)]
            if not a or not real_place._meets(a, g.rect, 12):
                continue
            if th.is_area:
                rings = _outlines(th, a, g.rect)
                if th.kind == "land" and rings:
                    land.append((-sum(abs(P.area(r)) for r in rings), th.id, th, rings))
                elif th.kind in ("water", "building", "tank", "quay"):
                    r, c, k = P.fill(g, rings)
                    target = self.wet if th.kind == "water" else busy
                    target[r, c] |= k
                continue
            p = a[0]
            if th.kind == "road":
                half = real_roads.way_of(th, p, th.nodes, True).width / 2
            elif th.kind == "river":
                half = real_water._width(th, real_water.row_of(th.what), None)[0] / 2
            elif th.kind in ("fence", "rail", "quay", "tree", "trees"):
                half = 0.6 if th.kind == "fence" else 3.0
            else:
                continue
            if len(p) == 1:
                p = np.repeat(p, 2, axis=0)
            lines.setdefault((th.kind == "river", math.ceil(2 * half) / 2), []).append(p)
        for (wet, half), paths in lines.items():
            target = self.wet if wet else busy
            target |= np.isfinite(P.near(g, *P.segments_of(paths, False), half + 0.71 * g.step))
        # Made roads can curve away from their map line. Also honour yards, crossings
        # and anything put down by the maker between reading the map and this call.
        for st in t.stamps:
            win = t.window(*st.bounds(), pad=1)
            X, Y = t.grid(win)
            if X.size:
                k = st.keep(X, Y)
                if k is not None:
                    busy[win] |= k < 0.5
        self.plots = {}
        for i, (_, key, th, rings) in enumerate(sorted(land, key=lambda a: a[:2]), 1):
            r, c, k = P.fill(g, rings)
            if not k.any():
                continue
            self.owner[r, c][k] = i
            if th.what in USES:
                self.plots[i] = (key, USES[th.what], th.tags, max(rings, key=lambda q: abs(P.area(q))), r, c)
        self.owner[busy | self.wet] = -1


def _angle(ring, tags):
    try:
        bearing = float(tags.get("direction", ""))
        if 0 <= bearing <= 360:
            return math.radians((90 - bearing) % 180)
    except ValueError:
        pass
    c, s, u0, v0, u1, v1 = P.box_of(ring)
    return round(math.atan2(s, c) + (math.pi / 2 if v1 - v0 > u1 - u0 else 0), 5)


class _Plot:
    """One local frame. u follows the long side, v goes to its left."""
    def __init__(self, ground, i, seed):
        key, self.use, self.tags, ring, self.r, self.c = ground.plots[i]
        self.g = ground.g
        self.key = "land/" + key
        self.rng = random.Random(zlib.crc32(f"{seed}/{key}".encode()))
        self.pieces = []
        self.free = ground.owner[self.r, self.c] == i
        self.turn = _angle(ring, self.tags)
        self.cos, self.sin = math.cos(self.turn), math.sin(self.turn)
        self.x, self.y = self.g.xy(self.r, self.c)
        x, y = self.x[None, :], self.y[:, None]
        u, v = x*self.cos + y*self.sin, y*self.cos - x*self.sin
        a, b = u[self.free], v[self.free]
        self.length = float(np.ptp(a) + self.g.step)
        self.width = float(np.ptp(b) + self.g.step)
        self.u0, self.v0 = float(a.min() + a.max()) / 2, float(b.min() + b.max()) / 2
        self.u, self.v = u - self.u0, v - self.v0
        self.clear = P.distance_in(np.pad(self.free, 1), self.g.step, 12)[1:-1, 1:-1]

    def xy(self, u, v):
        u, v = self.u0 + u, self.v0 + v
        return u*self.cos - v*self.sin, u*self.sin + v*self.cos

    def add(self, role, slot, kind, u, v, size, why, *, turn=None, source="guess", **settings):
        x, y = self.xy(u, v)
        p = dict(id=f"{self.key}/{role}/{slot}", role=role, kind=kind, place=[float(x), float(y)],
                 turn=self.turn if turn is None else float(turn), size=list(map(float, size)), why=why,
                 source=source, **settings)
        self.pieces.append(p)
        return p

    def patch(self, role, kind, where, why, **kw):
        if where.any():
            p = self.add(role, 0, kind, 0, 0, (self.length, self.width, 0), why, **kw)
            p.update(frame=[*p["place"], p["turn"], *p["size"][:2]],
                     runs=_patch(where, self.r.start, self.c.start))

    def at(self, u, v):
        """Clearance at samples in the local frame, zero outside the parcel."""
        x, y = self.xy(u, v)
        i = np.rint((x - self.x[0]) / self.g.step).astype(int)
        j = np.rint((y - self.y[0]) / self.g.step).astype(int)
        ok = (i >= 0) & (i < len(self.x)) & (j >= 0) & (j < len(self.y))
        return np.where(ok, self.clear[j.clip(0, len(self.y)-1), i.clip(0, len(self.x)-1)], 0)

    def field(self, country, month):
        row = RULES["field"]
        crops = RULES["crops"].get(country, RULES["crops"]["default"])
        tagged = self.tags.get("crop") or self.tags.get("produce")
        crop = tagged or self.rng.choice(crops)
        months = RULES["sow_harvest"]
        start, end = months.get(crop, months["default"])
        age = (month - start) % 12
        if age >= (end - start) % 12:
            stage, shares = "harvested", {"mud": 0.85, "grass": 0.15}
        elif age < 2:
            stage, shares = "sown", {"mud": 0.65, "grass": 0.35}
        else:
            stage, shares = "growing", {"grass": 0.95, "mud": 0.05}
        self.patch("field", "paint", self.free, "Mapped farmland", source="sure", crop=crop,
                   crop_source="sure" if tagged else "guess", stage=stage, shares=shares)
        h = min(row["headland"], self.width / 5)
        self.patch("headland", "paint", self.free & (self.clear <= h), "Room for the tractor to turn",
                   shares={"mud": 0.45, "grass": 0.55})
        u = np.arange(-self.length / 2, self.length / 2, 0.5)
        n = max(0, int((self.width / 2 - h - 2) / row["passes"]))
        for k in range(-n, n+1):
            v = k * row["passes"]
            gap = row["track"] / 2
            both = np.minimum(self.at(u, v-gap), self.at(u, v+gap))
            for j, (a, b) in enumerate(_runs(both > h + 0.71 * self.g.step)):
                length = u[b-1] - u[a]
                if length >= 5:
                    for side in (-1, 1):
                        self.add("tramline", f"{k}/{j}/{side}", "paint", (u[b-1]+u[a])/2, v + side*gap,
                                 (length, row["wheel"], 0), "Wheel track", shares={"mud": 1.0})


def plan(pl, m, *, country="", month=6, seed=1, edits=None):
    """Return JSON-ready records. edits maps stable ids to changed fields or None for deletion."""
    if month not in range(1, 13):
        raise ValueError("Choose a month from 1 to 12")
    if pl.lat < 0:
        month = (month + 5) % 12 + 1
    ground = _Ground(pl, m)
    out = []
    for i, (_, use, _, _, r, c) in ground.plots.items():
        if not (ground.owner[r, c] == i).any():
            continue
        p = _Plot(ground, i, seed)
        p.field(country.upper(), month)
        out.extend(p.pieces)
    if edits:
        out = [p | edits.get(p["id"], {}) for p in out if edits.get(p["id"], {}) is not None]
    return out
