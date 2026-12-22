"""The app's own ground looks (task 0627b; no Blender): the 8 plain looks the terrain's ground kinds start with.

One look per kind of ``core/terrain.KINDS``, id ``ground:<kind>``, in the same order (``IDS``). A look is a few plain
numbers – two colours a pattern mixes between, a roughness, the pattern's size in metres, a bump strength and the
pattern kind ("noise" for soft ground, "voronoi" for stones) – that ``blender/ground_looks.group`` turns into a node
group giving a colour, a roughness, a height and a normal. Deliberately plain: "must look real" is task 0633, photo grounds from the picker 0632
(their ids are not ``ground:…`` and are not built here). 0638 (a ground to the horizon) uses the same looks so the
horizon's grass is the terrain's grass.

Colours are linear RGB (what a material's Base Color takes), 0 … 1.

**Where two grounds meet (task 0800, round 3).** Two things decide which ground a point shows:

* the **levels** (``levels``), worked out once on the terrain's own points when the paint changes: the painted share spread
  ``REACH`` metres past the line and frayed by the metre. The paint itself never changes;
* each look's **order** (the alpha of its colour picture, 0 … 1): how long a spot holds out. In dirt, rock and gravel the
  hollows and the lee of clods are covered first and the tops of clods and stones last; in grass whole tufts come one by
  one, the soil between them last; in sand it is how its last grains and small heaps lie.

A ground stands at ``level + order``, and the highest shows, with next to no blend: a clod is covered or it is not, a
tuft is there or it is not. ``GROUP`` says who lies on whom (dust of the loose one just outside its edge, a small shadow). Asphalt and concrete keep their painted edge. At level 0 or 1 a ground is alone: ground painted fully,
further than ``REACH`` from the edge of the paint, is that ground alone.

**Large differences in one ground** (``vary``): worn, damp, lush and bare places over 2 – 40 m, worked out once per
terrain point from its place in the world (no picture that repeats, nothing to work out at a render's samples).
"""

from __future__ import annotations

import math
import os

import numpy as np

from . import terrain as T

PREFIX = "ground:"
VERSION = 4                 # raise when a look's numbers change: the node groups are made again (``group``)

# Each kind: ``swatch`` = the tile picture's mean colour, ``roughness``, ``tile`` = how many metres its pictures span,
# ``relief`` = the metres between the lowest and the highest of its height picture, ``worn`` / ``damp`` = what its colour
# is multiplied by where ``vary`` says so, ``bare`` = the colour of the soil that shows where grass is thin. The pictures
# (``TILES``) are made by ``tools/make_ground_tiles.py`` from numbers: nobody else's photo.
_LOOKS = {
    "grass": dict(swatch=(0.120, 0.165, 0.040), roughness=0.90, tile=2.6, relief=0.030, worn=(1.55, 1.22, 1.30),
                  damp=(0.55, 0.74, 0.62), bare=(0.130, 0.098, 0.062)),
    "gravel": dict(swatch=(0.199, 0.183, 0.159), roughness=0.90, tile=2.6, relief=0.030, worn=(1.32, 1.30, 1.26),
                   damp=(0.60, 0.56, 0.50)),
    "sand": dict(swatch=(0.375, 0.265, 0.151), roughness=0.92, tile=3.2, relief=0.030, worn=(1.22, 1.22, 1.24),
                 damp=(0.66, 0.60, 0.53)),
    "asphalt": dict(swatch=(0.049, 0.049, 0.050), roughness=0.80, tile=2.0, relief=0.004, worn=(1.5, 1.48, 1.42),
                    damp=(0.72, 0.72, 0.74)),
    "concrete": dict(swatch=(0.360, 0.351, 0.327), roughness=0.85, tile=4.0, relief=0.003, worn=(1.1, 1.1, 1.1),
                     damp=(0.72, 0.70, 0.67)),
    "rock": dict(swatch=(0.210, 0.193, 0.174), roughness=0.85, tile=4.0, relief=0.160, worn=(1.25, 1.24, 1.2),
                 damp=(0.62, 0.62, 0.62), upright=True),
    "mud": dict(swatch=(0.083, 0.056, 0.036), roughness=0.50, tile=3.2, relief=0.050, worn=(1.4, 1.4, 1.4),
                damp=(0.66, 0.64, 0.62)),
    "snow": dict(swatch=(0.836, 0.855, 0.888), roughness=0.60, tile=4.0, relief=0.040, worn=(0.97, 0.97, 0.98),
                 damp=(0.93, 0.95, 0.98)),
}
TILES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ground")
TILE_PIXELS = 1024
FAR_PIXELS = 256            # the small colour picture, for ground far from the camera
FAR_AT = 0.011              # m a picture point covers on the ground: from about here the small picture is all one can see
SLOPE = 0.16                # the steepest slope a relief picture holds (height per pixel; its red and green)

