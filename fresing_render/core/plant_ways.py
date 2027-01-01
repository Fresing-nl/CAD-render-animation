"""Ways a plant can grow (task 0818a): palm · umbrella · column · hanging · tiers (cedar) · thick trunk · stems from one
foot · stilt roots · cactus · rosette · dead · blades · whorls (spruce, fir, larch) · pollard · shrub (task 0818b). A kind
of plant is a row of numbers in ``core/plant_sets/``; this file grows it. Pure Python + NumPy on ``core/plant_shapes.py``'s helpers (0814): wood that forks, twigs on it, every leaf
on a twig – never loose in the air.

``grow(way, numbers, seed, lod)`` → a ``MeshBuf`` in metres at the plant's own height. ``numbers`` = what differs from
the way's own (``WAYS[way]``); a number no way knows is refused. The four versions are ONE plant: the same random numbers
are drawn whatever the version, then fewer and larger leaves are kept. **What a shape may cost is held here** (``MOST``):
the leaves share what the wood and twigs leave over; numbers that still cost more are refused in words.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from . import plant_shapes as P
from .plant_shapes import MeshBuf, _unit, tube

MOST = {"DETAILED": 100_000, "LIGHT": 30_000, "FAR": P.FAR_MAX, "VIEW": P.VIEW_MAX}     # triangles of a shape at most
AIM = {"DETAILED": 88_000, "LIGHT": 27_500, "FAR": 1_350}                               # what the leaves fill it up to
LIGHT_SHARE = 0.40                # of the near version's leaves the light one keeps at most


@dataclass(frozen=True)
class Crown:
    """A tree or large bush: wood grown to the points of a crown, twigs on it, leaves on the twigs. m at its own height."""
    height: float = 12.0
    radius: float = 5.0           # of its crown
    base: float = 3.0             # where the crown starts
    form: str = "round"           # round | full (dense, no holes) | flat (umbrella) | column | tiers – where its lumps of leaves lie
    widest: float = 0.42          # round: where along the crown it is widest (0 = its foot, 1 = its top)
    top: float = 0.55             # round / column: how pointed the top is (0.5 round, 1 a cone)
    dome: float = 0.6             # flat: m its edge lies lower than its middle
    lumps: int = 32
    lump: float = 1.6             # m, a lump's radius
    flat: float = 0.7             # a lump's height, a share of its width
    points: int = 900
    leader: float = 0.45          # how far up the crown the trunk runs on
    near: float = 0.42            # small: branches run along each other · large: each its own way up from the trunk
    trunk: float = 0.20           # the trunk's radius at breast height
    flare: float = 0.75           # how much wider at its foot
    wobble: float = 0.16          # m off straight
    lean: float = 0.0             # m the top stands beside the foot
    stems: int = 1                # from one foot
    spread: float = 0.0           # m the stems' tops stand apart
    ribs: int = 0                 # folds round a thick trunk (or buttress roots)
    fold: float = 0.0             # their depth, a share of the radius at the foot
    fold_up: float = 3.0          # m: how high they go
    neck: float = 0.85            # thick trunk: its radius at the top, a share
    roots: int = 0                # stilt roots
    root_high: float = 2.0        # m, where the highest leaves the trunk
    fins: int = 0                 # buttress roots: upright boards from the trunk to the ground …
    fin_high: float = 3.0         # … how high they leave it (m) …
    fin_out: float = 2.2          # … and how far from its middle they end (m)
    limb: float = 1.0             # branches x this thick
    tip: float = 0.0055           # m, the thinnest wood's radius
    twigs: int = 4000
    twig: tuple = (0.22, 0.46)    # their length
    up: float = 0.25              # how much they turn up
    bend: float = 0.12            # how much they hang
    hang: int = 0                 # long hanging twigs …
    curtain: int = 6              # … about this many from one branch end
    hang_long: tuple = (2.0, 4.0)
    leaves: str = "leaf"          # leaf | needle | none
    per: int = 10                 # on a twig
    leaf: float = 0.12            # its length (leaflets drawn as one leaf: the leaf's)
    wide: float = 0.5
    outline: str = "oval"         # P.OUTLINES
    face: float = 0.85            # how much they turn to the light
    droop: float = 0.25
    stand: float = 0.8            # needles: how much they lie along the twig
    far: float = 1.13             # the far version's few leaves are this much larger again (a test holds how full it looks)
    bark: str = "bark"
    bark_top: str = ""            # another bark above ``bark_from`` m
    bark_from: float = 4.0
    mat: str = "leaf_oak"
    wind: float = 0.0             # m the sea wind pushed its top to one side (+x); its windward side is shorn
    mat_b: str = ""               # a second colour (berries, flowers) …
    part_b: float = 0.0           # … on this share of its twigs


@dataclass(frozen=True)
class Whorls:
    """A conifer that keeps its trunk to the top: rings of branches, longest below, side twigs in a flat fan on each."""
    height: float = 17.0
    radius: float = 3.3           # the lowest branches' reach
    base: float = 0.9             # where they start
    top: float = 0.80             # the outline: 1 = a cone, less = fuller, more = hollow
    trunk: float = 0.19
    flare: float = 0.8
    step: float = 0.50            # m between two rings at the foot …
    close: float = 0.55           # … and at the top, a share of that
    arms: int = 6                 # branches in a ring
    uneven: float = 0.15          # how much their lengths differ
    gaps: float = 0.05            # share of branches broken short
    low: float = -0.30            # how steep the lowest leave the trunk (below 0: they hang) …
    lift: float = 0.75            # … and the highest
    sag: float = 0.34             # how much a branch sags in its middle
    tip: float = 0.26             # how much its end turns up again
    limb: float = 0.034           # m, the thickest branch's radius
    twigs: int = 4200
    side: float = 0.36            # a side twig's length, a share of its branch
    hang: float = 0.45            # how much the side twigs hang
    per: int = 9                  # needle shoots on a twig
    leaf: float = 0.20            # a shoot's length
    wide: float = 0.15
    stand: float = 0.9            # how much they lie along the twig
    far: float = 1.10
    bark: str = "bark"
    mat: str = "needles_spruce"


@dataclass(frozen=True)
class Pollard:
    """A trunk cut off at the same height every few years: a thick head with long straight shoots."""
    height: float = 5.6
    radius: float = 2.3
    head: float = 2.1             # m, where it is cut
    trunk: float = 0.27
    knob: float = 0.42            # the head's radius
    lean: float = 0.25
    shoots: int = 58
    shoot: float = 0.022          # their radius at the head
    twigs: int = 2300
    twig: tuple = (0.16, 0.42)
    per: int = 13
    leaf: float = 0.115
    wide: float = 0.24
    far: float = 1.10
    bark: str = "bark"
    bark_top: str = "bark"
    mat: str = "leaf_willow"


@dataclass(frozen=True)
class Shrub:
    """Many stems from one foot, leaves to the ground (``plant_shapes.Bush``, grown at 1.4 m and drawn at any height)."""
    height: float = 1.4
    radius: float = 0.9
    foot: float = 0.75            # its radius at the ground, a share
    middle: float = 0.45          # the height of its widest place, a share
    stems: int = 11
    feet: float = 0.11            # how far apart its stems stand, a share of the radius (a mat of heather: 0.8)
    points: int = 420
    twigs: int = 1100
    twig: tuple = (0.09, 0.20)    # m at 1.4 m high, as its leaves
    up: float = 0.4
    per: int = 9
    leaf: float = 0.055
    wide: float = 0.5
    outline: str = "oval"         # P.OUTLINES or "needle"
    lumpy: float = 0.26
    bark: str = "bark"
    mat: str = "leaf_hawthorn"
    mat_b: str = ""               # berries, flowers: on a share of its twigs, at their ends
    part_b: float = 0.0


@dataclass(frozen=True)
class Palm:
    """One stem without branches and a crown of fronds."""
    height: float = 14.0          # to the crown's heart
    trunk: float = 0.16           # its radius
    foot: float = 1.5             # x that at the ground
    lean: float = 2.5             # m its top stands beside its foot
    rings: float = 0.16           # m between the leaf scars
    fronds: int = 24
    frond: float = 4.8            # m long
    stalk: float = 0.14           # share of the frond without leaflets
    lift: float = 80.0            # degrees the youngest stand up
    low: float = -35.0            # degrees the oldest hang
    sag: float = 0.42             # how much a frond bends down over its length
    leaflets: int = 74            # on each side
    leaflet: float = 0.85         # m, the longest
    wide: float = 0.05            # m
    sweep: float = 0.75           # how far the leaflets point along the frond
    hang: float = 0.55            # how much they hang
    fan: bool = False             # a fan palm: the leaflets all from the stalk's end
    blade: float = 0.45           # … and this share of the frond long
    shaft: float = 0.0            # m of smooth green stem right under the crown (a royal palm's) …
    shaft_mat: str = "culm_bamboo"    # … and its look
    dead: int = 2                 # dry fronds hanging against the stem, at most
    skirt: int = 0                # dry fronds that stay on the stem below the crown, every one hanging …
    skirt_long: float = 2.0       # … over this many m of it
    stems: int = 1                # from one foot (a banana's shoots), each its own size …
    spread: float = 0.5           # … standing this far apart (m)
    far: float = 0.76             # the far version's few leaflets x this wide
    fruit: int = 6                # nuts or bunches under the crown
    fruit_size: float = 0.13
    bark: str = "bark_palm"
    mat: str = "leaf_palm"
    fruit_mat: str = "leaf_palm"


@dataclass(frozen=True)
class Culms:
    """Many jointed stems from one foot (bamboo)."""
    height: float = 14.0
    stems: int = 18
    radius: float = 1.3           # of the clump at the ground
    thick: float = 0.055          # a stem's radius
    joint: float = 0.42           # m between its joints
    arch: float = 2.2             # m its top leans out
    clear: float = 0.35           # share of the stem without leaves
    twigs: int = 2000
    twig: tuple = (0.5, 1.3)
    per: int = 12
    leaf: float = 0.15
    wide: float = 0.17
    bark: str = "culm_bamboo"
    mat: str = "leaf_bamboo"


@dataclass(frozen=True)
class Cactus:
    """A ribbed column with arms."""
    height: float = 8.0
    trunk: float = 0.24           # its radius
    ribs: int = 18
    fold: float = 0.10
    arms: int = 4
    arm_from: float = 0.34        # share of the height where the lowest leaves
    arm_out: float = 0.75         # m the arms stand off
    arm: float = 0.72             # their thickness, x the trunk's
    mat: str = "skin_cactus"


@dataclass(frozen=True)
class Rosette:
    """Leaves from one point near the ground: agave, aloe, low cushions."""
    height: float = 1.3
    leaves: int = 34
    leaf: float = 1.25            # m long
    wide: float = 0.20
    thick: float = 0.055
    lift: float = 84.0            # degrees the inner leaves stand up
    low: float = 14.0             # degrees the outer ones
    curl: float = 0.10            # how much they bend back
    mat: str = "skin_agave"


@dataclass(frozen=True)
class Blades:
    """A clump of grass (``plant_shapes.Clump``)."""
    height: float = 0.28
    blades: int = 14
    tall: float = 1.0
    spread: float = 0.09
    lean: float = 0.42
    wide: float = 0.0043
    stalks: int = 0
    dry: float = 0.0
    head: float = 1.0             # its seed heads x this large (a reed's plume)
    mat: str = "grass_blade"


WAYS = {
    "tree": Crown(),
    "palm": Palm(),
    "umbrella": Crown(height=9.0, radius=5.4, base=5.6, form="flat", lumps=64, lump=0.95, flat=0.30, points=1100, leader=0.0,
                      near=0.62, trunk=0.17, stems=2, spread=2.2, wobble=0.22, limb=1.35, twigs=5200, twig=(0.14, 0.34),
                      up=0.5, per=13, leaf=0.098, wide=0.46, outline="narrow", face=1.2, droop=0.1),
    "column": Crown(height=14.0, radius=1.25, base=0.30, form="column", widest=0.30, top=0.95, lumps=95, lump=0.42, flat=1.8,
                    points=1200, leader=0.96, near=0.9, trunk=0.15, wobble=0.04, twigs=6000, twig=(0.18, 0.36), up=1.7,
                    leaves="needle", per=15, leaf=0.115, wide=0.19, stand=1.5, far=0.97),
    "hanging": Crown(height=11.0, radius=3.9, base=3.2, widest=0.62, top=0.5, lumps=26, lump=1.35, points=620, leader=0.35,
                     trunk=0.34, twigs=500, twig=(0.3, 0.7), up=0.1, bend=0.5, hang=620, curtain=6, hang_long=(4.0, 8.5), per=44,
                     leaf=0.23, wide=0.20, outline="narrow", droop=2.4, face=0.4, far=1.10),
    "tiers": Crown(height=15.0, radius=6.0, base=2.2, form="tiers", top=0.62, lumps=110, lump=1.6, flat=0.23, points=1700,
                   leader=0.97, near=0.16, trunk=0.42, wobble=0.10, limb=1.5, twigs=6500, twig=(0.16, 0.36), up=0.7,
                   leaves="needle", per=17, leaf=0.145, wide=0.135, stand=0.45, far=1.14),
    "thick": Crown(height=13.0, radius=6.6, base=6.8, widest=0.55, top=0.5, lumps=22, lump=1.15, points=420, leader=0.0,
                   near=0.55, trunk=1.55, flare=0.10, wobble=0.10, ribs=9, fold=0.09, fold_up=7.0, neck=0.42, limb=3.4,
                   tip=0.009, twigs=2300, twig=(0.18, 0.40), per=9, leaf=0.15, wide=0.62),
    "stems": Crown(height=6.5, radius=3.0, base=1.7, widest=0.45, top=0.5, lumps=26, lump=0.85, points=760, leader=0.10,
                   trunk=0.13, flare=1.1, wobble=0.24, stems=3, spread=1.5, twigs=3600, twig=(0.16, 0.36), up=0.5, per=13,
                   leaf=0.075, wide=0.26, outline="narrow", face=0.6, far=1.17),
    "culms": Culms(),
    "stilts": Crown(height=8.0, radius=3.4, base=3.1, widest=0.5, top=0.5, lumps=28, lump=0.95, points=620, leader=0.5,
                    trunk=0.11, flare=0.0, wobble=0.18, roots=20, root_high=2.3, twigs=2900, twig=(0.16, 0.36), up=0.7, per=8,
                    leaf=0.125, wide=0.50),
    "cactus": Cactus(),
    "rosette": Rosette(),
    "dead": Crown(height=9.0, radius=3.4, base=2.8, lumps=20, lump=1.0, points=190, leader=0.72, trunk=0.19, wobble=0.22,
                  near=0.5, tip=0.009, twigs=420, twig=(0.2, 0.6), leaves="none", bark="bark_dead"),
    "blades": Blades(),
    "whorls": Whorls(),
    "pollard": Pollard(),
    "shrub": Shrub(),
}
FORMS = ("round", "full", "flat", "column", "tiers")


class WayError(ValueError):
    """A way or a number that does not exist, in words."""


CLOSE: dict = {}                  # task 0918: way of growing, or one plant's id -> fn(its numbers, seed) -> MeshBuf, the plant
#                                   from very near (≤ 600,000 triangles): the same seed gives the same stem and limbs


def numbers(way: str, own: dict | None = None):
    """The way's numbers with a plant's own ones put in."""
    if way not in WAYS:
        raise WayError(f"There is no way of growing '{way}' (there are: {', '.join(WAYS)})")
    base = WAYS[way]
    bad = sorted(set(own or {}) - set(base.__dataclass_fields__))
    if bad:
        raise WayError(f"The way '{way}' has no number '{bad[0]}'")
    for k, v in (own or {}).items():
        wrong = _wrong(k, v, getattr(base, k))
        if wrong:
            raise WayError(f"The way '{way}': {k} {wrong}")
    return replace(base, **(own or {}))


_WORDS = {"form": FORMS, "leaves": ("leaf", "needle", "none"), "outline": (*P.OUTLINES, "needle")}
_ABOVE_0 = ("height", "trunk", "radius", "thick", "joint", "rings", "frond", "leaf", "wide", "lump", "flat", "tip", "twig",
            "limb", "arm", "step", "knob", "head", "shoot")
_LEAST = {"top": 0.05, "base": 0.05, "fold_up": 0.05, "root_high": 0.1, "near": 0.05, "neck": 0.05, "foot": 0.05, "middle": 0.05, "close": 0.2,
          "feet": 0.02, "side": 0.05}
_AT_LEAST = {"stems": 1, "points": 20, "lumps": 1, "fronds": 1, "leaflets": 2, "blades": 1, "leaves": 1, "twigs": 1, "per": 1,
             "arms": 0, "shoots": 1}
_COUNT = {"points": 5_000, "twigs": 40_000, "hang": 5_000}
_FREE = ("lean", "low", "droop", "bend", "up", "sag", "curl", "wobble", "face", "stand", "hang", "lift", "tip")   # below 0 means something
COUNT_MOST = 400                  # of anything else on one plant


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _wrong(k: str, v, like) -> str:
    """What is wrong with a number of a way, in words ("" = nothing). ``like``: the way's own value."""
    if isinstance(like, bool):
        return "" if isinstance(v, bool) else "is yes or no"
    if isinstance(like, str):
        if k in _WORDS and isinstance(like, str) and v not in _WORDS[k]:
            return f"is one of {', '.join(_WORDS[k])}, not {v!r}"
        return "" if isinstance(v, str) else "is a word"
    if isinstance(like, tuple):
        ok = isinstance(v, (tuple, list)) and len(v) == 2 and all(map(_num, v)) and 0 < v[0] <= v[1] <= 100
        return "" if ok else "is (least, most) in m"
    if isinstance(like, int):
        least = _AT_LEAST.get(k, 0)
        most = _COUNT.get(k, COUNT_MOST)
        ok = isinstance(v, int) and not isinstance(v, bool) and least <= v <= most
        return "" if ok else f"is a whole number from {least} to {most:,}, not {v!r}"
    if not _num(v) or abs(v) > 1000:
        return f"is a number, not {v!r}"
    if k in _LEAST and v < _LEAST[k]:
        return f"is at least {_LEAST[k]:g}"
    if k in _ABOVE_0 and v <= 0:
        return "is above 0"
    return "is not below 0" if v < 0 and k not in _FREE else ""


