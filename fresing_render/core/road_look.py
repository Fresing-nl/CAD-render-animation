"""How a crossing or a roundabout looks in a country (task 0629d; the owner, 22 Dec 2026: "look at examples from different
countries"). No Blender.

**One row per country** (``COUNTRIES``): the side driven on, how "give way" is drawn, zebras, cycle paths, the lorry strip
round a roundabout's island, the signs, the lines' colour. A junction keeps the row's id (``Junction.country``) and the few
choices the page shows; a map of a real place can set it from the place later (the owner's wish of the same day) – then a
new country is one more row here.

``build(g)`` draws one junction inside the outline ``road_junctions.Geo`` worked out (its seams, kerbs and banks are not
touched): ``decks`` = raised islands (a closed loop, height, what is on top), ``flats`` = paint and coloured asphalt laid
on the road, ``things`` = signs, bollards, lamps, shrubs. With **cycle paths** the outline lies further out: the
carriageway is a smaller shape inside it, the red path runs along the outline, and what is left between the two are the
green islands. All shapes are flat cuts of polygons (``manifold3d.CrossSection``), in metres from the middle.

The sizes: SWOV 2019 (single-lane roundabouts: ring, distance and width of the cycle path), CROW (shark teeth, blocks),
Traffic Signs Manual ch. 5 and LTN 1/20 (UK), MUTCD part 3 (US), the Hessen and Hamburg guides (DE)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import roads as R

# materials after road_junctions.MAT_WHITE (3)
MAT_CYCLE, MAT_SETTS, MAT_BRICK, MAT_GRASS, MAT_PAINT = 4, 5, 6, 7, 8

CYCLE_W = 1.75            # m: a cycle lane and a cycle path
CYCLE_GAP = 5.0           # m between a roundabout's ring and its cycle path: room for one car (SWOV)
TIGHT = 4.0                # m: the corner radius a junction takes by itself where a road is short …
CYCLE_TIGHT = 13.0         # … and its cycle path's
CYCLE_ANGLE = 55.0         # degrees: roads that cross more sharply get no cycle paths round it (they would lie on the lanes)
MOUTH = 6.0               # m: the green islands' corners at a roundabout's ways in and out (tight: the ring stays a ring)
CYCLE_BEND = 18.0         # m: the radius a cycle path turns a crossing's corner with (it then crosses the road about 5 m
                          # outside the other road's kerb)
ZEBRA_W = 3.0             # m along the road
ZEBRA_ON = 5.0            # m from the ring to a zebra without a cycle path: room for one car
DECK_IN = 0.95            # m inside a green island's edge its own ribbon ends and the ground itself shows (> a ground cell's
                          # diagonal): the terrain's grass and plants grow there
DECK_H = 0.12             # m: an island's kerb
APRON_H = (0.04, 0.08)    # m: the lorry strip, at the ring … at the island's kerb
LANE = 2.75               # m of lane beside a splitter island at least
OVER = 0.003              # m: paint is drawn this much over what it lies on

WHITE = (0.72, 0.72, 0.70)
YELLOW = (0.70, 0.42, 0.03)
RED = (0.52, 0.02, 0.02)
BLUE = (0.01, 0.10, 0.42)
BLACK = (0.015, 0.015, 0.015)
STEEL = (0.32, 0.33, 0.34)
ORANGE = (0.85, 0.42, 0.01)
GREEN = ((0.035, 0.085, 0.018), (0.055, 0.12, 0.025), (0.09, 0.14, 0.03))
PALE = ((0.07, 0.12, 0.03), (0.11, 0.16, 0.035), (0.14, 0.17, 0.05))
FLOWER = ((0.62, 0.10, 0.18), (0.70, 0.30, 0.34), (0.75, 0.62, 0.58))
LAVENDER = ((0.17, 0.10, 0.36), (0.24, 0.15, 0.44), (0.30, 0.22, 0.46))
BARK = (0.10, 0.075, 0.055)


@dataclass(frozen=True)
class Country:
    """What a country's junctions look like."""
    id: str
    label: str
    drive: str = "right"
    give: str = "teeth"              # teeth | blocks | dashes | double
    mark: tuple = (0.50, 0.60, 0.50)   # m: a tooth's base / a block's length, its depth, the gap
    zebra: bool = True               # on the arms of roads with pavements
    stripe: tuple = (0.50, 0.50)     # m: a zebra's stripe and gap
    cycle: bool = False              # red cycle paths in town
    apron: float = 1.5               # m: the lorry strip round the island
    apron_look: str = "setts"        # setts | red | plain
    ring_line: bool = False          # dashes along the ring's edge across the ways out
    corner: float = 12.0             # m: a roundabout's mouths
    stops: str = "side"              # a crossing's lines: the side roads give way, or all stop
    line: str = "white"              # the centre line's colour
    island: str = "disc"             # the boards on the island: disc (blue) | chevron | none
    sign: str = "disc"               # under the give-way sign at a roundabout: disc | triangle | plate
    keep: str = "disc"               # on a splitter island: disc | plate
    post: tuple = STEEL              # the bollard on a splitter island


COUNTRIES = {c.id: c for c in (
    Country("NL", "Netherlands", cycle=True, post=YELLOW, ring_line=True),
    Country("DE", "Germany", give="blocks", mark=(0.50, 0.50, 0.25), ring_line=True),
    Country("GB", "United Kingdom", drive="left", give="double", mark=(0.60, 0.20, 0.30), zebra=False, apron=1.25,
            apron_look="plain", island="chevron", sign="triangle", post=WHITE),
    Country("FR", "France", give="blocks", mark=(0.50, 0.50, 0.50), apron=1.75, apron_look="red", island="none",
            sign="triangle", post=WHITE),
    Country("US", "United States", mark=(0.45, 0.65, 0.20), stripe=(0.60, 0.60), apron=2.0, apron_look="red",
            corner=14.0, stops="all", line="yellow", island="chevron", sign="plate", keep="plate", post=STEEL, ring_line=True),
)}


def country(cid: str) -> Country | None:
    return COUNTRIES.get(cid)


# --------------------------------------------------------------------------------------------------------------------
# polygons
# --------------------------------------------------------------------------------------------------------------------