IDS: tuple = tuple(PREFIX + k for k in T.KINDS)


def known(look_id) -> bool:
    """``look_id`` is one of the app's ground looks."""
    return look_id in IDS


def kind_of(look_id: str) -> str:
    """The ground kind a look id names ("ground:gravel" -> "gravel"); a ValueError for any other id."""
    if not known(look_id):
        raise ValueError(f"'{look_id}' is not one of the app's ground looks")
    return look_id[len(PREFIX):]


def look(look_id: str) -> dict:
    """A look's settings (``_LOOKS``), every one there. A copy: change it freely."""
    return {"id": look_id, "upright": False, "bare": None, **_LOOKS[kind_of(look_id)]}


def swatch(look_id: str) -> tuple:
    """The look's swatch colour (linear RGB)."""
    return tuple(look(look_id)["swatch"])


def name(look_id: str) -> str:
    """What the look is called ("Gravel")."""
    return T.KINDS[kind_of(look_id)].words


def for_kind(kind: str) -> str:
    """The app's look of a ground kind ("gravel" -> "ground:gravel")."""
    if kind not in T.KINDS:
        raise ValueError(f"There is no ground kind '{kind}'")
    return PREFIX + kind


def picture(look_id: str, what: str = "") -> str:
    """The path of a look's tile picture: "" = colour + order, "relief" = slopes + height, "far" = the small one."""
    return os.path.join(TILES, f"{kind_of(look_id)}{'_' + what if what else ''}.webp")


def key(look_id: str) -> str:
    """What the look's node group is made from, as text: a group whose key differs is made again."""
    lk = look(look_id)
    return f"v{VERSION} " + repr(sorted(lk.items()))


# ------------------------------------------------------------------------------- where two grounds meet (task 0800)

REACH = 2.5                 # m: how far one ground can show past the painted line
KEEP = 0.25                 # the share of a level that is the paint itself (a narrow painted path stays one)
FRAY = 0.55                 # how much the metres' noise counts: the border is wide here and narrow there
FRAY_SIZE = 3.4             # m: its largest shapes; the decimetres and centimetres are the grounds' own
BLEND = 0.07                # grounds closer than this show through each other: a few grains wide
FULL = 0.10                 # the order counts fully from this level on (nothing at 0 and 1: there a ground is alone)
EDGE = 0.16                 # how far (in the same measure) the small shadow at an edge reaches
EDGE_DARK = 0.55            # … and how dark it is
DUST = 0.35                 # dust of the loose ground on what it does not cover, right at its edge …
DUST_REACH = 0.30           # … and how far out
PURE = 1e-5                 # a level this close to 1 (the others together this close to 0) is one ground alone

GROUP = {"sand": "loose", "gravel": "loose", "mud": "loose", "snow": "loose", "grass": "grown", "rock": "firm",
         "asphalt": "made", "concrete": "made"}
# how much a kind's own order counts at a border (sand and snow lie flat: only their last grains and heaps)
_RISE = {"sand": 0.50, "snow": 0.35, "mud": 0.8, "gravel": 1.0, "grass": 1.5, "rock": 1.3, "asphalt": 0.12,
         "concrete": 0.12}


def group_of(kind: str) -> str:
    """"grown", "loose", "firm" or "made" – how a kind behaves where it meets another ground."""
    return GROUP.get(kind, "firm")


def rise(kind: str) -> float:
    """How much a kind's own height counts where it meets another ground."""
    return _RISE.get(kind, 1.0)


def fray_direction(slot: int) -> tuple:
    """Slot ``slot``'s direction in the noise's two channels (eight corners of a circle): any two slots differ, so one
    noise frays every pair of grounds."""
    a = 2.0 * math.pi * ((slot * 3) % T.SLOTS + 0.5) / T.SLOTS
    return (math.cos(a), math.sin(a))


def reach_points(step: float) -> int:
    """``REACH`` in points of a terrain ``step`` metres fine (at least 1)."""
    return max(1, int(round(REACH / float(step))))


