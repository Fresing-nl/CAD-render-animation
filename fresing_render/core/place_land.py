"""Land between the streets (1020c). MapData and the Place made from it -> ordinary pieces.

No Blender, new shapes or saved state. See tasks/1020/LAND-API.md for the local frames
and how to keep a user's changes. The terrain grid decides ownership, even in a hole
or where two parcels overlap. Never cut the input terrain or change its plants here.
"""
from __future__ import annotations

import copy
from importlib.util import find_spec
import json
import math
import random
import zlib
from pathlib import Path

import numpy as np

from . import geo, mapdata, place_catalogue, real_place, real_roads, real_shapes as P, real_tables, real_water, world_rules

RULES = json.loads(Path(__file__).with_name("place_land_rules.json").read_text(encoding="utf-8"))
USES = {"farmland": "field", "meadow": "meadow", "pasture": "meadow", "orchard": "orchard",
        "vineyard": "vineyard", "forest": "wood", "wood": "wood", "heath": "heath", "wetland": "wetland",
        "park": "park", "playground": "playground", "school": "schoolyard", "schoolyard": "schoolyard",
        "allotments": "allotments", "cemetery": "cemetery", "grave_yard": "cemetery", "pitch": "pitch",
        "parking": "parking"}
FARMS = {"field", "meadow", "orchard", "vineyard"}


def fence_settings(piece):
    """Arguments for an area_pieces.Fence after a move, rotation or resize."""
    c, s = math.cos(piece["turn"]), math.sin(piece["turn"])
    x, y = piece["place"][:2]
    length, _, height = piece["size"]
    return dict(id=piece["id"], height=height,
                points=[(x + c*d, y + s*d) for d in (-length/2, length/2)],
                gates=[(length * fraction, width, style, opened)
                       for fraction, width, style, opened in piece["gates"]])


def parking_settings(piece):
    """The editable car_parks.plan spec. The car park makes its own islands and bays."""
    x, y = piece["place"][:2]
    length, width, _ = piece["size"]
    return dict(id=piece["id"], x=x, y=y, z=piece["place"][2], length=length, width=width, turn=piece["turn"],
                trees=True, lamps=False, barriers=False, surface=piece["surface"], seed=piece["seed"])


def mark_settings(piece):
    """Arguments for workshop_marks.Mark in metres, relative to the terrain origin of the place."""
    x, y = piece["place"][:2]
    a, b, _ = piece["size"]
    c, s = math.cos(piece["turn"]), math.sin(piece["turn"])
    return dict(id=piece["id"], kind="line", line=0.1, closed=piece["closed"], look="marking_white",
                points=[[x+c*a*u-s*b*v, y+s*a*u+c*b*v] for u, v in piece["points"]])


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
    if [x, y] == piece["place"][:2] and angle == piece["turn"] and np.all(scale == 1):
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


def tree_count(sc, things):
    """Count what survived the final exclusions and the loose-object limit."""
    return (sum(sc.count(ly.id) for ly in sc.layers if ly.kind in ("broadleaf", "conifer")) +
            sum(th.shape[0] == "plant" and th.shape[1] != "hazel" for th in things))