def _cs(*loops):
    """A region from anticlockwise loops (N x 2)."""
    import manifold3d as M
    return M.CrossSection([np.array(p, np.float64) for p in loops], M.FillRule.NonZero)


def _join(parts):
    import manifold3d as M
    parts = [p for p in parts if p is not None and not p.is_empty()]
    return M.CrossSection.batch_boolean(parts, M.OpType.Add) if parts else M.CrossSection()


def _grow(c, d: float):
    return c.offset(d, circular_segments=int(min(max(8 * math.sqrt(abs(d)) * 8, 24), 160))) if d else c


def _disc(r: float):
    n = int(min(max(24 * math.sqrt(r), 48), 200))
    k = np.arange(n) * (2 * math.pi / n)
    return _cs(np.column_stack([r * np.cos(k), r * np.sin(k)]))


def _open(c, d: float):
    """Without its slivers, the corners rounded."""
    return _grow(_grow(c, -d), d)


def loops(c) -> list:
    return [np.asarray(p, float) for p in c.to_polygons() if len(p) >= 3]


def inside(P: np.ndarray, x, y) -> np.ndarray:
    """Which points (flat arrays) lie inside the closed loop ``P`` (even-odd)."""
    out = np.zeros(x.shape, bool)
    lo, hi = P.min(axis=0), P.max(axis=0)
    m = (x >= lo[0]) & (x <= hi[0]) & (y >= lo[1]) & (y <= hi[1])
    if not m.any():
        return out
    px, py = x[m][:, None], y[m][:, None]
    Q = np.roll(P, -1, axis=0)
    up = (P[None, :, 1] > py) != (Q[None, :, 1] > py)
    dy = Q[:, 1] - P[:, 1]
    dy = np.where(dy == 0.0, 1.0, dy)
    at = P[None, :, 0] + (py - P[None, :, 1]) * ((Q[:, 0] - P[:, 0]) / dy)[None, :]
    out[m] = (up & (px < at)).sum(axis=1) % 2 == 1
    return out


def nudge(P: np.ndarray, d: float) -> np.ndarray:
    """The loop's points moved ``d`` m outwards (anticlockwise loop)."""
    a, b = np.roll(P, 1, axis=0), np.roll(P, -1, axis=0)
    t1, t2 = P - a, b - P
    t1 = t1 / np.maximum(np.hypot(*t1.T), 1e-9)[:, None]
    t2 = t2 / np.maximum(np.hypot(*t2.T), 1e-9)[:, None]
    n = np.column_stack([t1[:, 1] + t2[:, 1], -t1[:, 0] - t2[:, 0]])
    return P + n * (d / np.maximum(np.hypot(*n.T), 0.5))[:, None]


# --------------------------------------------------------------------------------------------------------------------
# what Geo asks before it works out its outline
# --------------------------------------------------------------------------------------------------------------------

PUBLIC = ("street", "road")      # the kinds of road that get signs and give-way marks: not a yard, a lane or a track


def public(roads) -> bool:
    return any(r.kind in PUBLIC for r in roads)


def with_paths(j, roads) -> bool:
    """Does this junction get cycle paths: chosen, and every road on it has a kerb (in town)."""
    return bool(j.country and j.cycle and roads and all(r.kerb_h > 0 for r in roads))


def extra(j, roads) -> float:
    """How much further out than the ring a roundabout's outline lies."""
    return CYCLE_GAP + CYCLE_W if j.kind == "roundabout" and with_paths(j, roads) else 0.0


def _zebra(j, a) -> bool:
    return bool(j.zebra and a.prof.kerb > 0)


def _rows(g, a) -> dict:
    """Where along an arm (m from the ring, or from the junction's middle at a crossing) its marks lie."""
    j, c = g.j, COUNTRIES[g.j.country]
    deep = c.mark[1]
    out = {}
    if g.round:
        e = g.Ro if g.paths else g.Rc
        if g.paths:
            out["blocks"] = (e - CYCLE_W - 0.5, e + 0.05)
            out["wait"] = e + 0.65                      # before the cycle path, coming in
            out["leave"] = e - CYCLE_W - 0.65           # … and going out
            e += 0.65 + deep + 0.35
        elif _zebra(j, a):
            e += ZEBRA_ON
        if _zebra(j, a):
            out["zebra"] = (e, e + ZEBRA_W)
            e += ZEBRA_W
        out["end"] = e + 0.5
        return out
    if g.paths:
        w = CYCLE_W * math.hypot(1.0, a.slope)       # (measured along the road)
        e = a.strip + 0.5 * w
        out["blocks"] = (e - w - 0.5, e + 0.05)
        out["wait"] = e + 0.65
        e += 0.65 + deep + 0.35
    else:
        e = max(a.t - 1.0, a.near + 0.8)
        out["wait"] = e
        e += (deep if c.give != "double" else 0.7) + 0.5
    if _zebra(j, a):
        out["zebra"] = (e, e + ZEBRA_W)
        e += ZEBRA_W + 0.7
    out["stop"] = e
    out["end"] = e + 0.6 + abs(a.slope) * a.half
    return out


def reach(g, a) -> float:
    """How far out along the arm its marks go (m from the junction's middle, along the road)."""
    e = _rows(g, a)["end"]
    if not g.round:
        return e
    return a.rim + (e - g.Ro) + (0.6 if a.half > 3.5 else 0.3)     # (the rows are arcs: further out at the edge)


# --------------------------------------------------------------------------------------------------------------------
# the look
# --------------------------------------------------------------------------------------------------------------------

class Look:
    """``decks``: [(loop N x 2, height, material)]; ``flats``: [(loops, material, lift)]; ``things``: ``Things``. World
    coordinates."""

    def __init__(self):
        self.decks: list = []
        self.flats: list = []
        self._things = None
        self._furnish = None                         # makes them, when somebody asks: only the ribbon needs them
        self.open: list = []                         # loops: the ground itself inside the green islands

    @property
    def things(self) -> "Things":
        """Signs, lamps, plants."""
        if self._things is None:
            self._things = Things()
            if self._furnish is not None:
                self._furnish()
        return self._things


