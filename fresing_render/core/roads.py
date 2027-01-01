"""Roads on the terrain (task 0629a; design ``tasks/0629_prep/DESIGN.md``, hand-over ``tasks/0629/ROADS-API.md``).
No Blender.

A road is a **stamp** of ``core/terrain.py`` (``@T.stamp_kind("road")``, ``tasks/0627/TERRAIN-API.md`` §4): it owns
its corridor of ground and is applied on top of the user's work, so moving or removing it leaves no mark.

- **The line:** the clicked points through ``core/path_c2.Line`` – the C2 curve study 0598 settled for everything that
  drives, so a vehicle "along this road" follows exactly the road's line.
- **The levels:** the road's own height line, stored as heights every ~``LEVEL_STEP`` metres along it (``levels``).
  ``fit`` works them out from the ground under the line (smoothed, at most ``max_grade``, through the ``pins``); a
  brush beside or under the road never moves them by itself (the road is like the pad: its height is a setting) –
  with ``follow`` on, ``fit_stale`` fits them again at the end of a stroke that met the road. So ``shape`` depends
  only on the road's settings and the heights so far at the point: exact at any points (the 5 cm fine tiles too).
- **The cross-section** (``section``): carriageway with a crown (``camber``), then either a kerb (an up-stand of
  ``kerb_h``) and a pavement of ``walk`` metres, or a shoulder of ``shoulder`` metres falling 4 %; then the **banks**:
  fill 1 : ``fill`` down to the ground, cut 1 : ``cut`` up to it – one clamp of the heights so far, so a bank follows
  every later brush stroke at once and ends where it meets the ground. ``reach`` caps how far a bank goes (bounds).
- **Paint:** the carriageway's slot (asphalt), the shoulder's (gravel), the pavement's (concrete), a farm track's
  grass strip in the middle – the Map view, the Vehicles lane's grip and 0628's "what grows here" read them.
  ``surface`` "ribbon" = a mesh of its own on top (crisp edges, kerbs, markings – ``mesh``); "paint" = only painted
  ground (a gravel or farm track).
- **Keep:** no plants on the corridor nor within ``reach`` metres of it (0628's contract: ``keep(X, Y, reach)``).
- **Joins (T-junctions):** a road whose end lies on another road's carriageway (``join``) ends there at that road's
  surface (a pin and a plane) and is applied after it (``tier``): its corridor ends on the other road's carriageway
  edge (task 0629b: ``edge_in``, the other's carriageway stays its own) and wins over the other's kerb and pavement
  there; its ribbon is mitred onto that edge (``end_mitre``), the other road's pavement and edge line make way
  (``mesh(road, others)``) – derived, not saved. A joined end always
  lies on its main road: when the main road moves, its side roads follow (``move``).
- **Roads never cross without a junction:** ``add`` / ``move`` / ``join`` refuse in words a road that crosses another
  one – or, with ``cross=True`` (the page), make a crossing there (``core/road_junctions.py``, task 0629d: a stamp of
  its own over the roads). A road on a junction has a clicked point on its middle and carries ``nodes``: its surface is
  the junction's plane there, its ribbon stops at the junction's seam. A road never crosses itself.
- **Which side is driven on** is one value per road (``drive``, "right" today; owner 14 Dec: left-hand traffic later) –
  never hard-coded: ``lane_line`` and the markings' side read it.

Deterministic (CLAUDE.md 8, task 0184): only + - * / sqrt floor and comparisons in what ``shape`` / ``paint`` write.
"""

from __future__ import annotations

import math
from contextlib import contextmanager
from dataclasses import dataclass

import numpy as np

from . import path_c2 as C
from . import terrain as T

LEVEL_STEP = 5.0          # m between stored levels (a 500 m road: 101 numbers)
DENSE = 0.25              # m between the centre line's dense points (chord error on a 15 m bend: 0.5 mm)
EDGE_LINE_IN = 0.30       # m from the carriageway edge to the centre of its paint
EDGE_LINE_W = 0.15        # m, also on the tunnel floor
MESH_STEP = 1.0           # m between the ribbon's cross-sections (sagitta on a 15 m bend: 8 mm)
FIT_STEP = 1.0            # m between the ground samples of ``fit``
VERGE = 0.6               # m of level verge behind a pavement before its bank (> one 0.5 m cell)
LIFT = 0.005              # m the ribbon is drawn over the stamped ground (DESIGN §measured: the ground's quads)
SHOULDER_FALL = 0.04      # shoulders fall 4 % away from the road
WALK_FALL = 0.02          # a pavement falls 2 % towards the kerb
KERB_W = 0.15             # m: the kerb stone's top
KERB_LIP = 0.003          # m: the kerb top's first strip – it stays in a mouth, under a side road's mitred end (0629b)
REACH_MAX = 40.0          # m: the furthest a bank may go (a bank cut off there is a problem in words)
EDGE_SOFT = 0.15          # m: the paint's soft edge
JOIN_FADE = 10.0          # m: a joined end's crown fades out over this
BAND_RAMP = 2.0           # m: a joined end's kerbs and pavements ramp into the main road's pavement over this (0629b)
JOIN_IN = 0.05            # m: a joined end lies this far inside the main road's carriageway edge
LANDING = 6.0             # m: a joined end's last stretch lies at the join's height (a landing; task 0629b)
EDGE_FIT = 33             # steps of the main road's edge a joined end keeps (``edge_in``; ~0.8 m apart)
JOIN_LEN = 10 + 2 * EDGE_FIT  # numbers of a joined end (``ends[k]``; task 0629b – 6 before it)
MITRE_OUT = 0.001         # m: a joined end's kerb and pavement end this far before that edge (task 0629b)
JOIN_SNAP = 5.0           # m: an end further than this beyond the main road's corridor does not join it
PIN_ROUND = 12.0          # m: a pin's smooth bump reaches this far along the road
COARSE = 16               # dense points per coarse segment in ``locate`` (4 m)
FINE_WINDOW = 6           # dense segments either side of the coarse chord's station (a 4 m chord's sagitta on a
#                           6 m bend is 0.33 m: 1.3 segments)
BATCH = 65536             # points per batch of ``locate``'s fine step
AREA_LEN = 24.0           # m of line per refresh rectangle (``areas``)
CHUNK = 4                 # coarse segments per search piece in ``locate``
CROSS_EVERY = 4           # dense points between the points of the line the crossing check compares (1 m)
GRADE_PASSES = 6          # rounding + clipping of the levels (fit)
MAX_TIER = 32             # side roads of side roads … at most this deep
MAX_LEVELS = 20001        # a 100 km road
MAX_LANES = 8

SURFACES = ("ribbon", "paint")
MARKINGS = ("none", "centre", "edges", "edges_centre")
DRIVES = ("right", "left")       # which side of the road is driven on (owner 14 Dec: "right" now, "left" later)


@dataclass(frozen=True)
class RoadKind:
    """A kind of road the user picks first (owner 14 Dec, question 1): the settings a new road of it gets."""
    id: str
    words: str
    width: float          # carriageway, m
    lanes: int            # 1 = one lane both ways (passing places), 2 = one each way
    camber: float         # crown fall each way (share)
    kerb_h: float         # 0 = no kerb
    walk: float           # pavement width behind the kerb (kerb_h > 0 only)
    shoulder: float       # shoulder / verge width (no kerb)
    surface: str          # "ribbon" | "paint"
    markings: str         # "none" | "centre" | "edges" | "edges_centre"
    r_min: float          # tightest bend before a warning, m
    max_grade: float
    fill: float           # bank slopes: horizontal per vertical
    cut: float
    slot: int = 3         # the carriageway's paint slot (default slots: 0 grass, 1 gravel, 3 asphalt, 4 concrete)
    shoulder_slot: int = 1
    middle: float = 0.0   # m: a strip of ``middle_slot`` along the middle (a farm track's grass)
    middle_slot: int = 0
    drive: str = "right"


KINDS = {k.id: k for k in (
    RoadKind("yard", "Yard / site road", 6.0, 2, 0.01, 0.0, 0.0, 0.5, "ribbon", "none", 9.0, 0.08, 2.0, 1.5),
    RoadKind("lane", "Lane", 3.5, 1, 0.025, 0.0, 0.0, 0.75, "ribbon", "none", 12.0, 0.10, 2.0, 1.5),
    RoadKind("road", "Country road", 7.0, 2, 0.025, 0.0, 0.0, 1.5, "ribbon", "edges_centre", 40.0, 0.06, 2.0, 1.5),
    RoadKind("street", "Street with kerbs and pavements", 6.5, 2, 0.025, 0.12, 1.8, 0.0, "ribbon", "centre", 15.0,
             0.08, 2.0, 1.5),
    RoadKind("track", "Gravel track", 5.0, 1, 0.03, 0.0, 0.0, 0.5, "paint", "none", 10.0, 0.12, 1.5, 1.0, slot=1),
    RoadKind("farm", "Farm track", 3.0, 1, 0.02, 0.0, 0.0, 0.4, "paint", "none", 8.0, 0.15, 1.5, 1.0, slot=1,
             shoulder_slot=0, middle=0.9, middle_slot=0),
    # task 0629e: two carriageways of two lanes with a hard shoulder, a green reserve and its guard rail between them; flat
    # across; drawn by core/road_decks.py; no side roads, no crossings: interchanges and bridges
    RoadKind("motorway", "Motorway", 26.2, 4, 0.0, 0.0, 0.0, 1.5, "ribbon", "none", 750.0, 0.05, 2.0, 2.0,
             shoulder_slot=0, middle=3.6, middle_slot=0),
)}
KIND_ORDER = tuple(KINDS)
MOTORWAY = "motorway"


def kind_settings(kind: str) -> dict:
    """The settings a road of ``kind`` gets (``new``; the page's kind switch passes them to ``move``)."""
    k = KINDS.get(kind) if isinstance(kind, str) else None
    if k is None:
        raise T.TerrainError(f"There is no road kind '{kind}' (one of {', '.join(KIND_ORDER)})")
    return {"kind": kind, "width": k.width, "lanes": k.lanes, "camber": k.camber, "kerb_h": k.kerb_h, "walk": k.walk,
            "shoulder": k.shoulder, "surface": k.surface, "markings": k.markings, "max_grade": k.max_grade,
            "fill": k.fill, "cut": k.cut, "slot": k.slot, "shoulder_slot": k.shoulder_slot, "middle": k.middle,
            "middle_slot": k.middle_slot, "drive": k.drive}


def _cr(levels: np.ndarray, u: np.ndarray) -> np.ndarray:
    """Catmull-Rom through uniform ``levels`` at fractional index ``u`` (clipped): arithmetic only."""
    n = len(levels)
    if n == 1:
        return np.full(np.shape(u), float(levels[0]))
    u = np.clip(u, 0.0, n - 1.0)
    i = np.minimum(np.floor(u).astype(np.int64), n - 2)
    f = u - i
    p1 = levels[i]
    p2 = levels[i + 1]
    p0 = np.where(i > 0, levels[np.maximum(i - 1, 0)], 2 * p1 - p2)
    p3 = np.where(i + 2 < n, levels[np.minimum(i + 2, n - 1)], 2 * p2 - p1)
    f2, f3 = f * f, f * f * f
    return 0.5 * (2 * p1 + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f2 + (-p0 + 3 * p1 - 3 * p2 + p3) * f3)


def _num(v, what: str) -> float:
    """A number setting as a float: a tick box value (True / False) or a word is refused, not read as a number."""
    if isinstance(v, (bool, str, bytes)):
        raise T.TerrainError(f"{what} must be a number")
    return T._number(v, what)


