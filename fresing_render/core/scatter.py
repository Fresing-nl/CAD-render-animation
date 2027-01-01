"""Plants and rocks scattered on the terrain (task 0628a; design ``tasks/0628_prep/DESIGN.md``, hand-over note
``tasks/0628/SCATTER-API.md``). Pure Python + NumPy, no Blender.

**Where things stand.** A *layer* ("Trees", "Rocks by the road" …) is one kind of thing scattered by painting: its
density is a channel of the terrain (``s_<layer id>``, 0 … 1 per grid point, painted with ``Terrain.channel_dab`` and
saved with the terrain). Where the user painted, the layer's **kind** decides what may stand there: the ground kinds it
grows on (``Kind.grows`` x the slots' shares as drawn), how steep a slope it takes (``up_min`` = the ground normal's z),
and the stamps' ``keep`` (the pad, later roads / water / footprints clear it). Everything else is chance – but chance
from a **counter-based hash** of the cell, never a running random stream:

* the world is cut into square **cells** of ``Kind.cell`` metres (anchored at the origin, like the terrain's tiles);
  each cell has ONE candidate: its place (jittered inside the cell, so two candidates are ≥ ``(1 - JITTER) · cell``
  apart), a number ``u`` for "does it grow here", its turn, its size and its variant – all from ``hash(seed, kind,
  cell)``. A candidate grows when ``u < density`` at its place.
* So the plants of a piece of ground depend on that piece only: a dab re-places the plants of its tiles and nothing
  else moves (tested), the area may grow, any rect can be worked out on its own and gives the same points as the whole
  (tested), and the same project gives the same plants on any PC (integer hashing + plain IEEE operations in a fixed
  order: no ``np.sum`` / ``dot`` / trig in what decides a plant – CLAUDE.md 8, task 0184).

**Points, not meshes.** ``points(t, layer, rect)`` gives arrays (x, y, z, yaw, scale, variant, up normal); the Blender
side writes them as the vertices of one point object per layer and a Geometry Nodes instancer culls them to the camera
and picks the detailed / light version (``blender/maker_scatter.py``). Points are worked out again from the project
(derived data: never saved). **Dense kinds** (grass) are not points: they are made near the camera by Geometry Nodes
from the tiles' attributes (``Kind.dense``).
"""

from __future__ import annotations

import json
import re
from contextvars import ContextVar
from dataclasses import dataclass, field, asdict

import numpy as np

from . import plant_regions as R
from . import terrain as T

FORMAT = 1
PREFIX = "s_"                    # a layer's channel on the terrain: s_<layer id>
JITTER = 0.8                     # share of a cell a candidate may move from the cell's middle
MAX_LAYERS = 8
_TWO53 = float(2 ** -53)
SIZE_MAX = 20.0                  # a layer's scale at most (x the source's own size)
NAME_MAX = 64
MIX_MAX = 16                     # plants of its own a layer may name
_ID = re.compile(r"[a-z0-9_]{1,22}\Z")    # "s_" + id is a terrain channel name (at most 24)

# splitmix64's constants (Steele, Lea, Flood 2014): a good 64-bit mix in three multiplies
_G = np.uint64(0x9E3779B97F4A7C15)
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)
_S30, _S27, _S31, _S11 = np.uint64(30), np.uint64(27), np.uint64(31), np.uint64(11)


class ScatterError(ValueError):
    """A refusal in words (a wrong layer setting, an unknown kind)."""


@dataclass(frozen=True)
class Kind:
    """What decides where a layer's things stand and how they are drawn. A picker prop takes the kind it is "like"."""
    id: str
    words: str
    group: str                   # "plant" | "rock" – the tab's two lists
    cell: float                  # m: one candidate per cell – at most 1 / cell² per m² at full paint
    size: tuple                  # (min, max) scale of the source's own size
    height: float                # m at scale 1: the culling margin, the shadow ring
    lod: float                   # m from the camera: beyond it the light version – for a thing ``height`` m tall, a
                                 # 35 mm lens and a picture 1,280 points wide; what counts is its size in the picture
    grows: dict                  # ground kind -> share kept (missing = 0)
    up_min: float                # the ground normal's z at least (0.82 ≈ 35°, 0.64 ≈ 50°; 0 = any slope)
    align: float                 # 0 = upright, 1 = along the ground's normal
    sink: float                  # share of its height pushed into the ground (rocks)
    variants: int                # app-made shapes of this kind
    reach: float = 0.0           # m at scale 1: how far it spreads from its point (a crown) – stamps keep it that far off
    far: float = 1e9             # m, as ``lod``: beyond it the far version (1e9 = none)
    dense: bool = False          # made near the camera by Geometry Nodes (grass), never as points
    salt: int = 0                # the kind's own number in the hash (two kinds on one channel never share places)
    lean: float = 0.0            # how far a plant may stand off upright (m per m)
    slim: float = 0.0            # how much slimmer or wider than its shape (share)
    sorts: tuple = ()            # its own shapes sorted by plant (0814's); () = one sort
    sort_of: int = 1             # how many the sort is drawn from (0814's numbers: every tree keeps its sort)


