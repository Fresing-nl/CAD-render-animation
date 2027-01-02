"""The terrain of the Surroundings maker's Outdoor tab (task 0627a, from prep 0627; study 0571 O1 = 0311 M1). No
Blender. The hand-over note for the tasks that build on it: ``tasks/0627/TERRAIN-API.md``.

A terrain is a regular grid of points over a rectangle of the floor (**the area**), ``step`` metres apart, cut into
**tiles** of ``TILE`` x ``TILE`` cells. A tile's mesh has (TILE + 1)² points: neighbours share their border points,
and because every tile is cut out of ONE dense array they are the same numbers in both (no cracks, no seams in the
shading – the normals are worked out on the dense array too). Per point the terrain keeps:

- ``base`` – the height the user made with the brushes and Hills (m, z up; the machine's floor is z = 0);
- ``paint`` – the shares of the 8 ground **slots** (0 … 1, they always add up to 1; slot 0 is "the rest": Erase
  paints it);
- ``channels`` – more named arrays that later tasks register (0628's scatter densities …), 0 … 1.

On top of these come the **stamps**: things that own a piece of ground and can be moved or edited without leaving a
mark behind – the machine's **pad** (here), roads (0629), bumps and potholes (O9 / 0598), building footprints (0630),
water beds (0631). ``h`` (heights as drawn) and ``shares`` (paint as drawn) are ``base`` / ``paint`` with every stamp
applied; they are worked out again only in the window a change touched, and the tiles of that window are **dirty**
(their meshes are written again – nothing else).

The same strokes give the same arrays bit for bit: no random numbers without a seed, no ``hypot`` / ``exp`` / trig in
what a brush writes (libm differs per processor – CLAUDE.md 8, task 0184); a stroke's dabs are placed from its path
only.

Units: metres, x / y on the floor, z up. Nothing here formats a number (``core/units.py`` does that).
"""

from __future__ import annotations

import base64
import contextlib
import importlib
import json
import math
import re
import zlib
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

FORMAT = 1                      # to_data's format number; from_data refuses a higher one in words
MANY_TILES = 12                 # a change of more tiles than this asks each stamp only for the tiles it reaches
TILE = 64                       # cells per tile side: 32 m at the default step
STEPS = (0.25, 0.5, 1.0, 2.0)   # the choices of "Detail" (m between points); fixed when the terrain is made
STEP = 0.5
SLOTS = 8
POINT_BUDGET = 4_000_000        # a terrain with more points is allowed, with a plain warning (never a block)
BYTES_PER_POINT = 4 * (1 + 1 + SLOTS + SLOTS + 3)   # base, h, paint, shares + a map's / tiles' normals (float32),
                                                    # before channels
HEIGHT_MAX = 10_000_000.0         # m: a height, a brush's strength at most (task 0628a: float32 never overflows)
STORE_MARK = "FRT2:"            # the start of a store string (``store_text``); a later store format gets a new mark
                                # (task 0628a: 2 = the paint as float32, exact; "FRT1:" – paint as bytes – is still read)
_CHANNEL_NAME = re.compile(r"[a-z][a-z0-9_]{0,23}\Z")   # a channel's name is part of a mesh attribute's name


class TerrainError(ValueError):
    """A request the terrain refuses; the message says why in plain words."""


# --------------------------------------------------------------------------------------------------------------------
# ground kinds and the 8 slots
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Kind:
    """What a ground IS, whatever it looks like: the Vehicles lane's grip and roughness (0598's interface note), the
    scatter's "what grows here" (0628), the Map view's colour. A slot's look (app-made or a photo ground from the
    asset picker – 0632) can change; its kind stays.

    ``grip`` = the tyre-road friction coefficient, dry (typical textbook values – the Vehicles lane checks them at a
    source before it uses them, V5); ``bump_h`` / ``bump_l`` = height and length of the ground's own unevenness (m) that
    the fine tiles add; ``dust`` / ``spray`` = a wheel throws dust / water."""
    id: str
    words: str
    grip: float
    bump_h: float
    bump_l: float
    dust: bool
    spray: bool
    colour: tuple            # the Map view's colour (sRGB 0 … 255)


KINDS: dict[str, Kind] = {k.id: k for k in (
    Kind("grass", "Grass", 0.45, 0.03, 0.8, False, False, (96, 138, 62)),
    Kind("gravel", "Gravel", 0.60, 0.02, 0.3, True, False, (158, 152, 140)),
    Kind("sand", "Sand", 0.50, 0.02, 1.2, True, False, (214, 196, 150)),
    Kind("asphalt", "Asphalt", 0.85, 0.003, 0.5, False, False, (70, 72, 76)),
    Kind("concrete", "Concrete", 0.80, 0.003, 1.0, False, False, (178, 176, 170)),
    Kind("rock", "Rock", 0.70, 0.06, 0.6, False, False, (124, 118, 110)),
    Kind("mud", "Mud", 0.30, 0.05, 0.7, False, True, (104, 84, 62)),
    Kind("snow", "Snow", 0.25, 0.02, 1.0, False, False, (236, 240, 244)),
)}


@dataclass
class Slot:
    """One of the 8 paint slots: its ground ``kind`` and its ``look`` (an id the Blender side builds: an app-made
    ground ``ground:<kind>`` today; a picker material later – 0632). ``name`` is what the swatch says."""
    kind: str
    look: str = ""
    name: str = ""

    def __post_init__(self):
        if self.kind not in KINDS:
            raise TerrainError(f"There is no ground kind '{self.kind}'")
        self.look = self.look or f"ground:{self.kind}"
        self.name = self.name or KINDS[self.kind].words


def default_slots() -> list[Slot]:
    """The 8 slots of a new terrain: one per kind, in the order of ``KINDS`` (slot 0 grass = the rest)."""
    return [Slot(k) for k in KINDS]


# --------------------------------------------------------------------------------------------------------------------
# small maths (deterministic: only + - * / sqrt floor)
# --------------------------------------------------------------------------------------------------------------------

def smoothstep(e0, e1, x):
    """0 at ``e0``, 1 at ``e1``, smooth between (``e1`` may be below ``e0``: then it falls). The edges must differ –
    an edge that may be hard goes through ``_fall``."""
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _fall(outer, inner, d):
    """1 up to ``inner``, 0 from ``outer`` on, smooth between – a brush's or a pad's edge. ``inner == outer`` is a
    hard edge (1 inside and on the edge, 0 beyond), never a division by nothing."""
    if outer <= inner:
        return np.where(np.asarray(d, float) <= outer, 1.0, 0.0)
    return smoothstep(outer, inner, d)


def _dist(dx, dy):
    return np.sqrt(dx * dx + dy * dy)            # never np.hypot: libm's last bit differs per processor


@lru_cache(maxsize=512)
def _tables(seed: int) -> tuple:
    """A seed's 256 places and values, made once (task 0873a: a large terrain asks thousands of times)."""
    rng = np.random.default_rng(seed)
    return rng.permutation(256), rng.random(256) * 2.0 - 1.0