@T.stamp_kind("road")
@dataclass
class Road(T.Stamp):
    """One road. Every field is a saved setting (``to_data``); ``new(kind, points)`` fills them from a kind."""
    points: tuple = ((0.0, 0.0), (40.0, 0.0))
    kind: str = "yard"
    width: float = 6.0
    lanes: int = 2
    camber: float = 0.01
    kerb_h: float = 0.0
    walk: float = 0.0
    shoulder: float = 0.5
    surface: str = "ribbon"
    markings: str = "none"
    drive: str = "right"
    max_grade: float = 0.08
    fill: float = 2.0
    cut: float = 1.5
    levels: tuple = (0.0, 0.0)       # the height line, uniform along the road (``fit``)
    reach: float = 10.0              # m a bank may reach past the corridor (``fit`` sets it)
    pins: tuple = ()                 # ((point index, z), …): heights the user typed, a join's end
    follow: bool = True              # fit again after a brush stroke met it
    joins: tuple = ("", "")          # the road its start / end lies on ("" = none)
    ends: tuple = ((), ())           # per joined end: that road's surface there as a plane (x0, y0, z0, gx, gy),
                                     # how far the mouth reaches past the end (m: a skewed end's wedge, ``shape``)
                                     # and that road's carriageway edge (``edge_in``; task 0629b)
    nodes: tuple = ()                # task 0629d: per junction on it (``road_junctions.nodes_of``): the point's index,
                                     # the plane there (z, gx, gy), how far it reaches back / ahead along the road and
                                     # over how many metres the road turns into its own cross-section on each side
    own: tuple = ()                  # task 0629d: the user's own ``levels`` (Follow off) while junctions hold the road at
                                     # theirs – back when the junction goes; () = the levels are its own
    tier: int = 0                    # 1 + the tier of a road it joins: applied after it
    slot: int = 3                    # carriageway paint (asphalt)
    shoulder_slot: int = 1           # gravel
    walk_slot: int = 4               # concrete
    middle: float = 0.0              # m: a strip of ``middle_slot`` along the middle (a farm track's grass)
    middle_slot: int = 0
    country: str = ""                # task 0629d: whose lines it has (``road_look.COUNTRIES``; "" = white)
    cycle: bool = False              # a red cycle lane along both its edges
    over: tuple = ()                 # task 0629e: the roads it passes over on a bridge
    decks: tuple = ()                # … and those bridges: (from, to, height) along it (``bridges``)
    close: bool = False              # task 0863f: its way in from a pin stays near the ground (``PIN_OFF``; a Dutch place)
    dirs: tuple = ((), ())           # an end joined to an interchange: the road's direction there and the port's number
    id: str = "road 1"

    # ---- derived (not saved: leading underscore) -------------------------------------------------------------------
    def __post_init__(self):
        self._key = None
        self._stale = False

    @property
    def order(self):                 # a property: not in vars(), so never saved
        return 30.0 + 0.1 * self.tier

    def line(self) -> C.Line:
        same = getattr(self, "_same", None)                      # task 0834i: the very same points, a town asks 20,000 times
        if same is not None and same[0] is self.points and same[1] is self.dirs and same[2] is self._key:
            return self._line
        key = tuple(tuple(float(v) for v in p) for p in self.points)
        d0, d1 = (tuple(d[:2]) or None for d in self.dirs)
        if d0 or d1:
            key = (*key, d0, d1)
        if self._key != key:
            self._line = C.Line(key[:len(self.points)], DENSE, start_dir=d0, end_dir=d1)
            self._key = key
        fixed = all(type(q) is tuple and all(type(p) is tuple for p in q) for q in (self.points, self.dirs))
        self._same = (self.points, self.dirs, self._key) if fixed else None      # (a list may change in place)
        return self._line

    @property
    def half(self) -> float:
        return 0.5 * self.width

    @property
    def edge(self) -> float:
        """Where the ribbon ends: the carriageway's edge, or the pavement's outer edge behind a kerb."""
        return self.half + (self.walk if self.kerb_h > 0 else 0.0)

    @property
    def outer(self) -> float:
        """Half the corridor: carriageway + shoulder, or + kerb, pavement and a level verge (``VERGE``): the banks
        start at least one ground cell beyond the ribbon, so the ground's quads never rise over its edge."""
        return self.half + (self.walk + VERGE if self.kerb_h > 0 else self.shoulder)

    def check(self):
        if not (isinstance(self.id, str) and self.id.strip()):
            raise T.TerrainError("A road needs a name")
        if self.kind not in KINDS:
            raise T.TerrainError(f"There is no road kind '{self.kind}' (one of {', '.join(KIND_ORDER)})")
        pts = tuple(self.points)
        if len(pts) < 2:
            raise T.TerrainError("A road needs two points or more")
        for p in pts:
            if len(tuple(p)) != 2:
                raise T.TerrainError("A road's points need x and y")
        self.points = tuple(tuple(_num(v, "A road's points") for v in p) for p in pts)
        self.width = _num(self.width, "A road's width")
        if self.width < 1.0:
            raise T.TerrainError("A road needs a width of 1 m or more")
        if self.width > 60.0:
            raise T.TerrainError("A road can be 60 m wide at most")
        if isinstance(self.lanes, bool) or not isinstance(self.lanes, int) or not 1 <= self.lanes <= MAX_LANES:
            raise T.TerrainError(f"A road has 1 to {MAX_LANES} lanes")
        for name, what in (("camber", "camber"), ("kerb_h", "kerb height"), ("walk", "pavement"),
                           ("shoulder", "shoulder"), ("max_grade", "steepest grade"), ("middle", "middle strip"),
                           ("fill", "fill slope"), ("cut", "cut slope"), ("reach", "bank reach")):
            setattr(self, name, _num(getattr(self, name), f"A road's {what}"))
            if getattr(self, name) < 0:
                raise T.TerrainError(f"A road's {what} cannot be below 0")
        if self.camber > 0.2 or self.max_grade > 1.0:
            raise T.TerrainError("A road's camber is at most 20 % and its steepest grade at most 100 %")
        if self.kerb_h > 1.0 or self.walk > 20.0 or self.shoulder > 20.0:
            raise T.TerrainError("A road's kerb is at most 1 m high, its pavement and shoulder at most 20 m wide")
        if self.middle >= self.width:
            raise T.TerrainError("A road's middle strip must be narrower than the road")
        if self.fill <= 0 or self.cut <= 0:
            raise T.TerrainError("A road's banks need a slope above 0 (metres across per metre up)")
        if not 0 <= self.reach <= REACH_MAX:
            raise T.TerrainError(f"A road's banks reach 0 to {REACH_MAX:g} m")
        if self.surface not in SURFACES:
            raise T.TerrainError(f"A road's surface is one of {', '.join(SURFACES)}")
        if self.markings not in MARKINGS:
            raise T.TerrainError(f"A road's markings are one of {', '.join(MARKINGS)}")
        if self.drive not in DRIVES:
            raise T.TerrainError("A road is driven on the right or on the left")
        if not isinstance(self.country, str) or not isinstance(self.cycle, bool):
            raise T.TerrainError("A road's country is a name, its cycle lanes are on or off")
        if not isinstance(self.follow, bool):
            raise T.TerrainError("A road's 'Follow the ground' is on or off")
        lv = tuple(self.levels)
        if not 1 <= len(lv) <= MAX_LEVELS:
            raise T.TerrainError("A road needs its levels")
        self.levels = tuple(_num(v, "A road's levels") for v in lv)
        if len(tuple(self.own)) > MAX_LEVELS:
            raise T.TerrainError("A road's own levels are too many")
        self.own = tuple(_num(v, "A road's own levels") for v in self.own)
        pins = []
        for p in tuple(self.pins):
            if len(tuple(p)) != 2:
                raise T.TerrainError("A road's pinned height is a point number and a height")
            i, z = tuple(p)
            if isinstance(i, bool) or not float(i).is_integer() or not 0 <= int(i) < len(self.points):
                raise T.TerrainError("A road's pinned height is on a point it does not have")
            pins.append((int(i), _num(z, "A road's pinned height")))
        if len({i for i, _z in pins}) != len(pins):
            raise T.TerrainError("A road's point has one pinned height at most")
        self.pins = tuple(pins)
        if len(tuple(self.joins)) != 2 or not all(isinstance(j, str) for j in self.joins):
            raise T.TerrainError("A road has two ends, each joined to a road or to none")
        self.joins = tuple(self.joins)
        if self.id in self.joins:
            raise T.TerrainError("A road cannot join itself")
        if len(tuple(self.ends)) != 2:
            raise T.TerrainError("A road has two ends")
        self.ends = tuple(tuple(_num(v, "A road's joined end") for v in e) for e in self.ends)
        if any(len(e) not in (0, 6, JOIN_LEN) for e in self.ends):
            raise T.TerrainError(f"A road's joined end is a plane, its mouth and the other road's edge: {JOIN_LEN} "
                                 "numbers")
        self.nodes = tuple(tuple(_num(v, "A road's crossing") for v in n) for n in self.nodes)
        if any(len(n) != 8 or not 0 <= n[0] < len(self.points) for n in self.nodes):
            raise T.TerrainError("A road's crossing is a point, a plane and how far it reaches: 8 numbers")
        if not all(isinstance(v, str) for v in self.over) or self.id in self.over:
            raise T.TerrainError("A road passes over other roads, by their names")
        self.over = tuple(self.over)
        self.decks = tuple(tuple(_num(v, "A road's bridge") for v in d) for d in self.decks)
        if any(len(d) != 3 or d[1] <= d[0] for d in self.decks):
            raise T.TerrainError("A road's bridge is where it starts, where it ends and its height")
        if len(tuple(self.dirs)) != 2 or any(len(d) not in (0, 3) for d in self.dirs):
            raise T.TerrainError("A road's end on an interchange is a direction and that end's number")
        self.dirs = tuple(tuple(_num(v, "A road's end on an interchange") for v in d) for d in self.dirs)
        if isinstance(self.tier, bool) or not isinstance(self.tier, int) or not 0 <= self.tier <= MAX_TIER:
            raise T.TerrainError(f"Side roads of side roads go {MAX_TIER} deep at most")
        for s in (self.slot, self.shoulder_slot, self.walk_slot, self.middle_slot):
            if isinstance(s, bool) or not (isinstance(s, int) and -1 <= s < T.SLOTS):
                raise T.TerrainError(f"A road's ground slots are 0 to {T.SLOTS - 1}, or -1 for no paint")
        try:
            ln = self.line()
        except ValueError as e:
            raise T.TerrainError(f"A road's line: {e}") from None
        if ln.turns_back():
            raise T.TerrainError("A road cannot turn straight back on itself – draw the way back as a second road")

    # ---- geometry ----------------------------------------------------------------------------------------------------
    keep_near = True
    skip_distant = True

    @property
    def tight(self):
        # The mitre of a skewed join can run past the normal bank bounds.
        return not any(len(e) >= JOIN_LEN for e in self.ends)

    def bounds(self):
        xy = self.line().xy
        r = self.outer + self.reach + 1.0
        return (float(xy[:, 0].min()) - r, float(xy[:, 1].min()) - r,
                float(xy[:, 0].max()) + r, float(xy[:, 1].max()) + r)

    def areas(self):
        """One rectangle per ``AREA_LEN`` metres of line, each as wide as the corridor and its banks (a change
        refreshes the corridor's tiles, not the whole bounds box: ``Terrain.refresh_areas``)."""
        ln = self.line()
        r = self.outer + self.reach + 1.0
        n = max(1, int(math.ceil(ln.length / AREA_LEN)))
        cut = np.searchsorted(ln.s, np.linspace(0.0, ln.length, n + 1))
        out = []
        for i in range(n):
            xy = ln.xy[cut[i]:max(cut[i + 1] + 1, cut[i] + 2)]
            out.append((float(xy[:, 0].min()) - r, float(xy[:, 1].min()) - r,
                        float(xy[:, 0].max()) + r, float(xy[:, 1].max()) + r))
        return out

    def meets(self, rect) -> bool:
        """Does ``rect`` (x0, y0, x1, y1) meet one of the road's areas?"""
        return any(not (rect[2] < a[0] or rect[0] > a[2] or rect[3] < a[1] or rect[1] > a[3]) for a in self.areas())

    def locate(self, X, Y, far: float | None = None):
        """For points X, Y (any shape): station ``s`` (clipped to the road), signed offset ``o`` (+ = left),
        overshoot ``a`` past an end (0 along the road), and ``near`` (False: further than ``far`` from the line –
        its s / o / a mean nothing). Two levels: the nearest piece of a coarse line (every ``COARSE`` dense points),
        then the nearest dense segment in it and its two neighbours."""
        X = np.asarray(X, float)
        Y = np.asarray(Y, float)
        shp = X.shape
        x, y = X.ravel(), Y.ravel()
        ln = self.line()
        P, S = ln.xy, ln.s
        far = (self.outer + self.reach + 1.0) if far is None else far
        nseg = len(P) - 1
        # These arrays belong to the immutable sampled line, not to the
        # road's settings. Moving a point replaces the line.
        search = getattr(ln, "_search", None)
        if search is None:
            ci = np.r_[np.arange(0, nseg, COARSE), nseg]
            dx, dy = np.diff(P, axis=0).T
            search = ln._search = (P[ci], S[ci], dx, dy, dx * dx + dy * dy)
        coarse, Sc, vx, vy, lengths = search
        kc, dc, tc = _nearest_segment(coarse, x, y, far + 1.0)
        bs = np.zeros(x.shape)
        bo = np.zeros(x.shape)
        best = np.full(x.shape, np.inf)
        idx = np.nonzero(kc >= 0)[0]
        W = 2 * FINE_WINDOW + 1
        for b0 in range(0, len(idx), BATCH):
            q = idx[b0:b0 + BATCH]
            s_c = Sc[kc[q]] + tc[q] * (Sc[kc[q] + 1] - Sc[kc[q]])     # the station on the coarse chord
            first = np.clip(np.searchsorted(S, s_c) - 1 - FINE_WINDOW, 0, max(nseg - W, 0))
            seg = first[:, None] + np.arange(min(W, nseg))
            ax, ay = P[seg, 0], P[seg, 1]
            dx, dy, L2 = vx[seg], vy[seg], lengths[seg]
            px, py = x[q, None], y[q, None]
            t = np.clip(((px - ax) * dx + (py - ay) * dy) / L2, 0.0, 1.0)
            qx, qy = ax + t * dx - px, ay + t * dy - py
            d2 = qx * qx + qy * qy
            k = d2.argmin(1)
            r = np.arange(len(q))
            sk = seg[r, k]
            tk = t[r, k]
            best[q] = d2[r, k]
            bs[q] = S[sk] + tk * (S[sk + 1] - S[sk])
            bo[q] = (dx[r, k] * (y[q] - P[sk, 1]) - dy[r, k] * (x[q] - P[sk, 0])) / np.sqrt(L2[r, k])
        # an end: the overshoot along the end's tangent, the offset across it
        L = ln.length
        bs = np.where(bs >= L - 1e-9, L, bs)
        a = np.zeros(x.shape)
        for end, s_end, sign in ((0, 0.0, -1.0), (-1, L, 1.0)):
            on = np.isfinite(best) & (bs == s_end)
            if on.any():
                tx, ty = ln.t[end]
                ex, ey = x[on] - P[end, 0], y[on] - P[end, 1]
                along = sign * (ex * tx + ey * ty)
                a[on] = np.maximum(along, 0.0)
                bo[on] = tx * ey - ty * ex
        near = np.isfinite(best) & (best <= far * far)
        return bs.reshape(shp), bo.reshape(shp), a.reshape(shp), near.reshape(shp)

    def z_centre(self, s):
        """The road's height line at stations ``s`` (m)."""
        L = self.line().length
        lv = np.asarray(self.levels, float)
        u = np.asarray(s, float) / (L if L > 0 else 1.0) * (len(lv) - 1)
        return _cr(lv, u)

    def z_own(self, s):
        """``z_centre`` as the user made it: without what the junctions on it do."""
        if not self.own:
            return self.z_centre(s)
        L = self.line().length
        return _cr(np.asarray(self.own, float), np.asarray(s, float) / (L if L > 0 else 1.0) * (len(self.own) - 1))

    def section(self, s, o):
        """The road's own surface at station s, offset o (m): crown, kerb + pavement or shoulder; outside the
        corridor (|o| > outer) the corridor's outer edge height (the banks start there). Near a joined end the
        carriageway turns into the other road's surface there (``ends``: a plane taken at the join) – the mouth meets
        it without a step, whatever that road's grade and crown."""
        s = np.asarray(s, float)
        o = np.asarray(o, float)
        zc = self.z_centre(s)
        d = np.abs(o)
        h, w = self.half, self.outer
        oc = np.clip(o, -h, h)
        carr = zc - self.camber_at(s) * np.abs(oc)
        side = carr                                       # what the kerb / pavement / shoulder stand on
        if any(self.ends) or self.nodes:
            ln = self.line()
            L = ln.length
            c, tg, _k = ln.at(s)
            px, py = c[..., 0] - tg[..., 1] * oc, c[..., 1] + tg[..., 0] * oc
            ow = np.clip(o, -w, w)                        # (task 0629b: the pavement follows the plane at its own
            qx, qy = c[..., 0] - tg[..., 1] * ow, c[..., 1] + tg[..., 0] * ow   # point – the main road's grade)
            for k, pl in enumerate(self.ends):
                if not pl:
                    continue
                x0, y0, z0, gx, gy = pl[:5]
                wgt = T.smoothstep(JOIN_FADE, 0.0, s if k == 0 else L - s)
                carr = carr + (z0 + gx * (px - x0) + gy * (py - y0) - carr) * wgt
                side = side + (z0 + gx * (qx - x0) + gy * (qy - y0) - side) * wgt
            for i, z0, gx, gy, back, ahead, fb, fa in self.nodes:      # task 0629d: a junction's plane
                x0, y0 = self.points[int(i)]
                e = s - _pin_s(self, int(i))
                wgt = T.smoothstep(fb, 0.0, np.maximum(-e - back, 0.0)) * T.smoothstep(fa, 0.0, np.maximum(e - ahead, 0.0))
                carr = carr + (z0 + gx * (px - x0) + gy * (py - y0) - carr) * wgt
                side = side + (z0 + gx * (qx - x0) + gy * (qy - y0) - side) * wgt
        beyond = np.minimum(np.maximum(d - h, 0.0), w - h)
        if self.kerb_h > 0:
            return np.where(d > h, side + self.kerb_h + WALK_FALL * np.minimum(beyond, self.walk), carr)
        return np.where(d > h, side - SHOULDER_FALL * beyond, carr)

    def in_node(self, s):
        """Task 0629d: the stations that lie on a junction (its own ribbon and surface there)."""
        out = np.zeros(np.shape(s), bool)
        for i, _z, _gx, _gy, back, ahead, _fb, _fa in self.nodes:
            e = np.asarray(s, float) - _pin_s(self, int(i))
            out |= (e >= -back) & (e <= ahead)
        return out

    def on_deck(self, s):
        """Task 0629e: the stations on a bridge (the ground there is not the road's)."""
        out = np.zeros(np.shape(s), bool)
        for a, b, _z in self.decks:
            out |= (np.asarray(s, float) > a) & (np.asarray(s, float) < b)
        return out

    def _under(self, s, o, a, near, H, out):
        """The ground at a bridge: as it was, but the slopes under the bridge's ends, and nothing higher than its deck."""
        d = np.abs(o) - self.edge
        for p0, p1, z in self.decks:
            m = near & (a <= 0.0) & (s > p0) & (s < p1)
            if m.any():
                h = np.minimum(H[m], np.where(d[m] < 2.0, z - D.DECK - 0.1, np.inf))
                out[m] = np.maximum(h, D.slope_under(z, np.minimum(s[m] - p0, p1 - s[m]), d[m]))
        return out

    def _end_regions(self, X, Y, s, o, a):
        """Task 0629b: at a joined end (``ends[k]`` with the main road's edge, ``edge_in``) the corridor ends ON the main
        road's carriageway edge: ``in_main`` = points
        past that line (the main road's carriageway – a skewed end's corner there stays the main road's, no kerb or
        pavement step in it), ``more`` = points past the end but not yet at the line (the obtuse corner of a skewed
        end: the corridor carries on to the line). Both False without such an end."""
        in_main = np.zeros(np.shape(X), bool)
        more = np.zeros(np.shape(X), bool)
        L = self.line().length
        span = 2.0 * self.outer + 2.0
        for k, pl in enumerate(self.ends):
            if len(pl) < JOIN_LEN:
                continue
            past = edge_in(pl, X, Y)
            near = (s <= span) if k == 0 else (s >= L - span)
            at_end = (s <= 0.0) if k == 0 else (s >= L)
            in_main |= near & (past > 0.0)
            more |= near & at_end & (a > 0.0) & (a <= span) & (past <= 0.0) & (np.abs(o) <= self.outer)
        return in_main, more

    def cover(self, X, Y, margin: float = 0.0, side: float | None = None):
        """Task 0629b: the points the ribbon covers (``mesh``), ``margin`` m inside its edge: across ``edge`` (or
        ``side``), along the line – and at a joined end up to its mitre on the main road's edge (``end_mitre``)."""
        w = (self.edge if side is None else side) - margin
        s, o, a, near = self.locate(X, Y, far=w + 1.0)
        L = self.line().length
        out = near & (np.abs(o) <= w)
        along = (a <= 0.0) & (s >= max(margin, 0.0)) & (s <= L - max(margin, 0.0))
        span = 2.0 * self.outer + 2.0
        for k, pl in enumerate(self.ends):
            if len(pl) < JOIN_LEN:
                continue
            nr = (s <= span) if k == 0 else (s >= L - span)
            ok = edge_in(pl, X, Y) <= self._end_at(o) - margin
            at_end = (s <= 0.0) if k == 0 else (s >= L)
            along = np.where(nr, ok & (at_end | (a <= 0.0)) & (a <= span), along)
        if self.nodes:
            along = along & ~self.in_node(s)
        if self.decks:
            along = along & ~self.on_deck(s)
        return out & along

    def _end_at(self, o):
        """How far past the main road's edge a joined end's column at offset ``o`` ends (``edge_in``): the carriageway
        ``JOIN_IN`` inside it (on the main carriageway's surface), a kerb or pavement ``MITRE_OUT`` before it (on its
        own surface – the main road's kerb face stands there)."""
        return np.where(np.abs(o) > self.half + 1e-6, -MITRE_OUT, JOIN_IN)

    def ribbon_at_end(self, X, Y, margin: float = 0.0):
        """Task 0629b: the points of this road's ribbon (``edge`` + ``margin``) near a joined end, up to the main road's
        carriageway edge – where the main road's kerb and pavement make way for it (``mouth_gaps``; its verge beyond
        stays the main road's pavement)."""
        s, o, a, near = self.locate(X, Y, far=self.edge + margin + 1.0)
        L = self.line().length
        span = 2.0 * self.outer + 2.0
        out = np.zeros(np.shape(s), bool)
        for k, pl in enumerate(self.ends):
            if len(pl) < JOIN_LEN:
                continue
            nr = (s <= span) if k == 0 else (s >= L - span)
            out |= near & nr & (np.abs(o) <= self.edge + margin) & (a <= span) & (edge_in(pl, X, Y) <= JOIN_IN)
        return out

    def end_mitre(self, k: int, offsets) -> np.ndarray:
        """Task 0629b: the station (m, may lie past the line's ends) where the ribbon's column at offset ``o`` ends
        on a joined end ``k``: on the main road's edge (``_end_at``). A free end: the line's end."""
        ln = self.line()
        L = ln.length
        o = np.asarray(offsets, float)
        pl = self.ends[k]
        if len(pl) < JOIN_LEN:
            return np.full(o.shape, 0.0 if k == 0 else L)
        P0 = ln.xy[0] if k == 0 else ln.xy[-1]
        t0 = ln.t[0] / np.hypot(*ln.t[0]) if k == 0 else ln.t[-1] / np.hypot(*ln.t[-1])
        te = -t0 if k == 0 else t0                        # out of the road
        n = np.array([-t0[1], t0[0]])
        ix, iy = pl[6], pl[7]
        dn = te[0] * ix + te[1] * iy
        if dn < 0.2:                                      # (a join this skewed is refused; keep the plain end)
            return np.full(o.shape, 0.0 if k == 0 else L)
        target = self._end_at(o)
        e0 = float(edge_in(pl, np.array([P0[0]]), np.array([P0[1]]))[0])
        d = (-o * (n[0] * ix + n[1] * iy) - (target - e0)) / dn
        lim = 2.0 * self.outer + 1.0
        for _ in range(5):                                # the edge and the line bend: a few steps on the line itself
            d = np.clip(d, -lim, lim)
            P = self.place(-d if k == 0 else L + d, o)
            d = d - (edge_in(pl, P[:, 0], P[:, 1]) - target) / dn
        d = np.clip(d, -lim, lim)
        return -d if k == 0 else L + d

    def place(self, s, o) -> np.ndarray:
        """Task 0629b: (N x 2) points at stations ``s`` and offsets ``o``; a station past an end goes on straight
        along that end's tangent (a mitred end)."""
        ln = self.line()
        s = np.asarray(s, float)
        o = np.broadcast_to(np.asarray(o, float), s.shape)
        sc = np.clip(s, 0.0, ln.length)
        xy, tg, _k = ln.at(sc)
        ex = s - sc
        return np.stack([xy[:, 0] + tg[:, 0] * ex - tg[:, 1] * o, xy[:, 1] + tg[:, 1] * ex + tg[:, 0] * o], -1)

    def camber_at(self, s):
        """The crown fades out over the last ``JOIN_FADE`` metres to a joined end (the mouth meets the other road's
        surface without a dip)."""
        c = np.full(np.shape(s), float(self.camber))
        L = self.line().length
        if self.joins[0]:
            c = c * T.smoothstep(0.0, JOIN_FADE, np.asarray(s, float))
        if self.joins[1]:
            c = c * T.smoothstep(L, L - JOIN_FADE, np.asarray(s, float))
        return c

    def outer_z(self, s):
        """The corridor's outer edge height (where the banks start)."""
        return self.section(s, np.full(np.shape(s), self.outer))

    # ---- the stamp protocol ------------------------------------------------------------------------------------------
    def shape(self, X, Y, H):
        s, o, a, near = self.locate(X, Y)
        if any(self.dirs):                                # task 0629e: past an end on an interchange the ground is its
            for k, e in enumerate((0.0, self.line().length)):
                if self.dirs[k]:
                    near = near & ~((a > 0.0) & (s == e))
        if not near.any():
            return H
        H = np.asarray(H, float)
        # A long street can cross just a corner of the requested grid. A mitred
        # end may run beyond the bank, so keep its full query.
        if not any(self.ends) and near.size > 64 and not near.all() and near.shape == H.shape:
            out = H.copy()
            out[near] = self._banks(X, Y, H[near], s[near], o[near], a[near], near[near])
            return out
        return self._banks(X, Y, H, s, o, a, near)

    def _banks(self, X, Y, H, s, o, a, near):
        d = np.abs(o)
        inside = near & (a <= 0.0) & (d <= self.outer)
        road = self.section(s, o)
        # banks: distance outside the corridor (along an end too)
        D = np.sqrt(np.maximum(d - self.outer, 0.0) ** 2 + a * a)
        ze = road  # section already clamps to the outer edge
        low = ze - D / self.fill            # a fill bank falls this way
        high = ze + D / self.cut            # a cut bank rises this way
        banked = np.minimum(np.maximum(H, low), high)
        # past the reach: back to the ground over the last 2 m (a bank cut off there is a problem in words)
        k = T._fall(self.reach, max(self.reach - 2.0, 0.0), D)
        banked = H + (banked - H) * k
        out = np.where(near, banked, H)
        out = np.where(inside, road, out)
        if any(len(e) >= JOIN_LEN for e in self.ends):
            in_main, more = self._end_regions(X, Y, s, o, a)
            out = np.where(more, road, out)               # (s is clipped to the end: the end's own section)
            out = np.where(in_main & near, H, out)
            out = self._main_band(X, Y, s, a, near, (inside | more) & (d <= self.half), H, out)
        if any(self.ends):
            out = self._mouth(X, Y, s, o, a, near, out)
        if self.decks:
            out = self._under(s, o, a, near, H, out)
        return out

    def _main_band(self, X, Y, s, a, near, own, H, out):
        """Task 0629b: beside a joined end, the main road's kerb, pavement and verge (``pl[9]`` past its carriageway
        edge) stay the main road's – this road's banks would lift its pavement over the main road's ribbon, and its
        own kerbs and pavements run into the main road's pavement there (the kerb face takes the step). 1 there, 0
        ``BAND_RAMP`` further out, never on this road's carriageway ``own``."""
        X = np.asarray(X, float)
        Y = np.asarray(Y, float)
        L = self.line().length
        span = 2.0 * self.outer + 2.0
        for k, pl in enumerate(self.ends):
            if len(pl) < JOIN_LEN:
                continue
            nr = (s <= span) if k == 0 else (s >= L - span)
            band = pl[9]
            past = edge_in(pl, X, Y)
            w = T.smoothstep(-band - BAND_RAMP, -band, past) * (near & nr & (a <= span) & ~own)
            if not w.any():
                continue
            out = out + (np.where(past >= -band, H, band_height(pl, X, Y)) - out) * w   # out there: the edge's height
        return out

    def _mouth(self, X, Y, s, o, a, near, out):
        """Past a joined end, as far as the end's mouth reaches (``ends[k][5]``): the main road's kerb or pavement
        that a skewed end leaves in front of the carriageway comes down to the main carriageway's plane – a dropped
        kerb – so the wheels meet no step. Only what lies above that plane comes down; the main road's carriageway
        itself (``_end_regions``) is left as it is."""
        in_main = None
        if any(len(e) >= JOIN_LEN for e in self.ends):
            in_main, _more = self._end_regions(X, Y, s, o, a)
        L = self.line().length
        X = np.asarray(X, float)
        Y = np.asarray(Y, float)
        for k, pl in enumerate(self.ends):
            if not pl or pl[5] <= 0:
                continue
            x0, y0, z0, gx, gy, reach = pl[:6]
            at_end = (s <= 0.0) if k == 0 else (s >= L)
            m = near & at_end & (a > 0.0) & (a <= reach)
            if not m.any():
                continue
            zp = z0 + gx * (X - x0) + gy * (Y - y0)
            wgt = T.smoothstep(self.half + 0.3, self.half, np.abs(o)) * m
            if in_main is not None:
                wgt = wgt * ~in_main                       # (the main road's carriageway is its own)
            out = out + (np.minimum(out, zp) - out) * wgt
        return out

    def _weights(self, X, Y):
        s, o, a, near = self.locate(X, Y, far=self.outer + 1.0)
        d = np.abs(o)
        along = T.smoothstep(EDGE_SOFT, 0.0, a) * near
        if self.decks:
            along = along * ~self.on_deck(s)
        to = self.half - (I.UNDER + EDGE_SOFT if self.kind == MOTORWAY else 0.0)
        carr = T.smoothstep(to + EDGE_SOFT, to, d) * along
        mid = None
        if self.middle > 0:
            m2 = 0.5 * self.middle
            mid = T.smoothstep(m2 + EDGE_SOFT, max(m2 - EDGE_SOFT, 0.0), d) * carr
            carr = carr - mid
        # (task 0629d: under a pavement's own ribbon the paint ends 0.6 m in: past its edge the 0.5 m ground showed teeth)
        side_to = max(self.edge - 0.6, self.half) if self.kerb_h > 0 else self.outer
        side = T.smoothstep(side_to + EDGE_SOFT, side_to, d) * along * (1.0 - carr - (mid if mid is not None else 0.0))
        return carr, side, mid

    def paint(self, X, Y, W):
        carr, side, mid = self._weights(X, Y)
        if not (carr.any() or side.any() or (mid is not None and mid.any())):
            return None
        s2 = self.walk_slot if self.kerb_h > 0 else self.shoulder_slot
        if s2 >= 0:
            W = T._give(W, s2, side)
        if self.slot >= 0:
            W = T._give(W, self.slot, carr)
        if mid is not None and self.middle_slot >= 0:
            W = T._give(W, self.middle_slot, mid)
        return W

    def keep(self, X, Y, reach: float = 0.0):
        """0628's contract: 0 on the corridor, rising to 1 over 1 m from ``reach`` metres beyond it."""
        s, o, a, near = self.locate(X, Y, far=self.outer + reach + 2.0)
        D = np.sqrt(np.maximum(np.abs(o) - self.outer, 0.0) ** 2 + a * a)
        k = T.smoothstep(0.5 + reach, 1.5 + reach, D)
        if self.nodes:                                     # (the junction's own keep: its island may have plants)
            near = near & ~self.in_node(s)
        return np.where(near, k, 1.0)

    def base_changed(self, rect):
        """A brush changed the ground: the banks follow at once (``_refresh`` of the brushed window runs ``shape``
        there); the levels only when ``follow`` is on, at the stroke's end (``fit_stale``) – never per dab."""
        if self.follow and self.meets(rect):
            self._stale = True
        return None