KINDS = {k.id: k for k in (
    Kind("broadleaf", "Broadleaf trees", "plant", 9.0, (0.75, 1.25), 12.0, 100.0,
         {"grass": 1.0, "mud": 0.5, "sand": 0.2}, 0.82, 0.0, 0.0, 12, reach=7.0, far=300.0, salt=11,
         lean=0.045, slim=0.11, sorts=((0, 3, 6, 9), (1, 4, 7, 10), (2, 5, 8, 11)), sort_of=6),
    Kind("conifer", "Conifers", "plant", 10.0, (0.8, 1.2), 14.0, 100.0,
         {"grass": 1.0, "mud": 0.4, "sand": 0.3, "rock": 0.3}, 0.77, 0.0, 0.0, 8, reach=4.0, far=300.0, salt=12,
         lean=0.025, slim=0.12, sorts=((0, 1, 3, 4), (0, 1, 3, 4), (2, 5, 6, 7)), sort_of=6),
    Kind("bush", "Bushes", "plant", 2.9, (0.6, 1.4), 1.4, 45.0,
         {"grass": 1.0, "mud": 0.4, "sand": 0.3, "gravel": 0.1}, 0.71, 0.2, 0.0, 12, reach=1.0, far=110.0, salt=13,
         lean=0.08, slim=0.16, sorts=((0, 3, 6, 9), (1, 4, 7, 10), (2, 5, 8, 11)), sort_of=9),
    Kind("boulder", "Boulders", "rock", 3.5, (0.3, 1.6), 1.0, 30.0,
         {"grass": 0.6, "gravel": 1.0, "sand": 0.8, "rock": 1.0, "mud": 0.6, "snow": 0.5}, 0.0, 0.8, 0.25, 4,
         reach=0.8, salt=14, slim=0.14),
    Kind("stones", "Stones", "rock", 0.9, (0.15, 0.45), 1.0, 20.0,
         {"grass": 0.3, "gravel": 1.0, "sand": 0.6, "rock": 1.0, "mud": 0.4}, 0.0, 1.0, 0.3, 4, reach=0.2, salt=15,
         slim=0.14),
    Kind("grass", "Grass", "plant", 0.16, (0.7, 1.3), 0.3, 1e9,
         {"grass": 1.0, "mud": 0.25, "sand": 0.1, "gravel": 0.05}, 0.5, 0.6, 0.0, 6, dense=True, salt=16),
)}


@dataclass
class Layer:
    """One painted layer. ``source``: an app-made kind ``"kind:<id>"`` or a picker prop ``"lib:<picker key>"`` (its
    collection keeps 0507's ``fr_lib`` stamp – the travel check lists it). ``kind``: whose rules it follows."""
    id: str
    kind: str
    source: str = ""
    density: float = 1.0         # share of the kind's full density where the paint is 1
    size: tuple | None = None    # (min, max) scale; None = the kind's
    seed: int = 1
    name: str = ""
    place: str = ""              # what it stands for (core/plant_regions.PLACES: a wood, a row along a road …)
    mix: dict | None = None      # {plant id: share} the user picked instead of the region's; None = the region's

    def __post_init__(self):
        if isinstance(self.size, list):
            self.size = tuple(self.size)
        check_layer(self)
        if self.size is not None:
            self.size = (float(self.size[0]), float(self.size[1]))
        self.density = float(self.density)
        self.seed = int(self.seed)
        if self.mix is not None:                        # plain numbers: it goes into the project as text
            self.mix = {k: float(v) for k, v in self.mix.items()}
        if not self.source:
            self.source = f"kind:{self.kind}"
        if not self.name:
            self.name = KINDS[self.kind].words

    @property
    def channel(self) -> str:
        return PREFIX + self.id

    @property
    def sizes(self) -> tuple:
        """(min, max) scale: the layer's own or its kind's."""
        return self.size if self.size is not None else KINDS[self.kind].size

    @property
    def reach(self) -> float:
        """m its things spread from their points at the largest scale – stamps keep them that far off."""
        return KINDS[self.kind].reach * self.sizes[1]

    def to_data(self) -> dict:
        d = asdict(self)
        d["size"] = list(self.size) if self.size is not None else None
        for k in ("place", "mix"):                      # written only when set: an older app opens what has none
            if not d[k]:
                del d[k]
        return d


def _num(v) -> bool:
    return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool) and bool(np.isfinite(v))


