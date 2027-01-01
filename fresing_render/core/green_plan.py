"""1035j. Map -> compact masks -> visible plants. See tasks/1035/j-API.md.

The two passes let a square kilometre of grass cost one mask until somebody
looks at it. Work on 1020c's private copy of parcel ownership, never the map.
"""
from __future__ import annotations

import copy
from dataclasses import replace
import math
import zlib

import numpy as np

from . import geo, green_kinds as K, mapdata, place_land as land, place_region, plant_sets
from . import real_place, real_shapes as P, real_water, scatter


def _edited(t, rows, edits):
    changes = copy.deepcopy(edits or {})
    out = []
    for row in rows:
        key = row["id"]
        patch = changes.pop(key, {})
        if patch is not None:
            out.append(row | patch | {"id": key} if patch else row)
    for key, row in sorted(changes.items()):
        if row and {"kind", "role", "place", "turn", "size"} <= row.keys():
            out.append(row | {"id": key})
    flat = [p for p in out if len(p["place"]) == 2]
    if flat:
        x, y = np.asarray([p["place"] for p in flat]).T
        for p, z in zip(flat, t.height(x, y)):
            p["place"].append(float(z))
    return out


def _borders(pl, m, ground):
    """Use the dry bank reserved by 1020c. A ditch grows nettles before reeds."""
    edges = {}
    paths = {}
    for th in m.things:
        if th.what in ("hedge", "wall", "retaining_wall", "ditch", "drain") and not th.is_area:
            role = {"drain": "ditch", "retaining_wall": "wall"}.get(th.what, th.what)
            paths.setdefault(role + "_foot", []).append(th)
    for role, things in paths.items():
        lines = real_place._xy_all(mapdata.MapData(things), geo.Local(pl.lat, pl.lon))
        segments = P.segments_of([a for group in lines.values() for a in group if len(a) > 1], False)
        reach = 5 if role == "ditch_foot" else 3
        edges[role] = np.isfinite(P.near(ground.g, *segments, reach))
    if ground.bank is not None:
        edges["reed_bed"] = ground.bank
    return edges


def _park(p, style, put, mapped=False):
    """Partition on the parcel axes. Paths and pools take precedence over beds."""
    u, v = p.u, p.v
    a, b = u / p.length, v / p.width
    path = abs(v) < 1.15
    pool = np.zeros_like(p.free)
    beds = []
    avenue = None
    specimen = None
    if style == "english":
        path = abs(v - .105*p.width*np.sin(a*7)) < 1.2
        pool = ((a-.15)/.19)**2 + ((b+.27)/.108)**2 < 1 + .21*np.sin(17*a)
        beds = [("grove", (a+.33)**2 + (b-.24)**2 < .026), ("hay_meadow", p.clear < 5)]
        specimen = "old_oak"
    elif style == "french":
        path |= abs(u) < 1.15
        radius = min(5, p.width*.11)
        pool = (u*u + v*v) < radius**2
        path |= (u*u + v*v) < (radius+1.6)**2
        rim = np.minimum(np.minimum(abs(v)-4, .37*p.width-abs(v)),
                         np.minimum(abs(u)-4, .42*p.length-abs(u)))
        beds = [("hedge", (rim >= 0) & (rim < max(1.05, p.g.step))), ("flowers", rim >= max(1.05, p.g.step))]
        avenue = "lime"
    elif style == "town_1900":
        ring = np.hypot(a, b)
        path |= abs(ring-.34)*p.width < 1.25
        beds = [("flowers", ring < .18), ("grove", ring > .43)]
        avenue = "plane"
    elif style == "estate_1970":
        path |= abs(u + .5*v) < 1.3
        beds = [("azaleas", (abs(b) > .3) & (abs(a) < .24)), ("verge", a < -.4)]
        avenue = "silver_birch"
    elif style == "pocket":
        path = abs(u) < .85
        beds = [("flowers", p.clear <= 2), ("azaleas", b > .3)]
        specimen = "cherry"
    elif style == "japanese":
        path = abs(v - .12*p.width*np.cos(8*a)) < .88
        pool = ((a+.13)/.21)**2 + ((b+.22)/.14)**2 < 1+.17*np.cos(24*a)+.06*np.sin(42*b)
        bank = P.distance_in(~pool, p.g.step, 6)
        beds = [("screen", p.clear < 7), ("moss", bank < 1.4+.55*np.cos(u)),
                ("azaleas", (np.sin(17*a)+np.sin(15*b) > .65) | (bank < 3.2))]
        specimen = "black_pine"
    elif style == "botanic":
        path |= abs(u) < 1.3
        beds = [("collection", a*b > 0), ("flowers", np.sin(22*a) > 0), ("azaleas", b > 0)]
    else:
        path |= abs((u+7) % 14-7) < 1
        beds = [("hedge", p.clear <= 1.5)]
        avenue = "yew"

    # No ornamental pool on a hillside or cut through a building or mapped path.
    if pool.any() and (not p.free[pool].all() or np.ptp(p.relief[pool]) > .35):
        pool[:] = False
    put("pond", pool)
    if not mapped:
        put("path", path)
    if avenue:
        for i in range(-int(p.length/15), int(p.length/15)+1):
            for side in (-1, 1):
                x, y = 7*i + (3.5 if style == "cemetery" else 0), side*3.
                if p.at(x, y) > 1.5 and p.open_at(x, y):
                    p.tree("avenue", f"{i}/{side}", x, y, avenue, p.rng.uniform(.72, 1.05))
    if specimen:
        for x, y in ((.23, .27), (-.18, -.27), (.29, -.25)):
            x, y = x*p.length, y*p.width
            if p.at(x, y) > 1 and p.open_at(x, y):
                p.tree("old_tree", 0, x, y, specimen, 1.1)
                break
    if style == "japanese":
        for i, (x, y) in enumerate(((-.31, .17), (.17, -.26), (.29, -.16), (-.24, .33))):
            x, y = x*p.length, y*p.width
            if p.at(x, y) > 1 and p.open_at(x, y):
                p.tree("maple", i, x, y, "japanese_maple", .86)
    for name, mask in beds:
        put(name, mask)
    if pool.any():
        put("wet_verge", P.distance_in(~pool, p.g.step, 4) <= 1.7)
    if not mapped and path.any():
        put("worn", P.distance_in(~path, p.g.step, 4) <= 1.12)
    put("lawn", p.free)