# --------------------------------------------------------------------------------------------------------------------
# crossings: two roads (or one road with itself) never cross without a junction
# --------------------------------------------------------------------------------------------------------------------

def _thin(road: Road) -> np.ndarray:
    xy = road.line().xy
    return np.vstack([xy[::CROSS_EVERY], xy[-1:]])


def _segments_cross(A: np.ndarray, B: np.ndarray, same: bool = False) -> np.ndarray:
    """Points where polyline A crosses polyline B (k x 2). ``same``: A is B – neighbouring pieces do not count."""
    out = []
    na, nb = len(A) - 1, len(B) - 1
    if na < 1 or nb < 1:
        return np.zeros((0, 2))
    b0, b1 = B[:-1], B[1:]
    blo, bhi = np.minimum(b0, b1), np.maximum(b0, b1)
    step = 256
    for i0 in range(0, na, step):
        i1 = min(na, i0 + step)
        a0, a1 = A[i0:i1], A[i0 + 1:i1 + 1]
        lo, hi = np.minimum(a0, a1).min(0), np.maximum(a0, a1).max(0)
        sel = np.nonzero((bhi[:, 0] >= lo[0]) & (blo[:, 0] <= hi[0]) & (bhi[:, 1] >= lo[1]) & (blo[:, 1] <= hi[1]))[0]
        if not len(sel):
            continue
        p, r = a0[:, None, :], (a1 - a0)[:, None, :]
        q, sv = b0[sel][None, :, :], (b1[sel] - b0[sel])[None, :, :]
        den = r[..., 0] * sv[..., 1] - r[..., 1] * sv[..., 0]
        qp = q - p
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (qp[..., 0] * sv[..., 1] - qp[..., 1] * sv[..., 0]) / den
            u = (qp[..., 0] * r[..., 1] - qp[..., 1] * r[..., 0]) / den
        hit = (np.abs(den) > 1e-12) & (t >= 0) & (t < 1) & (u >= 0) & (u < 1)
        if same:
            ia = (np.arange(i0, i0 + len(a0)))[:, None]
            hit &= np.abs(ia - sel[None, :]) > 1
        ii, jj = np.nonzero(hit)
        if len(ii):
            out.append(a0[ii] + r[ii, 0] * t[ii, jj][:, None])
    return np.vstack(out) if out else np.zeros((0, 2))


