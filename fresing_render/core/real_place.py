"""From the map of a real place to the Outdoor tab's own pieces (task 0863a, study 0636). No Blender, no network.

``make(map, lat, lon, size, ground=…, cover=…)`` -> a ``Place``: a terrain (``core/terrain.py``) whose ground, paint, roads
(``core/roads.py``), lakes and rivers (``core/water.py``) and building pads are the same data the user makes by hand, the
buildings in one workshop (``core/workshop.py``), the plants in one scatter (``core/scatter.py``). There is no second
format: every piece can be moved, changed and taken off afterwards. What has no tool of its own yet is kept as plain
lists beside it: ``crossings``, ``bridges``, ``tunnels``, and ``left_out`` says what was not drawn, in words.

``facts`` = where every number came from: "map" (the map says it), "lanes" / "floors" (worked out from what it says) or
"guess" (from its class, ``core/real_tables.py``). A guess is always marked as one.

The order: heights -> waters -> streets -> buildings -> paint -> plants. x = east, y = north, metres from
the picked point; z = 0 is the ground at the picked point. Hand-over note: tasks/0863/PLACE-DATA.md.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np

from . import geo, place_outline
from . import mapdata as M
from . import rail_net as RN
from . import real_houses as H
from . import real_roads as PR
from . import real_shapes as P
from . import real_tables as TB
from . import real_water as PW
from . import scatter as S
from . import terrain as T
from . import water as W
from . import workshop as WS
from .words import plural, verb

ASK_FROM = 4.0                 # km²: from here on the user is warned (owner's choice: never a block)
NOTE_FROM = 1.0
HEAVY_FROM = 25.0
LAT_MOST = 85.0                 # degrees north or south: the maps of the world end there, and a square round a pole has no box
SIZE_MOST = 12_000.0           # m a side: more is no longer one flat map
FINE_TO = 4.0                  # km² with a ground point every metre; 2 m above
SPAN_MOST = 20.0               # m: cutoff for inferred spans only; a mapped bridge also spans a narrow river
STEEP = 0.78                   # rise per metre (38 degrees): steeper ground is rock
PORTS = {"port", "harbour", "industrial", "commercial", "depot", "works", "retail"}
NO_GARDEN = {"park", "pitch", "playground", "cemetery", "forest", "wood", "golf_course", "sports_centre", "allotments", "stadium",
             "parking", "school", "military", "aerodrome", "quarry", "landfill", "construction", "track"}      # task 1015a
SINK, SINK_LONG = 5.7, 96.0      # m a street goes down to a tunnel's mouth on level ground, and the way it needs (6 %)
JETTY = 7.0               # m: a pier narrower than this stands on piles, a wider one is a quay all round (task 1015a)


class PlaceError(ValueError):
    """A place that cannot be made, in one plain sentence."""


@dataclass
class Fact:
    """Where a number came from. ``piece`` = the road / river / building it belongs to, ``source`` = "map", "lanes",
    "floors" or "guess", ``thing`` = the map's own number of it."""
    piece: str
    what: str
    value: str
    source: str
    words: str
    thing: str = ""


@dataclass
class Tunnel:
    name: str
    points: tuple
    width: float
    rail: bool = False
    source: str = ""
    tags: dict = field(default_factory=dict)


@dataclass
class Raw:
    """What of the map ``core/place_extras.py`` still needs (task 1015a): lines and areas as they came, in metres, and a few
    masks on the terrain's points. Nothing of it is stored."""
    fences: list = field(default_factory=list)     # (what, tags, points, the map's number)
    quays: list = field(default_factory=list)      # (tags, points): lines the map calls a quay
    piers: list = field(default_factory=list)      # (tags, [rings]): piers drawn as an area, or a wide line's outline
    jetties: list = field(default_factory=list)    # (tags, points, width): narrow ones, on piles
    shores: list = field(default_factory=list)     # (points, closed): the edges of the waters
    strips: list = field(default_factory=list)     # (points, width, rail?): what is only painted
    rails: list = field(default_factory=list)      # (points, half): the railway's way
    houses: list = field(default_factory=list)     # ``real_houses.House``, their pads on the terrain
    tunnels: list = field(default_factory=list)    # (number in ``Place.tunnels``, which end 0 / 1, the street goes down?)
    works: object = None                           # rows x columns: port, industry, shops
    quay: object = None                            # … piers and quays
    kept: object = None                            # … parks, sports grounds, graves, woods: no garden there
    own: object = None                             # … number of the water, 0 = dry
    level: object = None                           # … that water's level, by number - 1
    removed_fences: set = field(default_factory=set)  # layer removals by map id, before clipping
    map: object = None                             # the map it was made from (``core/place_things.py``, task 1031b)
    relief: dict = field(default_factory=dict)
    walks: list = field(default_factory=list)
    drives: list = field(default_factory=list)
    under_walks: list = field(default_factory=list)


@dataclass
class Place:
    lat: float
    lon: float
    terrain: T.Terrain
    scatter: S.Scatter
    workshop: WS.Workshop
    zero: float = 0.0                              # metres above the sea of z = 0 (0 without heights)
    sea: float | None = None                       # the sea's level (z), when there is sea in the square
    water_areas: dict = field(default_factory=dict)        # lake id ("sea") -> m² of water the map gives it
    crossings: list = field(default_factory=list)
    bridges: list = field(default_factory=list)
    tunnels: list = field(default_factory=list)
    left_out: dict = field(default_factory=dict)   # words -> [count, metres]
    facts: list = field(default_factory=list)
    counts: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    credit: str = M.CREDIT
    credit_link: str = M.CREDIT_LINK
    date: str = ""
    seconds: dict = field(default_factory=dict)
    sea_points: object = None                      # rows x columns: where the terrain's points are sea (task 0863c), None = none
    rails: object = None                           # ``real_rails.Rails``: the tracks of ``make(…, rails=True)``
    sea_points: object = None                      # rows x columns: where the terrain's points are sea (task 0863c), None = none
    coast: object = None                           # the joined land and sea bed (``place_nl.Coast``), when it was given
    raw: Raw = field(default_factory=Raw)          # for ``core/place_extras.py``

    @property
    def guesses(self) -> int:
        return sum(f.source == "guess" for f in self.facts)

    def facts_of(self, piece: str) -> list:
        return [f for f in self.facts if f.piece == piece]

    def to_data(self) -> dict:
        """What a project stores of it – the Outdoor tab's own texts, nothing else."""
        return {"terrain": T.store_text(self.terrain), "scatter": self.scatter.to_data(),
                "workshop": WS.to_data(self.workshop)}


# ----------------------------------------------------------------------------------------------------- size and warning

def step_for(width: float, depth: float) -> float:
    return 1.0 if width * depth / 1e6 <= FINE_TO + 1e-9 else 2.0


def _checked(lat, lon, width, depth, step):
    try:
        width, depth = float(width), float(depth)
    except (TypeError, ValueError):
        raise PlaceError("A place needs a width and a depth in metres") from None
    if not (math.isfinite(width) and math.isfinite(depth)) or width < 50 or depth < 50:
        raise PlaceError("A place is at least 50 m x 50 m")
    if max(width, depth) > SIZE_MOST:
        raise PlaceError(f"A place is at most {SIZE_MOST / 1000:g} km a side: beyond that the earth is no longer flat enough")
    if step is None:
        step = step_for(width, depth)
    if step not in T.STEPS:
        raise PlaceError(f"Detail must be one of {', '.join(f'{s:g} m' for s in T.STEPS)}")
    try:
        loc = geo.Local(lat, lon)
    except (TypeError, ValueError) as e:
        raise PlaceError(str(e) or "This is no place on the earth") from None
    return loc, width, depth, step


def rect_of(width: float, depth: float, step: float | None = None) -> tuple:
    """(x0, y0, x1, y1) in metres round the picked point the terrain really covers (whole tiles, a little more than asked):
    what the map and the heights are asked for."""
    step = step or step_for(width, depth)
    t = T.TILE * step
    return (math.floor(-width / 2 / t) * t, math.floor(-depth / 2 / t) * t, math.ceil(width / 2 / t) * t,
            math.ceil(depth / 2 / t) * t)


def box_of(lat, lon, width: float, depth: float, step: float | None = None, margin: float = 30.0) -> tuple:
    """(south, west, north, east) in degrees to ask the map for: the terrain's rectangle and a little round it. Across the
    date line west is bigger than east, as the map service wants it."""
    loc, width, depth, step = _checked(lat, lon, width, depth, step)
    if abs(loc.lat0) > LAT_MOST:
        raise PlaceError(f"This is too near the {'North' if loc.lat0 > 0 else 'South'} Pole: the maps end at {LAT_MOST:g} degrees")
    x0, y0, x1, y1 = rect_of(width, depth, step)
    # its corners and the middle of its sides: far north a parallel bends, and the top's middle lies further north than its ends
    x, y = (g.ravel() for g in np.meshgrid([x0 - margin, 0.0, x1 + margin], [y0 - margin, 0.0, y1 + margin]))
    lats, lons = loc.ll(x, y)
    off = (lons - loc.lon0 + 180.0) % 360.0 - 180.0        # (round the date line: the west side's number is the bigger one)
    west, east = ((loc.lon0 + v + 180.0) % 360.0 - 180.0 for v in (float(off.min()), float(off.max())))
    return float(lats.min()), west, float(lats.max()), east