class _Parcel(land._Plot):
    def __init__(self, ground, i, seed, month, name, dominant, source):
        super().__init__(ground, i, seed)
        self.key = "green/" + ground.plots[i][0]
        self.remaining = self.free.copy()
        self.relief = ground.t.h[self.r, self.c]
        self.name, self.dominant, self.source = name, dominant, source
        self.options = dict(seed=seed, month=month, landscape=name)

    def open_at(self, u, v):
        r, c = self.g.cell(*self.xy(u, v))
        return self.remaining[r-self.r.start, c-self.c.start]

    def tree(self, role, slot, u, v, pid, scale):
        h = plant_sets.plants()[pid].height * scale
        self.add(role, slot, "plant", u, v, (.48, .48, h), self.name, plant=pid,
                 variant=self.rng.randrange(4), turn=self.rng.random()*math.tau, **self.options)

    def put(self, name, where):
        mask = self.remaining & where
        if not mask.any():
            return
        self.remaining[mask] = False
        for previous in self.pieces:
            if previous["role"] == name:
                previous["runs"].extend(land._patch(mask, self.r.start, self.c.start))
                return
        if name in ("path", "pond"):
            self.patch(name, "paint", mask, self.name, shares={"gravel" if name == "path" else "mud": 1.},
                       replace_scatter=True, **self.options)
            return
        main = name == self.name
        layers = K.layers(name, self.dominant if main or name == "saplings" else None)
        if main:
            height = real_water.metres(self.tags.get("height")) or 0
            for layer in layers:
                if layer["role"] == "trees" and .5 <= height <= 110:
                    layer.update(height=[height, height], height_source="sure")
        self.patch(name, "scatter", mask, self.name, recipe=name, shares=K.ALL[name][0].copy(),
                   layers=layers, replace_scatter=True,
                   recipe_source=self.source if main else "guess", direction_source=self.direction_source,
                   **self.options)

    def wild(self, treeline, coast, step):
        # Apply site rules only to inferred vegetation. Keep named stands and plantations.
        if (self.source == "guess" and not self.tags.get("leaf_type") and not self.tags.get("wood")
                and self.name not in ("swamp", "reed_bed", "salt_marsh", "dune", "olive_terrace")):
            z = self.relief
            if np.ndim(treeline) or z.max() >= treeline:
                line = treeline if np.ndim(treeline) == 0 else treeline[self.r, self.c]
                self.put("tundra", z >= line+450)
                self.put("alpine_meadow", z >= line+130)
                self.put("dwarf_shrubs", z >= line)
            if coast is not None and self.use == "wood":
                self.put("coastal_wood", coast[self.r, self.c])
            if min(z.shape) > 2 and np.ptp(z) > .12:
                north, east = np.gradient(z, step)
                hollow = np.gradient(north, step, axis=0) + np.gradient(east, step, axis=1)
                self.put("river_wood" if self.use == "wood" else "moor", hollow > .07)
                self.put("pine" if self.use == "wood" else "steppe", north > .24)
        if self.use == "wood":
            wave = .47*np.sin(.8*self.u+.51*self.v)+.26*np.cos(.27*self.u-.94*self.v)
            self.put("wood_edge", self.clear <= 1.44+wave)
            if self.name in ("oak", "mixed", "beech", "birch", "spruce", "pine", "river_wood"):
                self.put("thicket", self.clear <= 3.15+wave)
                self.put("saplings", self.clear <= 5.68+wave)
            else:
                self.put("wood_edge", self.clear <= 3.5+wave)
        self.put(self.name, self.free)