def _value_noise(x, y, seed: int):
    perm, vals = _tables(seed)
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - xi, y - yi
    u, v = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def h(i, j):
        return vals[perm[(perm[i & 255] + j) & 255]]

    a, b = h(xi, yi), h(xi + 1, yi)
    c, d = h(xi, yi + 1), h(xi + 1, yi + 1)
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def fbm(x, y, scale: float, octaves: int = 5, seed: int = 1, gain: float = 0.5):
    """Fractal value noise about -1 … 1, features about ``scale`` metres apart; the same numbers anywhere, so a brush
    that adds it on a window gives what the whole terrain would."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    total = np.zeros(np.broadcast(x, y).shape)
    amp, f, norm = 1.0, 1.0 / scale, 0.0
    for o in range(octaves):
        total += amp * _value_noise(x * f, y * f, seed + 17 * o)
        norm += amp
        amp *= gain
        f *= 2.0
    return total / norm


# --------------------------------------------------------------------------------------------------------------------
# stamps
# --------------------------------------------------------------------------------------------------------------------

STAMPS: dict[str, type] = {}
STAMP_MODULES = {"ground_pad": "area_pieces", "surface": "area_pieces", "quay": "area_pieces", "fence": "area_pieces",
                 "potholes": "terrain_marks", "ruts": "terrain_marks",
                 "rails": "rail_bed", "bridge": "extra_pieces", "tunnel_mouth": "extra_pieces", "barrier": "extra_pieces",
                 "garden": "extra_pieces"}
#                 task 0860g: kinds whose module is loaded when a saved terrain names them (nobody has to import it first)


def stamp_kind(kind: str):
    """Class decorator: a stamp kind other modules add without changing this file (``core/roads.py``: "road")."""
    def deco(cls):
        cls.KIND = kind
        STAMPS[kind] = cls
        return cls
    return deco


class Stamp:
    """A thing that owns a piece of ground. Subclasses set ``KIND`` (``@stamp_kind``) and keep their settings as
    dataclass fields (``to_data`` writes them). ``order``: lower first (a road before the pad, the pad last – the
    machine always stands level)."""
    KIND = ""
    order = 50
    tight = False                          # True: it changes nothing at all outside its ``bounds``
    skip_distant = False                   # True: skip a disjoint batch, but keep the whole batch if it overlaps
    keep_near = False                      # True: ``keep`` is 1 further than its reach + 2 m from its ``areas``

    def bounds(self) -> tuple[float, float, float, float]:
        """(x0, y0, x1, y1): nothing outside changes."""
        raise NotImplementedError

    def areas(self) -> list:
        """Rectangles (x0, y0, x1, y1) that together hold everything this stamp changes – a long diagonal road gives
        one per piece of its line, so a change refreshes its corridor's tiles, not its whole bounds box (prep 0629).
        Default: ``[bounds()]``."""
        return [self.bounds()]

    def shape(self, X, Y, H):
        """The heights as drawn, given the heights so far at the points X, Y (any shape; the grid's points, or the
        fine tiles' 5 cm points for the Vehicles lane – so a bump is exact on both)."""
        return H

    def paint(self, X, Y, W):
        """The slot shares as drawn (W: SLOTS x shape, adds up to 1), or None when this stamp paints nothing."""
        return None

    def keep(self, X, Y, reach: float = 0.0):
        """0 … 1 per point: how much scatter (plants, rocks – 0628) may stand here. None = everywhere. ``reach`` (m,
        task 0628a): how far the thing spreads from its point (a tree's crown) – 0 on the stamp AND ``reach`` round it,
        so a crown never hangs over a machine's pad, a road or water. A stamp that keeps plants off must take it."""
        return None

    def base_changed(self, rect) -> tuple | None:
        """A brush changed the base heights in ``rect`` (x0, y0, x1, y1): a stamp whose shape follows the ground along
        its whole length (a road's smoothed profile) returns the rect to be worked out again – usually its whole
        bounds – when ``rect`` meets it; most return None. Paint never calls it."""
        return None

    def on_ground(self, t) -> None:
        """Task 0629d: called once when the stamp is put on a terrain or comes back with one, before its shape is asked –
        for a stamp whose shape follows from other stamps (a road junction from its roads). Default: nothing."""

    def check(self) -> None:
        """Raise ``TerrainError`` in plain words when a setting is impossible; ``add_stamp`` / ``move_stamp`` call it
        (a refused ``move_stamp`` keeps the old settings)."""

    def settings(self) -> list[str]:
        """The names ``move_stamp`` may change: the stamp's own fields, never ``id``, never a method."""
        return [k for k in vars(self) if not k.startswith("_") and k != "id"]

    def to_data(self) -> dict:
        d = {k: (list(v) if isinstance(v, tuple) else v) for k, v in vars(self).items() if not k.startswith("_")}
        if "kind" in d:                      # task 0629c: a road's own kind (street, lane …) was lost under the stamp's
            d["own_kind"] = d["kind"]
        d["kind"] = self.KIND
        return d


def stamp_from_data(d: dict) -> Stamp:
    """A stamp back from ``Stamp.to_data`` (lists become tuples again). An unknown kind – a later app's, or a task's
    module that is not loaded – is refused in words."""
    if not isinstance(d, dict):
        raise TerrainError("This terrain's stamps are damaged")
    d = dict(d)
    kind = d.pop("kind", "")
    if isinstance(kind, str) and kind not in STAMPS and kind in STAMP_MODULES:
        importlib.import_module("." + STAMP_MODULES[kind], __package__)
    cls = STAMPS.get(kind) if isinstance(kind, str) else None
    if cls is None:
        raise TerrainError(f"This terrain has a '{kind}' that this version of the app does not know")
    if "own_kind" in d:
        d["kind"] = d.pop("own_kind")
    for k, v in list(d.items()):
        if isinstance(v, list):
            d[k] = tuple(v)
    try:
        st = cls(**d)
    except TypeError as e:
        raise TerrainError(f"This terrain's '{kind}' has settings this version of the app does not know") from e
    _checked(st)
    return st


def _checked(st: Stamp) -> None:
    """``st.check()``, with a setting of the wrong type (None, a word for a number …) refused in words too."""
    try:
        st.check()
    except TerrainError:
        raise
    except (TypeError, ValueError, AttributeError, IndexError) as e:
        raise TerrainError(f"A {st.KIND or 'stamp'} has a setting of the wrong kind") from e


def _number(v, what: str) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        raise TerrainError(f"{what} must be a number") from None
    if not math.isfinite(f):
        raise TerrainError(f"{what} must be a number")
    return f


def _rect_dist(X, Y, rect):
    x0, y0, x1, y1 = rect
    dx = np.maximum(np.maximum(x0 - X, X - x1), 0.0)
    dy = np.maximum(np.maximum(y0 - Y, Y - y1), 0.0)
    return _dist(dx, dy)


@stamp_kind("pad")
@dataclass
class Pad(Stamp):
    """The machine's pad: flat at ``z`` over ``rect`` + ``margin``, blending into the terrain over ``slope`` metres,
    painted with ``slot`` to ``paint_margin`` beyond the rect (soft edge), and free of plants. ``rect`` follows the
    models' boxes (``pad_rect``) – Place the machine moves the stamp, never the ground under it."""
    rect: tuple = (-5.0, -5.0, 5.0, 5.0)
    z: float = 0.0
    margin: float = 2.0
    slope: float = 6.0
    slot: int = 4
    paint_margin: float = 1.0
    id: str = "pad"
    order = 90

    def bounds(self):
        r = max(self.margin + self.slope, (self.paint_margin + 0.6) if self.slot >= 0 else 0.0)
        x0, y0, x1, y1 = self.rect
        return (x0 - r, y0 - r, x1 + r, y1 + r)

    def shape(self, X, Y, H):
        d = _rect_dist(X, Y, self.rect)
        k = _fall(self.margin + self.slope, self.margin, d)
        return H * (1.0 - k) + self.z * k

    def paint(self, X, Y, W):
        if self.slot < 0:
            return None
        d = _rect_dist(X, Y, self.rect)
        w = smoothstep(self.paint_margin + 0.6, self.paint_margin, d)
        return _give(W, self.slot, w)

    def keep(self, X, Y, reach: float = 0.0):
        r = max(0.0, float(reach))
        return smoothstep(0.5 + r, 1.5 + r, _rect_dist(X, Y, self.rect))

    def check(self):
        if len(tuple(self.rect)) != 4:
            raise TerrainError("The pad needs a rectangle: x0, y0, x1, y1")
        x0, y0, x1, y1 = (_number(v, "The pad's corners") for v in self.rect)
        if x1 < x0 or y1 < y0:
            raise TerrainError("The pad's rectangle is upside down (x1 below x0 or y1 below y0)")
        self.rect = (x0, y0, x1, y1)
        _number(self.z, "The pad's height")
        if _number(self.margin, "The pad's margin") < 0 or _number(self.slope, "The pad's slope") < 0:
            raise TerrainError("The pad's margin and slope cannot be below 0")
        if _number(self.paint_margin, "The pad's paint margin") < 0:
            raise TerrainError("The pad's paint margin cannot be below 0")
        if not (isinstance(self.slot, int) and -1 <= self.slot < SLOTS):
            raise TerrainError(f"The pad's ground slot must be 0 to {SLOTS - 1}, or -1 for no paint")


@stamp_kind("bump")
@dataclass
class Bump(Stamp):
    """A speed bump / hump across a line (O9 / 0598: kept as a stamp, never pressed into the grid, so the 5 cm fine
    tiles see its real profile). ``a`` → ``b`` is its middle line, ``length`` its size along the drive, ``height``
    its top; a negative height is a dip (a pothole row: several short ones)."""
    a: tuple = (0.0, 0.0)
    b: tuple = (4.0, 0.0)
    length: float = 0.9
    height: float = 0.07
    id: str = "bump"
    order = 40

    def bounds(self):
        r = self.length
        return (min(self.a[0], self.b[0]) - r, min(self.a[1], self.b[1]) - r,
                max(self.a[0], self.b[0]) + r, max(self.a[1], self.b[1]) + r)

    def shape(self, X, Y, H):
        ax, ay = self.a
        bx, by = self.b
        ux, uy = bx - ax, by - ay
        L = math.sqrt(ux * ux + uy * uy) or 1.0
        ux, uy = ux / L, uy / L
        s = (X - ax) * ux + (Y - ay) * uy                    # along the bump's line
        t = -(X - ax) * uy + (Y - ay) * ux                   # across it (= along the drive)
        inside = smoothstep(0.0, 0.15, s) * smoothstep(L, L - 0.15, s)
        c = np.clip(np.abs(t) / (self.length / 2), 0.0, 1.0)
        prof = 1.0 - c * c                                     # a round top
        return H + self.height * prof * inside

    def check(self):
        if len(tuple(self.a)) != 2 or len(tuple(self.b)) != 2:
            raise TerrainError("A bump's ends need x and y")
        self.a = tuple(_number(v, "A bump's ends") for v in self.a)
        self.b = tuple(_number(v, "A bump's ends") for v in self.b)
        if _number(self.length, "A bump's length") <= 0:
            raise TerrainError("A bump needs a length above 0")
        _number(self.height, "A bump's height")


def _give(W, slot: int, w):
    """Paint weight ``w`` of ``slot`` over shares W: the others give way, the sum stays 1."""
    w = np.clip(w, 0.0, 1.0)
    out = W * (1.0 - w)
    out[slot] += w
    return out


# --------------------------------------------------------------------------------------------------------------------
# the terrain
# --------------------------------------------------------------------------------------------------------------------

BRUSHES = ("raise", "lower", "smooth", "flatten", "roughen", "reset")


@dataclass(eq=False)
class Terrain:
    """A terrain: ``tiles`` = (tx0, ty0, tx1, ty1), the tile numbers it covers (tile (tx, ty) reaches from
    (tx·TILE·step, ty·TILE·step) for TILE·step metres; tile numbers are kept when the area grows).

    ``version`` grows by one with every change of the ground as drawn, its paint or a channel (a brush, a stamp, Grow,
    a slot's kind): the Vehicles lane compares it to know the ground changed under a drive. It is not saved."""
    step: float = STEP
    tiles: tuple = (-2, -2, 2, 2)
    slots: list = field(default_factory=default_slots)
    stamps: list = field(default_factory=list)
    seed: int = 1
    channels: dict = field(default_factory=dict)
    base: np.ndarray = None
    paint: np.ndarray = None
    outline: object = None

    def __post_init__(self):
        if self.step not in STEPS:
            raise TerrainError(f"Detail must be one of {', '.join(f'{s:g} m' for s in STEPS)}")
        try:
            self.tiles = tuple(int(v) for v in self.tiles)
        except (TypeError, ValueError):
            raise TerrainError("The area's tiles must be four whole numbers") from None
        if len(self.tiles) != 4:
            raise TerrainError("The area's tiles must be four whole numbers")
        tx0, ty0, tx1, ty1 = self.tiles
        if tx1 <= tx0 or ty1 <= ty0:
            raise TerrainError("The area needs at least one tile")
        if len(self.slots) != SLOTS:
            raise TerrainError(f"A terrain has {SLOTS} ground slots")
        if not (isinstance(self.seed, (int, np.integer)) and 0 <= self.seed < 2 ** 31):
            raise TerrainError("A terrain's seed is a whole number from 0")
        for name in self.channels:
            _check_channel(name)
        ids = [st.id for st in self.stamps]
        if len(set(ids)) != len(ids):
            raise TerrainError("This terrain has two stamps with the same name")
        ny, nx = self.shape
        try:
            if self.base is None:
                self.base = np.zeros((ny, nx), np.float32)
            if self.paint is None:
                self.paint = np.zeros((SLOTS, ny, nx), np.float32)
                self.paint[0] = 1.0
        except (MemoryError, ValueError):
            raise TerrainError(f"This terrain is too large for this computer's memory ({ny * nx:,} points)") from None
        if self.base.shape != (ny, nx) or self.paint.shape != (SLOTS, ny, nx):
            raise TerrainError("The terrain's arrays do not fit its area")
        for k, a in list(self.channels.items()):
            if a.shape != (ny, nx):
                raise TerrainError(f"The terrain's '{k}' does not fit its area")
        try:
            self.h = self.base.copy()
            self.shares = self.paint.copy()
        except MemoryError:
            raise TerrainError(f"This terrain is too large for this computer's memory ({ny * nx:,} points)") from None
        self.dirty: set = set()
        self.version = 0
        for st in self.stamps:
            st.on_ground(self)
        self._work_out(self.tile_ids())
        self.dirty = set(self.tile_ids())

    # ---- the grid ----------------------------------------------------------------------------------------------------
    @classmethod
    def new(cls, width: float, depth: float, step: float = STEP, centre=(0.0, 0.0), **kw) -> "Terrain":
        """A flat terrain covering at least width x depth metres round ``centre``, in whole tiles."""
        if not (_number(width, "The width") > 0 and _number(depth, "The depth") > 0):
            raise TerrainError("A terrain needs a width and a depth above 0")
        if step not in STEPS:
            raise TerrainError(f"Detail must be one of {', '.join(f'{s:g} m' for s in STEPS)}")
        t = TILE * step
        try:
            cx, cy = (_number(v, "The centre") for v in centre)
        except TypeError:
            raise TerrainError("The centre must be two numbers") from None
        tiles = (math.floor((cx - width / 2) / t), math.floor((cy - depth / 2) / t),
                 math.ceil((cx + width / 2) / t), math.ceil((cy + depth / 2) / t))
        return cls(step=step, tiles=tiles, **kw)

    @property
    def shape(self) -> tuple[int, int]:
        tx0, ty0, tx1, ty1 = self.tiles
        return ((ty1 - ty0) * TILE + 1, (tx1 - tx0) * TILE + 1)

    @property
    def points(self) -> int:
        ny, nx = self.shape
        return ny * nx

    @property
    def origin(self) -> tuple[float, float]:
        return (self.tiles[0] * TILE * self.step, self.tiles[1] * TILE * self.step)

    @property
    def rect(self) -> tuple[float, float, float, float]:
        x0, y0 = self.origin
        ny, nx = self.shape
        return (x0, y0, x0 + (nx - 1) * self.step, y0 + (ny - 1) * self.step)

    def warning(self) -> str:
        """A plain warning for a large terrain ('' when none); it never blocks (owner's rule for 0636 too)."""
        n = self.points
        if n <= POINT_BUDGET:
            return ""
        mb = n * BYTES_PER_POINT / 1e6
        return (f"This terrain has {n / 1e6:.1f} million points (about {mb:.0f} MB while you work on it): drawing and "
                f"saving will be slow. A coarser Detail or a smaller area keeps it light.")

    def tile_ids(self):
        """Every tile's (tx, ty), row by row from the south-west."""
        tx0, ty0, tx1, ty1 = self.tiles
        return [(tx, ty) for ty in range(ty0, ty1) for tx in range(tx0, tx1)]

    def tile_window(self, tx: int, ty: int):
        """Rows / columns of a tile's (TILE + 1)² points in the dense arrays."""
        i0 = (tx - self.tiles[0]) * TILE
        j0 = (ty - self.tiles[1]) * TILE
        return slice(j0, j0 + TILE + 1), slice(i0, i0 + TILE + 1)

    def _all(self):
        return slice(0, self.shape[0]), slice(0, self.shape[1])

    def whole(self):
        """The window of every point (rows, columns) – for ``map_window`` of the whole area."""
        return self._all()

    def inside(self, x, y):
        """Actual ground at a point or arrays of points. The grid still covers the fetch box."""
        x, y = np.asarray(x), np.asarray(y)
        a, b, c, d = self.rect
        ok = (x >= a) & (x <= c) & (y >= b) & (y <= d)
        return ok if self.outline is None else ok & self.outline.inside(x, y)

    def outside(self):
        """One bit mask for the grid without full-size X, Y and edge arrays."""
        ny, nx = self.shape
        mask = np.zeros((ny,nx), bool)
        if self.outline is not None:
            x = self.origin[0] + np.arange(nx)*self.step
            y = self.origin[1] + np.arange(ny)*self.step
            for j in range(0, ny, TILE):
                mask[j:j+TILE] = ~self.outline.inside(x, y[j:j+TILE,None])
        return mask

    def window(self, x0: float, y0: float, x1: float, y1: float, pad: int = 0):
        """Rows / columns of the points within the rectangle (+ ``pad`` points), clipped to the area; None if outside."""
        if self.outline is not None and not pad and x0 == x1 and y0 == y1 and not self.inside(x0, y0):
            return None
        ox, oy = self.origin
        ny, nx = self.shape
        i0 = max(0, math.floor((x0 - ox) / self.step) - pad)
        i1 = min(nx, math.ceil((x1 - ox) / self.step) + 1 + pad)
        j0 = max(0, math.floor((y0 - oy) / self.step) - pad)
        j1 = min(ny, math.ceil((y1 - oy) / self.step) + 1 + pad)
        if i1 <= i0 or j1 <= j0:
            return None
        return slice(j0, j1), slice(i0, i1)

    def win_rect(self, win) -> tuple[float, float, float, float]:
        """(x0, y0, x1, y1) of a window's first and last points."""
        ox, oy = self.origin
        rows, cols = win
        return (ox + cols.start * self.step, oy + rows.start * self.step,
                ox + (cols.stop - 1) * self.step, oy + (rows.stop - 1) * self.step)

    def grid(self, win):
        """World X, Y of the points of a window (float64)."""
        ox, oy = self.origin
        rows, cols = win
        xs = ox + np.arange(cols.start, cols.stop) * self.step
        ys = oy + np.arange(rows.start, rows.stop) * self.step
        return np.meshgrid(xs, ys)

    def _tiles_of(self, win):
        """The tiles holding any point of ``win`` (a border point is in both its tiles)."""
        rows, cols = win
        tx0, ty0 = self.tiles[0], self.tiles[1]
        a = (cols.start - 1) // TILE
        b = (cols.stop - 1) // TILE
        c = (rows.start - 1) // TILE
        d = (rows.stop - 1) // TILE
        nx_t = self.tiles[2] - tx0
        ny_t = self.tiles[3] - ty0
        return {(tx0 + i, ty0 + j) for i in range(max(0, a), min(nx_t, b + 1))
                for j in range(max(0, c), min(ny_t, d + 1))}

    # ---- working out h / shares -------------------------------------------------------------------------------------
    def _refresh(self, win, stamps=None, *, mark=True) -> None:
        """h and shares in ``win`` from base / paint + the stamps (``stamps``: only these, in their order – those that
        reach this window); the window's tiles are dirty."""
        rows, cols = win
        X = Y = None
        h = self.base[rows, cols].astype(np.float64)
        W = self.paint[:, rows, cols].astype(np.float64)
        x0, y0, x1, y1 = self.win_rect(win)
        for st in sorted(self.stamps, key=lambda s: s.order) if stamps is None else stamps:
            bx0, by0, bx1, by1 = st.bounds()
            if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
                continue
            if X is None:
                X, Y = self.grid(win)
            if st.tight and stamps is not None:            # only the points it can reach: a small pad in a big tile
                k = self.window(bx0, by0, bx1, by1, pad=1)
                if k is None:
                    continue
                k = (slice(max(k[0].start - rows.start, 0), max(k[0].stop - rows.start, 0)),
                     slice(max(k[1].start - cols.start, 0), max(k[1].stop - cols.start, 0)))
                x, y = X[k], Y[k]
                if not x.size:
                    continue
                h[k] = st.shape(x, y, h[k])
                w2 = st.paint(x, y, W[(slice(None), *k)])
                if w2 is not None:
                    W[(slice(None), *k)] = w2
                continue
            h = st.shape(X, Y, h)
            w2 = st.paint(X, Y, W)
            if w2 is not None:
                W = w2
        self.h[rows, cols] = h
        self.shares[:, rows, cols] = W
        if mark:
            self._dirty(win, normals=True)

    def _dirty(self, win, normals: bool = False) -> None:
        """The tiles of ``win`` must be written again. A height change also turns the normals of the points next to it
        (central differences), so with ``normals`` the window counts one point wider: a change that reaches a window's
        edge (a stamp's own shape, a hard edge) can never leave a neighbour tile with old border normals – a seam."""
        if normals:
            ny, nx = self.shape
            rows, cols = win
            win = (slice(max(0, rows.start - 1), min(ny, rows.stop + 1)),
                   slice(max(0, cols.start - 1), min(nx, cols.stop + 1)))
        self.dirty |= self._tiles_of(win)
        self.version += 1

    def refresh_rect(self, rect) -> None:
        """Work h / shares out again in ``rect`` (x0, y0, x1, y1) and one point beyond – after a stamp changed."""
        win = self.window(*rect, pad=1)
        if win is not None:
            self._refresh(win)

    def refresh_areas(self, rects) -> None:
        """``refresh_rect`` of several rectangles, each tile's points worked out once: the rectangles are cut into
        the tiles they meet (prep 0629)."""
        tiles = set()
        for r in rects:
            win = self.window(*r, pad=1)
            if win is not None:
                tiles |= self._tiles_of(win)
        if len(tiles) > MANY_TILES:                            # task 0863c: a whole place's crossings at once
            self._work_out(sorted(tiles))
            return
        for tx, ty in sorted(tiles):
            self._refresh(self.tile_window(tx, ty))

    def refresh_all(self) -> None:
        """Work h / shares out again everywhere (after ``take_tile`` filled the work in); every tile is dirty."""
        self._work_out(self.tile_ids())

    @contextlib.contextmanager
    def still(self):
        """While this runs no stamp is added, moved or taken off: what is asked again and again (which streets meet at a
        crossing, its shape) may be answered from the first answer without looking whether something changed (task 0863c:
        4 km² of town looked through its 5,000 stamps for 6 of its 15 minutes)."""
        was = getattr(self, "_still", None)
        self._still = was or object()
        try:
            yield
        finally:
            self._still = was
            if was is None:
                self._fine = None
                self._guards = None
                self._grid_fields = None

    def _work_out(self, tiles) -> None:
        """h / shares of whole ``tiles`` from base / paint + the stamps, tile by tile, each stamp only on the tiles its
        ``areas`` meet – what ``add_stamp`` did when it was put down. One pass over everything asked every stamp for
        every point: a terrain with hundreds of roads and buildings took minutes to open (task 0863a; study 0756)."""
        with self.still():
            self._work_out_still([tuple(k) for k in tiles])

    def _work_out_still(self, tiles) -> None:
        on = {k: [] for k in tiles}
        for st in sorted(self.stamps, key=lambda s: s.order):
            mine = set()
            for r in st.areas():
                win = self.window(*r, pad=1)
                if win is not None:
                    mine |= self._tiles_of(win)
            for k in mine:
                if k in on:
                    on[k].append(st)
        # No reader should see hundreds of different versions of the same
        # roads while buildings on successive tiles look up their neighbours.
        for k in tiles:
            self._dirty(self.tile_window(*k), normals=True)
        self._grid_fields = {}
        try:
            for k in tiles:
                self._refresh(self.tile_window(*k), on[k], mark=False)
        finally:
            self._grid_fields = None

    def _changed(self, win, base: bool = True) -> None:
        """A brush changed base (or, with ``base`` False, only paint) in ``win``: stamps that follow the ground widen
        the refresh (``Stamp.base_changed`` – a paint dab never asks them)."""
        self._refresh(win)
        if not base:
            return
        rect = self.win_rect(win)
        for st in self.stamps:
            more = st.base_changed(rect)
            if more is not None:
                self.refresh_rect(more)

    # ---- stamps ------------------------------------------------------------------------------------------------------
    def add_stamp(self, st: Stamp) -> Stamp:
        """Put a stamp on the terrain (its ``id`` must be new here); only its bounds are worked out again."""
        if any(s.id == st.id for s in self.stamps):
            raise TerrainError(f"There is already a '{st.id}' on this terrain")
        _checked(st)
        self.stamps.append(st)
        st.on_ground(self)
        self.refresh_areas(st.areas())
        return st

    def stamp(self, sid: str) -> Stamp | None:
        """The stamp with this id, or None."""
        return next((s for s in self.stamps if s.id == sid), None)

    def move_stamp(self, sid: str, **settings) -> None:
        """Change a stamp's settings (its rect, its height …): where it was and where it is now are worked out again –
        the ground it left is the user's base again, no mark stays. All settings or none: an unknown name or an
        impossible value is refused in words and the stamp keeps its old settings."""
        st = self.stamp(sid)
        if st is None:
            raise TerrainError(f"There is no '{sid}' on this terrain")
        known = st.settings()
        for k in settings:
            if k not in known:
                raise TerrainError(f"A {st.KIND} has no setting '{k}'" + (" (a stamp's id stays)" if k == "id" else ""))
        old_areas = st.areas()
        old = {k: getattr(st, k) for k in settings}
        for k, v in settings.items():
            setattr(st, k, v)
        try:
            _checked(st)
        except TerrainError:
            for k, v in old.items():
                setattr(st, k, v)
            raise
        self.refresh_areas(old_areas + st.areas())

    def remove_stamp(self, sid: str) -> None:
        """Take a stamp off (nothing happens when there is none with that id): the ground under it is the user's
        again."""
        st = self.stamp(sid)
        if st is not None:
            areas = st.areas()
            self.stamps.remove(st)
            self.refresh_areas(areas)

    # ---- brushes (one dab) -------------------------------------------------------------------------------------------
    def _falloff(self, X, Y, x, y, r, hardness=0.0):
        d = _dist(X - x, Y - y) / r
        w = _fall(1.0, hardness, d)
        return w if self.outline is None else w * self.inside(X, Y)

    @staticmethod
    def _brush_args(radius, hardness):
        if not _number(radius, "A brush's size") > 0:
            raise TerrainError("A brush needs a size above 0")
        if not 0.0 <= _number(hardness, "A brush's hardness") <= 1.0:
            raise TerrainError("A brush's hardness goes from 0 (soft) to 1 (a hard edge)")

    def dab(self, brush: str, x: float, y: float, radius: float, amount: float = 0.1, target: float | None = None,
            hardness: float = 0.0) -> bool:
        """One dab of a shape brush at (x, y). ``amount``: metres at the middle for raise / lower / roughen, a share
        0 … 1 for smooth / flatten / reset (more than 1 counts as 1). ``target``: flatten's height (default: the height
        as drawn under the middle – on the pad, the pad's). Flatten, smooth and reset work on the user's own ground
        (``base``): beside a stamp the stamp still wins. ``hardness`` 0 … 1: how much of the radius is full strength.
        Smooth leaves the area's outermost points as they are. Returns False when the dab misses the area."""
        if brush not in BRUSHES:
            raise TerrainError(f"There is no brush '{brush}'")
        self._brush_args(radius, hardness)
        x, y = _number(x, "A brush's place"), _number(y, "A brush's place")
        amount = _number(amount, "A brush's strength")
        if abs(amount) > HEIGHT_MAX:
            raise TerrainError(f"A brush's strength is at most {HEIGHT_MAX:g} m")
        if target is not None:
            target = _number(target, "Flatten's height")
        win = self.window(x - radius, y - radius, x + radius, y + radius, pad=1 if brush == "smooth" else 0)
        if win is None:
            return False
        X, Y = self.grid(win)
        w = self._falloff(X, Y, x, y, radius, hardness)
        b = self.base[win].astype(np.float64)
        if brush == "raise":
            b += amount * w
        elif brush == "lower":
            b -= amount * w
        elif brush == "roughen":
            b += amount * w * fbm(X, Y, max(radius / 3.0, 2 * self.step), 3, self.seed + 101)
        elif brush == "flatten":
            if target is None:
                target = float(self.height(x, y))
            b += (target - b) * np.clip(w * amount, 0.0, 1.0)
        elif brush == "smooth":
            k = b.copy()
            k[1:-1, 1:-1] = (b[:-2, 1:-1] + b[2:, 1:-1] + b[1:-1, :-2] + b[1:-1, 2:] + 4 * b[1:-1, 1:-1]) / 8.0
            b += (k - b) * np.clip(w * amount, 0.0, 1.0)
        elif brush == "reset":
            pad = self.stamp("pad")                               # task 0834c: the machine's floor, not always 0
            b += ((pad.z if pad is not None else 0.0) - b) * np.clip(w * amount, 0.0, 1.0)
        self.base[win] = np.clip(b, -HEIGHT_MAX, HEIGHT_MAX)     # task 0628a: heights stay finite (float32)
        self._changed(win)
        return True

    def paint_dab(self, slot: int, x: float, y: float, radius: float, amount: float = 1.0, edge_noise: float = 0.35,
                  hardness: float = 0.75) -> bool:
        """Paint a ground slot; the others give way so the shares still add up to 1. ``edge_noise`` breaks the
        brush's round edge (a brush that looks like a stamp is the first thing people see – 0311). Erase = slot 0."""
        if not (isinstance(slot, (int, np.integer)) and 0 <= slot < SLOTS):
            raise TerrainError(f"There are {SLOTS} ground slots, numbered 0 to {SLOTS - 1}")
        self._brush_args(radius, hardness)
        if not 0.0 <= _number(edge_noise, "The paint's ragged edge") <= 1.0:
            raise TerrainError("The paint's ragged edge goes from 0 to 1")
        x, y = _number(x, "A brush's place"), _number(y, "A brush's place")
        amount = _number(amount, "A brush's strength")
        r = radius * (1 + edge_noise)
        win = self.window(x - r, y - r, x + r, y + r)
        if win is None:
            return False
        X, Y = self.grid(win)
        d = _dist(X - x, Y - y) / radius
        if edge_noise:
            d = d + edge_noise * fbm(X, Y, max(0.6, radius * 0.35), 3, self.seed + 5)
        w = _fall(1.0, hardness, d) * amount
        if self.outline is not None:
            w *= self.inside(X, Y)
        P = _give(self.paint[:, win[0], win[1]].astype(np.float64), slot, w)
        self.paint[:, win[0], win[1]] = P / P.sum(0)        # float32 rounding never lets the sum drift from 1
        self._changed(win, base=False)
        return True

    def channel(self, name: str) -> np.ndarray:
        """A named array (0 … 1 per point) a later task keeps on the terrain – made on first use, saved with it. The
        name: small letters, digits and _ (it becomes part of a mesh attribute's name), at most 24 characters. Write it
        only through ``channel_dab`` (or call ``touch`` after writing it yourself)."""
        _check_channel(name)
        if name not in self.channels:
            self.channels[name] = np.zeros(self.shape, np.float32)
            self._dirty(self._all())                    # every tile's mesh gains the channel's attribute
        return self.channels[name]

    def channel_dab(self, name: str, x: float, y: float, radius: float, value: float = 1.0,
                    erase: bool = False) -> bool:
        """Raise a channel towards ``value`` (0 … 1) under a soft round brush – never lower it; ``erase`` takes it
        towards 0. Returns False when the dab misses the area."""
        self._brush_args(radius, 0.0)
        if not 0.0 <= _number(value, "A channel's value") <= 1.0:
            raise TerrainError("A channel's value goes from 0 to 1")
        x, y = _number(x, "A brush's place"), _number(y, "A brush's place")
        a_all = self.channel(name)
        win = self.window(x - radius, y - radius, x + radius, y + radius)
        if win is None:
            return False
        X, Y = self.grid(win)
        w = self._falloff(X, Y, x, y, radius)
        a = a_all[win]
        if erase:
            a *= (1.0 - w).astype(np.float32)
        else:
            np.maximum(a, (w * value).astype(np.float32), out=a)
        a[...] = snap_channel(a)              # task 0628a: on the store's 1/255 grid – a reopen gives the same bits
        self._dirty(win)
        return True

    def drop_channel(self, name: str) -> bool:
        """Take a channel off the terrain (task 0628a: a layer of plants removed); every tile is written again (its
        mesh loses the channel's attribute). False when there was no such channel."""
        if name not in self.channels:
            return False
        del self.channels[name]
        self._dirty(self._all())
        return True

    def touch(self, rect=None) -> None:
        """Something wrote ``channels`` (or ``slots``) directly: mark ``rect``'s tiles (None = all) dirty and count a
        change in ``version``."""
        win = self._all() if rect is None else self.window(*(_number(v, "A rectangle's corners") for v in rect))
        if win is not None:
            self._dirty(win)

    def set_slot(self, slot: int, kind: str | None = None, look: str | None = None, name: str | None = None) -> None:
        """Change a slot's kind, look or swatch name. A new kind takes its own look and name unless the slot had
        others of its own (a picker look stays). The paint stays; grip and the Map colour follow the kind."""
        if not (isinstance(slot, (int, np.integer)) and 0 <= slot < SLOTS):
            raise TerrainError(f"There are {SLOTS} ground slots, numbered 0 to {SLOTS - 1}")
        old = self.slots[slot]
        if kind is not None and kind not in KINDS:
            raise TerrainError(f"There is no ground kind '{kind}'")
        k = kind or old.kind
        lk = look if look is not None else (old.look if old.look != f"ground:{old.kind}" else "")
        nm = name if name is not None else (old.name if old.name != KINDS[old.kind].words else "")
        self.slots[slot] = Slot(k, lk, nm)
        self.version += 1

    # ---- whole-terrain work ------------------------------------------------------------------------------------------
    def hills(self, amp: float = 6.0, scale: float = 70.0, seed: int = 3, keep_flat: float = 25.0,
              centre=(0.0, 0.0)) -> None:
        """Gentle hills over the whole area, added to the user's ground: about ±``amp`` metres, ``scale`` metres apart,
        fading to nothing within ``keep_flat`` metres of ``centre`` (0: hills everywhere). The same seed, the same
        hills."""
        _number(amp, "The hills' height")
        if not _number(scale, "The hills' spacing") > 0:
            raise TerrainError("The hills need a spacing above 0")
        if _number(keep_flat, "The flat round the machine") < 0:
            raise TerrainError("The flat round the machine cannot be below 0")
        if not (isinstance(seed, (int, np.integer)) and 0 <= seed < 2 ** 31):
            raise TerrainError("The hills' seed is a whole number from 0")
        centre = tuple(_number(v, "The hills' centre") for v in centre)
        win = self._all()
        X, Y = self.grid(win)
        r = _dist(X - centre[0], Y - centre[1])
        fade = smoothstep(keep_flat, keep_flat * 2.5, r) if keep_flat > 0 else 1.0
        self.base += (amp * fbm(X, Y, scale, 5, int(seed)) * fade).astype(np.float32)
        self._changed(win)

    def keep(self, X, Y, reach: float = 0.0, wades: float = 0.0):
        """0 … 1 per point: how much scatter the stamps allow (0628 multiplies its densities by it). ``reach`` (m, task
        0628a): how far the thing spreads from its point – each stamp keeps it that much further off. ``wades`` (m, task
        0818c): it stands in water up to this deep – a mangrove on its roots –, so water keeps it off only where deeper."""
        k = np.ones(np.shape(X))
        if not np.size(X):
            return k
        if self.outline is not None:
            k *= self.inside(X, Y)
        for st in self._keepers(X, Y, reach):
            deep = getattr(st, "wade", None) if wades > 0 else None
            a = st.keep(X, Y, reach) if deep is None else deep(X, Y, wades)
            if a is not None:
                k = k * a
        return k

    def _keepers(self, X, Y, reach: float) -> list:
        """The stamps that can keep something off these points, in their order (task 0863a: a town's 300 buildings and
        every road were asked for every tile's plants). Only a stamp that says so (``keep_near``) is left out, by its
        ``areas``."""
        still = getattr(self, "_still", None)
        key = (self.version, still or list(map(id, self.stamps)))
        had = getattr(self, "_keep_boxes", None)
        if had is None or had[0] != key:
            far = [(-np.inf, -np.inf, np.inf, np.inf)]
            some = [st.areas() if st.keep_near else far for st in self.stamps]
            boxes = np.array([a for v in some for a in v], float).reshape(-1, 4)
            had = self._keep_boxes = (key, boxes, np.repeat(np.arange(len(some)), [len(v) for v in some]))
        b, r = had[1], max(float(np.max(reach)), 0.0) + 2.0
        on = ((b[:, 0] - r <= np.max(X)) & (b[:, 2] + r >= np.min(X)) & (b[:, 1] - r <= np.max(Y))
              & (b[:, 3] + r >= np.min(Y)))
        # A thin band of scrub may have just a few candidates in a tile.
        # Its bounding rectangle crosses many more gardens than the points do.
        selected = np.flatnonzero(on)
        if np.ndim(X) == 1 and np.shape(X) == np.shape(Y) and 1 < np.size(X) and len(selected) * np.size(X) <= 100000:
            left, bottom, right, top = b[selected].T
            hit = ((left[:, None] - r <= X) & (right[:, None] + r >= X)
                   & (bottom[:, None] - r <= Y) & (top[:, None] + r >= Y))
            selected = selected[hit.any(axis=1)]
        return [self.stamps[i] for i in np.unique(had[2][selected]).tolist()]

    # ---- reading (any points; vectorised) ----------------------------------------------------------------------------
    def _fidx(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        if not (np.isfinite(x).all() and np.isfinite(y).all()):
            raise TerrainError("The points to read must be numbers")
        ox, oy = self.origin
        ny, nx = self.shape
        fx = np.clip((np.asarray(x, float) - ox) / self.step, 0.0, nx - 1.000001)
        fy = np.clip((np.asarray(y, float) - oy) / self.step, 0.0, ny - 1.000001)
        i = np.floor(fx).astype(np.int64)
        j = np.floor(fy).astype(np.int64)
        return i, j, fx - i, fy - j

    def _bilinear(self, a, x, y):
        i, j, u, v = self._fidx(x, y)
        return ((a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v)

    def height(self, x, y):
        """Height as drawn at world (x, y), bilinear between grid points (the mesh's own surface up to its quads'
        diagonals); outside the area the nearest edge's."""
        return self._bilinear(self.h, x, y)

    def _fine_index(self):
        """Only for the duration of a still block. Keep stamp order even where
        two roads and a building overlap. Unbounded stamps see every point."""
        index = getattr(self, "_fine", None)
        if index is None or index[0] != self.version:
            stamps = [s for s in sorted(self.stamps, key=lambda s: s.order) if type(s).shape is not Stamp.shape]
            everywhere = (-np.inf, -np.inf, np.inf, np.inf)
            bounds = [s.bounds() if s.tight or s.skip_distant else everywhere for s in stamps]
            index = self._fine = (self.version, stamps, np.array(bounds).reshape(-1, 4).T, {})
        return index

    def height_fine(self, x, y):
        """Height at any points with the stamps worked out AT those points (0598's 5 cm fine tiles: a bump between
        grid points is exact): the base bilinear, then every stamp."""
        X = np.asarray(x, float)
        Y = np.asarray(y, float)
        if getattr(self, "_still", None) is None or not X.size or not Y.size:
            H = self._bilinear(self.base, X, Y).astype(np.float64)
            for st in sorted(self.stamps, key=lambda s: s.order):
                H = st.shape(X, Y, H)
            return H
        _, stamps, (left, bottom, right, top), cache = self._fine_index()
        # A caller can edit its result in place (joined kerbs). Save private copies
        # of small batches only, and release them at the end of the still block.
        key = None
        if X.size + Y.size <= 4096:
            key = (X.shape, Y.shape, X.tobytes(), Y.tobytes())
            if key in cache:
                return cache[key].copy()
        H = self._bilinear(self.base, X, Y).astype(np.float64)
        hit = (left <= X.max()) & (right >= X.min()) & (bottom <= Y.max()) & (top >= Y.min())
        for i in np.flatnonzero(hit):
            st = stamps[i]
            if st.tight and X.shape == Y.shape and X.size > 64:
                m = (X >= left[i]) & (X <= right[i]) & (Y >= bottom[i]) & (Y <= top[i])
                if m.any():
                    H[m] = st.shape(X[m], Y[m], H[m])
            else:
                H = st.shape(X, Y, H)
        if key is not None and H.size <= 2048:
            if len(cache) >= 128:
                cache.clear()
            cache[key] = H.copy()
        return H

    def normal(self, x, y):
        """Unit up-normal of the bilinear surface at (x, y), shape (…, 3) – from half a step on each side; at the
        area's edge from the inside only."""
        e = self.step * 0.5
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        x0, y0, x1, y1 = self.rect
        xp, xm = np.minimum(x + e, x1), np.maximum(x - e, x0)     # at the area's edge: from the inside only
        yp, ym = np.minimum(y + e, y1), np.maximum(y - e, y0)
        dzdx = (self.height(xp, y) - self.height(xm, y)) / np.maximum(xp - xm, 1e-9)
        dzdy = (self.height(x, yp) - self.height(x, ym)) / np.maximum(yp - ym, 1e-9)
        n = np.stack([-dzdx, -dzdy, np.ones_like(dzdx)], -1)
        return n / np.sqrt((n * n).sum(-1, keepdims=True))

    def shares_at(self, x, y):
        """The 8 slot shares as drawn at (x, y): shape (…, 8)."""
        return np.stack([self._bilinear(self.shares[k], x, y) for k in range(SLOTS)], -1)

    def kind_at(self, x, y):
        """The ground kind id (of the slot with the largest share) at each point: an array of str. Where two slots have
        the same share the lower slot number wins."""
        names = np.array([s.kind for s in self.slots])
        return names[np.argmax(self.shares_at(x, y), -1)]

    def grip_at(self, x, y):
        """Grip at each point: the slots' kinds' grip weighted by their shares (a muddy road is between both)."""
        g = np.array([KINDS[s.kind].grip for s in self.slots])
        return self.shares_at(x, y) @ g

    def ray(self, origin, direction, far: float = 5000.0):
        """Where a ray (the mouse's, from the view) first meets the terrain as drawn, coming from above: (x, y, z) or
        None. Exact for the bilinear surface: the ray is cut where it crosses the grid's lines; inside one cell the
        height along it is a quadratic, so a ridge it only grazes is found too. A ray that starts under the ground
        (or enters the area under it) counts from where it first comes above. Only the terrain: a brush under the
        machine still lands on the ground. ``far``: metres along the ray at most, from where it comes down to the highest point (a flat view
        starts its rays as far up as it sees: 35 km over a real place's far land, task 0863d)."""
        o = np.asarray(origin, float)
        d = np.asarray(direction, float)
        if o.shape != (3,) or d.shape != (3,):
            raise TerrainError("A ray needs a start and a direction of three numbers each")
        n2 = float(d @ d)
        if not n2 > 0 or not math.isfinite(n2) or not np.isfinite(o).all():
            raise TerrainError("A ray needs a direction")
        d = d / math.sqrt(n2)
        top = float(self.h.max()) + 1.0
        if o[2] > top and d[2] < 0.0:
            o = o + d * ((top - o[2]) / d[2])
        x0, y0, x1, y1 = self.rect
        t0, t1 = 0.0, float(far)
        for k, (lo, hi) in enumerate(((x0, x1), (y0, y1))):     # the part of the ray over the area
            if abs(d[k]) < 1e-12:
                if not lo <= o[k] <= hi:
                    return None
                continue
            a, b = (lo - o[k]) / d[k], (hi - o[k]) / d[k]
            t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
        if t1 <= t0:
            return None
        ts = [np.array([t0, t1])]
        for k, lo in ((0, x0), (1, y0)):                         # where it crosses the grid's lines
            if abs(d[k]) < 1e-12:
                continue
            a, b = sorted(((o[k] + t0 * d[k] - lo) / self.step, (o[k] + t1 * d[k] - lo) / self.step))
            i = np.arange(math.ceil(a), math.floor(b) + 1)
            ts.append((lo + i * self.step - o[k]) / d[k])
        ts = np.unique(np.clip(np.concatenate(ts), t0, t1))

        def f(t):                                                # height of the ray over the ground
            P = o[None, :] + np.asarray(t, float).reshape(-1)[:, None] * d[None, :]
            return P[:, 2] - self.height(P[:, 0], P[:, 1])

        fe = f(ts)
        if fe[0] <= 0 and t0 > 0 and abs(fe[0]) <= 1e-9 * (1.0 + abs(o[2]) + t0) and f(0.0)[0] > 0:
            p = o + t0 * d                                       # from above onto the area's very edge
            if self.outline is None or self.inside(*p[:2]):
                return (float(p[0]), float(p[1]), float(p[2]))
        up = np.nonzero(fe > 0)[0]
        if len(up) == 0:
            return None
        i0 = int(up[0])
        if len(ts) - i0 < 2:
            return None
        ta, tb = ts[i0:-1], ts[i0 + 1:]
        f0, f1, fm = fe[i0:-1], fe[i0 + 1:], f(0.5 * (ta + tb))
        C = 2.0 * (f1 - 2.0 * fm + f0)                           # f(s) = f0 + B s + C s², s = 0 … 1 in the cell
        B = f1 - f0 - C
        with np.errstate(divide="ignore", invalid="ignore"):
            sv = np.where(C > 0, -B / (2.0 * C), 2.0)
        inner = (sv > 0) & (sv < 1)
        fv = f0 + B * sv + C * sv * sv
        hit = (f1 <= 0) | (inner & (fv <= 0))
        hits = np.nonzero(hit)[0]
        if len(hits) == 0:
            return None
        for k in hits:
            p = self._ray_hit(o, d, ta, tb, int(k), f0, B, C, sv, inner, fv)
            if self.outline is None or self.inside(*p[:2]):
                return p
        return None

    @staticmethod
    def _ray_hit(o, d, ta, tb, k, f0, B, C, sv, inner, fv):
        a0, b1, c2 = float(f0[k]), float(B[k]), float(C[k])
        end = float(sv[k]) if inner[k] and fv[k] <= 0 else 1.0
        if abs(c2) <= 1e-12 * (abs(b1) + abs(a0)) or c2 == 0.0:      # straight in this cell
            s_hit = -a0 / b1 if b1 < 0 else end
        else:                                                     # the first root of a0 + b1 s + c2 s² in [0, end]
            q = math.sqrt(max(b1 * b1 - 4.0 * c2 * a0, 0.0))
            roots = [r for r in ((-b1 - q) / (2.0 * c2), (-b1 + q) / (2.0 * c2)) if -1e-12 <= r <= end + 1e-12]
            s_hit = min(roots) if roots else end
        hi = float(ta[k] + min(max(s_hit, 0.0), 1.0) * (tb[k] - ta[k]))
        p = o + hi * d
        return (float(p[0]), float(p[1]), float(p[2]))

    def circle(self, x: float, y: float, r: float, n: int = 64, lift: float = 0.05):
        """The brush's circle lying on the terrain (n + 1 points, closed) – what the view draws under the mouse."""
        if not (isinstance(n, (int, np.integer)) and n >= 3):
            raise TerrainError("A circle needs at least 3 points")
        x, y, r = _number(x, "The circle's middle"), _number(y, "The circle's middle"), _number(r, "The circle's size")
        a = np.linspace(0.0, 2 * math.pi, n + 1)
        px, py = x + r * np.cos(a), y + r * np.sin(a)
        return np.stack([px, py, self.height(px, py) + lift], 1)

    # ---- tiles for the meshes ----------------------------------------------------------------------------------------
    def normals(self, win):
        """Up-normals at the points of ``win`` from the dense heights (central differences with the neighbours beyond
        the window): a tile's border normals are the same as its neighbour's – no seams in the shading."""
        rows, cols = win
        ny, nx = self.shape
        r0, r1 = max(0, rows.start - 1), min(ny, rows.stop + 1)
        c0, c1 = max(0, cols.start - 1), min(nx, cols.stop + 1)
        H = self.h[r0:r1, c0:c1].astype(np.float64)
        gy, gx = np.gradient(H, self.step)
        gx = gx[rows.start - r0: rows.start - r0 + (rows.stop - rows.start),
                cols.start - c0: cols.start - c0 + (cols.stop - cols.start)]
        gy = gy[rows.start - r0: rows.start - r0 + (rows.stop - rows.start),
                cols.start - c0: cols.start - c0 + (cols.stop - cols.start)]
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        return (n / np.sqrt((n * n).sum(-1, keepdims=True))).astype(np.float32)

    def tile_arrays(self, tx: int, ty: int) -> dict:
        """Everything a tile's mesh holds, flat in point order (row by row, x fastest), positions RELATIVE to the
        tile's corner (the tile object stands there: 32-bit numbers stay fine far from the origin):
        ``co`` (N, 3), ``normal`` (N, 3), ``base`` (N,), ``w0`` / ``w1`` (N, 4) = the shares of slots 0–3 / 4–7 as
        drawn, ``p0`` / ``p1`` = the PAINTED shares (the user's work: what the project keeps), channels by name."""
        win = self.tile_window(tx, ty)
        X, Y = self.grid(win)
        cx, cy = tx * TILE * self.step, ty * TILE * self.step
        co = np.stack([X - cx, Y - cy, self.h[win]], -1).reshape(-1, 3).astype(np.float32)
        out = {"co": co, "normal": self.normals(win).reshape(-1, 3), "base": self.base[win].ravel().copy(),
               "corner": (cx, cy)}
        S = self.shares[:, win[0], win[1]].reshape(SLOTS, -1).T
        P = self.paint[:, win[0], win[1]].reshape(SLOTS, -1).T
        out["w0"], out["w1"] = np.ascontiguousarray(S[:, :4]), np.ascontiguousarray(S[:, 4:])
        out["p0"], out["p1"] = np.ascontiguousarray(P[:, :4]), np.ascontiguousarray(P[:, 4:])
        for k, a in self.channels.items():
            out["c_" + k] = a[win].ravel().copy()
        return out

    def take_tile(self, tx: int, ty: int, base, p0, p1, channels: dict | None = None) -> None:
        """A tile's saved work back into the dense arrays (after an undo, from the meshes' attributes): the border
        points are written by both neighbours with the same numbers. Call ``refresh_all`` when every tile is in."""
        if (tx, ty) not in set(self.tile_ids()):
            raise TerrainError(f"The tile {tx}, {ty} is not on this terrain")
        win = self.tile_window(tx, ty)
        n = (TILE + 1, TILE + 1)
        try:
            b = np.asarray(base, np.float32).reshape(n)
            P = np.concatenate([np.asarray(p0, np.float32).reshape(-1, 4),
                                np.asarray(p1, np.float32).reshape(-1, 4)], 1).T.reshape(SLOTS, *n)
            chans = {k: np.asarray(a, np.float32).reshape(n) for k, a in (channels or {}).items()}
            for k in chans:
                _check_channel(k)
        except ValueError:
            raise TerrainError(f"The tile {tx}, {ty} does not have this terrain's number of points") from None
        self.base[win] = b
        self.paint[:, win[0], win[1]] = P
        for k, a in chans.items():
            self.channel(k)[win] = a

    @staticmethod
    def tile_faces() -> np.ndarray:
        """Quads of a tile's mesh (the same for every tile): (TILE², 4) point indices, counter-clockwise from above."""
        n = TILE + 1
        i = np.arange(TILE)
        a = (i[:, None] * n + i[None, :]).ravel()
        return np.stack([a, a + 1, a + n + 1, a + n], 1).astype(np.int32)

    def take_dirty(self) -> list:
        """The tiles to write again since the last call (sorted), and forget them."""
        out = sorted(self.dirty, key=lambda t: (t[1], t[0]))
        self.dirty = set()
        return out

    # ---- the area grows ----------------------------------------------------------------------------------------------
    def grow(self, tiles: tuple) -> None:
        """Cover more tiles (never fewer – a smaller area is a later choice that would drop the user's work): new
        ground continues the edge's heights, is slot 0 and has no channel. Tile numbers stay; every tile is dirty."""
        try:
            tiles = tuple(int(v) for v in tiles)
        except (TypeError, ValueError):
            raise TerrainError("The area's tiles must be four whole numbers") from None
        if len(tiles) != 4:
            raise TerrainError("The area's tiles must be four whole numbers")
        tx0, ty0, tx1, ty1 = self.tiles
        nx0, ny0, nx1, ny1 = (min(tx0, tiles[0]), min(ty0, tiles[1]), max(tx1, tiles[2]), max(ty1, tiles[3]))
        if (nx0, ny0, nx1, ny1) == self.tiles:
            return
        pad = ((ty0 - ny0) * TILE, (ny1 - ty1) * TILE), ((tx0 - nx0) * TILE, (nx1 - tx1) * TILE)
        self.base = np.pad(self.base, pad, mode="edge")
        self.paint = np.pad(self.paint, ((0, 0),) + pad)
        self.paint[0][self.paint.sum(0) < 0.5] = 1.0
        self.channels = {k: np.pad(a, pad) for k, a in self.channels.items()}
        self.tiles = (nx0, ny0, nx1, ny1)
        self.h = self.base.copy()
        self.shares = self.paint.copy()
        self._work_out(self.tile_ids())

    def coarser(self, step: float) -> "Terrain":
        """Task 0629e: the same ground with less detail (``step`` = 2 x, 4 x … its own): every point it keeps has the height,
        paint and channels it had, the stamps are the same. A new terrain; this one stays as it is."""
        k = round(step / self.step)
        if step not in STEPS or k < 1 or abs(k * self.step - step) > 1e-9:
            raise TerrainError(f"A ground of {self.step:g} m detail cannot get {step:g} m")
        tx0, ty0, tx1, ty1 = self.tiles
        new = (math.floor(tx0 / k), math.floor(ty0 / k), math.ceil(tx1 / k), math.ceil(ty1 / k))
        pad = (((ty0 - new[1] * k) * TILE, (new[3] * k - ty1) * TILE), ((tx0 - new[0] * k) * TILE, (new[2] * k - tx1) * TILE))
        meta, _arrays = self.to_data()
        arrays = {"base": np.pad(self.base, pad, mode="edge")[::k, ::k],
                  "paint": np.pad(self.paint, ((0, 0),) + pad, mode="edge")[:, ::k, ::k]}
        arrays.update({"c_" + n: np.pad(a, pad)[::k, ::k] for n, a in self.channels.items()})
        meta.update(step=step, tiles=list(new))
        return Terrain.from_data(meta, {n: np.ascontiguousarray(a) for n, a in arrays.items()})

    # ---- saving ------------------------------------------------------------------------------------------------------
    def metadata(self) -> dict:
        """Settings alone. Giving a collection its text needs no copies of the ground, paint or channels."""
        meta = {"format": FORMAT, "step": self.step, "tiles": list(self.tiles), "seed": self.seed,
                "slots": [{"kind": s.kind, "look": s.look, "name": s.name} for s in self.slots],
                "stamps": [s.to_data() for s in self.stamps], "channels": sorted(self.channels)}
        if self.outline is not None:
            meta["outline"] = self.outline.to_json()
        return meta

    def to_data(self) -> tuple[dict, dict]:
        """(settings, arrays): the settings as one plain JSON-ready dict, the user's work as arrays (base, paint,
        channels) as copies. Everything else (h, shares, normals, meshes) is made again from these. ``store_text`` packs
        both into one string (a project, a preset – 0634)."""
        meta = self.metadata()
        arrays = {"base": self.base.copy(), "paint": self.paint.copy()}
        arrays.update({"c_" + k: a.copy() for k, a in self.channels.items()})
        return meta, arrays

    @classmethod
    def from_data(cls, meta: dict, arrays: dict | None = None) -> "Terrain":
        """A terrain back from ``to_data`` (without arrays: flat, slot 0, the stamps on it). A newer format, an unknown
        stamp kind or damaged settings are refused in words (``TerrainError``)."""
        try:
            if int(meta.get("format", 0)) > FORMAT:
                raise TerrainError("This terrain was made by a newer version of the app: update the app to open it")
            arrays = arrays or {}
            chans = {k: np.array(arrays["c_" + k], np.float32) for k in meta.get("channels", ())
                     if "c_" + k in arrays}
            from . import place_outline
            return cls(outline=place_outline.read(meta.get("outline")), step=float(meta["step"]), tiles=tuple(meta["tiles"]), seed=int(meta.get("seed", 1)),
                       slots=[Slot(**s) for s in meta.get("slots", [])] or default_slots(),
                       stamps=[stamp_from_data(s) for s in meta.get("stamps", [])],
                       channels=chans,
                       base=None if "base" not in arrays else np.array(arrays["base"], np.float32),
                       paint=None if "paint" not in arrays else np.array(arrays["paint"], np.float32))
        except TerrainError:
            raise
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            raise TerrainError("This terrain's saved settings are damaged") from e


# --------------------------------------------------------------------------------------------------------------------
# a stroke: dabs along the mouse's path
# --------------------------------------------------------------------------------------------------------------------

class Stroke:
    """Turns mouse points into dabs every ``spacing`` metres along the path (a quarter of the brush by default): the
    first dab where the stroke starts, then one each time the path has gone ``spacing`` further – also when that is
    longer than one mouse step. The dabs depend only on the points given, not on how many came: the same path gives the
    same terrain. ``dab(x, y, pressure)`` is called for each."""

    def __init__(self, dab, radius: float, spacing: float | None = None):
        self.dab = dab
        if spacing is None:
            spacing = max(_number(radius, "A brush's size") * 0.25, 1e-3)
        if not _number(spacing, "A stroke's spacing") > 0:
            raise TerrainError("A stroke's spacing must be above 0")
        self.spacing = float(spacing)
        self.last = None
        self.done = 0.0              # path length from the stroke's start to ``last``
        self.count = 0               # dabs so far; dab k lies k · spacing along the path

    def to(self, x: float, y: float, pressure: float = 1.0) -> int:
        """The mouse is at (x, y): place the dabs up to here; returns how many. Dab k lies at k · spacing along the
        path (worked out by multiplying, never by adding steps up), and one that lands within a billionth of the path
        length past the end counts as on it – so a path cut into more mouse points gives the same dabs (to rounding)."""
        x, y = _number(x, "A stroke's point"), _number(y, "A stroke's point")
        pressure = _number(pressure, "The pen's pressure")
        if self.last is None:
            self.dab(x, y, pressure)
            self.last = (x, y)
            self.count = 1
            return 1
        ax, ay = self.last
        dx, dy = x - ax, y - ay
        L = math.sqrt(dx * dx + dy * dy)
        s0, s1 = self.done, self.done + L
        eps = 1e-9 * max(1.0, s1)
        n = 0
        while self.count * self.spacing <= s1 + eps:
            t = 0.0 if L == 0 else min(1.0, max(0.0, (self.count * self.spacing - s0) / L))
            self.dab(ax + dx * t, ay + dy * t, pressure)
            self.count += 1
            n += 1
        self.done = s1
        self.last = (x, y)
        return n


# --------------------------------------------------------------------------------------------------------------------
# the Map view
# --------------------------------------------------------------------------------------------------------------------

def map_picture(t: Terrain, contour: float = 1.0, major: int = 5, shade: float = 0.55) -> np.ndarray:
    """The Map view of the whole area (``map_window`` of ``t.whole()``)."""
    return map_window(t, t.whole(), contour, major, shade)


def map_window(t: Terrain, win, contour: float = 1.0, major: int = 5, shade: float = 0.55) -> np.ndarray:
    """The Map view of a window (rows, columns – a tile's ``tile_window`` after a stroke, or ``whole()``): one pixel
    per grid point, RGBA uint8, row 0 = the window's south edge (Blender's image order). The same pixels as that part
    of the whole map, bit for bit, so a stroke redraws only its tiles. Colour = the slots' kinds' map colours by their
    shares, hill shading from the north-west, height lines every ``contour`` metres (every ``major``-th darker), the
    pad's outline in white."""
    rows, cols = win
    r0, c0 = max(0, rows.start - 1), max(0, cols.start - 1)     # a height line is found against the point before
    g = (slice(r0, rows.stop), slice(c0, cols.stop))
    cut = (slice(rows.start - r0, None), slice(cols.start - c0, None))
    colours = np.array([KINDS[s.kind].colour for s in t.slots], np.float64) / 255.0       # (8, 3)
    rgb = np.einsum("kyx,kc->yxc", t.shares[:, g[0], g[1]].astype(np.float64), colours)[cut]
    n = t.normals(win).astype(np.float64)
    light = np.array([-0.5, 0.5, 0.7])
    light /= np.linalg.norm(light)
    lam = np.clip(n @ light, 0.0, 1.0)
    flat = light[2]
    rgb *= ((1.0 - shade) + shade * np.clip(lam / flat, 0.0, 1.4))[..., None]
    if contour > 0:
        band = np.floor(t.h[g] / contour).astype(np.int64)
        edge = np.zeros(band.shape, bool)
        edge[1:, :] |= band[1:, :] != band[:-1, :]
        edge[:, 1:] |= band[:, 1:] != band[:, :-1]
        is_major = (band % major) == 0
        edge, is_major = edge[cut], is_major[cut]
        rgb[edge & ~is_major] *= 0.72
        rgb[edge & is_major] *= 0.45
    X = Y = None
    for st in t.stamps:
        if isinstance(st, Pad):
            if X is None:
                X, Y = t.grid(win)
            d = _rect_dist(X, Y, st.rect)
            rgb[(d > 0) & (d <= t.step * 1.01)] = 1.0
    out = np.empty(rgb.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = 255
    return out


# --------------------------------------------------------------------------------------------------------------------
# the project's store: one text
# --------------------------------------------------------------------------------------------------------------------

def _plain(v):
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, np.ndarray):
        return v.tolist()
    raise TypeError(f"{type(v).__name__} cannot be saved")


def snap_channel(a) -> np.ndarray:
    """A channel's values on the store's grid (k / 255) as float32 – exactly what ``from_store`` gives back (task
    0628a: what decides a plant must not move at a save + open)."""
    return (np.floor(np.clip(np.asarray(a, np.float64), 0.0, 1.0) * 255.0 + 0.5) / 255.0).astype(np.float32)


def _shares_to_bytes(P: np.ndarray) -> np.ndarray:
    """Shares (k, n) adding up to 1 → uint8 adding up to exactly 255 per point (largest remainder): each share comes
    back within 1/255 and the shares still add up to 1."""
    x = np.clip(P.astype(np.float64), 0.0, 1.0) * 255.0
    q = np.floor(x)
    left = (255 - q.sum(0)).astype(np.int64)                    # 0 … k-1 units to hand out per point
    cols = np.nonzero(left > 0)[0]                               # most points hold one slot whole: nothing to share
    if len(cols):
        sub = q[:, cols]
        order = np.argsort(-(x[:, cols] - sub), axis=0, kind="stable")   # largest remainder first, lower slot on a tie
        rank = np.empty_like(order)
        np.put_along_axis(rank, order, np.arange(P.shape[0])[:, None].repeat(len(cols), 1), 0)
        q[:, cols] = sub + (rank < left[cols][None, :])
    return q.astype(np.uint8)


def _shuffle(a: np.ndarray) -> bytes:
    """float32 → its bytes in four planes (all first bytes, then all second …): zlib packs heights far better so."""
    return np.ascontiguousarray(a.astype("<f4").reshape(-1).view(np.uint8).reshape(-1, 4).T).tobytes()


def _unshuffle(b: bytes, n: int) -> np.ndarray:
    return np.frombuffer(b, np.uint8).reshape(4, n).T.copy().view("<f4").reshape(-1).astype(np.float32)


def store_text(t: Terrain) -> str:
    """The terrain as ONE text for the project (0627b keeps it on the terrain's collection; a preset – 0634 – in a
    file): the settings and stamps as JSON, the heights and the paint as float32 (exact – task 0628a: the plants are
    worked out from the paint, so a reopen must give the same bits), the channels as bytes (``channel_dab`` keeps them
    on that 1/255 grid, so they come back exact too), zlib, base85 – text, because Blender 5.2.3 cuts a bytes property at
    its first zero byte. Starts with ``STORE_MARK``."""
    meta, arrays = t.to_data()
    head = json.dumps(meta, sort_keys=True, separators=(",", ":"), default=_plain).encode("utf-8")
    n = t.points
    parts = [len(head).to_bytes(4, "little"), head, _shuffle(arrays["base"]),
             b"".join(_shuffle(arrays["paint"][k]) for k in range(SLOTS))]
    for k in meta["channels"]:
        c = np.clip(arrays["c_" + k].reshape(-1).astype(np.float64), 0.0, 1.0)
        parts.append(np.floor(c * 255.0 + 0.5).astype(np.uint8).tobytes())
    return STORE_MARK + base64.b85encode(zlib.compress(b"".join(parts), 6)).decode("ascii")


def from_store(text: str) -> Terrain:
    """A terrain back from ``store_text``. A store from a newer app or a damaged one is refused in words."""
    if not isinstance(text, str):
        raise TerrainError("The saved terrain is damaged")
    m = re.match(r"FRT(\d+):", text)
    if m is None:
        raise TerrainError("The saved terrain is damaged")
    fmt = int(m.group(1))
    if text[:m.end()] not in (STORE_MARK, "FRT1:"):
        if fmt > int(STORE_MARK[3:-1]):
            raise TerrainError("This terrain was saved by a newer version of the app: update the app to open it")
        raise TerrainError("The saved terrain is damaged")
    pb = 4 if fmt >= 2 else 1                       # bytes per paint value: format 2 float32, format 1 uint8
    try:
        raw = zlib.decompress(base64.b85decode(text[m.end():]))
        hl = int.from_bytes(raw[:4], "little")
        meta = json.loads(raw[4:4 + hl].decode("utf-8"))
        ny, nx = _shape_of(meta)
        chans = meta.get("channels", [])
        if not (isinstance(chans, list) and all(isinstance(k, str) for k in chans)):
            raise ValueError("channels")
    except TerrainError:
        raise
    except (ValueError, KeyError, TypeError, AttributeError, zlib.error, UnicodeDecodeError) as e:
        raise TerrainError("The saved terrain is damaged") from e
    if isinstance(meta, dict) and isinstance(meta.get("format"), int) and meta["format"] > FORMAT:
        raise TerrainError("This terrain was made by a newer version of the app: update the app to open it")
    n = ny * nx
    if len(raw) != 4 + hl + 4 * n + pb * SLOTS * n + len(chans) * n:
        raise TerrainError("The saved terrain is damaged")
    o = 4 + hl
    arrays = {"base": _unshuffle(raw[o:o + 4 * n], n).reshape(ny, nx)}
    o += 4 * n
    if pb == 4:
        arrays["paint"] = np.stack([_unshuffle(raw[o + 4 * n * k:o + 4 * n * (k + 1)], n).reshape(ny, nx)
                                    for k in range(SLOTS)])
        P = arrays["paint"]
        if not (np.isfinite(P).all() and P.min() >= -1e-6 and P.max() <= 1.0 + 1e-6):
            raise TerrainError("The saved terrain is damaged")
    else:
        arrays["paint"] = (np.frombuffer(raw[o:o + SLOTS * n], np.uint8).reshape(SLOTS, ny, nx) / 255.0
                           ).astype(np.float32)
    o += pb * SLOTS * n
    if not np.isfinite(arrays["base"]).all() or np.abs(arrays["base"]).max() > HEIGHT_MAX:
        raise TerrainError("The saved terrain is damaged")
    for k in chans:
        arrays["c_" + k] = (np.frombuffer(raw[o:o + n], np.uint8).reshape(ny, nx) / 255.0).astype(np.float32)
        o += n
    return Terrain.from_data(meta, arrays)


def _shape_of(meta: dict) -> tuple[int, int]:
    tx0, ty0, tx1, ty1 = (int(v) for v in meta["tiles"])
    if tx1 <= tx0 or ty1 <= ty0:
        raise ValueError("no tiles")
    return ((ty1 - ty0) * TILE + 1, (tx1 - tx0) * TILE + 1)


def _check_channel(name) -> None:
    if not (isinstance(name, str) and _CHANNEL_NAME.match(name)):
        raise TerrainError(f"A channel's name is small letters, digits and _ (at most 24), not '{name}'")


def pad_rect(boxes, margin: float = 0.0):
    """The pad under the models: the union of their world boxes' footprints ((min, max) pairs of 3-vectors – the model
    roots' ``fr_min`` / ``fr_max``), + ``margin``. None when there are none."""
    xs0, ys0, xs1, ys1 = [], [], [], []
    for mn, mx in boxes:
        xs0.append(mn[0])
        ys0.append(mn[1])
        xs1.append(mx[0])
        ys1.append(mx[1])
    if not xs0:
        return None
    return (min(xs0) - margin, min(ys0) - margin, max(xs1) + margin, max(ys1) + margin)
