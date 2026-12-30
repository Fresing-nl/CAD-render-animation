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
USES = {"farmland": "field", "meadow": "meadow", "pasture": "meadow", "orchard": "orchard",
        "vineyard": "vineyard", "forest": "wood", "wood": "wood", "heath": "heath", "wetland": "wetland"}
FARMS = {"field", "meadow", "orchard", "vineyard"}


def fence_settings(piece):
    """Arguments for an area_pieces.Fence after a move, rotation or resize."""
    c, s = math.cos(piece["turn"]), math.sin(piece["turn"])
    x, y = piece["place"]
    length, _, height = piece["size"]
    return dict(id=piece["id"], height=height,
                points=[(x + c*d, y + s*d) for d in (-length/2, length/2)],
                gates=[(length * fraction, width, style, opened)
                       for fraction, width, style, opened in piece["gates"]])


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
        self.bank = None
        if self.wet.any():
            d = P.distance_in(~self.wet, g.step, 6)
            self.bank = (d > g.step * 0.75) & (d <= 4) & ~busy
            self.owner[self.bank] = -1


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
        self.ring = ring if P.area(ring) > 0 else ring[::-1]
        self.index = i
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


    def rows(self):
        between, along = RULES["rows"][self.use]
        vine = self.use == "vineyard"
        species = "olive" if "olive" in self.tags.get("trees", "") else "cherry"
        n = int(self.width / 2 / between)
        step = 0.5 if vine else along
        u = np.arange(-int(self.length / 2 / step), int(self.length / 2 / step) + 1) * step
        for k in range(-n, n+1):
            v = k * between
            clear = self.at(u, v)
            if vine:
                for j, (a, b) in enumerate(_runs(clear > 2.5)):
                    if b-a > 6:
                        self.add("vine_row", f"{k}/{j}", "scatter", (u[a]+u[b-1])/2, v,
                                 (u[b-1]-u[a], 1, 1.2), "Low shrubs stand in for vines",
                                 plant="bramble", spacing=along)
            else:
                for j in np.flatnonzero(clear > 3.5):
                    self.add("fruit_tree", f"{k}/{j-len(u)//2}", "plant", u[j], v,
                             (4, 4, self.rng.uniform(4.5, 5.8)), "Orchard row", plant=species,
                             variant=self.rng.randrange(4))

    def wood(self):
        rules = RULES["wood"]
        needle = self.tags.get("leaf_type") == "needleleaved" or self.tags.get("wood") == "coniferous"
        # Let both edges of the ride wander together, keeping a clear passage.
        centre = self.width * self.rng.uniform(-0.15, 0.15)
        ride = self.free & (self.width >= 24) & (abs(self.v - centre - 1.6*np.sin(self.u/18)) <= rules["ride"]/2)
        d = self.clear
        if ride.any():
            d = np.minimum(d, P.distance_in(~ride, self.g.step, 10))
        inner = d > rules["edge"]
        felled = np.zeros_like(inner)
        if inner.any() and self.free.sum()*self.g.step**2 >= rules["fell_above"]:
            candidates = np.flatnonzero(d == d.max())
            k = self.rng.choice(candidates)
            a, b = self.u.flat[k], self.v.flat[k]
            radius = min(28, self.width * 0.17)
            felled = inner & (((self.u-a)/1.4)**2 + (self.v-b)**2 < radius**2 * (1 + 0.18*np.sin(self.u)))
        self.patch("wood", "scatter", inner & ~felled, "Trees away from the edge",
                   plant="douglas_fir" if needle else "beech", spacing=6)
        self.patch("ride", "paint", ride, "Forestry access", shares={"grass": 0.55, "mud": 0.45})
        self.patch("felled", "paint", felled, "Cleared ground", shares={"grass": 0.3, "mud": 0.7})
        self.patch("edge_shrubs", "scatter", (d > rules["fringe"]) & ~inner,
                   "Low cover under the first trees", plant="hazel", spacing=2.4)
        self.patch("edge_grass", "scatter", (d > 0) & (d <= rules["fringe"]),
                   "Grass along the wood and ride", plant="meadow", spacing=0.45)

    def edges(self, ground):
        """Walk an inset outline. Split at roads and water. Look across the
        original edge for another farm, even across a narrow unmapped verge."""
        meadow = self.use == "meadow"
        inset = max(1.5 if meadow else 2.5, 1.5*self.g.step)
        if len(self.ring) > 2000:
            return
        ring = P.inset(self.ring, inset)
        if ring is None:
            return
        candidates = []
        for e, (a, b) in enumerate(zip(ring, np.roll(ring, -1, 0))):
            for segment, _ in P.clip_line(np.array([a, b]), self.g.rect):
                start, end = segment[0], segment[-1]
                length = math.dist(start, end)
                if length < 2:
                    continue
                dx, dy = (end - start)/length
                angle = math.atan2(dy, dx)
                along = np.linspace(0, length, math.ceil(length*2)+1)
                x, y = start[0]+dx*along, start[1]+dy*along
                ok = ground.owner[self.g.cell(x, y)] == self.index
                if not meadow:
                    neighbour = np.zeros(len(x), int)
                    for reach in (inset+1.5, inset+4, inset+8, inset+11):
                        other = ground.owner[self.g.cell(x+dy*reach, y-dx*reach)]
                        neighbour = np.where(neighbour == 0, other, neighbour)
                    # Only one side builds the boundary.
                    for k in np.unique(neighbour):
                        if k <= self.index or k not in ground.plots or ground.plots[k][1] not in FARMS:
                            ok[neighbour == k] = False
                for j, (lo, hi) in enumerate(_runs(ok)):
                    span = along[hi-1]-along[lo]
                    if span < (1 if meadow else 12):
                        continue
                    mid = (along[hi-1]+along[lo])/2
                    xx, yy = start[0]+dx*mid, start[1]+dy*mid
                    u, v = xx*self.cos+yy*self.sin-self.u0, yy*self.cos-xx*self.sin-self.v0
                    slot = f"{e}/{j}"
                    if meadow:
                        f = self.add("fence", slot, "fence", u, v, (span, 0.1, 1.15),
                                     "Meadow boundary", turn=angle, gates=[])
                        if span >= 6:
                            candidates.append(f)
                    else:
                        role = self.rng.choice(RULES["boundary"])
                        if role == "ditch":
                            self.add(role, slot, "ditch", u, v, (span, 2, 0.45),
                                     "Drain between fields", turn=angle)
                        else:
                            hedge = role == "hedge"
                            self.add(role, slot, "scatter", u, v, (span, 1.4, 1.8 if hedge else 8),
                                     "Shelter between fields", turn=angle, plant="hazel" if hedge else "pollard_willow",
                                     spacing=1.2 if hedge else 9)
        if candidates:
            gate = max(candidates, key=lambda p: p["size"][0])
            gate["gates"] = [[0.5, 3.6, "swing", 0]]
            x, y = gate["place"]
            dx, dy = math.cos(gate["turn"]), math.sin(gate["turn"])
            a, b = self.x[None, :] - x, self.y[:, None] - y
            along, left = a*dx+b*dy, b*dx-a*dy
            way = (left >= -1) & (left < 12) & (abs(along - 0.01*left**2) < 1.4)
            self.patch("worn_way", "paint", way & self.free, "Worn approach inside the gate",
                       shares={"mud": 0.8, "grass": 0.2})


