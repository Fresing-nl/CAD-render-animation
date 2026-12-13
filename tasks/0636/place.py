"""Study 0636 prototype: map data → the Outdoor tab's own pieces (no Blender here).

``convert(place, cache, half, step)`` reads what ``fetch_proto.py`` kept and gives a ``Place``: a height grid, paint
layers, scatter densities, water bodies with their own levels, roads as centre lines with widths, buildings as
footprints with a height and a roof (and where each number came from), a few structures. These are exactly the things
the Outdoor tab's tools make by hand (study 0571: terrain, paint, scatter, road tool, water tool, buildings) – after
the conversion nothing of the map is left but those pieces, so every tool keeps working on them.

Prototype conveniences that are NOT app dependencies: shapely (clipping to the square, buffering a stream line,
cutting a footprint along its ridge – the app has manifold3d's 2-D CrossSection and mathutils for that) and SciPy
(distance to the shore, nearest road point – small NumPy loops in the app). The polygon fill (``fill``) is plain NumPy.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np

import data_in
import fetch_proto as fp
import geo

LAYERS = ("grass", "gravel", "sand", "asphalt", "concrete", "rock", "mud", "snow")

# road class → (width in metres, ground layer, draw a ribbon with markings?)   (the data's own width wins when known)
ROADS = {
    "motorway": (11.0, "asphalt", True), "trunk": (9.0, "asphalt", True), "primary": (8.0, "asphalt", True),
    "secondary": (7.0, "asphalt", True), "tertiary": (6.5, "asphalt", True), "residential": (5.5, "asphalt", True),
    "unclassified": (5.5, "asphalt", True), "living_street": (4.5, "asphalt", True), "service": (4.0, "asphalt", True),
    "pedestrian": (4.0, "concrete", False), "footway": (1.8, "concrete", False), "sidewalk": (1.8, "concrete", False),
    "crosswalk": (1.8, "asphalt", False), "cycleway": (2.5, "asphalt", False), "path": (1.2, "gravel", False),
    "bridleway": (2.0, "gravel", False), "track": (3.0, "gravel", False), "steps": (1.5, "concrete", False),
    "unknown": (4.0, "asphalt", False), "rail": (3.4, "gravel", False),
}
SURFACE = {"unpaved": "gravel", "gravel": "gravel", "dirt": "mud", "paving_stones": "concrete", "paved": None}
# water class → (depth in the middle, width of a line of that class)
WATER = {"ocean": (12, 0), "sea": (12, 0), "river": (6, 10), "canal": (3, 8), "dock": (10, 0), "lake": (12, 0),
         "reservoir": (8, 0), "pond": (1.5, 0), "basin": (2, 0), "stream": (0.4, 2.0), "drain": (0.4, 1.5),
         "ditch": (0.4, 1.2), "water": (3, 0)}
PAVED_USE = {"industrial", "commercial", "retail", "port", "harbour", "depot", "works", "garages", "construction"}
GREEN_USE = {"park", "grass", "meadow", "farmland", "farmyard", "recreation_ground", "pitch", "golf_course", "garden",
             "village_green", "cemetery", "allotments", "orchard", "nature_reserve", "greenfield", "campground",
             "playground", "residential"}
TREES = {"forest", "wood"}
FLOOR = 3.0                      # metres per floor when only the number of floors is known


@dataclass
class Place:
    key: str
    lat: float
    lon: float
    half: float
    step: float
    z0: float = 0.0                       # the real height (m above sea level) of the scene's z = 0
    h: np.ndarray = None                  # ground, [row = y, col = x], scene z
    wet: np.ndarray = None                # True under a water body
    level: np.ndarray = None              # water level per cell (nan when dry)
    layers: dict = field(default_factory=dict)
    scatter: dict = field(default_factory=dict)
    trees: np.ndarray = None              # single mapped trees, N x 2
    water: list = field(default_factory=list)
    streams: list = field(default_factory=list)
    roads: list = field(default_factory=list)
    buildings: list = field(default_factory=list)
    tanks: list = field(default_factory=list)
    quays: list = field(default_factory=list)
    log: dict = field(default_factory=dict)

    @property
    def n(self):
        return self.h.shape[0]

    def sample(self, x, y, a=None):
        a = self.h if a is None else a
        n = a.shape[0]
        fx = np.clip((np.asarray(x, float) + self.half) / self.step, 0, n - 1.000001)
        fy = np.clip((np.asarray(y, float) + self.half) / self.step, 0, n - 1.000001)
        i, j = np.floor(fy).astype(int), np.floor(fx).astype(int)
        u, v = fx - j, fy - i
        return (a[i, j] * (1 - u) + a[i, j + 1] * u) * (1 - v) + (a[i + 1, j] * (1 - u) + a[i + 1, j + 1] * u) * v

    def settings(self) -> dict:
        """What a project would have to keep to make this place again: the user's choices, not the meshes."""
        return dict(kind="real_place", lat=self.lat, lon=self.lon, size_m=2 * self.half, grid_step_m=self.step,
                    data=dict(map=f"Overture {fp.RELEASE} (stands in for OpenStreetMap)", heights=self.log["heights"]),
                    made=["terrain", "paint", "scatter", "water", "roads", "buildings"], edits=[])