def orchard_mask(t, piece):
    """The original parcel also owns the coarse growth around a mapped single."""
    return mask(t, piece | {"runs": piece["orchard"]})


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
    def __init__(self, pl, m, waters, placed):
        self.t = t = pl.terrain
        self.g = g = P.Grid.of(t)
        self.owner = np.zeros(g.shape, np.int32)
        self.wet = np.zeros(g.shape, bool)
        if pl.sea_points is not None:
            self.wet |= pl.sea_points
        if pl.sea is not None:
            self.wet |= t.h < pl.sea
        if waters is not None:
            for body in waters.bodies:
                self.wet[body.win] |= body.wet
        busy = np.zeros(g.shape, bool)
        self.rails = world_rules.rail_space(pl)
        for poly in [*self.rails.crossings, *world_rules.footprints(placed)]:
            r, c, k = P.fill(g, [poly])
            busy[r, c] |= k
        lines, land = {}, []
        for line, half in self.rails.paths:
            lines.setdefault((False, half), []).append(line)
        if pl.scatter.layer("trees") is not None:
            pts = pl.scatter.layer_points("trees")
            singles = np.column_stack((pts["x"], pts["y"]))
            if len(singles):
                busy |= np.isfinite(P.near(g, singles, singles, 3.0))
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
                way = real_roads.way_of(th, p, th.nodes, True)
                width = way.width
                if way.width_from == "guess" and th.what == "service":
                    width = real_tables.PAINTED_SERVICE.get(th.tags.get("service"), width)
                half = width / 2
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
        self.plots = {}
        uses = {}
        green = [0]
        for i, (_, key, th, rings) in enumerate(sorted(land, key=lambda a: a[:2]), 1):
            use = USES.get(th.what, th.what)
            uses[i] = use
            if use in FARMS or use in ("park", "wood", "heath", "grass", "grassland", "wetland", "scrub"):
                green.append(i)
            r, c, k = P.fill(g, rings)
            if not k.any():
                continue
            if len(rings) > 1:
                for ring in rings:
                    rr, cc, inside = P.fill(g, [ring])
                    part = self.owner[rr, cc]
                    part[inside & (part == 0)] = -1
            self.owner[r, c][k] = i
            if th.what in USES:
                self.plots[i] = (key, USES[th.what], th.tags, max(rings, key=lambda q: abs(P.area(q))), r, c)
        eligible = np.isin(self.owner, green)
        needed = eligible | np.isin(self.owner, list(self.plots))
        # Made roads can curve away from their map line. Also honour yards, crossings
        # and anything put down by the maker between reading the map and this call.
        for st in t.stamps:
            win = t.window(*st.bounds(), pad=1)
            if not needed[win].any():
                continue
            X, Y = t.grid(win)
            if X.size:
                k = st.keep(X, Y)
                if k is not None:
                    busy[win] |= k < 0.5
        self.orchards = {}
        for i, (_, use, _, _, r, c) in self.plots.items():
            if use == "orchard":
                # The coarse density was blurred by one cell, even outside the
                # field. Never clear a neighbouring parcel or an interior hole.
                a = slice(max(0, r.start-1), min(g.shape[0], r.stop+1))
                b = slice(max(0, c.start-1), min(g.shape[1], c.stop+1))
                own = self.owner[a, b]
                plot = own == i
                self.orchards[i] = _patch(plot | ((own == 0) & (P.blur(plot.astype(float), 1, 1) > 0)),
                                          a.start, b.start)
        self.owner[busy | self.wet] = -1
        self.bank = None
        if self.wet.any():
            d = P.distance_in(~self.wet, g.step, 6)
            self.bank = (d > g.step * 0.75) & (d <= 4) & ~busy & eligible
            self.owner[self.bank] = -1
        self._gaps(uses)

    def patch_blocked(self, piece, reserved):
        """A moved paint or scatter patch can have holes. Check its covered cells."""
        covered = mask(self.t, piece)
        for group, reason in ((self.rails.crossings, "level crossing"), (reserved, "reserved")):
            for poly in group:
                r, c, k = P.fill(self.g, [poly])
                if (covered[r, c] & k).any():
                    return reason
        lines = {}
        for line, half in self.rails.paths:
            lines.setdefault(half, []).append(line)
        for half, paths in lines.items():
            near = P.near(self.g, *P.segments_of(paths, False), half + .71 * self.g.step)
            if np.isfinite(near[covered]).any():
                return "rail"
        return ""

    def _gaps(self, uses):
        """Fill only modest gaps between two different parcels of similar use.
        Never extrapolate out to the edge of the requested square."""
        kinds = ("", "field", "wood", "park", "heath")
        groups = np.zeros(len(uses)+1, np.int8)
        for i, use in uses.items():
            if use in FARMS:
                groups[i] = 1
            elif use in kinds:
                groups[i] = kinds.index(use)
        if not groups.any():
            return
        guess = np.zeros(self.g.shape, np.int8)
        # Work with runs, not every pair of farms. Both ends must see an actual
        # parcel, so no guessing across a building, street or multipolygon hole.
        for own, out in ((self.owner, guess), (self.owner.T, guess.T)):
            d = np.diff((own == 0).astype(np.int8), axis=1, prepend=np.int8(0), append=np.int8(0))
            r, a = np.nonzero(d == 1)
            b = np.nonzero(d == -1)[1]
            ok = (a > 0) & (b < own.shape[1]) & ((b-a)*self.g.step >= 12) & ((b-a)*self.g.step <= 100)
            r, a, b = r[ok], a[ok], b[ok]
            left_id, right_id = own[r, a-1], own[r, b]
            ok = (left_id > 0) & (right_id > 0) & (left_id != right_id)
            ok &= (groups[left_id] > 0) & (groups[left_id] == groups[right_id])
            for row, i, j, k in zip(r[ok], a[ok], b[ok], groups[left_id[ok]]):
                out[row, i:j] = k
        index = len(uses)
        for k in np.unique(guess):
            if not k:
                continue
            labels, n = P.label(guess == k)
            rows, cols = np.nonzero(labels)
            order = np.argsort(labels[rows, cols], kind="stable")
            counts = np.bincount(labels[rows, cols], minlength=n+1)
            offset = 0
            for count in counts[1:]:
                take = order[offset:offset+count]
                offset += count
                if count*self.g.step**2 < 250:
                    continue
                r, c = rows[take], cols[take]
                top, bottom, left, right = r.min(), r.max(), c.min(), c.max()
                if min(bottom-top, right-left)*self.g.step < 10:
                    continue
                rs, cs = slice(top, bottom+1), slice(left, right+1)
                x, y = self.g.xy(rs, cs)
                ring = np.array([(x[0], y[0]), (x[-1], y[0]), (x[-1], y[-1]), (x[0], y[-1])])
                index += 1
                self.owner[r, c] = index
                self.plots[index] = (f"gap/{top}/{left}/{r[0]}/{c[0]}", kinds[k], {}, ring, rs, cs)