def _strip(g, a, e0, e1, lo, hi, n=None):
    """The piece of an arm from ``e0`` to ``e1`` between offsets ``lo`` and ``hi`` (left of it, looking out)."""
    n = n or max(2, int(math.ceil(abs(e1 - e0) / 1.0)) + 1)
    e = np.linspace(e0, e1, n)
    P = np.vstack([a.place(e, lo), a.place(e[::-1], hi)]) - g.C
    return _cs(P)


def _frame(g, a, at: float):
    """``F(u, v)`` = the point ``u`` m to the left and ``v`` m further out than the row ``at``: a roundabout's rows are
    arcs round its middle, a crossing's lie square to the road – with cycle paths along the path that crosses it."""
    if g.round:
        def F(u, v):
            u, v = np.asarray(u, float), np.asarray(v, float)
            k = a.ang + u / at
            return np.column_stack([(at + v) * np.cos(k), (at + v) * np.sin(k)])
    else:
        def F(u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            return a.place(at + v + a.slope * u, u) - g.C
    return F


class _Marks:
    """Rows of marks, only where they fit whole on the road."""

    def __init__(self, room):
        self.room = loops(room)
        self.out: list = []

    def fits(self, P) -> bool:
        n = np.zeros(len(P), np.int64)
        for q in self.room:
            n += inside(q, P[:, 0], P[:, 1])
        return bool((n % 2 == 1).all())

    def row(self, F, side: float, span: float, shape: str, length: float, deep: float, gap: float, outward=1.0,
            start: float = 0.0):
        """``shape`` teeth / blocks from the road's middle to one side (``side`` ±1; 0 = both)."""
        for s in ((1.0, -1.0) if side == 0 else (side,)):
            x = start + 0.5 * gap + 0.5 * length
            while x < span:
                u, h = s * x, 0.5 * length
                if shape == "teeth":
                    P = F([u - h, u + h, u], np.array([0.0, 0.0, deep]) * outward)
                else:
                    P = F([u - h, u + h, u + h, u - h], np.array([0.0, 0.0, deep, deep]) * outward)
                if self.fits(P):
                    self.out.append(P if _area(P) > 0 else P[::-1])
                x += length + gap


def _area(P) -> float:
    x, y = P[:, 0], P[:, 1]
    return 0.5 * float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum())


def _bars(F, span, wide, gap, w0, w1):
    """A zebra's stripes: long along the road, side by side across it."""
    out = []
    n = int(span / (wide + gap)) + 1
    for i in range(-n, n + 1):
        u = i * (wide + gap)
        P = F([u - wide / 2, u + wide / 2, u + wide / 2, u - wide / 2], [w0, w0, w1, w1])
        out.append(P if _area(P) > 0 else P[::-1])
    return _cs(*out)


def _splitter(g, a, e0: float, e1: float):
    """A splitter island between the ways in and out: as wide as the lanes leave, a rounded nose."""
    wide = min(max(a.half - LANE, 0.0), 1.6)
    if wide < (0.25 if g.round else 0.7) or e1 - e0 < 2.0:
        return None
    e = np.linspace(e0, e1, max(6, int((e1 - e0) / 0.7)))
    k = np.clip((e1 - e) / max(0.45 * (e1 - e0), 3.0), 0.0, 1.0)
    w = 0.18 + (wide - 0.18) * k
    if g.round:                                     # the mouth is wider near the ring
        w = w + 0.35 * np.clip(1.0 - (e - e0) / 4.0, 0.0, 1.0) * min(wide, 1.0)
    P = np.vstack([a.place(e, -w), a.place(e[::-1], w[::-1])]) - g.C
    return _grow(_grow(_cs(P), -0.15), 0.15)