def plan(pl, m, *, country="", month=6, seed=1, edits=None):
    """Return JSON-ready records. edits maps stable ids to changed fields or None for deletion."""
    if month not in range(1, 13):
        raise ValueError("Choose a month from 1 to 12")
    if pl.lat < 0:
        month = (month + 5) % 12 + 1
    from importlib.util import find_spec
    if find_spec(__package__ + ".place_region"):
        from . import place_region
        country = place_region.for_country(country)["profile"]
    ground = _Ground(pl, m)
    out = []
    for i, (_, use, _, _, r, c) in ground.plots.items():
        if not (ground.owner[r, c] == i).any():
            continue
        p = _Plot(ground, i, seed)
        if use == "field":
            p.field(country.upper(), month)
        elif use == "meadow":
            p.patch("meadow", "paint", p.free, "Mapped pasture", source="sure", shares={"grass": 1.0})
        elif use in ("orchard", "vineyard"):
            p.rows()
        elif use == "wood":
            p.wood()
        elif use == "heath":
            p.patch("heath", "scatter", p.free, "Heath cover", plant="heather", spacing=0.9)
        elif use == "wetland":
            p.patch("wetland", "scatter", p.free, "Wet ground", plant="reed", spacing=0.6)
        if use in FARMS:
            p.edges(ground)
        out.extend(p.pieces)
    if ground.bank is not None and ground.bank.any():
        g = ground.g
        x0, y0, x1, y1 = g.rect
        x, y = (x0+x1)/2, (y0+y1)/2
        out.append(dict(id="land/banks/reed", role="reed", kind="scatter", place=[x, y], turn=0,
                        size=[x1-x0, y1-y0, 0], frame=[x, y, 0, x1-x0, y1-y0],
                        runs=_patch(ground.bank, 0, 0), plant="reed", spacing=0.6,
                        source="guess", why="Reeds on the dry side of the water"))
    if edits:
        out = [p | edits.get(p["id"], {}) for p in out if edits.get(p["id"], {}) is not None]
    return out
