"""The size of a look's picture on the web 3D page (task 0737) – no Blender here.

Every look used to be baked as one square of ``web3d.TILE_M`` (20 cm) and repeated. A look that repeats at a size of
its own – a picture material (``fr_texture``: one picture per ``size_m`` metres), the workshop's looks (bricks, sheets,
panels, floors) – is baked over that size instead. The page's meshes stay as they are: their UVs count 20 cm tiles, and
the look's pictures carry their size as a texture transform (``Tile.transform``).

**Two kinds of tile, both ways:** *repeating* (a whole number of the look's own steps, so ribs, joints and courses meet
at the edge; what is not periodic – tones, dirt – is faded over a narrow band, ``join_edges``) or *once* (as long as the
faces are: a wall from its foot to its top, so the dirt at the foot stays at the foot; a floor with its traffic lanes).

**Sharpness and size:** a tile holds as many pixels as before (the export's texture size squared), laid out as its shape
asks. ``NEED`` pixels a metre is the least a look gets: the page at its usual distance (about 10 m from a wall, 30° wide,
1000 px high) shows ~190 px a metre, and half of that still looks sharp there. A look too long for that repeats sooner.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import web3d as core

NEED = 96.0               # px per metre: the least at the page's usual distance (see above)
NEED_WHOLE = 40.0         # … a floor drawn once, for its lanes and stains (seen flat and from further away)
MAX_SIDE = 2048           # px: the longest side of one picture (core.ATLAS_MAX)
CLOSE = 2.0               # m: a tile is never sharper than the texture size over this many metres
REPEAT_MIN = 2.0          # m: a wall drawn from foot to top repeats along itself no sooner than this
BAND = 0.35               # m: how wide the edge is faded into the next tile (at most an eighth of the tile)
STEP = 0.25               # m: the length of a tile drawn once is rounded up to this (looks share pictures)


@dataclass(frozen=True)
class Rule:
    """How a workshop look lies on its faces. ``plane``: "wall" (its height is the object's z) or "flat";
    ``coords``: "uv" = the mesh's own UVs in metres, "xy" = the object's x, y. ``unit_u`` / ``unit_v``: the step it
    repeats at (0: none). ``across``: how far it may run before it repeats. ``up``: "once" = from the lowest to the
    highest face, "repeat"; ``whole`` = once both ways. ``need``: px per metre. ``free``: where a tile that has to
    repeat upwards starts (above the dirt at the foot)."""
    plane: str = "wall"
    unit_u: float = 0.0
    unit_v: float = 0.0
    across: float = 8.0
    up: str = "once"
    need: float = NEED
    free: float = 2.4
    start: float = 0.0
    whole: bool = False
    coords: str = "uv"


@dataclass(frozen=True)
class Tile:
    """One look's picture: ``pu`` x ``pv`` metres from (``u0``, ``v0``), ``w`` x ``h`` px; ``eu`` / ``ev`` px more are
    baked beyond the right / upper edge for ``join_edges``; ``clamp_v``: drawn once upwards."""
    pu: float
    pv: float
    w: int
    h: int
    u0: float = 0.0
    v0: float = 0.0
    eu: int = 0
    ev: int = 0
    clamp_v: bool = False
    whole: bool = False

    def transform(self) -> dict:
        """The KHR_texture_transform that puts UVs in 1/``UV_Q`` of a 20 cm tile (glTF's V, 1 − v) on this picture."""
        su, sv = core.TILE_M / self.pu, core.TILE_M / self.pv
        ou, ov = -self.u0 / self.pu, 1.0 + self.v0 / self.pv - sv
        if not self.clamp_v:
            ov -= math.floor(ov + 1e-9)
        if not self.whole:
            ou -= math.floor(ou + 1e-9)
        return {"KHR_texture_transform": {"offset": [round(ou, 9), round(ov, 9)],
                                          "scale": [su / core.UV_Q, sv / core.UV_Q]}}

    def key(self) -> str:
        return (f"size:{self.pu:.4f}x{self.pv:.4f}@{self.u0:.4f},{self.v0:.4f}:{self.w}x{self.h}"
                f"{'c' if self.clamp_v else ''}{'w' if self.whole else ''}:")

    @property
    def ppm(self) -> float:
        return min(self.w / self.pu, self.h / self.pv)


#: the recipes that keep the 20 cm square, and why that is right (``tests/test_web3d_size_core.py`` asks that every
#: workshop recipe has a rule below or a line here)
NO_SIZE = {
    "powder": "one even coat of paint (a column has a rule of its own, for the dirt at its foot)",
    "galvanised": "spangle of a few cm, no repeat to see",
    "gutter": "one even coat on a narrow strip",
    "glass": "clear glass, no pattern",
    "glass_opal": "even frosted glass, no pattern",
    "glow": "one even light",
    "glulam": "lamellas of 40 mm: the 20 cm square holds five whole ones",
}


def workshop_rule(recipe: str, look: str, n: dict) -> Rule | None:
    """The rule of a workshop look's recipe (``core/workshop_looks``: ``n`` = its numbers in metres); None = a fine,
    even look that stays a 20 cm tile (paint on frames and steel, galvanised pieces, glass, gutters)."""
    if recipe == "sandwich":                                  # column lines every 6 m; the 12 m butt joints only when
        return Rule(unit_u=6.0, unit_v=n["module"], across=12.0, start=1.5)   # 12 m fit (else a piece without one)
    if recipe in ("trapezoid", "roof_trapezoid"):
        k = max(1, round(n["sheet"] / n["pitch"]))
        return Rule("wall" if recipe == "trapezoid" else "flat", k * n["pitch"], 1.8)
    if recipe in ("corrugated", "roof_corrugated"):
        k = max(1, round(n["sheet"] / n["pitch"]))
        return Rule("wall" if recipe == "corrugated" else "flat", k * n["pitch"], 1.8)
    if recipe == "fibre_cement":
        k = max(1, round(n["sheet"] / n["pitch"]))
        return Rule("flat", k * n["pitch"], 2.5)
    if recipe == "brick":
        return Rule(unit_u=n["brick"] + n["joint"], unit_v=2 * n["course"], across=6.0, need=128.0)
    if recipe == "block":
        return Rule(unit_u=n["block"] + n["joint"], unit_v=2 * n["course"], across=6.0)
    if recipe == "concrete_panel":
        return Rule(unit_u=n["panel"], unit_v=n["tie"], across=9.0)
    if recipe == "concrete_plinth":
        return Rule(unit_u=6.0, across=6.0)
    if recipe == "timber":
        return Rule(unit_u=n["board"], across=6.0)
    if recipe == "flashing":
        return Rule(across=4.0)
    if recipe == "bitumen":
        return Rule("flat", 2.3, n["roll"], up="repeat", free=0.0)
    if recipe == "roof_liner":
        return Rule("flat", 5 * n["pitch"], 1.8)
    if recipe == "rooflight":
        return Rule("flat", 1.0, 0.0, across=4.0)
    if recipe == "powder" and look == "column":
        return Rule(across=2.0)
    if recipe == "door_steel":
        return Rule(across=5.0)
    if recipe == "roller":
        return Rule(unit_v=n["slat"], across=6.0)
    if recipe == "sectional":
        return Rule(unit_v=n["panel"], across=6.0)
    if recipe == "chequer":                                    # bars of ~18 mm: a small tile, sharp
        p = 2 * n["pitch"]
        return Rule("flat", p, p, across=1.5, up="repeat", need=400.0, free=0.0)
    if recipe == "yard":
        j = n.get("joint", 0.0)
        return Rule("flat", j, j, up="repeat", free=0.0)
    if recipe == "floor":
        j = n.get("joints", 6.0)
        return Rule("flat", j, j, up="repeat", free=0.0, whole=True)
    # task 0881c: the looks of task 0820b, read from their recipes
    if recipe == "cassette":                                   # random shades per panel: the mixed ones repeat late
        return Rule(unit_u=n["panel"], unit_v=n["height"], across=16.0 if n.get("mix") else 8.0)
    if recipe == "perforated":                                 # holes of 30 mm: sharp, the 3 m panels
        return Rule(unit_u=n["panel"], unit_v=n["height"], across=6.0, need=128.0)
    if recipe == "standing_seam":
        return Rule(unit_u=n["pitch"], across=8.0, need=128.0)
    if recipe == "roof_standing_seam":
        return Rule("flat", 4 * n["pitch"], 2.0, up="repeat", free=0.0)
    if recipe == "larch":                                      # boards of ``length`` lying, butt ends at random
        return Rule(unit_u=n["length"], unit_v=n["board"], across=16.0)
    if recipe == "door_timber":                                # upright boards
        return Rule(unit_u=n["board"], across=5.0)
    if recipe == "plaster":                                    # no pattern: clouds, streaks and the dirty foot
        return Rule(across=16.0)
    if recipe == "half_paint":                                 # the colour line at ``height``, chips below
        return Rule(across=16.0)
    if recipe == "brick_painted":                              # flakes of paint metres wide
        return Rule(unit_u=n["brick"] + n["joint"], unit_v=2 * n["course"], across=16.0)
    if recipe == "cast_concrete":
        return Rule(unit_u=n["width"], unit_v=n["lift"], across=15.0)
    if recipe == "tiles":
        return Rule("flat", n["tile"], n["course"], across=8.0, up="repeat", free=0.0)
    if recipe == "green_roof":                                 # sedum cushions, no repeat of its own
        return Rule("flat", across=8.0, up="repeat", free=0.0)
    if recipe == "solar":                                      # whole modules, their UVs start at the block's corner
        return Rule("flat", n["module"], n["height"], across=8.0, up="repeat", free=0.0)
    if recipe == "roof_boards":
        return Rule("flat", 4.0, n["board"], across=8.0, up="repeat", free=0.0)
    if recipe == "floor_tiles":                                # running bond + the floor's wear map, drawn once
        return Rule("flat", n["tile"], 2 * n["row"], up="repeat", free=0.0, whole=True)
    if recipe == "wood_blocks":
        return Rule("flat", n["tile"], 2 * n["row"], up="repeat", free=0.0, whole=True)
    if recipe == "marking":
        return Rule("flat", up="repeat", free=0.0, whole=True, coords="xy")
    return None


def _px(metres: float, ppm: float) -> int:
    return int(min(MAX_SIDE, max(16, 4 * round(metres * ppm / 4.0))))


def _down(x: float, unit: float) -> float:
    """The most whole units that fit in ``x`` (at least one)."""
    return x if unit <= 0 else unit * max(1, math.floor(x / unit + 1e-6))


def _up(x: float, unit: float) -> float:
    return x if unit <= 0 else unit * max(1, math.ceil(x / unit - 1e-6))


def plan(rule: Rule, box: tuple, size: int) -> Tile:
    """The tile of a workshop look on faces that cover ``box`` = (u low, v low, u high, v high) metres, for the export's
    texture size ``size`` px."""
    u0, v0 = (STEP * math.floor(x / STEP + 1e-6) for x in box[:2])
    U, V = (max(_up(hi - lo, STEP), STEP) for lo, hi in ((u0, box[2]), (v0, box[3])))
    side = min(MAX_SIDE, 2 * size)
    sharpest = size / CLOSE

    def fit(pu, pv):
        return min(size / math.sqrt(pu * pv), sharpest, side / pu, side / pv)

    if rule.whole and fit(U, V) >= NEED_WHOLE:
        k = fit(U, V)
        return Tile(U, V, _px(U, k), _px(V, k), u0, v0, clamp_v=True, whole=True)
    across = max(_down(rule.across, rule.unit_u), REPEAT_MIN if rule.unit_u <= 0 else 0.0)
    pu = min(across, _up(U, rule.unit_u))
    start = 0.0
    if rule.up == "once" and V * rule.need <= side:
        k = fit(pu, V)
        if k < rule.need:
            pu, k = _down(size * size / (rule.need ** 2 * V), rule.unit_u), rule.need
            k = min(k, fit(pu, V))
            start = rule.start
        if k >= 0.999 * rule.need and pu >= min(REPEAT_MIN, U) - 1e-6:
            return _tile(pu, V, k, start, v0, rule, repeat_u=pu < U - 1e-6, repeat_v=False)
        pu = min(across, _up(U, rule.unit_u))
    most = size / rule.need                                    # repeating both ways: a square of about ``most`` metres
    pu, start = _down(min(pu, most), rule.unit_u), rule.start if pu > most else 0.0
    pv = _down(min(max(rule.across, rule.unit_v), most), rule.unit_v)
    free = rule.unit_v * math.ceil(rule.free / rule.unit_v) if rule.unit_v > 0 else rule.free
    return _tile(pu, pv, fit(pu, pv), start, free, rule, repeat_u=True, repeat_v=True)


def _tile(pu, pv, ppm, u0, v0, rule, repeat_u: bool, repeat_v: bool) -> Tile:
    w, h = _px(pu, ppm), _px(pv, ppm)
    eu = max(2, int(min(BAND, pu / 8) * w / pu)) if repeat_u else 0
    ev = max(2, int(min(BAND, pv / 8) * h / pv)) if repeat_v else 0
    return Tile(pu, pv, w, h, u0, v0, eu, ev, clamp_v=not repeat_v)


def picture_tile(size_m: float, size: int, turned: bool = False, most: int = MAX_SIDE) -> Tile:
    """The tile of a picture material that repeats every ``size_m`` metres: whole pictures, at least 20 cm. It meets
    itself exactly, so nothing is faded (``turned``: a picture turned on its part does not: faded). A picture of many
    metres gets more pixels than the setting, up to ``most``, before it falls under ``NEED``."""
    size_m = max(float(size_m), 1e-3)
    p = size_m * max(1, math.ceil(core.TILE_M / size_m - 1e-6))
    px = int(min(max(most, size), max(size, 4 * math.ceil(min(p, 1e4) * NEED / 4.0))))
    e = max(2, px // 8) if turned else 0
    return Tile(p, p, px, px, eu=e, ev=e)


def join_edges(a: np.ndarray, t: Tile) -> np.ndarray:
    """A baked tile with its extra pixels beyond the right / upper edge (``(h + ev, w + eu, c)``, row 0 at the bottom)
    -> ``(h, w, c)`` that meets itself: near the left / lower edge it fades from what lies beyond the opposite edge."""
    out = np.asarray(a, np.float32)
    for axis, n, e in ((1, t.w, t.eu), (0, t.h, t.ev)):
        if not e:
            continue
        lead = [slice(None)] * out.ndim
        lead[axis] = slice(0, n)
        body = out[tuple(lead)].copy()
        head, tail = list(lead), list(lead)
        head[axis], tail[axis] = slice(0, e), slice(n, n + e)
        shape = [1] * out.ndim
        shape[axis] = e
        k = ((np.arange(e, dtype=np.float32) + 0.5) / e).reshape(shape)
        body[tuple(head)] = out[tuple(head)] * k + out[tuple(tail)] * (1.0 - k)
        out = body
    return out


def picture_uv(pos: np.ndarray, tri: np.ndarray) -> np.ndarray:
    """UVs per corner in 20 cm tiles, as ``web3d.box_uv``, but turned on each side as Blender's box projection turns a
    picture there (its top side is the baked tile): upright planks stay upright on every side. (m, 3, 2)."""
    p = np.asarray(pos, np.float64)[tri]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    a = np.argmax(np.abs(fn), axis=1)
    s = np.where(fn[np.arange(len(a)), a] < 0, -1.0, 1.0)[:, None]
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = a[:, None]
    u = np.where(ax == 2, x, z)
    v = np.where(ax == 0, -s * y, np.where(ax == 1, s * x, s * y))
    return (np.stack([u, v], axis=-1) / core.TILE_M).astype(np.float32)