def _join_points(road: Road, other: Road) -> list:
    """The points where ``road`` and ``other`` meet by a join (either way)."""
    pts = []
    for a, b in ((road, other), (other, road)):
        for k, j in enumerate(a.joins):
            if j == b.id:
                pts.append(np.array(a.points[0 if k == 0 else -1], float))
    return pts


def _hits(t: T.Terrain, road: Road, touch: bool = False) -> list:
    """[(the other road, (x, y))]: where ``road`` crosses another road away from a join or a junction they share
    (task 0629d), along ``road``. ``touch``: an end exactly on the other's line counts too, whichever way it is drawn."""
    def ends(r):                                     # (a micrometre longer)
        P = _thin(r)
        if not touch:
            return P
        P = P[:-1] if len(P) > 2 and (P[-1] == P[-2]).all() else P
        a, b = P[0] - P[1], P[-1] - P[-2]
        return np.vstack([P[0] + a * (1e-6 / np.hypot(*a)), P[1:-1], P[-1] + b * (1e-6 / np.hypot(*b))])

    A = ends(road)
    out = []
    js = J.junctions(t)
    for o in roads(t):
        if o.id == road.id or o.id in road.over or road.id in o.over:
            continue
        x0, y0, x1, y1 = road.bounds()
        b = o.bounds()
        if b[2] < x0 or b[0] > x1 or b[3] < y0 or b[1] > y1:
            continue
        hits = _segments_cross(A, ends(o))
        if not len(hits):
            continue
        for jp in _join_points(road, o):
            d = np.sqrt(((hits - jp) ** 2).sum(1))
            hits = hits[d > road.outer + o.outer + 2.0]
        for j in js:
            if tuple(j.at) in road.points and tuple(j.at) in o.points:
                d = np.sqrt(((hits - np.array(j.at)) ** 2).sum(1))
                hits = hits[d > (j.radius if j.kind == "roundabout" else 1.5)]
        out += [(o, (float(h[0]), float(h[1]))) for h in hits]
    return out


def crossing(t: T.Terrain, road: Road) -> str | None:
    """Why ``road`` may not stand on ``t`` as it is (it crosses another road, or itself, away from a join and a
    junction), in words – or None."""
    A = _thin(road)
    if len(_segments_cross(A, A, same=True)):
        return "A road cannot cross itself – draw it as two roads and join one to the other"
    for iv in I.interchanges(t):
        why = iv.blocks(road)
        if why:
            return why
    for o, _xy in _hits(t, road):
        if MOTORWAY in (road.kind, o.kind):
            return f"This road crosses '{o.id}': a motorway is crossed on a bridge – draw the road across it"
        return (f"This road crosses '{o.id}'. Roads that cross need a crossing: draw the road across it, or end this "
                f"road on '{o.id}' to join it there")
    return None


# --------------------------------------------------------------------------------------------------------------------
# making, fitting, joining
# --------------------------------------------------------------------------------------------------------------------

def new(kind: str, points, id: str = "road 1", **settings) -> Road:
    """A road of a kind (``KINDS``) through points; its levels are fitted when it is added (``add``)."""
    try:
        pts = tuple(tuple(map(float, p)) for p in points)
    except (TypeError, ValueError):
        raise T.TerrainError("A road's points need x and y numbers") from None
    r = Road(points=pts, id=id, **kind_settings(kind))
    for name, v in settings.items():
        if name.startswith("_") or name not in r.settings():
            raise T.TerrainError(f"A road has no setting '{name}'")
        setattr(r, name, v)
    return r


def _below(t, road):
    """The centre and the six bank readings in a fit share one stamp order."""
    order = road.order
    return sorted((st for st in t.stamps if st.order < order and st.id != road.id
                   and type(st).shape is not T.Stamp.shape), key=lambda st: st.order)


def ground_under(t: T.Terrain, road: Road, x, y, *, below=None):
    """The ground a road sits on at points: the base + every stamp applied before it (not itself)."""
    X = np.asarray(x, float)
    Y = np.asarray(y, float)
    H = t._bilinear(t.base, X, Y).astype(np.float64)
    for st in _below(t, road) if below is None else below:
        H = st.shape(X, Y, H)
    return H


def _box(z: np.ndarray, n: int) -> np.ndarray:
    """A moving mean over 2n + 1 samples, ends held (cumulative sums: arithmetic only)."""
    if n <= 0 or len(z) < 3:
        return z
    p = np.concatenate([np.full(n, z[0]), z, np.full(n, z[-1])])
    c = np.concatenate([[0.0], np.cumsum(p)])
    return (c[2 * n + 1:] - c[:-2 * n - 1]) / (2 * n + 1)


def _pin_s(road: Road, i: int) -> float:
    ks = road.line().knot_s
    return float(ks[min(max(int(i), 0), len(ks) - 1)])


def _clip_grade(z: np.ndarray, g: float) -> np.ndarray:
    """Every step at most ``g``, both ways: the mean of a pass forward-then-back and one back-then-forward, so the
    heights do not depend on which end the road was drawn from (each pass keeps the limit, so their mean does)."""
    m = len(z)

    def once(z):
        z = [float(v) for v in z]
        for i in range(1, m):
            z[i] = min(max(z[i], z[i - 1] - g), z[i - 1] + g)
        for i in range(m - 2, -1, -1):
            z[i] = min(max(z[i], z[i + 1] - g), z[i + 1] + g)
        return np.array(z)

    return 0.5 * (once(z) + once(z[::-1])[::-1])


PIN_OFF = 1.0             # m: a gentle way in that leaves the ground by so much more than a steep one is not taken (``Road.close``)
PIN_TENT = 0.5            # a pin pulls the ground line in at this share of the steepest grade (room to round it)
PIN_SLOPE = 0.3           # share of the steepest grade a pin's last correction may add (``_pinned``)


def _pinned(road: Road, lv: np.ndarray) -> tuple:
    """The levels with every pinned height exact: a smooth bump round each pin, wide enough that it adds at most
    ``PIN_SLOPE`` of the steepest grade (never narrower than ``PIN_ROUND``)."""
    lv = np.asarray(lv, float).copy()
    if road.nodes or road.decks:
        return _noded(road, lv)
    if road.pins:
        L = road.line().length
        n = len(lv)
        st = np.linspace(0.0, L, n)
        g = road.max_grade
        for _ in range(3):
            for i, v in road.pins:
                sp = _pin_s(road, i)
                now = float(_cr(lv, np.array([sp / L * (n - 1)]))[0])
                d = float(v) - now
                w = PIN_ROUND if g <= 0 else max(PIN_ROUND, 1.5 * abs(d) / (PIN_SLOPE * g))
                lv = lv + d * T.smoothstep(w, 0.0, np.abs(st - sp))
    return tuple(float(v) for v in lv)


def _node_z(road: Road, node, s) -> np.ndarray:
    """A junction's plane under the road's centre at stations ``s`` (held at the junction's two ends); a bridge's height."""
    if len(node) == 3:
        return np.full(np.shape(s), float(node[2]))
    i, z0, gx, gy, back, ahead, _fb, _fa = node
    sc = _pin_s(road, int(i))
    xy, _t, _k = road.line().at(np.clip(np.asarray(s, float), sc - back, sc + ahead))
    x0, y0 = road.points[int(i)]
    return z0 + gx * (xy[..., 0] - x0) + gy * (xy[..., 1] - y0)


def _noded(road: Road, lv: np.ndarray) -> tuple:
    """Task 0629d: ``_pinned`` for a road with junctions: the levels on each junction are its plane's; what that moves
    fades out beyond it, and the pinned heights away from the junctions stay exact."""
    L = road.line().length
    n = len(lv)
    st = np.linspace(0.0, L, n)
    g = road.max_grade
    zones = []
    for nd in road.nodes:
        sc = _pin_s(road, int(nd[0]))
        zones.append((nd, sc - nd[4], sc + nd[5]))
    zones += [(d, d[0], d[1]) for d in road.decks]
    step = st[1] - st[0]

    def width(d):
        return PIN_ROUND if g <= 0 else max(PIN_ROUND, 1.5 * abs(d) / (PIN_SLOPE * g))

    def planes(lv):
        for nd, lo, hi in zones:
            for edge, sign in ((lo, -1.0), (hi, 1.0)):
                d = float(_node_z(road, nd, edge)) - float(_cr(lv, np.array([edge / L * (n - 1)]))[0])
                away = (st - edge) * sign
                room = min([(q[1] - edge if sign > 0 else edge - q[2]) for q in zones if q[0] is not nd and
                            (q[1] >= edge if sign > 0 else q[2] <= edge)] +
                           ([L - edge] if sign > 0 and road.joins[1] else [edge] if sign < 0 and road.joins[0] else []) +
                           [np.inf])                                  # (task 0629e: a joined end keeps its height)
                w = min(width(d), room)
                lv = lv + np.where(away > 0, d * T.smoothstep(max(w, step), 0.0, away), 0.0)
        for nd, lo, hi in zones:                        # one level each side of it too: the curve through them is flat
            on = (st > lo - 0.5 * step) & (st < hi + 0.5 * step)
            z = _node_z(road, nd, st)
            lv = np.where(on, z, lv)
        return lv

    for _ in range(3):
        lv = planes(lv)
        for i, v in road.pins:
            sp = _pin_s(road, i)
            if any(lo - 1.0 <= sp <= hi + 1.0 for _nd, lo, hi in zones):
                continue
            d = float(v) - float(_cr(lv, np.array([sp / L * (n - 1)]))[0])
            lv = lv + d * T.smoothstep(width(d), 0.0, np.abs(st - sp))
    return tuple(float(v) for v in planes(lv))


def profile(t: T.Terrain, road: Road, smooth_m: float = 15.0, *, below=None):
    """The fitted height line: stations s (every ``FIT_STEP``), the ground under the centre, the road's z."""
    ln = road.line()
    m = max(2, int(math.ceil(ln.length / FIT_STEP)) + 1)
    s = np.linspace(0.0, ln.length, m)
    xy, _tg, _k = ln.at(s)
    g = ground_under(t, road, xy[:, 0], xy[:, 1], below=below)
    ds = s[1] - s[0]
    n = max(1, int(round(smooth_m / ds / 2)))
    z = g.copy()
    for _ in range(3):                                  # three box passes ≈ a Gaussian of ~smooth_m
        z = _box(z, n)
    last = len(road.points) - 1
    # task 0629b: a joined end's pin holds a landing – its last ``LANDING`` m at the join's height, so the side road
    # meets the main road's pavement level beside the mouth instead of running into it on a slope
    pins = [(_pin_s(road, i), float(v), LANDING if (i == 0 and road.joins[0]) or (i == last and road.joins[1])
             else 0.0) for i, v in road.pins]
    g_max = road.max_grade
    if road.nodes or road.decks:                        # task 0629d: a junction holds the road at its plane
        held = []
        for nd in road.nodes:
            sc = _pin_s(road, int(nd[0]))
            held.append((sc - nd[4], sc + nd[5], _node_z(road, nd, s)))
        held += [(d[0], d[1], _node_z(road, d, s)) for d in road.decks]   # (task 0629e: and a bridge at its height)
        pins = [(sp, v, flat) for sp, v, flat in pins if not any(a - 1.0 <= sp <= b + 1.0 for a, b, _z in held)]
        for gt in (PIN_TENT * g_max, g_max):
            lo = np.full(m, -np.inf)
            hi = np.full(m, np.inf)
            for a, b, zn in held:
                far = np.maximum(np.maximum(a - s, s - b), 0.0)
                lo, hi = np.maximum(lo, zn - gt * far), np.minimum(hi, zn + gt * far)
            for sp, v, flat in pins:
                far = np.maximum(np.abs(s - sp) - flat, 0.0)
                lo, hi = np.maximum(lo, v - gt * far), np.minimum(hi, v + gt * far)
            if (lo <= hi).all():
                break
        z = np.where(lo <= hi, np.minimum(np.maximum(z, lo), hi), 0.5 * (lo + hi))
    elif pins:
        ways = []
        for gt in (PIN_TENT * g_max, g_max):            # gently where the pins allow it, else at the steepest grade
            lo = np.full(m, -np.inf)
            hi = np.full(m, np.inf)
            for sp, v, flat in pins:
                far = np.maximum(np.abs(s - sp) - flat, 0.0)
                lo = np.maximum(lo, v - gt * far)
                hi = np.minimum(hi, v + gt * far)
            way = np.where(lo <= hi, np.minimum(np.maximum(z, lo), hi), 0.5 * (lo + hi))
            ways.append((way, float(np.abs(way - z).max())))
            fits = bool((lo <= hi).all())
            if len(ways) == 1:
                gentle = fits
            if fits and not (road.close and len(ways) == 1):
                break
        z = ways[-1][0]
        if road.close and gentle and ways[0][1] < ways[-1][1] + PIN_OFF:
            z = ways[0][0]
    for _ in range(2):                                  # the grade both ways
        z = _box(_clip_grade(z, g_max * ds), 2)         # round the kinks (vertical curves)
    return s, xy, g, z


def fit(t: T.Terrain, road: Road) -> dict:
    """Work the road's levels and bank reach out from the ground (it must be on ``t`` or about to be)."""
    below = _below(t, road)
    s, xy, g, z = profile(t, road, below=below)
    ln = road.line()
    n = max(2, int(math.ceil(ln.length / LEVEL_STEP)) + 1)
    st = np.linspace(0.0, ln.length, n)
    lv = np.interp(st, s, z)
    g = 0.95 * road.max_grade * (st[1] - st[0])             # the levels' own grade, a little inside the limit;
    for k in range(GRADE_PASSES):                           # a sharp change of grade is rounded (a vertical curve)
        if k:                                               # and clipped again: Catmull-Rom through a V of clipped
            lv[1:-1] = 0.25 * lv[:-2] + 0.5 * lv[1:-1] + 0.25 * lv[2:]   # levels overshoots by 4/3
        lv = _clip_grade(lv, g)
    levels = _pinned(road, lv)                              # the pins exact (a smooth bump round each)
    lv = np.asarray(levels)
    # how far the banks must reach: the ground just outside both corridor edges against the edge's height
    _c, tg, _k = ln.at(s)
    nrm = np.column_stack([-tg[:, 1], tg[:, 0]])
    zf = np.interp(s, st, lv)
    ze = zf - road.camber * road.half - (SHOULDER_FALL * road.shoulder if road.kerb_h <= 0 else -road.kerb_h)
    need = 0.0
    for side in (1.0, -1.0):
        for extra in (2.0, 8.0, 20.0):
            p = xy + nrm * side * (road.outer + extra)
            gg = ground_under(t, road, p[:, 0], p[:, 1], below=below)
            dz = gg - ze
            need = max(need, float(np.max(np.where(dz > 0, dz * road.cut, -dz * road.fill))))
    reach = min(REACH_MAX, max(3.0, need + 2.0))
    return {"levels": levels, "reach": round(reach, 2)}