def check_layer(ly: Layer) -> None:
    """Refuses a wrong setting in words (``ScatterError``); a right layer passes silently."""
    if not (isinstance(ly.id, str) and _ID.match(ly.id)):
        raise ScatterError("A layer's id is small letters, digits and _, at most 22")
    if not isinstance(ly.kind, str) or ly.kind not in KINDS:
        raise ScatterError(f"There is no kind of plant or rock '{ly.kind}'")
    if not (_num(ly.density) and 0.0 <= ly.density <= 1.0):
        raise ScatterError("A layer's density goes from 0 to 1 (a share of the kind's full density)")
    if ly.size is not None:
        try:
            ok = len(ly.size) == 2 and _num(ly.size[0]) and _num(ly.size[1]) and 0 < ly.size[0] <= ly.size[1] <= SIZE_MAX
        except TypeError:
            ok = False
        if not ok:
            raise ScatterError(f"A layer's size is two numbers above 0 and at most {SIZE_MAX:g}, the smaller first")
    if not (isinstance(ly.seed, (int, np.integer)) and not isinstance(ly.seed, bool) and 0 <= ly.seed < 2 ** 31):
        raise ScatterError("A layer's seed is a whole number from 0")
    if not isinstance(ly.source, str) or (ly.source and not (
            (ly.source.startswith("kind:") and ly.source[5:] in KINDS)
            or (ly.source.startswith("lib:") and len(ly.source) > 4))):
        raise ScatterError("A layer's source is 'kind:<a kind>' or 'lib:<a picker prop>'")
    if not isinstance(ly.name, str) or len(ly.name) > NAME_MAX:
        raise ScatterError(f"A layer's name is a text of at most {NAME_MAX} characters")
    if not isinstance(ly.place, str) or (ly.place and ly.place not in R.PLACES):
        raise ScatterError(f"A layer's place is one of {', '.join(R.PLACES)} – or none")
    if ly.mix is not None and not (isinstance(ly.mix, dict) and len(ly.mix) <= MIX_MAX and all(
            isinstance(k, str) and _num(v) and 0.0 <= v <= 1e6 for k, v in ly.mix.items())):
        raise ScatterError(f"A layer's own plants are at most {MIX_MAX} names, each with its share from 0")


# ---------------------------------------------------------------------------------------------- the hash


def _mix(z):
    z = (z ^ (z >> _S30)) * _M1
    z = (z ^ (z >> _S27)) * _M2
    return z ^ (z >> _S31)


def _u(h, k: int):
    """The k-th uniform number 0 … 1 of each hash (53 bits): [0, 1)."""
    with np.errstate(over="ignore"):
        return (_mix(h + np.uint64(k) * _G) >> _S11).astype(np.float64) * _TWO53


def cell_hash(i, j, seed: int, salt: int):
    """One 64-bit number per cell (i, j) – from the integers alone (two's complement), so any PC gives the same."""
    try:
        i = np.ascontiguousarray(i, np.int64).view(np.uint64)
        j = np.ascontiguousarray(j, np.int64).view(np.uint64)
    except (OverflowError, TypeError, ValueError):
        raise ScatterError("A cell's number is a whole number within 64 bits") from None
    with np.errstate(over="ignore"):
        s = _mix(np.uint64(((int(seed) << 8) + int(salt)) & 0xFFFFFFFFFFFFFFFF) * _G)
        return _mix(_mix(i * _G + s) ^ (j + _G))


# ---------------------------------------------------------------------------------------------- candidates


CANDIDATES_MAX = 50_000_000


def _rect(rect, finite: bool) -> tuple:
    """(x0, y0, x1, y1) as floats – refused in words when not four numbers (or not finite, with ``finite``)."""
    try:
        r = tuple(float(v) for v in rect)
    except (TypeError, ValueError):
        raise ScatterError("A rectangle is four numbers: x0, y0, x1, y1") from None
    if len(r) != 4 or any(v != v for v in r) or (finite and not all(np.isfinite(r))):
        raise ScatterError("A rectangle is four numbers: x0, y0, x1, y1")
    return r


NUMBERS = {"u": 3, "yaw": 4, "size": 5, "var": 6, "slim": 7, "flip": 8, "lx": 9, "ly": 10, "age": 11, "stray": 12,
           "px": 13, "py": 14}            # a candidate's own numbers -> which of its hash (never change one: places move)


def candidates(kind: Kind, seed: int, rect) -> dict:
    """The candidates whose place lies in ``rect`` = (x0, y0, x1, y1), half-open: [x0, x1) x [y0, y1). Each: x, y, its
    cell (i, j) and its own numbers 0 … 1 (``NUMBERS``: u = grows?, yaw, size, variant …)."""
    c = float(kind.cell)
    x0, y0, x1, y1 = _rect(rect, finite=True)
    if x1 <= x0 or y1 <= y0:
        return {k: np.zeros(0) for k in ("x", "y", *NUMBERS)} | {k: np.zeros(0, np.int64) for k in ("i", "j")}
    if (x1 - x0) / c * (y1 - y0) / c > CANDIDATES_MAX:
        raise ScatterError("That rectangle is too large to work out at once: ask for it tile by tile")
    i0, i1 = int(np.floor(x0 / c)), int(np.floor(x1 / c))
    j0, j1 = int(np.floor(y0 / c)), int(np.floor(y1 / c))
    I, J = np.meshgrid(np.arange(i0, i1 + 1, dtype=np.int64), np.arange(j0, j1 + 1, dtype=np.int64))
    I, J = I.ravel(), J.ravel()
    with np.errstate(over="ignore"):
        h = cell_hash(I, J, seed, kind.salt)
        jx, jy = _u(h, 1), _u(h, 2)
        x = (I + 0.5 + (jx - 0.5) * JITTER) * c
        y = (J + 0.5 + (jy - 0.5) * JITTER) * c
        inside = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
        h = h[inside]
        return {"x": x[inside], "y": y[inside], "i": I[inside], "j": J[inside],
                **{name: _u(h, k) for name, k in NUMBERS.items()}}