def grow(way: str, own: dict | None = None, seed: int = 1, lod: str = "DETAILED") -> MeshBuf:
    """One shape: the plant ``seed`` of these numbers in version ``lod``. (``core/plant_close.py`` grows its close-up form from the
    very same numbers.)"""
    if lod not in P.LODS:
        raise WayError(f"A shape's version is one of {', '.join(P.LODS)}, not '{lod}'")
    n = numbers(way, own)
    if isinstance(n, Cactus) and n.ribs < 3:
        raise WayError(f"The way '{way}': ribs is a whole number from 3")
    if isinstance(n, Whorls) and n.arms < 2:
        raise WayError(f"The way '{way}': arms is a whole number from 2")
    if isinstance(n, Pollard) and n.head >= 0.8 * n.height:
        raise WayError(f"The way '{way}': head (where it is cut) lies under the plant's height")
    if isinstance(n, Crown) and n.outline == "needle":
        raise WayError(f"The way '{way}': outline is one of {', '.join(P.OUTLINES)}; needles are leaves = needle")
    if isinstance(n, (Crown, Whorls)) and n.base >= 0.9 * n.height:
        raise WayError(f"The way '{way}': base (where the crown starts) lies under the plant's height")
    b = MAKERS[type(n)](n, int(seed), lod)
    if b.tris > MOST[lod]:
        raise WayError(f"The way '{way}' with these numbers costs {b.tris:,} triangles in version {lod}, at most "
                       f"{MOST[lod]:,}: fewer twigs, stems, fronds or leaves")
    return b