DECK_GAP = 15.0           # m: two bridges nearer than this are one


def bridges(t: T.Terrain, road: Road) -> tuple:
    """Task 0629e: (the roads it still passes over, ``Road.decks``) – a level deck over each place where it crosses one of the
    roads in ``over`` (not where the two meet at a crossing), ``road_decks.UP`` over that road (or at the ground's height where
    that is higher), long enough for the road below and the slopes under the deck's ends, down to that road. Refused in words
    where the road is too short for one."""
    names, hits = [], []
    ln = road.line()
    L = ln.length
    js = J.junctions(t)
    for name in road.over:
        o = t.stamp(name)
        if not isinstance(o, Road) or road.id in o.over:
            continue
        for h in _segments_cross(_thin(road), _thin(o)):
            if any(tuple(j.at) in road.points and tuple(j.at) in o.points and
                   math.dist(h, j.at) <= (j.radius if j.kind == "roundabout" else 1.5) for j in js):
                continue
            if name not in names:
                names.append(name)
            s, _o, _a, _n = road.locate(h[None, 0], h[None, 1], far=1e9)
            so, _o, _a, _n = o.locate(h[None, 0], h[None, 1], far=1e9)
            s, so = float(s[0]), float(so[0])
            ta, tb = ln.at(np.array([s]))[1][0], o.line().at(np.array([so]))[1][0]
            sin = abs(float(ta[0] * tb[1] - ta[1] * tb[0]))
            if sin < 0.34:
                raise T.TerrainError(f"'{road.id}' crosses '{name}' at too sharp an angle for a bridge "
                                     f"({math.degrees(math.asin(sin)):.0f}°): 20° or more is needed")
            cos = math.sqrt(max(1.0 - sin * sin, 0.0))

            def low(far, o=o, so=so):                           # the road below, as far as the bridge lies over it
                q = np.linspace(so - far, so + far, 17)
                return o.z_centre(np.clip(q, 0.0, o.line().length))
            hits.append([s, D.half_deck(o.outer, sin, road.edge), float(low((road.edge + o.edge * cos) / sin).max()) + D.UP,
                         o, sin, cos, low])
    got: list = []
    for _ in range(6):                                          # longer where it lies higher, one height for bridges that meet
        for h in hits:
            s, half, z, o, sin, cos, low = h
            q = np.linspace(max(s - half, 0.0), min(s + half, L), 9)
            P = ln.at(q)[0]
            h[2] = z = max(z, float(ground_under(t, road, P[:, 0], P[:, 1]).mean()))
            h[1] = max(half, D.half_deck(o.outer, sin, road.edge, z - float(low(half * cos + road.edge / sin).min())))
        was, got = got, []
        for s, half, z, *_ in sorted(hits, key=lambda h: h[0] - h[1]):
            if got and s - half - got[-1][1] < DECK_GAP:
                got[-1] = (got[-1][0], max(s + half, got[-1][1]), max(z, got[-1][2]))
            else:
                got.append((s - half, s + half, z))
        for h in hits:
            h[2] = next(z for a, b, z in got if a <= h[0] <= b)
        if got == was:
            break
    for s, half, _z, o, *_ in hits:
        if s - half < LANDING or s + half > L - LANDING:
            raise T.TerrainError(f"'{road.id}' is too short for a bridge over '{o.id}': it needs {half + LANDING:.0f} m on "
                                 "each side of it, and as much again to climb – draw it further")
    pins = dict(road.pins)
    for k in (0, 1) if got else ():                              # a joined end so near that the road cannot come down to it
        v = pins.get(0 if k == 0 else len(road.points) - 1)
        if road.joins[k] and v is not None and road.max_grade > 0:
            a, b, z = got[0] if k == 0 else got[-1]
            room, need = (a if k == 0 else L - b) - LANDING, abs(z - v) / (STEEP * road.max_grade)
            if room < need:
                raise T.TerrainError(f"'{road.id}' cannot come down from its bridge to '{road.joins[k]}': it needs "
                                     f"{need - room:.0f} m more between them")
    for i, _z, _gx, _gy, back, ahead, _fb, _fa in road.nodes:
        sc = _pin_s(road, int(i))
        if any(a < sc + ahead + FADE_DECK and b > sc - back - FADE_DECK for a, b, _z2 in got):
            raise T.TerrainError(f"'{road.id}' has a crossing or roundabout too near its bridge: move it further away")
    return tuple(names), tuple((round(a, 3), round(b, 3), round(z, 4)) for a, b, z in got)


STEEP = 2.0               # a bridge's way down to a joined end may be this much steeper than the road should be (it is said)
FADE_DECK = 10.0          # m between a crossing and a bridge


def _road(t: T.Terrain, rid: str) -> Road:
    r = t.stamp(rid)
    if not isinstance(r, Road):
        raise T.TerrainError(f"There is no road '{rid}' on this terrain")
    return r


def _settings(road: Road) -> dict:
    return {k: v for k, v in vars(road).items() if not k.startswith("_")}


def _main_of(t: T.Terrain, road: Road, k: int):
    j = road.joins[k]
    m = t.stamp(j) if j else None
    return m if isinstance(m, Road) else None


def _ancestors(t: T.Terrain, road: Road) -> set:
    """The ids of every road ``road`` joins, and the roads those join … ."""
    seen, todo = set(), [road]
    while todo:
        r = todo.pop()
        for j in r.joins:
            if j and j not in seen:
                seen.add(j)
                m = t.stamp(j)
                if isinstance(m, Road):
                    todo.append(m)
    return seen


def edge_in(pl, X, Y):
    """Task 0629b: how far points lie past the main road's carriageway edge into it (m, < 0: not yet) – a joined end's
    numbers ``pl`` (``JOIN_LEN``): the edge point is (x0, y0) less ``JOIN_IN`` along ``pl[6:8]`` (the way into the main
    road's middle); along the edge (u, the way into turned a quarter left) the edge lies ``pl[10:10 + EDGE_FIT]``
    further in at ``EDGE_FIT`` even steps over ±``pl[8]`` m (the main road's own edge, read at ``_place``), straight
    between them. ``pl[9]`` = how far the main road's corridor reaches past that edge (its kerb, pavement and verge),
    ``pl[10 + EDGE_FIT:]`` = the height of that corridor's outer edge at the same steps (``band_height``)."""
    x0, y0, ix, iy, span = pl[0], pl[1], pl[6], pl[7], pl[8]
    ex, ey = x0 - ix * JOIN_IN, y0 - iy * JOIN_IN
    dx = np.asarray(X, float) - ex
    dy = np.asarray(Y, float) - ey
    u = -iy * dx + ix * dy
    v = ix * dx + iy * dy
    return v - np.interp(u, np.linspace(-span, span, EDGE_FIT), np.asarray(pl[10:10 + EDGE_FIT], float))


def band_height(pl, X, Y):
    """Task 0629b: the height of the main road's corridor's outer edge (``pl[9]`` past its carriageway edge) at the
    points' place along that edge (``edge_in``'s u)."""
    x0, y0, ix, iy, span = pl[0], pl[1], pl[6], pl[7], pl[8]
    dx = np.asarray(X, float) - (x0 - JOIN_IN * ix)
    dy = np.asarray(Y, float) - (y0 - JOIN_IN * iy)
    u = -iy * dx + ix * dy
    return np.interp(u, np.linspace(-span, span, EDGE_FIT), np.asarray(pl[10 + EDGE_FIT:10 + 2 * EDGE_FIT], float))


def _place(road: Road, k: int, main: Road, strict: bool, snap: bool = True) -> tuple | None:
    """Where end ``k`` (0 start, 1 end) of ``road`` joins ``main``: (point, pinned height, plane + mouth reach). With
    ``strict`` a place that cannot be a T-junction is refused in words; else None. ``snap`` off (a side road
    following its main road): the end is pulled onto the main road however far it moved."""
    pts = [tuple(p) for p in road.points]
    i = 0 if k == 0 else len(pts) - 1
    p = np.array(pts[i], float)
    nb = np.array(pts[1] if i == 0 else pts[-2], float)
    s, o, a, _near = main.locate(p[None, 0], p[None, 1], far=1e9)
    s, o, a = float(s[0]), float(o[0]), float(a[0])
    L = main.line().length

    def no(words):
        if strict:
            raise T.TerrainError(words)
        return None

    if any(d[0] - road.outer < s < d[1] + road.outer for d in main.decks):
        return no(f"'{main.id}' is on a bridge there: a road cannot join it – end it further along")
    if main.kind == MOTORWAY:
        return no(f"'{main.id}' is a motorway: a road cannot end on it – put an interchange on the motorway")
    if a > 0.0 or s - road.outer < 0.0 or s + road.outer > L:
        return no(f"Join '{road.id}' along '{main.id}', not at or past its end – to make '{main.id}' longer, drag "
                  "its end")
    if snap and abs(o) > main.outer + road.outer + JOIN_SNAP:
        return no(f"The end of '{road.id}' is {abs(o) - main.outer:.0f} m from '{main.id}': drop it on that road to "
                  "join it")
    _s2, o_nb, _a2, _n2 = main.locate(nb[None, 0], nb[None, 1], far=1e9)
    side = 1.0 if float(o_nb[0]) >= 0 else -1.0
    c, tg, _k = main.line().at(np.array([s]))
    px, py = float(c[0, 0]), float(c[0, 1])
    tx, ty = float(tg[0, 0]), float(tg[0, 1])
    o_edge = side * (main.half - JOIN_IN)
    q = (px - ty * o_edge, py + tx * o_edge)
    dn = math.sqrt((q[0] - nb[0]) ** 2 + (q[1] - nb[1]) ** 2)
    if dn < 1.0:
        return no(f"'{road.id}' is too short to join '{main.id}' – its next point lies on that road")
    z = float(main.section(np.array([s]), np.array([o_edge]))[0])
    x0, y0 = q
    # the carriageway's surface there as a plane: its grade along the main road over the mouth's width (a central
    # difference – the main road's vertical curve averaged over the mouth), its crown across it
    w = max(road.half, 1.0)
    ix, iy = side * ty, -side * tx                                   # towards the main road's middle
    probe = np.array([[x0, y0], [x0 + tx * w, y0 + ty * w], [x0 - tx * w, y0 - ty * w], [x0 + ix, y0 + iy]])
    ps, po, _a, _n = main.locate(probe[:, 0], probe[:, 1], far=1e9)
    pz = main.section(ps, np.clip(po, -main.half, main.half))      # the carriageway's surface, carried on
    g_al = float(pz[1] - pz[2]) / (2.0 * w)
    g_in = float(pz[3] - pz[0])
    # a skewed end: its end line meets the main road's edge at an angle, and the wedge in front of it reaches this
    # far past the end (``Road._mouth``)
    ux, uy = (q[0] - nb[0]) / dn, (q[1] - nb[1]) / dn
    c = max(abs(ux * ix + uy * iy), 0.1)
    reach = min(road.half * math.sqrt(max(1.0 - c * c, 0.0)) / c + 0.3, main.half)
    # task 0629b: the main road's carriageway edge there – the way into its middle and the edge's bend (+ = bending
    # towards the middle) – so the corridor ends on that edge (``Road._end_regions``)
    span = 2.0 * road.outer + 2.0
    us = np.linspace(-span, span, EDGE_FIT)
    ex, ey = x0 - ix * JOIN_IN, y0 - iy * JOIN_IN
    ue = np.clip(s + us * (-iy * tx + ix * ty), 0.0, L)              # (the u axis runs along or against the road)
    E = main.place(ue, np.full(ue.shape, side * main.half))
    eu = -iy * (E[:, 0] - ex) + ix * (E[:, 1] - ey)
    ev = ix * (E[:, 0] - ex) + iy * (E[:, 1] - ey)
    order = np.argsort(eu)
    table = np.interp(us, eu[order], ev[order])                     # (the edge read at even steps of u)
    band = main.outer - main.half                                   # the main road's kerb, pavement and verge
    B = main.place(ue, np.full(ue.shape, side * main.outer))        # its outer edge's height at the same steps
    bu = -iy * (B[:, 0] - ex) + ix * (B[:, 1] - ey)
    bo = np.argsort(bu)
    zband = np.interp(us, bu[bo], main.section(ue, np.full(ue.shape, side * main.outer))[bo])
    plane = (float(x0), float(y0), float(pz[0]), g_al * tx + g_in * ix, g_al * ty + g_in * iy, round(reach, 3),
             float(ix), float(iy), float(span), round(band, 4))
    plane += tuple(round(float(v), 5) for v in table) + tuple(round(float(v), 4) for v in zband)
    return q, z, plane


def _with_joins(t: T.Terrain, s: dict, strict: bool, follow: bool = False) -> dict:
    """Settings ``s`` of a road with every joined end put on its main road (the point on that road's edge, the pinned
    height, the plane, the tier). An end whose main road is gone, or that can no longer join it (``strict`` off),
    is let go. ``follow``: the main road moved – the end is pulled onto it however far (``_place`` ``snap`` off),
    and an end that cannot stay on it is refused in words (``strict``)."""
    trial = Road(**s)
    pts = [tuple(p) for p in s["points"]]
    pins = dict((int(i), float(z)) for i, z in s.get("pins", ()))
    joins, ends = list(s.get("joins", ("", ""))), list(s.get("ends", ((), ())))
    dirs = [(), ()]
    tier = 0
    for k in (0, 1):
        iv = t.stamp(joins[k]) if joins[k] else None
        if isinstance(iv, I.Interchange):                # task 0629e: on one of an interchange's ends
            got = I.port_for(t, iv, trial, k, strict or follow, follow)
            if got is None:
                joins[k], ends[k] = "", ()
                continue
            i, n = (0, 1) if k == 0 else (len(pts) - 1, len(pts) - 2)
            sg = 1.0 if k == 0 else -1.0
            if (follow and not joins[1 - k] and not any(J.at_point(t, p) for p in pts)
                    and sg * sum((pts[n][q] - got[0][q]) * got[3][q] for q in (0, 1)) < 5.0):
                dx, dy = (got[0][q] - pts[i][q] for q in (0, 1))      # the end went past its next point: all of it goes along
                pts = [(p[0] + dx, p[1] + dy) for p in pts]
            pts[i], pins[i], ends[k], dirs[k] = got
            continue
        main = _main_of(t, trial, k)
        if main is None:
            if joins[k]:
                if strict:
                    raise T.TerrainError(f"There is no road '{joins[k]}' to join")
                joins[k], ends[k] = "", ()
            continue
        got = _place(trial, k, main, strict or follow, snap=not follow)
        i = 0 if k == 0 else len(pts) - 1
        if got is None:
            joins[k], ends[k] = "", ()
            continue
        q, z, plane = got
        pts[i] = q
        pins[i] = z
        ends[k] = plane
        tier = max(tier, main.tier + 1)
    for k in (0, 1):                     # an end let go keeps its point; the join's pin goes with the join
        if not joins[k] and s.get("joins", ("", ""))[k]:
            pins.pop(0 if k == 0 else len(pts) - 1, None)
    return {**s, "points": tuple(pts), "pins": tuple(sorted(pins.items())), "joins": tuple(joins),
            "ends": tuple(ends), "tier": tier, "dirs": tuple(dirs)}