def size_words(width: float, depth: float, buildings: int | None = None, trees: int | None = None) -> tuple:
    """("none" | "note" | "warning", one line) for a square of this size, before anything is made. Never a block."""
    a = width * depth / 1e6
    step = step_for(width, depth)
    km = f"{width / 1000:.1f} km x {depth / 1000:.1f} km = {a:.1f} km²" if min(width, depth) >= 1000 else \
        f"{width:,.0f} m x {depth:,.0f} m = " + (f"{a * 100:.1f} hectares" if a < 0.095 else f"{a:.2f} km²")
    head = f"{km}, a ground point every {step:g} m"
    if a <= NOTE_FROM + 1e-9:
        return "none", head + "."
    if a < ASK_FROM - 1e-9:
        return "note", head + ". More things to draw: pictures take longer."
    text = head + (". Roads and quay edges look softer from near" if step > 1 else ". A lot to draw") + \
        "; a smaller square is sharper."
    if a >= HEAVY_FROM - 1e-9 or (buildings or 0) > 5000 or (trees or 0) > 500_000:
        have = [f"about {buildings:,} buildings"] if buildings else []
        have += [f"about {trees:,} trees"] if trees else []
        text += (" With " + " and ".join(have) + " it" if have else " A square this big") + \
            " needs several GB of memory and pictures take long."
    return "warning", text


# ------------------------------------------------------------------------------------------------------------ helpers

class _Names:
    def __init__(self):
        self.used: set = set()
        self.next: dict = {}

    def __call__(self, words: str, kind: str) -> str:
        words = " ".join(str(words or "").split())[:60]
        if words.startswith(("bld ", "yard ")) or words == "sea":      # what the building tools call their own pads
            words = f"The {words}"
        base = words or kind
        if words and base not in self.used:
            self.used.add(base)
            return base
        n = self.next.get(base, 1 if not words else 2)
        while f"{base} {n}" in self.used:
            n += 1
        self.next[base] = n + 1
        self.used.add(f"{base} {n}")
        return f"{base} {n}"


def _xy_all(m: M.MapData, loc) -> dict:
    """Every point of the map in metres, in one go: {id of a thing: [arrays, as ``Thing.arrays``]}."""
    arrays, where = [], []
    for th in m.things:
        for a in th.arrays():
            arrays.append(np.asarray(a, float).reshape(-1, 2))
            where.append(id(th))
    out: dict = {id(th): [] for th in m.things}
    if arrays:
        q = np.vstack(arrays)
        x, y = loc.xy(q[:, 0], q[:, 1])
        q = np.column_stack([x, y])
        at = 0
        for a, w in zip(arrays, where):
            out[w].append(q[at:at + len(a)])
            at += len(a)
    return out


def _meets(arrays, rect, by: float = 0.0) -> bool:
    lo = np.min([a.min(0) for a in arrays], 0)
    hi = np.max([a.max(0) for a in arrays], 0)
    return bool(lo[0] <= rect[2] + by and hi[0] >= rect[0] - by and lo[1] <= rect[3] + by and hi[1] >= rect[1] - by)


LOWEST, HIGHEST = -500.0, 9000.0        # m above the sea: a height outside is a hole in the file (-9999 …)


def _heights(ground, t: T.Terrain, notes: list) -> np.ndarray | None:
    if ground is None:
        return None
    z = np.asarray(getattr(ground, "z", ground), float)
    if z.shape != t.shape:
        raise PlaceError("These heights were read for another square")
    with np.errstate(invalid="ignore"):
        good = np.isfinite(z) & (z >= LOWEST) & (z <= HIGHEST)
    if good.all():
        return z
    if not good.any():
        raise PlaceError("These heights hold no numbers at all")
    notes.append(f"The heights have holes ({100.0 * (1 - good.mean()):.1f} % of the square): filled in from the ground round "
                 "them.")
    out = np.where(good, z, float(np.median(z[good])))
    todo = ~good
    for n in (3, 12, 48, 192):                             # from the rim inwards, each time from further away
        w = P.blur(good.astype(np.float64), n)
        use = todo & (w > 0.02)
        out[use] = P.blur(np.where(good, z, 0.0), n)[use] / w[use]
        todo &= ~use
        if not todo.any():
            break
    for n in (8,) * 12 + (2,) * 6:
        out[~good] = P.blur(out, n)[~good]
    return out


def _bare(z, cover_mask, step: float):
    """A surface model (roofs and tree tops are in it) under buildings and woods: the ground round them carried in."""
    if not cover_mask.any() or cover_mask.all():
        return z
    n = max(int(round(12.0 / step)), 1)
    free = P.grow(cover_mask, max(int(round(10.0 / step)), 1))
    if free.all():
        free = cover_mask
    out, todo = z.copy(), free.copy()
    known = ~free
    for k in (1, 4, 16):
        w = P.blur(known.astype(np.float64), n * k)
        v = P.blur(np.where(known, z, 0.0), n * k)
        use = todo & (w > 0.02)
        out[use] = np.minimum(v[use] / w[use], z[use])
        todo &= ~use
        if not todo.any():
            break
    return out


# ------------------------------------------------------------------------------------------------------- the whole place

def _why(e: Exception) -> str:
    """A fault in words: its own ones when it was made for people, else what kind of fault of the app it is."""
    return str(e) if isinstance(e, ValueError) else f"a fault in the app: {type(e).__name__}"