def build(g) -> Look:
    """The look of the junction ``g`` (``road_junctions.Geo``, its outline and its arms' reach worked out)."""
    from . import road_junctions as J
    j, c = g.j, COUNTRIES[g.j.country]
    look = Look()
    if not g.arms and not g.round:
        return look
    way = 1.0 if c.drive == "right" else -1.0
    far = 6.0
    V = _cs(np.asarray(J.outline_of(g)) - g.C)
    ext = _join([V] + [_strip(g, a, a.m - 0.5, a.m + far, -a.half, a.half) for a in g.arms])
    # ---- the carriageway inside it ----
    if g.paths:
        arms = [_strip(g, a, 0.0, a.m + far, -a.half, a.half) for a in g.arms]
        rho = MOUTH if g.round else (j.corner or 6.0)
        core = _join(([_disc(g.Rc)] if g.round else []) + arms)
        road = _grow(_grow(core, rho), -rho)
        inner = _grow(ext, -CYCLE_W)
        band = ext - inner
        for a in g.arms:
            if not a.road.cycle:                    # a road without cycle lanes: the path ends at its edge
                band = band - _strip(g, a, 0.0, a.m + far, -a.half, a.half)
        if g.round:
            path = band + (_disc(g.Ro) - _disc(g.Ro - CYCLE_W))
        else:
            path = _join([band] + _straights(g))
        path = path ^ V
    else:
        road, path = ext, None
        if not g.round:                             # cycle lanes run on through a crossing, along the main road
            lanes = []
            for a in g.arms:
                if a.road.cycle and a.k == g.through[0]:
                    for s in (1.0, -1.0):
                        lanes.append(_strip(g, a, -0.05, a.m, *sorted((s * a.half, s * (a.half - CYCLE_W)))))
            path = _join(lanes) if lanes else None
    # ---- the rows across every arm ----
    rows = {id(a): _rows(g, a) for a in g.arms}
    zebra, cut = [], []
    for a in g.arms:
        z = rows[id(a)].get("zebra")
        if z is None:
            continue
        F = _frame(g, a, z[0])
        span = min(a.half + 7.0, 0.8 * z[0])
        u = np.linspace(-span, span, 25)
        q = np.vstack([F(u, np.full(25, -0.1)), F(u[::-1], np.full(25, ZEBRA_W + 0.1))])
        cut.append(_cs(q if _area(q) > 0 else q[::-1]))
        bars = _bars(F, span, *c.stripe, 0.0, ZEBRA_W) ^ _grow(ext, -0.25)
        zebra.append(_join([b for b in bars.decompose() if b.area() > 0.45 * c.stripe[0] * ZEBRA_W]))
    gone = _join(cut + ([_grow(path, 0.12)] if path is not None and g.paths else []))
    # ---- raised islands ----
    green = []
    if g.paths:
        green = [p for p in _open(V - road - gone, 0.45).decompose() if p.area() > 2.0]
    split = []
    if j.splitters:
        for a in g.arms:
            if a.road.lanes < 2 or (not g.round and not _zebra(j, a)):
                continue
            r = rows[id(a)]
            if g.round:
                e0, e1 = a.rim - (g.Ro - g.Rc) + 0.9 + c.mark[1], a.m - 0.35
                if g.paths and a.road.cycle:         # further out the cycle lanes need the room
                    e1 = min(e1, a.rim + r["end"] - g.Ro + 0.8)
            else:
                z = r["zebra"]
                e0, e1 = z[0] - 1.4, z[1] + 1.4
                if g.paths:
                    e0 = a.strip - 0.5 * CYCLE_W - 1.8
                e1 = min(e1, a.m - 0.35)             # (never past the junction's end)
            s = _splitter(g, a, e0, e1)
            if s is not None:
                split += [p for p in _open(s - gone, 0.12).decompose() if p.area() > 0.5]
    for parts, top in ((green, MAT_GRASS), (split, R.MAT_WALK)):
        for p in parts:
            P = max(loops(p.simplify(0.004)), key=_area)
            if len(P) >= 3:
                look.decks.append((P + g.C, DECK_H, top))
                if top == MAT_GRASS:
                    look.open += [q + g.C for q in loops(_open(_grow(_cs(P), -DECK_IN), 0.3).simplify(0.01))
                                  if _area(q) > 2.0]
    raised = _join(green + split)
    # ---- on the road ----
    free = _grow(V, -0.12) - _grow(raised, 0.08)
    if path is not None and not path.is_empty():
        red = _open(path - _grow(raised, 0.012), 0.02) ^ _grow(V, -0.012)
        look.flats.append((_w(g, red), MAT_CYCLE, OVER))
    marks = _Marks(free if path is None or not g.paths else (free ^ _grow(road, -0.05)))
    paint = []
    for a in g.arms if public(g.roads) else ():
        if a.road.surface != "ribbon":               # (a gravel track: nothing painted on it)
            continue
        r = rows[id(a)]
        n, deep, gap = c.mark
        span = a.half + 6.0
        shape = "teeth" if c.give == "teeth" else "blocks"
        if g.paths and "blocks" in r:                # the cycle path's crossing: white blocks along both its edges
            for at in r["blocks"]:
                marks.row(_frame(g, a, at), 0, span, "blocks", 0.45, 0.45, 0.45, start=-0.22)
        if g.round:
            if g.paths:
                marks.row(_frame(g, a, r["wait"]), way, span, shape, n, deep, gap, start=0.1)
                marks.row(_frame(g, a, r["leave"]), -way, span, shape, n, deep, gap, -1.0, start=0.1)
            marks.row(_frame(g, a, g.Rc + 0.25), way, span + 4.0, shape, n, deep, gap, start=0.1)
            if c.ring_line:
                marks.row(_frame(g, a, g.Rc + 0.05), -way, span + 4.0, "blocks", 1.0, 0.15, 1.0, start=0.1)
            continue
        side = a.k != g.through[0]
        if j.stops == "none" or (j.stops == "side" and not side):
            if g.paths:                              # (turning traffic gives way to the path all the same)
                marks.row(_frame(g, a, r["wait"]), way, span, shape, n, deep, gap, start=0.1)
            continue
        if j.stops == "all":
            F = _frame(g, a, r["stop"])
            q = F([way * 0.1, way * span, way * span, way * 0.1], [0.0, 0.0, 0.4, 0.4])
            paint.append(_cs(q if _area(q) > 0 else q[::-1]) ^ _strip(g, a, 0.0, a.m, -a.half + 0.1, a.half - 0.1))
            if g.paths:
                marks.row(_frame(g, a, r["wait"]), way, span, shape, n, deep, gap, start=0.1)
        elif c.give == "double":
            for k in (0.0, 0.5):
                marks.row(_frame(g, a, r["wait"] + k), way, span, "blocks", n, deep, gap, start=0.0)
        else:
            marks.row(_frame(g, a, r["wait"]), way, span, shape, n, deep, gap, start=0.1)
    paint += zebra
    white = _join([_cs(p) for p in marks.out] + [p ^ free for p in paint])
    if g.paths:
        white = _join([white] + [_bike(g, P, d) for P, d in _bike_places(g, way)])
    if not white.is_empty():
        look.flats.append((_w(g, white), J.MAT_WHITE, 2 * OVER))
    if j.signs or j.planting != "none":
        look._furnish = lambda: _furnish(g, c, way, rows, look, split)
    return look


def _w(g, region) -> list:
    return [p + g.C for p in loops(region.simplify(0.002))]


def cross_lines(g) -> None:
    """A crossing's cycle paths: where the straight one across each arm starts and ends (``Arm.ends``, world), how far
    out it crosses the road's middle (``strip``) and how much it slants there (``slope``: m out per m to the left)."""
    ends: dict = {}
    for f in g.fillets:
        mid = f.c + _unit(0.5 * (f.v1 + f.v2)) * (f.rho + 0.5 * CYCLE_W)
        ends[(id(f.a), 1)] = ends[(id(f.b), -1)] = mid

    def on(a, p):
        x, y = np.array([p[0]]), np.array([p[1]])
        s, o, _a, near = a.road.locate(x, y, far=60.0)      # (it lies beside its arm: not the whole road's length)
        if not near[0]:
            s, o, _a, _n = a.road.locate(x, y, far=1e9)
        return a.side * (float(s[0]) - a.sc), a.side * float(o[0])

    for a in g.arms:
        P = {s: ends.get((id(a), s)) for s in (1, -1)}
        for s in (1, -1):
            if P[s] is None:                         # along the through road's own edge: square across, to its lane
                e = on(a, P[-s])[0] if P[-s] is not None else a.half + 5.0
                P[s] = a.place(e, s * (a.half - 0.5 * CYCLE_W))[0]
        a.ends = (P[1], P[-1])
        (e1, o1), (e0, o0) = on(a, P[1]), on(a, P[-1])
        a.slope = (e1 - e0) / max(o1 - o0, 1.0)
        a.strip = e0 - o0 * a.slope