@contextmanager
def _change(t: T.Terrain):
    """One change of the roads and junctions, however many of them it moves (side roads, the roads on a junction): the
    settings are written straight onto the stamps, and the ground is worked out ONCE at the end, where a changed stamp
    was and where it is. Refused anywhere inside: every road and junction is as it was, the ground was never touched.
    Inside another ``_change`` it is part of that one."""
    if getattr(t, "_road_change", False):
        yield
        return
    mine = (Road, J.Junction, I.Interchange)
    whole = (J.Junction, I.Interchange)
    order = list(t.stamps)
    before = [(st, {k: v for k, v in vars(st).items() if k != "_t"}) for st in order if isinstance(st, mine)]
    was = {id(st): (st.key(), st.areas()) for st in order if isinstance(st, whole)}
    t._road_change, t._road_lifts = True, {}
    try:
        yield
        rects = []
        now = {id(st) for st in t.stamps}
        old = {id(st) for st in order}
        for st, d in before:
            if isinstance(st, whole):
                k, areas = was[id(st)]
                if id(st) not in now:
                    rects += areas
                elif k != st.key() or any(getattr(st, n) != v for n, v in d.items() if not n.startswith("_")):
                    rects += areas + st.areas()
                continue
            saved = {n: v for n, v in d.items() if not n.startswith("_")}
            if id(st) not in now:
                rects += Road(**saved).areas()
            elif any(getattr(st, n) != v for n, v in saved.items()):
                rects += Road(**saved).areas() + st.areas()
        for st in t.stamps:
            if id(st) not in old and isinstance(st, mine):
                rects += st.areas()
        if rects:
            t.refresh_areas(rects)
    except BaseException:
        t.stamps[:] = order
        for st, d in before:
            vars(st).update(d)
        raise
    finally:
        t._road_change = False


def _set(road: Road, s: dict) -> None:
    for k, v in s.items():
        if k != "id":
            setattr(road, k, v)


def _settle_road(t: T.Terrain, road: Road, refit: bool, nodes: bool = True, pins: bool = True) -> None:
    """The road's junctions looked up again (``nodes``; else none for the moment: ``road_junctions.settle`` follows)
    and its levels: fitted again (``refit``), or only its pinned heights and junctions made exact (``pins``)."""
    if nodes:
        road.nodes = J.nodes_of(t, road)
    elif road.nodes:
        road.nodes = ()
    if road.over or road.decks:                      # task 0629e: its bridges, at the heights the roads below ask
        road.decks = ()
        road.over, road.decks = bridges(t, road)
        i = next((i for i, st in enumerate(t.stamps) if st is road), None)
        last = max((q for q, st in enumerate(t.stamps) if st.id in road.over), default=-1) if i is not None else -1
        if last > i if i is not None else False:         # over the roads below it: their banks would cut into its approach
            t.stamps.insert(last, t.stamps.pop(i))
    held = road.nodes or road.decks
    if road.own and (road.follow or not held):
        road.levels, road.own = road.own, ()
    if held and not road.follow:                     # the junctions' heights go over the user's, never into them
        road.own = road.own or tuple(road.levels)
        road.levels = _pinned(road, np.asarray(road.own, float))
    elif refit:
        _set(road, fit(t, road))
    elif pins and (road.pins or held):
        road.levels = _pinned(road, np.asarray(road.levels, float))


def _commit(t: T.Terrain, rid: str | None, s: dict, refit: bool, strict: bool = True,
            obj: Road | None = None, cross: bool = False) -> Road:
    """The one path every change takes: the settings checked, joined ends on their main roads, the levels fitted
    (``refit``; else only the pins made exact again), crossings made (``cross``) or refused, then the side roads joined
    to it follow, the junctions and the other roads on them – all or nothing, the ground worked out once."""
    held = bool(s.get("nodes") or s.get("decks"))    # (its junctions are looked up again: ``settle``)
    s = {**s, "nodes": ()}
    first = Road(**s)
    T._checked(first)                                # wrong kinds and impossible values first, in words
    s = _settings(first)
    s = _with_joins(t, s, strict)
    trial = Road(**s)
    T._checked(trial)
    if rid is not None and set(trial.joins) & ({rid} | _dependants(t, rid)):
        raise T.TerrainError(f"'{rid}' cannot join a road that joins it – join that road to '{rid}' instead")
    if rid is None:
        T._checked(obj)
        if t.stamp(obj.id) is not None:
            raise T.TerrainError(f"There is already a '{obj.id}' on this terrain")
    given = _settings(obj) if rid is None else None
    try:
        with _change(t):
            if rid is None:                              # the caller's road object is the one on the terrain
                road = obj
                _set(road, s)
                t.stamps.append(road)
                again = True
            else:
                road = _road(t, rid)
                again = road.points != trial.points or road.pins != trial.pins
                _set(road, s)
            made = J.make_crossings(t, road) if cross else []
            _settle_road(t, road, refit, nodes=False, pins=again or held)
            why = crossing(t, road)
            if why:
                raise T.TerrainError(why)
            _follow(t, road.id)
            J.settle(t)
            for o in roads(t) if made else ():           # (a new point in the other road's line bends it a little)
                why = crossing(t, o)
                if why:
                    raise T.TerrainError(why)
    except BaseException:
        if given is not None:
            _set(obj, given)
        raise
    road._stale = False
    return road


def _dependants(t: T.Terrain, rid: str) -> set:
    """Every road that joins ``rid``, and the roads that join those … ."""
    out, todo = set(), [rid]
    while todo:
        cur = todo.pop()
        for r in roads(t):
            if cur in r.joins and r.id not in out:
                out.add(r.id)
                todo.append(r.id)
    return out


def _follow(t: T.Terrain, rid: str) -> None:
    """The side roads joined to ``rid`` put their ends on it again (it moved, got wider, its levels changed …). A
    side road refits only with ``follow`` on – its mouth meets the main road through the joined plane either way."""
    for r in sorted(roads(t), key=lambda r: r.tier):
        if rid not in r.joins:
            continue
        cur = _settings(r)
        try:
            s = _with_joins(t, cur, strict=False, follow=True)
            trial = Road(**s)
            T._checked(trial)
        except T.TerrainError as e:
            raise T.TerrainError(f"'{r.id}' is joined to '{rid}' and could not stay on it ({e}) – unjoin '{r.id}' "
                                 "first, or move it too") from None
        if r.follow:
            s = {**s, **fit(t, trial)}
        elif trial.pins:
            s = {**s, "levels": _pinned(trial, np.asarray((trial.own if trial.nodes else ()) or trial.levels, float))}
        _set(r, s)
        if r.over:                                       # (its line changed: its bridges stand elsewhere along it)
            _settle_road(t, r, r.follow)
        why = crossing(t, r)
        if why:
            raise T.TerrainError(f"'{r.id}' is joined to '{rid}' and would cross another road when it follows: {why}")
        _follow(t, r.id)
    for r in roads(t):                                   # task 0629e: the bridges over it
        if rid in r.over and bridges(t, r) != (r.over, r.decks):
            lifts = getattr(t, "_road_lifts", {})
            lifts[r.id] = lifts.get(r.id, 0) + 1
            if lifts[r.id] > 9:
                raise T.TerrainError(f"The bridges of '{rid}' and '{r.id}' lift each other higher and higher: they stand too "
                                     "near each other in a ring – let one road pass under the others, or move them apart")
            _settle_road(t, r, r.follow)
            _follow(t, r.id)
            lifts[r.id] -= 1


def add(t: T.Terrain, road: Road, cross: bool = False) -> Road:
    """Fit the road's levels to the ground, then put it on the terrain (its joins, if it has any, placed first).
    Refused in words: a name already used, an impossible setting, a road that crosses another one – with ``cross`` a
    crossing is made there instead. A point on a junction's middle puts the road on that junction."""
    if t.stamp(road.id) is not None:
        raise T.TerrainError(f"There is already a '{road.id}' on this terrain")
    T._checked(road)
    return _commit(t, None, _settings(road), refit=True, obj=road, cross=cross)


def move(t: T.Terrain, rid: str, refit: bool | None = None, cross: bool = False, **settings) -> None:
    """Change a road's settings (points, width …); with ``refit`` (default: its ``follow``) its levels are fitted
    again in the same change – one ``move_stamp``, so the ground is worked out once. A joined end stays on its main
    road (dragged, it slides along it); the side roads joined to this one follow. All or nothing: a refused change
    keeps the old road."""
    road = _road(t, rid)
    for k in settings:
        if k not in road.settings():
            raise T.TerrainError(f"A road has no setting '{k}'" + (" (a road's name stays)" if k == "id" else ""))
    if refit is None:
        refit = road.follow
    if "levels" in settings:                         # (new heights of its own: not the ones kept beside a junction's)
        settings.setdefault("own", ())
    _commit(t, rid, {**_settings(road), **settings}, refit, cross=cross)


def remove(t: T.Terrain, rid: str) -> None:
    """Take a road off. Side roads joined to it let go of it (their end stays where it is, without the join's
    height) and are fitted again."""
    road = t.stamp(rid)
    if not isinstance(road, Road):
        return
    with _change(t):
        t.stamps.remove(road)
        for r in sorted(roads(t), key=lambda r: r.tier):
            if rid in r.joins:
                _unjoin(t, r, [k for k in (0, 1) if r.joins[k] == rid])
            if rid in r.over:
                _settle_road(t, r, r.follow)
                _follow(t, r.id)
        J.settle(t)


def _unjoin(t: T.Terrain, r: Road, ks: list) -> None:
    s = _settings(r)
    joins, ends = list(r.joins), list(r.ends)
    pins = dict(r.pins)
    for k in ks:
        joins[k], ends[k] = "", ()
        pins.pop(0 if k == 0 else len(r.points) - 1, None)
    s.update(joins=tuple(joins), ends=tuple(ends), pins=tuple(sorted(pins.items())))
    _commit(t, r.id, s, refit=True, strict=False)


def unjoin(t: T.Terrain, rid: str, end: int) -> None:
    """Let go of the road a start (``end`` 0) or end (-1) is joined to: the point stays, the join's height goes."""
    road = _road(t, rid)
    k = _end(end)
    if road.joins[k]:
        _unjoin(t, road, [k])


def _end(end: int) -> int:
    if end in (0,):
        return 0
    if end in (-1, 1):
        return 1
    raise T.TerrainError("A road's end is its start (0) or its end (-1)")


def join(t: T.Terrain, rid: str, end: int, main_id: str) -> None:
    """Put a road's start (end 0) or end (end -1) on another road's carriageway (a T-junction): the point moves to
    that road's edge less ``JOIN_IN``, its height is pinned to that road's surface there, and it is applied after it.
    Refused in words: itself, a road that joins this one, an end not near that road or at its end."""
    road = _road(t, rid)
    k = _end(end)
    main = t.stamp(main_id)
    if main_id == rid:
        raise T.TerrainError("A road cannot join itself – draw a second road and join that one")
    if isinstance(main, I.Interchange):
        joins = list(road.joins)
        joins[k] = main_id
        move(t, rid, refit=True, joins=tuple(joins))
        return
    if not isinstance(main, Road):
        raise T.TerrainError(f"There is no road '{main_id}' to join")
    if rid in _ancestors(t, main):
        raise T.TerrainError(f"'{main_id}' already joins '{rid}' – a road cannot join a road that joins it")
    joins = list(road.joins)
    joins[k] = main_id
    move(t, rid, refit=True, joins=tuple(joins))


def pin(t: T.Terrain, rid: str, i: int, z: float) -> None:
    """Pin the road's height at its point ``i`` (owner 14 Dec: "Follow the ground" goes off once a height is
    pinned). A joined end's height is its main road's: it cannot be pinned."""
    road = _road(t, rid)
    if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(road.points):
        raise T.TerrainError("Pin the height on one of the road's points")
    k = 0 if i == 0 else (1 if i == len(road.points) - 1 else None)
    if k is not None and road.joins[k]:
        raise T.TerrainError(f"This end lies on '{road.joins[k]}': its height is that road's")
    j = J.at_point(t, road.points[i])
    if j is not None:                                       # task 0629d: the junction's height, for every road on it
        J.move(t, j.id, z=T._number(z, "A pinned height"))
        return
    sp = _pin_s(road, i)
    if any(d[0] - 1.0 <= sp <= d[1] + 1.0 for d in road.decks):
        raise T.TerrainError("This point lies on a bridge: its height follows from the road below – pin a point before or "
                             "after the bridge instead")
    for nd in road.nodes:
        sc = _pin_s(road, int(nd[0]))
        if sc - nd[4] - 1.0 <= sp <= sc + nd[5] + 1.0:
            j = J.at_point(t, road.points[int(nd[0])])
            raise T.TerrainError(f"This point lies on {J._article(j)}: pin the height of its middle instead, or move the "
                                 "point further away")
    pins = dict(road.pins)
    pins[i] = T._number(z, "A pinned height")
    move(t, rid, refit=True, pins=tuple(sorted(pins.items())), follow=False)


def unpin(t: T.Terrain, rid: str, i: int) -> None:
    """Take a pinned height off (a joined end's stays); the levels are fitted again."""
    road = _road(t, rid)
    if isinstance(i, bool) or not isinstance(i, int):
        raise T.TerrainError("Let go of the height of one of the road's points")
    j = J.at_point(t, road.points[i]) if 0 <= i < len(road.points) else None
    if j is not None:
        J.move(t, j.id, follow=True)
        return
    pins = dict(road.pins)
    k = 0 if i == 0 else (1 if i == len(road.points) - 1 else None)
    if i in pins and not (k is not None and road.joins[k]):
        del pins[i]
        move(t, rid, refit=True, pins=tuple(sorted(pins.items())))


def _xy(xy) -> tuple:
    try:
        p = tuple(xy)
    except TypeError:
        p = ()
    if len(p) != 2:
        raise T.TerrainError("A road's point needs x and y")
    return tuple(_num(v, "A road's point") for v in p)


def insert_point(t: T.Terrain, rid: str, i: int, xy, cross: bool = False) -> None:
    """A new point before point ``i`` (``i`` = the number of points: after the last). Pins move with their points;
    a joined end that is no longer the end lets go of its join."""
    road = _road(t, rid)
    n = len(road.points)
    if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i <= n:
        raise T.TerrainError("A road's new point goes between its points or after its ends")
    pts = list(road.points)
    pts.insert(i, _xy(xy))
    pins = {(j + 1 if j >= i else j): z for j, z in road.pins}
    joins, ends = list(road.joins), list(road.ends)
    for k, at in ((0, 0), (1, n)):
        if i == at and joins[k]:
            pins.pop(0 if k == 0 else n, None)
            joins[k], ends[k] = "", ()
    move(t, rid, cross=cross, points=tuple(pts), pins=tuple(sorted(pins.items())), joins=tuple(joins),
         ends=tuple(ends))