def _angle(ring, tags):
    try:
        bearing = float(tags.get("direction", ""))
        if 0 <= bearing <= 360:
            return math.radians((90 - bearing) % 180), "sure"
    except ValueError:
        pass
    c, s, u0, v0, u1, v1 = P.box_of(ring)
    return round(math.atan2(s, c) + (math.pi / 2 if v1 - v0 > u1 - u0 else 0), 5), "guess"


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
        self.turn, self.direction_source = _angle(ring, self.tags)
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
            green = RULES["green_share"].get(crop, 0.9)
            stage, shares = "growing", {"grass": green, "mud": round(1-green, 2)}
        self.patch("field", "paint", self.free, "Mapped farmland", source="sure", crop=crop,
                   crop_source="sure" if tagged else "guess", stage=stage, stage_source="guess",
                   direction_source=self.direction_source, shares=shares, replace_scatter=True)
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
        outline = P.tidy(self.ring, min(0.35, inset/4))
        if len(outline) < 3:
            return
        ring = P.inset(outline, inset)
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

    def trees(self, role, species, gap, height, avoid, *, ordered=False):
        radius = min(gap/3, height/3)
        for k in range(-int(self.width/2/gap), int(self.width/2/gap)+1):
            for j in range(-int(self.length/2/gap), int(self.length/2/gap)+1):
                u, v = j*gap, k*gap
                if not ordered:
                    u += self.rng.uniform(-0.3, 0.3)*gap
                    v += self.rng.uniform(-0.3, 0.3)*gap
                if avoid(u, v) or self.at(u, v) < radius + 1:
                    continue
                self.add(role, f"{j}/{k}", "plant", u, v, (2*radius, 2*radius, self.rng.uniform(0.9, 1.15)*height),
                         "Trees for shade", plant=species, variant=self.rng.randrange(4),
                         turn=self.rng.uniform(0, 2*math.pi))

    def park(self):
        def distance(u, v):
            return min(abs(u + 0.16*v), abs(v - bend*math.sin(u/24)))
        bend = min(self.width/5, 6)
        paths = (abs(self.u + 0.16*self.v) <= 1.2) | (abs(self.v - bend*np.sin(self.u/24)) <= 1.4)
        self.patch("path", "paint", paths & self.free, "Crossing park walks", shares={"gravel": 1.0})
        self.trees("park_tree", "old_oak", 21, 15, lambda u, v: distance(u, v) < 4)

    def plots(self):
        cemetery = self.use == "cemetery"
        # Main avenue and secondary ways at regular intervals between blocks.
        w, h = (2.5, 4) if cemetery else (5, 9)
        aisle = (abs(self.v) <= 2) | (abs(self.u) <= 1.5)
        self.patch("avenue" if cemetery else "garden_path", "paint", aisle & self.free,
                   "Access to plots", shares={"gravel": 1.0})
        if cemetery:
            self.trees("cemetery_tree", "italian_cypress", 10, 9,
                       lambda u, v: abs(u) < 5 or abs(v) != 10, ordered=True)
        for k in range(int(self.width/h/2)):
            for j in range(int(self.length/w/2)):
                for sign in (-1, 1):
                    for side in (-1, 1):
                        u = sign * (2 + (j+0.5)*w + j//6)
                        v = side * (2.5 + (k+0.5)*h + k//4)
                        if cemetery and abs(abs(v)-10) < 5:
                            continue
                        if self.at(u, v) < math.hypot(w, h)/2 + 0.8*self.g.step:
                            continue
                        self.add("grave_plot" if cemetery else "bed", f"{sign*(j+1)}/{side*(k+1)}",
                                 "paint", u, v, (w-0.8, h-1, 0),
                                 "Gravel plot" if cemetery else "Vegetable bed",
                                 shares={"gravel": 1.0} if cemetery else
                                 self.rng.choice([{"mud": 1.0}, {"grass": 0.7, "mud": 0.3}]))

    def rectangle(self, max_length, max_width):
        """Largest clear rectangle on the plot axes. At each row, a stack of
        increasing heights of clear columns gives all maximal candidates."""
        step = max(self.g.step, self.length/400, self.width/400)
        xs = np.arange(-self.length/2, self.length/2, step)
        ys = np.arange(-self.width/2, self.width/2, step)
        good = self.at(xs[None, :], ys[:, None]) > step*0.72 + self.g.step*0.71
        heights = np.zeros(len(xs)+1, int)
        best, rect = 0, None
        for y, row in enumerate(good):
            heights[:-1] = (heights[:-1]+1)*row
            stack = []
            for right, height in enumerate(heights):
                left = right
                while stack and stack[-1][1] > height:
                    left, h = stack.pop()
                    length, width = min(max_length, (right-left-1)*step), min(max_width, (h-1)*step)
                    if length*width > best:
                        best = length*width
                        rect = ((xs[left]+xs[right-1])/2, (ys[y-h+1]+ys[y])/2, length, width)
                if height and (not stack or stack[-1][1] < height):
                    stack.append((left, height))
        return rect

    def parking(self):
        if self.tags.get("parking", "surface") not in ("surface", "yes") or real_roads.is_tunnel(self.tags):
            return
        rect = self.rectangle(150, 100)
        if rect is None:
            return
        u, v, length, width = rect
        if length < 22 or width < 12:
            return
        surface = "concrete" if self.tags.get("surface") == "concrete" else "asphalt"
        self.add("car_park", 0, "car_park", u, v, (length, width, 0),
                 "Bays and aisles with planted islands", surface=surface, seed=self.rng.randrange(10**9))

    def sport(self, school=False):
        sport = self.tags.get("sport", "basketball" if school else "soccer")
        dims = RULES["sports"].get(sport)
        if not dims:
            return None
        rect = self.rectangle(*dims)
        if not rect:
            return None
        u, v, length, width = rect
        scale = min(length/dims[0], width/dims[1])
        if scale < 0.35:
            return None
        a, b = dims[0]*scale/2, dims[1]*scale/2

        def mark(slot, points, closed=False):
            self.add("court_line" if school else "pitch_line", slot, "mark", u, v, (2*a, 2*b, 0),
                     f"{sport} markings", sport=sport, points=[[float(x/a/2), float(y/b/2)] for x, y in points],
                     closed=closed)

        mark("outside", [(-a,-b), (a,-b), (a,b), (-a,b)], True)
        if sport == "tennis":
            mark("net", [(0,-b), (0,b)])
            mark("service", [(-a*0.54,-b*0.75), (a*0.54,-b*0.75), (a*0.54,b*0.75), (-a*0.54,b*0.75)], True)
            mark("centre", [(-a*0.54,0), (a*0.54,0)])
        else:
            mark("half", [(0,-b), (0,b)])
            radius = (9.15 if sport == "soccer" else 1.8)*scale
            mark("centre", [(radius*math.cos(t), radius*math.sin(t)) for t in np.arange(32)*math.pi/16], True)
            for sign in (-1, 1):
                for i, (depth, span) in enumerate([(16.5, 40.32), (5.5, 18.32)] if sport == "soccer" else [(5.8, 4.9)]):
                    x, w = sign*(a-depth*scale), span*scale/2
                    mark(f"end/{sign}/{i}", [(sign*a,-w), (x,-w), (x,w), (sign*a,w)])
        return u, v, a, b

    def surface(self, role, shares):
        # The coarse 0863 layers would otherwise put trees straight back in a
        # clearing, between ordered rows and on paths when the maker runs.
        mapped = real_tables.SURFACES.get(self.tags.get("surface"))
        self.patch(role, "paint", self.free, f"Mapped {self.use} area", source="sure",
                   shares={mapped: 1.0} if mapped else dict(shares), replace_scatter=True,
                   surface_source="sure" if mapped else "guess")

    def play(self):
        school = self.use == "schoolyard"
        self.surface(self.use, {"asphalt" if school else "sand": 1.0})
        court = self.sport(True) if school else None

        def avoid(u, v):
            if court:
                x, y, a, b = court
                return abs(u-x) < a+4 and abs(v-y) < b+4
            return abs(v) < self.width*0.28
        self.trees("shade_tree", "lime", 14, 11, avoid)


def plan(pl, m=None, *, country="", month=6, seed=1, edits=None, waters=None, placed=(), left=None):
    """Return JSON-ready records. edits maps stable ids to changed fields or None for deletion."""
    if hasattr(pl, "place"):
        country = country or pl.country
        pl = pl.place
    if m is None:
        m = pl.raw.map
    if waters is None:
        waters = getattr(pl.raw, "water", None)
    country = country or getattr(pl.raw, "country", "")
    placed = tuple(placed or getattr(pl.raw, "placed", ()))
    if month not in range(1, 13):
        raise ValueError("Choose a month from 1 to 12")
    if not isinstance(m, mapdata.MapData):
        m = mapdata.read(*(m if isinstance(m, (tuple, list)) else (m,)))
    if pl.lat < 0:
        month = (month + 5) % 12 + 1
    if find_spec(__package__ + ".place_region"):
        from . import place_region
        country = place_region.for_country(country)["profile"]
    with pl.terrain.still():
        ground = _Ground(pl, m, waters, placed)
    out = []
    for i, (_, use, _, _, r, c) in ground.plots.items():
        if not (ground.owner[r, c] == i).any():
            continue
        p = _Plot(ground, i, seed)
        if use in ("park", "orchard", "vineyard", "wood", "cemetery", "allotments", "heath", "wetland", "pitch"):
            p.surface("ground", real_tables.LAND[use][0])
            if use == "orchard":
                p.pieces[-1]["orchard"] = ground.orchards[i]
        if use == "field":
            p.field(country.upper(), month)
        elif use == "meadow":
            p.surface("meadow", {"grass": 1.0})
        elif use in ("orchard", "vineyard"):
            p.rows()
        elif use == "wood":
            p.wood()
        elif use == "heath":
            p.patch("heath", "scatter", p.free, "Heath cover", plant="heather", spacing=0.9)
        elif use == "wetland":
            p.patch("wetland", "scatter", p.free, "Wet ground", plant="reed", spacing=0.6)
        elif use == "park":
            p.park()
        elif use in ("playground", "schoolyard"):
            p.play()
        elif use in ("cemetery", "allotments"):
            p.plots()
        elif use == "parking":
            p.parking()
        elif use == "pitch":
            p.sport()
        if use in FARMS:
            p.edges(ground)
        if p.key.startswith("land/gap/"):
            for piece in p.pieces:
                piece["source"] = "guess"
                piece["why"] = f"Like neighbouring {use} plots"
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
        changes = copy.deepcopy(edits)
        kept = []
        for p in out:
            change = changes.pop(p["id"], {})
            if change is not None:
                kept.append(p | change | {"id": p["id"]})
        # A complete user piece survives even when the map drops its parcel.
        for key, change in sorted(changes.items()):
            if change and {"kind", "role", "place", "turn", "size"} <= change.keys():
                kept.append(change | {"id": key})
            elif change is not None and left is not None:
                left.append(dict(id=key, why="no matching land piece"))
        out = kept
    # Match the street planner's x, y, z. An explicit edited z is final.
    on_ground = [p for p in out if len(p["place"]) == 2]
    if on_ground:
        x, y = np.asarray([p["place"] for p in on_ground]).T
        for p, z in zip(on_ground, pl.terrain.height(x, y)):
            p["place"] = [*p["place"], float(z)]
    if ground.rails.parts or placed:
        reserved = list(world_rules.footprints(placed))
        kept = []
        for p in out:
            edited = p["id"] in (edits or {})
            reason = ""
            if "runs" in p:
                if edited:
                    reason = ground.patch_blocked(p, reserved)
            else:
                x, y, z = p["place"]
                poly = world_rules.corners(x, y, math.degrees(p["turn"]), *p["size"][:2])
                hit = ground.rails.hit(poly, p["size"][2], z)
                if hit:
                    reason = hit[0]
                elif any(not P.apart(poly, q) for q in reserved):
                    reason = "reserved"
            if reason:
                if left is not None and (edited or p.get("source") == "sure"):
                    left.append(dict(id=p["id"], why=reason))
            else:
                kept.append(p)
        out = kept
    return out


def build(pl, *, source=None, **options):
    """Like place_street.build. Requests carry drawing choices separately from positioned pieces."""
    left = []
    pieces = plan(pl, source, left=left, **options)
    requests = []
    wanted = {"path": "bench", "worn_way": "trough", "playground": "swing",
               "field": "crop", "vine_row": "vine", "grave_plot": "headstone"}
    for p in pieces:
        kind = wanted.get(p["role"])
        count = 1
        if p["role"] in ("pitch_line", "court_line") and p["id"].endswith("/outside"):
            kind = {"soccer": "goal", "basketball": "basket", "tennis": "tennis_net"}[p["sport"]]
            count = 1 if kind == "tennis_net" else 2
        if kind:
            requests.append(dict(kind=kind, piece=p["id"], count=count, ask=place_catalogue.land(kind, p)))
    return dict(pieces=pieces, left=left, wanted=copy.deepcopy(RULES["wanted"]), requests=requests)