def _straights(g) -> list:
    """A crossing's cycle paths straight across its arms, from corner to corner."""
    out = []
    for a in g.arms:
        p, m = a.ends
        d = _unit(p - m)
        n = np.array([-d[1], d[0]]) * 0.5 * CYCLE_W
        q = np.array([m - n, p - n, p + n, m + n]) - g.C
        out.append(_cs(q if _area(q) > 0 else q[::-1]))
    return out


def _unit(v):
    return v / max(float(np.hypot(*v)), 1e-9)


# ---- the bicycle on a cycle path ------------------------------------------------------------------------------------

def _stroke(P, w):
    out = []
    for a, b in zip(P[:-1], P[1:]):
        a, b = np.array(a, float), np.array(b, float)
        d = _unit(b - a)
        n = np.array([-d[1], d[0]]) * w / 2
        out.append(_cs([a - n, b - n, b + n, a + n]))
    return out


def _bike(g, at, d):
    """The bicycle sign, 1.6 m long, read by who rides along ``d``."""
    w = 0.07
    ring = _disc(0.34) - _disc(0.34 - w)
    b = _join([ring.translate((-0.5, 0.34)), ring.translate((0.5, 0.34))]
              + _stroke([(-0.5, 0.34), (-0.22, 0.86), (0.30, 0.86), (0.02, 0.34), (-0.5, 0.34)], w)
              + _stroke([(0.02, 0.34), (-0.26, 0.98)], w) + _stroke([(-0.40, 1.0), (-0.14, 1.0)], w)
              + _stroke([(0.5, 0.34), (0.26, 1.04), (0.46, 1.10)], w))
    up = _unit(np.asarray(d, float))
    right = np.array([up[1], -up[0]])
    Q = [(p[:, :1] * right + (p[:, 1:] - 0.55) * up * 1.25) + (np.asarray(at) - g.C) for p in loops(b)]
    return _cs(*[q for q in Q])


def _bike_places(g, way) -> list:
    """One bicycle on the path at every corner."""
    out = []
    if g.round:
        n = len(g.arms)
        for i, a in enumerate(g.arms):
            b = g.arms[(i + 1) % n]
            k = a.ang + 0.5 * (((b.ang - a.ang) % (2 * math.pi)) or 2 * math.pi)
            r = g.Ro - CYCLE_W / 2
            out.append((g.C + r * np.array([math.cos(k), math.sin(k)]), way * np.array([-math.sin(k), math.cos(k)])))
        return out
    for f in g.fillets:
        m = _unit(0.5 * (f.v1 + f.v2))
        d = np.array([-m[1], m[0]])
        d = d if float(d @ (f.T2 - f.T1)) * way > 0 else -d
        out.append((f.c + m * (f.rho + CYCLE_W / 2), d))
    return out


# --------------------------------------------------------------------------------------------------------------------
# signs, bollards, lamps, shrubs
# --------------------------------------------------------------------------------------------------------------------

class Things:
    """Small solid things: vertices (x, y world; z over the ground at their foot), triangles, a colour per vertex."""

    def __init__(self):
        self.v: list = []
        self.f: list = []
        self.c: list = []
        self.foot: list = []
        self.n = 0

    def add(self, V, F, colour, foot):
        V = np.asarray(V, float)
        self.v.append(V)
        self.f.append(np.asarray(F, np.int64).reshape(-1, 3) + self.n)
        col = np.asarray(colour, float)
        self.c.append(np.broadcast_to(col, (len(V), 3)) if col.ndim == 1 else col)
        self.foot.append((float(foot[0]), float(foot[1]), len(V)))
        self.n += len(V)

    def arrays(self):
        if not self.v:
            return None
        return np.vstack(self.v), np.vstack(self.f), np.vstack(self.c), self.on(lambda x, y: np.column_stack([x, y]))

    def on(self, fn) -> np.ndarray:
        """``fn(x, y)`` at every vertex's foot, asked once per thing (a shrub's hundreds of leaves stand on one spot)."""
        f = np.array(self.foot, float).reshape(-1, 3)
        return np.repeat(fn(f[:, 0], f[:, 1]), f[:, 2].astype(int), axis=0)

    def pole(self, at, z0, z1, r, colour, foot=None, top=None, sides=10):
        k = np.arange(sides) * (2 * math.pi / sides)
        u = np.column_stack([np.cos(k), np.sin(k)])
        at = np.asarray(at, float)
        b = at if top is None else np.asarray(top, float)
        r1 = r if np.isscalar(r) else r[1]
        r0 = r if np.isscalar(r) else r[0]
        V = np.vstack([np.column_stack([at + u * r0, np.full(sides, z0)]),
                       np.column_stack([b + u * r1, np.full(sides, z1)]), [[b[0], b[1], z1]]])
        F = []
        for i in range(sides):
            n = (i + 1) % sides
            F += [(i, n, sides + n), (i, sides + n, sides + i), (sides + i, sides + n, 2 * sides)]
        self.add(V, F, colour, at if foot is None else foot)

    def plate(self, at, z, face, layers, back=STEEL, thick=0.02):
        """A sign ``z`` m up, seen from ``face`` (a direction): ``layers`` = [(loops in its own metres, colour)], the
        first is its plate."""
        from .road_junctions import _tri
        n = _unit(np.asarray(face, float))
        right = np.array([-n[1], n[0]])
        at = np.asarray(at, float)

        def put(P, d):
            return np.column_stack([at + P[:, :1] * right + n * d, z + P[:, 1]])

        first = layers[0][0][0]
        m = len(first)
        F = _tri([first])
        self.add(put(first, 0.0), F[:, ::-1], back, at)
        V = np.vstack([put(first, 0.0), put(first, thick)])
        S = [q for i in range(m) for q in ((i, (i + 1) % m, m + (i + 1) % m), (i, m + (i + 1) % m, m + i))]
        self.add(V, S, back, at)
        for i, (ps, colour) in enumerate(layers):
            P = np.vstack(ps)
            self.add(put(P, thick + 0.004 * i), _tri(ps), colour, at)