def delete_point(t: T.Terrain, rid: str, i: int) -> None:
    """Delete point ``i`` (a road keeps two at least). Pins move with their points; deleting a joined end lets go
    of its join; deleting a pinned point takes its height with it (the levels are fitted again)."""
    road = _road(t, rid)
    n = len(road.points)
    if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < n:
        raise T.TerrainError("There is no such point on the road")
    if n <= 2:
        raise T.TerrainError("A road keeps two points at least – remove the road instead")
    j = J.at_point(t, road.points[i])
    if j is not None and 0 < i < n - 1:
        raise T.TerrainError(f"This point is the {'roundabout' if j.kind == 'roundabout' else 'crossing'} '{j.id}': "
                             "move it, or take one of its roads away")
    pts = list(road.points)
    del pts[i]
    pins = {(j - 1 if j > i else j): z for j, z in road.pins if j != i}
    joins, ends = list(road.joins), list(road.ends)
    for k, at in ((0, 0), (1, n - 1)):
        if i == at and joins[k]:
            pins.pop(0 if k == 0 else n - 2, None)
            joins[k], ends[k] = "", ()
    had_pin = any(j == i for j, _z in road.pins)
    move(t, rid, refit=True if had_pin else None, points=tuple(pts), pins=tuple(sorted(pins.items())),
         joins=tuple(joins), ends=tuple(ends))


def drag_point(t: T.Terrain, rid: str, i: int, xy, cross: bool = False) -> None:
    """Move point ``i`` to ``xy`` (a joined end slides along its main road; a point on a junction takes the junction
    and the other roads on it along – a road's end is pulled off it instead)."""
    road = _road(t, rid)
    if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(road.points):
        raise T.TerrainError("There is no such point on the road")
    j = J.at_point(t, road.points[i])
    if j is not None and 0 < i < len(road.points) - 1:
        J.move(t, j.id, at=_xy(xy))
        return
    pts = list(road.points)
    pts[i] = _xy(xy)
    move(t, rid, cross=cross, points=tuple(pts))


def state(t: T.Terrain) -> dict:
    """Every road's and junction's settings by name, in their order (task 0629d): what ``restore`` brings back."""
    return {st.id: _settings(st) for st in t.stamps if isinstance(st, (Road, J.Junction, I.Interchange))}


def restore(t: T.Terrain, was: dict) -> None:
    """The roads and junctions as they were in ``state``: changed ones back, new ones gone, gone ones made again."""
    with _change(t):
        mine = [st for st in t.stamps if isinstance(st, (Road, J.Junction, I.Interchange))]
        for st in mine:
            if st.id not in was:
                t.stamps.remove(st)
        for sid, d in was.items():
            st = t.stamp(sid)
            if st is None:
                st = (I.Interchange if "form" in d else J.Junction if "at" in d else Road)(**d)
                st.on_ground(t)
                t.stamps.append(st)
            else:
                _set(st, d)
        back = iter([t.stamp(sid) for sid in was])          # in their order: where two roads' banks meet it counts
        t.stamps[:] = [next(back) if isinstance(st, (Road, J.Junction, I.Interchange)) else st for st in t.stamps]


def fit_stale(t: T.Terrain) -> list:
    """After a brush stroke: fit every road with ``follow`` that the stroke met again (their ids)."""
    done = I.fit_stale(t) + J.fit_stale(t)
    for st in sorted(roads(t), key=lambda r: r.tier):
        if st._stale:
            move(t, st.id, refit=True)
            done.append(st.id)
    return done


def roads(t: T.Terrain) -> list:
    """The terrain's roads, in the order they were added."""
    return [st for st in t.stamps if isinstance(st, Road)]


def surface_z(road: Road, x: float, y: float) -> float:
    """The road's own surface at (x, y) (without the pad or another road over it: ``Terrain.height_fine`` has
    those)."""
    s, o, a, near = road.locate(np.array([x]), np.array([y]))
    return float(road.section(s, o)[0])


# --------------------------------------------------------------------------------------------------------------------
# the ribbon mesh, the drive lines, problems
# --------------------------------------------------------------------------------------------------------------------

MAT_ASPHALT, MAT_KERB, MAT_WALK = 0, 1, 2


def _nearest_segment(P, x, y, far):
    """Index of the nearest segment of the polyline P for every point (-1 when none is within ``far``) and its
    squared distance; searched ``CHUNK`` segments at a time, only for points in the chunk's box."""
    best = np.full(x.shape, np.inf)
    kk = np.full(x.shape, -1, np.int64)
    tt = np.zeros(x.shape)
    if not len(x):
        return kk, best, tt
    # only the segments that can be within ``far`` of any of these points (task 0863a: a lane of some km asked by one tile)
    lo, hi = np.minimum(P[:-1], P[1:]) - far, np.maximum(P[:-1], P[1:]) + far
    segs = np.nonzero((lo[:, 0] <= x.max()) & (hi[:, 0] >= x.min()) & (lo[:, 1] <= y.max()) & (hi[:, 1] >= y.min()))[0]
    # A join asks for a handful of points against the entire line. Do those
    # comparisons together, still breaking ties in original segment order.
    if len(segs) and len(segs) * len(x) <= 16000:
        A = P[segs]
        dx, dy = (P[segs + 1] - A).T
        px, py = x[:, None], y[:, None]
        t = np.clip(((px - A[:, 0]) * dx + (py - A[:, 1]) * dy) / (dx * dx + dy * dy), 0.0, 1.0)
        qx, qy = A[:, 0] + t * dx - px, A[:, 1] + t * dy - py
        d2 = qx * qx + qy * qy
        k = d2.argmin(1)
        rows = np.arange(len(x))
        best = d2[rows, k]
        return np.where(best <= far * far, segs[k], -1), best, t[rows, k]
    chunk = 256 if len(x) <= 16 else CHUNK
    for a0 in range(0, len(segs), chunk):
        ks = segs[a0:a0 + chunk]
        A, B = P[ks], P[ks + 1]
        lo = np.minimum(A.min(0), B.min(0)) - far
        hi = np.maximum(A.max(0), B.max(0)) + far
        sel = np.nonzero((x >= lo[0]) & (x <= hi[0]) & (y >= lo[1]) & (y <= hi[1]))[0]
        if not len(sel):
            continue
        px, py = x[sel][:, None], y[sel][:, None]
        dx, dy = (B - A)[:, 0][None, :], (B - A)[:, 1][None, :]
        L2 = dx * dx + dy * dy
        t = np.clip(((px - A[:, 0][None, :]) * dx + (py - A[:, 1][None, :]) * dy) / L2, 0.0, 1.0)
        qx, qy = A[:, 0][None, :] + t * dx - px, A[:, 1][None, :] + t * dy - py
        d2 = qx * qx + qy * qy
        k = d2.argmin(1)
        dk = d2[np.arange(len(sel)), k]
        better = dk < best[sel]
        best[sel[better]] = dk[better]
        kk[sel[better]] = ks[k[better]]
        tt[sel[better]] = t[np.arange(len(sel)), k][better]
    kk[best > far * far] = -1
    return kk, best, tt


def _gaps(road: Road, others) -> list:
    """Stretches (s0, s1, side) of ``road`` where another road joins it: no kerb, no edge line there."""
    out = []
    for o in others:
        if o is road or o.id == road.id:
            continue
        for k, j in enumerate(o.joins):
            if j != road.id:
                continue
            p = o.points[0] if k == 0 else o.points[-1]
            s, off, a, near = road.locate(np.array([p[0]]), np.array([p[1]]), far=1e9)
            ln = o.line()
            te = ln.t[0] if k == 0 else ln.t[-1]               # a skewed side road's corridor meets more of the edge
            _c, tm, _k = road.line().at(s)
            sin = abs(float(te[0] * tm[0, 1] - te[1] * tm[0, 0]))
            half = o.outer / max(sin, 0.5) + 0.5
            out.append((float(s[0]) - half, float(s[0]) + half, 1.0 if float(off[0]) >= 0 else -1.0))
    return out


GAP_STEP = 0.05          # m between the samples that find where a side road's ribbon crosses a column (``mouth_gaps``)


def _sides(road: Road, others) -> list:
    """The ribbon roads joined to ``road`` (their mouths open its kerb and pavement)."""
    return [r for r in others if r is not road and r.id != road.id and road.id in r.joins and r.surface == "ribbon"]


def mouth_gaps(road: Road, others, offsets) -> list:
    """Task 0629b: per column offset ``o`` of ``road``'s ribbon, the stretches (s0, s1) where a joined side road's
    ribbon crosses it on its side (from the carriageway's edge out): the kerb top and pavement make way there, the
    kerb face stays (``mesh``: its top column runs on, down on the side road's surface). [] for a column of the
    carriageway."""
    out = [[] for _ in offsets]
    sides = _sides(road, others)
    if not sides or road.kerb_h <= 0:
        return out
    L = road.line().length
    for sd in sides:
        for k, j in enumerate(sd.joins):
            if j != road.id or len(sd.ends[k]) < JOIN_LEN:
                continue
            p = sd.points[0] if k == 0 else sd.points[-1]
            s0, off, _a, _n = road.locate(np.array([p[0]]), np.array([p[1]]), far=1e9)
            sign = 1.0 if float(off[0]) >= 0 else -1.0
            reach = 2.0 * (sd.edge + road.outer) + 4.0
            ss = np.arange(max(float(s0[0]) - reach, 0.0), min(float(s0[0]) + reach, L) + GAP_STEP, GAP_STEP)
            for ci, o in enumerate(offsets):
                if o * sign <= 0 or abs(o) <= road.half + 1e-9:
                    continue
                P = road.place(ss, np.full(ss.shape, o))
                inside = sd.ribbon_at_end(P[:, 0], P[:, 1])
                if not inside.any():
                    continue
                idx = np.nonzero(inside)[0]
                lo, hi = int(idx[0]), int(idx[-1])
                g0 = ss[lo] - (0.5 * GAP_STEP if lo > 0 else 0.0)
                g1 = ss[hi] + (0.5 * GAP_STEP if hi < len(ss) - 1 else 0.0)
                out[ci].append((float(g0), float(g1)))
    return out


def _band_rows(road: Road, offs) -> np.ndarray:
    """Task 0629b: rows every 0.2 m where a joined end's kerbs and pavements ramp into the main road's pavement
    (``Road._main_band``, ``BAND_RAMP``) – the ribbon bends with the ground there."""
    L = road.line().length
    span = 2.0 * road.outer + 2.0
    out = []
    for k, pl in enumerate(road.ends):
        if len(pl) < JOIN_LEN:
            continue
        band = pl[9]
        ss = np.arange(0.0, span, 0.2) if k == 0 else np.arange(L, L - span, -0.2)
        ss = np.clip(ss, 0.0, L)
        for o in offs:
            if abs(o) <= road.half:
                continue
            P = road.place(ss, np.full(ss.shape, o))
            past = edge_in(pl, P[:, 0], P[:, 1])
            out.append(ss[(past > -band - BAND_RAMP - 0.2) & (past < -band + 0.2)])
    return np.unique(np.concatenate(out)) if out else np.zeros(0)


def _node_rows(road: Road) -> np.ndarray:
    """Task 0629d: the two seams of each junction on the road, and rows every 0.5 m where the road turns from its plane
    into its own cross-section."""
    L = road.line().length
    out = []
    for i, _z, _gx, _gy, back, ahead, fb, fa in road.nodes:
        sc = _pin_s(road, int(i))
        if back > 0:
            out.append(sc - back - np.arange(0.0, fb, 0.5))
        if ahead > 0:
            out.append(sc + ahead + np.arange(0.0, fa, 0.5))
    v = np.concatenate(out) if out else np.zeros(0)
    return v[(v >= 0.0) & (v <= L)]


