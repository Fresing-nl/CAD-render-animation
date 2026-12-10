"""The terrain of the Surroundings maker's Outdoor tab (task 0627 – PREP PROTOTYPE on ``prep/0627-terrain``, study
0571 O1 = 0311 M1). No Blender.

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

import math
from dataclasses import dataclass, field

import numpy as np

FORMAT = 1                      # to_data's format number; from_data refuses a higher one in words
TILE = 64                       # cells per tile side: 32 m at the default step
STEPS = (0.25, 0.5, 1.0, 2.0)   # the choices of "Detail" (m between points); fixed when the terrain is made
STEP = 0.5
SLOTS = 8
POINT_BUDGET = 4_000_000        # a terrain with more points is allowed, with a plain warning (never a block)
BYTES_PER_POINT = 4 * (1 + 1 + SLOTS + SLOTS + 3)   # base, h, paint, shares, normals (float32) – before channels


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
    return [Slot(k) for k in ("grass", "gravel", "sand", "asphalt", "concrete", "rock", "mud", "snow")]


# --------------------------------------------------------------------------------------------------------------------
# small maths (deterministic: only + - * / sqrt floor)
# --------------------------------------------------------------------------------------------------------------------

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _dist(dx, dy):
    return np.sqrt(dx * dx + dy * dy)            # never np.hypot: libm's last bit differs per processor


def _value_noise(x, y, seed: int):
    rng = np.random.default_rng(seed)
    perm = rng.permutation(256)
    vals = rng.random(256) * 2.0 - 1.0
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

    def bounds(self) -> tuple[float, float, float, float]:
        """(x0, y0, x1, y1): nothing outside changes."""
        raise NotImplementedError

    def shape(self, X, Y, H):
        """The heights as drawn, given the heights so far at the points X, Y (any shape; the grid's points, or the
        fine tiles' 5 cm points for the Vehicles lane – so a bump is exact on both)."""
        return H

    def paint(self, X, Y, W):
        """The slot shares as drawn (W: SLOTS x shape, adds up to 1), or None when this stamp paints nothing."""
        return None

    def keep(self, X, Y):
        """0 … 1 per point: how much scatter (plants, rocks – 0628) may stand here. None = everywhere."""
        return None

    def base_changed(self, rect) -> tuple | None:
        """A brush changed the base heights in ``rect``: a stamp whose shape follows the ground along its whole length
        (a road's smoothed profile) returns its whole bounds to be worked out again; most return None."""
        return None

    def to_data(self) -> dict:
        d = {k: (list(v) if isinstance(v, tuple) else v) for k, v in self.__dict__.items() if not k.startswith("_")}
        d["kind"] = self.KIND
        return d


def stamp_from_data(d: dict) -> Stamp:
    d = dict(d)
    kind = d.pop("kind", "")
    cls = STAMPS.get(kind)
    if cls is None:
        raise TerrainError(f"This terrain has a '{kind}' that this version of the app does not know")
    for k, v in list(d.items()):
        if isinstance(v, list):
            d[k] = tuple(v)
    return cls(**d)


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
        r = self.margin + self.slope
        x0, y0, x1, y1 = self.rect
        return (x0 - r, y0 - r, x1 + r, y1 + r)

    def shape(self, X, Y, H):
        d = _rect_dist(X, Y, self.rect)
        k = smoothstep(self.margin + self.slope, self.margin, d)
        return H * (1.0 - k) + self.z * k

    def paint(self, X, Y, W):
        if self.slot < 0:
            return None
        d = _rect_dist(X, Y, self.rect)
        w = smoothstep(self.paint_margin + 0.6, self.paint_margin, d)
        return _give(W, self.slot, w)

    def keep(self, X, Y):
        return smoothstep(0.5, 1.5, _rect_dist(X, Y, self.rect))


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
    (tx·TILE·step, ty·TILE·step) for TILE·step metres; tile numbers are kept when the area grows)."""
    step: float = STEP
    tiles: tuple = (-2, -2, 2, 2)
    slots: list = field(default_factory=default_slots)
    stamps: list = field(default_factory=list)
    seed: int = 1
    channels: dict = field(default_factory=dict)
    base: np.ndarray = None
    paint: np.ndarray = None

    def __post_init__(self):
        if self.step not in STEPS:
            raise TerrainError(f"Detail must be one of {', '.join(f'{s:g} m' for s in STEPS)}")
        tx0, ty0, tx1, ty1 = self.tiles
        if tx1 <= tx0 or ty1 <= ty0:
            raise TerrainError("The area needs at least one tile")
        ny, nx = self.shape
        if self.base is None:
            self.base = np.zeros((ny, nx), np.float32)
        if self.paint is None:
            self.paint = np.zeros((SLOTS, ny, nx), np.float32)
            self.paint[0] = 1.0
        if self.base.shape != (ny, nx) or self.paint.shape != (SLOTS, ny, nx):
            raise TerrainError("The terrain's arrays do not fit its area")
        for k, a in list(self.channels.items()):
            if a.shape != (ny, nx):
                raise TerrainError(f"The terrain's '{k}' does not fit its area")
        self.h = self.base.copy()
        self.shares = self.paint.copy()
        self.dirty: set = set()
        self._refresh(self._all())
        self.dirty = set(self.tile_ids())

    # ---- the grid ----------------------------------------------------------------------------------------------------
    @classmethod
    def new(cls, width: float, depth: float, step: float = STEP, centre=(0.0, 0.0), **kw) -> "Terrain":
        """A flat terrain covering at least width x depth metres round ``centre``, in whole tiles."""
        t = TILE * step
        cx, cy = centre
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
        tx0, ty0, tx1, ty1 = self.tiles
        return [(tx, ty) for ty in range(ty0, ty1) for tx in range(tx0, tx1)]

    def tile_window(self, tx: int, ty: int):
        """Rows / columns of a tile's (TILE + 1)² points in the dense arrays."""
        i0 = (tx - self.tiles[0]) * TILE
        j0 = (ty - self.tiles[1]) * TILE
        return slice(j0, j0 + TILE + 1), slice(i0, i0 + TILE + 1)

    def _all(self):
        return slice(0, self.shape[0]), slice(0, self.shape[1])

    def window(self, x0: float, y0: float, x1: float, y1: float, pad: int = 0):
        """Rows / columns of the points within the rectangle (+ ``pad`` points), clipped to the area; None if outside."""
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
    def _refresh(self, win) -> None:
        """h and shares in ``win`` from base / paint + the stamps; the window's tiles are dirty."""
        rows, cols = win
        X = Y = None
        h = self.base[rows, cols].astype(np.float64)
        W = self.paint[:, rows, cols].astype(np.float64)
        x0, y0, x1, y1 = self.win_rect(win)
        for st in sorted(self.stamps, key=lambda s: s.order):
            bx0, by0, bx1, by1 = st.bounds()
            if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
                continue
            if X is None:
                X, Y = self.grid(win)
            h = st.shape(X, Y, h)
            w2 = st.paint(X, Y, W)
            if w2 is not None:
                W = w2
        self.h[rows, cols] = h
        self.shares[:, rows, cols] = W
        self.dirty |= self._tiles_of(win)

    def refresh_rect(self, rect) -> None:
        win = self.window(*rect, pad=1)
        if win is not None:
            self._refresh(win)

    def _changed(self, win) -> None:
        """A brush changed base / paint in ``win``: stamps that follow the ground widen it."""
        self._refresh(win)
        rect = self.win_rect(win)
        for st in self.stamps:
            more = st.base_changed(rect)
            if more is not None:
                self.refresh_rect(more)

    # ---- stamps ------------------------------------------------------------------------------------------------------
    def add_stamp(self, st: Stamp) -> Stamp:
        if any(s.id == st.id for s in self.stamps):
            raise TerrainError(f"There is already a '{st.id}' on this terrain")
        self.stamps.append(st)
        self.refresh_rect(st.bounds())
        return st

    def stamp(self, sid: str) -> Stamp | None:
        return next((s for s in self.stamps if s.id == sid), None)

    def move_stamp(self, sid: str, **settings) -> None:
        """Change a stamp's settings (its rect, its height …): where it was and where it is now are worked out again –
        the ground it left is the user's base again, no mark stays."""
        st = self.stamp(sid)
        if st is None:
            raise TerrainError(f"There is no '{sid}' on this terrain")
        old = st.bounds()
        for k, v in settings.items():
            if not hasattr(st, k):
                raise TerrainError(f"A {st.KIND} has no setting '{k}'")
            setattr(st, k, v)
        self.refresh_rect(old)
        self.refresh_rect(st.bounds())

    def remove_stamp(self, sid: str) -> None:
        st = self.stamp(sid)
        if st is not None:
            self.stamps.remove(st)
            self.refresh_rect(st.bounds())

    # ---- brushes (one dab) -------------------------------------------------------------------------------------------
    def _falloff(self, X, Y, x, y, r, hardness=0.0):
        d = _dist(X - x, Y - y) / r
        return smoothstep(1.0, hardness, d)

    def dab(self, brush: str, x: float, y: float, radius: float, amount: float = 0.1, target: float | None = None,
            hardness: float = 0.0) -> bool:
        """One dab of a shape brush at (x, y). ``amount``: metres at the middle for raise / lower / roughen, a share
        0 … 1 for smooth / flatten / reset. ``target``: flatten's height (default: the height as drawn under the
        middle). Returns False when the dab is outside the area."""
        if brush not in BRUSHES:
            raise TerrainError(f"There is no brush '{brush}'")
        if radius <= 0:
            raise TerrainError("A brush needs a size above 0")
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
            hb = self.h[win].astype(np.float64)
            b += (target - hb) * np.clip(w * amount, 0.0, 1.0)
        elif brush == "smooth":
            k = b.copy()
            k[1:-1, 1:-1] = (b[:-2, 1:-1] + b[2:, 1:-1] + b[1:-1, :-2] + b[1:-1, 2:] + 4 * b[1:-1, 1:-1]) / 8.0
            b += (k - b) * np.clip(w * amount, 0.0, 1.0)
        elif brush == "reset":
            b -= b * np.clip(w * amount, 0.0, 1.0)
        self.base[win] = b
        self._changed(win)
        return True

    def paint_dab(self, slot: int, x: float, y: float, radius: float, amount: float = 1.0, edge_noise: float = 0.35,
                  hardness: float = 0.75) -> bool:
        """Paint a ground slot; the others give way so the shares still add up to 1. ``edge_noise`` breaks the
        brush's round edge (a brush that looks like a stamp is the first thing people see – 0311). Erase = slot 0."""
        if not 0 <= slot < SLOTS:
            raise TerrainError(f"There are {SLOTS} ground slots, numbered 0 to {SLOTS - 1}")
        r = radius * (1 + edge_noise)
        win = self.window(x - r, y - r, x + r, y + r)
        if win is None:
            return False
        X, Y = self.grid(win)
        d = _dist(X - x, Y - y) / radius
        if edge_noise:
            d = d + edge_noise * fbm(X, Y, max(0.6, radius * 0.35), 3, self.seed + 5)
        w = smoothstep(1.0, hardness, d) * amount
        self.paint[:, win[0], win[1]] = _give(self.paint[:, win[0], win[1]].astype(np.float64), slot, w)
        self._changed(win)
        return True

    def channel(self, name: str) -> np.ndarray:
        """A named array (0 … 1 per point) a later task keeps on the terrain – made on first use, saved with it."""
        if name not in self.channels:
            self.channels[name] = np.zeros(self.shape, np.float32)
        return self.channels[name]

    def channel_dab(self, name: str, x: float, y: float, radius: float, value: float = 1.0,
                    erase: bool = False) -> bool:
        win = self.window(x - radius, y - radius, x + radius, y + radius)
        if win is None:
            return False
        X, Y = self.grid(win)
        w = self._falloff(X, Y, x, y, radius)
        a = self.channel(name)[win]
        if erase:
            a *= (1.0 - w).astype(np.float32)
        else:
            np.maximum(a, (w * value).astype(np.float32), out=a)
        self.dirty |= self._tiles_of(win)
        return True

    # ---- whole-terrain work ------------------------------------------------------------------------------------------
    def hills(self, amp: float = 6.0, scale: float = 70.0, seed: int = 3, keep_flat: float = 25.0,
              centre=(0.0, 0.0)) -> None:
        """Gentle hills over the whole area, fading to nothing within ``keep_flat`` metres of ``centre``."""
        win = self._all()
        X, Y = self.grid(win)
        r = _dist(X - centre[0], Y - centre[1])
        self.base += (amp * fbm(X, Y, scale, 5, seed) * smoothstep(keep_flat, keep_flat * 2.5, r)).astype(np.float32)
        self._changed(win)

    def keep(self, X, Y):
        """0 … 1 per point: how much scatter the stamps allow (0628 multiplies its densities by it)."""
        k = np.ones(np.shape(X))
        for st in self.stamps:
            a = st.keep(X, Y)
            if a is not None:
                k = k * a
        return k

    # ---- reading (any points; vectorised) ----------------------------------------------------------------------------
    def _fidx(self, x, y):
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

    def height_fine(self, x, y):
        """Height at any points with the stamps worked out AT those points (0598's 5 cm fine tiles: a bump between
        grid points is exact): the base bilinear, then every stamp."""
        X = np.asarray(x, float)
        Y = np.asarray(y, float)
        H = self._bilinear(self.base, X, Y).astype(np.float64)
        for st in sorted(self.stamps, key=lambda s: s.order):
            H = st.shape(X, Y, H)
        return H

    def normal(self, x, y):
        """Unit up-normal of the bilinear surface at (x, y), shape (…, 3)."""
        e = self.step * 0.5
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        dzdx = (self.height(x + e, y) - self.height(x - e, y)) / (2 * e)
        dzdy = (self.height(x, y + e) - self.height(x, y - e)) / (2 * e)
        n = np.stack([-dzdx, -dzdy, np.ones_like(dzdx)], -1)
        return n / np.sqrt((n * n).sum(-1, keepdims=True))

    def shares_at(self, x, y):
        """The 8 slot shares as drawn at (x, y): shape (…, 8)."""
        return np.stack([self._bilinear(self.shares[k], x, y) for k in range(SLOTS)], -1)

    def kind_at(self, x, y):
        """The ground kind id (of the slot with the largest share) at each point: an array of str."""
        names = np.array([s.kind for s in self.slots])
        return names[np.argmax(self.shares_at(x, y), -1)]

    def grip_at(self, x, y):
        """Grip at each point: the slots' kinds' grip weighted by their shares (a muddy road is between both)."""
        g = np.array([KINDS[s.kind].grip for s in self.slots])
        return self.shares_at(x, y) @ g

    def ray(self, origin, direction, far: float = 5000.0):
        """Where a ray (the mouse's, from the view) first meets the terrain as drawn: (x, y, z) or None. March in
        half-steps over the area, then halve the last step 30 times. Only the terrain: a brush under the machine
        still lands on the ground."""
        o = np.asarray(origin, float)
        d = np.asarray(direction, float)
        d = d / math.sqrt(float(d @ d))
        x0, y0, x1, y1 = self.rect
        # clip the ray to the area's box in x / y (and a generous z)
        t0, t1 = 0.0, far
        for k, (lo, hi) in enumerate(((x0, x1), (y0, y1))):
            if abs(d[k]) < 1e-12:
                if not lo <= o[k] <= hi:
                    return None
                continue
            a, b = (lo - o[k]) / d[k], (hi - o[k]) / d[k]
            t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
        if t1 <= t0:
            return None
        n = int(min(200_000, max(2, (t1 - t0) * math.sqrt(d[0] ** 2 + d[1] ** 2) / (self.step * 0.5) + 2)))
        ts = np.linspace(t0, t1, n)
        P = o[None, :] + ts[:, None] * d[None, :]
        above = P[:, 2] - self.height(P[:, 0], P[:, 1])
        below = np.nonzero(above <= 0)[0]
        if len(below) == 0:
            return None
        k = int(below[0])
        if k == 0:
            return tuple(P[0])
        lo, hi = ts[k - 1], ts[k]
        for _ in range(30):
            m = 0.5 * (lo + hi)
            p = o + m * d
            if p[2] - float(self.height(p[0], p[1])) > 0:
                lo = m
            else:
                hi = m
        p = o + hi * d
        return (float(p[0]), float(p[1]), float(p[2]))

    def circle(self, x: float, y: float, r: float, n: int = 64, lift: float = 0.05):
        """The brush's circle lying on the terrain (n + 1 points, closed) – what the view draws under the mouse."""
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
        """A tile's saved work back into the dense arrays (opening a project): the border points are written by both
        neighbours with the same numbers."""
        win = self.tile_window(tx, ty)
        n = (TILE + 1, TILE + 1)
        self.base[win] = np.asarray(base, np.float32).reshape(n)
        P = np.concatenate([np.asarray(p0, np.float32).reshape(-1, 4), np.asarray(p1, np.float32).reshape(-1, 4)], 1)
        self.paint[:, win[0], win[1]] = P.T.reshape(SLOTS, *n)
        for k, a in (channels or {}).items():
            self.channel(k)[win] = np.asarray(a, np.float32).reshape(n)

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
        ground continues the edge's heights and is slot 0."""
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
        self._refresh(self._all())
        self.dirty = set(self.tile_ids())

    # ---- saving ------------------------------------------------------------------------------------------------------
    def to_data(self) -> tuple[dict, dict]:
        """(settings, arrays): the settings as one plain JSON-ready dict, the user's work as arrays (base, paint,
        channels). Everything else (h, shares, normals, meshes) is made again from these. A preset (0634) stores both;
        a project stores the settings in its property group and the arrays in the tile meshes."""
        meta = {"format": FORMAT, "step": self.step, "tiles": list(self.tiles), "seed": self.seed,
                "slots": [{"kind": s.kind, "look": s.look, "name": s.name} for s in self.slots],
                "stamps": [s.to_data() for s in self.stamps], "channels": sorted(self.channels)}
        arrays = {"base": self.base, "paint": self.paint}
        arrays.update({"c_" + k: a for k, a in self.channels.items()})
        return meta, arrays

    @classmethod
    def from_data(cls, meta: dict, arrays: dict | None = None) -> "Terrain":
        if int(meta.get("format", 0)) > FORMAT:
            raise TerrainError("This terrain was made by a newer version of the app: update the app to open it")
        arrays = arrays or {}
        chans = {k: np.asarray(arrays["c_" + k], np.float32) for k in meta.get("channels", ()) if "c_" + k in arrays}
        t = cls(step=float(meta["step"]), tiles=tuple(meta["tiles"]), seed=int(meta.get("seed", 1)),
                slots=[Slot(**s) for s in meta.get("slots", [])] or default_slots(),
                stamps=[stamp_from_data(s) for s in meta.get("stamps", [])],
                channels=chans,
                base=None if "base" not in arrays else np.asarray(arrays["base"], np.float32),
                paint=None if "paint" not in arrays else np.asarray(arrays["paint"], np.float32))
        return t