def shape_no(i, j, n):
    """Which of ``n`` shapes (4 or more) the plant of cell (i, j) takes: a tile of 2 x 2, from 6 on 3 x 2, from 9 on
    3 x 3 cells with every shape once. So no plant shares its shape with one in the eight cells round it, nor with one a
    knight's move away (a row aslant): the same shape comes back two cells further at the earliest."""
    i, j, n = np.asarray(i, np.int64), np.asarray(j, np.int64), np.asarray(n, np.int64)
    a, b = np.where(n >= 6, 3, 2), np.where(n >= 9, 3, 2)
    return (i % a + a * (j % b)) % n


PATCH_CELLS = 4.5                # how many cells wide a patch of one sort is


def _patch_number(kind: Kind, seed: int, c: dict, share: float):
    """The number 0 … 1 that picks each candidate's sort: its own, or (``share`` of them) the one of the patch it stands
    in – every sort keeps its share, but one rules here and another there. The patches' edges fray."""
    if share <= 0.0:
        return c["var"]
    size = kind.cell * PATCH_CELLS
    pi = np.floor((c["x"] + (c["px"] - 0.5) * 0.7 * size) / size).astype(np.int64)
    pj = np.floor((c["y"] + (c["py"] - 0.5) * 0.7 * size) / size).astype(np.int64)
    return np.where(c["stray"] < share, _u(cell_hash(pi, pj, seed, kind.salt + 100), 1), c["var"])


def choose(mix: R.Mix, u, tall=None):
    """Which plant of the mix each candidate is (its number in ``mix.plants``), from its number ``u``. ``tall``: the
    height asked for there (m; 0 = nobody knows) – plants that do not get that tall, or never are that small, step back."""
    n = len(mix.plants)
    w = []
    for p, s in zip(mix.plants, mix.shares):
        fit = np.full(np.shape(u), float(s))
        if tall is not None:
            lo, hi = p.tall
            fit = np.where((tall <= 0) | ((tall >= 0.6 * lo) & (tall <= 1.3 * hi)), fit, fit * 1e-3)
        w.append(fit)
    total = w[0]
    for k in range(1, n):
        total = total + w[k]
    out, run = np.zeros(np.shape(u), np.int32), w[0]
    for k in range(1, n):
        out = np.where(u * total >= run, k, out)
        run = run + w[k]
    return out


def grows_on(t: T.Terrain, kind: Kind, x, y, also: dict | None = None):
    """0 … 1 per point: the share of the kind the ground allows – the slots' shares as drawn x the kind's table, added
    slot by slot in order (never ``np.sum``: the same bits on any PC). ``also``: a plant's own ground, where it takes
    more than its kind (a palm on sand)."""
    sh = t.shares_at(x, y)                                      # (…, 8)
    out = np.zeros(np.shape(x))
    for k, slot in enumerate(t.slots):
        w = max(kind.grows.get(slot.kind, 0.0), (also or {}).get(slot.kind, 0.0))
        if w:
            out = out + sh[..., k] * w
    return np.minimum(out, 1.0)


def up_z(t: T.Terrain, x, y):
    """The z of the ground's up normal at (x, y) – as ``Terrain.normal`` (half a step on each side, from the inside at
    the area's edge) but element by element, no sum: the same bits on any PC (what decides a plant)."""
    e = t.step * 0.5
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    x0, y0, x1, y1 = t.rect
    xp, xm = np.minimum(x + e, x1), np.maximum(x - e, x0)
    yp, ym = np.minimum(y + e, y1), np.maximum(y - e, y0)
    gx = (t.height(xp, y) - t.height(xm, y)) / np.maximum(xp - xm, 1e-9)
    gy = (t.height(x, yp) - t.height(x, ym)) / np.maximum(yp - ym, 1e-9)
    return 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)


def _normal(t: T.Terrain, x, y):
    """(nx, ny, nz) of the ground, element by element (see ``up_z``)."""
    e = t.step * 0.5
    x0, y0, x1, y1 = t.rect
    xp, xm = np.minimum(x + e, x1), np.maximum(x - e, x0)
    yp, ym = np.minimum(y + e, y1), np.maximum(y - e, y0)
    gx = (t.height(xp, y) - t.height(xm, y)) / np.maximum(xp - xm, 1e-9)
    gy = (t.height(x, yp) - t.height(x, ym)) / np.maximum(yp - ym, 1e-9)
    nz = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
    return -gx * nz, -gy * nz, nz


def _largest(layer: Layer, plant=None) -> float:
    """The largest scale the layer draws a thing at when nobody says how tall."""
    if plant is None:
        return layer.sizes[1]
    return plant.tall[1] / plant.height * (layer.size[1] if layer.size is not None else 1.0)


def _reach_of(layer: Layer, plant) -> float:
    """m a region's plant spreads in this layer at its largest."""
    return plant.spread * _largest(layer, plant)


def reach_of(layer: Layer, mix: R.Mix | None = None, heights: bool = False) -> float:
    """m the layer's things spread from their points at most – with a region's plants, with heights from outside."""
    most = [layer.reach] if mix is None else [_reach_of(layer, p) for p in mix.plants]
    if heights:
        base = [KINDS[layer.kind].reach] if mix is None else [p.spread for p in mix.plants]
        most += [r * TALL_MOST for r in base]
    return max(most)


