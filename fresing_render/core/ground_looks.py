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

import numpy as np

from . import terrain as T

PREFIX = "ground:"
VERSION = 2                 # raise when a look's numbers change: the node groups are made again (``group``)

# kind: (colour a, colour b, roughness, pattern size m, bump strength, pattern)
_LOOKS = {
    "grass": ((0.080, 0.160, 0.035), (0.160, 0.220, 0.060), 0.85, 1.5, 0.25, "noise"),
    "gravel": ((0.300, 0.280, 0.250), (0.450, 0.430, 0.400), 0.90, 0.08, 0.50, "voronoi"),
    "sand": ((0.550, 0.470, 0.330), (0.660, 0.580, 0.420), 0.90, 0.6, 0.15, "noise"),
    "asphalt": ((0.045, 0.047, 0.050), (0.090, 0.090, 0.095), 0.75, 0.05, 0.15, "noise"),
    "concrete": ((0.420, 0.410, 0.390), (0.550, 0.540, 0.510), 0.85, 0.8, 0.08, "noise"),
    "rock": ((0.220, 0.200, 0.180), (0.380, 0.350, 0.320), 0.80, 0.5, 0.60, "voronoi"),
    "mud": ((0.100, 0.070, 0.045), (0.170, 0.120, 0.080), 0.45, 0.7, 0.30, "noise"),
    "snow": ((0.800, 0.820, 0.860), (0.920, 0.930, 0.950), 0.60, 1.0, 0.10, "noise"),
}

IDS: tuple = tuple(PREFIX + k for k in T.KINDS)
PATTERNS = ("noise", "voronoi")


def known(look_id) -> bool:
    """``look_id`` is one of the app's ground looks."""
    return look_id in IDS


def kind_of(look_id: str) -> str:
    """The ground kind a look id names ("ground:gravel" -> "gravel"); a ValueError for any other id."""
    if not known(look_id):
        raise ValueError(f"'{look_id}' is not one of the app's ground looks")
    return look_id[len(PREFIX):]


def look(look_id: str) -> dict:
    """A look's settings: ``a`` / ``b`` (linear RGB the pattern mixes between), ``roughness``, ``scale`` (the
    pattern's size in metres), ``bump`` (strength), ``pattern`` ("noise" | "voronoi"). A copy: change it freely."""
    a, b, rough, scale, bump, pattern = _LOOKS[kind_of(look_id)]
    return {"id": look_id, "a": tuple(a), "b": tuple(b), "roughness": float(rough), "scale": float(scale),
            "bump": float(bump), "pattern": pattern}


def swatch(look_id: str) -> tuple:
    """The look's swatch colour (linear RGB): the middle of its two colours."""
    lk = look(look_id)
    return tuple((x + y) / 2 for x, y in zip(lk["a"], lk["b"]))


def name(look_id: str) -> str:
    """What the look is called ("Gravel")."""
    return T.KINDS[kind_of(look_id)].words


def for_kind(kind: str) -> str:
    """The app's look of a ground kind ("gravel" -> "ground:gravel")."""
    if kind not in T.KINDS:
        raise ValueError(f"There is no ground kind '{kind}'")
    return PREFIX + kind


def key(look_id: str) -> str:
    """What the look's node group is made from, as text: a group whose key differs is made again."""
    lk = look(look_id)
    return f"v{VERSION} " + repr(sorted(lk.items()))


# ------------------------------------------------------------------------------- where two grounds meet (task 0800)

REACH = 2.5                 # m: how far one ground can show past the painted line
KEEP = 0.20                 # the share of a level that is the paint itself (a narrow painted path stays one)
BLEND = 0.34                # two grounds closer than this mix; further apart the higher one alone shows
FRAY = 5.2                  # how much the frayed noise counts (the noise's own spread is about 0.1)
FRAY_SIZE = 1.6             # m: its largest shapes …
FRAY_DETAIL = 6.0           # … and how often they halve: 1.6 m, 0.8 m … 2.5 cm (metres, decimetres, centimetres)
FRAY_ROUGH = 0.78           # … and how much of each step is left in the next
MADE_EDGE = 0.03            # made ground: half the soft step of its edge, as a share
MADE_FRAY = 0.25            # … and how much the noise wears it
MADE_LEVEL = 0.44           # how high loose ground must come to lie on made ground (over BLEND: none at level 0) …
MADE_CALM = 0.45            # … how much of the noise it loses there …
MADE_LIFT = 0.20            # … and how much higher it lies: it covers the painted edge, then thins out
PURE = 1e-5                 # a level this close to 1 (the others together this close to 0) is one ground alone

GROUP = {"sand": "loose", "gravel": "loose", "mud": "loose", "snow": "loose", "grass": "firm", "rock": "firm",
         "asphalt": "made", "concrete": "made"}
# how much a kind's own height counts at a border: loose ground lies level, stones and clods stand out
_RISE = {"sand": 0.12, "snow": 0.10, "mud": 0.45, "gravel": 0.55, "grass": 0.70, "rock": 0.90, "asphalt": 0.0,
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


def heights(level, h, noise, kinds) -> list:
    """Plain numbers of what the shader works out at one point: how high each slot stands, from its ``level``, its
    ground's own height ``h`` (0 … 1) and the noise's three channels (0 … 1, middle 0.5)."""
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