# ---------------------------------------------------------------------------------------------------------------------
# polygons on the grid, in plain NumPy
# ---------------------------------------------------------------------------------------------------------------------

def rings_of(g) -> list:
    """Every polygon of a shape as its list of rings (outside first, then holes), each N x 2."""
    import shapely
    out = []
    for p in shapely.get_parts(g):
        if p.geom_type != "Polygon" or p.is_empty:
            continue
        out.append([np.asarray(p.exterior.coords)] + [np.asarray(r.coords) for r in p.interiors])
    return out


def fill(rings: list, half: float, step: float, n: int):
    """Grid points inside a polygon given by its rings (even-odd rule): (rows slice, cols slice, mask of that window).
    A scanline fill without a loop: every edge toggles, on each grid row it crosses, all points to its right."""
    pts = np.vstack(rings)
    c0 = int(np.clip(math.floor((pts[:, 0].min() + half) / step), 0, n))
    c1 = int(np.clip(math.ceil((pts[:, 0].max() + half) / step) + 1, 0, n))
    r0 = int(np.clip(math.floor((pts[:, 1].min() + half) / step), 0, n))
    r1 = int(np.clip(math.ceil((pts[:, 1].max() + half) / step) + 1, 0, n))
    if c1 <= c0 or r1 <= r0:
        return slice(0, 0), slice(0, 0), np.zeros((0, 0), bool)
    par = np.zeros((r1 - r0, c1 - c0 + 1), np.int32)
    for r in rings:
        a, b = r, np.roll(r, -1, 0)
        ya, yb = (a[:, 1] + half) / step - r0, (b[:, 1] + half) / step - r0
        xa, xb = (a[:, 0] + half) / step - c0, (b[:, 0] + half) / step - c0
        lo = np.clip(np.ceil(np.minimum(ya, yb)), 0, r1 - r0).astype(int)
        hi = np.clip(np.ceil(np.maximum(ya, yb)), 0, r1 - r0).astype(int)
        cnt = hi - lo
        if cnt.sum() == 0:
            continue
        e = np.repeat(np.arange(len(a)), cnt)
        rows = lo[e] + np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        xc = xa[e] + (rows - ya[e]) / (yb[e] - ya[e]) * (xb[e] - xa[e])
        np.add.at(par, (rows, np.clip(np.ceil(xc), 0, c1 - c0).astype(int)), 1)
    return slice(r0, r1), slice(c0, c1), (np.cumsum(par, 1)[:, :-1] & 1).astype(bool)


def paint_shape(a: np.ndarray, g, value, half, step):
    """Sets ``a`` to ``value`` inside the shape ``g``; gives the number of grid points set."""
    count = 0
    for rings in rings_of(g):
        rs, cs, m = fill(rings, half, step, a.shape[0])
        a[rs, cs][m] = value
        count += int(m.sum())
    return count


def blur(a: np.ndarray, cells: float) -> np.ndarray:
    from scipy import ndimage
    return ndimage.gaussian_filter(a.astype(np.float32), cells) if cells > 0.2 else a.astype(np.float32)


# ---------------------------------------------------------------------------------------------------------------------
# heights
# ---------------------------------------------------------------------------------------------------------------------