def plan(pl, m, *, country="", region=None, year=None, seed=1, month=6, edits=None,
         waters=None, treeline=None, coast=None, excluded=None):
    """Return JSON patches. Supply treeline in terrain metres and exposure as a terrain mask."""
    if type(month) is not int or month not in range(1, 13):
        raise ValueError("Choose a month from 1 to 12")
    if pl.lat < 0:
        month = (month+5) % 12+1
    if not isinstance(m, mapdata.MapData):
        m = mapdata.read(*(m if isinstance(m, (tuple, list)) else (m,)))
    # The maker already resolves its local region. Do not load the world atlas
    # a second time when the caller supplied that or just a country profile.
    info = (place_region.for_country(country, year) if country or region is not None
            else place_region.for_place(pl, year=year))
    if region is None:
        region = info["plant_region"]
    if treeline is None:
        # Fallback until 1035a supplies the local line. Relative terrain zero is
        # pl.zero metres above sea level. Do not assume a sea-level mountain.
        treeline = max(100, 4300 - 57*abs(pl.lat)) - pl.zero
    for field in (coast, excluded, treeline):
        if field is not None and np.shape(field) not in ((), pl.terrain.shape):
            raise ValueError("Site grids must have the terrain shape")
    if coast is not None:
        coast = np.broadcast_to(np.asarray(coast, bool), pl.terrain.shape)
    if np.ndim(treeline):
        treeline = np.asarray(treeline, float)
    kinds, things = {}, []
    for th in m.things:
        if th.kind == "land" and th.is_area:
            choice = K.choose(th.what, th.tags, region, info["profile"], year)
            if choice[0]:
                kinds[th.id] = choice
                # Give 1020c the appropriate ownership class even for newer natural tags.
                if th.what not in land.USES:
                    th = replace(th, what="park" if choice[0] in K.PARKS else "meadow")
            elif th.what == "bridge":
                th = replace(th, kind="building")
        things.append(th)
    if not kinds:
        return _edited(pl.terrain, [], edits)
    with pl.terrain.still():
        ground = land._Ground(pl, replace(m, things=things), waters, getattr(pl.raw, "placed", ()))
        if excluded is not None:
            busy = np.asarray(excluded, bool)
            ground.owner[busy] = -1
            if ground.bank is not None:
                ground.bank[busy] = False
        for bridge in pl.bridges:
            ends = P.segments_of([np.asarray(bridge.points)[:, :2]], False)
            below = np.isfinite(P.near(ground.g, *ends, bridge.width/2 + ground.g.step*.71))
            ground.owner[below] = -1
            if ground.bank is not None:
                ground.bank[below] = False
        edges = _borders(pl, m, ground)
        walks = None
        if excluded is not None and getattr(pl.raw,"under_walks",None):
            walks = np.zeros(ground.owner.shape, bool)
            for cells, _ in pl.raw.under_walks:
                walks[cells] = True
        out = []
        for i, (key, _, _, _, r, c) in ground.plots.items():
            if key not in kinds or not (ground.owner[r, c] == i).any():
                continue
            p = _Parcel(ground, i, seed, month, *kinds[key])
            for role, mask in edges.items():
                p.put(role, mask[r, c])
            if p.name in K.PARKS:
                # A mapped route crossing this park already owns the path.
                # A guessed loop would be sliced into isolated painted ends.
                _park(p, p.name, p.put, mapped=walks is not None and walks[r,c].any())
            else:
                p.wild(treeline, coast, ground.g.step)
            out.extend(p.pieces)
        if ground.bank is not None:
            # 1020c reserves banks outside the plots, including unmapped margins.
            bank = ground.bank.copy()
            for role, mask in edges.items():
                where = bank & mask
                if where.any():
                    bank[where] = False
                    x0, y0, x1, y1 = ground.g.rect
                    x, y = (x0+x1)/2, (y0+y1)/2
                    out.append(dict(id="green/bank/"+role, kind="scatter", role=role, recipe=role,
                                    landscape=role, place=[x, y], turn=0, size=[x1-x0, y1-y0, 0],
                                    frame=[x, y, 0, x1-x0, y1-y0], runs=land._patch(where, 0, 0),
                                    replace_scatter=True, shares=K.ALL[role][0].copy(), layers=K.layers(role),
                                    source="guess", why="Dry bank", seed=seed, month=month))
    return _edited(pl.terrain, out, edits)