# ---------------------------------------------------------------------------------------------- pieces


def _shares(b: MeshBuf, lod: str, leaves: int, tris: float) -> float:
    """The share of ``leaves`` (``tris`` triangles each) this version draws: what the wood and twigs in ``b`` leave over
    – and in the light version never more than a part of the near one's."""
    if leaves <= 0:
        return 0.0
    share = max(AIM[lod] - b.tris, 0.12 * AIM[lod]) / (leaves * tris)
    return min(1.0, share if lod != "LIGHT" else min(share, LIGHT_SHARE))


def ribbed(b: MeshBuf, pts, radii, ribs: int, fold, sides: int, mat: str, phase: float = 0.0, uneven: float = 0.0):
    """A thick round body along ``pts`` with ``ribs`` folds ``fold`` (a share of the radius, per point) deep. Each face
    carries where it lies: 1 on a rib, 0 in a fold."""
    pts, radii = np.asarray(pts, float), np.asarray(radii, float)
    fold = np.broadcast_to(np.asarray(fold, float), radii.shape)
    ang = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    wave = np.cos(ribs * ang + phase)
    if uneven:
        wave = 0.65 * wave + uneven * np.cos((ribs - 4) * ang + 1.7 * phase + 0.6)
    d = np.gradient(pts, axis=0)
    d = _unit(d)
    # frames carried along (no jump where the body bends from upright to level)
    s = np.empty_like(pts)
    a = np.array((1.0, 0.0, 0.0)) if abs(d[0][0]) < 0.9 else np.array((0.0, 1.0, 0.0))
    for i in range(len(pts)):
        a = a - d[i] * float((a * d[i]).sum())
        a = a / max(float(np.linalg.norm(a)), 1e-9)
        s[i] = a
    q = np.cross(d, s)
    r = radii[:, None] * (1.0 + fold[:, None] * wave[None])
    V = pts[:, None] + r[:, :, None] * (np.cos(ang)[None, :, None] * s[:, None] + np.sin(ang)[None, :, None] * q[:, None])
    k = len(pts)
    j, i = np.meshgrid(np.arange(k - 1), np.arange(sides), indexing="ij")
    i2 = (i + 1) % sides
    F = np.stack([j * sides + i, j * sides + i2, (j + 1) * sides + i2, (j + 1) * sides + i], 2).reshape(-1, 4)
    u = np.tile(0.5 + 0.25 * (wave + np.roll(wave, -1)), k - 1)
    base = b.add(np.concatenate([V.reshape(-1, 3), pts[-1:]]), F, mat, np.clip(u, 0.0, 1.0))
    i = np.arange(sides)
    b.faces(np.stack([(k - 1) * sides + i, (k - 1) * sides + (i + 1) % sides, np.full(sides, k * sides)], 1), mat, base)


def _bow(a, c, rise: float, n: int):
    """``n`` points from ``a`` to ``c``, bowed up by ``rise`` in the middle."""
    t = np.linspace(0.0, 1.0, n)[:, None]
    return a + (c - a) * t + np.array((0.0, 0.0, 4.0 * rise)) * t * (1 - t)


# ---------------------------------------------------------------------------------------------- trees


