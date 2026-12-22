"""The app's own ground looks (task 0627b; no Blender): the 8 plain looks the terrain's ground kinds start with.

One look per kind of ``core/terrain.KINDS``, id ``ground:<kind>``, in the same order (``IDS``). A look is a few plain
numbers – two colours a pattern mixes between, a roughness, the pattern's size in metres, a bump strength and the
pattern kind ("noise" for soft ground, "voronoi" for stones) – that ``blender/ground_looks.group`` turns into a node
group giving a colour, a roughness, a height and a normal. Deliberately plain: "must look real" is task 0633, photo grounds from the picker 0632
(their ids are not ``ground:…`` and are not built here). 0638 (a ground to the horizon) uses the same looks so the
horizon's grass is the terrain's grass.

Colours are linear RGB (what a material's Base Color takes), 0 … 1.

**Where two grounds meet (task 0800, height blending).** The picture does not read the painted shares but the
**levels** worked out from them (``levels``: the share spread ``REACH`` metres past the painted line; the paint itself
never changes). Each ground then stands at ``level + how much its own height counts + a frayed noise`` and the highest
shows (``BLEND`` = how soft the step between two is). ``GROUP`` says how a kind behaves there: *loose* ground is flat –
the other's clods and stones stand out of it and its hollows fill up –, *firm* ground stands out, *made* ground
(asphalt, concrete) keeps its painted edge, with loose ground drifting over it. At level 0 or 1 height and noise count
nothing: ground painted fully, further than ``REACH`` from the edge of the paint, is that ground alone.
"""

from __future__ import annotations

import os

import numpy as np

from . import terrain as T

PREFIX = "ground:"
VERSION = 3                 # raise when a look's numbers change: the node groups are made again (``group``)

# Each kind: ``swatch`` = the tile picture's mean colour, ``roughness``, ``tile`` = how many metres its pictures span,
# ``relief`` = the metres between the lowest and the highest of its height picture. The pictures (``TILES``) are made by
# ``tools/make_ground_tiles.py`` from numbers: nobody else's photo.
_LOOKS = {
    "grass": dict(swatch=(0.090, 0.109, 0.033), roughness=0.90, tile=2.6, relief=0.011),
    "gravel": dict(swatch=(0.199, 0.183, 0.159), roughness=0.90, tile=2.6, relief=0.030),
    "sand": dict(swatch=(0.375, 0.265, 0.151), roughness=0.92, tile=3.2, relief=0.030),
    "asphalt": dict(swatch=(0.049, 0.049, 0.050), roughness=0.80, tile=2.0, relief=0.004),
    "concrete": dict(swatch=(0.360, 0.351, 0.327), roughness=0.85, tile=4.0, relief=0.003),
    "rock": dict(swatch=(0.210, 0.193, 0.174), roughness=0.85, tile=4.0, relief=0.160, upright=True),
    "mud": dict(swatch=(0.083, 0.056, 0.036), roughness=0.50, tile=3.2, relief=0.050),
    "snow": dict(swatch=(0.836, 0.855, 0.888), roughness=0.60, tile=4.0, relief=0.040),
}
TILES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ground")
TILE_PIXELS = 1024
SLOPE = 0.16                # the steepest slope a height picture holds (height per pixel; its green and blue)
GRAINS_TILE = 2.6           # m: the picture of single grains and small heaps (``grains_height.jpg``)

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
    return {"id": look_id, "upright": False, **_LOOKS[kind_of(look_id)]}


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


def picture(look_id: str, what: str) -> str:
    """The path of a look's tile picture: ``what`` = "colour" or "height"."""
    return os.path.join(TILES, f"{kind_of(look_id)}_{what}.jpg")


def key(look_id: str) -> str:
    """What the look's node group is made from, as text: a group whose key differs is made again."""
    lk = look(look_id)
    return f"v{VERSION} " + repr(sorted(lk.items()))


# ------------------------------------------------------------------------------- where two grounds meet (task 0800)

REACH = 3.0                 # m: how far one ground can show past the painted line
KEEP = 0.15                 # the share of a level that is the paint itself (a narrow painted path stays one)
BLEND = 0.42                # the thin layer: grounds closer than this show through each other
FRAY = 2.0                  # how much the slow noise counts: the border is wide here and narrow there (its spread ~0.1)
FRAY_SIZE = 2.6             # m: its shapes – the metres only; the decimetres and centimetres are the grounds' own
FRAY_DETAIL = 2.0
FRAY_ROUGH = 0.5
GRAIN = 0.80                # single grains and small heaps: how much higher loose ground stands there
TINT = 0.55                 # how much of each other's colour two grounds take on where they meet
THICK = 0.022               # m: how thick loose ground lies where it is closed (its edge catches the light)
MADE_EDGE = 0.03            # made ground: half the soft step of its edge, as a share
MADE_FRAY = 0.25            # … and how much the noise wears it
MADE_LEVEL = 0.44           # how high loose ground must come to lie on made ground (over BLEND: none at level 0) …
MADE_CALM = 0.45            # … how much of the noise it loses there …
MADE_LIFT = 0.20            # … and how much higher it lies: it covers the painted edge, then thins out
PURE = 1e-5                 # a level this close to 1 (the others together this close to 0) is one ground alone