def _asked(heights, x, y):
    """The heights somebody gives for these points, m (0 = not known). A function that fails or answers something else
    than a height per point counts as "nobody knows" (a line in the console): the plants never go because of a map."""
    try:
        a = np.asarray(heights(x, y), float)
        a = a if a.ndim == 0 or a.shape == x.shape else None
    except Exception as e:                              # noqa: BLE001 – whatever a map's reader raises
        a = None
        print(f"Fresing Render: the tree heights could not be read ({e}); the region's own are used")
    if a is None:
        return np.zeros(x.shape)
    with np.errstate(invalid="ignore"):
        return np.where(np.isfinite(a) & (a > 0), a, 0.0) * np.ones(x.shape)


def _grown(t, layer: Layer, x, y, plant, asked):
    """``density_at`` – and where a height is asked for that makes the thing larger than usual, further off the stamps
    (in steps of half its largest size)."""
    if asked is None:
        return density_at(t, layer, x, y, plant)
    own = KINDS[layer.kind].height if plant is None else plant.height
    by = np.minimum(np.maximum(asked / own, TALL_LEAST), TALL_MOST) / _largest(layer, plant)
    by = np.where(asked > 0, np.maximum(np.ceil(by * 2.0) / 2.0, 1.0), 1.0)
    d = np.zeros(x.shape)
    for f in sorted(set(by.tolist())):
        s = by == f
        d[s] = density_at(t, layer, x[s], y[s], plant, f)
    return d


def density_at(t: T.Terrain, layer: Layer, x, y, plant=None, larger: float = 1.0):
    """The chance a candidate at (x, y) grows: paint x ground x slope x stamps x the layer's density. ``plant``: a
    region's plant (its own ground, slope and reach). ``larger``: how many times its usual largest size it stands there."""
    kind = KINDS[layer.kind]
    ch = t.channels.get(layer.channel)
    if ch is None:
        return np.zeros(np.shape(x))
    x, y = np.asarray(x, float), np.asarray(y, float)
    out = np.zeros(np.shape(x))
    larger = np.asarray(larger, float)
    on = t._bilinear(ch, x, y).astype(np.float64)
    some = on > 0                                       # only where something is painted: the rest is asked nothing more
    if not np.any(some):
        return out
    if np.ndim(x):
        x, y, on = x[some], y[some], on[some]
        larger = larger[some] if larger.ndim else larger
    d = on * grows_on(t, kind, x, y, plant.ground if plant is not None else None)
    up_min = min(kind.up_min, plant.steep) if plant is not None and plant.steep else kind.up_min
    if up_min > 0:
        d = d * (up_z(t, x, y) >= up_min)
    d = d * t.keep(x, y, (layer.reach if plant is None else _reach_of(layer, plant)) * larger,
                   plant.wades if plant is not None else 0.0)
    d = np.clip(d * float(layer.density), 0.0, 1.0)
    if not np.ndim(out):
        return d
    out[some] = d
    return out


EMPTY = {k: np.zeros(0) for k in ("x", "y", "z", "yaw", "scale", "nx", "ny", "nz", "wide", "age", "tall")} \
    | {"var": np.zeros(0, np.int32)}
WIND_FROM = 0.6                        # radians: the way every wind-bent tree leans (the shapes lean to +x)
TALL_LEAST, TALL_MOST = 0.15, 4.0      # a height given from outside: a plant is made at most this small / large (x its own)