def heights(loc: geo.Local, X, Y, cache: str, source: str = "t15"):
    """Real heights (m above sea level) at the grid's points: ("t<zoom>" = terrain tiles | "cop" = Copernicus 30 m)."""
    from scipy import ndimage
    lat, lon = loc.ll(X, Y)
    box = (float(lon.min()), float(lat.min()), float(lon.max()), float(lat.max()))
    if source.startswith("t"):
        zoom = int(source[1:])
        z, (x0, y0, _), size, count = fp.terrarium(box, zoom, cache)
        nt = 2 ** zoom * 256
        px = (lon + 180.0) / 360.0 * nt - x0 * 256 - 0.5
        py = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * nt - y0 * 256 - 0.5
        mpp = geo.tile_metres_per_pixel(float(lat.mean()), zoom)
        return ndimage.map_coordinates(z, [py, px], order=1, mode="nearest"), dict(source=source, bytes=size,
                                                                                    tiles=count, metres_per_pixel=mpp)
    pieces, size = fp.copdem((box[0] - 0.002, box[1] - 0.002, box[2] + 0.002, box[3] + 0.002), cache)
    out = np.full(X.shape, np.nan)
    for lats, lons, z in pieces:
        py = (lat - lats[0]) / (lats[1] - lats[0])
        px = (lon - lons[0]) / (lons[1] - lons[0])
        ok = (py >= -1.0) & (py <= len(lats)) & (px >= -1.0) & (px <= len(lons))      # the window's rim: nearest value
        out[ok] = ndimage.map_coordinates(z, [py[ok], px[ok]], order=3, mode="nearest")
    return out, dict(source="Copernicus GLO-30", bytes=size, metres_per_pixel=30.0)


def bare_earth(h: np.ndarray, mask: np.ndarray, rounds: int = 60) -> np.ndarray:
    """Heights with the cells of ``mask`` (buildings, in a surface model) filled in from the ground round them."""
    from scipy import ndimage
    if not mask.any():
        return h
    out, ok = np.where(mask, 0.0, h), (~mask).astype(float)
    for _ in range(rounds):
        s, w = ndimage.uniform_filter(out * ok, 5), ndimage.uniform_filter(ok, 5)
        new = np.where(w > 1e-6, s / np.maximum(w, 1e-6), 0.0)
        out = np.where(mask, new, h)
        ok = np.maximum(ok, (w > 1e-6).astype(float))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# buildings: height and roof, and where each came from
# ---------------------------------------------------------------------------------------------------------------------

def box_of(ring: np.ndarray):
    """The smallest rectangle round a footprint: (centre, long-axis unit vector, length, width)."""
    p = ring[:-1] if np.allclose(ring[0], ring[-1]) else ring
    d = np.diff(np.vstack([p, p[:1]]), axis=0)
    ang = np.unique(np.round(np.arctan2(d[:, 1], d[:, 0]) % (math.pi / 2), 4))
    best = None
    for a in ang:
        c, s = math.cos(a), math.sin(a)
        u, v = p @ np.array([c, s]), p @ np.array([-s, c])
        area = (np.ptp(u)) * (np.ptp(v))
        if best is None or area < best[0]:
            best = (area, a, u.min(), u.max(), v.min(), v.max())
    _, a, u0, u1, v0, v1 = best
    c, s = math.cos(a), math.sin(a)
    cen = np.array([c, s]) * (u0 + u1) / 2 + np.array([-s, c]) * (v0 + v1) / 2
    if u1 - u0 >= v1 - v0:
        return cen, np.array([c, s]), u1 - u0, v1 - v0
    return cen, np.array([-s, c]), v1 - v0, u1 - u0


def building_rule(b: dict, area: float, length: float, width: float) -> dict:
    """A building's height and roof from the data, else from its floors, else guessed from its kind and size."""
    cls, sub = (b.get("class") or ""), (b.get("subtype") or "")
    big = area > 400 or sub in ("industrial", "commercial", "transportation") or cls in (
        "warehouse", "industrial", "retail", "commercial", "hangar", "supermarket", "factory")
    small = area < 40 or cls in ("garage", "garages", "shed", "hut", "carport", "roof")
    if b.get("height"):
        height, h_from = float(b["height"]), "data"
    elif b.get("num_floors"):
        height, h_from = float(b["num_floors"]) * FLOOR + (0.0 if big else 1.5), "floors"
    elif small:
        height, h_from = 2.8, "guess"
    elif big:
        height, h_from = float(np.clip(5.0 + math.sqrt(area) / 10.0, 6.0, 14.0)), "guess"
    else:
        height, h_from = 2 * FLOOR + 2.5, "guess"            # a two-storey house with its roof
    shape = (b.get("roof_shape") or "").lower()
    if shape:
        roof = "FLAT" if shape == "flat" else ("GABLED" if shape in ("gabled", "hipped", "half_hipped", "gambrel",
                                                                     "mansard", "saltbox", "round") else "FLAT")
        r_from = "data" if shape in ("flat", "gabled") else f"data ({shape} drawn as {roof.lower()})"
    else:
        boxy = area / max(length * width, 1e-6)
        if not big and not small and boxy > 0.75 and width <= 14.0:
            roof, r_from = "GABLED", "guess"
        elif big and width <= 40.0 and boxy > 0.85 and sub in ("industrial", "agricultural"):
            roof, r_from = "GABLED", "guess"                  # a shed: a low ridge along its length
        else:
            roof, r_from = "FLAT", "guess"
    pitch = 0.0 if roof == "FLAT" else (0.18 if big else 0.7)
    rise = min(pitch * width / 2, height * 0.45)
    kind = "HALL" if big else ("SHED" if small else "HOUSE")
    return dict(height=height, height_from=h_from, roof=roof, roof_from=r_from, rise=rise, kind=kind,
                min_height=float(b.get("min_height") or 0.0))


