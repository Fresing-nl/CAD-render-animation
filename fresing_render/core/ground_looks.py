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

A ground stands at ``base + rise x order`` (``bases``), and the highest shows: a clod is covered or it is not, a tuft is
there or it is not – only sand and snow thin out into a dusting of grains (``soft``). Asphalt and concrete keep their
painted edge, but loose ground drifts over it. At level 0 or 1 a ground is alone: ground painted fully, further than ``REACH`` from the edge of the paint, is
that ground alone.

**Large differences in one ground** (``vary``): worn, damp, lush and bare places over 2 – 40 m, worked out once per
terrain point from its place in the world (no picture that repeats, nothing to work out at a render's samples).
"""

from __future__ import annotations

import math
import os

import numpy as np

from . import terrain as T

PREFIX = "ground:"
VERSION = 8                 # raise when a look's numbers change: the node groups are made again (``group``)

# Each kind: ``swatch`` = the tile picture's mean colour, ``roughness``, ``tile`` = how many metres its pictures span,
# ``relief`` = the metres between the lowest and the highest of its height picture, ``worn`` / ``damp`` = what its colour
# is multiplied by where ``vary`` says so, ``bare`` = the colour of the soil that shows where grass is thin. The pictures
# (``TILES``) are made by ``tools/make_ground_tiles.py`` from numbers: nobody else's photo.
_LOOKS = {
    "grass": dict(swatch=(0.120, 0.165, 0.040), roughness=0.90, tile=2.6, relief=0.018, worn=(1.55, 1.22, 1.30),
                  damp=(0.55, 0.74, 0.62), bare=(0.150, 0.116, 0.068)),
    "gravel": dict(swatch=(0.199, 0.183, 0.159), roughness=0.90, tile=2.6, relief=0.030, worn=(1.32, 1.30, 1.26),
                   damp=(0.60, 0.56, 0.50)),
    "sand": dict(swatch=(0.375, 0.265, 0.151), roughness=0.92, tile=3.2, relief=0.050, worn=(1.22, 1.22, 1.24),
                 damp=(0.66, 0.60, 0.53)),
    "asphalt": dict(swatch=(0.049, 0.049, 0.050), roughness=0.80, tile=2.0, relief=0.004, worn=(1.5, 1.48, 1.42),
                    damp=(0.72, 0.72, 0.74)),
    "concrete": dict(swatch=(0.360, 0.351, 0.327), roughness=0.85, tile=4.0, relief=0.003, worn=(1.1, 1.1, 1.1),
                     damp=(0.72, 0.70, 0.67)),
    "rock": dict(swatch=(0.150, 0.139, 0.121), roughness=0.85, tile=4.0, relief=0.090, worn=(1.25, 1.24, 1.2),
                 damp=(0.62, 0.62, 0.62), upright=True),
    "mud": dict(swatch=(0.083, 0.056, 0.036), roughness=0.50, tile=3.2, relief=0.050, worn=(1.4, 1.4, 1.4),
                damp=(0.66, 0.64, 0.62)),
    "snow": dict(swatch=(0.836, 0.855, 0.888), roughness=0.60, tile=4.0, relief=0.040, worn=(0.97, 0.97, 0.98),
                 damp=(0.93, 0.95, 0.98)),
}
TILES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ground")
TILE_PIXELS = 1024
FAR_PIXELS = 768            # the coarse colour picture, for ground far from the camera …
FAR_TILES = 3               # … so many tiles long
# the fine picture (grains and crumbs) over everything near by: how many metres it spans, how much lighter and darker it
# makes a ground, how steep its slopes are there
FINE = {"grass": (0.45, 0.25, 0.25), "gravel": (0.45, 0.45, 0.6), "sand": (0.30, 0.30, 0.5), "asphalt": (0.40, 0.25, 0.4),
        "concrete": (0.40, 0.12, 0.2), "rock": (0.55, 0.30, 0.5), "mud": (0.50, 0.30, 0.4), "snow": (0.35, 0.04, 0.3),
        "dirt": (0.45, 0.55, 0.8)}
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
    """The path of a look's tile picture: "" = colour + order, "relief" = slopes + height, "far" = the coarse
    one."""
    return os.path.join(TILES, f"{kind_of(look_id)}{'_' + what if what else ''}.webp")


def fine_picture() -> str:
    """The path of the grains and crumbs every ground gets right at the camera (``FINE``)."""
    return os.path.join(TILES, "fine.webp")


def key(look_id: str) -> str:
    """What the look's node group is made from, as text: a group whose key differs is made again."""
    lk = look(look_id)
    return f"v{VERSION} " + repr(sorted(lk.items())) + repr(FINE[kind_of(look_id)])


# ------------------------------------------------------------------------------- where two grounds meet (task 0800)

REACH = 3.5                 # m: how far one ground can show past the painted line
KEEP = 0.38                 # the share of a level that is the paint itself (a narrow painted path stays one)
FRAY = 1.05                 # how much the metres' noise counts: tongues and loose patches
FRAY_SIZE = 4.2             # m: its largest shapes; the decimetres and centimetres are the grounds' own
FRAY_LONG = 1.9             # … this much longer the way the wind blows
WIND = 0.6                  # rad: which way that is (as in the tile pictures)
SHARP = (0.42, 1.0)         # the border's width from place to place: quite sharp here, as wide as it can be there …
SHARP_SIZE = 9.0            # … over so many metres
MADE_SHARP = 0.55           # … times this on asphalt and concrete: nothing stands there that would break it up
NARROW = 1.0                # m: a strip narrower than twice this (a path) keeps its course
STRETCH = 1.45              # what a level counts against the grounds' order: at 0 no order lifts a ground over the others

# how far (in the measure of ``heights``) a kind can still show where another stands over it. Sand and snow thin out into
# a dusting of single grains on what they do not cover; nothing thins out on them
_SOFT = {"sand": 0.60, "snow": 0.45, "mud": 0.15}
PURE = 1e-5                 # a level this close to 1 (the others together this close to 0) is one ground alone
ABSENT = -3.0               # the base of a ground that is not there

GROUP = {"sand": "loose", "gravel": "loose", "mud": "loose", "snow": "loose", "grass": "grown", "rock": "firm",
         "asphalt": "made", "concrete": "made"}
# how much a kind's own order counts at a border (sand and snow lie flat: only their last grains and heaps)
_RISE = {"sand": 0.50, "snow": 0.35, "mud": 0.8, "gravel": 1.0, "grass": 1.5, "rock": 1.3, "asphalt": 0.50,
         "concrete": 0.45}


def group_of(kind: str) -> str:
    """"grown", "loose", "firm" or "made" – how a kind behaves where it meets another ground."""
    return GROUP.get(kind, "firm")


def rise(kind: str) -> float:
    """How much a kind's own height counts where it meets another ground."""
    return _RISE.get(kind, 1.0)


def soft(kind: str) -> float:
    """How far a kind still shows below what stands over it (``_SOFT``; 0: covered is covered)."""
    return _SOFT.get(kind, 0.0)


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


def border(x, y) -> tuple:
    """The noise a border follows at world ``x``, ``y``: its two channels, longer the way the wind blows, and its width."""
    c, s = math.cos(WIND), math.sin(WIND)
    u, v = (x * c + y * s) / FRAY_LONG, y * c - x * s
    slow = T.fbm(x, y, SHARP_SIZE, 2, 830)
    f = np.clip(0.5 + 1.1 * slow, 0.0, 1.0)
    return (T.fbm(u, v, FRAY_SIZE, 3, 800), T.fbm(u, v, FRAY_SIZE, 3, 801),
            SHARP[0] + (SHARP[1] - SHARP[0]) * f * f * (3.0 - 2.0 * f))


def _narrow(a: np.ndarray, n: int, r: int) -> np.ndarray:
    """How much of ``a`` (0 … 1, ``n`` points more on every side than what comes back) is a strip narrower than 2 r + 1
    points, or a gap as narrow: there the border does not wander, or a painted path would be broken."""
    h, b = a.shape[0] - 2 * n, a.shape[1] - 2 * n
    if 3 * r > n:                                    # (a terrain too coarse for it)
        return np.zeros((h, b))

    def over(x, f):                                  # the lowest / highest of 2 r + 1 points, both ways
        for axis in (0, 1):
            x = np.moveaxis(x, axis, 0)
            m = len(x) - 2 * r
            y = x[:m]
            for i in range(1, 2 * r + 1):
                y = f(y, x[i:i + m])
            x = np.moveaxis(y, 0, axis)
        return x
    m = 3 * r
    c = a[n - m:n + h + m, n - m:n + b + m]
    at = c[2 * r:-2 * r, 2 * r:-2 * r]
    thin = np.maximum(at - over(over(c, np.minimum), np.maximum), over(over(c, np.maximum), np.minimum) - at)
    return np.clip(1.6 * over(thin, np.add) / (2 * r + 1) ** 2, 0.0, 1.0)      # (coming and going softly)


def levels(shares: np.ndarray, win, kinds, step: float, xy=None, noise=None) -> np.ndarray:
    """The levels (slots, rows, columns; float32) of the window ``win`` = (rows, columns) of a terrain's drawn
    ``shares`` (slots, all rows, all columns). A made ground's level is its share as painted (where loose ground lies beside
    it: as the others'); another's is its share
    mixed with the same share spread ``REACH`` metres round and frayed (``xy`` = the points' world x and y, or ``noise``
    = their ``border``). Each point's number depends on the paint round it alone, never on the window: two tiles agree on
    their border bit for bit."""
    n = reach_points(step)
    rows, cols = win
    ny, nx = shares.shape[1:]
    J = np.clip(np.arange(rows.start - n, rows.stop + n), 0, ny - 1)
    I = np.clip(np.arange(cols.start - n, cols.stop + n), 0, nx - 1)
    near = shares[:, J[0]:J[-1] + 1, I[0]:I[-1] + 1]
    out = shares[:, rows, cols].astype(np.float32)
    near_by = {}                                                    # per ground that is not made: its spread share
    raw = {}                                                        # per frayed ground: its level before 0 and 1 cut it off
    lo, hi = near.min(axis=(1, 2)), near.max(axis=(1, 2))
    w = _spread(n)
    h, b = out.shape[1:]
    order = sorted(range(len(kinds)), key=lambda k: group_of(kinds[k]) == "made")       # (the made ones last)
    for k in order:
        made = group_of(kinds[k]) == "made"
        if hi[k] - lo[k] <= 1e-7:                                      # the same all round
            if not made and hi[k] > 0.0:
                near_by[k] = np.full((h, b), float(hi[k]))
            continue
        if made and not any(group_of(kinds[j]) == "loose" for j in near_by):              # the paint as it is
            continue
        a = shares[k][np.ix_(J, I)].astype(np.float64)
        r = np.zeros((h, a.shape[1]))
        for i, f in enumerate(w):
            r += f * a[i:i + h]
        z = np.zeros((h, b))
        for i, f in enumerate(w):
            z += f * r[:, i:i + b]
        if not made:
            near_by[k] = z
        v = KEEP * a[n:n + h, n:n + b] + (1.0 - KEEP) * z
        full = v
        if xy is not None and noise is None:
            noise = border(*xy)
        if noise is not None:
            d = fray_direction(k)
            # (nothing where the paint does not reach: at 0 and 1 it stays 0 and 1)
            n01 = np.clip(6.0 * v * (1.0 - v), 0.0, 1.0) * (d[0] * noise[0] + d[1] * noise[1])
            thin = _narrow(a, n, max(1, int(round(NARROW / step))))
            n01 *= 1.0 - thin
            wide = noise[2] * (MADE_SHARP if made else 1.0)
            wide = wide + (np.maximum(noise[2], 1.0) - wide) * thin       # (nor sharp: it would show the points)
            there = (v >= PURE) & (v <= 1.0 - PURE)
            full = np.where(there, 0.5 + (v - 0.5 + FRAY * n01) / wide, v)
            v = np.where(there, np.clip(full, 0.0, 1.0), v)
            full = np.where(there | (v > 0.5), full, -np.inf)            # (a ground the paint does not reach stays away)
        v[v < PURE] = 0.0
        v[v > 1.0 - PURE] = 1.0
        if made:                                       # its painted edge – but loose ground drifts over it, and wanders
            loose = sum(near_by[j] for j in near_by if group_of(kinds[j]) == "loose")
            share = np.clip(loose / np.maximum(sum(near_by.values()), 1e-9), 0.0, 1.0)
            v = out[k] + share * (v - out[k])
            full = np.where(share > 0.0, out[k] + share * (np.maximum(full, -1e6) - out[k]), out[k])
        raw[k] = full
        out[k] = v
    # the noise may push every ground back at one point: nothing would be left there (black). All are lifted alike, so
    # which one stands higher does not change
    if raw and out.max(axis=0).min() < 0.5:
        for k in order:
            if k not in raw:
                raw[k] = np.where(out[k] > 0.0, out[k], -np.inf)
        top = np.max([raw[k] for k in raw], axis=0)
        low = (top < 0.5) & np.isfinite(top)
        for k in raw:
            v = np.clip(raw[k] + 0.5 - np.where(low, top, 0.5), 0.0, 1.0)
            out[k] = np.where(low, np.where(v < PURE, 0.0, v), out[k])
    return out


def contacts(level, kinds, places):
    """What can meet at a seam, irrespective of which slot holds a kind.
    Keep the two sides separate through interpolation, even at a hard 0 to 1 step.
    Older, less tended patches shed more soil, gravel and blown sand."""
    sides = np.zeros((*level.shape[1:], 4), np.float32)
    for k, kind in enumerate(kinds):
        side = {"grass": 0, "gravel": 1, "sand": 2, "asphalt": 3, "concrete": 3}.get(kind)
        if side is not None:
            sides[..., side] += level[k]
    age, bare = places[..., 0], places[..., 3]
    care = 1.0 - bare
    sides *= (.66 + .22 * age + .12 * (1.0 - care))[..., None]
    return np.minimum(sides, 1.0)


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
                     places(3.5, 837, 4.0, -0.6, 0.6), places(4.5, 851, 7.0, 0.25, 1.35)], -1).astype(np.float32)