def _place(n: Crown, rng, H: float, top):
    """A function of a lump's number → the lump's middle, by the crown's form."""
    crown = H - n.base
    turn = rng.uniform(0, 6.28)
    order = rng.permutation(n.lumps)

    def profile(s):
        if s < n.widest:
            return 0.45 + 0.55 * math.sin(0.5 * math.pi * s / n.widest)
        return max(1.0 - ((s - n.widest) / (1.0 - n.widest)) ** (1.0 / n.top), 0.0) ** n.top

    def round_(j):
        s = ((order[j] + rng.uniform(0.2, 0.8)) / n.lumps) ** 0.85
        r = max(n.radius * profile(s) - n.lump * 0.95, 0.05) * (1.0 if rng.random() < 0.72 else rng.uniform(0.3, 0.8))
        a = turn + j * 2.39996 + rng.normal(0, 0.25)
        x = s * top
        return (x[0] + math.cos(a) * r, x[1] + math.sin(a) * r, n.base + n.lump * n.flat * 0.6
                + s * (crown - n.lump * n.flat * 1.5))

    # full: a dense crown – its lumps spread evenly over the whole outline, a quarter of them inside so no sky shows
    outer = max(int(n.lumps * 0.76), 1)
    grid = np.linspace(0.0, 1.0, 101)
    area = np.cumsum(np.array([profile(g) for g in grid]) + 0.12)

    def full(j):
        inside = j >= outer
        k, m = (j - outer, n.lumps - outer) if inside else (j, outer)
        s = float(np.interp((k + rng.uniform(0.3, 0.7)) / m * area[-1], area, grid))
        r = max(n.radius * profile(s) - n.lump * 0.85, 0.05) * (rng.uniform(0.30, 0.55) if inside else rng.uniform(0.90, 1.04))
        if inside:
            s = 0.12 + 0.72 * s
        a = turn + k * 2.39996 + (1.0 if inside else 0.0) + rng.normal(0, 0.12)
        return (s * top[0] + math.cos(a) * r, s * top[1] + math.sin(a) * r, n.base + n.lump * n.flat * 0.6
                + s * (crown - n.lump * n.flat * 1.5))

    def flat(j):
        r = max(n.radius - n.lump * 0.9, 0.1) * math.sqrt((j + 0.5) / n.lumps) * rng.uniform(0.9, 1.05)
        a = turn + j * 2.39996 + rng.normal(0, 0.2)
        thick = max(crown - n.dome - 2 * n.lump * n.flat, 0.0)
        return (top[0] + math.cos(a) * r, top[1] + math.sin(a) * r, H - n.lump * n.flat - n.dome * (r / n.radius) ** 2
                - thick * rng.random() ** 2)

    def column(j):
        s = (order[j] + rng.uniform(0.2, 0.8)) / n.lumps
        r = max(n.radius * profile(s) - n.lump * 0.8, 0.02) * rng.uniform(0.72, 1.06)
        a = turn + j * 2.39996 + rng.normal(0, 0.25)
        return (s * top[0] + math.cos(a) * r, s * top[1] + math.sin(a) * r, n.base + n.lump * 0.7
                + s * (crown - n.lump * n.flat * 1.1))
    floors = max(int(round(crown / (n.lump * 1.05))), 3)
    lift = rng.normal(0, 0.10, floors)

    def tiers(j):
        f = j % floors
        s = f / (floors - 1)
        out = n.radius * (1.0 - s ** 1.6 * n.top) * (0.72 if f == 0 else 1.0)
        r = max(out - n.lump * 0.7, 0.0) * math.sqrt(rng.uniform(0.10, 1.0)) * rng.uniform(0.85, 1.12)
        a = turn + f * 1.9 + (j // floors) * 2.39996 + rng.normal(0, 0.2)
        return (s * top[0] + math.cos(a) * r, s * top[1] + math.sin(a) * r, n.base + 0.3 + s * (crown - 0.65) + lift[f]
                + rng.normal(0, 0.16) + 0.10 * r - 0.022 * r * r)
    if n.form not in FORMS:
        raise WayError(f"A crown's form is one of {', '.join(FORMS)}, not '{n.form}'")
    return {"round": round_, "full": full, "flat": flat, "column": column, "tiers": tiers}[n.form]


def _stems(n: Crown, rng, H: float):
    """(points, parents, one slice per stem, the crown's lean): the trunk, or several stems from one foot."""
    a0 = rng.uniform(0, 6.28)
    top = np.array((math.cos(a0), math.sin(a0))) * n.lean
    pts, par, cuts = [], [], []
    low = n.root_high * 0.30 if n.roots else -0.3
    end = n.base + (H - n.base) * n.leader
    if n.form == "column" or n.form == "tiers":
        end = H - 0.25
    for k in range(n.stems):
        tall = end * (1.0 if k == 0 else rng.uniform(0.86, 1.0))
        z = np.concatenate([[low, 0.0, 0.12, 0.3, 0.6], np.arange(1.0, tall, max(0.55, tall / 26)), [tall]])
        z = np.unique(z[z >= low])
        z = z[np.concatenate([[True], np.diff(z) > 0.05])]
        s = np.clip(z / H, 0.0, 1.0)
        w = rng.uniform(0, 6.28, 2)
        bow = n.wobble * np.column_stack([np.sin(w[0] + s * 5.5) - math.sin(w[0]), np.sin(w[1] + s * 4.4) - math.sin(w[1])])
        a = a0 + 2 * math.pi * k / n.stems + rng.normal(0, 0.3)
        r = 0.0 if n.stems == 1 else n.spread * (0.5 if n.stems == 2 else 0.6)
        foot = 0.0 if n.stems == 1 else n.trunk * 0.9
        t = np.clip(z / end, 0.0, 1.0)
        way = np.array((math.cos(a), math.sin(a))) * (foot + r * t ** 0.8)[:, None]
        q = np.column_stack([bow + way + (s ** 1.3)[:, None] * top, z])
        m = len(par)
        cuts.append(slice(m, m + len(q)))
        par += [-1, *range(m, m + len(q) - 1)]
        pts.append(q)
    return np.concatenate(pts), np.array(par), cuts, top


def _stilts(b: MeshBuf, n: Crown, rng, stem, lod: str, twist: float):
    """Bowed roots from the trunk down into the mud, some forking on the way."""
    k = n.roots
    zs = n.root_high * (0.42 + 0.58 * (np.arange(k) + rng.random(k)) / k)
    az = twist + np.arange(k) * 2.39996 + rng.normal(0, 0.2, k)
    out = zs * rng.uniform(0.55, 1.05, k)
    thick = n.trunk * rng.uniform(0.24, 0.44, k)
    fork = rng.random(k) < 0.45
    turn = rng.uniform(0.35, 0.7, k) * np.where(rng.random(k) < 0.5, 1, -1)
    show = range(k) if lod != "FAR" else range(max(k - 9, 0), k)
    sides, cuts = {"DETAILED": (6, 11), "LIGHT": (3, 7), "FAR": (3, 3)}[lod]
    for j in show:
        at = np.array([np.interp(zs[j], stem[:, 2], stem[:, c]) for c in range(3)])
        end = np.array((at[0] + math.cos(az[j]) * out[j], at[1] + math.sin(az[j]) * out[j], -0.2))
        line = _bow(at, end, 0.22 * zs[j], cuts)
        r = thick[j] * (1.35 if lod == "FAR" else 1.0)
        tube(b, line, np.linspace(r, r * 0.62, cuts), n.bark, sides, False)
        if fork[j] and lod != "FAR":
            m = cuts // 2
            a = az[j] + turn[j]
            end = line[m] + np.array((math.cos(a), math.sin(a), 0.0)) * line[m][2] * 0.55
            end[2] = -0.2
            tube(b, _bow(line[m], end, 0.12 * line[m][2], max(cuts // 2 + 1, 3)),
                 np.linspace(r * 0.7, r * 0.45, max(cuts // 2 + 1, 3)), n.bark, sides, False)


def _fins(b: MeshBuf, n: Crown, rng, stem, r_stem, lod: str):
    """Buttress roots: boards that start on the trunk, sweep down in a hollow line and run out along the ground."""
    az = rng.uniform(0, 6.28) + np.arange(n.fins) * 2 * math.pi / n.fins + rng.normal(0, 0.16, n.fins)
    high, out = n.fin_high * rng.uniform(0.70, 1.05, n.fins), n.fin_out * rng.uniform(0.72, 1.08, n.fins)
    bend = rng.normal(0, 0.16, n.fins)
    k = {"DETAILED": 12, "LIGHT": 6, "FAR": 3}[lod]
    t = np.linspace(0.0, 1.0, k)
    for j in range(n.fins):
        z = high[j] * (1.0 - t) ** 2.4 + 0.03                   # its upper edge …
        inner = np.interp(z, stem[:, 2], r_stem) * 0.80
        d = np.maximum(inner, inner[0] + (out[j] - inner[0]) * t ** 1.15)    # … out from inside the trunk
        a = az[j] + bend[j] * t ** 2
        o = np.column_stack([np.cos(a), np.sin(a), np.zeros(k)])
        s = np.column_stack([-np.sin(a), np.cos(a), np.zeros(k)])
        at = np.column_stack([np.interp(z, stem[:, 2], stem[:, c]) for c in (0, 1)] + [np.zeros(k)])
        thick = n.trunk * (0.16 - 0.09 * t)[:, None]
        up = np.array((0.0, 0.0, 1.0))
        edge, foot = at + o * d[:, None] + up * z[:, None], at + o * d[:, None] - up * 0.25
        V = np.stack([foot - s * thick * 1.5, edge - s * thick * 0.7, edge + s * thick * 0.7, foot + s * thick * 1.5], 1)
        i, q = np.meshgrid(np.arange(k - 1), np.arange(3), indexing="ij")
        i, q = i.ravel() * 4, q.ravel()
        base = b.add(V.reshape(-1, 3), np.column_stack([i + q, i + 4 + q, i + 5 + q, i + 1 + q]), n.bark)
        b.faces([(4 * k - 4, 4 * k - 1, 4 * k - 2, 4 * k - 3)], n.bark, base)


def _some(tw, share: float):
    """``share`` of the twigs, spread evenly over them."""
    if tw is None:
        return None
    k = np.unique(np.linspace(0, len(tw[0]) - 1, max(int(len(tw[0]) * share), 1)).astype(int))
    return tuple(a[k] for a in tw)


def _crown_twigs(n: Crown, rng, Q, par, R, nf: int, top, H: float):
    """(the short twigs, the long hanging ones or None) of a crown's wood."""
    middle = (top[0] * 0.5, top[1] * 0.5, n.base + (H - n.base) * (0.4 if n.form != "flat" else -0.2))
    tw = P._twigs(Q, par, R, rng, n.twigs, n.twig, n.bend, n.up, max(n.tip * 3.0, 0.012), middle)
    long_ = None
    if n.hang:
        ends = np.flatnonzero((par >= nf) & (R < n.tip * 3.5) & (Q[:, 2] > n.base + 0.15 * (H - n.base)))
        ends = ends if len(ends) else np.arange(max(len(Q) - 40, 0), len(Q))
        out = np.hypot(Q[ends][:, 0] - top[0], Q[ends][:, 1] - top[1])
        ends = rng.choice(ends, max(n.hang // n.curtain, 1), p=(out + 0.1) / (out + 0.1).sum())   # more at its outside
        k = rng.choice(ends, n.hang)                          # several from one branch end: they hang as curtains
        out = _unit((Q[k] - np.array((top[0], top[1], 0.0))) * np.array((1.0, 1.0, 0.0)))
        d = out * rng.uniform(0.06, 0.24, (n.hang, 1)) + rng.normal(0, 0.05, (n.hang, 3)) + np.array((0.0, 0.0, 0.12))
        L = np.maximum(Q[k][:, 2] - rng.uniform(0.45, 1.2, n.hang), 0.3) / 0.95 * rng.uniform(0.45, 1.0, n.hang) ** 0.6
        L = np.clip(L, 0.3, rng.uniform(*n.hang_long, n.hang))
        long_ = (Q[k], d, L, np.full(n.hang, 1.05))          # over the edge, then straight down
    return tw, long_


def crown(n: Crown, seed: int, lod: str, close=None) -> MeshBuf:
    """``close``: called with the grown wood and what draws its twigs, in place of drawing it (``plant_close``)."""
    if lod == "VIEW":
        return _crown_view(n, seed)
    rng = np.random.default_rng(7000 + seed)
    b = MeshBuf()
    H = n.height * rng.uniform(0.94, 1.0)
    fixed, fpar, stems, top = _stems(n, rng, H)
    nf = len(fixed)
    pts = P._crown(rng, n.points, n.lumps, n.lump, _place(n, rng, H, top), n.flat, 0.5 if n.form != "tiers" else 0.1)
    pts[:, 2] = np.minimum(np.maximum(pts[:, 2], min(n.base, 0.25)), H - 0.08)
    if n.wind:                                              # the sea wind: shorn on one side, drawn out on the other
        s = np.clip(pts[:, 2] / H, 0.0, 1.0)
        pts[:, 0] = np.where(pts[:, 0] < 0, pts[:, 0] * 0.38, pts[:, 0]) + n.wind * s ** 1.5
        pts[:, 2] -= 0.10 * np.maximum(-pts[:, 0] + n.wind, 0.0) * s
        pts[:, 2] = np.maximum(pts[:, 2], min(n.base, 0.25))
        fixed[:, 0] += n.wind * np.clip(fixed[:, 2] / H, 0.0, 1.0) ** 1.5
    Q, par = P._grow(fixed, fpar, pts, n.near)
    R, main = P._thick(Q, par, n.tip, 2.05)
    Q = P._soften(Q, par, main, nf)
    R[nf:] = R[nf:] * np.where(R[nf:] > n.tip * 1.5, n.limb, 1.0)
    for cut in stems:                                       # each stem: its own thickness, wider at its foot
        z = Q[cut][:, 2]
        r = R[cut] / R[cut][int(np.argmin(np.abs(z - 1.3)))] * n.trunk
        r = np.minimum(r, n.trunk * 1.12) * (1.0 + n.flare * np.exp(-np.maximum(z, 0.0) / (0.22 + n.trunk * 0.4)))
        if n.ribs:
            t = np.clip(z / max(float(z[-1]), 0.1), 0.0, 1.0)
            r = n.trunk * (1.0 + 0.06 * np.sin(math.pi * t) - (1.0 - n.neck) * t ** 3.0) \
                * (1.0 + n.flare * np.exp(-np.maximum(z, 0.0) / 0.5))
            r[-1] *= 0.55                                   # its shoulders, where the limbs leave it
        if n.leaves == "none":                              # a snapped top stays thick
            r = np.maximum(r, n.trunk * 0.30)
        if n.roots:
            r = r * np.clip(0.35 + 0.65 * (z - z[0]) / (0.7 * n.root_high), 0.35, 1.0)
        if n.form in ("column", "tiers"):
            r = np.minimum(r, n.trunk * (1.75 - 0.75 * np.clip(z / 1.3, 0, 1)) * np.clip(1.05 - z / H, 0.04, 1.0) ** 0.9)
        R[cut] = r
    if n.form in ("column", "tiers"):
        R[nf:] = np.minimum(R[nf:], n.trunk * 0.42)
        for cut in stems:
            main[cut.start:cut.stop - 1] = np.arange(cut.start + 1, cut.stop)
    skip = 0
    phase = float(rng.uniform(0, 6.28))
    if close is not None:
        return close(n, seed, rng, Q, par, main, R, stems, nf, top, H, phase)
    if n.ribs:                                              # a thick trunk: drawn with its folds, the branches from it
        skip = nf
        cut = stems[0]
        z = np.linspace(Q[cut][0, 2], Q[cut][-1, 2], {"DETAILED": 20, "LIGHT": 9, "FAR": 5}[lod])
        line = np.column_stack([np.interp(z, Q[cut][:, 2], Q[cut][:, c]) for c in range(3)])
        ribbed(b, line, np.interp(z, Q[cut][:, 2], R[cut]), n.ribs, n.fold * np.exp(-np.maximum(z, 0.0) / n.fold_up),
               {"DETAILED": 48, "LIGHT": 18, "FAR": 7}[lod], n.bark, phase, 0.35)
        main[nf - 1] = -1
    if n.roots:
        _stilts(b, n, rng, Q[stems[0]], lod, phase)
    if n.fins:
        _fins(b, n, np.random.default_rng(8000 + seed), Q[stems[0]], R[stems[0]], lod)
    bare = n.leaves == "none"
    kw = dict(mat_top=n.bark_top or None, top=n.bark_from, skip=skip)
    if lod == "FAR":
        P._wood_far(b, Q, par, main, R * (1.20 if bare else 1.0), n.bark, 230 if bare else 26, **kw)
    else:
        fine = 0.0 if lod == "DETAILED" or bare else 0.0022 * n.height ** 0.7
        P._wood(b, Q, par, main, R, n.bark, lod == "DETAILED", fine, **kw)
    # the twigs (thin ends of the wood), the long hanging ones, and what grows on them
    tw, long_ = _crown_twigs(n, rng, Q, par, R, nf, top, H)
    twig = 0.0030 * (n.height / 12.0) ** 0.5
    if lod != "FAR":
        near = lod == "DETAILED"
        stick = n.bark_top or n.bark
        bends = 10 if near else 5                              # of a long hanging one: it stays with its leaves
        each = (12 if bare and near else 4 if near or n.bend > 0.3 else 2, 2 * bends)
        cost = len(tw[0]) * each[0] + (len(long_[0]) * each[1] if long_ is not None else 0)
        room = max(0.80 * AIM[lod] - b.tris, 0.05 * AIM[lod])
        if cost > room:                                       # too many: every n-th, with its leaves
            tw, long_ = _some(tw, room / cost), _some(long_, room / cost)
        P._sticks(b, tw, twig if not bare else twig * 1.6, stick, bare and near, near or n.bend > 0.3)
        if long_ is not None:
            P._sticks(b, long_, twig * 1.1, stick, False, pieces=bends)
    if bare:
        return b
    twigs = [tw] if long_ is None else [tw, long_]
    per = [n.per] if long_ is None else [max(n.per // 4, 3), n.per]
    share = _shares(b, lod, sum(len(t[0]) * p for t, p in zip(twigs, per)), 2.0)
    far = n.far if lod == "FAR" else 0.0
    if n.mat_b and n.part_b:                                # berries or flowers: a few twigs in another colour
        pick = _second(twigs[0], n.part_b)
        P._leaves(b, tuple(a[pick] for a in twigs[0]), rng, per[0], n.leaf * 0.8, 0.9, n.mat_b, "round", 0.10, 0.5, 0.9, share,
                  False, far=far)
        twigs[0] = tuple(a[~pick] for a in twigs[0])
    for t, p in zip(twigs, per):
        if n.leaves == "needle":
            P._needles(b, t, rng, p, n.leaf, n.wide, n.mat, n.stand, share, 0.15, far=far)
        else:
            P._leaves(b, t, rng, p, n.leaf, n.wide, n.mat, n.outline, 0.10, n.face, n.droop, share, False, far=far)
    return b


def _second(tw, part: float):
    """Which twigs carry the second colour: ``part`` of them, spread evenly."""
    k = np.arange(len(tw[0]))
    return np.floor((k + 1) * part) > np.floor(k * part)


def _crown_view(n: Crown, seed: int) -> MeshBuf:
    b = MeshBuf()
    H = n.height * 0.97
    mid = (n.base + H) / 2
    if n.leaves == "none":
        tube(b, [(0, 0, -0.3), (0.05, 0, n.base + (H - n.base) * 0.75)], [n.trunk * 1.2, n.trunk * 0.4], n.bark, 3, False)
        for k in range(5):
            a, z = k * 2.4 + seed, n.base + (H - n.base) * (0.05 + 0.14 * k)
            tube(b, [(0, 0, z), (math.cos(a) * n.radius * 0.7, math.sin(a) * n.radius * 0.7, z + n.radius * 0.45)],
                 [n.trunk * 0.35, n.trunk * 0.12], n.bark, 3, False)
        return b
    if n.form == "tiers":
        tube(b, [(0, 0, -0.3), (0, 0, H * 0.95)], [n.trunk * 1.3, n.trunk * 0.2], n.bark, 3, False)
        for z, r in ((n.base + 0.10 * (H - n.base), n.radius), (n.base + 0.42 * (H - n.base), n.radius * 0.9),
                     (n.base + 0.74 * (H - n.base), n.radius * 0.66)):
            a = np.linspace(0, 2 * math.pi, 5, endpoint=False) + z
            V = np.column_stack([np.cos(a) * r * 0.95, np.sin(a) * r * 0.95, np.full(5, z)])
            i = np.arange(5)
            base = b.add(np.concatenate([V, [(0, 0, z + (H - n.base) * 0.27)]]),
                         np.stack([i, (i + 1) % 5, np.full(5, 5)], 1), n.mat)
            b.faces([tuple(range(4, -1, -1))], n.mat, base)
        return b
    foot = n.root_high * 0.5 if n.roots else -0.3
    tube(b, [(0, 0, foot), (0, 0, min(n.base + 0.35 * (H - n.base), mid))], [n.trunk * 1.1, n.trunk * n.neck], n.bark, 3
         if not n.ribs or n.roots else 5, False)
    if n.roots:
        for k in range(2):
            a = k * 1.7 + seed
            c = np.array((math.cos(a), math.sin(a), 0.0)) * n.root_high * 0.9
            tube(b, [-c + (0, 0, -0.2), (0, 0, n.root_high), ], [n.trunk * 0.5] * 2, n.bark, 3, False)
    low = 0.4 + (n.hang > 0) * 0.3 if n.hang else n.base
    mid = (low + H) / 2
    push = n.wind * 0.75
    flat = (H - low) / 2 if n.form != "flat" else max((H - n.base) * 0.34, 0.3)
    P._lump(b, (push, 0, mid if n.form != "flat" else H - flat), (n.radius * (0.95 if not n.wind else 0.75), n.radius * 0.95,
                                                                  flat), n.mat, seed)
    return b


# ---------------------------------------------------------------------------------------------- conifers with rings of branches


def whorls(n: Whorls, seed: int, lod: str) -> MeshBuf:
    rng = np.random.default_rng(7000 + seed)
    b = MeshBuf()
    H = n.height * rng.uniform(0.93, 1.0)
    if lod == "VIEW":                                       # a cone in two pieces on a short trunk
        z = (n.base, n.base + 0.42 * (H - n.base), H * 0.985)
        r = [n.radius * 0.93 * (1.0 - s) ** n.top for s in (0.0, 0.42)] + [0.02]
        tube(b, [(0, 0, q) for q in z], r, n.mat, 6, False)
        b.faces([tuple(range(5, -1, -1))], n.mat, 0)
        tube(b, [(0, 0, -0.3), (0, 0, n.base + 0.2)], [n.trunk * 1.5, n.trunk], n.bark, 3, False)
        return b
    a = rng.uniform(0, 6.28, 2)

    def axis(z):                                            # the trunk's middle line
        s = np.clip(np.asarray(z, float) / H, 0.0, 1.0)
        return np.column_stack([0.05 * (np.sin(a[0] + 4.2 * s) - math.sin(a[0])), 0.05 * (np.sin(a[1] + 3.4 * s)
                                                                                         - math.sin(a[1])), z])
    zs, z = [], n.base
    while z < H - 0.30:                                     # the rings
        zs.append(z)
        z += n.step * (1.0 - (1.0 - n.close) * z / H) * rng.uniform(0.82, 1.18)
    ring = np.repeat(np.array(zs), n.arms)
    k = len(ring)
    turn = np.repeat(rng.uniform(0, 6.28, len(zs)), n.arms) + np.tile(np.arange(n.arms), len(zs)) * 2 * math.pi / n.arms \
        + rng.normal(0, 0.22, k)
    ring = np.clip(ring + rng.normal(0, 0.10, k), n.base * 0.8, H - 0.2)
    s = np.clip((ring - n.base) / (H - n.base), 0.0, 1.0)
    L = (n.radius * (1.0 - s) ** n.top + 0.10) * rng.uniform(1.0 - 1.4 * n.uneven, 1.0 + 0.5 * n.uneven, k)
    L = L * np.where(rng.random(k) < n.gaps, 0.45, 1.0)
    out = np.column_stack([np.cos(turn), np.sin(turn), np.zeros(k)])
    side = np.column_stack([-np.sin(turn), np.cos(turn), np.zeros(k)])
    rise = n.low + (n.lift - n.low) * s ** 1.3 + rng.normal(0, 0.05, k)
    qs = np.array((0.0, 0.25, 0.5, 0.75, 1.0))
    high = rise[:, None] * qs - n.sag * (1.0 - 0.7 * s)[:, None] * 1.6 * qs * (1 - qs) + n.tip * qs ** 3
    line = axis(ring)[:, None] + out[:, None] * (L[:, None] * qs)[:, :, None]
    line[:, :, 2] = np.maximum(line[:, :, 2] + L[:, None] * high, 0.12)      # none grows into the ground
    # the trunk, thinning to its top
    m = {"DETAILED": 16, "LIGHT": 9, "FAR": 4}[lod]
    zt = np.unique(np.concatenate([(-0.3, 0.0), (0.25, 0.7) if lod != "FAR" else (), np.linspace(1.4, H, m)]))
    r = n.trunk * np.clip(1.0 - zt / H, 0.03, 1.0) ** 0.9 * (1.0 + n.flare * np.exp(-np.maximum(zt, 0.0) / 0.3))
    tube(b, axis(zt), r, n.bark, {"DETAILED": 10, "LIGHT": 6, "FAR": 3}[lod], False)
    thick = n.limb * np.clip(L / n.radius, 0.25, 1.0)
    if lod != "FAR":
        for i in np.flatnonzero(L > (0.0 if lod == "DETAILED" else 0.35 * n.radius)):
            tube(b, line[i], thick[i] * np.array((1.0, 0.8, 0.6, 0.4, 0.15)), n.bark, 4 if lod == "DETAILED" else 3, False)
    # side twigs left and right of every branch, shorter towards its end, and one at each end
    m = max(n.twigs - k, 0)
    i = np.concatenate([np.arange(k), rng.choice(k, m, p=L ** 1.35 / (L ** 1.35).sum())])
    q = np.concatenate([np.full(k, 0.985), 0.10 + 0.89 * rng.random(m) ** 0.85])
    j = np.minimum((q * 4).astype(int), 3)
    f = (q * 4 - j)[:, None]
    start = line[i, j] * (1 - f) + line[i, j + 1] * f
    along = _unit(line[i, j + 1] - line[i, j])
    sgn = np.where(np.arange(k + m) % 2 == 0, 1.0, -1.0) * np.where(np.arange(k + m) < k, 0.05, 1.0)
    d = along * 0.80 + side[i] * (sgn * rng.uniform(0.45, 1.15, k + m))[:, None] + rng.normal(0, 0.16, (k + m, 3))
    d[k:, 2] -= n.hang * rng.uniform(0.3, 1.2, m)
    tl = (n.side * L[i] * (1.12 - 0.85 * q) + 0.09) * rng.uniform(0.65, 1.25, k + m)
    tl[:k] = 0.10 + 0.05 * L
    top = axis(np.array([H - 0.05 * k0 for k0 in range(7)]))
    start = np.concatenate([start, top])
    d = np.concatenate([d, [(0.0, 0.0, 1.0)], np.column_stack([np.cos(np.arange(6) * 1.05), np.sin(np.arange(6) * 1.05),
                                                               np.full(6, 1.1)])])
    tl = np.concatenate([tl, [0.30], np.full(6, 0.22)])
    bend = np.concatenate([np.full(k, 0.0), 0.30 * rng.uniform(0.4, 1.5, m), np.zeros(7)])
    low = start[:, 2] + _unit(d)[:, 2] * tl - bend * tl < 0.05
    d[low, 2], bend[low] = 0.15, 0.0
    tw = (start, _unit(d), tl, bend)
    if lod != "FAR":
        P._sticks(b, tw, 0.0045, n.bark, False, lod == "DETAILED")
    share = _shares(b, lod, len(start) * n.per, 2.0)
    P._needles(b, tw, rng, n.per, n.leaf, n.wide, n.mat, n.stand, share, 0.10, far=n.far if lod == "FAR" else 0.0)
    return b


# ---------------------------------------------------------------------------------------------- pollards, shrubs


def pollard(n: Pollard, seed: int, lod: str) -> MeshBuf:
    rng = np.random.default_rng(7000 + seed)
    b = MeshBuf()
    a = rng.uniform(0, 6.28)
    top = np.array((math.cos(a) * n.lean, math.sin(a) * n.lean, n.head)) * np.array((1.0, 1.0, rng.uniform(0.92, 1.06)))
    if lod == "VIEW":
        tube(b, [(0, 0, -0.3), top], [n.trunk * 1.2, n.knob], n.bark, 3, False)
        P._lump(b, (top[0], top[1], (n.head + n.height) / 2), (n.radius * 0.9, n.radius * 0.9, (n.height - n.head) * 0.5), n.mat,
                seed)
        return b
    t = np.linspace(-0.12, 1.0, {"DETAILED": 14, "LIGHT": 8, "FAR": 4}[lod])
    line = top * np.clip(t, 0, 1)[:, None] ** np.array((1.4, 1.4, 1.0)) + np.array((0.0, 0.0, 1.0)) * np.minimum(t, 0.0)[:, None] * 2
    r = n.trunk * (1.0 + 0.55 * np.exp(-np.maximum(t, 0.0) * n.head / 0.25)) + (n.knob - n.trunk) * np.clip((t - 0.72) / 0.2, 0, 1)
    r = r * np.where(t > 0.97, 0.72, 1.0)                    # its rough head
    ribbed(b, line, r, 7, 0.10, {"DETAILED": 28, "LIGHT": 10, "FAR": 5}[lod], n.bark, float(rng.uniform(0, 6)), 0.35)
    k = n.shoots
    az = np.arange(k) * 2.39996 + rng.normal(0, 0.3, k)
    u = np.sqrt((np.arange(k) + 0.5) / k)
    o = np.column_stack([np.cos(az), np.sin(az), np.zeros(k)])
    foot = top + o * (n.knob * 0.80 * u)[:, None] - np.array((0.0, 0.0, 1.0)) * (0.10 + 0.30 * n.knob * u ** 3)[:, None]
    tall = (n.height - n.head) * (1.0 - 0.42 * u ** 2.2) * rng.uniform(0.78, 1.04, k)
    end = top + o * (n.radius * u * rng.uniform(0.75, 1.05, k))[:, None] + np.array((0.0, 0.0, 1.0)) * tall[:, None]
    qs = np.linspace(0.0, 1.0, 5)
    bow = 0.20 * n.radius * u
    shoots = foot[:, None] + (end - foot)[:, None] * qs[None, :, None]
    shoots = shoots + o[:, None] * (bow[:, None] * 4 * qs * (1 - qs) * 0.6)[:, :, None]
    if lod != "FAR":
        for i in range(k):
            tube(b, shoots[i], n.shoot * np.array((1.15, 0.9, 0.65, 0.42, 0.12)) * rng.uniform(0.7, 1.2), n.bark_top,
                 5 if lod == "DETAILED" else 3, False)
    m = n.twigs
    i = np.concatenate([np.arange(k), rng.integers(0, k, max(m - k, 0))])
    q = np.concatenate([np.full(k, 0.98), 0.16 + 0.82 * rng.random(len(i) - k) ** 0.9])
    j = np.minimum((q * 4).astype(int), 3)
    f = (q * 4 - j)[:, None]
    start = shoots[i, j] * (1 - f) + shoots[i, j + 1] * f
    along = _unit(shoots[i, j + 1] - shoots[i, j])
    d = along * 0.8 + _unit(rng.normal(0, 1, (len(i), 3))) * 0.65 + o[i] * 0.25
    tw = (start, _unit(d), rng.uniform(*n.twig, len(i)) * (1.15 - 0.5 * q), 0.15 * rng.uniform(0.4, 1.6, len(i)))
    if lod != "FAR":
        P._sticks(b, tw, 0.003, n.bark_top, False, lod == "DETAILED")
    share = _shares(b, lod, len(i) * n.per, 2.0)
    P._leaves(b, tw, rng, n.per, n.leaf, n.wide, n.mat, "narrow", 0.10, 0.6, 0.35, share, False, far=n.far if lod == "FAR" else 0.0)
    return b


def shrub(n: Shrub, seed: int, lod: str) -> MeshBuf:
    k = n.height / 1.4                                      # grown at 1.4 m, then drawn at its own size
    B = P.Bush("shrub", 1.4, n.radius / k, n.foot, n.middle, n.stems, n.points, n.twigs, n.twig, n.up, n.per, n.leaf, n.wide,
               n.outline, n.bark, n.mat, n.lumpy, n.feet, n.mat_b, n.part_b)
    if lod == "VIEW":
        b = MeshBuf()
        P._lump(b, (0, 0, n.height * 0.46), (n.radius, n.radius, n.height * 0.52), n.mat, seed, 0.3)
        return b
    room = AIM[lod] if lod != "DETAILED" else 60_000
    return P.bush(seed + 6000, 1.4 * k, lod, B, room)


# ---------------------------------------------------------------------------------------------- palms


def palm(n: Palm, seed: int, lod: str, close=None) -> MeshBuf:
    """One palm – or ``stems`` of them round one foot, the others smaller and leaning out."""
    if n.stems < 2 or lod == "VIEW":
        return _palm(n, seed, lod, close=close)
    rng = np.random.default_rng(7500 + seed)
    b = MeshBuf()
    a0 = rng.uniform(0, 6.28)
    for k in range(n.stems):
        size = 1.0 if k == 0 else rng.uniform(0.45, 0.85)
        own = replace(n, stems=1, height=n.height * size, frond=n.frond * (0.35 + 0.65 * size), trunk=n.trunk * (0.4 + 0.6 * size),
                      leaflet=n.leaflet * (0.5 + 0.5 * size), wide=n.wide * (0.35 + 0.65 * size), fruit=n.fruit if k == 0 else 0)
        one = _palm(own, seed + 1000 * k, lod, n.stems)
        a = a0 + k * 2.39996
        at = np.array((math.cos(a), math.sin(a), 0.0)) * (0.0 if k == 0 else n.spread * rng.uniform(0.7, 1.2))
        base = b.n
        b.v.append((one.verts() + at).astype(np.float32))
        b.n += one.n
        b._f += [(f + base, m, u) for f, m, u in one._f]
    return b


def _palm(n: Palm, seed: int, lod: str, among: int = 1, close=None) -> MeshBuf:
    rng = np.random.default_rng(7000 + seed)
    b = MeshBuf()
    H = n.height * rng.uniform(0.92, 1.0)
    a0, lean = rng.uniform(0, 6.28), n.lean * rng.uniform(0.45, 1.0)
    out0 = np.array((math.cos(a0), math.sin(a0), 0.0))

    def stem(z):                                            # leans off its foot, then rises
        s = np.clip(z / H, 0.0, 1.0)
        return out0 * (lean * (1.55 * s - 0.55 * s * s))[:, None] + np.array((0, 0, 1.0)) * z[:, None]
    m = {"DETAILED": max(int(H / 0.35), 6), "LIGHT": 12, "FAR": 5, "VIEW": 2}[lod]
    z = np.concatenate([[-0.3], np.linspace(0.0, H, m)])
    r = n.trunk * (1.0 + (n.foot - 1.0) * np.exp(-np.maximum(z, 0) / 0.45)) * (1.0 - 0.22 * np.clip(z / H, 0, 1))
    tube(b, stem(z), r, n.bark, {"DETAILED": 12, "LIGHT": 6}.get(lod, 3), lod != "VIEW")
    if n.shaft and lod != "VIEW":
        zs = np.linspace(H - n.shaft, H + 0.10, 5 if lod != "FAR" else 2)
        s = np.linspace(0.0, 1.0, len(zs))
        tube(b, stem(zs), n.trunk * (0.98 - 0.42 * s ** 1.6), n.shaft_mat, {"DETAILED": 12, "LIGHT": 6}.get(lod, 3), lod == "DETAILED")
    heart = stem(np.array([H - 0.05]))[0]
    k = n.fronds if lod != "VIEW" else 8
    dry = int(rng.integers(0, n.dead + 1)) if n.dead and lod != "VIEW" else 0      # not every one has them
    age = (np.arange(k) + 0.5) / k                          # 0 = the youngest, upright
    turn = rng.uniform(0, 6.28) + np.arange(k) * 2.39996 + rng.normal(0, 0.14, k)
    el = np.radians(n.lift + (n.low - n.lift) * age ** 0.85 + rng.normal(0, 5.0, k))
    long_ = n.frond * rng.uniform(0.86, 1.05, k) * np.minimum(0.62 + 0.8 * age, 1.0)
    sag = n.sag * rng.uniform(0.75, 1.3, k)
    tint = rng.random(k) * 0.7
    if dry:
        turn = np.concatenate([turn, rng.uniform(0, 6.28, dry)])
        el = np.concatenate([el, np.radians(rng.uniform(-78, -62, dry))])
        long_ = np.concatenate([long_, n.frond * rng.uniform(0.6, 0.8, dry)])
        sag = np.concatenate([sag, np.full(dry, 0.05)])
        tint = np.concatenate([tint, np.full(dry, -1.0)])
    down = np.zeros(len(turn))
    if n.skirt and lod != "VIEW":                           # the old fronds never fall: a thatch round the stem
        m = n.skirt if lod != "FAR" else max(n.skirt // 4, 1)
        turn = np.concatenate([turn, np.arange(m) * 2.39996 + rng.normal(0, 0.2, m)])
        el = np.concatenate([el, np.radians(rng.uniform(-88, -74, m))])
        long_ = np.concatenate([long_, n.frond * rng.uniform(0.75, 0.95, m)])
        sag = np.concatenate([sag, np.full(m, 0.02)])
        tint = np.concatenate([tint, np.full(m, -1.0)])
        down = np.concatenate([down, np.linspace(0.0, min(n.skirt_long, H * 0.8), m)])
    out = np.column_stack([np.cos(turn), np.sin(turn), np.zeros(len(turn))])
    side = np.column_stack([-np.sin(turn), np.cos(turn), np.zeros(len(turn))])
    up = np.array((0.0, 0.0, 1.0))
    first = heart + out * n.trunk * 0.5 - up * 0.06
    if down.any():
        first = stem(H - 0.05 - down) + out * n.trunk * 0.8 - up * 0.06

    def at(i, t):
        """The point at share ``t`` of frond ``i`` and the way it goes there."""
        c, s = np.cos(el[i])[:, None], np.sin(el[i])[:, None]
        L, g = long_[i][:, None], sag[i][:, None]
        t = t[:, None]
        return first[i] + (out[i] * c + up * s) * L * t - up * L * g * t * t, \
            _unit(out[i] * c + up * s - up * 2 * g * t)
    if lod == "VIEW":                                       # a frond: two triangles folded along its middle
        i = np.arange(k)
        p0, p1, p2 = (at(i, np.full(k, t))[0] for t in (0.0, 0.5, 1.0))
        w = side * (n.leaflet * 0.75 if not n.fan else n.frond * 0.3) - up * 0.12
        w2 = -side * (n.leaflet * 0.75 if not n.fan else n.frond * 0.3) - up * 0.12
        V = np.stack([p0, p1 + w, p2, p1 + w2], 1).reshape(-1, 3)
        b.add(V, (i[:, None] * 4) + np.arange(4)[None], n.mat, np.clip(tint, 0, 1))
        return b
    if close is not None:                                   # the close-up form draws the same stem and fronds its own way
        return close(n, seed, rng, H, stem, r, z, heart, at, side, out, long_, tint, down, a0)
    kk = len(turn)
    cuts = {"DETAILED": 9, "LIGHT": 6, "FAR": 3}[lod]
    ts = np.linspace(0.0, 1.0 if not n.fan else 1.0 - n.blade, cuts)
    for i in range(kk):                                     # the frond's stalk
        line = at(np.full(cuts, i), ts)[0]
        rad = 0.028 * (n.frond / 4.8) * np.linspace(1.0, 0.18, cuts)
        if lod == "DETAILED":
            tube(b, line, rad, n.mat, 4, False)
        else:                                               # a flat strip, enough from here
            V = np.stack([line - side[i] * rad[:, None] * 1.3, line + side[i] * rad[:, None] * 1.3], 1).reshape(-1, 3)
            j = np.arange(cuts - 1)[:, None] * 2
            b.add(V, j + np.array([[0, 1, 3, 2]]), n.mat, np.full(cuts - 1, max(tint[i], 0.0)))
    each = {"DETAILED": 1.0, "LIGHT": 0.36, "FAR": 0.0}[lod] or max((AIM["FAR"] / among - b.tris) / (kk * 2 * 2 * n.leaflets), 0.02)
    q = max(int(round(n.leaflets * each)), 3)
    grow_w = n.leaflets / q * (1.0 if lod != "FAR" else n.far)
    i = np.repeat(np.arange(kk), 2 * q)
    j = np.tile(np.repeat(np.arange(q), 2), kk)
    sgn = np.tile(np.array((1.0, -1.0)), kk * q)
    m = len(i)
    s = (j + 0.5) / q
    if not n.fan:
        t = n.stalk + (1.0 - n.stalk) * s
        p, d = at(i, t)
        L = n.leaflet * np.sin(math.pi * np.clip(0.16 + 0.80 * s, 0, 1)) ** 0.7 * rng.uniform(0.9, 1.1, m)
        torn = rng.normal(0, 1, (m, 3))
        way = _unit(side[i] * sgn[:, None] + d * (n.sweep + 0.9 * s ** 3)[:, None] + up * (0.35 - 0.2 * n.hang) + torn * 0.09)
        drop = up * (n.hang * rng.uniform(0.7, 1.4, m) * L)[:, None]
        across = _unit(d - way * (d * way).sum(1)[:, None])
        w = (n.wide * 0.5 * grow_w * np.minimum(1.0, 0.5 + s * 4))[:, None]
    else:
        p, d = at(i, np.full(m, 1.0 - n.blade))
        a = (s * 2.45) * sgn                                # round the end of the stalk, both ways
        roll, nod = rng.normal(0, 0.45, kk)[i][:, None], rng.uniform(0.15, 0.85, kk)[i][:, None]     # no two leaves lie alike
        flat_ = _unit(np.cross(d, side[i]))
        wing = _unit(side[i] * np.cos(roll) + flat_ * np.sin(roll))
        flat_ = _unit(np.cross(d, wing))
        d = _unit(d * np.cos(nod) - flat_ * np.sin(nod) * np.sign(flat_[:, 2:3] + 1e-9))             # it nods over at its stalk …
        flat_ = _unit(np.cross(d, wing))
        way = _unit(d * np.cos(a)[:, None] + wing * np.sin(a)[:, None] - flat_ * (0.10 + 0.30 * np.abs(np.sin(a)))[:, None]
                    * np.sign(flat_[:, 2:3] + 1e-9))        # … and folds down on both sides of its middle
        L = n.frond * n.blade * (0.72 + 0.28 * np.cos(a * 0.6)) * rng.uniform(0.94, 1.05, m)
        drop = up * (n.hang * 0.5 * L)[:, None]
        across = _unit(np.cross(flat_, way))
        w = (n.wide * 0.5 * grow_w * np.ones(m))[:, None]
    L = L[:, None]
    u = np.repeat(np.clip(tint, 0, 1), 2 * q) + 0.3 * rng.random(m)
    u = np.where(tint[i] < 0, 0.0, np.maximum(u, P.DRY * 1.5))
    root = np.arange(m)[:, None]
    if lod == "DETAILED":                                   # bent once: a leaflet hangs over
        V = np.stack([p, p + way * L * 0.45 + across * w - drop * 0.18, p + way * L * 0.9 - drop, p + way * L * 0.45 - across * w
                      - drop * 0.18], 1)
        b.add(V.reshape(-1, 3), np.concatenate([root * 4 + np.array([[0, 1, 3]]), root * 4 + np.array([[1, 2, 3]])]), n.mat,
              np.concatenate([u, u]))
    else:
        V = np.stack([p, p + way * L * 0.45 + across * w - drop * 0.25, p + way * L * 0.9 - drop, p + way * L * 0.45 - across * w
                      - drop * 0.25], 1)
        b.add(V.reshape(-1, 3), root * 4 + np.array([[0, 1, 2, 3]]), n.mat, u)
    if n.fruit and lod != "FAR":
        for f in range(n.fruit):
            a = f * 2.4 + a0
            P._lump(b, heart + np.array((math.cos(a) * (n.trunk + n.fruit_size * 0.8), math.sin(a) * (n.trunk
                    + n.fruit_size * 0.8), -0.18 - 0.10 * (f % 3))), [n.fruit_size] * 3, n.fruit_mat, seed + f, 0.1)
    return b


# ---------------------------------------------------------------------------------------------- bamboo


def culms(n: Culms, seed: int, lod: str) -> MeshBuf:
    rng = np.random.default_rng(7000 + seed)
    b = MeshBuf()
    k = n.stems
    a = np.arange(k) * 2.39996 + rng.normal(0, 0.3, k)
    r = n.radius * np.sqrt((np.arange(k) + 0.4) / k)
    foot = np.column_stack([np.cos(a) * r, np.sin(a) * r, np.zeros(k)])
    H = n.height * rng.uniform(0.66, 1.0, k)
    H[0] = n.height * 0.98
    way = a + rng.normal(0, 0.6, k)
    arch = n.arch * rng.uniform(0.4, 1.15, k) * (0.45 + 0.55 * r / n.radius)
    thick = n.thick * rng.uniform(0.75, 1.1, k)

    def line(c, z):                                         # stem ``c`` at the height share ``z``: its top bows over
        off = arch[c] * (0.25 * z + 0.75 * z ** 3)
        return foot[c] + np.stack([np.cos(way[c]) * off, np.sin(way[c]) * off, H[c] * (z - 0.10 * z ** 4 * arch[c]
                                                                                       / max(n.arch, 0.1))], -1)
    if lod == "VIEW":
        for c in (0, k // 2, k - 1):
            tube(b, [line(c, z) for z in (0.0, 0.75)], [thick[c] * 1.8] * 2, n.bark, 3, False)
        P._lump(b, (0, 0, n.height * 0.62), (n.radius + n.arch * 0.45, n.radius + n.arch * 0.45, n.height * 0.33), n.mat, seed)
        return b
    for c in range(k):
        joints = max(int(H[c] / n.joint), 4)
        if lod == "DETAILED":                               # a ring at every joint
            z = np.concatenate([[-0.01], np.sort(np.concatenate([np.arange(1, joints) / joints - 0.004,
                                                                 np.arange(1, joints) / joints + 0.002])), [1.0]])
            rad = thick[c] * np.clip(1.0 - np.maximum(z, 0) ** 1.8, 0.05, 1.0)
            rad[1:-1:2] *= 1.14
            tube(b, line(c, z), rad, n.bark, 6, False)
        elif lod == "LIGHT" or c % 2 == 0:
            z = np.linspace(-0.01, 1.0, 9 if lod == "LIGHT" else 4)
            tube(b, line(c, z), thick[c] * np.clip(1.0 - np.maximum(z, 0) ** 1.8, 0.05, 1.0) * (1.0 if lod == "LIGHT" else 1.5), n.bark, 3,
                 False)
    m = n.twigs
    c = rng.integers(0, k, m)
    z = n.clear + (1.0 - n.clear) * rng.random(m) ** 0.8
    j = np.maximum((H[c] / n.joint).astype(int), 4)
    z = np.minimum(np.ceil(z * j) / j, 0.995)               # twigs grow at the joints
    a = way[c] + rng.uniform(-3.14, 3.14, m)
    start = np.empty((m, 3))
    for q in range(k):
        s = c == q
        # on the drawn stem (its light version has few bends)
        zz = np.linspace(-0.01, 1.0, 9)
        L9 = line(q, zz)
        start[s] = line(q, z[s]) if lod == "DETAILED" else np.column_stack([np.interp(z[s], zz, L9[:, x]) for x in range(3)])
    d = np.column_stack([np.cos(a), np.sin(a), np.full(m, 0.45)]) + rng.normal(0, 0.15, (m, 3))
    L = rng.uniform(*n.twig, m) * (1.15 - 0.75 * z)
    tw = (start, _unit(d), L, np.full(m, 0.55) * rng.uniform(0.6, 1.4, m))
    if lod != "FAR":
        P._sticks(b, tw, 0.0035, n.bark, False, True)
    share = _shares(b, lod, m * n.per, 2.0)
    P._leaves(b, tw, rng, n.per, n.leaf, n.wide, n.mat, "drop", 0.08, 0.5, 0.75, share, False, far=1.20 if lod == "FAR" else 0.0)
    return b


# ---------------------------------------------------------------------------------------------- cactus, rosettes, grass


def cactus(n: Cactus, seed: int, lod: str) -> MeshBuf:
    rng = np.random.default_rng(7000 + seed)
    b = MeshBuf()
    H = n.height * rng.uniform(0.9, 1.0)
    sides, rings, bow = {"DETAILED": (4 * n.ribs, 26, 9), "LIGHT": (2 * n.ribs, 12, 5), "FAR": (7, 5, 3), "VIEW": (3, 2, 1)}[lod]

    def body(line, r, cap):
        """A column along ``line`` (dense points), rounded at its top."""
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        if lod in ("VIEW", "FAR"):
            t = s[-1] * (np.linspace(0, 1, rings + 1) if lod == "FAR" else np.array((0.0, 0.45, 1.0)))
            rad = np.full(len(t), r * (1.14 if lod == "FAR" else 1.0)) * np.where(t < s[-1], 1.0, 0.75 if lod == "FAR" else 0.8)
        else:
            t = np.concatenate([np.linspace(0, s[-1] - cap, rings), s[-1] - cap + cap * np.sin(np.linspace(0, 1.5, 7))[1:]])
            rad = r * np.where(t <= s[-1] - cap, 1.0, np.sqrt(np.clip(1 - ((t - s[-1] + cap) / cap) ** 2, 0.004, 1)))
        pts = np.column_stack([np.interp(t, s, line[:, c]) for c in range(3)])
        if lod == "VIEW":
            tube(b, pts, rad, n.mat, 3, False)
            return
        ribbed(b, pts, rad, n.ribs, n.fold if lod != "FAR" else 0.0, sides, n.mat)
    z = np.linspace(-0.2, H, 40)
    bend = rng.uniform(-0.12, 0.12, 2)
    line = np.column_stack([bend[0] * (z / H) ** 2, bend[1] * (z / H) ** 2, z])
    body(line, n.trunk, n.trunk * 1.3)
    a0 = rng.uniform(0, 6.28)
    count = max(n.arms + int(rng.integers(-1, 2)), 0) if n.arms else 0
    for k in range(count if lod != "VIEW" else min(count, 2)):
        a = a0 + k * 2.39996 + rng.normal(0, 0.2)
        at = H * (n.arm_from + 0.26 * rng.random())
        tall = (H - at) * rng.uniform(0.35, 0.85)
        out = n.arm_out * rng.uniform(0.85, 1.2)
        o = np.array((math.cos(a), math.sin(a), 0.0))
        p0 = np.array([np.interp(at, z, line[:, c]) for c in range(3)])
        t = np.linspace(0, math.pi / 2, 12)
        arc = p0 + o * (out * np.sin(t))[:, None] + np.array((0, 0, 1.0)) * (out * 0.8 * (1 - np.cos(t)))[:, None]
        up = arc[-1] + np.array((0, 0, 1.0)) * np.linspace(0.05, tall, 10)[:, None]
        body(np.concatenate([arc, up]), n.trunk * n.arm, n.trunk * n.arm * 1.3)
    return b


def rosette(n: Rosette, seed: int, lod: str) -> MeshBuf:
    rng = np.random.default_rng(7000 + seed)
    b = MeshBuf()
    k = n.leaves
    age = (np.arange(k) + 0.5) / k                          # 0 = the inner, upright ones
    a = rng.uniform(0, 6.28) + np.arange(k) * 2.39996 + rng.normal(0, 0.08, k)
    el = np.radians(n.lift + (n.low - n.lift) * age ** 0.9 + rng.normal(0, 3.0, k))
    L = n.leaf * (0.62 + 0.38 * np.sin(math.pi * (0.25 + 0.55 * age))) * rng.uniform(0.9, 1.06, k)
    curl = n.curl * rng.uniform(0.3, 1.6, k)
    u0 = rng.random(k)
    if lod == "VIEW":
        pick = np.linspace(min(1, k - 1), k - 1, min(k, 14)).astype(int)
    else:
        pick = np.arange(k)
    ts = {"DETAILED": np.array((0, 0.12, 0.3, 0.5, 0.7, 0.86, 0.95, 1.0)), "LIGHT": np.array((0, 0.3, 0.65, 1.0)),
          "VIEW": np.array((0, 0.4, 1.0))}["LIGHT" if lod == "FAR" else lod]       # (the light one is light enough)
    wide = np.interp(ts, (0, 0.12, 0.4, 0.7, 0.9, 1.0), (0.72, 0.62, 1.0, 0.72, 0.30, 0.015))
    up = np.array((0.0, 0.0, 1.0))
    for i in pick:
        o = np.array((math.cos(a[i]), math.sin(a[i]), 0.0))
        s = np.array((-o[1], o[0], 0.0))
        d = o * math.cos(el[i]) + up * math.sin(el[i])
        nrm = up * math.cos(el[i]) - o * math.sin(el[i])     # the leaf's upper side
        line = o * 0.05 * n.leaf * age[i] + d * (L[i] * ts)[:, None] - nrm * (curl[i] * L[i] * ts ** 2)[:, None] + up * 0.04 * n.leaf
        line[:, 2] = np.maximum(line[:, 2], 0.015)
        w = (n.wide * 0.5 * L[i] / n.leaf * wide * (1.0 if lod != "VIEW" else 1.35))[:, None]
        if lod == "VIEW":                                    # one kite
            V = np.array([line[0], line[1] + s * w[1], line[2], line[1] - s * w[1]])
            b.add(V, [(0, 1, 2, 3)], n.mat, [u0[i]])
            continue
        gutter = nrm * (w * 0.34)
        body = nrm * (n.thick * (1.0 - ts ** 2) + 0.002)[:, None]
        V = np.stack([line - s * w + gutter, line - body, line + s * w + gutter, line], 1).reshape(-1, 3)
        m = len(ts)
        j, q = np.meshgrid(np.arange(m - 1), np.arange(4), indexing="ij")
        q2 = (q + 1) % 4
        F = np.stack([j * 4 + q, j * 4 + q2, (j + 1) * 4 + q2, (j + 1) * 4 + q], 2).reshape(-1, 4)
        shade = np.clip(0.25 + 0.5 * u0[i] + np.where(ts[1:] > 0.94, -1.0, 0.0), 0.0, 1.0)     # its spine is dark
        b.add(V, F, n.mat, np.repeat(shade, 4))
    return b


def blades(n: Blades, seed: int, lod: str) -> MeshBuf:
    C = P.Clump(n.blades, n.tall, n.spread, n.lean, n.wide, n.stalks, n.dry, n.head)
    few = {"DETAILED": None, "LIGHT": max(n.blades // 2, 4), "FAR": 5, "VIEW": 4}[lod]
    return P.grass_clump(seed, few, n.height, None, C, n.mat)


MAKERS = {Crown: crown, Palm: palm, Culms: culms, Cactus: cactus, Rosette: rosette, Blades: blades, Whorls: whorls,
          Pollard: pollard, Shrub: shrub}