# ---------------------------------------------------------------------------------------------------------------------
# the conversion
# ---------------------------------------------------------------------------------------------------------------------

def densify(line: np.ndarray, step: float) -> np.ndarray:
    """The line with extra points at most ``step`` apart; its own corners stay (a road keeps its bends)."""
    out = [line[:1]]
    for a, b in zip(line[:-1], line[1:]):
        k = max(1, int(math.ceil(np.hypot(*(b - a)) / step - 1e-9)))
        out.append(a + (b - a) * (np.arange(1, k + 1) / k)[:, None])
    return np.vstack(out)


def convert(key: str, cache: str, half: float = 500.0, step: float = 1.0, source: str = "t15",
            roads_cut: bool = True) -> Place:
    import shapely
    from scipy import ndimage
    from scipy.spatial import cKDTree

    tm, t0 = {}, time.time()
    pl = fp.PLACES[key]
    loc = geo.Local(pl["lat"], pl["lon"])
    n = int(round(2 * half / step)) + 1
    xs = np.linspace(-half, half, n)
    X, Y = np.meshgrid(xs, xs)
    P = Place(key, pl["lat"], pl["lon"], half, step)

    t = time.time()
    D = data_in.load(key, cache, loc, half)
    tm["read"] = time.time() - t
    P.log["map_points"] = int(sum(shapely.get_num_coordinates(d["g"]) for k in D for d in D[k]))
    P.log["map_things"] = int(sum(len(D[k]) for k in D))

    t = time.time()
    hr, hlog = heights(loc, X, Y, cache, source)
    hr = blur(hr, 1.0 if hlog["metres_per_pixel"] < 5 * step else 0.5 * hlog["metres_per_pixel"] / step / 2).astype(float)
    tm["heights"] = time.time() - t
    P.log["heights"] = hlog

    # ---- buildings (parts replace the outline of a building that has them) ----
    t = time.time()
    with_parts = {b["building_id"] for b in D["building_part"] if b.get("building_id")}
    label = np.zeros((n, n), np.int32)
    for b in [b for b in D["building"] if not (b.get("has_parts") and b["id"] in with_parts)] + D["building_part"]:
        if b.get("is_underground"):
            continue
        for rings in rings_of(b["g"]):
            ring = rings[0]
            area = float(shapely.Polygon(ring).area)
            if area < 6.0:
                continue
            cen, axis, length, width = box_of(ring)
            rule = building_rule(b, area, length, width)
            P.buildings.append(dict(ring=ring, area=area, centre=cen, axis=axis, length=length, width=width,
                                    cls=b.get("class"), sub=b.get("subtype"), source=b.get("source"), **rule))
            rs, cs, m = fill([ring], half, step, n)
            label[rs, cs][m & (label[rs, cs] == 0)] = len(P.buildings)
    built = label > 0
    tm["buildings"] = time.time() - t

    # ---- water: shapes → a mask, one level per connected body, a bed, land kept above it ----
    t = time.time()
    wet = np.zeros((n, n), bool)
    deep = np.zeros((n, n), np.float32)
    steep = np.zeros((n, n), bool)
    use_paved = shapely.union_all([u["g"] for u in D["land_use"] if (u.get("class") or u.get("subtype")) in PAVED_USE
                                   and u["g"].geom_type in ("Polygon", "MultiPolygon")] or [shapely.Point(1e9, 1e9)])
    for w in D["water"]:
        cls = w.get("class") if w.get("class") in WATER else (w.get("subtype") if w.get("subtype") in WATER else "water")
        g = w["g"]
        if g.geom_type in ("LineString", "MultiLineString"):
            if WATER[cls][1] <= 2.5:
                for part in shapely.get_parts(g):
                    P.streams.append(dict(line=np.asarray(part.coords), width=WATER[cls][1], cls=cls))
                continue
            g = shapely.buffer(g, WATER[cls][1] / 2, cap_style="flat")
        elif g.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        for rings in rings_of(g):
            rs, cs, m = fill(rings, half, step, n)
            wet[rs, cs] |= m
            deep[rs, cs][m] = np.maximum(deep[rs, cs][m], WATER[cls][0])
            if cls in ("dock", "canal", "river", "basin") and shapely.intersects(use_paved, shapely.Polygon(rings[0])):
                steep[rs, cs] |= m
    piers = [s["g"] for s in D["infrastructure"] if s.get("class") in ("pier", "quay") and
             s["g"].geom_type in ("Polygon", "MultiPolygon")]
    pier = np.zeros((n, n), bool)
    for g in piers:
        paint_shape(pier, g, True, half, step)
    wet &= ~pier & ~built
    lab, count = ndimage.label(wet)
    level = np.full((n, n), np.nan)
    h = hr.copy()
    for k in range(1, count + 1):
        m = lab == k
        cells = int(m.sum())
        if cells * step * step < 30.0:
            wet[m] = False
            continue
        inner = ndimage.binary_erosion(m, iterations=max(1, int(4 / step)))
        z = hr[inner] if inner.sum() > 20 else hr[m]
        lv = float(np.percentile(z, 30))
        level[m] = lv
        P.water.append(dict(area=cells * step * step, level=lv, spread=float(np.percentile(z, 90) - np.percentile(z, 10)),
                            depth=float(deep[m].max()), steep=bool(steep[m].mean() > 0.5)))
    dist = ndimage.distance_transform_edt(wet) * step
    bed = np.minimum(deep, 0.25 + dist * np.where(steep, 3.0, 0.3))
    h[wet] = (level - bed)[wet]
    mid = n // 2                                            # the scene's z = 0: the ground (or water) at its centre
    P.z0 = float(level[mid, mid] if wet[mid, mid] else hr[mid, mid])
    # land is never below the water lying next to it (a noisy height model otherwise "floods" a quay)
    near = ndimage.grey_dilation(np.where(wet, level, -1e9), size=(7, 7))
    rim = ~wet & (near > -1e8)
    h[rim] = np.maximum(h[rim], near[rim] + np.where(ndimage.binary_dilation(steep, iterations=3)[rim], 1.2, 0.25))
    tm["water"] = time.time() - t

    # ---- bare earth under buildings (surface models carry the roofs), a flat floor under each ----
    t = time.time()
    dsm = hlog["metres_per_pixel"] > 20 or key == "quay"
    if dsm:
        h = np.where(wet, h, bare_earth(h, ndimage.binary_dilation(built, iterations=max(1, int(3 / step))) & ~wet))
    P.log["surface_model"] = dsm
    idx = label[built]
    if len(idx):
        base = ndimage.minimum(h, label, index=np.arange(1, len(P.buildings) + 1))
        mean = ndimage.mean(h, label, index=np.arange(1, len(P.buildings) + 1))
        for b, lo, mid in zip(P.buildings, base, mean):
            b["base"] = float(mid if np.isfinite(mid) and mid != 0 else P.sample(*b["centre"], a=h))
            b["cut_fill"] = float(mid - lo) if np.isfinite(mid) else 0.0
        h[built] = np.array([b["base"] for b in P.buildings])[idx - 1]
    for b in P.buildings:
        b.setdefault("base", float(P.sample(*b["centre"], a=h)))
    tm["bare_earth"] = time.time() - t

    # ---- paint layers ----
    t = time.time()
    lats, lons, wc, _ = fp.worldcover(fp.geo.box_around(pl["lat"], pl["lon"], 10000.0, 10000.0), cache)
    lat, lon = loc.ll(X, Y)
    ci = np.clip(np.round((lat - lats[0]) / (lats[1] - lats[0])).astype(int), 0, len(lats) - 1)
    cj = np.clip(np.round((lon - lons[0]) / (lons[1] - lons[0])).astype(int), 0, len(lons) - 1)
    cover = wc[ci, cj]
    L = {k: np.zeros((n, n), np.float32) for k in LAYERS}
    code = np.zeros((n, n), np.int8)                           # index into LAYERS
    code[cover == 50] = LAYERS.index("concrete")
    code[cover == 60] = LAYERS.index("gravel")
    code[(cover == 90) | (cover == 95)] = LAYERS.index("mud")
    tree = (cover == 10).astype(np.float32) * 0.8
    bush = (cover == 20).astype(np.float32) * 0.8
    for u in D["land_use"]:
        c = u.get("class") or u.get("subtype")
        if u["g"].geom_type not in ("Polygon", "MultiPolygon"):
            continue
        if c in PAVED_USE:                                   # a works yard: paving (0571's asphalt is fresh and black)
            paint_shape(code, u["g"], LAYERS.index("concrete"), half, step)
        elif c in GREEN_USE:
            paint_shape(code, u["g"], LAYERS.index("grass"), half, step)
        elif c in ("railway",):
            paint_shape(code, u["g"], LAYERS.index("gravel"), half, step)
        elif c in ("quarry", "landfill"):
            paint_shape(code, u["g"], LAYERS.index("rock"), half, step)
        elif c in ("beach",):
            paint_shape(code, u["g"], LAYERS.index("sand"), half, step)
    pts = []
    for u in D["land"]:
        c, g = u.get("class") or u.get("subtype"), u["g"]
        if g.geom_type == "Point":
            if c == "tree":
                pts.append((g.x, g.y))
            continue
        if g.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        if c in TREES:
            paint_shape(tree, g, 1.0, half, step)
            paint_shape(code, g, LAYERS.index("grass"), half, step)
        elif c in ("scrub", "heath", "shrub"):
            paint_shape(bush, g, 1.0, half, step)
            paint_shape(code, g, LAYERS.index("grass"), half, step)
        elif c in ("grass", "grassland", "meadow", "fell", "moor"):
            paint_shape(tree, g, 0.0, half, step)
            paint_shape(code, g, LAYERS.index("grass"), half, step)
        elif c in ("sand", "beach", "dune"):
            paint_shape(code, g, LAYERS.index("sand"), half, step)
        elif c in ("bare_rock", "rock", "scree", "cliff", "shingle"):
            paint_shape(code, g, LAYERS.index("rock" if c != "shingle" else "gravel"), half, step)
        elif c in ("wetland", "mud"):
            paint_shape(code, g, LAYERS.index("mud"), half, step)
    P.trees = np.array(pts).reshape(-1, 2)
    code[pier] = LAYERS.index("concrete")
    gy, gx = np.gradient(h, step)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    code[(slope > 38) & ~wet & ~built & ~pier & (cover != 50)] = LAYERS.index("rock")
    code[wet] = LAYERS.index("sand")
    tm["paint"] = time.time() - t

    # ---- roads: a centre line, a width, the ground cut and filled to the road, its strip painted ----
    t = time.time()
    rp, rz, rw, rl = [], [], [], []
    for s in D["segment"]:
        if s.get("subtype") not in ("road", "rail") or s["g"].geom_type not in ("LineString", "MultiLineString"):
            continue
        cls = s.get("class") if s.get("subtype") == "road" else "rail"
        width, layer, ribbon = ROADS.get(cls, ROADS["unknown"])
        if s.get("width"):
            width = float(s["width"])
        layer = SURFACE.get(s.get("surface")) or layer
        for part in shapely.get_parts(s["g"]):
            line = densify(np.asarray(part.coords)[:, :2], max(step, 2.0))
            if len(line) < 2:
                continue
            z = P.sample(line[:, 0], line[:, 1], a=h)
            if s.get("bridge"):
                z = np.linspace(z[0], z[-1], len(z))
            else:
                k = max(1, int(24.0 / max(step, 2.0)))        # a road's own smooth profile: ~24 m running mean
                pad = np.pad(z, k, mode="edge")
                z = np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), "valid")
            P.roads.append(dict(line=np.column_stack([line, z]), width=width, cls=cls, layer=layer, ribbon=ribbon,
                                bridge=bool(s.get("bridge")), tunnel=bool(s.get("tunnel"))))
            if not s.get("bridge") and not s.get("tunnel"):
                rp.append(line); rz.append(z); rw.append(np.full(len(z), width))
                rl.append(np.full(len(z), LAYERS.index(layer)))
    if rp:
        rp, rz, rw, rl = np.vstack(rp), np.concatenate(rz), np.concatenate(rw), np.concatenate(rl)
        order = np.argsort(rw, kind="stable")                  # wide roads last: they win where roads meet
        d, i = cKDTree(rp[order]).query(np.column_stack([X.ravel(), Y.ravel()]), k=4, distance_upper_bound=16.0)
        i = np.where(np.isfinite(d), i, 0)
        w4 = rw[order][i]
        on = np.isfinite(d) & (d <= w4 / 2 + step * 0.5)
        best = np.where(on, w4, -1.0).argmax(1)                # the widest road this point lies on
        pick = np.take_along_axis(i, best[:, None], 1)[:, 0]
        on_any = on.any(1)
        near_i, near_d = i[:, 0], d[:, 0]
        pick = np.where(on_any, pick, near_i)
        dd = np.where(on_any, 0.0, near_d - rw[order][near_i] / 2)
        f = np.clip(1.0 - dd / 3.0, 0.0, 1.0) * np.isfinite(near_d)      # 1 on the road, 0 three metres off its edge
        f = (f * f * (3 - 2 * f)).reshape(n, n)
        f[wet | built] = 0.0
        if roads_cut:
            h = h * (1 - f) + rz[order][pick].reshape(n, n) * f
        code[(f >= 0.999)] = rl[order][pick].reshape(n, n)[f >= 0.999]
        tree[f > 0.2] = 0.0
        bush[f > 0.2] = 0.0
    tm["roads"] = time.time() - t

    # ---- layers as soft weights; what grows where ----
    t = time.time()
    soft = max(0.6, 3.0 / step)
    for k, name in enumerate(LAYERS):
        if (code == k).any():
            P.layers[name] = blur(code == k, soft if name not in ("asphalt",) else 0.5)
    for name in LAYERS:
        P.layers.setdefault(name, np.zeros((n, n), np.float32))
    dry = (~wet & ~built).astype(np.float32)
    P.scatter = dict(tree=blur(tree, soft) * dry, bush=np.clip(blur(bush, soft) + 0.15 * blur(tree, soft), 0, 1) * dry,
                     rock=(P.layers["rock"] * 0.6 + (slope > 25) * 0.3).astype(np.float32) * dry,
                     grass=P.layers["grass"] * dry)
    tm["scatter"] = time.time() - t

    # ---- structures: tanks and silos as cylinders, quay walls where paved land meets deep water ----
    for s in D["infrastructure"]:
        if s.get("class") in ("storage_tank", "silo") and s["g"].geom_type == "Polygon" and not (label[
                tuple(np.clip(((np.array([s["g"].centroid.y, s["g"].centroid.x]) + half) / step).astype(int), 0, n - 1))]):
            r = math.sqrt(s["g"].area / math.pi)
            if r > 1.0:
                c = s["g"].centroid
                P.tanks.append(dict(x=c.x, y=c.y, r=r, height=float(s.get("height") or (min(18.0, 1.6 * r)
                               if s["class"] == "storage_tank" else min(30.0, 5.0 * r))), cls=s["class"]))
    P.h, P.wet, P.level = h - P.z0, wet, level - P.z0
    for b in P.buildings:
        b["base"] -= P.z0
    for r in P.roads:
        r["line"][:, 2] -= P.z0
    for w in P.water:
        w["level"] -= P.z0
    tm["total"] = time.time() - t0
    P.log.update(seconds={k: round(v, 2) for k, v in tm.items()}, grid=n, counts=dict(
        buildings=len(P.buildings), roads=len(P.roads), water=len(P.water), streams=len(P.streams),
        trees=len(P.trees), tanks=len(P.tanks),
        fences=sum(1 for s in D["infrastructure"] if s.get("subtype") == "barrier"),
        bridges=sum(1 for r in P.roads if r["bridge"]), tunnels=sum(1 for r in P.roads if r["tunnel"])))
    hf = [b["height_from"] for b in P.buildings]
    rf = [b["roof_from"].split(" ")[0] for b in P.buildings]
    P.log["height_from"] = {k: hf.count(k) for k in ("data", "floors", "guess")}
    P.log["roof_from"] = {k: rf.count(k) for k in ("data", "guess")}
    P.log["ground_range"] = [float(P.h[~wet].min()), float(P.h[~wet].max())] if (~wet).any() else [0, 0]
    return P