# --------------------------------------------------------------------------------------------------------------------
# a stroke: dabs along the mouse's path
# --------------------------------------------------------------------------------------------------------------------

class Stroke:
    """Turns mouse points into dabs every ``spacing`` metres along the path (a quarter of the brush by default). The
    dabs depend only on the points given, not on how fast they came: the same path gives the same terrain."""

    def __init__(self, dab, radius: float, spacing: float | None = None):
        self.dab = dab
        self.spacing = spacing or max(radius * 0.25, 1e-3)
        self.last = None
        self.left = 0.0
        self.count = 0

    def to(self, x: float, y: float, pressure: float = 1.0) -> int:
        """The mouse is at (x, y): place the dabs up to here; returns how many."""
        n = 0
        if self.last is None:
            self.dab(x, y, pressure)
            self.last = (x, y)
            self.count += 1
            return 1
        ax, ay = self.last
        dx, dy = x - ax, y - ay
        L = math.sqrt(dx * dx + dy * dy)
        pos = self.spacing - self.left
        while pos <= L:
            t = pos / L
            self.dab(ax + dx * t, ay + dy * t, pressure)
            n += 1
            pos += self.spacing
        self.left = L - (pos - self.spacing)
        self.last = (x, y)
        self.count += n
        return n


# --------------------------------------------------------------------------------------------------------------------
# the Map view
# --------------------------------------------------------------------------------------------------------------------

