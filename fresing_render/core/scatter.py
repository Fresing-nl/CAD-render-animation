"""Plants and rocks scattered on the terrain (prep 0628 – PROTOTYPE on ``prep/0628-scatter``, never merged; the real
task takes it from here, see ``tasks/0628_prep/DESIGN.md``). Pure Python + NumPy, no Blender.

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

from dataclasses import dataclass, field, asdict

import numpy as np

from . import terrain as T

FORMAT = 1
PREFIX = "s_"                    # a layer's channel on the terrain: s_<layer id>
JITTER = 0.8                     # share of a cell a candidate may move from the cell's middle
MAX_LAYERS = 8
_TWO53 = float(2 ** -53)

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
    lod: float                   # m from the camera: beyond it the light version
    grows: dict                  # ground kind -> share kept (missing = 0)
    up_min: float                # the ground normal's z at least (0.82 ≈ 35°, 0.64 ≈ 50°; 0 = any slope)
    align: float                 # 0 = upright, 1 = along the ground's normal
    sink: float                  # share of its height pushed into the ground (rocks)
    variants: int                # app-made shapes of this kind
    reach: float = 0.0           # m at scale 1: how far it spreads from its point (a crown) – stamps keep it that far off
    dense: bool = False          # made near the camera by Geometry Nodes (grass), never as points
    salt: int = 0                # the kind's own number in the hash (two kinds on one channel never share places)


KINDS = {k.id: k for k in (
    Kind("broadleaf", "Broadleaf trees", "plant", 9.0, (0.75, 1.25), 12.0, 70.0,
         {"grass": 1.0, "mud": 0.5, "sand": 0.2}, 0.82, 0.0, 0.0, 3, reach=4.0, salt=11),
    Kind("conifer", "Conifers", "plant", 10.0, (0.8, 1.2), 14.0, 70.0,
         {"grass": 1.0, "mud": 0.4, "sand": 0.3, "rock": 0.3}, 0.77, 0.0, 0.0, 3, reach=2.5, salt=12),
    Kind("bush", "Bushes", "plant", 2.9, (0.6, 1.4), 1.4, 35.0,
         {"grass": 1.0, "mud": 0.4, "sand": 0.3, "gravel": 0.1}, 0.71, 0.2, 0.0, 3, reach=1.0, salt=13),
    Kind("boulder", "Boulders", "rock", 3.5, (0.3, 1.6), 1.0, 30.0,
         {"grass": 0.6, "gravel": 1.0, "sand": 0.8, "rock": 1.0, "mud": 0.6, "snow": 0.5}, 0.0, 0.8, 0.25, 3,
         reach=0.8, salt=14),
    Kind("stones", "Stones", "rock", 0.9, (0.15, 0.45), 1.0, 20.0,
         {"grass": 0.3, "gravel": 1.0, "sand": 0.6, "rock": 1.0, "mud": 0.4}, 0.0, 1.0, 0.3, 3, reach=0.2, salt=15),
    Kind("grass", "Grass", "plant", 0.16, (0.7, 1.3), 0.3, 1e9,
         {"grass": 1.0, "mud": 0.25, "sand": 0.1, "gravel": 0.05}, 0.5, 0.6, 0.0, 3, dense=True, salt=16),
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

    def __post_init__(self):
        check_layer(self)
        if not self.source:
            self.source = f"kind:{self.kind}"
        if not self.name:
            self.name = KINDS[self.kind].words

    @property
    def channel(self) -> str:
        return PREFIX + self.id

    def to_data(self) -> dict:
        d = asdict(self)
        d["size"] = list(self.size) if self.size is not None else None
        return d


def check_layer(ly: Layer) -> None:
    if not (isinstance(ly.id, str) and ly.id and len(ly.id) <= 22 and ly.id.replace("_", "a").isalnum()
            and ly.id == ly.id.lower()):
        raise ScatterError("A layer's id is small letters and digits, at most 22")
    if ly.kind not in KINDS:
        raise ScatterError(f"There is no kind of plant or rock '{ly.kind}'")
    if not (isinstance(ly.density, (int, float)) and 0.0 <= ly.density <= 1.0):
        raise ScatterError("A layer's density goes from 0 to 1 (a share of the kind's full density)")
    if ly.size is not None and not (len(ly.size) == 2 and 0 < ly.size[0] <= ly.size[1]):
        raise ScatterError("A layer's size is two numbers above 0, the smaller first")
    if not (isinstance(ly.seed, (int, np.integer)) and 0 <= ly.seed < 2 ** 31):
        raise ScatterError("A layer's seed is a whole number from 0")


# ---------------------------------------------------------------------------------------------- the hash


def _mix(z):
    z = (z ^ (z >> _S30)) * _M1
    z = (z ^ (z >> _S27)) * _M2
    return z ^ (z >> _S31)


def _u(h, k: int):
    """The k-th uniform number 0 … 1 of each hash (53 bits)."""
    return (_mix(h + np.uint64(k) * _G) >> _S11).astype(np.float64) * _TWO53


def cell_hash(i, j, seed: int, salt: int):
    """One 64-bit number per cell (i, j) – from the integers alone (two's complement), so any PC gives the same."""
    i = np.ascontiguousarray(i, np.int64).view(np.uint64)
    j = np.ascontiguousarray(j, np.int64).view(np.uint64)
    s = _mix(np.uint64((int(seed) << 8) + int(salt)) * _G)
    with np.errstate(over="ignore"):
        return _mix(_mix(i * _G + s) ^ (j + _G))


# ---------------------------------------------------------------------------------------------- candidates


def candidates(kind: Kind, seed: int, rect) -> dict:
    """The candidates whose place lies in ``rect`` = (x0, y0, x1, y1), half-open: [x0, x1) x [y0, y1). Each: x, y and
    the numbers u (grows?), yaw, size and variant."""
    c = float(kind.cell)
    x0, y0, x1, y1 = (float(v) for v in rect)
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
        return {"x": x[inside], "y": y[inside], "u": _u(h, 3), "yaw": _u(h, 4), "size": _u(h, 5), "var": _u(h, 6)}


def grows_on(t: T.Terrain, kind: Kind, x, y):
    """0 … 1 per point: the share of the kind the ground allows – the slots' shares as drawn x the kind's table, added
    slot by slot in order (never ``np.sum``: the same bits on any PC)."""
    sh = t.shares_at(x, y)                                      # (…, 8)
    out = np.zeros(np.shape(x))
    for k, slot in enumerate(t.slots):
        w = kind.grows.get(slot.kind, 0.0)
        if w:
            out = out + sh[..., k] * w
    return np.minimum(out, 1.0)


def density_at(t: T.Terrain, layer: Layer, x, y):
    """The chance a candidate at (x, y) grows: paint x ground x slope x stamps x the layer's density."""
    kind = KINDS[layer.kind]
    ch = t.channels.get(layer.channel)
    if ch is None:
        return np.zeros(np.shape(x))
    d = t._bilinear(ch, x, y) * grows_on(t, kind, x, y)
    if kind.up_min > 0:
        nz = t.normal(x, y)[..., 2]
        d = d * (nz >= kind.up_min)
    d = d * t.keep(x, y, kind.reach * (layer.size[1] if layer.size else kind.size[1]))
    return d * float(layer.density)


EMPTY = {k: np.zeros(0) for k in ("x", "y", "z", "yaw", "scale", "nx", "ny", "nz")} | {"var": np.zeros(0, np.int32)}


def points(t: T.Terrain, layer: Layer, rect=None) -> dict:
    """The layer's things in ``rect`` (half-open; None = the terrain's whole area): x, y, z (on the ground, sunk by the
    kind's ``sink``), yaw (radians), scale, variant, and the up direction (nx, ny, nz – upright mixed with the ground's
    normal by the kind's ``align``)."""
    kind = KINDS[layer.kind]
    if kind.dense:
        return dict(EMPTY)
    ax0, ay0, ax1, ay1 = t.rect
    if rect is None:
        rect = (ax0, ay0, ax1, ay1)
    x0, y0, x1, y1 = max(rect[0], ax0), max(rect[1], ay0), min(rect[2], ax1), min(rect[3], ay1)
    if x1 <= x0 or y1 <= y0:
        return dict(EMPTY)
    c = candidates(kind, layer.seed, (x0, y0, x1, y1))
    if not len(c["x"]):
        return dict(EMPTY)
    d = density_at(t, layer, c["x"], c["y"])
    keep = c["u"] < d
    x, y = c["x"][keep], c["y"][keep]
    lo, hi = layer.size if layer.size is not None else kind.size
    scale = lo + c["size"][keep] * (hi - lo)
    n = t.normal(x, y) if len(x) else np.zeros((0, 3))
    up = np.stack([n[..., 0] * kind.align, n[..., 1] * kind.align, 1.0 - (1.0 - n[..., 2]) * kind.align], -1)
    up = up / np.sqrt(up[..., 0] * up[..., 0] + up[..., 1] * up[..., 1] + up[..., 2] * up[..., 2])[..., None]
    z = t.height(x, y) - kind.sink * kind.height * scale
    return {"x": x, "y": y, "z": z, "yaw": c["yaw"][keep] * (2.0 * np.pi), "scale": scale,
            "var": np.minimum((c["var"][keep] * kind.variants).astype(np.int32), kind.variants - 1),
            "nx": up[..., 0], "ny": up[..., 1], "nz": up[..., 2]}


def tile_rect(t: T.Terrain, tx: int, ty: int) -> tuple:
    s = T.TILE * t.step
    return (tx * s, ty * s, (tx + 1) * s, (ty + 1) * s)


def join(parts) -> dict:
    parts = [p for p in parts if len(p["x"])]
    if not parts:
        return dict(EMPTY)
    return {k: np.concatenate([p[k] for p in parts]) for k in EMPTY}


# ---------------------------------------------------------------------------------------------- the live scatter


@dataclass
class Scatter:
    """The layers of one terrain and their points per tile. ``update(t, tiles)`` works out the given tiles again (the
    terrain's dirty tiles after a dab); ``layer_points`` gives a layer's points in tile order (the same order every
    time: the Blender side writes them as they come)."""
    layers: list = field(default_factory=list)
    tiles: dict = field(default_factory=dict)          # layer id -> {(tx, ty): points}
    version: int = 0

    def layer(self, lid: str) -> Layer | None:
        return next((ly for ly in self.layers if ly.id == lid), None)

    def add(self, t: T.Terrain, ly: Layer) -> Layer:
        if len(self.layers) >= MAX_LAYERS:
            raise ScatterError(f"A terrain holds at most {MAX_LAYERS} layers of plants and rocks")
        if self.layer(ly.id) is not None:
            raise ScatterError(f"There is already a layer '{ly.id}'")
        self.layers.append(ly)
        t.channel(ly.channel)
        self.tiles[ly.id] = {}
        self.update(t, None, only=ly.id)
        return ly

    def new_id(self) -> str:
        n = 1
        while self.layer(f"l{n}") is not None:
            n += 1
        return f"l{n}"

    def update(self, t: T.Terrain, tiles=None, only: str | None = None) -> set:
        """Work the plants of ``tiles`` out again (None: every tile). Returns the layer ids whose points changed."""
        ids = list(t.tile_ids()) if tiles is None else list(tiles)
        changed = set()
        for ly in self.layers:
            if only is not None and ly.id != only:
                continue
            if KINDS[ly.kind].dense:
                continue
            per = self.tiles.setdefault(ly.id, {})
            for tid in ids:
                p = points(t, ly, tile_rect(t, *tid))
                old = per.get(tid)
                if old is None and not len(p["x"]):
                    continue
                if old is not None and len(old["x"]) == len(p["x"]) and all(
                        np.array_equal(old[k], p[k]) for k in ("x", "y", "z")):
                    continue
                if len(p["x"]):
                    per[tid] = p
                else:
                    per.pop(tid, None)
                changed.add(ly.id)
        if changed:
            self.version += 1
        return changed

    def layer_points(self, lid: str) -> dict:
        per = self.tiles.get(lid, {})
        return join(per[k] for k in sorted(per))

    def count(self, lid: str) -> int:
        return sum(len(p["x"]) for p in self.tiles.get(lid, {}).values())

    def to_data(self) -> dict:
        return {"format": FORMAT, "layers": [ly.to_data() for ly in self.layers]}

    @classmethod
    def from_data(cls, d: dict) -> "Scatter":
        if int(d.get("format", 1)) > FORMAT:
            raise ScatterError("These plants were made by a newer version of the app: update the app to open them")
        out = cls()
        for ld in d.get("layers", []):
            ld = dict(ld)
            if ld.get("size") is not None:
                ld["size"] = tuple(ld["size"])
            out.layers.append(Layer(**ld))
        return out