def roof_shapes(b: dict) -> list:
    """A building's roof as flat polygons [(N x 2 points, N heights)]: one for a flat roof, the two slopes of a
    gabled one (the footprint cut along its ridge, the ridge along the long side of its smallest rectangle)."""
    import shapely
    ring, top = b["ring"], b["base"] + b["height"]
    if b["roof"] == "FLAT" or b["rise"] < 0.2:
        return [(ring[:-1], np.full(len(ring) - 1, top))]
    c, a, big = b["centre"], b["axis"], 1e4
    nrm = np.array([-a[1], a[0]])
    poly, out = shapely.Polygon(ring), []
    if not poly.is_valid:
        poly = poly.buffer(0)
    for sgn in (1, -1):
        side = shapely.Polygon([c - a * big, c + a * big, c + a * big + nrm * sgn * big, c - a * big + nrm * sgn * big])
        for q in shapely.get_parts(poly.intersection(side)):
            if q.geom_type == "Polygon" and q.area > 0.05:
                r = np.asarray(q.exterior.coords)[:-1]
                v = np.abs((r - c) @ nrm)
                out.append((r, top - b["rise"] + b["rise"] * np.clip(1 - v / (b["width"] / 2), 0, 1)))
    return out


COVER_RGB = {10: (0.10, 0.17, 0.07), 20: (0.22, 0.24, 0.12), 30: (0.25, 0.30, 0.12), 40: (0.33, 0.32, 0.15),
             50: (0.42, 0.40, 0.38), 60: (0.45, 0.42, 0.36), 70: (0.9, 0.9, 0.9), 80: (0.05, 0.08, 0.10),
             90: (0.20, 0.24, 0.14), 95: (0.15, 0.22, 0.12), 100: (0.30, 0.30, 0.20)}