_LOD = {"near": "DETAILED", "normal": "LIGHT", "far": "FAR"}


def _random(i, j, seed, stream):
    """Coordinate-based choices so windowing and camera changes cannot move plants."""
    # Opposite cells have identical XOR products for many signed pairs.
    # Vary scale and heading without moving any previously planted foot.
    u = i.astype(np.uint32)*73856093
    v = j.astype(np.uint32)*19349663
    a = ((u+v if stream in (3, 5) else u^v)
         ^ np.uint32((seed+stream*2654435761) & 0xffffffff))
    a ^= a >> 16
    a *= np.uint32(0x7feb352d)
    a ^= a >> 15
    a *= np.uint32(0x846ca68b)
    return (a ^ (a >> 16)) / 4294967296.


def _candidates(row, layer, bounds, seed):
    """Jitter on local axes. Ordered groves follow the direction on the map."""
    x0, y0, x1, y1 = bounds
    x, y = row["place"][:2]
    c, s = math.cos(row["turn"]), math.sin(row["turn"])
    a = np.array([x0, x1, x0, x1])-x
    b = np.array([y0, y0, y1, y1])-y
    u, v = a*c+b*s, b*c-a*s
    step = 10 / math.sqrt(layer["count"])
    ordered = layer["role"] == "trees" and row["recipe"] in ("plantation", "olive_terrace")
    jitter = .035 if ordered else .39
    pitch = 1.32 if ordered and row["recipe"] == "olive_terrace" else 1

    def axis(q, spacing, length):
        lo = max(q.min()-spacing, -length/2-spacing)
        hi = min(q.max()+spacing, length/2+spacing)
        return np.arange(math.floor(lo/spacing), math.ceil(hi/spacing)+1)

    i, j = np.meshgrid(axis(u, step/pitch, row["size"][0]), axis(v, step*pitch, row["size"][1]))
    i, j = i.ravel(), j.ravel()
    u = (i + jitter*(2*_random(i, j, seed, 0)-1))*step/pitch
    v = (j + jitter*(2*_random(i, j, seed, 1)-1))*step*pitch
    return i, j, x + c*u - s*v, y + s*u + c*v


def _appearance(p, level):
    state, colours, bloom = K.season(p["plant"], p["month"])
    p.update(lod=_LOD[level], season=state, flowers=bloom,
             colours=[list(rgb) for rgb in colours] if colours else None)
    return p