def map_picture(t: Terrain, contour: float = 1.0, major: int = 5, shade: float = 0.55) -> np.ndarray:
    """The Map view: one pixel per grid point, RGBA uint8, row 0 = the area's south edge (Blender's image order).
    Colour = the slots' kinds' map colours by their shares, hill shading from the north-west, height lines every
    ``contour`` metres (every ``major``-th darker), the stamps' outlines (the pad) in white."""
    cols = np.array([KINDS[s.kind].colour for s in t.slots], np.float64) / 255.0       # (8, 3)
    rgb = np.einsum("kyx,kc->yxc", t.shares.astype(np.float64), cols)
    n = t.normals(t._all()).astype(np.float64)
    light = np.array([-0.5, 0.5, 0.7])
    light /= np.linalg.norm(light)
    lam = np.clip(n @ light, 0.0, 1.0)
    flat = light[2]
    rgb *= ((1.0 - shade) + shade * np.clip(lam / flat, 0.0, 1.4))[..., None]
    if contour > 0:
        band = np.floor(t.h / contour).astype(np.int64)
        edge = np.zeros(band.shape, bool)
        edge[1:, :] |= band[1:, :] != band[:-1, :]
        edge[:, 1:] |= band[:, 1:] != band[:, :-1]
        is_major = (band % major) == 0
        rgb[edge & ~is_major] *= 0.72
        rgb[edge & is_major] *= 0.45
    for st in t.stamps:
        if isinstance(st, Pad):
            X, Y = t.grid(t._all())
            d = _rect_dist(X, Y, st.rect)
            ring = (d > 0) & (d <= t.step * 1.01)
            rgb[ring] = 1.0
    out = np.empty(rgb.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = 255
    return out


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