def far_ring(P: Place, cache: str, reach: float, step: float, source: str, colour: bool = True) -> dict:
    """The land round the area out to ``reach`` metres as a coarse coloured grid (heights from coarser tiles, colour
    from the 10 m land-cover classes): the horizon. Its points inside the detailed square are dropped by the builder."""
    loc = geo.Local(P.lat, P.lon)
    m = int(round(2 * reach / step)) + 1
    xs = np.linspace(-reach, reach, m)
    X, Y = np.meshgrid(xs, xs)
    z, log = heights(loc, X, Y, cache, source)
    z = blur(z, 1.0).astype(float) - P.z0
    rgb = np.tile(np.array([0.24, 0.27, 0.16], np.float32), (m, m, 1))
    water = np.zeros((m, m), bool)
    if colour:
        lats, lons, wc, _ = fp.worldcover(geo.box_around(P.lat, P.lon, 10000.0, 10000.0), cache)
        lat, lon = loc.ll(X, Y)
        ci = np.round((lat - lats[0]) / (lats[1] - lats[0])).astype(int)
        cj = np.round((lon - lons[0]) / (lons[1] - lons[0])).astype(int)
        ok = (ci >= 0) & (ci < len(lats)) & (cj >= 0) & (cj < len(lons))
        cls = np.where(ok, wc[np.clip(ci, 0, len(lats) - 1), np.clip(cj, 0, len(lons) - 1)], 0)
        for k, c in COVER_RGB.items():
            rgb[cls == k] = c
        water = cls == 80
    return dict(reach=reach, step=step, z=z.astype(np.float32), rgb=rgb, water=water, log=log)