def _grow(t, patch, bounds, level):
    mask = patch.get("_mask")
    if mask is None:
        mask = land.mask(t, patch)
    g = P.Grid.of(t)
    x0, y0, x1, y1 = bounds
    margin = 10
    window = x0-margin, y0-margin, x1+margin, y1+margin
    if not mask[g.window(*window)].any():
        return
    parents, gaps = [], []
    # Snags reserve openings before the canopy grows. Shade plants can still grow there.
    order = {"dead": 0, "trees": 1, "young": 2}
    for index, layer in sorted(enumerate(patch["layers"]), key=lambda item: order.get(item[1]["role"], 3)):
        role = layer["role"]
        if level == "far" and ("moss_mat" in layer["mix"] or "fallen_limb" in layer["mix"]):
            continue
        seed = zlib.crc32(f"{patch['seed']}/{patch['id']}/{index}".encode())
        if role == "young":
            if not parents:
                continue
            canopy = next(l for l in patch["layers"] if l["role"] == "trees")
            ratio = layer["count"]/canopy["count"]
            count = math.ceil(ratio)
            pi, pj, px, py = np.asarray(parents).T
            i = np.repeat(pi.astype(int), count)*count + np.tile(np.arange(count), len(pi))
            j = np.repeat(pj.astype(int), count)
            angle = _random(i, j, seed, 0)*math.tau
            distance = 1.4+2.6*_random(i, j, seed, 1)
            x = np.repeat(px, count)+distance*np.cos(angle)
            y = np.repeat(py, count)+distance*np.sin(angle)
            keep = _random(i, j, seed, 7) < ratio/count
        else:
            i, j, x, y = _candidates(patch, layer, window if role in order else bounds, seed)
            keep = np.ones(len(i), bool)
        left, bottom, right, top = g.rect
        keep &= (x >= left) & (x <= right) & (y >= bottom) & (y <= top) & mask[g.cell(x, y)]
        if role == "dead":
            gaps = list(zip(x[keep], y[keep]))
        elif role == "trees":
            for gx, gy in gaps:
                keep &= (x-gx)**2+(y-gy)**2 > 4.8**2
            parents = list(zip(i[keep], j[keep], x[keep], y[keep]))
        elif role in ("shrubs", "herbs") and patch["recipe"] not in ("hedge", "lawn", "flowers"):
            # Clumps several metres across, with irregular holes between them.
            wave = np.sin(.77*x+.33*y+seed%31) + np.cos(.46*y-.27*x+seed%19)
            keep &= _random(i, j, seed, 8) < .75 + .34*wave
        keep &= (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
        if role in ("shrubs", "herbs") and patch["recipe"] != "hedge":
            fraction = {"near": 1., "normal": .45, "far": .045}[level]
            keep &= _random(i, j, seed, 9) < fraction
        i, j, x, y = i[keep], j[keep], x[keep], y[keep]
        low, high = layer["height"]
        heights = low + (high-low)*_random(i, j, seed, 3)
        species = list(layer["mix"])
        choices = np.searchsorted(np.cumsum(list(layer["mix"].values())), _random(i, j, seed, 4))
        for a, b, xx, yy, h, k, spin in zip(i, j, x, y, heights, choices, _random(i, j, seed, 5)):
            pid = species[k]
            plant = plant_sets.plants()[pid]
            turn = scatter.WIND_FROM + (spin-.5)*.6 if plant.windy else spin*math.tau
            key = f"{patch['id']}/{role}/{index}/{a}/{b}"
            diameter = max(.025, min(.68, h*.035))
            yield dict(id=key, kind="plant", role=role, plant=pid, place=[float(xx), float(yy)],
                       turn=float(turn), size=[float(diameter), float(diameter), float(h)],
                       variant=int((a % 2 + 2*(b % 2) + seed) % 4), month=patch["month"],
                       why=patch["recipe"], source="guess")


def _clear_stems(rows):
    """Where two stems compete, keep the older. Compare to all higher priorities
    (including suppressed ones) so the answer is local to the same 1 m halo."""
    priority = {"saplings": 4, "old_tree": 0, "avenue": 0, "maple": 0, "dead": 1, "trees": 2, "young": 3}
    grid = {}
    blocked = set()
    stems = (p for p in rows if p["role"] in priority)
    for p in sorted(stems, key=lambda q: (priority[q["role"]], q["id"])):
        x, y = p["place"][:2]
        r = p["size"][0]/2
        i, j = math.floor(x), math.floor(y)
        if any((x-a)**2+(y-b)**2 < (r+s+.12)**2
               for u in range(i-1, i+2) for v in range(j-1, j+2)
               for a, b, s in grid.get((u, v), ())):
            blocked.add(p["id"])
        grid.setdefault((i, j), []).append((x, y, r))
    return [p for p in rows if p["id"] not in blocked]


def expand(t, patches, *, bounds, level="normal", edits=None):
    """Instantiate a visible rectangle. Each foot is on the fitted terrain, including two-axis moves."""
    if level not in _LOD:
        raise ValueError("Choose near, normal or far")
    x0, y0, x1, y1 = bounds
    outer = x0-1, y0-1, x1+1, y1+1
    rows = []
    for p in patches:
        if p["kind"] == "plant":
            if x0-1 <= p["place"][0] < x1+1 and y0-1 <= p["place"][1] < y1+1:
                rows.append(p.copy())
        elif p["kind"] == "scatter":
            rows.extend(_grow(t, p, outer, level))
    return [_appearance(p, level) for p in _edited(t, _clear_stems(rows), edits)
            if x0 <= p["place"][0] < x1 and y0 <= p["place"][1] < y1]


TREES = ("saplings", "trees", "old_tree", "young", "dead", "avenue", "maple")


def shape_key(p):
    """Only near bark needs a separate age class."""
    family = ("young" if p["role"] in ("young", "saplings") and p["lod"] == "DETAILED"
              else "trees" if p["role"] in TREES else "low")
    return f'green:{p["plant"]}:{p["variant"]}:{p["lod"]}:{family}:{p["month"]}'


def from_key(key):
    _, plant, variant, lod, role, month = key.split(":")
    level = {v:k for k,v in _LOD.items()}.get(lod)
    if level is None:
        raise ValueError("Unknown plant detail")
    return _appearance(dict(plant=plant,variant=int(variant),role=role,month=int(month)), level)


def shape(p):
    """0818 mesh in its own metres. Instance with size[2] / plant.height.
    A change of season leaves the underlying branches and other trees alone.
    The drawer uses the two colour endpoints on foliage materials only.
    """
    from . import green_close
    if p["lod"] == "FAR":
        buf = plant_sets.shape(p["plant"], p["variant"], p["lod"])
    else:
        buf = green_close.shape(p)
    if p["role"] in TREES and not hasattr(buf, "points"):
        # Extend only the root collar below sloping ground. Keep the assigned foot.
        for v in buf.v:
            v[:, 2] -= .16*np.clip(1-v[:, 2]/.31, 0, 1)
    if p["plant"] == "box_hedge":
        for v in buf.v:
            # A sheared surface still has projecting shoots and bent tips.
            z = v[:, 2]
            z[:] = np.minimum(z, .57)+.1*np.tanh(np.maximum(z-.57, 0.)/.1)
    if p["season"] == "bare" or not p["flowers"]:
        keep = [i for i, (_, m, _) in enumerate(buf._f) if not m.startswith(("petal_", "flower_"))
                and (p["season"] != "bare" or m.startswith(("bark", "culm")))]
        buf._f = [buf._f[i] for i in keep]
        if hasattr(buf, "_uv"):
            buf._uv = [buf._uv[i] for i in keep]
    return buf


def near_window(t, patches, focus, edits=None):
    """Replace the centre of the coarse tiles once, including across tile seams."""
    from . import green_edge
    x, y = focus
    close = (x-10, y-10, x+10, y+10)
    local, fringe = [], {}
    win = P.Grid.of(t).window(*close)
    for p in patches:
        if p["kind"] == "plant":
            local.append(p)
        elif p["kind"] == "scatter":
            mask = p.get("_mask")
            if mask is None:
                mask = land.mask(t, p)
            if not mask[win].any():
                continue
            local.append(dict(p, _mask=mask))
            for row in green_edge.fringe(t, mask, p, focus):
                fringe[row["id"]] = row
    if not local:
        return []
    changes = {k:v for k,v in (edits or {}).items() if k not in fringe}
    rows = expand(t, local, bounds=close, level="near", edits=changes)
    rows.extend(_edited(t, list(fringe.values()), {k:v for k,v in (edits or {}).items() if k in fringe}))
    out = []
    for p in rows:
        a, b = p["place"][:2]
        distance = math.hypot(a-x, b-y)
        if distance >= 10:
            continue
        if distance > 3 and p["role"] == "herbs" and distance > 6 and zlib.crc32(p["id"].encode())%2:
            continue
        out.append(_appearance(p, "near" if distance <= 3 else "normal"))
    return out