def points(t: T.Terrain, layer: Layer, rect=None, mix: R.Mix | None = None, heights=None) -> dict:
    """The layer's things in ``rect`` (half-open; None = the terrain's whole area): x, y, z (on the ground, sunk by the
    kind's ``sink``), yaw (radians), scale, variant, the up direction (nx, ny, nz – upright mixed with the ground's
    normal by the kind's ``align``, a little lean of its own), wide (its width x the scale; negative = mirrored), age
    (0 young … 1 old) and tall (its height / the kind's ``height``: how large it is in the picture).

    ``mix``: a region's plants (``core/plant_regions.mix``; the variant is a number of ``mix.shapes``) instead of the
    kind's own shapes. ``heights(x, y)`` → the height in m to grow at each point, NaN or 0 = not known there (a canopy
    height map; without it the region's own heights)."""
    kind = KINDS[layer.kind]
    if kind.dense:
        return dict(EMPTY)
    ax0, ay0, ax1, ay1 = t.rect
    rect = (ax0, ay0, ax1, ay1) if rect is None else _rect(rect, finite=False)
    x0, y0, x1, y1 = max(rect[0], ax0), max(rect[1], ay0), min(rect[2], ax1), min(rect[3], ay1)
    if x1 <= x0 or y1 <= y0:
        return dict(EMPTY)
    c = candidates(kind, layer.seed, (x0, y0, x1, y1))
    if not len(c["x"]):
        return dict(EMPTY)
    asked = _asked(heights, c["x"], c["y"]) if heights is not None else None
    # Even on ideal ground the painted density is an upper bound. Reject
    # these cells before asking every nearby stamp about each species.
    channel = t.channels.get(layer.channel)
    if channel is None:
        return dict(EMPTY)
    possible = c["u"] < t._bilinear(channel, c["x"], c["y"]) * float(layer.density)
    if not possible.any():
        return dict(EMPTY)
    c = {k: v[possible] for k, v in c.items()}
    if asked is not None:
        asked = asked[possible]
    if mix is None:
        d = _grown(t, layer, c["x"], c["y"], None, asked)
        which = None
    else:
        which = choose(mix, _patch_number(kind, layer.seed, c, mix.patch), asked)
        d = np.zeros(len(which))
        for k, p in enumerate(mix.plants):
            s = which == k
            if s.any():
                d[s] = _grown(t, layer, c["x"][s], c["y"][s], p, None if asked is None else asked[s])
    keep = c["u"] < d
    c = {k: v[keep] for k, v in c.items()}
    asked = asked[keep] if asked is not None else None
    x, y = c["x"], c["y"]
    lo, hi = layer.sizes if mix is None else layer.size or (1.0, 1.0)
    scale = lo + c["size"] * (hi - lo)
    own = np.full(len(x), kind.height)                           # each thing's height at scale 1
    if mix is None:
        sorts = kind.sorts or (tuple(range(kind.variants)),)
        n = len(sorts[0])
        sort = np.minimum((c["var"] * kind.sort_of).astype(np.int64), kind.sort_of - 1) % len(sorts)
        var = np.asarray(sorts, np.int32)[sort, shape_no(c["i"], c["j"], n)]
    else:
        which = which[keep]
        shapes = np.array([p.shapes for p in mix.plants])[which]
        var = (np.array(mix.firsts)[which] + shape_no(c["i"], c["j"], shapes)).astype(np.int32)
        own = np.array([p.height for p in mix.plants], float)[which]
        t0 = np.array([p.tall[0] for p in mix.plants], float)[which]
        t1 = np.array([p.tall[1] for p in mix.plants], float)[which]
        scale = scale * (t0 + c["size"] * (t1 - t0)) / own
    if asked is not None:
        scale = np.where(asked > 0, np.minimum(np.maximum(asked / own, TALL_LEAST), TALL_MOST), scale)
    prop = layer.source.startswith("lib:")                       # a picker prop stands as it was made
    age = 0.7 * c["size"] + 0.3 * c["age"]
    if prop:
        wide, lx, ly = np.ones(len(x)), 0.0, 0.0
    else:                                                        # the young are slimmer; half of them mirrored
        wide = (1.0 + kind.slim * (1.6 * (c["slim"] - 0.5) + 0.8 * (age - 0.5))) * np.where(c["flip"] < 0.5, -1.0, 1.0)
        lx, ly = (2.0 * c["lx"] - 1.0) * kind.lean, (2.0 * c["ly"] - 1.0) * kind.lean
    yaw = c["yaw"] * (2.0 * np.pi)
    if mix is not None and any(p.windy for p in mix.plants):     # bent by the sea wind: all of them the same way
        bent = np.array([p.windy for p in mix.plants])[which]
        yaw = np.where(bent, WIND_FROM + (c["yaw"] - 0.5) * 0.9 + np.where(wide < 0, np.pi, 0.0), yaw)
    gx, gy, gz = _normal(t, x, y)
    ux, uy, uz = gx * kind.align + lx, gy * kind.align + ly, 1.0 - (1.0 - gz) * kind.align
    ln = np.sqrt(ux * ux + uy * uy + uz * uz)
    z = t.height(x, y).astype(np.float64) - kind.sink * kind.height * scale
    return {"x": x, "y": y, "z": z, "yaw": yaw, "scale": scale, "var": var,
            "nx": ux / ln, "ny": uy / ln, "nz": uz / ln, "wide": wide, "age": age, "tall": own * scale / kind.height}


def tile_rect(t: T.Terrain, tx: int, ty: int) -> tuple:
    s = T.TILE * t.step
    return (tx * s, ty * s, (tx + 1) * s, (ty + 1) * s)


def join(parts) -> dict:
    parts = [p for p in parts if len(p["x"])]
    if not parts:
        return dict(EMPTY)
    return {k: np.concatenate([p[k] for p in parts]) for k in EMPTY}


# ---------------------------------------------------------------------------------------------- the live scatter

_KEYS = ("x", "y", "z", "yaw", "scale", "var", "nx", "ny", "nz", "wide", "age", "tall")
STAMP_MARGIN = 2.0               # m past a stamp's bounds + the layers' reach whose plants a stamp change may move


def _same(a: dict, b: dict) -> bool:
    return len(a["x"]) == len(b["x"]) and all(np.array_equal(a[k], b[k]) for k in _KEYS)


# Only the maker called by place_fit postpones its first scatter. Other
# threads, standalone maps and edits to existing layers keep working as usual.
_fitting = ContextVar("fitting_place", default=False)


def for_fit(make, ready):
    """Make the layers now, but grow their points after crossings, paths and land."""
    token = _fitting.set(True)
    try:
        pl = make()
    finally:
        _fitting.reset(token)
    sc = Scatter.from_data(pl.scatter.to_data())
    if pl.scatter.deferred:
        # The maker has no points yet. Show the final counts in its result.
        pl.scatter = sc
        sc._counts = pl.counts
    return pl, pl.terrain, ready(pl, sc)