class _Maker:
    def __init__(self, m: M.MapData, lat, lon, width, depth, step, ground, cover, surface_model, grass, coast=None, rails=False,
                 country=None, prorail=None):
        self.m = m
        self.with_rails, self.country, self.tracks = rails, country, None
        self.prorail = prorail                             # ``place_prorail.Railway``: the Netherlands' own tracks
        self.loc, self.width, self.depth, step = _checked(lat, lon, width, depth, step)
        self.t = T.Terrain.new(self.width, self.depth, step, (0.0, 0.0))
        self.g = P.Grid.of(self.t)
        self.rect = self.g.rect
        self.names = _Names()
        self.place = Place(float(self.loc.lat0), float(self.loc.lon0), self.t, S.Scatter(), WS.Workshop(), date=m.date,
                           credit=m.credit)
        self.cover, self.surface_model, self.grass = cover, surface_model, grass
        self.ground = ground if coast is None else coast.z
        self.coast = self.place.coast = coast              # measured down to the sea bed: kept as it is
        self.on_street = self.gaps = 0                     # buildings that reach into a street; areas cut off inside
        self.clock = time.perf_counter()

    def tick(self, what: str) -> None:
        now = time.perf_counter()
        self.place.seconds[what] = round(now - self.clock, 3)
        self.clock = now

    def fact(self, piece, what, value, source, words, thing="") -> None:
        self.place.facts.append(Fact(piece, what, value, source, words, thing))

    def leave(self, words: str, n: int = 1, metres: float = 0.0) -> None:
        e = self.place.left_out.setdefault(words, [0, 0.0])
        e[0] += n
        e[1] += metres

    # ---- the map's things in metres, near the square ------------------------------------------------------------------
    def sort(self) -> None:
        xy = _xy_all(self.m, self.loc)
        self.through = {}
        self.by: dict = {k: [] for k in M.KINDS}
        for th in self.m.things:
            a = xy[id(th)]
            if not a or not _meets(a, self.rect, 5.0):
                continue
            if th.points is not None:
                cut = self.t.outline
                if cut and th.kind in ("road", "rail", "rail_old", "trees", "fence"):
                    pieces = list(place_outline.lines(cut, th, a[0]))
                    if th.kind == "road" and pieces and not np.all(cut.inside(*a[0].T)):
                        self.through[th.id] = a[0]
                    self.by[th.kind].extend(pieces)
                elif not cut or th.kind not in ("tree", "rail_point") or cut.inside(*a[0][0]):
                    self.by[th.kind].append((th, a[0]))
            else:
                self.by[th.kind].append((th, self.rings(th, a[:len(th.rings)], a[len(th.rings):])))
        features = [(th.what, a) for th,a in self.by["terrain"] if th.points is not None]
        self.place.raw.relief = dict(cliffs=[(a,None) for k,a in features if k == "cliff"],
                                     ridges=[a for k,a in features if k == "ridge"],
                                     peaks=[(*a[0],None) for k,a in features if k == "peak" and len(a)])
        if not any(self.by.values()):
            self.place.notes.append("The map holds nothing in this square.")

    def rings(self, th, rings, open_) -> list:
        """An area's outlines; pieces cut off at the edge of the map file are closed along the square's edge."""
        if not open_:
            return rings
        parts = []
        x0, y0, x1, y1 = self.rect
        e = 1e-6
        for p in open_:
            for q, _k in P.clip_line(p, self.rect):
                if len(q) < 2:
                    continue
                ends = [min(a[0] - x0, x1 - a[0], a[1] - y0, y1 - a[1]) <= e for a in (q[0], q[-1])]
                if all(ends):
                    parts.append(q)
                else:                                      # it ends inside the square: closed straight across
                    self.gaps += 1
                    if len(q) >= 3:
                        rings = rings + [q]
        return rings + P.close_on_border(parts, self.rect)

    # ---- heights ------------------------------------------------------------------------------------------------------
    def heights(self) -> None:
        z = _heights(self.ground, self.t, self.place.notes)
        self.built = np.zeros(self.g.shape, bool)
        for _th, rings in self.by["building"] + self.by["tank"]:
            rs, cs, k = P.fill(self.g, rings)
            self.built[rs, cs] |= k
        if z is None:
            self.h = np.zeros(self.g.shape)
            self.flat = True
            self.place.notes.append("No heights were given: the ground is level.")
        else:
            self.flat = False
            if self.surface_model:
                woods = self.built.copy()
                for th, rings in self.by["land"]:
                    if TB.LAND.get(th.what, (0, 0, 0, ""))[1] >= 0.8:
                        rs, cs, k = P.fill(self.g, rings)
                        woods[rs, cs] |= k
                z = _bare(z, woods, self.t.step)
            j, i = self.g.cell(0.0, 0.0)
            self.place.zero = float(z[j, i])
            self.h = z - self.place.zero
        self.h0 = self.h.copy()

    # ---- what the ground is: a code per point ---------------------------------------------------------------------------
    def land(self) -> None:
        self.codes = [(self.shares({"grass": 1.0}), 0.0, 0.0)]
        self.code_no: dict = {}
        self.code = np.zeros(self.g.shape, np.int32)
        if self.cover is not None:
            c = np.asarray(self.cover[0] if isinstance(self.cover, tuple) else self.cover)
            if c.shape != self.g.shape:
                raise PlaceError("This land cover was read for another square")
            for v in np.unique(c).tolist():
                if v in TB.COVER:
                    self.code[c == v] = self.code_of(("cover", v), *TB.COVER[v])
        self.town = np.zeros(self.g.shape, bool)
        self.port = np.zeros(self.g.shape, bool)
        self.no_garden = np.zeros(self.g.shape, bool)
        self.conifer = np.zeros(self.g.shape, bool)
        items = []
        for th, rings in self.by["land"]:
            size = sum(abs(P.area(r)) for r in rings)
            items.append((th.what not in TB.UNDER, -size, th.id, th, rings))
        items.sort(key=lambda e: e[:3])
        unknown: dict = {}
        self.fields = 0
        for _u, _s, _i, th, rings in items:
            if th.what in NO_GARDEN:
                rs, cs, k = P.fill(self.g, rings)
                self.no_garden[rs, cs] |= k
            row = TB.LAND.get(th.what)
            if row is None:
                unknown[th.what] = unknown.get(th.what, 0) + 1
                continue
            rs, cs, k = P.fill(self.g, rings)
            if not k.any():
                continue
            if th.what in TB.TOWN_LAND:
                self.town[rs, cs] |= k
            self.port[rs, cs] = np.where(k, th.what in PORTS, self.port[rs, cs])
            shares, trees, scrub, _words = row
            key = th.what
            if th.what == "farmland":
                f = _digits(th.id) * 7919 % 10_007 % len(TB.FIELDS)      # the same field, the same ground
                shares, key = TB.FIELDS[f], ("farmland", f)
                crop = th.tags.get("crop", "").strip()
                if crop and crop not in ("yes", "no", "unknown"):
                    self.fact("fields", "crop", crop, "map", "the crop named on the map", th.id)
                else:
                    self.fields += 1
            if shares is None:
                continue
            s = th.tags.get("surface", "")
            if TB.SURFACES.get(s) and trees < 0.2 and scrub < 0.2:
                shares, key = {TB.SURFACES[s]: 1.0}, ("surface", s, trees, scrub)
            self.code[rs, cs] = np.where(k, self.code_of(key, shares, trees, scrub), self.code[rs, cs])
            if trees >= 0.5:
                needle = th.tags.get("leaf_type") == "needleleaved" or th.tags.get("wood") == "coniferous"
                self.conifer[rs, cs] = np.where(k, needle, self.conifer[rs, cs])
        for what, n in sorted(unknown.items()):
            self.leave(f"land marked '{what}': no ground of its own", n)
        if self.fields:
            self.fact("fields", "ground", "grass or ploughed", "guess",
                      f"{plural(self.fields, 'field')} where the map does not say what grows")

    def shares(self, d: dict) -> np.ndarray:
        v = np.zeros(T.SLOTS)
        for k, w in d.items():
            v[PR.T_SLOTS[k]] += w
        return v / v.sum()

    def code_of(self, key, shares, trees: float = 0.0, scrub: float = 0.0) -> int:
        n = self.code_no.get(key)
        if n is None:
            n = self.code_no[key] = len(self.codes)
            self.codes.append((self.shares(shares), trees, scrub))
        return n

    # ---- quays and piers ----------------------------------------------------------------------------------------------
    def _open_water(self) -> bool:
        if self.cover is None:
            return False
        c = np.asarray(self.cover[0] if isinstance(self.cover, tuple) else self.cover)
        return bool(np.mean(c == 80) > 0.995)

    def quays(self) -> None:
        self.quay = np.zeros(self.g.shape, bool)
        raw = self.place.raw
        for th, a in self.by["quay"]:
            if isinstance(a, list):
                line = _thin(a) if th.what in ("pier", "jetty") else None
                if line is not None:                       # (as narrow as a jetty: on piles, the water goes on under it)
                    raw.jetties.append((th.tags, *line))
                    continue
                rs, cs, k = P.fill(self.g, a)
                self.quay[rs, cs] |= k
                raw.piers.append((th.tags, a))
                continue
            if th.what == "quay":
                raw.quays.append((th.tags, a))
                continue                                   # a quay's line is the edge of land: the water's outline has it
            v = PW.metres(th.tags.get("width"))
            wide = v or (TB.BREAKWATER_WIDTH if th.what in ("breakwater", "groyne") else TB.PIER_WIDTH)
            if th.what in ("pier", "jetty") and wide < JETTY:
                raw.jetties.append((th.tags, a, float(wide)))
                self.fact(self.names(th.tags.get("name", ""), th.what), "width", f"{wide:g} m", "map" if v else "guess",
                          "the map's width" if v else f"a {th.what}", th.id)
                continue
            self.quay |= np.isfinite(P.near(self.g, a[:-1], a[1:], max(wide / 2, 0.75 * self.t.step)))
            name = self.names(th.tags.get("name", ""), th.what)
            self.fact(name, "width", f"{wide:g} m", "map" if v else "guess", "the map's width" if v else f"a {th.what}", th.id)

    # ---- waters -------------------------------------------------------------------------------------------------------
    def waters(self) -> None:
        self.lines = []
        for th, p in self.by["river"]:
            if PR.is_tunnel(th.tags):
                self.leave("water in a pipe under the ground", 1, P.length(p))
                continue
            keys = [r if r is not None else ("p", round(float(q[0]), 2), round(float(q[1]), 2))
                    for r, q in zip(th.nodes, p)]
            self.lines.append((th, p, keys))
        coast = [q for _th, p in self.by["coast"] for q, _k in P.clip_line(p, self.rect)]
        sea_level = None if self.flat else -self.place.zero
        known = None
        if self.coast is not None:
            sea_level = self.coast.level - self.place.zero
            known = PW.Known(self.coast.sea, self.coast.measured, sea_level)
        elif not coast and not self.by["water"] and self._open_water():
            # no shore in the map and water all over in the land cover: a square out at sea (the map draws no sea)
            sea_level = sea_level or 0.0
            known = PW.Known(np.ones(self.g.shape, bool), np.zeros(self.g.shape, bool), sea_level)
            self.place.notes.append("This square lies in open water: the sea is drawn, its depth is a guess.")
        self.w = PW.make(self.g, self.h, [(th, r) for th, r in self.by["water"] if r], coast, self.lines, self.quay,
                         self.port, self.built, sea_level, self.place.notes, known)
        for n, b in enumerate(self.w.bodies):
            if b.sea:
                self.place.sea = b.level
                mine = self.w.own == n + 1
                self.place.sea_points = mine if self.place.sea_points is None else self.place.sea_points | mine
            else:
                b.id = self.names("", "lake")              # (a street may be called "lake 1")
            self.place.water_areas[b.id] = self.place.water_areas.get(b.id, 0.0) + b.area
            if b.sea and self.coast is not None:           # (measured: its facts come below, but for basins without soundings)
                dug = (self.w.own == n + 1) & ~self.coast.measured
                if dug.any():
                    self.fact(b.id, "depth where nothing was measured", f"{b.row.depth:g} m", "guess",
                              f"{dug.sum() * self.g.step ** 2:,.0f} m² of water by the map: {b.row.words} ({b.row.source})")
                continue
            if b.what != "sea" or b.sea:
                self.fact(b.id, "level", f"{b.level:+.2f} m", "guess" if self.flat else "heights", b.level_from,
                          b.things[0].id if b.things else "")
                self.fact(b.id, "depth", f"{b.row.depth:g} m", "guess", f"{b.row.words} ({b.row.source})",
                          b.things[0].id if b.things else "")
        if self.coast is not None:
            for what, value, source, words in self.coast.facts:
                self.fact("coast", what, value, source, words)
            self.place.notes += self.coast.notes
            self.place.credit = " · ".join([self.place.credit, *self.coast.credits])
        self.lift_quays()
        if self.w.small:
            self.leave(f"waters under {PW.SMALLEST:g} m²", self.w.small)

    def lift_quays(self) -> None:
        """Piers and quays stand over the water beside them."""
        q = self.quay & (self.w.own == 0)
        if not q.any() or not len(self.w.level):
            return
        lab, n = P.label(q)
        top = np.full(n + 1, -np.inf)
        own = self.w.own
        for a, b in ((np.s_[1:, :], np.s_[:-1, :]), (np.s_[:-1, :], np.s_[1:, :]), (np.s_[:, 1:], np.s_[:, :-1]),
                     (np.s_[:, :-1], np.s_[:, 1:])):
            k = (lab[a] > 0) & (own[b] > 0)
            np.maximum.at(top, lab[a][k], self.w.level[own[b][k] - 1])
        low = top[lab] + TB.QUAY_ABOVE
        up = q & (low > self.h)
        self.h[up] = low[up]
        self.w.dry[up] = low[up]

    # ---- streets ------------------------------------------------------------------------------------------------------
    # ---- railways: real tracks (task 0906a) -----------------------------------------------------------------------------
    def rails(self) -> None:
        """The map's railway lines as tracks (``core/real_rails.py``) with their heights. When that goes wrong the place is
        still made, with the lines' gravel as without them."""
        if not self.with_rails or not (self.by["rail"] or self.by["rail_old"] or self.prorail is not None and self.prorail.tracks):
            return
        from . import place_prorail as NL
        from . import real_rails as RR

        port = (lambda x, y: self.port[self.g.cell(x, y)]) if self.port.any() else None
        roads = self.by["road"]
        got = None
        if self.prorail is not None:                       # the Netherlands: ProRail's own in the map's place (task 0906c)
            try:
                lines, points, known, notes = NL.with_map(self.prorail, self.by["rail"], self.by["rail_point"], self.rect)
                if cut := self.t.outline:
                    # ProRail can supply lines absent from the fetched street map.
                    lines = [piece for th, p in lines for piece in place_outline.lines(cut, th, p, known.pieces)]
                    points = [(th, p) for th, p in points if len(p) and cut.inside(*np.vstack(p).mean(0)[:2])]
                    known.crossings = [c for c in known.crossings if cut.inside(*c[:2])]
                    known.turnouts = {k:v for k,v in known.turnouts.items() if cut.inside(*v[1][:2])}
                got = RR.make(lines, points, self.rect, self.loc.lat0, self.loc.lon0, self.country, port, roads, self.by["rail_old"],
                              known)
                self.place.notes += notes
            except Exception as e:                         # (the map has a railway too)
                self.place.warnings.append(f"ProRail's railway could not be drawn ({_why(e)}): the map's is.")
        try:
            got = got or RR.make(self.by["rail"], self.by["rail_point"], self.rect, self.loc.lat0, self.loc.lon0, self.country, port,
                                 roads, self.by["rail_old"])
        except Exception as e:                             # (a RailError in words; any other fault must not cost the place)
            self.place.warnings.append(f"The railway could not be drawn from this map ({_why(e)}): only its gravel bed is.")
            return
        self.tracks = got
        self.place.rails = got
        if got.given:
            self.place.credit = " · ".join([self.place.credit, f"Railways: {NL.CREDIT}"])
        self._rail_heights(False)

    def _rail_heights(self, trams: bool) -> None:
        from . import real_rail_heights as RH

        ground, water = self._dry, self._wet
        try:
            RH.lay(self.tracks, self._street_top if trams else ground, None if trams else water, trams,
                   None if self.flat else self.place.zero)
        except Exception as e:
            RH.taken_out(self.tracks)
            self.place.warnings.append(f"The railway's heights could not be worked out ({_why(e)}): its tracks lie level.")

    def _dry(self, x, y):
        return self.t._bilinear(self.w.dry, np.asarray(x, float), np.asarray(y, float))

    def _wet(self, x, y, streams: bool = False):
        """The water's level at places (nan: dry, or – without ``streams`` – one so small that a track runs over it as it is)."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        j, i = self.g.cell(x, y)
        own, wide = self.w.own[j, i], self.wide[j, i]
        z = np.full(x.shape, np.nan)
        for no in np.unique(own[own > 0]).tolist():
            z[own == no] = self.w.bodies[no - 1].level
        for no in np.unique(wide[wide > 0]).tolist():
            k = wide == no
            z[k] = self.w.rivers[no - 1].surface(x[k], y[k])
        for r in self.w.rivers if streams else ():
            q = r._P()
            k = np.isnan(z) & (np.abs(x - q[:, 0].mean()) < np.ptp(q[:, 0]) + r.width) & \
                (np.abs(y - q[:, 1].mean()) < np.ptp(q[:, 1]) + r.width)
            if k.any():
                k[k] = np.abs(r.flow(x[k], y[k])[1]) <= 0.5 * r.width
                z[k] = r.surface(x[k], y[k])
        return z

    def _street_top(self, x, y):
        """The ground with the streets on it: what a tram's rails lie in."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        z = self._dry(x, y)
        done = np.zeros(x.shape, bool)
        for r in self.net.roads:
            x0, y0, x1, y1 = r.bounds()
            k = np.nonzero((x >= x0) & (x <= x1) & (y >= y0) & (y <= y1) & ~done)[0]
            if not len(k):
                continue
            s, o, past, _n = r.locate(x[k], y[k], far=1e9)
            on = (np.abs(o) <= r.half) & (past < 0.5)
            z[k[on]] = r.z_centre(s[on]) - np.abs(o[on]) * r.camber_at(s[on]) * 0.5
            done[k[on]] = True
        return z

    def _rail_top(self, at) -> float | None:
        if self.tracks is None:
            return None
        from . import real_rail_heights as RH

        return RH.above(self.tracks, float(at[0]), float(at[1]))

    def _meet_rails(self) -> None:
        """The streets get a point with its height wherever the tracks ask for one."""
        ways: dict = {}
        for w in self.streets:
            ways.setdefault(w.id, []).append(w)
        for n, (road, at, z) in enumerate(self.tracks.pins):
            q = np.array(at)
            best = None
            for w in ways.get(road, ()):
                a, b = w.p[:-1], w.p[1:]
                d = b - a
                f = np.clip(((q - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0.0, 1.0)
                off = ((a + f[:, None] * d - q) ** 2).sum(1)
                i = int(off.argmin())
                if off[i] < 1.0 and (best is None or off[i] < best[0]):
                    best = (float(off[i]), w, i, float(f[i]))
            if best is None:
                continue
            _off, w, i, _f = best
            for k in (i, i + 1):                           # on a point of its own already?
                if ((w.p[k] - q) ** 2).sum() < 0.01:
                    w.pin[w.keys[k]] = z
                    break
            else:
                key = ("rail", n)
                w.p = np.insert(w.p, i + 1, q, 0)
                w.keys = [*w.keys[:i + 1], key, *w.keys[i + 1:]]
                w.pin[key] = z

    def _rail_told(self) -> None:
        """What the railway has to say, into the place's own lists."""
        r, pl = self.tracks, self.place
        for f in r.facts:
            pl.facts.append(Fact(*f))
        for words, (n, m) in r.left_out.items():
            self.leave(words, n, m)
        for name, p, wide in r.tunnels:
            pl.tunnels.append(Tunnel(name, tuple(map(tuple, np.asarray(p).tolist())), wide, True))
        for i, a, b, over, levels in r.bridges:
            t = r.worked.tracks[i]
            p = t.line.at(np.linspace(a, b, max(2, math.ceil((b - a) / 10.0) + 1)))[0]
            pl.bridges.append(PR.Bridge(self.names("", "railway bridge"), t.track.name, tuple(map(tuple, p.tolist())), 4.5, levels,
                                        over, True))
        pl.notes += [n for n in r.notes if n not in pl.notes]

    def ways(self) -> None:
        """The streets inside the square, cut at bridges and tunnels: ``self.streets`` (roads of their own) and
        ``self.strips`` (painted: paths, driveways, rails)."""
        self.streets, self.strips = [], []
        self.tunnel_keys = []
        spans, rails, under = [], [], []
        for th, p in self.by["road"] + self.by["rail"]:
            rail = th.kind == "rail"
            if rail and self.tracks is not None and (PR.is_tunnel(th.tags) or th.what == "subway" and PR.layer_of(th.tags) < 0
                                                     or PR.is_bridge(th.tags)):
                continue                                   # (its tracks have their own bridges and tunnels)
            for q, own in P.clip_line(p, self.rect):
                if len(q) < 2 or P.length(q) < 0.5:
                    continue
                keys = [(th.nodes[k] if th.nodes[k] is not None else ("p", round(float(a[0]), 2), round(float(a[1]), 2)))
                        if k >= 0 else ("edge", round(float(a[0]), 2), round(float(a[1]), 2)) for k, a in zip(own, q)]
                if len(set(keys)) < 2:
                    continue
                if PR.is_tunnel(th.tags) or th.what == "subway" and PR.layer_of(th.tags) < 0:
                    wide = 4.0 if rail else PR.way_of(th, q, keys, False).width
                    self.tunnel_keys.append((keys[0], keys[-1]) if not rail and PR.way_of(th, q, keys, False).row.kind else (None, None))
                    self.place.tunnels.append(Tunnel(th.tags.get("name", ""), tuple(map(tuple, q.tolist())), wide, rail, th.id, th.tags))
                    self.leave("tunnels", 1, P.length(q))
                    continue
                if rail:
                    e = [th, q, keys, None]
                    rails.append(e)
                else:
                    j, i = self.g.cell(q[:, 0], q[:, 1])
                    way = PR.way_of(th, q, keys, bool(self.town[j, i].mean() > 0.5))
                    if way.what == "service" and th.tags.get("service") in TB.PAINTED_SERVICE:
                        if way.width_from == "guess":
                            way.width = TB.PAINTED_SERVICE[th.tags["service"]]
                        e = [th, q, keys, way]
                        way.row = TB.RoadRow(1, way.width, "", "", way.slot, "a driveway or parking lane", "study")
                    else:
                        e = [th, q, keys, way]
                (spans if PR.is_bridge(th.tags) else under).append(e)
        self.bridges(spans, under)
        self.sink(under)
        for th, q, keys, way in under + self.kept_spans:
            if way is None and self.tracks is not None:
                continue
            if way is None:
                self.strips.append((th, q, 3.2, "gravel", True))
            elif not way.row.kind:
                self.strips.append((th, q, way.width, way.slot, False))
                if th.what in ("path", "steps", "footway", "cycleway", "bridleway", "pedestrian"):
                    self.place.raw.walks.append((th.id, q, th.tags, way.width))
                if th.tags.get("service") == "driveway":
                    self.place.raw.drives.append((th.id, q, th.tags, way.width))
            else:
                self.streets.append(way)
        if self.tracks is not None:
            self._meet_rails()
        metres = sum(P.length(q) for _t, q, _w, _s, rail in self.strips if rail)
        if metres:
            self.leave("the rails themselves (their gravel bed is drawn)", len(rails), metres)

    def sink(self, under: list) -> None:
        """Task 1015a: which ends of the tunnels get a mouth. In a hillside the street runs on as it is; on level ground it goes
        down to it, where the way before it is long enough and nothing stands or crosses beside it."""
        ends: dict = {}
        for w in [e[3] for e in under if e[3] is not None and e[3].row.kind]:
            for k in range(len(w.keys)):
                ends.setdefault(w.keys[k], []).append((w, k))
        dry = self.w.dry
        lines = [q for _t, q, _k, _w in under]
        A, B = P.segments_of(lines, False)
        homes = [r for _th, rings in self.by["building"] for r in rings if len(r) > 2]
        spots = np.vstack([np.vstack([r, r.mean(0)[None]]) for r in homes]) if homes else np.zeros((0, 2))
        for n, tun in enumerate(self.place.tunnels):
            if tun.rail:
                continue
            q = np.array(tun.points)
            for e in (0, 1):
                key = self.tunnel_keys[n][e]
                here = ends.get(key, [])
                if len(here) != 1 or here[0][1] not in (0, len(here[0][0].keys) - 1):
                    continue
                p = q if e == 0 else q[::-1]
                at = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
                v = np.arange(0.0, min(at[-1], 24.0), 1.0)
                z = self._dry(np.interp(v, at, p[:, 0]), np.interp(v, at, p[:, 1]))
                if len(z) > 6 and float(z[3:].max() - z[0]) >= 3.5:
                    self.place.raw.tunnels.append((n, e, False))
                    continue
                way, k = here[0]
                run = way.p if k == 0 else way.p[::-1]
                keys = way.keys if k == 0 else way.keys[::-1]
                long = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(run, axis=0).T))])
                first = next((j for j in range(1, len(run)) if len(ends[keys[j]]) > 1), len(run) - 1)
                if long[first] < SINK_LONG + 12.0 or at[-1] < 12.0:
                    continue
                v = np.arange(4.0, SINK_LONG, 4.0)
                c = np.column_stack([np.interp(v, long, run[:, i]) for i in (0, 1)])
                if len(spots) and float(((spots[:, None] - c[None]) ** 2).sum(2).min()) < (way.width / 2 + 13.0) ** 2:
                    continue
                ii, jj, _u, _w = P.crossings(c[:-1], c[1:], A, B)
                own = {(float(x), float(y)) for x, y in run}
                mine = {i for i, (a, b) in enumerate(zip(A, B)) if (float(a[0]), float(a[1])) in own
                        and (float(b[0]), float(b[1])) in own}
                if any(int(j) not in mine for j in jj):
                    continue
                j, i = self.g.cell(c[:, 0], c[:, 1])
                if (self.w.own[j, i] > 0).any():
                    continue
                j, i = self.g.cell(run[0, 0], run[0, 1])
                way.pin[key] = float(dry[j, i]) - SINK
                self.place.raw.tunnels.append((n, e, True))

    def bridges(self, spans: list, under: list) -> None:
        """Leave the span open for a deck where there is something to cross."""
        self.kept_spans = []
        if not spans:
            return
        # bridges that carry on in each other are one
        root = list(range(len(spans)))

        def find(a):
            while root[a] != a:
                a = root[a]
            return a

        ends: dict = {}
        for k, (_th, _q, keys, _w) in enumerate(spans):
            for key in (keys[0], keys[-1]):
                if key in ends:
                    root[find(k)] = find(ends[key])
                else:
                    ends[key] = k
        groups: dict = {}
        for k in range(len(spans)):
            groups.setdefault(find(k), []).append(k)
        A, B, owner = [], [], []
        streets = {w.name for _, _, _, w in under if w is not None}
        everything = under + spans
        for n, (_th, q, _k, _w) in enumerate(everything):
            A.append(q[:-1])
            B.append(q[1:])
            owner.append(np.full(len(q) - 1, n))
        A, B, owner = np.vstack(A), np.vstack(B), np.concatenate(owner)
        deck: dict = {}
        order = sorted(groups.values(), key=lambda g: (min(PR.layer_of(spans[k][0].tags) for k in g), g[0]))
        for group in order:
            mine = {len(under) + k for k in group}
            need, over = -math.inf, set()
            for k in group:
                th, q, keys, way = spans[k]
                layer = PR.layer_of(th.tags) or 1
                x0, y0 = q.min(0)
                x1, y1 = q.max(0)
                lo, hi = np.minimum(A, B), np.maximum(A, B)
                near = np.nonzero((lo[:, 0] <= x1) & (hi[:, 0] >= x0) & (lo[:, 1] <= y1) & (hi[:, 1] >= y0))[0]
                near = near[~np.isin(owner[near], list(mine))]
                if len(near):
                    n0, n1 = len(q) - 1, len(near)
                    ii, jj = np.repeat(np.arange(n0), n1), np.tile(near, n0)
                    r, s, d = q[ii + 1] - q[ii], B[jj] - A[jj], A[jj] - q[ii]
                    den = r[:, 0] * s[:, 1] - r[:, 1] * s[:, 0]
                    with np.errstate(divide="ignore", invalid="ignore"):
                        u = (d[:, 0] * s[:, 1] - d[:, 1] * s[:, 0]) / den
                        v = (d[:, 0] * r[:, 1] - d[:, 1] * r[:, 0]) / den
                    for h in np.nonzero((np.abs(den) > 1e-9) & (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1))[0].tolist():
                        other = everything[owner[jj[h]]]
                        ol = PR.layer_of(other[0].tags)
                        spanned = owner[jj[h]] >= len(under)
                        at = q[ii[h]] + u[h] * r[h]
                        if (ol or (1 if spanned else 0)) >= layer or any(      # (where they meet they do not cross)
                                ((q[keys.index(c)] - at) ** 2).sum() < 1.0 for c in set(other[2]) & set(keys)):
                            continue
                        j, i = self.g.cell(at[0], at[1])
                        z = deck.get(int(owner[jj[h]]), float(self.w.dry[j, i]))
                        if other[3] is None and self.tracks is not None:
                            z = max(z, self._rail_top(at) or z)
                        what = "rail" if other[3] is None else "road"
                        over.add("a railway" if other[3] is None else
                                 "a path" if not other[3].row.kind else other[3].name or "a street")
                        need = max(need, z + TB.BRIDGE_CLEAR[what])
                a, b = P.cut_segments(q[:-1], q[1:], self.t.step)
                m = np.vstack([a, b[-1:]])
                j, i = self.g.cell(m[:, 0], m[:, 1])
                wet = np.unique(self.w.own[j, i])
                for no in wet[wet > 0].tolist():
                    b_ = self.w.bodies[no - 1]
                    over.add(b_.row.words if not b_.things else b_.things[0].tags.get("name") or b_.row.words)
                    need = max(need, b_.level + TB.BRIDGE_CLEAR["water"])
                # A layer alone is weak evidence. For an explicit bridge check the actual channel too, without
                # changing the wide-water mask shared with the railways or rasterising every small stream.
                if th.tags.get("bridge", "no") not in ("no", ""):
                    for river in self.w.rivers:
                        if river.width >= SPAN_MOST:
                            continue
                        left, bottom, right, top = river.bounds()
                        if x1 < left or x0 > right or y1 < bottom or y0 > top:
                            continue
                        d, _, _, level = river._sn(m[:, 0], m[:, 1], river.width / 2)
                        hit = d <= river.width / 2
                        if hit.any():
                            over.add(river.id)
                            need = max(need, float(level[hit].max()) + TB.BRIDGE_CLEAR["water"])
                for no in np.unique(self.wide[j, i]).tolist():
                    if no:
                        over.add(self.w.rivers[no - 1].id)
                        need = max(need, float(self.w.rivers[no - 1].surface(m[:, 0], m[:, 1]).max())
                                   + TB.BRIDGE_CLEAR["water"])
            if not over:
                self.kept_spans += [spans[k] for k in group]
                continue
            for k in group:
                th, q, keys, way = spans[k]
                j, i = self.g.cell(q[[0, -1], 0], q[[0, -1], 1])
                lv = np.maximum(self.w.dry[j, i], need)
                deck[len(under) + k] = float(lv.max())
                wide = way.width if way is not None else 4.5
                # A bridge segment often repeats the road name. Leave that id for the editable approach.
                label = th.tags.get("bridge:name") or th.tags.get("name", "")
                name = self.names(f"{label} bridge" if label in streets and label else label, "bridge")
                self.place.bridges.append(PR.Bridge(name, th.tags.get("name", ""), tuple(map(tuple, q.tolist())), wide,
                                                    (float(lv[0]), float(lv[1])), ", ".join(sorted(over)), way is None,
                                                    way is not None and not way.row.kind))
                self.fact(name, "height", f"{lv.max():+.1f} m", "guess", "the clear height a bridge needs over "
                          + ", ".join(sorted(over)), th.id)
                for key, z in ((keys[0], float(lv[0])), (keys[-1], float(lv[1]))):
                    for _th, _q, ks, w in under:
                        if w is not None and w.row.kind and key in ks:
                            w.pin[key] = max(z, w.pin.get(key, -math.inf))

    def roads(self) -> None:
        self.t.base = self.h.astype(np.float32)
        self.net = PR.lay(self.t, self.w.dry, self.streets, self.fact, self.names, close=self.close_roads)
        self.place.crossings = self.net.crossings
        for why, (n, m) in self.net.dropped.items():
            self.leave(f"streets {why}", n, m)
        n = max(self.net.loose, len(self.net.crossed))
        if n:
            at = f" (at {self.net.crossed[0][0]:.0f}, {self.net.crossed[0][1]:.0f})" if self.net.crossed else ""
            self.place.notes.append(f"At {plural(n, 'place')} streets lie on each other without being joined{at}: they meet at "
                                    "too sharp an angle, or too near another crossing.")
        low = []
        for b in self.place.bridges:                       # does the street reach the deck?
            for p, z in ((b.points[0], b.levels[0]), (b.points[-1], b.levels[1])):
                for r in self.net.roads:
                    x0, y0, x1, y1 = r.bounds()
                    if x0 <= p[0] <= x1 and y0 <= p[1] <= y1:
                        s, o, past, _n = r.locate(np.array([p[0]]), np.array([p[1]]), far=1e9)
                        if abs(float(o[0])) <= r.half and float(past[0]) < 0.5:
                            d = float(z - r.z_centre(s)[0])
                            if abs(d) > 0.3 and not b.rail:
                                low.append((round(abs(d), 1), b.id))
        if low:
            d, name = max(low)
            self.place.warnings.append(f"The street at {plural(len({n for _d, n in low}), 'bridge')} does not reach the deck: "
                                       f"its ramp in the map is too short (most at '{name}': {d:.1f} m).")

        if self.tracks is not None:
            self._rail_heights(True)

    def rivers(self) -> None:
        h = self.w.dry.copy()
        PW.rivers(self.t, self.g, h, self.w, self.lines, self.fact, self.names)
        for why, (n, m) in self.w.dropped.items():
            self.leave(why, n, m)
        self.h += h - self.w.dry                           # (the ditches cut into the ground)
        self.wide = np.zeros(self.g.shape, np.int32)       # rivers too wide for a road to span as it is
        for k, r in enumerate(self.w.rivers):
            if r.width >= SPAN_MOST:
                q = r._P()
                self.wide[np.isfinite(P.near(self.g, q[:-1], q[1:], r.width / 2))] = k + 1
        if self.w.ditches:
            self.place.notes.append(f"{self.w.ditches} ditches and small streams ({self.w.ditch_m:,.0f} m) are cut into the "
                                    "ground without water of their own.")

    # ---- onto the terrain -----------------------------------------------------------------------------------------------
    def stamps(self) -> None:
        t = self.t
        t.base[:] = self.h
        lakes = []
        for k, b in enumerate(self.w.bodies):
            if b.sea:
                continue
            j, i = self._seed(k + 1)
            lakes.append(W.Lake(id=b.id, seed=(t.origin[0] + i * t.step, t.origin[1] + j * t.step), level=float(b.level)))
        t.stamps = list(self.net.roads)
        for st in lakes + self.w.rivers:
            T._checked(st)
        t.stamps += lakes + self.w.rivers
        if self.tracks is not None:
            self._rail_told()
            if self.tracks.worked.tracks:
                from . import rail_bed as RB

                bed = RB.Rails(net=RN.to_text(self.tracks.net), open=tuple(self.tracks.open))
                bed._ready(self.tracks.worked)
                T._checked(bed)
                t.stamps.append(bed)
                bed.on_ground(t)

    def _seed(self, no: int):
        """The deepest point of a body's bed."""
        if not hasattr(self, "_seeds"):
            o = self.w.own.ravel()
            idx = np.nonzero(o)[0]
            k = np.lexsort((self.h.ravel()[idx], o[idx]))
            idx = idx[k]
            first = np.searchsorted(o[idx], np.arange(1, len(self.w.bodies) + 1))
            self._seeds = idx[first]
        return divmod(int(self._seeds[no - 1]), self.g.shape[1])

    # ---- buildings ----------------------------------------------------------------------------------------------------
    def houses(self) -> None:
        self.hs = H.outlines(self.by["building"] + self.by["tank"], self.rect, self.t.outline)
        for n, h in enumerate(self.hs.each):
            h.id = f"r{n + 1}"
        self.levels()
        real = {}
        if self.roofs is not None:                         # their true roofs (task 0863f)
            from . import place_nl_houses
            real = place_nl_houses.fit(self.hs.each, self.roofs, self.place.zero)
        H.build(self.hs, self.place.workshop, self.t.step, self.names)
        for h in self.hs.each:
            H.height_facts(h, self.fact)
            if h.how == "box":
                self.fact(h.name, "outline", "a rectangle", "guess", "its outline in the map is no closed simple shape or has "
                          "too many corners", h.thing.id)
        if real:
            real["read"] = self.place.counts["roofs"] = sum(bool(h.fits) for h in self.hs.each)
            self.place.notes += place_nl_houses.words(real)
        for why, n in self.hs.dropped.items():
            self.leave(f"buildings {why}", n)
        self.t.stamps += self.hs.stamps
        for st in self.hs.stamps:
            st.on_ground(self.t)                            # task 0834i: they leave the roads' own strip alone

    def levels(self) -> None:
        """Each building's floor: the ground under it; beside a street the street's own height; a row of houses that touch
        on one level where the ground allows it."""
        houses = self.hs.each
        if not houses:
            return
        ground = self.w.dry
        g, edge, road_z = self.g, np.full(self.g.shape, np.inf, np.float32), np.zeros(self.g.shape, np.float32)
        by_half: dict = {}
        for r in self.net.roads:
            by_half.setdefault(round(r.outer, 1), []).append(r)
        for half, roads in sorted(by_half.items()):
            A, B, za, zb = [], [], [], []
            for r in roads:
                ln = r.line()
                s = np.linspace(0.0, ln.length, max(int(ln.length / 8.0), 1) + 1)
                xy = np.column_stack([np.interp(s, ln.s, ln.xy[:, 0]), np.interp(s, ln.s, ln.xy[:, 1])])
                z = r.z_centre(s)
                A.append(xy[:-1])
                B.append(xy[1:])
                za.append(z[:-1])
                zb.append(z[1:])
            d, z = P.near(g, np.vstack(A), np.vstack(B), half + H.NEAR_ROAD, (np.concatenate(za), np.concatenate(zb)))
            d = d - half
            k = d < edge
            edge[k], road_z[k] = d[k], z[k]
        on_street = 0
        for h in houses:
            rs, cs, k = P.fill(g, [h.ring])
            if k.any():
                lv = float(np.median(ground[rs, cs][k]))
            else:
                c = h.ring.mean(0)
                j, i = g.cell(c[0], c[1])
                lv = float(ground[j, i])
            h.under = lv
            a, b = P.cut_segments(h.ring, np.roll(h.ring, -1, 0), 2.0)
            j, i = g.cell(a[:, 0], a[:, 1])
            e = edge[j, i]
            q = np.isfinite(e)
            if q.any():
                lv = float(road_z[j, i][q].min()) + 0.1
                on_street += bool(e.min() < -1.0)
            for no in self._water_near(h.ring):            # its pad never cuts the bank of the water beside it
                h.least = max(h.least, self.w.bodies[no - 1].level + TB.BANK_ABOVE)
            lv = max(lv, h.least)
            h.level = lv + 0.05
        self.on_street = on_street
        lo = np.array([h.ring.min(0) for h in houses]) - 0.4
        hi = np.array([h.ring.max(0) for h in houses]) + 0.4
        root = list(range(len(houses)))

        def find(a):
            while root[a] != a:
                root[a] = root[root[a]]
                a = root[a]
            return a

        for a, b in P.close_pairs(lo, hi, 30.0).tolist():
            if abs(houses[a].level - houses[b].level) < 0.4 and not P.apart(houses[a].ring, houses[b].ring, 0.5):
                root[find(b)] = find(a)
        rows: dict = {}
        for k in range(len(houses)):
            rows.setdefault(find(k), []).append(houses[k])
        for row in rows.values():
            if len(row) > 1 and max(h.level for h in row) - min(h.level for h in row) < 1.0:
                m = sum(h.level for h in row) / len(row)
                for h in row:
                    h.level = m
        for h in houses:
            h.level = round(h.level, 2)

    def _water_near(self, ring, by: float = 8.0) -> list:
        g = self.g
        x0, y0 = ring.min(0) - by
        x1, y1 = ring.max(0) + by
        j, i = g.cell(np.array([x0, x1]), np.array([y0, y1]))
        v = self.w.own[j[0]:j[1] + 1, i[0]:i[1] + 1]
        return [n for n in np.unique(v).tolist() if n] if v.any() else []

    # ---- paint and plants -----------------------------------------------------------------------------------------------
    def paint(self) -> None:
        g, t = self.g, self.t
        self.code[self.quay] = self.code_of("quay", {"concrete": 1.0})
        if self.through:
            # Beyond the cut only the distant colour continues. No road
            # objects, openings, lamps or driving surface in the far land.
            outside = t.outside()
            strips = [(w.id, w.width, w.slot) for w in self.streets]
            strips += [(th.id, wide, slot) for th, _, wide, slot, _ in self.strips]
            by_surface = {}
            for key, width, slot in strips:
                if key in self.through:
                    by_surface.setdefault((round(width, 1), slot), []).append(self.through.pop(key))
            for (width, slot), lines in by_surface.items():
                a = np.vstack([line[:-1] for line in lines])
                b = np.vstack([line[1:] for line in lines])
                near = P.near(g, a, b, max(width/2, .71*t.step))
                self.code[outside & np.isfinite(near)] = self.code_of(("strip", slot), {slot: 1.0})
        tread = None
        before = self.code.copy() if self.place.raw.walks else None
        for rail, slot, wide, A, B in self._strip_groups():
            # Even a diagonal path between grid points needs the nearest vertices on its own surface.
            half = max(wide / 2, (0.6 if rail else 0.71) * t.step)
            d = P.near(g, A, B, half)
            self.code[np.isfinite(d)] = self.code_of(("strip", slot), {slot: 1.0})
            if not rail:
                if tread is None:
                    tread = np.zeros(g.shape, bool)
                tread |= d <= max(0.71 * t.step, half - 0.5 * t.step)
        if len(self.w.bodies):
            sandy = np.array([b.what in ("sea", "lake", "lagoon", "tidal_channel") for b in self.w.bodies])
            wet = self.w.own > 0
            self.code[wet] = np.where(sandy[self.w.own[wet] - 1], self.code_of("bed s", {"sand": 1.0}),
                                      self.code_of("bed m", {"mud": 0.7, "gravel": 0.3}))
        if not self.flat:
            gy, gx = np.gradient(self.h0, t.step)
            green = np.array([s[PR.T_SLOTS["grass"]] >= 0.3 for s, _a, _b in self.codes])
            self.code[(gx * gx + gy * gy > STEEP ** 2) & green[self.code]] = self.code_of("steep", {"rock": 1.0})
        table = np.array([s for s, _a, _b in self.codes], np.float32)
        if before is not None:
            saved = np.zeros(g.shape, bool)
            for _, line, _, width in self.place.raw.walks:
                radius = max(.71*t.step, width/2)
                win = t.window(*(line.min(0)-radius), *(line.max(0)+radius))
                if win is None:
                    continue
                y,x = win
                small = P.Grid((t.origin[0]+x.start*t.step,t.origin[1]+y.start*t.step),t.step,saved[win].shape)
                saved[win] |= np.isfinite(P.near(small, line[:-1], line[1:], radius))
            cells = np.nonzero(saved & (before != self.code) & (self.w.own == 0))
            self.place.raw.under_walks.append((cells, table[before[cells]].T))
        total = np.zeros(g.shape, np.float32)
        for k in range(T.SLOTS):
            v = table[:, k]
            if not v.any():
                t.paint[k] = 0.0
                continue
            t.paint[k] = P.blur(v[self.code], 1, 1)
            if tread is not None:
                t.paint[k, tread] = v[self.code[tread]]
            total += t.paint[k]
        t.paint /= np.maximum(total, 1e-6)

    def _strip_groups(self):
        groups: dict = {}
        for _th, q, wide, slot, rail in self.strips:
            e = groups.setdefault((rail, slot, round(wide, 1)), [[], []])
            e[0].append(q[:-1])
            e[1].append(q[1:])
        for (rail, slot, wide), (A, B) in sorted(groups.items()):
            yield rail, slot, wide, np.vstack(A), np.vstack(B)

    def _paving(self):
        """Unblurred paving and strips, including the vertices that feed the faces along their edges."""
        hard = np.array([s[PR.T_SLOTS["asphalt"]] + s[PR.T_SLOTS["concrete"]] >= 0.5 for s, _, _ in self.codes])
        for key, n in self.code_no.items():
            if isinstance(key, tuple) and key[0] == "strip" and key[1] != "grass":
                hard[n] = True
        mask = hard[self.code]
        # Expand by one vertex in both directions. A diagonal path touches the opposite corner too.
        for axis in (0, 1):
            a = np.moveaxis(mask, axis, 0)
            both = a[1:] | a[:-1]
            a[1:] |= both
            a[:-1] |= both
        return mask

    def _mow_roads(self, grass):
        """A street's painted ground stops 60 cm inside its walk. Follow the actual ribbon instead."""
        t = self.t
        for road in self.net.roads:
            if road.surface != "ribbon":
                continue
            win = t.window(*road.bounds(), pad=1)
            if win is None:
                continue
            xy = road.line().xy
            tol = 0.1 * t.step
            q = xy[P.simplify(xy, tol)]
            grid = P.Grid(t.win_rect(win)[:2], t.step, grass[win].shape)
            reach = road.edge + tol + math.sqrt(2) * t.step
            grass[win][np.isfinite(P.near(grid, q[:-1], q[1:], reach))] = 0.0

    def plants(self) -> None:
        t, g, sc = self.t, self.g, self.place.scatter
        trees = np.array([a for _s, a, _b in self.codes], np.float32)[self.code]
        scrub = np.array([b for _s, _a, b in self.codes], np.float32)[self.code]
        dry = self.w.own == 0
        for th, p in self.by["fence"]:
            self.place.raw.fences.append((th.what, th.tags, p, th.id))      # (``core/place_extras.py`` puts them up)
        singles, spots = self.single_trees()
        jobs = [("woods", "broadleaf", "Trees", P.blur(trees * (dry & ~self.conifer), 1, 1)),
                ("conifers", "conifer", "Conifers", P.blur(trees * (dry & self.conifer), 1, 1)),
                ("scrub", "bush", "Bushes", P.blur(scrub * dry, 1, 1)),
                ("trees", "broadleaf", "Single trees", singles)]
        if self.grass or self.grass is None and self.width * self.depth <= 1.0e6 + 1:
            grass = dry.astype(np.float32)
            self._mow_roads(grass)
            jobs.append(("grass", "grass", "Grass", grass))
        if spots is not None and spots.any():              # a tree in a paved street stands in a spot of open ground
            t.paint[:, spots] = 0.0
            t.paint[0, spots] = 1.0
        t.refresh_all()
        self.hold_water()
        paving = self._paving()
        for n, (lid, kind, name, a) in enumerate(jobs):
            if a is not None and lid != "trees":           # keep individually mapped trees in their open spots
                a[paving] = 0.0
            if a is None or not a.any():
                continue
            ly = S.Layer(lid, kind, seed=n + 1, name=name)
            t.channels[ly.channel] = T.snap_channel(np.clip(a, 0.0, 1.0)).astype(np.float32)
            sc.layers.append(ly)
            sc.tiles[lid] = {}
        sc.update(t, None)

    def hold_water(self) -> None:
        """The lakes as the app fills them, with the streets, rivers and pads in place: one that runs out over the land is
        lowered until it stays in its bed, one a street cuts in two gets its other half."""
        t, w = self.t, self.w
        lakes = {s.id: s for s in t.stamps if s.KIND == "lake"}
        for k, b in enumerate(w.bodies):
            st = lakes.get(b.id)
            if st is None:
                continue
            r0, r1, c0, c1 = b.win
            mine = w.own[r0:r1, c0:c1] == k + 1
            h = t.h[r0:r1, c0:c1]
            by, down = 0.1, 0.0
            while True:
                wet = W._lake(t, st)[0]
                over = float(wet.wet.sum()) * t.step ** 2 - b.area
                if over <= 0.2 * b.area + 30.0:
                    break
                down += by
                by *= 1.5
                if down > max(b.row.depth, 1.0):
                    st = None
                    break
                st = lakes[b.id] = W.Lake(id=b.id, seed=st.seed, level=float(b.level - down))
            i = next(i for i, s in enumerate(t.stamps) if s.id == b.id)
            if st is None:
                del t.stamps[i]
                self.leave("waters the land around cannot hold", 1)
                self.place.facts = [f for f in self.place.facts if f.piece != b.id]
                self.place.water_areas.pop(b.id, None)
                continue
            if down:
                t.stamps[i] = st
                self.place.facts = [f for f in self.place.facts if (f.piece, f.what) != (b.id, "level")]
                self.fact(b.id, "level", f"{st.level:+.2f} m", "guess", f"{down:.1f} m lower than {b.level_from}: the land "
                          "beside it does not hold it higher")
            a0, a1 = wet.win[0].start, wet.win[1].start
            full = np.zeros(mine.shape, bool)
            j0, j1 = max(a0, r0), min(a0 + wet.wet.shape[0], r1)
            i0, i1 = max(a1, c0), min(a1 + wet.wet.shape[1], c1)
            if j1 > j0 and i1 > i0:
                full[j0 - r0:j1 - r0, i0 - c0:i1 - c0] = wet.wet[j0 - a0:j1 - a0, i0 - a1:i1 - a1]
            rest = mine & ~full & (h < st.level - 0.05)
            if rest.sum() * t.step ** 2 < PW.SMALLEST:
                continue
            lab, n = P.label(rest)
            size = np.bincount(lab.ravel(), minlength=n + 1)
            for c in range(1, n + 1):
                if size[c] * t.step ** 2 < PW.SMALLEST:
                    continue
                at = int(np.where(lab == c, h, np.inf).argmin())
                j, i = divmod(at, h.shape[1])
                more = W.Lake(id=self.names("", "lake"), seed=(t.origin[0] + (c0 + i) * t.step,
                                                              t.origin[1] + (r0 + j) * t.step), level=st.level)
                if float(W._lake(t, more)[0].wet.sum()) > 1.3 * size[c] + 30:
                    continue
                t.stamps.append(more)
                self.place.water_areas[more.id] = float(size[c] * t.step ** 2)
                self.place.water_areas[b.id] = max(self.place.water_areas[b.id] - float(size[c] * t.step ** 2), 0.0)
                self.fact(more.id, "level", f"{more.level:+.2f} m", "heights", f"the same water as {b.id}, on the other side")
        W.sync(t)

    def single_trees(self):
        """The map's own trees: each on the plant grid's nearest free place (at most a few metres beside)."""
        pts = [p for _th, p in self.by["tree"]]
        for _th, p in self.by["trees"]:
            a, b = P.cut_segments(p[:-1], p[1:], 9.0)
            pts += [a, b[-1:]]
        if not pts:
            return None, None
        q = np.vstack(pts)
        g, t = self.g, self.t
        x0, y0, x1, y1 = self.rect
        m = 2 * t.step
        q = q[(q[:, 0] > x0 + m) & (q[:, 0] < x1 - m) & (q[:, 1] > y0 + m) & (q[:, 1] < y1 - m)]
        c = S.candidates(S.KINDS["broadleaf"], 4, self.rect)
        cell = float(S.KINDS["broadleaf"].cell)
        at = {(int(i), int(j)): k for k, (i, j) in enumerate(zip(c["i"], c["j"]))}
        a = np.zeros(g.shape, np.float32)
        spots = np.zeros(g.shape, bool)
        used: set = set()
        lost = 0
        for x, y in q.tolist():
            i, j = int(math.floor(x / cell)), int(math.floor(y / cell))
            best = None
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    k = at.get((i + di, j + dj))
                    if k is None or k in used:
                        continue
                    d = (c["x"][k] - x) ** 2 + (c["y"][k] - y) ** 2
                    if best is None or d < best[0]:
                        best = (d, k)
            if best is None or best[0] > 64.0:
                lost += 1
                continue
            used.add(best[1])
            fx, fy = (c["x"][best[1]] - x0) / t.step, (c["y"][best[1]] - y0) / t.step
            r, s = int(fy), int(fx)
            if r + 2 > g.shape[0] or s + 2 > g.shape[1] or (self.w.own[r:r + 2, s:s + 2] > 0).any():
                lost += 1
                continue
            a[r:r + 2, s:s + 2] = 1.0
            spots[r:r + 2, s:s + 2] = True
        if lost:
            self.leave("single trees with no free place near them", lost)
        paved = self.t.paint[0] < 0.7
        return a, spots & paved

    # ---- the end --------------------------------------------------------------------------------------------------------
    def close(self) -> Place:
        pl, t = self.place, self.t
        raw = pl.raw
        raw.shores = [(q, True) for _th, rings in self.by["water"] for q in rings or ()] + [(q, False) for _t, q in self.by["coast"]]
        raw.strips = [(q, float(wide), rail) for _th, q, wide, _slot, rail in self.strips]
        raw.rails = [(q, 2.6) for th, q in self.by["rail"] if not PR.is_tunnel(th.tags) and not PR.is_bridge(th.tags)]
        raw.houses = self.hs.each
        raw.works, raw.quay, raw.kept, raw.own = self.port, self.quay, self.no_garden, self.w.own
        raw.level = np.array([b.level for b in self.w.bodies], float)
        n = {ly.id: pl.scatter.count(ly.id) for ly in pl.scatter.layers}
        pl.counts = {**pl.counts, "roads": len(self.net.roads), "road_m": round(sum(r.line().length for r in self.net.roads)),
                     "crossings": len(pl.crossings), "bridges": len(pl.bridges), "tunnels": len(pl.tunnels),
                     "buildings": len(self.hs.each), "waters": len(self.w.bodies), "rivers": len(self.w.rivers),
                     "trees": n.get("woods", 0) + n.get("conifers", 0) + n.get("trees", 0), "bushes": n.get("scrub", 0),
                     "points": t.points, "guesses": pl.guesses}
        level, words = size_words(self.width, self.depth, pl.counts["buildings"], pl.counts["trees"])
        if level == "warning":
            pl.warnings.append(words)
        elif level == "note":
            pl.notes.append(words)
        if t.warning() and level != "warning":
            pl.warnings.append(t.warning())
        if self.on_street:
            pl.warnings.append(f"{plural(self.on_street, 'building')} {verb(self.on_street, 'reaches', 'reach')} into a street: "
                               "its width or its line is a guess there.")
        if self.gaps:
            pl.notes.append("Some areas are cut off inside the square (the map file ends there): closed straight across.")
        pl.notes = list(dict.fromkeys(self.m.notes + pl.notes))
        return pl