def _circle(r, n=40):
    k = np.arange(n) * (2 * math.pi / n)
    return np.column_stack([r * np.cos(k), r * np.sin(k)])


def _poly(r, n, turn=0.0):
    k = np.arange(n) * (2 * math.pi / n) + math.radians(turn)
    return np.column_stack([r * np.cos(k), r * np.sin(k)])


def _rect(w, h):
    return np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])


def _round_poly(P, r):
    return max(loops(_grow(_grow(_cs(P), -r), r)), key=_area)


def _arrow(length, w, turn) -> np.ndarray:
    """An arrow through the middle, pointing up, turned ``turn``° anticlockwise."""
    h = length / 2
    P = np.array([(-w / 2, -h), (w / 2, -h), (w / 2, h - 1.5 * w), (1.4 * w, h - 1.5 * w), (0, h), (-1.4 * w, h - 1.5 * w),
                  (-w / 2, h - 1.5 * w)])
    k = math.radians(turn)
    return P @ np.array([[math.cos(k), math.sin(k)], [-math.sin(k), math.cos(k)]])


def _ring_arrows(r, w, way) -> list:
    """Three arrows chasing each other round a circle, the way traffic goes."""
    out = []
    for i in range(3):
        k0 = math.radians(90 + 120 * i)
        t = np.linspace(0.0, math.radians(72), 9) * way
        a = np.vstack([np.column_stack([(r + w / 2) * np.cos(k0 + t), (r + w / 2) * np.sin(k0 + t)]),
                       np.column_stack([(r - w / 2) * np.cos(k0 + t), (r - w / 2) * np.sin(k0 + t)])[::-1]])
        e = k0 + t[-1]
        tip = e + way * math.radians(30)
        h = np.array([((r + 1.5 * w) * math.cos(e), (r + 1.5 * w) * math.sin(e)), (r * math.cos(tip), r * math.sin(tip)),
                      ((r - 1.5 * w) * math.cos(e), (r - 1.5 * w) * math.sin(e))])
        for P in (a, h):
            out.append(P if _area(P) > 0 else P[::-1])
    return loops(_cs(*out))


def _give_way():
    T1 = _round_poly(_poly(0.60, 3, -90), 0.05)
    return [([T1], RED), ([_round_poly(_poly(0.36, 3, -90), 0.02)], WHITE)]


def _signs(name: str, way: float) -> list:
    """The layers of a sign (metres)."""
    if name == "give":
        return _give_way()
    if name == "ring":                               # the blue disc with three arrows
        return [([_circle(0.34)], WHITE), ([_circle(0.32)], BLUE), (_ring_arrows(0.17, 0.05, way), WHITE)]
    if name == "ring_ahead":                         # the red triangle with three arrows
        return [([_round_poly(_poly(0.56, 3, 90), 0.05)], RED), ([_round_poly(_poly(0.38, 3, 90), 0.02)], WHITE),
                (_ring_arrows(0.12, 0.04, way), BLACK)]
    if name == "keep":                               # the blue disc with the arrow down to the side to pass on
        return [([_circle(0.30)], WHITE), ([_circle(0.28)], BLUE), ([_arrow(0.38, 0.075, 180 + 45 * way)], WHITE)]
    if name == "keep_plate":
        return [([_rect(0.60, 0.75)], WHITE), ([_arrow(0.5, 0.08, 180 + 45 * way)], BLACK)]
    if name == "one_way":
        A = _arrow(0.70, 0.10, -90 * way)
        return [([_rect(0.90, 0.30)], BLACK), ([A], WHITE)]
    if name == "priority":                           # the yellow diamond
        return [([_round_poly(_poly(0.42, 4, 0), 0.03)], WHITE), ([_round_poly(_poly(0.32, 4, 0), 0.02)], ORANGE)]
    if name == "stop":
        return [([_poly(0.41, 8, 22.5)], WHITE), ([_poly(0.385, 8, 22.5)], RED), (_stop_word(), WHITE)]
    if name == "chevron":
        w, h, n = 1.8, 0.45, 4
        out = []
        for i in range(n):
            x = -w / 2 + (i + 0.28) * w / n
            P = np.array([(0, -h / 2), (0.17, -h / 2), (0.32, 0), (0.17, h / 2), (0, h / 2), (0.15, 0)]) + (0, 0)
            P = P * (way, 1.0) + (x if way > 0 else -x, 0)
            out.append(P if _area(P) > 0 else P[::-1])
        return [([_rect(w, h)], BLACK), (out, WHITE)]
    raise KeyError(name)


def _stop_word() -> list:
    s, w = 0.13, 0.035
    a, b = s * 0.55, s
    letters = {"S": [(a, b), (-a, b), (-a, 0), (a, 0), (a, -b), (-a, -b)], "T": [(-a, b), (a, b)],
               "O": [(-a, -b), (a, -b), (a, b), (-a, b), (-a, -b - w / 2)],
               "P": [(-a, -b), (-a, b), (a, b), (a, 0), (-a, 0)]}
    out = []
    for i, ch in enumerate("STOP"):
        parts = _stroke(letters[ch], w) + ([_cs(_rect(w, 2 * b))] if ch == "T" else [])
        corner = [_cs(_rect(w, w) + p) for p in letters[ch]]
        out += loops(_join(parts + corner).translate(((i - 1.5) * 0.165, 0.0)))
    return out


def _furnish(g, c, way, rows, look, split) -> None:
    th = look.things
    j = g.j
    if j.signs:
        for a in g.arms:
            _arm_signs(g, c, way, rows[id(a)], a, th)
        _nose_signs(g, c, way, th, split)
        if g.round and c.island != "none":
            for a in g.arms:
                u = np.array([math.cos(a.ang), math.sin(a.ang)])
                at = g.C + u * (g.Rin - 0.55)
                if c.island == "disc":
                    th.pole(at, 0.0, 1.55, 0.03, STEEL)
                    th.plate(at + u * 0.035, 1.25, u, _signs("ring", way))
                else:
                    side = np.array([-u[1], u[0]])
                    for s in (-0.7, 0.7):
                        th.pole(at + side * s, 0.0, 1.15, 0.03, STEEL)
                    th.plate(at + u * 0.035, 0.9, u, _signs("chevron", way))
        _lamps(g, th)
    if g.round and j.planting != "none":
        _planting(g, th)