@dataclass
class Scatter:
    """The layers of one terrain and their points per tile. ``update(t, tiles)`` works out the given tiles again (the
    terrain's dirty tiles after a dab) – and, by itself, the tiles near a stamp that came, went or changed since the
    last update (a stamp keeps plants off ``reach`` m round it, past the tiles the terrain marks dirty).
    ``layer_points`` gives a layer's points in tile order (the same order every time: the Blender side writes them as
    they come)."""
    layers: list = field(default_factory=list)
    tiles: dict = field(default_factory=dict)          # layer id -> {(tx, ty): points}
    version: int = 0
    stamps_seen: dict = field(default_factory=dict)    # a stamp's saved settings (JSON) -> its bounds, at the last update
    pending: set = field(default_factory=set)          # tiles near a changed stamp not yet worked out for every layer
    region: str = ""                                   # core/plant_regions.REGIONS; "" = none picked: as 0814 made them
    heights: object = None                             # ``points``' heights – set by who has a height map; never saved

    deferred = False
    _counts = None

    def layer(self, lid: str) -> Layer | None:
        return next((ly for ly in self.layers if ly.id == lid), None)

    def mix_of(self, ly: Layer) -> R.Mix | None:
        """The region's plants this layer shows – None: the kind's own (no region, rocks, a picker prop). Plants or a
        region a newer app knows and this one does not are left out."""
        if KINDS[ly.kind].group != "plant" or ly.source.startswith("lib:"):
            return None
        own = self._own(ly)
        region = self.region if self.region in R.REGIONS else ""
        return R.mix(region, ly.place, ly.kind, own) if own or region else None

    @staticmethod
    def _own(ly: Layer) -> dict:
        """The plants the user picked for the layer, those this app knows."""
        known = R.plant_sets.plants()
        return {k: v for k, v in (ly.mix or {}).items() if v > 0 and k in known and known[k].kind == ly.kind}

    def bare(self, ly: Layer) -> bool:
        """Nothing of this layer grows in the region (ice) – unless the user picked plants for it."""
        return self.region == "ice" and KINDS[ly.kind].group == "plant" and not ly.source.startswith("lib:") \
            and not self._own(ly)

    def set_region(self, t: T.Terrain, region: str) -> set:
        """Another region: every painted layer keeps its places, its plants become the region's. Returns the layers whose
        points changed."""
        if region and region not in R.REGIONS:
            raise ScatterError(f"There is no region '{region}'")
        if region == self.region:
            return set()
        self.region = region
        self.version += 1
        return self.update(t, None)

    def add(self, t: T.Terrain, ly: Layer) -> Layer:
        """Add a layer (its channel is made on the terrain, unpainted: no plants yet)."""
        if not isinstance(ly, Layer):
            raise ScatterError("Only a layer of plants or rocks can be added")
        if len(self.layers) >= MAX_LAYERS:
            raise ScatterError(f"A terrain holds at most {MAX_LAYERS} layers of plants and rocks")
        if self.layer(ly.id) is not None:
            raise ScatterError(f"There is already a layer '{ly.id}'")
        check_layer(ly)
        self.layers.append(ly)
        t.channel(ly.channel)
        self.tiles[ly.id] = {}
        self.update(t, None, only=ly.id)
        return ly

    def remove(self, t: T.Terrain, lid: str) -> bool:
        """Take a layer off – with its channel (its painting) and its points. False when there is no such layer."""
        ly = self.layer(lid)
        if ly is None:
            return False
        self.layers.remove(ly)
        self.tiles.pop(lid, None)
        t.drop_channel(ly.channel)
        self.version += 1
        return True

    def change(self, t: T.Terrain, lid: str, **settings) -> bool:
        """Change a layer's settings (kind, source, density, size, seed, name, place, mix; never its id). A wrong value is refused
        in words and changes nothing. Returns True when its points changed (they are all worked out again)."""
        ly = self.layer(lid)
        if ly is None:
            raise ScatterError(f"There is no layer '{lid}'")
        if "id" in settings:
            raise ScatterError("A layer's id never changes")
        unknown = set(settings) - {"kind", "source", "density", "size", "seed", "name", "place", "mix"}
        if unknown:
            raise ScatterError(f"A layer has no setting '{sorted(unknown)[0]}'")
        d = ly.to_data()
        d.update(settings)
        if "kind" in settings and "source" not in settings and ly.source == f"kind:{ly.kind}":
            d["source"] = ""                            # an app-made shape follows its kind
        new = Layer(**d)
        self.layers[self.layers.index(ly)] = new
        old = self.tiles.get(lid, {})
        self.tiles[lid] = {}
        self.update(t, None, only=lid)
        now = self.tiles[lid]
        moved = old.keys() != now.keys() or any(not _same(old[k], now[k]) for k in now)
        if not moved:
            self.version += 1 if new != ly else 0
        return moved

    def new_id(self) -> str:
        n = 1
        while self.layer(f"l{n}") is not None:
            n += 1
        return f"l{n}"

    def _stamp_tiles(self, t: T.Terrain) -> set:
        """Tiles near a stamp that came, went or changed since the last update (and remember the stamps now)."""
        now = {}
        for st in t.stamps:
            try:
                key = json.dumps(st.to_data(), sort_keys=True, default=str)
                now[key] = tuple(float(v) for v in st.bounds())
            except Exception:                           # a stamp that cannot say: its neighbourhood is unknown
                now[repr(id(st))] = None
        old = self.stamps_seen
        diff = set(now) ^ set(old)
        self.stamps_seen = now
        if not diff:
            return set()
        bounds = [now.get(k) or old.get(k) for k in diff]
        if any(bd is None for bd in bounds):
            return set(t.tile_ids())
        reach = max((reach_of(ly, self.mix_of(ly), self.heights is not None) for ly in self.layers), default=0.0) + STAMP_MARGIN
        size = T.TILE * t.step
        tx0, ty0, tx1, ty1 = t.tiles
        out = set()
        for bx0, by0, bx1, by1 in bounds:
            for tx in range(max(tx0, int(np.floor((bx0 - reach) / size))), min(tx1, int(np.floor((bx1 + reach) / size)) + 1)):
                for ty in range(max(ty0, int(np.floor((by0 - reach) / size))),
                                min(ty1, int(np.floor((by1 + reach) / size)) + 1)):
                    out.add((tx, ty))
        return out

    def update(self, t: T.Terrain, tiles=None, only: str | None = None) -> set:
        """Work the plants of ``tiles`` out again (None: every tile) – plus the tiles near a changed stamp. Returns the
        layer ids whose points changed."""
        if _fitting.get() and tiles is None and only is None and not self.stamps_seen and not any(self.tiles.values()):
            self.deferred = True
            return set()
        self.deferred = False
        given = None if tiles is None else self._tile_list(tiles)
        self.pending |= self._stamp_tiles(t)
        if given is None:
            ids = list(t.tile_ids())
        else:
            ids = sorted(set(given) | self.pending, key=lambda k: (k[1], k[0]))
        if only is None:
            self.pending = set()                        # every layer has now seen the stamps' changes
        changed = set()
        for ly in self.layers:
            if only is not None and ly.id != only:
                continue
            if KINDS[ly.kind].dense:
                continue
            per = self.tiles.setdefault(ly.id, {})
            mix, bare = self.mix_of(ly), self.bare(ly)
            channel = t.channels.get(ly.channel)
            for tid in ids:
                empty = bare or channel is None or not channel[t.tile_window(*tid)].any()
                p = dict(EMPTY) if empty else points(t, ly, tile_rect(t, *tid), mix, self.heights)
                old = per.get(tid)
                if old is None and not len(p["x"]):
                    continue
                if old is not None and _same(old, p):
                    continue
                if len(p["x"]):
                    per[tid] = p
                else:
                    per.pop(tid, None)
                changed.add(ly.id)
        if changed:
            self.version += 1
        if self._counts is not None:
            self._counts["trees"] = sum(self.count(k) for k in ("woods", "conifers", "trees"))
            self._counts["bushes"] = self.count("scrub")
            self._counts = None
        return changed

    @staticmethod
    def _tile_list(tiles) -> list:
        out = []
        try:
            for k in tiles:
                tx, ty = k
                if not all(isinstance(v, (int, np.integer)) and not isinstance(v, bool) for v in (tx, ty)):
                    raise TypeError
                out.append((int(tx), int(ty)))
        except (TypeError, ValueError):
            raise ScatterError("Tiles are given as (tx, ty) pairs of whole numbers") from None
        return out

    def layer_points(self, lid: str) -> dict:
        per = self.tiles.get(lid, {})
        return join(per[k] for k in sorted(per))

    def count(self, lid: str) -> int:
        return sum(len(p["x"]) for p in self.tiles.get(lid, {}).values())

    def to_data(self) -> dict:
        """The layers as one plain JSON-ready dict (what a project stores; the points are worked out again)."""
        d = {"format": FORMAT, "layers": [ly.to_data() for ly in self.layers]}
        if self.region:
            d["region"] = self.region
        return d

    @classmethod
    def from_data(cls, d) -> "Scatter":
        """Layers back from ``to_data`` (no points yet: call ``update``). A newer format or damaged data is refused in
        words (``ScatterError``)."""
        if not isinstance(d, dict):
            raise ScatterError("The saved plants are damaged")
        fmt = d.get("format", 1)
        if not isinstance(fmt, int) or isinstance(fmt, bool):
            raise ScatterError("The saved plants are damaged")
        if fmt > FORMAT:
            raise ScatterError("These plants were made by a newer version of the app: update the app to open them")
        layers = d.get("layers", [])
        if not isinstance(layers, list) or len(layers) > MAX_LAYERS:
            raise ScatterError("The saved plants are damaged")
        region = d.get("region", "")
        if not isinstance(region, str) or len(region) > NAME_MAX:
            raise ScatterError("The saved plants are damaged")
        out = cls(region=region)
        for ld in layers:
            if not isinstance(ld, dict):
                raise ScatterError("The saved plants are damaged")
            try:
                if isinstance(ld.get("place"), str) and ld["place"] not in R.PLACES:
                    ld = {**ld, "place": ""}            # a kind of place only a newer app knows
                ly = Layer(**ld)
            except TypeError as e:
                raise ScatterError("The saved plants are damaged") from e
            if out.layer(ly.id) is not None:
                raise ScatterError("The saved plants are damaged")
            out.layers.append(ly)
        return out