def _digits(s: str) -> int:
    return int("".join(c for c in s if c.isdigit())[-9:] or 0) % 100_003


def make(m: M.MapData, lat: float, lon: float, width: float = 1000.0, depth: float | None = None, step: float | None = None,
         ground=None, cover=None, surface_model: bool = False, grass: bool | None = None, coast=None,
         rails: bool = False, country: str | None = None, prorail=None, roofs=None,
         close_roads: bool = False, outline=None) -> Place:
    """The place round (``lat``, ``lon``), ``width`` x ``depth`` metres. ``ground`` = the heights above the sea at the
    terrain's points (``geotiff.Ground`` or a rows x columns array; None = level ground), ``cover`` = the 10 m land-cover
    codes the same way (None = grass where the map says nothing), ``surface_model``: the heights hold roofs and tree tops.
    ``grass``: a layer of grass (None = up to 1 km²). ``coast`` = land and sea bed as one measured ground (task 0873b,
    ``place_nl.join``) in place of ``ground``: its bed and its water level are kept instead of the classes' depths. ``rails``:
    the railway as real tracks (``Place.rails``, ``core/real_rails.py``; False = its gravel bed only), ``country`` = whose
    railway ("NL" …; None = by the place), ``prorail`` = the Netherlands' railways as ProRail has them (``place_prorail.read``,
    task 0906c): in the map's place. ``roofs`` = the buildings' true roofs (``place_nl_houses.Roofs``). ``close_roads``:
    the heights are true to the dyke: a street's way down from it stays near them (``roads.Road.close``)."""
    if not isinstance(m, M.MapData):
        raise PlaceError("The map must be read first (mapdata.read)")
    k = _Maker(m, lat, lon, width, width if depth is None else depth, step, ground, cover, surface_model, grass, coast,
               rails, country, prorail)
    outline = outline or place_outline.selection.get()
    if outline is not None:
        if why := outline.fault():
            raise PlaceError(why)
        if outline.kind != "SQUARE":
            k.t.outline = outline
    k.roofs, k.close_roads = roofs, close_roads
    k.place.raw.map = m
    for part in ("sort", "heights", "land", "quays", "waters", "rivers", "rails", "ways", "roads", "stamps", "houses", "paint",
                 "plants"):
        getattr(k, part)()
        k.tick(part)
    return k.close()


def _thin(rings: list):
    """A pier drawn as an area but no wider than a jetty: (its middle line, its width), else None."""
    r = max(rings, key=lambda q: abs(P.area(q)), default=None)
    if r is None or len(r) < 3:
        return None
    c, s, u0, v0, u1, v1 = P.box_of(r)
    long, wide = u1 - u0, v1 - v0
    if long < wide:
        long, wide, ends = wide, long, [((u0 + u1) / 2, v0), ((u0 + u1) / 2, v1)]
    else:
        ends = [(u0, (v0 + v1) / 2), (u1, (v0 + v1) / 2)]
    if not 0.8 <= wide < JETTY or long < 2.0 * wide or abs(P.area(r)) < 0.8 * long * wide:
        return None                                        # (an L or a T is no straight jetty)
    return P.turn_back(ends, c, s), float(wide)