def _beside(g, a, e, side, out_by):
    """A point beside the road (outside the junction's outline), ``out_by`` m past the kerb; further out along the road
    where there is none (a bent road on a large ring); None: nowhere."""
    q = np.arange(0.0, 14.0, 0.1)
    for more in np.arange(0.0, 12.5, 1.0):
        P = a.place(np.full(len(q), e + more), side * (a.half + q))
        d, _el, _l = g.field(P[:, 0], P[:, 1])
        ok = np.nonzero(d >= out_by - 1e-9)[0]
        if len(ok):
            return P[ok[0]]
    return None


def _arm_signs(g, c, way, r, a, th) -> None:
    u = a.place(a.m, 0.0)[0] - a.place(a.m - 1.0, 0.0)[0]      # towards who comes in
    u = _unit(u)
    gap = 0.45 if a.prof.kerb > 0 else 0.75
    e = min(a.m - 0.1, a.rim + r["end"] - g.Ro if g.round else r["end"])
    at = _beside(g, a, e, way, gap)
    if at is None:
        return
    if g.round:
        names = ["give", {"disc": "ring", "triangle": None, "plate": "one_way"}[c.sign]]
        if c.sign == "triangle":
            names = ["give"]
    elif g.j.stops == "all" and c.id == "US":
        names = ["stop"]
    elif a.k != g.through[0]:
        names = ["give"] if g.j.stops != "none" else []
    else:
        names = ["priority"] if g.j.stops == "side" and c.id not in ("US", "GB") else []
    if not names:
        return
    top = 2.75
    th.pole(at, 0.0, top + 0.35, 0.035, STEEL)
    for n in names:
        if n is None:
            continue
        th.plate(at + u * 0.04, top, u, _signs(n, way))
        top -= 0.85 if n == "give" else 0.7


def _nose_signs(g, c, way, th, split) -> None:
    """Keep right (left): a bollard near the outer end of every arm's outermost piece of splitter island."""
    best: dict = {}
    for p in split:
        P = max(loops(p), key=_area)
        m = P.mean(axis=0)
        a = max(g.arms, key=lambda b: float(_unit(m) @ _unit(b.place(b.m, 0.0)[0] - g.C)))
        far = float(np.hypot(*P.T).max())
        if id(a) not in best or far > best[id(a)][0]:
            best[id(a)] = (far, a, P)
    for far, a, P in best.values():
        u = _unit(a.place(a.m, 0.0)[0] - a.place(a.m - 1.0, 0.0)[0])
        left = np.array([-u[1], u[0]])
        k, o = P @ u, P @ left                       # 0.55 m from its tip, in the middle of what is there
        end = float(k.max()) - min(0.55, 0.5 * float(np.ptp(k)))
        cut = [oa + (ob - oa) * (end - ka) / (kb - ka) for ka, kb, oa, ob in zip(k, np.roll(k, -1), o, np.roll(o, -1))
               if (ka - end) * (kb - end) < 0]
        if len(cut) < 2:
            continue
        at = g.C + u * end + left * 0.5 * (min(cut) + max(cut))
        th.pole(at, 0.0, 0.75, 0.10, c.post, sides=14)
        th.pole(at, 0.75, 1.1, 0.03, STEEL)
        th.plate(at + u * 0.105, 1.05, u, _signs("keep" if c.keep == "disc" else "keep_plate", way))


def _lamps(g, th) -> None:
    """Street lamps beside roads with pavements."""
    for i, a in enumerate(g.arms):
        if a.prof.kerb <= 0:
            continue
        s = 1.0 if i % 2 else -1.0
        e = a.m - 1.0
        at = _beside(g, a, e, s, max(a.prof.walk - 0.35, 0.4))
        if at is None:
            continue
        to = _unit(a.place(e, 0.0)[0] - at)
        lamp(th, at, to)


def lamp(th, at, to, high: float = 7.0) -> None:
    """A street lamp at ``at``, its arm towards ``to``."""
    th.pole(at, 0.0, 1.0, 0.09, STEEL, sides=12)
    th.pole(at, 1.0, high, (0.07, 0.045), STEEL, sides=12)
    end = at + to * 1.3
    th.pole(at, high, high + 0.25, 0.035, STEEL, foot=at, top=end)
    side = np.array([-to[1], to[0]])
    P = np.array([end + to * x + side * y for x, y in ((-0.1, -0.13), (0.6, -0.10), (0.6, 0.10), (-0.1, 0.13))])
    P = P if _area(P) > 0 else P[::-1]
    V = np.vstack([np.column_stack([P, np.full(4, high + 0.20)]), np.column_stack([P, np.full(4, high + 0.30)])])
    th.add(V, [(0, 2, 1), (0, 3, 2)], (0.8, 0.8, 0.75), at)
    th.add(V, [(4, 5, 6), (4, 6, 7)] + [q for i in range(4) for q in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))],
           STEEL, at)