def dump(P: Place, path: str, cache: str | None = None, rings=((5000.0, 20.0, "t13"), (30000.0, 150.0, "t10"))):
    """The place as plain arrays and lists for the scene builder (which runs in Blender's Python: NumPy only)."""
    import pickle
    from scipy import ndimage
    d = {k: getattr(P, k) for k in ("key", "lat", "lon", "half", "step", "z0", "h", "wet", "layers", "scatter",
                                    "trees", "water", "streams", "roads", "tanks", "log")}
    lv = np.where(P.wet, P.level, -1e9)
    lv = ndimage.grey_dilation(lv, size=(5, 5))
    d["water_z"] = np.where(lv > -1e8, lv, np.nan).astype(np.float32)
    d["buildings"] = [dict(roofs=roof_shapes(b), base=b["base"] + b["min_height"], kind=b["kind"], roof=b["roof"],
                           height=b["height"], length=b["length"], width=b["width"], area=b["area"]) for b in P.buildings]
    d["rings"] = [far_ring(P, cache, r, s, src, colour=(r <= 5000.0)) for r, s, src in rings
                  if r > P.half * 1.01] if cache else []
    d["settings"] = P.settings()
    with open(path, "wb") as fh:
        pickle.dump(d, fh, protocol=4)
    return d


if __name__ == "__main__":
    import json
    import sys
    key, cache = sys.argv[1], sys.argv[2]
    half, step = float(sys.argv[3]), float(sys.argv[4])
    p = convert(key, cache, half, step, sys.argv[5] if len(sys.argv) > 5 else "t15")
    if len(sys.argv) > 6:
        t = time.time()
        dump(p, sys.argv[6], cache)
        p.log["dump_seconds"] = round(time.time() - t, 2)
    print(json.dumps(dict(p.log, water=[{k: round(v, 2) if isinstance(v, float) else v for k, v in w.items()}
                                        for w in sorted(p.water, key=lambda w: -w["area"])[:6]], z0=round(p.z0, 2)),
                     indent=1))