def _spread(n: int) -> list:
    """The spread's weights at -n … n points (a smooth hill that is 0 one point further), adding up to 1."""
    w = [(1.0 - (i / (n + 1.0)) ** 2) ** 2 for i in range(-n, n + 1)]
    s = sum(w)
    return [x / s for x in w]


def levels(shares: np.ndarray, win, kinds, step: float, xy=None) -> np.ndarray:
    """The levels (slots, rows, columns; float32) of the window ``win`` = (rows, columns) of a terrain's drawn
    ``shares`` (slots, all rows, all columns). A made ground's level is its share as painted; another's is its share
    mixed with the same share spread ``REACH`` metres round and frayed (``xy`` = the points' world x and y). Each point's number depends on the paint round it alone,
    never on the window: two tiles agree on their border bit for bit."""
    n = reach_points(step)
    rows, cols = win
    ny, nx = shares.shape[1:]
    J = np.clip(np.arange(rows.start - n, rows.stop + n), 0, ny - 1)
    I = np.clip(np.arange(cols.start - n, cols.stop + n), 0, nx - 1)
    near = shares[:, J[0]:J[-1] + 1, I[0]:I[-1] + 1]
    out = shares[:, rows, cols].astype(np.float32)
    lo, hi = near.min(axis=(1, 2)), near.max(axis=(1, 2))
    w = _spread(n)
    h, b = out.shape[1:]
    noise = None
    for k, kind in enumerate(kinds):
        if group_of(kind) == "made" or hi[k] - lo[k] <= 1e-7:          # the paint as it is; the same all round
            continue
        a = shares[k][np.ix_(J, I)].astype(np.float64)
        r = np.zeros((h, a.shape[1]))
        for i, f in enumerate(w):
            r += f * a[i:i + h]
        z = np.zeros((h, b))
        for i, f in enumerate(w):
            z += f * r[:, i:i + b]
        v = KEEP * a[n:n + h, n:n + b] + (1.0 - KEEP) * z
        if xy is not None:
            if noise is None:
                noise = [T.fbm(xy[0], xy[1], FRAY_SIZE, 3, 800 + i) for i in (0, 1)]
            d = fray_direction(k)
            v = np.clip(v + FRAY * 4.0 * v * (1.0 - v) * (d[0] * noise[0] + d[1] * noise[1]), 0.0, 1.0)
        v[v < PURE] = 0.0
        v[v > 1.0 - PURE] = 1.0
        out[k] = v
    return out


def alone(level: np.ndarray) -> np.ndarray:
    """Which points of ``levels`` (slots, …) hold one ground alone (True)."""
    return level.max(axis=0) >= 1.0 - PURE if len(level) < 2 else \
        (level.max(axis=0) >= 1.0 - PURE) & (level.sum(axis=0) <= 1.0 + 2 * PURE)


def vary(x, y) -> np.ndarray:
    """How one ground differs from place to place, (points …, 4) of 0 … 1 at world ``x``, ``y``: worn (or dry), damp (or
    lush), how strong the relief is (stony – smooth), how bare."""
    def places(scale, seed, size, low, high):
        n = T.fbm(x, y, scale, 3, seed) + 0.5 * T.fbm(x, y, scale * size, 2, seed + 40)
        f = np.clip((n - low) / (high - low), 0.0, 1.0)
        return f * f * (3.0 - 2.0 * f)
    return np.stack([places(6.0, 811, 6.0, -0.25, 0.75), places(8.0, 823, 5.0, 0.0, 0.8),
                     places(3.5, 837, 4.0, -0.6, 0.6), places(4.5, 851, 7.0, 0.1, 1.0)], -1).astype(np.float32)


def alone_score(level: float, order: float, kind: str) -> float:
    """How high a ground stands at one point (``heights``)."""
    full = min(1.0, max(0.0, level * (1.0 - level)) / (FULL * (1.0 - FULL)))
    return level + full * rise(kind) * (order - 0.5) - (level < PURE)


def heights(level, order, kinds) -> list:
    """Plain numbers of what the shader works out at one point: how high each slot stands, from its ``level`` and its
    ground's own ``order`` there (0 … 1)."""
    return [alone_score(v, o, k) for v, o, k in zip(level, order, kinds)]


def shown(stand) -> list:
    """How much of each slot shows (adding up to 1) from how high each stands (``heights``)."""
    top = max(stand)
    w = [max(0.0, b - top + BLEND) for b in stand]
    s = sum(w)
    return [x / s for x in w]