def bases(level: np.ndarray, kinds) -> np.ndarray:
    """What the picture starts from at each point (slots, …): a ground there stands at ``base + rise x order`` – all that
    a point of the terrain can work out once, so that every sample of a render only has that one sum to do."""
    out = np.empty(level.shape, np.float32)
    for k, kind in enumerate(kinds):
        out[k] = np.where(level[k] < PURE, ABSENT, STRETCH * level[k] - 0.5 * rise(kind))
    return out


def tints(level: np.ndarray, kinds, places: np.ndarray) -> np.ndarray:
    """(points …, 4): what the grounds' colours are multiplied by at a point (its ``vary`` places, each ground's own worn
    and damp tones by how much of it there is), and how often the pictures lie the second way there."""
    worn, damp = places[..., 0:1], places[..., 1:2]
    acc, much = np.zeros((*places.shape[:-1], 3)), np.full((*places.shape[:-1], 1), 1e-6)
    for k, kind in enumerate(kinds):
        if level[k].max() <= 0.0:
            continue
        lk = _LOOKS[kind]
        tone = 1.0 + worn * (np.array(lk["worn"]) - 1.0)
        tone += damp * (np.array(lk["damp"]) - tone)
        acc += level[k][..., None] * tone
        much += level[k][..., None]
    return np.concatenate([acc / much, second_way(places[..., 2:3])], -1).astype(np.float32)


def second_way(stony):
    """How often (0 … 1) a tile's pictures lie the second way, shifted: one way here, the other there, tossed for in
    between – no repeat to see from a crane."""
    return np.clip(3.0 * stony - 1.0, 0.0, 1.0)


def heights(level, order, kinds) -> list:
    """Plain numbers of what the shader works out at one point: how high each slot stands, from its ``level`` and its
    ground's own ``order`` there (0 … 1)."""
    return [float(b) + rise(k) * o for b, o, k in zip(bases(np.asarray(level, float), kinds), order, kinds)]


def shown(stand, kinds, tosses: int = 400) -> list:
    """How much of each slot shows (adding up to 1) from how high each stands (``heights``): at each sample of a render ONE
    shows, the highest after a toss lifted the loose ones (``soft``). So sand thins out, quickly and then slowly, to
    single grains, and no sample works out two grounds."""
    u = (np.arange(tosses) + 0.5) / tosses
    h = np.array([z + soft(k) * u ** 3 for z, k in zip(stand, kinds)])
    return list(np.bincount(h.argmax(0), minlength=len(kinds)) / tosses)