GROUP = {"sand": "loose", "gravel": "loose", "mud": "loose", "snow": "loose", "grass": "firm", "rock": "firm",
         "asphalt": "made", "concrete": "made"}
# how much a kind's own height counts at a border: loose ground lies level, stones and clods stand out
_RISE = {"sand": 0.35, "snow": 0.30, "mud": 0.80, "gravel": 0.90, "grass": 1.70, "rock": 1.70, "asphalt": 0.0,
         "concrete": 0.0}


def group_of(kind: str) -> str:
    """"loose", "firm" or "made" – how a kind behaves where it meets another ground."""
    return GROUP.get(kind, "firm")


def rise(kind: str) -> float:
    """How much a kind's own height counts where it meets another ground."""
    return _RISE.get(kind, 0.6)


def fray_direction(slot: int) -> tuple:
    """Slot ``slot``'s direction in the noise's three channels (the corners of a cube): any two slots differ, so one
    noise frays every pair of grounds."""
    s = 3 ** -0.5
    return (s if slot & 1 else -s, s if slot & 2 else -s, s if slot & 4 else -s)


def reach_points(step: float) -> int:
    """``REACH`` in points of a terrain ``step`` metres fine (at least 1)."""
    return max(1, int(round(REACH / float(step))))


def _spread(n: int) -> list:
    """The spread's weights at -n … n points (a smooth hill that is 0 one point further), adding up to 1."""
    w = [(1.0 - (i / (n + 1.0)) ** 2) ** 2 for i in range(-n, n + 1)]
    s = sum(w)
    return [x / s for x in w]


def levels(shares: np.ndarray, win, kinds, step: float) -> np.ndarray:
    """The levels (slots, rows, columns; float32) of the window ``win`` = (rows, columns) of a terrain's drawn
    ``shares`` (slots, all rows, all columns). A made ground's level is its share as painted; another's is its share
    mixed with the same share spread ``REACH`` metres round. Each point's number depends on the paint round it alone,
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
        v[v < PURE] = 0.0
        v[v > 1.0 - PURE] = 1.0
        out[k] = v
    return out


def alone(level: np.ndarray) -> np.ndarray:
    """Which points of ``levels`` (slots, …) hold one ground alone (True)."""
    return level.max(axis=0) >= 1.0 - PURE if len(level) < 2 else \
        (level.max(axis=0) >= 1.0 - PURE) & (level.sum(axis=0) <= 1.0 + 2 * PURE)


def heights(level, h, noise, kinds, grain=0.0) -> list:
    """Plain numbers of what the shader works out at one point: how high each slot stands, from its ``level``, its
    ground's own height ``h`` (0 … 1), the noise's three channels (0 … 1, middle 0.5) and the ``grain`` there (0 … 1)."""
    fr = [FRAY * sum(d * (c - 0.5) for d, c in zip(fray_direction(k), noise)) for k in range(len(kinds))]
    made = 0.0
    m = [0.0] * len(kinds)
    for k, kind in enumerate(kinds):
        if group_of(kind) == "made":
            x = (level[k] + MADE_FRAY * (noise[0] - 0.5) * _mid(level[k]) - 0.5 + MADE_EDGE) / (2 * MADE_EDGE)
            m[k] = min(1.0, max(0.0, x))
            made = min(1.0, made + m[k])
    out = []
    for k, kind in enumerate(kinds):
        if group_of(kind) == "made":
            out.append(m[k] * (1.0 + MADE_LEVEL) - 1.0)
            continue
        n = rise(kind) * (h[k] - 0.5) + fr[k]
        if group_of(kind) == "loose":
            n += GRAIN * grain
            n += made * (MADE_LIFT - MADE_CALM * n)
        b = level[k] + _mid(level[k]) * n - (level[k] < PURE)
        out.append(b - 2.0 * made if group_of(kind) == "firm" else b)
    return out


def _mid(v: float) -> float:
    return 4.0 * v * (1.0 - v)


def shown(stand) -> list:
    """How much of each slot shows (adding up to 1) from how high each stands (``heights``)."""
    top = max(stand)
    w = [max(0.0, b - top + BLEND) for b in stand]
    s = sum(w)
    return [x / s for x in w]