def _leaves(th, rng, at, z, r, h, n, size, colours, tips=None, share=0.0) -> None:
    """``n`` small leaves over a rounded shrub ``r`` m wide (its half) and ``h`` m high at ``at``, its foot ``z`` m up;
    ``tips``: flowers on ``share`` of its upper leaves. A dark body inside keeps the light from shining through."""
    k = np.arange(10) * (2 * math.pi / 10)
    lo, mid = np.column_stack([np.cos(k), np.sin(k)]), 0.78 * r
    V = np.vstack([np.column_stack([at + lo * mid * 0.8, np.full(10, z)]),
                   np.column_stack([at + lo * mid, np.full(10, z + 0.45 * h)]),
                   np.column_stack([at + lo * mid * 0.6, np.full(10, z + 0.74 * h)]), [[at[0], at[1], z + 0.84 * h]]])
    F = [q for c in (0, 10) for i in range(10)
         for q in ((c + i, c + (i + 1) % 10, c + 10 + (i + 1) % 10), (c + i, c + 10 + (i + 1) % 10, c + 10 + i))]
    F += [(20 + i, 20 + (i + 1) % 10, 30) for i in range(10)]
    th.add(V, F, np.asarray(colours[0]) * 0.45, at)
    u = rng.normal(size=(n, 3))
    u[:, 2] = np.abs(u[:, 2]) * 0.9 - 0.15
    u /= np.linalg.norm(u, axis=1)[:, None]
    p = np.column_stack([at + u[:, :2] * r, z + h * (0.22 + 0.78 * np.maximum(u[:, 2], 0.0)) + 0.25 * h * np.minimum(u[:, 2], 0)])
    p += rng.normal(size=(n, 3)) * 0.05 * r
    d = u + rng.normal(size=(n, 3)) * 0.7                # a leaf leans any way, mostly outwards
    d /= np.linalg.norm(d, axis=1)[:, None]
    e = np.cross(d, rng.normal(size=(n, 3)))
    e /= np.maximum(np.linalg.norm(e, axis=1), 1e-6)[:, None]
    f = np.cross(d, e)
    w = (size * (0.7 + 0.6 * rng.random(n)))[:, None]
    V = np.stack([p - e * w * 0.5 - f * w * 0.6, p + e * w * 0.5 - f * w * 0.6, p + f * w], axis=1).reshape(-1, 3)
    c = np.asarray(colours)[rng.integers(0, len(colours), n)] * (0.75 + 0.5 * np.maximum(u[:, 2:], 0.0))
    if tips is not None:
        m = (rng.random(n) < share) & (u[:, 2] > 0.1)
        c[m] = np.asarray(tips)[rng.integers(0, len(tips), int(m.sum()))]
    V[:, 2] = np.maximum(V[:, 2], 0.0)
    th.add(V, np.arange(3 * n).reshape(-1, 3), np.repeat(c, 3, axis=0), at)


def _planting(g, th) -> None:
    """The island's bed: low flowering shrubs round its edge, higher ones inside, on a large island a small tree with
    several stems in the middle."""
    top = g.Rin - 0.85 - 1.0
    if top < 0.8:
        return
    rng = np.random.default_rng(7)
    tree = top > 3.4
    step = 0.62
    rings = int(top / step)
    for q in range(rings, 0 if tree else -1, -1):
        r = top * q / rings
        share = r / top
        n = max(1, int(2 * math.pi * r / (0.95 * (1.0 if share > 0.55 else 1.15))))
        kind = 0 if share > 0.82 else 1 if share > 0.55 else 2
        half, h, tips, part = ((0.36, 0.42, LAVENDER, 0.42), (0.46, 0.55, None, 0.0), (0.55, 0.85, FLOWER, 0.16))[kind]
        green = (GREEN, PALE, GREEN)[kind]
        for i in range(n):
            k = 2 * math.pi * (i + 0.5 * (q % 2)) / n + 0.12 * rng.normal() / max(r, 1.0)
            at = g.C + (r + 0.05 * rng.normal()) * np.array([math.cos(k), math.sin(k)])
            f = 0.85 + 0.3 * rng.random()
            _leaves(th, rng, at, 0.0, half * f, h * f, int(170 * half / 0.4), 0.085, green, tips, part)
    if tree:
        for i in range(4):
            k = i * 0.5 * math.pi + 0.4
            u = np.array([math.cos(k), math.sin(k)])
            a, b, c = g.C + u * 0.10, g.C + u * 0.32, g.C + u * 0.85
            th.pole(a, 0.0, 1.5, (0.055, 0.045), BARK, foot=g.C, top=b)
            th.pole(b, 1.5, 3.2, (0.045, 0.02), BARK, foot=g.C, top=c)
        for i in range(7):                               # its crown: a few clouds of leaves, never one ball
            k = 2 * math.pi * i / 6 + 0.3
            r, z, w = (0.95, 2.1 + 0.55 * (i % 2), 0.85) if i < 6 else (0.0, 2.9, 1.0)
            _leaves(th, rng, g.C + r * np.array([math.cos(k), math.sin(k)]), z, w, 1.5, 620, 0.12, GREEN)


# --------------------------------------------------------------------------------------------------------------------
# the settings a country gives
# --------------------------------------------------------------------------------------------------------------------

def settings(cid: str, kind: str, roads=()) -> dict:
    """A junction's settings in a country (``road_junctions.move`` / ``add`` take them); "" = plain again."""
    if not cid:
        out = {"country": "", "cycle": False, "zebra": False, "signs": False, "corner": 0.0}
        return out | ({"apron": 0.0, "planting": "none"} if kind == "roundabout" else {"stops": "all"})
    c = COUNTRIES[cid]
    town = bool(roads) and all(r.kerb_h > 0 for r in roads)
    out = {"country": cid, "cycle": c.cycle and town, "zebra": c.zebra, "signs": public(roads)}
    if kind == "roundabout":
        out |= {"apron": c.apron, "planting": "shrubs" if public(roads) else "none", "corner": c.corner}
    else:
        out |= {"stops": c.stops}
    return out


def road_settings(cid: str, road) -> dict:
    """What a road takes from the country: the side driven on, the lines' colour, cycle lanes on a street."""
    lines = road.markings
    if road.cycle and lines == "none":               # (it had none for its cycle lanes only)
        lines = R.KINDS[road.kind].markings
    usual = COUNTRIES[cid].drive if cid else "right"
    drive, centre, mapped = getattr(road, "_place_defaults", (usual, "", None))
    if not cid:
        # Only a supported id can travel to the road material and the country menu.
        colour = "US" if centre == "yellow" else ""
        return {"country": colour, "drive": drive, "cycle": False, "markings": mapped or lines}
    c = COUNTRIES[cid]
    cycle = bool(c.cycle and road.kerb_h > 0 and road.width >= 6.0 and road.surface == "ribbon")
    out = {"country": cid, "drive": drive, "cycle": cycle, "markings": mapped or lines}
    if not mapped and cycle and lines == "centre" and road.width < 9.0:
        out["markings"] = "none"                     # two cycle lanes leave one lane in the middle: no centre line
    return out