def _without_nodes(road: Road, s: np.ndarray, m: int, V, UV, mark, faces, mats) -> tuple:
    """Task 0629d: the ribbon without the stretches that lie on a junction (its own ribbon is there): rows ``s`` of
    ``m`` points each."""
    gone = np.zeros(len(s) - 1, bool)
    mid = 0.5 * (s[1:] + s[:-1])
    for i, _z, _gx, _gy, back, ahead, _fb, _fa in road.nodes:
        sc = _pin_s(road, int(i))
        gone |= (mid > sc - back) & (mid < sc + ahead)
    keep = ~gone[faces[:, 0] // m]
    faces, mats = faces[keep], mats[keep]
    used = np.unique(faces)
    new = np.full(len(V), -1, np.int64)
    new[used] = np.arange(len(used))
    return V[used], UV[used], mark[used], new[faces], mats


def mesh(road: Road, others=(), t: T.Terrain | None = None) -> dict | None:
    """The ribbon: ``co`` (V x 3, world), ``faces`` (F x 4), ``mat`` (F) 0 asphalt / 1 kerb / 2 pavement, ``uv``
    (V x 2: u = offset m, + = left of the drawn direction; v = station m), ``mark`` (V: 1 = an edge line may be drawn
    here). None for a painted road. With the terrain ``t`` the ribbon lies on the ground as drawn (``height_fine`` +
    ``LIFT``) – the pad, a bump or another road's mouth included, the very surface the wheels read; without, on the
    road's own surface."""
    if road.surface != "ribbon":
        return None
    if road.kind == MOTORWAY:
        return D.motorway(road, t)
    ln = road.line()
    n = max(2, int(math.ceil(ln.length / MESH_STEP)) + 1)
    s = np.linspace(0.0, ln.length, n)
    h, w = road.half, road.edge
    eps = 1e-4
    if road.kerb_h > 0:
        cols = [(-w, MAT_WALK), (-(h + KERB_W), MAT_KERB), (-(h + KERB_LIP), MAT_KERB), (-(h + eps), MAT_KERB),
                (-h, MAT_ASPHALT), (-h / 2, MAT_ASPHALT), (0.0, MAT_ASPHALT), (h / 2, MAT_ASPHALT), (h, MAT_KERB),
                (h + eps, MAT_KERB), (h + KERB_LIP, MAT_KERB), (h + KERB_W, MAT_WALK), (w, None)]
    else:
        cols = [(-h, MAT_ASPHALT), (-h / 2, MAT_ASPHALT), (0.0, MAT_ASPHALT), (h / 2, MAT_ASPHALT), (h, None)]
    m = len(cols)
    offs = np.array([c[0] for c in cols])
    s_lo, s_hi = road.end_mitre(0, offs), road.end_mitre(1, offs)    # a joined end ends on the main road's edge
    pre = np.arange(-MESH_STEP, float(s_lo.min()), -MESH_STEP)[::-1]   # rows of their own where it reaches past
    post = ln.length + np.arange(MESH_STEP, float(s_hi.max()) - ln.length, MESH_STEP)
    s = np.concatenate([pre, s, post, _band_rows(road, offs)] + ([_node_rows(road)] if road.nodes else [])
                       + ([np.array([v for d in road.decks for v in d[:2]])] if road.decks else []))
    mg = mouth_gaps(road, others, offs)                   # a side road's mouth: kerb top and pavement make way
    extra = [v for col in mg for g in col for v in g]
    s = np.unique(np.concatenate([s, np.clip(extra, 0.0, ln.length)]))
    s = s[np.concatenate([[True], np.diff(s) > 1e-6])]
    n = len(s)
    V = np.zeros((n, m, 3))
    UV = np.zeros((n, m, 2))
    S = np.clip(s[:, None], s_lo[None, :], s_hi[None, :])
    S[0], S[-1] = s_lo, s_hi
    for j in range(m):                                    # rows inside a gap fold onto its ends (the column's own; the
        if abs(offs[j]) <= h + 2 * KERB_LIP:              # kerb face's top runs on, on the side road's surface)
            continue
        for g0, g1 in mg[j]:
            mid = 0.5 * (g0 + g1)
            inn = (S[:, j] > g0) & (S[:, j] < g1)
            S[:, j] = np.where(inn, np.where(S[:, j] < mid, g0, g1), S[:, j])
    for j, (o, _mat) in enumerate(cols):
        P = road.place(S[:, j], np.full(n, o))
        V[:, j, 0] = P[:, 0]
        V[:, j, 1] = P[:, 1]
    ground = t.height_fine(V[:, :, 0], V[:, :, 1]) if t is not None else None     # (all columns at once: a town has
    for j, (o, _mat) in enumerate(cols):                                          # hundreds of stamps to ask)
        sj = S[:, j]
        if t is None:                                       # (the kerb face's foot: the gutter)
            foot = road.kerb_h > 0 and abs(abs(o) - h) < 1e-9
            z = road.section(sj, np.full(n, np.sign(o) * h if foot else o))
        else:
            z = ground[:, j]
            if mg[j] and abs(o) <= h + 2 * KERB_LIP:      # the kerb face's top in a mouth: on the side road's surface
                inn = np.zeros(n, bool)                   # (read 2 cm out: the main road's edge is its own)
                for g0, g1 in mg[j]:
                    inn |= (sj > g0) & (sj < g1)
                if inn.any():
                    Q = road.place(sj[inn], np.full(int(inn.sum()), np.sign(o) * (h + 0.02)))
                    z[inn] = t.height_fine(Q[:, 0], Q[:, 1])
            if road.decks:                                # task 0629e: on a bridge its own surface, the ground is below
                z = np.where(road.on_deck(sj), road.section(sj, np.full(n, o)), z)
        V[:, j, 2] = z + LIFT
        UV[:, j, 0] = o
        UV[:, j, 1] = sj
    gaps = _gaps(road, others)
    kerb_face = [abs(cols[j][0] + h) < 1e-9 and abs(cols[j + 1][0] + h + eps) < 1e-9 or
                 abs(cols[j][0] - h) < 1e-9 and abs(cols[j + 1][0] - h - eps) < 1e-9 for j in range(m - 1)]

    def in_gap(i, j):
        return any(g0 - 1e-9 <= S[i, j] and S[i + 1, j] <= g1 + 1e-9 for g0, g1 in mg[j])

    faces, mats = [], []
    for i in range(n - 1):
        for j in range(m - 1):
            if S[i, j] == S[i + 1, j] and S[i, j + 1] == S[i + 1, j + 1] and not kerb_face[j]:
                continue                                  # (rows folded onto a mitred end or a gap's end)
            mat = cols[j][1]
            if (not kerb_face[j] and mg[j] and mg[j + 1] and in_gap(i, j) and in_gap(i, j + 1)
                    and min(abs(offs[j]), abs(offs[j + 1])) > h + KERB_LIP / 2):   # (the lip stays: it meets the side
                #                                                                   road's mitre)
                continue                                  # a mouth: the side road's ribbon (the kerb face stays:
                #                                           from the carriageway up to the side road's surface)
            if kerb_face[j] and S[i, j] == S[i + 1, j] and S[i, j + 1] == S[i + 1, j + 1]:
                continue
            faces.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
            mats.append(mat)
    mark = np.ones((n, m))
    for a, b, side in gaps:
        inside = (s >= a) & (s <= b)
        for j, (o, _mat) in enumerate(cols):
            if o * side > 0:
                mark[inside, j] = 0.0
    V, UV, mark = V.reshape(-1, 3), UV.reshape(-1, 2), mark.ravel()
    faces, mats = np.array(faces, np.int64).reshape(-1, 4), np.array(mats, np.int64)
    if road.nodes:
        V, UV, mark, faces, mats = _without_nodes(road, s, m, V, UV, mark, faces, mats)
    return {"co": V, "faces": faces, "mat": mats, "uv": UV, "mark": mark}


HIDE_IN = 0.05            # m: a ground face is hidden when all its corners lie this far inside a ribbon


def hidden_faces(t: T.Terrain, rds, tx: int, ty: int) -> np.ndarray:
    """(TILE x TILE) bool: the tile's ground faces that lie wholly under a ribbon (all four corners inside it) – the
    Blender side hides them (a face attribute + one Geometry Nodes Delete on the tiles), so the 0.5 m ground never
    shows through the road (at a kerb its ramp would rise 12 cm into the carriageway). Row = y, column = x."""
    win = t.tile_window(tx, ty)
    X, Y = t.grid(win)
    inside = np.zeros(X.shape, bool)
    for r in rds:
        if r.surface != "ribbon":
            continue
        x0, y0, x1, y1 = r.bounds()
        if x1 < X[0, 0] or x0 > X[0, -1] or y1 < Y[0, 0] or y0 > Y[-1, 0]:
            continue
        cov = r.cover(X, Y, HIDE_IN)                      # (a joined end: up to its mitre)
        for sd in _sides(r, rds):                         # a mouth: the kerb top and pavement made way for the side
            cov &= ~(sd.ribbon_at_end(X, Y, HIDE_IN) & ~r.cover(X, Y, -HIDE_IN, side=r.half))   # road's ribbon
            cov |= r.cover(X, Y, -HIDE_IN, side=r.half) & sd.cover(X, Y, -HIDE_IN)   # the carriageway to its edge
        inside |= cov
    for j in J.junctions(t):                              # task 0629d: a junction's own ribbon
        g = j._try() if j.ribbon else None
        if g is None or not j.meets((X[0, 0], Y[0, 0], X[0, -1], Y[-1, 0])):
            continue
        m = (X - g.C[0]) ** 2 + (Y - g.C[1]) ** 2 <= (g.core + 1.0) ** 2
        if m.any():
            inside[m] |= g.cover(X[m], Y[m], HIDE_IN)
    gap = None
    for iv in I.interchanges(t):                          # task 0629e
        if iv.meets((X[0, 0], Y[0, 0], X[0, -1], Y[-1, 0])):
            cov, open_ = iv.hides(X, Y, HIDE_IN)
            inside |= cov
            gap = open_ if gap is None else gap | open_
    out = inside[:-1, :-1] & inside[1:, :-1] & inside[:-1, 1:] & inside[1:, 1:]
    return out if gap is None else out & ~gap


KEEP = 2.0                       # m: how wide a car with its mirrors is, for a lane beside a cycle lane


def cycle_strips(road: Road) -> tuple:
    """(left, right) of the drawn direction: how much of the carriageway is a red cycle lane there, m."""
    from .road_look import CYCLE_W
    w = CYCLE_W if road.cycle else 0.0
    return w, w


def lane_middle(width: float, lanes: int, lane: int, drive: str, strips=(0.0, 0.0), wide: float = KEEP) -> float:
    """A lane's middle as an offset from the centre line (m, + = left of the drawn direction). Beside a cycle lane (``strips`` =
    how wide it is on the left and on the right) the lanes share what is left of the road, and a vehicle ``wide`` metres wide keeps
    off the red: it moves towards the middle, never beyond it."""
    a, b = -0.5 * width + strips[1], 0.5 * width - strips[0]        # the grey part, from the right edge to the left one
    mid = 0.5 * (a + b)
    if lanes == 1:
        return mid
    side = (-1.0 if drive == "right" else 1.0) * (1.0 if lane > 0 else -1.0)          # the driven side of this lane
    off = (abs(lane) - 0.5) * (b - a) / lanes
    if any(strips):
        off = min(off, max(0.5 * (b - a - wide), 0.0))
    return mid + side * off


def lane_offset(road: Road, lane: int = 1, wide: float = KEEP) -> float:
    """A lane's middle as an offset from the centre line (m, + = left of the drawn direction). Lane 1 is the first
    lane driven in the drawn direction, -1 the first the other way; the side comes from the road's ``drive``. A
    one-lane road is driven down its middle both ways. A road's cycle lanes are no part of its lanes (``lane_middle``)."""
    if isinstance(lane, bool) or not isinstance(lane, int) or lane == 0:
        raise T.TerrainError("A lane is 1, 2 … in the drawn direction, or -1, -2 … the other way")
    if road.lanes == 1:
        if abs(lane) != 1:
            raise T.TerrainError("This road has one lane")
    per_side = max(road.lanes // 2, 1)
    if abs(lane) > per_side:
        raise T.TerrainError(f"This road has {per_side} lane{'s' if per_side > 1 else ''} each way")
    if road.kind != MOTORWAY:
        return lane_middle(road.width, road.lanes, lane, road.drive, cycle_strips(road), wide)
    off = D.L1 + D.LANE * (per_side - abs(lane) + 0.5)
    right = -1.0 if road.drive == "right" else 1.0                  # the driven side of the drawn direction
    return off * right * (1.0 if lane > 0 else -1.0)


def outer_lane(road: Road, lane: int) -> bool:
    """Is this lane beside the shoulder? Motorways number from there, other roads from the middle."""
    return abs(lane) == (1 if road.kind == MOTORWAY else max(road.lanes // 2, 1))


def lane_line(road: Road, lane: int = 1) -> np.ndarray:
    """A lane's middle as a dense line (x, y) in its driving direction, for the drive core (0598 ``reduce_path``
    makes its points). Driving on the right: lane 1 = the right-hand lane in the drawn direction, -1 the right-hand
    lane the other way (the line drawn back to front)."""
    xy = road.line().offset(lane_offset(road, lane))
    return xy if lane > 0 else xy[::-1]


def _pads(t: T.Terrain) -> list:
    return [st for st in t.stamps if getattr(st, "KIND", "") == "pad"]


def problems(t: T.Terrain, road: Road) -> list:
    """What is wrong with a road, in plain words (the page shows them; nothing is refused)."""
    out = []
    ln = road.line()
    k = KINDS.get(road.kind)
    r = ln.tightest()
    if k and r < k.r_min:
        i = int(np.argmax(np.abs(ln.k)))
        out.append(f"A bend {ln.s[i]:.0f} m along is tighter than a {k.words.lower()} should be "
                   f"({r:.1f} m; {k.r_min:g} m or more)")
    if r < road.outer:
        out.append("A bend is tighter than the road is wide: its inside edge folds over")
    zs = road.z_centre(ln.s)
    gr = np.abs(np.diff(zs)) / np.maximum(np.diff(ln.s), 1e-9)
    if gr.size and float(gr.max()) > road.max_grade * 1.05:
        out.append(f"The road is steeper than {road.max_grade * 100:.0f} % in places ({gr.max() * 100:.1f} %): "
                   + ("the heights you pinned need it" if road.pins else
                      "the crossings and roundabouts on it lie at different heights" if road.nodes else
                      "its ends need it"))
    if road.pins:
        stations = np.array([_pin_s(road, i) for i, _ in road.pins])
        actual = road.section(stations, np.zeros_like(stations))
        advice = ("Move the point away from the crossing or roundabout" if road.nodes else
                  "Move the point away from the bridge" if road.decks else
                  "Move the pins further apart or change their heights")
        for (i, v), z in zip(road.pins, actual):
            if abs(z - v) > 0.02:
                out.append(f"The height pinned at point {i + 1} is not kept ({z:.2f} m, requested {v:.2f} m). {advice}")
    if road.reach >= REACH_MAX - 1e-6:
        out.append(f"A bank would reach further than {REACH_MAX:g} m: it ends in a steep step there")
    x0, y0, x1, y1 = t.rect
    xy = ln.xy
    if (xy[:, 0] < x0).any() or (xy[:, 0] > x1).any() or (xy[:, 1] < y0).any() or (xy[:, 1] > y1).any():
        out.append("Part of the road is outside the ground area – grow the area or move the road")
    for pd in _pads(t):
        px0, py0, px1, py1 = pd.rect
        g = pd.margin + pd.slope + road.outer
        on = (xy[:, 0] > px0 - g) & (xy[:, 0] < px1 + g) & (xy[:, 1] > py0 - g) & (xy[:, 1] < py1 + g)
        if on.any():
            out.append("The road crosses the machine's pad: the pad stays flat, so the road takes its height there")
            break
    for k2, j in enumerate(road.joins):
        if j and not isinstance(t.stamp(j), (Road, I.Interchange)):
            out.append(f"Its {'start' if k2 == 0 else 'end'} was joined to '{j}', which is gone")
    P = _thin(road)
    for o in roads(t):
        if o.id == road.id or o.id in road.over or road.id in o.over:
            continue
        s, off, a, near = o.locate(P[:, 0], P[:, 1], far=o.outer + road.outer)
        on = near & (a <= 0.0) & (np.abs(off) < o.outer + road.outer - 0.5)
        for jp in _join_points(road, o):
            on &= np.sqrt(((P - jp) ** 2).sum(1)) > road.outer + o.outer + JOIN_FADE
        for j in J.junctions(t):                          # (on the junction they share, and just past it)
            if tuple(j.at) in road.points and tuple(j.at) in o.points:
                g = j._try()
                on &= np.sqrt(((P - np.array(j.at)) ** 2).sum(1)) > (g.core if g else 0.0) + 1.0
        if on.any():
            out.append(f"It runs on top of '{o.id}' – move it further away, or join it to '{o.id}'")
    return out + [f"It lies so near '{n}', at another height, that its bank cuts into that road – move it further away"
                  for n in _digs(t, road)]


def _digs(t: T.Terrain, road: Road) -> list:
    """Task 0629e: the interchanges, and the roads beside a bridge's approach, into whose pavement ``road``'s banks reach."""
    ln, out, far = road.line(), [], 30.0
    s = np.arange(0.0, ln.length + 1e-6, 3.0)
    P, z, up = ln.at(s)[0], road.z_centre(s), road.on_deck(s)

    def deep(d, h):
        return np.where(h > z, (h - z) * road.cut, (z - h) * road.fill) - 0.6 > np.maximum(d - road.outer, 0.0)
    for iv in I.interchanges(t):
        d, h = iv.layout().field(P[:, 0], P[:, 1], road.outer + far)
        m = ~up & (d < road.outer + far)
        for k, e in enumerate((P[0], P[-1])):
            if road.joins[k] == iv.id:
                m &= np.hypot(*(P - e).T) > 60.0
        if (m & deep(d, h + iv.plane(P[:, 0], P[:, 1]))).any():
            out.append(iv.id)
    for o in roads(t):
        if o is road or not (o.decks or road.decks):
            continue
        so, off, a, near = o.locate(P[:, 0], P[:, 1], far=o.half + road.outer + far)
        m = near & (a <= 0.0) & ~up & ~o.on_deck(so) & ~road.in_node(s) & ~o.in_node(so)
        for jp in _join_points(road, o):
            m &= np.hypot(*(P - jp).T) > 60.0
        d = np.abs(off) - o.half
        if (m & (d > 0.0) & deep(d, o.section(so, np.sign(off) * o.half))).any():
            out.append(o.id)
    return out


from . import road_junctions as J  # noqa: E402 - task 0629d: after everything it needs from here (it imports this
#                                    module); importing the roads brings the junction's stamp kind along
from . import road_decks as D  # noqa: E402 - task 0629e: bridges and the motorway's drawing …
from . import road_interchange as I  # noqa: E402 - … and the interchanges, with their stamp kind
