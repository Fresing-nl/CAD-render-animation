"""The detailed ocean floor (task 0805), without Blender: the five floors as numbers, the light that reaches the bed,
the shapes that lie on it, the clear ways for cables and piles.

What a real floor looks like (sources in ``tasks/0805-detailed-ocean-floor.md``): sand ripples are centimetres high and
decimetres long, megaripples 10–25 m long, sand waves 100–200 m; a stony floor is cobbles (64–256 mm) and boulders
(256–4096 mm) in sand, gravel and shells; mud is smooth with ~0.5 burrows a m²; a pile in sand has a scour hollow. So a
viewer sees: at 3 m ripples, shells and pebbles; at 20 m stones, their hollows and patches of coarser ground; at 100 m
the patches, the long waves and the boulders.

Everything lies on endless cells counted in the seabed's own coordinates (a cell's numbers come from its place alone):
a floor that slides aft under a laying ship brings new ground for ever, never repeats and is the same every time.
Units: metres, z 0 = the flat seabed the cables lie on.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np

from .plant_shapes import MeshBuf as _MeshBuf, fbm, icosphere, tube


# ---- the light on the bed --------------------------------------------------------------------------------------
# The cut-away takes the water away, and with it what the water does to the daylight on its way down: the sand stood in
# full sun and glowed through the box's walls (study 0676). The bed's own colours are multiplied by this instead.
LIGHT_FLOOR = (0.28, 0.35, 0.34)       # what is left deep down (a drawing: a real bed at 60 m would be black)
LIGHT_K = (0.30, 0.13, 0.12)           # per metre at 10 m clarity: red goes first


def bed_light(depth: float, clarity: float = 10.0) -> tuple[float, float, float]:
    """The share (RGB) of the daylight on a bed ``depth`` m down in water of this clarity: 1 at the surface, green-blue
    and dim below."""
    d = max(float(depth), 0.0) * (10.0 / min(max(float(clarity), 2.0), 40.0)) ** 0.5
    return tuple(lo + (1.0 - lo) * math.exp(-k * d) for lo, k in zip(LIGHT_FLOOR, LIGHT_K))


# ---- the five floors --------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Floor:
    key: str
    title: str
    what: str
    base: tuple                  # linear RGB: the ground, its darker patches
    dark: tuple
    waves: float                 # m: height of the long waves (± about half)
    mega: float                  # m: height of the megaripples
    hollows: float               # m: depth of the small hollows
    ledges: float                # m: height of rock ledges
    ripples: float               # m: height of the sand ripples (shading)
    gravel: float                # 0 … 1: how much of the ground is gravel and shell
    rock: float                  # 0 … 1: how much of the ground is bare rock
    pits: float                  # burrows and pits in the mud (0 … 1)
    pebbles: float               # shares of the cells that hold one, at "how much" 0.5
    shells: float
    stones: float
    boulders: float
    boulder_size: tuple = (0.45, 1.5)       # m across
    bare: float = 0.25                       # share of the ground that is a tongue of fine smooth sand,
    banks: float = 0.10                      # ... a shell bank,
    muck: float = 0.15                       # ... a dark patch,
    clay: float = 0.0                        # ... a strip of clay
    rooted: float = 0.0                      # share of the places on bare rock where a plant can hold on


class MeshBuf(_MeshBuf):
    """The plants' mesh buffer, for shapes whose faces have three, four or more corners in one go."""

    def faces(self, faces, mat: str, base: int = 0, u=None):
        if isinstance(faces, np.ndarray):
            return super().faces(faces, mat, base, u)
        sizes = np.array([len(f) for f in faces])
        for k in np.unique(sizes):
            super().faces([f for f, n in zip(faces, sizes) if n == k], mat, base,
                          None if u is None else np.asarray(u)[sizes == k])


SAND = ((0.21, 0.175, 0.12), (0.125, 0.110, 0.080))
FLOORS = {f.key: f for f in (
    Floor("SAND", "Sand", "Rippled sand with shells, patches of coarser ground and a stone here and there",
          *SAND, waves=0.30, mega=0.09, hollows=0.10, ledges=0.0, ripples=0.022, gravel=0.30, rock=0.0, pits=0.0,
          pebbles=0.09, shells=0.22, stones=0.016, boulders=0.009, boulder_size=(0.5, 1.0), bare=0.30, banks=0.14, muck=0.18, clay=0.08),
    Floor("GRAVEL", "Gravel and stones", "Gravel, shells and stones in every size, sand between them",
          (0.15, 0.128, 0.092), (0.075, 0.068, 0.054), waves=0.26, mega=0.05, hollows=0.12, ledges=0.0, ripples=0.008,
          gravel=0.62, rock=0.0, pits=0.0, pebbles=0.90, shells=0.30, stones=0.42, boulders=0.065,
          boulder_size=(0.5, 1.2), bare=0.27, banks=0.14, muck=0.24, clay=0.07),
    Floor("BOULDERS", "Stones and boulders", "Boulders half sunk in, each in its hollow, stones and gravel round them",
          (0.15, 0.130, 0.095), (0.078, 0.070, 0.056), waves=0.34, mega=0.04, hollows=0.16, ledges=0.0, ripples=0.012,
          gravel=0.60, rock=0.0, pits=0.0, pebbles=0.60, shells=0.20, stones=0.80, boulders=0.85,
          boulder_size=(0.7, 2.6), bare=0.22, banks=0.10, muck=0.16, clay=0.05),
    Floor("MUD", "Mud", "Smooth dark mud with burrows and small mounds, hardly a stone",
          (0.070, 0.062, 0.045), (0.036, 0.034, 0.028), waves=0.22, mega=0.0, hollows=0.10, ledges=0.0, ripples=0.003,
          gravel=0.04, rock=0.0, pits=1.0, pebbles=0.01, shells=0.08, stones=0.004, boulders=0.003,
          boulder_size=(0.4, 0.8), bare=0.20, banks=0.07, muck=0.28, clay=0.10),
    Floor("ROCK", "Rock", "Bare rock in ledges and cracks, sand in the low places",
          (0.16, 0.136, 0.098), (0.080, 0.074, 0.060), waves=0.30, mega=0.0, hollows=0.05, ledges=1.1, ripples=0.012,
          gravel=0.30, rock=1.0, pits=0.0, pebbles=0.25, shells=0.12, stones=0.16, boulders=0.15,
          boulder_size=(0.5, 1.8), bare=0.20, banks=0.10, muck=0.12, clay=0.0, rooted=0.70),
)}
DEFAULT_FLOOR = "SAND"

# How many: site surveys in the North Sea call 40 boulders on a hectare a boulder field (Energinet, ens.dk/media/5247): Gravel has
# about 70, Sand 10, Stones and boulders 290 (over half a metre, tests). Things people left behind are drawn far closer together than they
# lie (trawls find 66 – 166 pieces on a km², edepot.wur.nl/701896): who ticks the box wants to see one.
# the things: metres between the cells of each kind, one per cell at most
CELLS = {"pebbles": 0.28, "shells": 0.55, "stones": 0.60, "boulders": 3.6, "left": 12.0, "litter": 1.1, "casts": 0.55, "rooted": 0.8}
SIZES = {"pebbles": (0.026, 0.12), "shells": (0.03, 0.10), "stones": (0.11, 0.49), "litter": (0.14, 0.60),
         "casts": (0.05, 0.10), "rooted": (0.45, 1.6)}
SEEDS = {"pebbles": 11, "shells": 23, "stones": 37, "boulders": 53, "left": 71, "litter": 83, "casts": 97, "rooted": 113}
# what each kind makes of the place it is in: the factor on its share on smooth sand, a shell bank, a dark patch, clay;
# how much it follows the coarse ground, the drifts (1.5 m heaps and gaps), the stone fields and the ripples' troughs
# (0 … 1); and its share round a boulder's lee side (broken pieces, shells and wrack that came to rest there)
HABIT = {"pebbles": dict(bare=0.02, banks=0.6, muck=0.15, clay=0.25, coarse=1.0, drift=1.0, field=0.3, trough=0.8, lee=0.55),
         "shells": dict(bare=0.04, banks=5.0, muck=0.15, clay=0.05, coarse=0.2, drift=0.8, field=0.0, trough=0.6, lee=0.30),
         "stones": dict(bare=0.05, banks=0.5, muck=0.5, clay=0.3, coarse=0.5, drift=0.3, field=1.0, trough=0.0, lee=0.75),
         "boulders": dict(bare=0.45, banks=0.6, muck=0.9, clay=0.5, coarse=0.3, drift=0.0, field=0.7, trough=0.0, lee=0.0),
         "litter": dict(bare=0.3, banks=0.8, muck=2.6, clay=0.3, coarse=0.0, drift=0.5, field=0.0, trough=0.0, lee=0.35),
         "casts": dict(bare=2.2, banks=0.0, muck=0.9, clay=0.0, coarse=-0.8, drift=0.9, field=0.0, trough=0.0, lee=0.0),
         "rooted": dict(bare=0.0, banks=0.0, muck=0.6, clay=0.0, coarse=0.0, drift=0.0, field=0.6, trough=0.0, lee=0.0)}
LITTER = {"SAND": (0.10, 0.03), "GRAVEL": (0.10, 0.02), "BOULDERS": (0.14, 0.02), "MUD": (0.10, 0.09), "ROCK": (0.12, 0.05)}
LEFT_SHARE = 0.75                          # of the cells of the things people left behind
NEAR = (16.0, 26.0)                        # m from the camera: pebbles and shells whole … gone (smaller than a pixel)
SUNK = {"pebbles": 0.35, "shells": 0.25, "stones": 0.30, "boulders": 0.28, "litter": 0.30,
        "casts": 0.28}                     # share of the size in the ground
BURY = {"pebbles": 0.18, "stones": 0.15, "boulders": 0.12}       # ... and up to this much deeper: some half under the sand
# m: (whole down to, none from) – how deep each plant grows; they need light. MarLIN: kelp forest gives way to dense red weed
# from about 15 m (habitat 171), bushy brown sea oak 0 – 20 m (258), green threads 0 – 10 m (157); the 30 m of the red weed
# and where each starts to thin are assumptions.
PLANT_DEPTH = {"kelp": (8.0, 18.0), "bush": (10.0, 20.0), "red": (18.0, 30.0), "turf": (6.0, 10.0)}
PLANT_ON = {"kelp": 0.42, "bush": 0.26, "red": 0.24, "turf": 0.18}      # m: the smallest stone it holds on to
PLANT_SIZE = {"kelp": (0.7, 1.7), "bush": (0.25, 0.75), "red": (0.07, 0.21), "turf": (0.04, 0.09)}        # m high


def level(cover: float) -> float:
    """Where Blender's noise (about normal: 0.5 ± :data:`NOISE_SD`) must be cut so that ``cover`` of the ground lies above."""
    return 2.0 if cover <= 0 else 0.5 + NOISE_SD * NormalDist().inv_cdf(1.0 - min(cover, 0.95))


NOISE_SD = 0.115


def share(kind: str, floor: Floor, much: float) -> float:
    """The share of this kind's cells that hold one, ``much`` 0 … 1 (0.5 = the floor's own)."""
    own = LITTER[floor.key][kind == "casts"] if kind in ("litter", "casts") else getattr(floor, kind)
    return min(own * 2.0 * min(max(float(much), 0.0), 1.0), 0.95)


def plant_share(kind: str, depth: float, much: float = 0.5) -> float:
    """0 … 1: how much of this plant grows at ``depth`` m (``much`` 0.5 = usual)."""
    a, b = PLANT_DEPTH[kind]
    return min(max((b - float(depth)) / (b - a), 0.0), 1.0) * min(1.0, 0.4 + 1.2 * float(much)) * (much > 0)


# ---- where the detail is made ----------------------------------------------------------------------------------
MARGIN = (12.0, 48.0)                      # m: how far past the box's walls (what shows through the water fades)
STEP = (0.4, 1.6)                          # m between the ground's points: a render, the 3D view
MAX_POINTS = (160_000, 15_000)


def margin(clarity: float) -> float:
    return min(max(1.3 * float(clarity), MARGIN[0]), MARGIN[1])


def window(box: dict, clarity: float) -> tuple:
    """(x, y, size x, size y) of the rectangle along x and y the detail is made in: round the cut-away box and
    :func:`margin` past it (world)."""
    ox, oy = box["origin"][:2]
    ux, uy = box["dir"][:2]
    L, W = float(box["length"]), float(box["width"])
    m = margin(clarity)
    sx = abs(ux) * L + abs(uy) * W + 2 * m
    sy = abs(uy) * L + abs(ux) * W + 2 * m
    return ox + ux * L / 2, oy + uy * L / 2, sx, sy


def step(size_x: float, size_y: float, view: bool = False) -> float:
    """Metres between the ground's points: ``STEP``, more in a very big window (``MAX_POINTS``)."""
    return max(STEP[int(view)], math.sqrt(size_x * size_y / MAX_POINTS[int(view)]))


# ---- the clear ways ---------------------------------------------------------------------------------------------
# Flat pieces of ground nothing stands on: under a cable along its lay, round what stands on or in the bed.
CABLE_WAY = (0.7, 7.0)                     # m, x the cable's Ø: half the width of its way
PART_WAY = 0.25                            # m past a part's outline
SCOUR = (0.22, 1.0, 1.3)                   # scour at a pile: depth 0.22 x its width, at most 1 m; it reaches 1.3 x
MIN_PILE = 0.3                             # m: a part this wide and more gets a scour hollow


@dataclass(frozen=True)
class Way:
    """A flat outline (n x 2, convex, anticlockwise, world). ``scour`` m deep, ``reach`` m wide round it."""
    points: tuple
    scour: float = 0.0
    reach: float = 0.0


def hull(points) -> np.ndarray:
    """The convex hull (anticlockwise) of points x, y; fewer than 3 different ones: a small square round them."""
    pts = sorted({(round(float(x), 5), round(float(y), 5)) for x, y in np.asarray(points, float)[:, :2]})

    def half(it):
        out = []
        for p in it:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 1e-12:
                out.pop()
            out.append(p)
        return out[:-1]
    h = half(pts) + half(reversed(pts)) if len(pts) > 2 else []
    if len(h) < 3:
        a = np.array(pts, float)
        lo, hi = a.min(0) - 0.01, a.max(0) + 0.01
        return np.array([(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])])
    return np.array(h)


def grown(outline, by: float) -> np.ndarray:
    """A convex outline made ``by`` m bigger all round (the hull of small octagons at its corners)."""
    a = np.arange(8) * math.pi / 4 + math.pi / 8
    ring = np.column_stack([np.cos(a), np.sin(a)]) * by / math.cos(math.pi / 8)
    return hull((np.asarray(outline, float)[:, None, :] + ring[None]).reshape(-1, 2))


def cable_way(at, direction, diameter: float, length: float, side: float = 0.0) -> Way:
    """The way of a cable that lies along ``direction`` through ``at``: ``length`` m both ways (the ground slides along
    it, so it is clear before the cable comes down and after it). ``side``: how far it strays from the line."""
    u = np.asarray(direction, float)[:2]
    u = u / max(float(np.hypot(*u)), 1e-9)
    v = np.array((-u[1], u[0]))
    h = max(CABLE_WAY[0], CABLE_WAY[1] * float(diameter)) + abs(float(side))
    p = np.asarray(at, float)[:2]
    return Way(tuple(map(tuple, (p - u * length - v * h, p + u * length - v * h, p + u * length + v * h,
                                 p - u * length + v * h))))


def part_way(outline, below: float, slide=None, length: float = 0.0) -> Way:
    """The way round a part that touches the bed; ``below``: how far it goes down into it (a pile gets a scour hollow).
    ``slide``: the bed slides along this direction: the part's way is the whole strip it passes, and no hollow."""
    h = grown(outline, PART_WAY)
    if slide is not None:
        u = np.asarray(slide, float)[:2]
        u = u / max(float(np.hypot(*u)), 1e-9)
        return Way(tuple(map(tuple, hull(np.concatenate([h - u * length, h + u * length])))))
    wide = float(np.min(np.ptp(h, axis=0)))
    if below < 0.5 or wide < MIN_PILE:
        return Way(tuple(map(tuple, h)))
    return Way(tuple(map(tuple, h)), min(SCOUR[0] * wide, SCOUR[1]), max(SCOUR[2] * wide, 1.0))


def outline(points, n: int = 64) -> np.ndarray:
    """:func:`hull` of many points, quicker: only the farthest ones in ``n`` directions (at 10 m from the middle at most
    12 mm inside the true outline; a way is :data:`PART_WAY` wider)."""
    p = np.asarray(points, float)[:, :2]
    if len(p) > 2 * n:
        a = np.arange(n) * 2 * math.pi / n
        p = p[np.unique(np.argmax(p @ np.array((np.cos(a), np.sin(a))), axis=0))]
    return hull(p)


def area(points) -> float:
    p = np.asarray(points, float)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def swept(outlines: list, slack: float = 0.05) -> list:
    """The ground a part passes over in a film: ``outlines`` = where it stands at one moment after the other (convex, the way
    between two is straight). As few convex outlines as cover it, each at most ``slack`` (or 0.5 m²) bigger than needed."""
    out, cur, full, last = [], None, 0.0, None
    for o in outlines:
        o = np.asarray(o, float)
        if cur is None:
            cur, full, last = o, area(o), o
            continue
        if inside(o, cur):
            last = o
            continue
        step = hull(np.concatenate([last, o]))
        new = hull(np.concatenate([cur, o]))
        need = full + area(step) - area(last)
        if area(new) - need <= max(slack * need, 0.5):
            cur, full = new, need
        else:
            out.append(cur)
            cur, full = step, area(step)
        last = o
    return out + ([cur] if cur is not None else [])


def tallest(floor: Floor, depth: float, much: float = 0.5, left: bool = False) -> float:
    """m: how high above the bed's own level anything on this floor stands (measured on all five, tests/test_floor_ways.py):
    a part lower than this over the bed needs free ground under it."""
    if much <= 0:
        return 0.35
    rock = 0.31 * floor.boulder_size[1] + 0.32 * floor.ledges
    # (a small stone carries no big kelp: as the things' node group has it)
    kelp = 1.35 * (0.55 + 0.45 * min(max((floor.boulder_size[1] - PLANT_ON["kelp"]) / (1.3 - PLANT_ON["kelp"]), 0.0), 1.0))
    grows = {k: h for k, h in (("kelp", kelp), ("bush", 0.60), ("red", 0.20), ("turf", 0.20)) if plant_share(k, depth, much) > 0}
    small = max((grows.get(k, 0.0) for k in ("red", "turf")))
    return max(rock + max(grows.values(), default=0.0), 1.2 + small if left else 0.0, 0.35)


def merged(ways: list, limit: int = 200) -> list:
    """The ways, without those that lie inside another flat one (bolts on a frame), biggest first. Past ``limit`` a small one
    goes together with the one beside it (a little more ground is free; nothing ever stands in a part)."""
    if not ways:
        return []
    lim = np.array([(*np.min(w.points, 0), *np.max(w.points, 0)) for w in ways])
    big = np.argsort(-(lim[:, 2] - lim[:, 0]) * (lim[:, 3] - lim[:, 1]), kind="stable")
    out, box = [], np.empty((0, 4))
    for i in big:
        w, b = ways[i], lim[i]
        near = np.nonzero((box[:, 0] <= b[0] + 1e-9) & (box[:, 1] <= b[1] + 1e-9) & (box[:, 2] >= b[2] - 1e-9)
                          & (box[:, 3] >= b[3] - 1e-9))[0]
        if any((out[k].scour > 0 or w.scour == 0) and inside(w.points, out[k].points) for k in near):
            continue
        if len(out) < limit:
            out.append(w)
            box = np.concatenate([box, b[None]])
            continue
        lo, hi = np.minimum(box[:, :2], b[:2]), np.maximum(box[:, 2:], b[2:])
        k = int(np.argmin(np.prod(hi - lo, axis=1) - np.prod(box[:, 2:] - box[:, :2], axis=1)))
        o = out[k]
        out[k] = Way(tuple(map(tuple, hull(np.concatenate([o.points, w.points])))), o.scour, o.reach)
        box[k] = (*lo[k], *hi[k])
    return out


def inside(points, outline) -> bool:
    """Every point lies in the convex anticlockwise ``outline``."""
    p, q = np.asarray(points, float), np.asarray(outline, float)
    e = np.roll(q, -1, 0) - q
    d = p[:, None, :] - q[None]
    return bool(np.all(e[None, :, 0] * d[..., 1] - e[None, :, 1] * d[..., 0] >= -1e-9))


# ---- the shapes -------------------------------------------------------------------------------------------------
# All made here, about 1 m across at scale 1 (the things people left behind: their real size). ``MeshBuf.m`` = the
# material of each face (``blender/ocean_floor.LOOKS``). z = 0 is the ground a stone lies in.
ROCKS = ("round", "sharp", "slab", "broken", "round", "sharp", "round", "slab", "sharp", "broken", "round", "slab",
         "round", "sharp")                 # in this order: neighbouring cells take shapes 3, 5, 2 or 8 further on
FEET = 14                                   # places on each stone a plant can stand
PLANTS = ("kelp", "bush", "red", "turf")
VARIANTS = {"rock": len(ROCKS), "pebble": 12, "shell": 5, "litter": 5, "casts": 2, "kelp": 6, "bush": 4, "red": 4, "turf": 3}


def _cut(v, n, d: float):
    """Points past the plane n · x = d go onto it."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    return v - np.maximum(v @ n - d, 0.0)[:, None] * n


def _facets(v, rng, count: int, lo: float, hi: float, flat: float = 1.0):
    for _ in range(count):
        n = rng.normal(size=3) * (1.0, 1.0, flat)
        v = _cut(v, n, rng.uniform(lo, hi))
    return v


def _wobble(v, amount: float, seed: int, scale: float = 1.0):
    p = v * 2.0 * scale
    n = (fbm(p[:, 0], p[:, 1], 1.0, 4, seed) + fbm(p[:, 1], p[:, 2], 1.0, 4, seed + 7)
         + fbm(p[:, 2], p[:, 0], 1.0, 4, seed + 13)) / 3
    return v * (1.0 + amount * n)[:, None]


def _lopsided(v, rng):
    """A ball pushed out here and in there: smooth, and no two alike."""
    r = 1.0
    for k, amp in ((1.6, 0.20), (2.6, 0.11), (3.6, 0.06)):
        d = rng.normal(size=3)
        r = r + amp * np.sin(k * (v @ d) / np.linalg.norm(d) + rng.uniform(0, 2 * math.pi))
    return v * np.asarray(r)[:, None]


def stone(variant: int, lod: str = "DETAILED") -> MeshBuf:
    """A stone 1 m long lying in the ground (z = 0): worn round, sharp-edged, a layered slab, or broken with the piece
    that came off beside it. ``lod`` VIEW: the same shape in few triangles, for the 3D view."""
    kind, seed = ROCKS[variant % len(ROCKS)], 100 + 17 * variant
    rng = np.random.default_rng(seed)
    v, f = icosphere({"DETAILED": 3, "VIEW": 1}.get(lod, 2))
    b, extra = MeshBuf(), None
    if kind == "round":
        v = _wobble(_lopsided(v, rng), 0.22, seed)
        a, few = rng.uniform(-0.45, 0.45), rng.integers(0, 3)
        v = _facets(v, rng, int(few), 0.62, 0.8) * (1.0, rng.uniform(0.48, 0.95), rng.uniform(0.5, 0.85))
        v = np.column_stack([v[:, 0] * math.cos(a) - v[:, 2] * math.sin(a), v[:, 1],
                             v[:, 0] * math.sin(a) + v[:, 2] * math.cos(a)])        # one end higher
        top, deep = rng.uniform(0.20, 0.40), 0.22
    elif kind == "sharp":
        v = _facets(_wobble(v, 0.12, seed) * 1.35, rng, 13, 0.60, 0.92)
        v = _cut(v, (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), 1.0), 0.50)              # a top, no point
        v = _wobble(v, 0.10, seed + 3, 2.6) * (1.0, rng.uniform(0.6, 0.9), rng.uniform(0.7, 1.05))
        top, deep = rng.uniform(0.32, 0.46), 0.22
    elif kind == "slab":
        v = _facets(v * 1.5, rng, 9, 0.75, 1.05, 0.05)
        v = _cut(_cut(v, (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 1), 0.24), (0, 0, -1), 0.24)
        layer = np.floor((v[:, 2] + 0.24) / 0.12)
        shift = rng.uniform(-0.07, 0.07, (6, 2))[np.clip(layer, 0, 5).astype(int)]
        v = _wobble(np.column_stack([v[:, :2] * (1.0 - 0.05 * layer)[:, None] + shift, v[:, 2]]), 0.07, seed, 1.5)
        top, deep = rng.uniform(0.13, 0.21), 0.12
    else:
        whole = _wobble(_lopsided(v, rng), 0.25, seed) * (1.0, rng.uniform(0.7, 0.95), rng.uniform(0.65, 0.85))
        a = rng.uniform(-0.6, 0.6)
        n = np.array((math.cos(a), math.sin(a), rng.uniform(0.1, 0.5)))
        v = _cut(_cut(whole, n, 0.28), (-n[1], n[0], 0.7), 0.55)
        face = np.abs(v @ (n / np.linalg.norm(n)) - 0.28) < 1e-6
        v = v + (0.05 * np.sin(9.0 * v[:, 1] + 1.3 * seed) * np.sin(8.0 * v[:, 2] + 0.7 * seed) * face)[:, None] * n
        extra = _facets(whole * 0.45, rng, 6, 0.2, 0.34) + n * (0.88, 0.88, 0.0) + (0.0, 0.0, 0.03)
        top, deep = rng.uniform(0.26, 0.36), 0.25
    long = max(float(np.ptp((v if extra is None else np.concatenate([v, extra]))[:, :2], axis=0).max()), 1e-6)
    v = v / long
    tall = float(np.ptp(v[:, 2]))
    v[:, 2] = (v[:, 2] - v[:, 2].max()) * max(1.0, (top + deep) / tall) + top           # (its foot is always in the ground)
    low = np.clip((0.4 * top - v[:, 2]) / (0.4 * top + deep), 0.0, 1.0)
    v[:, :2] *= (1.0 + (0.16 if kind != "slab" else 0.08) * low)[:, None]          # wider in the ground: nothing hangs over it
    v[:, 2] = np.maximum(v[:, 2], -deep)              # flat underneath: nobody sees it
    b.add(v, f, "rock")
    if extra is not None:
        e = extra / long
        e[:, 2] += rng.uniform(0.08, 0.13) - e[:, 2].max()
        b.add(np.column_stack([e[:, :2], np.maximum(e[:, 2], -0.1)]), f, "rock")
    wide = float(np.ptp(b.verts()[:, :2], axis=0).max())
    b.shift = 0.5 * (b.verts()[:, :2].max(0) + b.verts()[:, :2].min(0))
    b.v = [(x - (*b.shift, 0.0)) * (1.0 / wide, 1.0 / wide, 1.0) for x in b.v]
    return b


def feet(variant: int) -> np.ndarray:
    """:data:`FEET` places (x, y, z) on top of a stone, the middle ones first: where plants hold on."""
    b = stone(variant)
    v = b.v[0]
    f = np.array(b.f[: 2 * (len(v) - 2)])
    n = np.zeros_like(v)
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], c)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    good = v[(n[:, 2] > 0.45) & (v[:, 2] > 0.45 * v[:, 2].max())]
    mid = good.mean(0)
    out = [good[np.argmin(np.hypot(*(good - mid)[:, :2].T))]]
    while len(out) < FEET:                             # each next one as far as it can be from the ones before
        d = np.min([np.hypot(*(good - p)[:, :2].T) for p in out], axis=0)
        out.append(good[np.argmax(d * (1.0 - 0.5 * (len(out) < 3)))])
    order = np.argsort([np.hypot(*(p - mid)[:2]) for p in out], kind="stable")
    return np.array(out)[order] - (0.0, 0.0, 0.012)


PEBBLES = ((0.90, 0.80, 0), (0.75, 0.30, 0), (0.42, 0.36, 0), (0.80, 0.55, 5), (0.62, 0.50, 0), (0.95, 0.22, 0), (0.55, 0.45, 7),
           (0.34, 0.24, 2), (0.85, 0.60, 2), (0.70, 0.20, 4), (0.50, 0.50, 0), (0.80, 0.42, 9))      # wide, high, broken faces


def pebble(variant: int) -> MeshBuf:
    """A pebble 1 m long, a third of it in the ground: round, flat, long or broken."""
    wide, high, cuts = PEBBLES[variant % len(PEBBLES)]
    rng = np.random.default_rng(700 + variant)
    v, f = icosphere(2)
    v = _facets(_lopsided(v, rng), rng, cuts, 0.45, 0.8) * (1.0, wide, high)
    v = v / np.ptp(v[:, 0])
    v[:, 2] -= v[:, 2].min() + 0.35 * np.ptp(v[:, 2])
    b = MeshBuf()
    b.add(v, f, "pebble")
    return b


def _valve(b: MeshBuf, long, high: float, ribs: float, mat: str, at=(0.0, 0.0), turn: float = 0.0, keep: float = 1.0,
           pointed: float = 0.72):
    """Half a shell lying on its rim: ``long`` = its size x, y; ``keep`` < 1: a broken piece of it."""
    n, m = 15, 5
    pts = [(0.0, -0.36 * long[1], 0.10)]
    for j in range(1, m + 1):
        r = j / m
        for i in range(n):
            a = math.pi * (0.5 + (2 * i / (n - 1) * keep - 1.0) * pointed)
            rib = 1.0 + (ribs if i % 2 else 0.0) * r
            pts.append((0.5 * long[0] * math.cos(a) * r * rib, long[1] * (math.sin(a) * 0.86 * r * rib - 0.36),
                        0.10 + high * math.sin(math.pi * min(r, 0.97)) ** 0.8 * (1.0 - 0.35 * r) - 0.1 * r ** 4))
    p = np.array(pts)
    c, q = math.cos(turn), math.sin(turn)
    p = np.column_stack([p[:, 0] * c - p[:, 1] * q + at[0], p[:, 0] * q + p[:, 1] * c + at[1], p[:, 2]])
    f = [(0, 1 + i, 2 + i) for i in range(n - 1)]
    for j in range(m - 1):
        k, e = 1 + j * n, 1 + (j + 1) * n
        f += [(k + i, e + i, e + i + 1, k + i + 1) for i in range(n - 1)]
    b.add(p, f, mat)


def shell(variant: int = 0) -> MeshBuf:
    """0 scallop, 1 mussel (both halves, open), 2 razor, 3 whelk, 4 broken pieces; about 1 m."""
    b = MeshBuf()
    if variant == 0:
        _valve(b, (1.0, 1.0), 0.22, 0.06, "shell")
    elif variant == 1:
        _valve(b, (0.48, 1.05), 0.26, 0.0, "mussel", (0.24, 0.0), 0.35, pointed=0.80)
        _valve(b, (0.48, 1.05), 0.22, 0.0, "mussel", (-0.24, 0.0), -0.30, pointed=0.80)
    elif variant == 2:                       # a long flat half pipe, a little bent
        t, a = np.linspace(-0.75, 0.75, 9), np.linspace(0, math.pi, 7)
        p = [(x, 0.10 * math.cos(q) + 0.10 * x * x, 0.05 + 0.09 * math.sin(q)) for x in t for q in a]
        b.add(p, [(i * 7 + j, i * 7 + j + 1, (i + 1) * 7 + j + 1, (i + 1) * 7 + j) for i in range(8) for j in range(6)], "razor")
    elif variant == 3:                       # turns that grow towards the mouth
        t = np.linspace(0, 1, 46)
        a, r = t * 2 * math.pi * 4.5, 0.02 + 0.20 * t ** 1.4
        tube(b, np.column_stack([0.55 - 0.95 * t ** 0.8, r * np.cos(a) * 0.8, 0.20 + r * np.sin(a) * 0.8]), 0.02 + 0.17 * t ** 1.3,
             "whelk", 8)
    else:
        rng = np.random.default_rng(41)
        for k in range(4):
            x, y = 0.34 * math.cos(1.7 * k), 0.34 * math.sin(1.7 * k)
            _valve(b, (rng.uniform(0.5, 0.8), rng.uniform(0.5, 0.8)), rng.uniform(0.05, 0.14), 0.05 * (k % 2),
                   ("shell", "razor", "mussel", "shell")[k], (x, y), rng.uniform(0, 6), rng.uniform(0.35, 0.6))
    return b


def litter(variant: int) -> MeshBuf:
    """What the water left: 0, 1 a piece of waterlogged wood; 2, 3 torn-off dead weed; 4 twigs. About 1 m long."""
    rng = np.random.default_rng(800 + variant)
    b = MeshBuf()
    if variant == 0:                         # a worn branch with a stump
        t = np.linspace(-0.5, 0.5, 12)
        p = np.column_stack([t, 0.10 * np.sin(4 * t + 1), 0.05 + 0.03 * np.sin(7 * t)])
        tube(b, p, 0.045 + 0.018 * np.sin(9 * t) + 0.02 * (t < -0.3), "wood", 7)
        tube(b, [p[7], p[7] + (0.10, 0.14, 0.06)], [0.030, 0.012], "wood", 6)
    elif variant == 1:                       # a split plank
        for y, long in ((-0.045, 0.5), (0.035, 0.38)):
            e = [(-long, y - 0.04), (long, y - 0.035), (long + rng.uniform(0.02, 0.1), y), (long - 0.03, y + 0.035), (-long, y + 0.04)]
            _loft(b, [[(x, q, z) for x, q in e] for z in (0.0, 0.045)], "wood")
    elif variant == 4:
        for _ in range(7):
            a, c = rng.uniform(0, math.pi), rng.uniform(-0.25, 0.25, 2)
            d = np.array((math.cos(a), math.sin(a), 0.0)) * rng.uniform(0.12, 0.3)
            m = np.array((*c, rng.uniform(0.02, 0.07)))
            tube(b, [m - d, m + rng.normal(0, 0.02, 3), m + d], [0.012, 0.010, 0.005], "wood", 5)
    else:                                    # flat, half in the sand
        for _ in range(9):
            a = rng.uniform(-0.7, 0.7) + (math.pi if rng.random() < 0.35 else 0.0)
            n, p = 12, [np.array((*rng.normal(0, 0.10, 2), 0.03))]
            for i in range(n - 1):
                a += rng.normal(0, 0.28)
                p.append(p[-1] + (0.045 * math.cos(a), 0.045 * math.sin(a), 0.0))
            p = np.array(p)
            p[:, 2] = 0.03 + 0.03 * np.sin(np.arange(n) * 0.9 + rng.uniform(0, 6))
            w = (0.032 if variant == 2 else 0.014) * np.minimum(1, 3.5 * np.linspace(0.1, 0, n) + 0.8)
            d = np.gradient(p[:, :2], axis=0)
            q = np.array((-d[:, 1].mean(), d[:, 0].mean(), 0.0))
            _ribbon(b, p, w, q / max(np.linalg.norm(q), 1e-9), "wrack", 0.008, rng.uniform(0, 6))
    return b


def cast(variant: int) -> MeshBuf:
    """A lugworm's cast: strings of sand in a coiled heap, 1 m wide (some centimetres in the picture)."""
    rng = np.random.default_rng(850 + variant)
    b = MeshBuf()
    n = 90
    t = np.linspace(0, 1, n)
    a = np.cumsum(rng.normal(0.42, 0.22, n))
    r = 0.40 * (1.0 - 0.72 * t) * (1.0 + 0.2 * np.sin(t * 23))
    tube(b, np.column_stack([r * np.cos(a), r * np.sin(a) * (0.8 + 0.2 * variant), 0.03 + 0.20 * t ** 1.3]), np.full(n, 0.062),
         "sand", 6)
    return b


# ---- the plants (1 m high, their foot at 0, all bent over by the current towards +x)


def _ribbon(b: MeshBuf, path, wide, side, mat: str, ruffle: float = 0.0, phase: float = 0.0,
            flat: bool = False):
    """A flat leaf along ``path`` (n x 3), ``wide`` = half its width at each point, with a middle line; ``ruffle`` = how
    far its edges wave up and down (m); ``flat``: without the middle line, half the triangles."""
    p, w, s = np.asarray(path, float), np.asarray(wide, float), np.asarray(side, float)
    n = len(p)
    if flat:
        b.add(np.stack([p - s * w[:, None], p + s * w[:, None]], 1).reshape(-1, 3),
              [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], mat)
        return
    up = np.cross(np.gradient(p, axis=0), s)
    up /= np.maximum(np.linalg.norm(up, axis=1), 1e-9)[:, None]
    wave = ruffle * np.sin(np.arange(n) * 0.62 + phase)
    v = np.stack([p - s * w[:, None] + up * wave[:, None], p, p + s * w[:, None] + up * (ruffle * np.sin(np.arange(n) * 0.81 + phase + 2.0))[:, None]], 1)
    b.add(v.reshape(-1, 3), [q for i in range(n - 1) for q in ((3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3),
                                                              (3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4))], mat)


def _bent(root, length: float, up: float, turn: float, n: int, rng, wander: float = 0.06):
    """A line from ``root`` that starts at the angle ``up`` (rad above the ground, turned by ``turn``) and is bent over to
    +x by the current the further it goes."""
    d = np.array((math.cos(up) * math.cos(turn), math.cos(up) * math.sin(turn), math.sin(up)))
    out = [np.asarray(root, float)]
    for i in range(n - 1):
        t = i / (n - 1)
        now = d * (1.0 - t) ** 1.2 + np.array((1.0, 0.0, 0.10)) * (0.25 + t) + rng.normal(0, wander, 3)
        out.append(out[-1] + now / np.linalg.norm(now) * length / (n - 1))
    p = np.array(out)
    p[1:, 2] = np.maximum(p[1:, 2], 0.03)
    return p


def _sway(root, length: float, up: float, turn: float, droop: float, flow: float, n: int, rng, wander: float = 0.0):
    """A line from ``root`` that starts ``up`` rad above the ground, heading ``turn``; along its length it sinks by ``droop`` rad
    and swings ``flow`` (0 … 1) of the way round to the current (+x)."""
    t = np.linspace(0, 1, n - 1)
    el = up - droop * t ** 1.3 + rng.normal(0, 1, n - 1) * wander
    az = turn * (1.0 - flow * np.minimum(1.6 * t, 1.0)) + rng.normal(0, 1, n - 1) * wander
    d = np.column_stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    p = np.concatenate([[np.zeros(3)], np.cumsum(d, 0) * length / (n - 1)]) + np.asarray(root, float)
    p[1:, 2] = np.maximum(p[1:, 2], 0.015)
    return p


def _hand(b: MeshBuf, root, head: float, size: float, straps: int, spread: float, split: float, up: float, droop: float, rng, mat: str,
          n: int = 14):
    """A leaf like a hand: whole at its foot, split into ``straps`` further out (from ``split`` of its length on), arching over;
    ``head`` = the way it points (0 = down the current)."""
    t = np.linspace(0, 1, n)
    step = spread / straps
    for i in range(straps):
        fan = (i + 0.5) * step - spread / 2
        long = size * (1.0 - 0.28 * (2 * fan / spread) ** 2) * rng.uniform(0.86, 1.08)
        p = _sway(root, long, up - 0.25 * abs(fan), head + fan, droop * rng.uniform(0.85, 1.25), 0.45, n, rng)
        p[:, 2] += 0.030 * size * np.sin(5.5 * t + 1.7 * i) * np.maximum(t - split, 0)
        r = t * long
        whole = 0.55 * step * r + 0.004 * size                        # (as wide as its share of the hand)
        most = 0.55 * step * split * long + 0.004 * size
        w = np.where(t < split, whole, most * (1.0 - 0.15 * (t - split) / (1 - split))) * np.sqrt(np.clip((1.0 - t) / 0.16, 0.0004, 1))
        d = np.gradient(p, axis=0)
        q = np.cross((0, 0, 1.0), d)
        q /= np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]
        _leaf(b, p, w, q, mat, 0.012 * size, i, across=5 if mat == "kelp" and size > 0.5 else 3, twist=(0.0, rng.uniform(-1.3, 1.3)))


def _leaf(b: MeshBuf, path, wide, side, mat: str, ruffle: float = 0.0, phase: float = 0.0, waves: float = 9.0,
          across: int = 5, twist: tuple = (0.0, 0.0)):
    """A leaf with a rounded cross-section and waved edges: ``across`` points from edge to edge; ``twist``: rad it is turned about
    its own line at its foot, at its tip."""
    p, w, s = np.asarray(path, float), np.asarray(wide, float), np.broadcast_to(np.asarray(side, float), np.shape(path))
    n = len(p)
    up = np.cross(np.gradient(p, axis=0), s)
    up /= np.maximum(np.linalg.norm(up, axis=1), 1e-9)[:, None]
    turn = np.linspace(*twist, n)[:, None]
    s, up = s * np.cos(turn) + up * np.sin(turn), up * np.cos(turn) - s * np.sin(turn)
    e = np.linspace(-1, 1, across)
    t = np.linspace(0, 1, n)[:, None]
    wave = ruffle * np.abs(e) ** 2 * np.sin(waves * 2 * math.pi * t * 0.5 + phase + np.where(e < 0, 1.9, 0.0) + 0.6 * np.sin(11 * t))
    v = p[:, None] + s[:, None] * (e[None, :, None] * w[:, None, None]) + up[:, None] * (
        wave - 0.12 * w[:, None] * np.abs(e) ** 2)[:, :, None]
    k = across
    b.add(v.reshape(-1, 3), [(k * i + j, k * i + j + 1, k * i + k + j + 1, k * i + k + j)
                             for i in range(n - 1) for j in range(k - 1)], mat)


def _holdfast(b: MeshBuf, at, r: float, mat: str, n: int = 7):
    for q in np.linspace(0, 2 * math.pi, n, endpoint=False):
        c = np.array((math.cos(q), math.sin(q), 0.0))
        tube(b, [np.add(at, (0, 0, 0.9 * r)), np.add(at, 0.6 * r * c + (0, 0, 0.45 * r)), np.add(at, 1.1 * r * c - (0, 0, 0.15 * r))],
             [0.22 * r, 0.17 * r, 0.08 * r], mat, 4)


def kelp(variant: int) -> MeshBuf:
    """Kelp, 1 m high, two of each: 0 = forest kelp, old ones on stiff upright stalks, each with a leaf like a hand that arches over, young
    ones below; 1 = sugar kelp, long frilled single leaves that rise and trail; 2 = young ones close together."""
    rng = np.random.default_rng(300 + variant)
    variant %= 3
    b = MeshBuf()
    if variant == 1:
        for k in range(7):
            size, a = (1.0, 0.8, 0.62, 0.45, 0.7, 0.9, 0.35)[k], rng.uniform(0, 2 * math.pi)
            root = (0.09 * math.cos(a), 0.09 * math.sin(a), -0.02)
            _holdfast(b, root, 0.035 * size, "kelp", 5)
            stem = _sway(root, 0.16 * size, 1.4, a, 0.25, 0.7, 5, rng, 0.03)
            tube(b, stem, np.linspace(0.009, 0.007, 5) * (0.6 + 0.4 * size), "kelp", 6)
            turn = rng.uniform(-0.9, 0.9)
            p = _sway(stem[-1], 1.25 * size, rng.uniform(1.15, 1.45), turn, rng.uniform(1.2, 1.7), 0.7, 26, rng)
            t = np.linspace(0, 1, 26)
            p[:, 1] += 0.05 * size * np.sin(4.0 * t + k) * t
            q = np.array((-math.sin(turn * 0.5), math.cos(turn * 0.5), rng.uniform(-0.35, 0.35)))
            w = 0.115 * size * np.minimum(1, 6 * t + 0.08) ** 0.8 * np.clip((1 - t) / 0.35, 0.0, 1) ** 0.6 + 0.001
            _leaf(b, p, w, q / np.linalg.norm(q), "kelp", 0.020 * size, k, 11.0,
                  twist=(rng.uniform(-0.9, 0.9), rng.uniform(-1.8, 1.8)))
        return b
    many = ((0.0, 0.0, 1.0), (0.10, 0.07, 0.72), (-0.11, 0.06, 0.5), (0.02, -0.12, 0.34), (-0.05, 0.13, 0.25)) if variant == 0 else tuple(
        (0.15 * math.cos(2.4 * k) * math.sqrt(k / 8), 0.15 * math.sin(2.4 * k) * math.sqrt(k / 8), rng.uniform(0.35, 0.95))
        for k in range(8))
    for x, y, size in many:
        a = rng.uniform(-math.pi, math.pi)
        old = size > 0.45 and variant == 0
        h = size * (0.62 if old else 0.24)
        _holdfast(b, (x, y, -0.01), 0.045 * (0.5 + 0.6 * size), "kelp")
        stem = _sway((x, y, -0.02), h, rng.uniform(1.32, 1.52), a, rng.uniform(0.0, 0.18), 0.6, 8, rng, 0.02)
        tube(b, stem, np.linspace(0.017, 0.010, 8) * (0.35 + 0.65 * size), "kelp", 5)
        _hand(b, stem[-1], rng.uniform(-0.5, 0.5), size * (0.72 if old else 0.80), 8 if old else rng.integers(3, 6), rng.uniform(2.3, 2.9)
              if old else rng.uniform(1.0, 1.5), 0.32 if old else 0.50, rng.uniform(0.75, 1.05), rng.uniform(1.4, 2.1), rng, "kelp", 11)
    return b


def bush(variant: int) -> MeshBuf:
    """Bushy brown weed, 1 m high: stems that branch again and again, with narrow leaves and small bladders; 0 upright, 1 round
    and low, 2 long and loose."""
    rng = np.random.default_rng(330 + variant)
    variant %= 3
    b = MeshBuf()
    count, long, up, droop = ((11, 0.95, (1.05, 1.5), 0.35), (17, 0.66, (0.45, 1.45), 0.25), (8, 1.20, (0.95, 1.45), 0.75))[variant]
    v0, f0 = icosphere(0)

    def twig(root, length, el, az, lots):
        p = _sway(root, length, el, az, 0.45, 0.35, 5, rng, 0.10)
        q = np.array((-math.sin(az), math.cos(az), rng.uniform(-0.7, 0.7)))
        _ribbon(b, p, 0.013 * long * np.array((0.35, 1.0, 1.1, 0.9, 0.1)), q / np.linalg.norm(q), "bush", flat=True)
        for j in range(1, 1 + lots):
            sgn = 1 if j % 2 else -1
            e = _sway(p[j], length * rng.uniform(0.35, 0.55), el * rng.uniform(0.6, 1.1), az + sgn * rng.uniform(0.5, 0.9), 0.3, 0.2, 4,
                      rng, 0.10)
            _ribbon(b, e, 0.012 * long * np.array((0.4, 1.1, 1.0, 0.1)), q / np.linalg.norm(q), "bush", flat=True)
        if rng.random() < 0.30:
            b.add(v0 * (0.010, 0.008, 0.008) + p[-1], f0, "bush")
    for k in range(count):
        a = 2.4 * k + rng.uniform(-0.3, 0.3)
        a = (a + math.pi) % (2 * math.pi) - math.pi
        L = long * rng.uniform(0.55, 1.0)
        stem = _sway((0.05 * math.cos(a), 0.05 * math.sin(a), -0.02), L, rng.uniform(*up), a, droop, 0.45, 10, rng, 0.07)
        tube(b, stem, np.linspace(0.0085, 0.003, 10) * long, "bush", 3)
        for j in range(1, 10):
            for sgn in (-1, 1):
                twig(stem[j], 0.27 * L * (1.15 - 0.075 * j) * rng.uniform(0.7, 1.2), rng.uniform(0.45, 1.15), a + sgn * rng.uniform(0.5, 1.2),
                     2 if j < 7 else 1)
    return b


def red(variant: int) -> MeshBuf:
    """Fine red weed, 1 m high (a hand's width in the picture): 0 = feathers, 1 = forked flat leaves, 2 = a low cushion of
    threads, wider than high: with many together the carpet on top of a stone."""
    rng = np.random.default_rng(360 + variant)
    variant = (0, 1, 2, 2, 0)[variant]
    b = MeshBuf()
    if variant == 2:
        for _ in range(180):
            r, a = 0.75 * math.sqrt(rng.random()), rng.uniform(-math.pi, math.pi)
            p = _sway((r * math.cos(a), r * math.sin(a), -0.10 - 0.1 * r), rng.uniform(0.45, 0.95) * (1.05 - 0.5 * r), rng.uniform(0.9, 1.5),
                      rng.uniform(-math.pi, math.pi), 0.8, 0.4, 5, rng, 0.18)
            t = rng.uniform(0, math.pi)
            _ribbon(b, p, 0.022 * np.array((0.6, 1.0, 1.1, 0.8, 0.1)), (-math.sin(t), math.cos(t), 0.0), "red", flat=True)
        return b
    for k in range((16, 12)[variant]):
        a = (2.4 * k + math.pi) % (2 * math.pi) - math.pi
        root = (0.16 * math.cos(a) * math.sqrt(k / 16), 0.16 * math.sin(a) * math.sqrt(k / 16), -0.03)
        if variant == 1:
            _hand(b, root, a * 0.7, rng.uniform(0.65, 1.0), int(rng.integers(3, 6)), rng.uniform(0.8, 1.3), 0.5, rng.uniform(1.0, 1.4),
                  rng.uniform(0.5, 1.0), rng, "red", 7)
            continue
        p = _sway(root, rng.uniform(0.65, 1.05), rng.uniform(0.85, 1.5), a, 0.8, 0.45, 12, rng, 0.05)
        turn = a + rng.uniform(0.9, 2.2)
        s = np.array((math.cos(turn), math.sin(turn), 0.0))
        _ribbon(b, p, np.linspace(0.011, 0.003, 12), s, "red", flat=True)
        for j in range(1, 11):
            along = p[min(j + 1, 11)] - p[j]
            along = along / np.linalg.norm(along)
            far = 0.23 * math.sin(0.29 * j + 0.25)
            for sgn in (-1, 1):
                tip = p[j] + (sgn * s + along * 0.8) * far
                w = np.cross(tip - p[j], np.cross(along, s))
                _ribbon(b, [p[j], 0.5 * (p[j] + tip) + (0, 0, 0.012), tip], [0.006, 0.019, 0.002], w / max(np.linalg.norm(w), 1e-9), "red", flat=True)
    return b


def turf(variant: int) -> MeshBuf:
    """Short green turf: a mat 1.6 m across at height 1 (some centimetres in the picture), blades or little sheets."""
    rng = np.random.default_rng(390 + variant)
    b = MeshBuf()
    for _ in range((150, 110, 70)[variant]):
        r, a = 0.8 * math.sqrt(rng.random()), rng.uniform(0, 2 * math.pi)
        h = rng.uniform(0.5, 1.0) * (1.1 - 0.7 * r)
        p = _bent((r * math.cos(a), r * math.sin(a), -0.25 * r), h, rng.uniform(0.7, 1.5), a, 4, rng, 0.12)
        w = (0.030, 0.045, 0.11)[variant]
        t = rng.uniform(0, math.pi)
        _ribbon(b, p, w * np.array((0.6, 1.0, 0.9, 0.12)), (-math.sin(t), math.cos(t), 0.0), "turf", 0.05 * (variant == 2), a)
    return b


PLANT = {"kelp": kelp, "bush": bush, "red": red, "turf": turf}


def _box(b: MeshBuf, c, half, mat: str, turn: float = 0.0):
    s = np.array([(x, y, z) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float) * half
    cs, sn = math.cos(turn), math.sin(turn)
    s = np.column_stack([s[:, 0] * cs - s[:, 1] * sn, s[:, 0] * sn + s[:, 1] * cs, s[:, 2]]) + np.asarray(c)
    b.add(s, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)


def _ring(b: MeshBuf, c, r: float, thick: float, mat: str, u=(1.0, 0, 0), v=(0, 1.0, 0), n: int = 20, sides: int = 6,
          squeeze: float = 1.0):
    """A closed ring of round bar in the plane of u and v (``squeeze``: v made shorter – a chain link)."""
    c, u, v = (np.asarray(k, float) for k in (c, u, v))
    w = np.cross(u, v)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    p = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    pts = []
    for k in a:
        out = math.cos(k) * u + math.sin(k) * v
        mid = c + r * (math.cos(k) * u + squeeze * math.sin(k) * v)
        pts += [mid + thick * (math.cos(q) * out + math.sin(q) * w) for q in p]
    f = [(i * sides + j, ((i + 1) % n) * sides + j, ((i + 1) % n) * sides + (j + 1) % sides, i * sides + (j + 1) % sides)
         for i in range(n) for j in range(sides)]
    b.add(pts, f, mat)


def _loft(b: MeshBuf, rings, mat: str):
    """A closed body through rings of equally many points (n x k x 3), its ends shut."""
    r = np.asarray(rings, float)
    n, k = r.shape[:2]
    b.add(r.reshape(-1, 3), [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)
                             for i in range(n - 1) for j in range(k)]
          + [tuple(range(k - 1, -1, -1)), tuple(range((n - 1) * k, n * k))], mat)


def _bars(c, u, v, half_u: float, half_v: float, corner: float = 0.3) -> list:
    """The eight corners of a bar's section round ``c`` with its corners cut off."""
    c, u, v = (np.asarray(x, float) for x in (c, u, v))
    k = 1.0 - corner
    return [c + u * half_u * x + v * half_v * y for x, y in ((1, -k), (1, k), (k, 1), (-k, 1), (-1, k), (-1, -k), (-k, -1),
                                                             (k, -1))]


def _links(b: MeshBuf, path, long: float, thick: float):
    """Chain links along a line, each a quarter turn from the last."""
    p = np.asarray(path, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for i, at in enumerate(np.arange(0.5 * long, s[-1], long)):
        c, e = (np.array([np.interp(x, s, p[:, k]) for k in range(3)]) for x in (at, min(at + 0.02, s[-1])))
        d = (e - c) / max(np.linalg.norm(e - c), 1e-9)
        side = np.cross((0, 0, 1.0), d)
        side /= np.linalg.norm(side)
        _ring(b, c, 0.72 * long, thick, "iron", d, side if i % 2 else np.cross(d, side), 14, 6, 0.62)


def _shackle(b: MeshBuf, at, d, r: float, thick: float):
    """A bow shackle: its pin at ``at``, its bow towards ``d``."""
    at, d = np.asarray(at, float), np.asarray(d, float) / np.linalg.norm(d)
    s = np.cross((0, 0, 1.0), d)
    s /= np.linalg.norm(s)
    a = np.linspace(-0.25, math.pi + 0.25, 13)
    tube(b, [at + s * r * math.cos(t) + d * (r * 0.9 + r * 1.05 * math.sin(t)) for t in a], [thick] * 13, "iron", 8)
    for sgn in (-1, 1):
        tube(b, [at + s * sgn * r * 0.97 + d * r * 0.7, at + s * sgn * r - d * r * 0.25], [thick, thick * 1.5], "iron", 8)
    tube(b, [at - s * r * 1.5, at + s * r * 1.5], [thick * 0.9] * 2, "iron", 8)


def anchor() -> MeshBuf:
    """An old stocked anchor (Admiralty pattern) 2 m long as it comes to rest: the stock flat on the ground, one arm dug
    in, the other standing up; a ring with a shackle and the last chain links running into the sand."""
    b = MeshBuf()
    crown, eye = np.array((0.95, 0.0, 0.22)), np.array((-0.95, 0.0, 0.13))
    d = (crown - eye) / np.linalg.norm(crown - eye)
    y = np.array((0.0, 1.0, 0.0))
    up = np.cross(d, y)
    up *= np.sign(up[2])
    half = ((0.0, 0.052), (0.07, 0.060), (0.13, 0.046), (0.6, 0.056), (0.93, 0.074), (1.0, 0.085))        # the shank tapers
    _loft(b, [_bars(eye + (crown - eye) * t, y, up, h, h * 1.12) for t, h in half], "iron")
    # the arms: an arc through the crown, thin at the bills; the palms lie on their inner side
    R, end = 0.86, 0.92
    mid = crown - d * (R - 0.03)
    at = np.linspace(-end, end, 25)
    arms = [mid + R * (math.cos(t) * d + math.sin(t) * up) for t in at]
    _loft(b, [_bars(p, y, math.cos(t) * d + math.sin(t) * up, 0.084 * (1 - 0.72 * (abs(t) / end) ** 1.4),
                    0.092 * (1 - 0.70 * (abs(t) / end) ** 1.4)) for p, t in zip(arms, at)], "iron")
    for sgn in (-1, 1):
        def on(t, across, inward):
            r = math.cos(t) * d + sgn * math.sin(t) * up
            return mid + (R - inward) * r + y * across
        out = [(0.50, 0.03), (0.53, 0.13), (0.60, 0.185), (0.70, 0.17), (0.80, 0.11), (0.88, 0.045), (0.95, 0.0)]
        rim = [(t, w) for t, w in out] + [(t, -w) for t, w in out[-2::-1]]
        rings = [[on(t, w, i) for t, w in rim] for i in (0.040, 0.066)]
        _loft(b, rings if sgn > 0 else rings[::-1], "iron")
    tube(b, [crown - d * 0.02, crown + d * 0.10], [0.10, 0.055], "iron", 10)                # the crown's point
    # the stock: an iron rod through the shank, a ball at each end, one end bent
    s0 = eye + d * 0.14
    rod = [s0 + y * t for t in np.linspace(-0.92, 0.70, 9)] + [s0 + y * 0.80 + d * 0.05, s0 + y * 0.84 + d * 0.15,
                                                             s0 + y * 0.84 + d * 0.28]
    tube(b, rod, [0.032 + 0.012 * math.exp(-(k - 5) ** 2 / 2) for k in range(12)], "iron", 10)
    ball, faces = icosphere(2)
    for p in (rod[0], rod[-1]):
        b.add(ball * 0.062 + p, faces, "iron")
    _ring(b, s0, 0.062, 0.018, "iron", d, up, 14, 6)                                       # the collar
    # ring, shackle, chain
    ring = eye + (-0.10, 0.0, 0.0)
    _ring(b, ring, 0.125, 0.021, "iron", (1.0, 0, 0.1), (0, 0.9, 0.45), 26, 8)
    _shackle(b, ring + (-0.12, 0.01, -0.02), (-1.0, 0.12, -0.02), 0.052, 0.015)
    t = np.linspace(0, 1, 24)
    _links(b, np.column_stack([-1.29 - 1.0 * t, 0.02 + 0.55 * t ** 2, 0.085 - 0.05 * t - 0.13 * t ** 3]), 0.115, 0.016)
    b.feet = [eye + (crown - eye) * 0.45 + up * 0.055, eye + (crown - eye) * 0.72 + up * 0.065,
               arms[-9] + (0, 0.05, 0.03), arms[-3] + (0.02, 0, 0.02), s0 + y * -0.5 + (0, 0, 0.03), arms[13] + d * 0.05]
    return b


def stockless() -> MeshBuf:
    """A stockless ship's anchor 2.2 m long: a heavy hinged head half in the ground, its two flukes turned up, the shank
    lying back from it to the shackle and the chain."""
    b = MeshBuf()
    y = np.array((0.0, 1.0, 0.0))
    pin, eye = np.array((0.62, 0.0, 0.13)), np.array((-1.05, 0.0, 0.10))
    d = (pin - eye) / np.linalg.norm(pin - eye)
    up = np.array((-d[2], 0.0, d[0]))
    _loft(b, [_bars(eye + (pin - eye) * t, y, up, w, h) for t, w, h in ((-0.03, 0.035, 0.05), (0.0, 0.055, 0.085),
              (0.07, 0.058, 0.090), (0.13, 0.050, 0.070), (0.6, 0.066, 0.085), (0.93, 0.090, 0.105), (1.0, 0.095, 0.11))], "iron")
    # the head: a thick body across the shank, higher in the middle, with the tripping edges behind
    tilt = math.radians(33)
    f = np.array((-math.cos(tilt), 0.0, math.sin(tilt)))               # the way the flukes point: back and up
    g = np.array((math.sin(tilt), 0.0, math.cos(tilt)))
    head = []
    for yy, a, h in ((-0.66, 0.10, 0.075), (-0.63, 0.15, 0.11), (-0.45, 0.19, 0.145), (-0.17, 0.215, 0.175),
                     (-0.115, 0.215, 0.185), (0.115, 0.215, 0.185), (0.17, 0.215, 0.175), (0.45, 0.19, 0.145),
                     (0.63, 0.15, 0.11), (0.66, 0.10, 0.075)):
        c = np.linspace(0, 2 * math.pi, 20, endpoint=False)              # (a box with round corners)
        head.append([pin + (0.10, 0.0, -0.02) + y * yy + f * a * np.sign(math.cos(q)) * abs(math.cos(q)) ** 0.6
                     + g * h * np.sign(math.sin(q)) * abs(math.sin(q)) ** 0.6 for q in c])
    _loft(b, head[::-1], "iron")
    for sgn in (-1, 1):
        base = pin + (0.10, 0.0, -0.02) + y * sgn * 0.34
        rings = []                                                     # a fluke: thick with a ridge, to a blunt point
        for t, w, h, inn in ((0.05, 0.255, 0.120, 0.0), (0.20, 0.250, 0.095, 0.0), (0.42, 0.225, 0.068, 0.01),
                             (0.62, 0.175, 0.050, 0.03), (0.80, 0.100, 0.036, 0.055), (0.90, 0.030, 0.020, 0.075)):
            c = base + f * t - y * sgn * inn + g * 0.05 * math.sin(2.2 * t)
            rings.append([c + y * w * p + g * h * q for p, q in ((1, -0.25), (1, 0.12), (0.45, 0.45), (0.0, 1.0),
                                                                 (-0.45, 0.45), (-1, 0.12), (-1, -0.25), (0, -0.6))])
        _loft(b, rings[::-1], "iron")
        heel = [_bars(pin + (0.20, 0.0, 0.02) + y * sgn * 0.36 - f * t + g * h, y, g, w, 0.045, 0.4)      # the tripping palm
                for t, w, h in ((0.0, 0.26, 0.0), (0.12, 0.24, 0.05), (0.21, 0.19, 0.13))]
        _loft(b, heel, "iron")
    tube(b, [pin - y * 0.24 + (0.02, 0, 0.03), pin + y * 0.24 + (0.02, 0, 0.03)], [0.05, 0.05], "iron", 10)
    _shackle(b, eye + (-0.02, 0.0, 0.0), (-1.0, -0.10, -0.03), 0.080, 0.024)
    t = np.linspace(0, 1, 24)
    _links(b, np.column_stack([-1.20 - 1.0 * t, -0.02 - 0.45 * t ** 2, 0.09 - 0.05 * t - 0.15 * t ** 3]), 0.155, 0.023)
    b.feet = [pin + (0.10, 0.10, 0.16), pin + (0.08, -0.48, 0.12), eye + d * 0.8 + up * 0.08,
               pin + y * 0.32 + f * 0.55 + g * 0.07, pin - y * 0.30 + f * 0.70 + g * 0.05, pin + (0.2, 0.42, 0.10)]
    return b


def _curl(rng, length: float, n: int, bend: float) -> np.ndarray:
    a, p, out, turn = 0.0, np.zeros(2), [np.zeros(2)], 0.0
    for _ in range(n - 1):
        turn = 0.8 * turn + rng.normal(0, bend)
        a += turn
        p = p + (length / (n - 1)) * np.array((math.cos(a), math.sin(a)))
        out.append(p)
    out = np.array(out)
    return out - out.mean(0)


def chain(seed: int = 3) -> MeshBuf:
    """A piece of anchor chain, 4.5 m, both ends under the sand."""
    b = MeshBuf()
    p = _curl(np.random.default_rng(seed), 4.5, 60, 0.07)
    t = np.linspace(-1, 1, 60)
    _links(b, np.column_stack([p, 0.055 - 0.13 * t ** 6]), 0.13, 0.019)
    return b


def rope(seed: int = 5) -> MeshBuf:
    """A lost end of mooring rope, 7 m in loops: three strands laid round each other, one end frayed."""
    rng = np.random.default_rng(seed)
    b = MeshBuf()
    n = 190
    p = _curl(rng, 7.0, 70, 0.10)
    s = np.linspace(0, 69, n)
    p = np.column_stack([np.interp(s, np.arange(70), p[:, 0]), np.interp(s, np.arange(70), p[:, 1]),
                         0.075 + 0.025 * np.sin(s * 0.45)])             # (on the ripples' crests, here and there under)
    along = np.gradient(p, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    side = np.cross((0, 0, 1.0), along)
    side /= np.linalg.norm(side, axis=1)[:, None]
    up = np.cross(along, side)
    for k in range(3):
        a = np.arange(n) * 0.62 + k * 2 * math.pi / 3
        tube(b, p + 0.026 * (np.cos(a)[:, None] * side + np.sin(a)[:, None] * up), [0.027] * n, "rope", 6)
    for _ in range(26):                                                 # the frayed end
        q = p[-1] + rng.normal(0, 0.016, 3)
        e = along[-1] * rng.uniform(0.12, 0.30) + rng.normal(0, 0.06, 3)
        tube(b, [q, q + 0.5 * e + (0, 0, 0.012), q + e - (0, 0, 0.03)], [0.005, 0.004, 0.003], "rope", 3)
    return b


def tyre() -> MeshBuf:
    """A lorry-worn car tyre lying askew: blocks of tread, ribs on its side, sand in it, a little growth."""
    b = MeshBuf()
    prof = [(0.205, -0.085), (0.225, -0.100), (0.275, -0.108), (0.312, -0.098), (0.330, -0.080), (0.338, -0.030),
            (0.338, 0.030), (0.330, 0.080), (0.312, 0.098), (0.275, 0.108), (0.225, 0.100), (0.205, 0.085),
            (0.218, 0.065), (0.300, 0.060), (0.300, -0.060), (0.218, -0.065)]
    n, k = 120, len(prof)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        for j, (r, z) in enumerate(prof):
            if j in (4, 5, 6, 7):                                      # the grooves run slanting over the tread
                r -= 0.012 * (((i + (1 if j in (5, 6) else 0)) % 4) == 0)
            pts.append((r * math.cos(a), r * math.sin(a), z))
    lean = 0.24
    p = np.array(pts)

    def lay(q):
        return np.column_stack([q[:, 0] * math.cos(lean) - q[:, 2] * math.sin(lean), q[:, 1],
                                q[:, 0] * math.sin(lean) + q[:, 2] * math.cos(lean) + 0.055])
    b.add(lay(p), [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k)
                   for i in range(n) for j in range(k)], "rubber")
    a = np.linspace(0, 2 * math.pi, 24, endpoint=False)                 # the sand that filled it, level, not the tyre's
    r = np.array((0.0, 0.12, 0.24))
    sand = np.concatenate([np.column_stack([q * np.cos(a), q * np.sin(a), np.full(24, 0.052 - 0.10 * q * q)]) for q in r])
    b.add(sand, [(i * 24 + j, i * 24 + (j + 1) % 24, (i + 1) * 24 + (j + 1) % 24, (i + 1) * 24 + j) for i in (0, 1)
                 for j in range(24)], "sand")
    b.feet = lay(np.array([(0.26, 0.10, 0.108), (0.15, 0.24, 0.10), (0.30, -0.14, 0.09)]))
    return b


def lobster_pot() -> MeshBuf:
    """A half-round lobster pot 0.9 m long: slats, hoops, knotted net of slanting twine, the funnel, its rope, growth."""
    b = MeshBuf()
    for y in (-0.25, -0.125, 0.0, 0.125, 0.25):
        _box(b, (0, y, 0.02), (0.46, 0.035, 0.014), "wood")
    for x in (-0.40, 0.0, 0.40):
        _box(b, (x, 0, 0.045), (0.03, 0.28, 0.014), "wood")
    hoop = np.linspace(0, math.pi, 17)
    for x in (-0.44, 0.0, 0.44):
        tube(b, np.column_stack([np.full(17, x), 0.27 * np.cos(hoop), 0.05 + 0.33 * np.sin(hoop)]), [0.015] * 17, "wood", 7)
    tube(b, [(-0.46, 0, 0.385), (0.46, 0, 0.385)], [0.014, 0.014], "wood", 6)

    def skin(x, a, r=1.0):
        sag = 1.0 - 0.07 * math.sin(math.pi * abs(x) / 0.44)            # the net hangs in between the hoops
        return (x, r * 0.265 * sag * math.cos(a), 0.05 + r * 0.325 * sag * math.sin(a))
    for turn in (-1, 1):                                               # twine both ways: a net of diamonds
        for k in range(-11, 20):
            line = [(-0.44 + 0.88 * t, math.pi * (k / 9 + turn * 0.62 * t + (0.62 if turn < 0 else 0)) - 0.9)
                    for t in np.linspace(0, 1, 17)]
            line = [q for q in line if 0.0 <= q[1] <= math.pi]
            if len(line) > 1:
                tube(b, [skin(*q) for q in line], [0.0042] * len(line), "net", 3)
    for x in (-0.44, 0.44):                                            # the ends, one with the way in
        for k in range(1, 8):
            a = math.pi * k / 8
            tube(b, [skin(x, a), (x * (0.62 if x > 0 else 1.0), 0.07 * math.cos(a), 0.17 + 0.07 * math.sin(a))],
                 [0.004, 0.004], "net", 3)
    _ring(b, (0.27, 0, 0.18), 0.075, 0.008, "wood", (0, 1, 0), (0, 0, 1), 16, 5)
    t = np.linspace(0, 1, 26)                                          # the rope it was lifted by
    tube(b, np.column_stack([-0.45 - 0.75 * t, 0.16 * np.sin(5 * t), 0.24 * (1 - t) ** 3 + 0.05 - 0.10 * t ** 5]),
         [0.013] * 26, "rope", 6)
    b.feet = [(-0.2, 0.0, 0.385), (0.12, 0.14, 0.33), (0.44, -0.10, 0.35), (0.3, 0.0, 0.385), (-0.44, 0.2, 0.25)]
    return b


def fishing_net() -> MeshBuf:
    """A torn piece of trawl net in folds, 3 m, with its float line; its edges run under the sand."""
    rng = np.random.default_rng(61)
    b = MeshBuf()
    n, m = 25, 17
    x, y = np.meshgrid(np.linspace(-1.5, 1.5, n), np.linspace(-0.9, 0.9, m), indexing="ij")
    fold = 0.13 * np.sin(3.1 * x + 1.4 * np.sin(2.2 * y)) * np.cos(2.6 * y + 0.8) + 0.07 * np.sin(6.3 * y + 2.0 * x)
    edge = np.maximum(np.abs(x) / 1.5, np.abs(y) / 0.9)
    p = np.stack([x * (0.92 + 0.06 * np.sin(3 * y)) + 0.10 * np.sin(5 * y), y + 0.16 * np.sin(2.4 * x),
                  0.05 + np.maximum(fold, -0.02) - 0.16 * np.clip(edge - 0.8, 0, 1) / 0.2], -1)
    gone = (np.hypot(x - 0.55, y + 0.3) < 0.30) | (np.hypot(x + 0.9, y - 0.5) < 0.2)
    for sgn in (0, 1):                       # diamonds: both slanting ways
        for i in range(-m, n):
            line = [(i + j, j if sgn else m - 1 - j) for j in range(m) if 0 <= i + j < n]
            run = []
            for c in line + [None]:
                if c is not None and not gone[c]:
                    run.append(p[c])
                    continue
                if len(run) > 1:
                    tube(b, run, [0.0045] * len(run), "net", 3, False)
                run = []
    tube(b, p[:, 0] + (0, -0.02, 0.01), [0.012] * n, "rope", 5)
    ball, faces = icosphere(2)
    for i in (3, 8, 14, 19):
        b.add(ball * (0.075, 0.060, 0.060) + p[i, 0] + (0, -0.03, 0.05), faces, "buoy")
    b.feet = [p[i, j] + rng.normal(0, 0.01, 3) for i, j in ((6, 6), (12, 9), (15, 4), (20, 10))]
    return b


def crate() -> MeshBuf:
    """A fish crate on its side, 0.8 m: slats, one gone, sand in it."""
    b = MeshBuf()
    lean = 0.20
    parts = []
    for z in (0.05, 0.16, 0.27, 0.38):
        for y in (-0.24, 0.24):
            if not (z == 0.27 and y < 0):
                parts.append(((0, y, z), (0.40, 0.010, 0.046)))
        for x in (-0.39, 0.39):
            parts.append(((x, 0, z), (0.010, 0.235, 0.046)))
    for y in (-0.18, -0.06, 0.06, 0.18):
        parts.append(((0, y, 0.01), (0.39, 0.054, 0.008)))
    for x in (-0.37, 0.37):
        for y in (-0.215, 0.215):
            parts.append(((x, y, 0.21), (0.018, 0.018, 0.21)))
    raw = MeshBuf()
    for c, h in parts:
        _box(raw, c, h, "wood")
    v = raw.verts()
    c, q = math.cos(lean), math.sin(lean)
    b.add(np.column_stack([v[:, 0], v[:, 1] * c - v[:, 2] * q, v[:, 1] * q + v[:, 2] * c - 0.04]), raw.f, "wood")
    t = np.linspace(-1, 1, 9)
    x, y = np.meshgrid(0.37 * t, 0.21 * t, indexing="ij")
    b.add(np.stack([x, y - 0.03, 0.10 + 0.05 * y / 0.21 + 0.02 * np.sin(9 * x)], -1).reshape(-1, 3),
          [(i * 9 + j, (i + 1) * 9 + j, (i + 1) * 9 + j + 1, i * 9 + j + 1) for i in range(8) for j in range(8)], "sand")
    b.feet = [(0.2, 0.13, 0.46), (-0.3, 0.13, 0.46), (0.39, -0.1, 0.38), (0.0, -0.33, 0.12)]
    return b


def cable_end() -> MeshBuf:
    """A cut-off end of old armoured cable, 5 m: wires splayed at the cut, the other end under the sand."""
    rng = np.random.default_rng(67)
    b = MeshBuf()
    p = _curl(rng, 4.6, 60, 0.05)
    t = np.linspace(0, 1, 60)
    z = 0.075 + 0.03 * np.sin(5 * t) - 0.22 * np.clip((0.14 - t) / 0.14, 0, 1)
    p = np.column_stack([p, z])
    tube(b, p, [0.068] * 60, "rubber", 14)
    d = p[-1] - p[-3]
    d /= np.linalg.norm(d)
    s = np.cross((0, 0, 1.0), d)
    u = np.cross(d, s)
    for k in range(18):                      # the armour wires
        a = 2 * math.pi * k / 18
        o = math.cos(a) * s + math.sin(a) * u
        far = rng.uniform(0.18, 0.42)
        q = [p[-1] + 0.052 * o - 0.02 * d, p[-1] + 0.075 * o + 0.4 * far * d, p[-1] + rng.uniform(0.10, 0.22) * o + far * d]
        q = [(*v[:2], max(v[2], 0.01)) for v in q]
        tube(b, q, [0.007, 0.007, 0.006], "iron", 5)
    for k in range(3):
        a = 2 * math.pi * k / 3
        o = 0.024 * (math.cos(a) * s + math.sin(a) * u)
        tube(b, [p[-1] + o, p[-1] + o + 0.14 * d], [0.021, 0.021], "buoy" if k else "rubber", 8)
    b.feet = [p[i] + (0, 0, 0.065) for i in (18, 27, 33, 45, 52)]
    return b


def drum() -> MeshBuf:
    """An oil drum, dented and rusted through, half sunk in on its side."""
    b = MeshBuf()
    n, rows = 40, [(-0.44, 0.270), (-0.44, 0.290), (-0.42, 0.292), (-0.41, 0.283), (-0.16, 0.283), (-0.145, 0.296), (-0.13, 0.283),
                   (0.13, 0.283), (0.145, 0.296), (0.16, 0.283), (0.41, 0.283), (0.42, 0.292), (0.44, 0.290), (0.44, 0.270)]
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    pts = []
    for x, r in rows:
        dent = 1.0 - 0.20 * np.exp(-((a - 1.2) / 0.5) ** 2 - ((x - 0.18) / 0.16) ** 2)
        pts.append(np.column_stack([np.full(n, x), r * dent * np.cos(a), 0.10 + r * dent * np.sin(a)]))
    k = len(rows)
    b.add(np.concatenate(pts), [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
                                for i in range(k - 1) for j in range(n)
                                if not (3 <= i <= 4 and 8 <= j <= 12) and not (i == 9 and 15 <= j <= 17)], "iron")
    for x, sgn in ((-0.425, 1), (0.425, -1)):
        ring = np.column_stack([np.full(n, x), 0.272 * np.cos(a), 0.10 + 0.272 * np.sin(a)])
        b.add(np.concatenate([ring, [(x, 0, 0.10)]]), [(j, (j + 1) % n, n)[::sgn] for j in range(n)], "iron")
    b.feet = [(-0.3, 0.05, 0.38), (0.0, -0.06, 0.375), (0.35, 0.10, 0.365), (-0.1, 0.2, 0.30)]
    return b


def chain_heap() -> MeshBuf:
    """Chain that ran out in a heap, one end leading off into the sand."""
    rng = np.random.default_rng(73)
    b = MeshBuf()
    t = np.linspace(0, 1, 260)
    a = 2 * math.pi * 5.2 * t + 0.6 * np.sin(11 * t)
    r = 0.52 - 0.30 * t + 0.09 * np.sin(17 * t + 1)
    heap = np.column_stack([r * np.cos(a), 0.8 * r * np.sin(a), 0.05 + 0.30 * t ** 0.9 + 0.02 * np.sin(29 * t)])
    out = np.linspace(1, 0, 40)[:, None]
    lead = heap[0] + np.column_stack([1.3 * out[:, 0], 0.35 * np.sin(2.5 * out[:, 0]), -0.14 * out[:, 0] ** 3])
    _links(b, np.concatenate([lead, heap[1:]]), 0.14, 0.021)
    b.feet = [heap[i] + (0, 0, 0.03) for i in rng.integers(60, 259, 5)]
    return b


def steel_plate() -> MeshBuf:
    """A bent, torn steel plate with holes for bolts and a stiffener, one corner under the sand."""
    rng = np.random.default_rng(79)
    b = MeshBuf()
    n, m = 31, 21
    x, y = np.meshgrid(np.linspace(-0.75, 0.75, n), np.linspace(-0.5, 0.5, m), indexing="ij")
    rag = 0.05 * np.sin(23 * y + 2) + 0.03 * np.sin(51 * y)
    xx = np.where(x > 0.6, x + rag * (x - 0.6) / 0.15, x)
    z = 0.03 + 0.07 * x + 0.06 * y + 0.12 * np.maximum(x - 0.25, 0) ** 1.5 + 0.02 * np.sin(7 * y + 4 * x)
    keep = np.ones((n - 1, m - 1), bool)
    for i, j in ((3, 3), (3, 10), (3, 16), (12, 3), (12, 16)):
        keep[i, j] = False
    keep[24:, 12:14] = False                 # the tear
    keep[27:, 11:15] = False
    v = np.concatenate([np.stack([xx, y, z + h], -1).reshape(-1, 3) for h in (0.0, 0.016)])
    f, k = [], n * m
    for i in range(n - 1):
        for j in range(m - 1):
            if keep[i, j]:
                q = (i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1)
                f += [q[::-1], tuple(c + k for c in q)]
                for (di, dj), (c, d) in zip(((0, -1), (1, 0), (0, 1), (-1, 0)), ((0, 1), (1, 2), (2, 3), (3, 0))):
                    e, g = i + di, j + dj
                    if not (0 <= e < n - 1 and 0 <= g < m - 1 and keep[e, g]):
                        f.append((q[c], q[d], q[d] + k, q[c] + k))
    b.add(v, f, "iron")
    row = np.stack([xx[2:22, 7], y[2:22, 7], z[2:22, 7]], -1)
    _loft(b, [_bars(q + (0, 0, 0.05), np.array((0, 1.0, 0)), np.array((0, 0, 1.0)), 0.008, 0.05) for q in row], "iron")
    b.feet = [(*(xx[i, j], y[i, j]), z[i, j] + 0.016) for i, j in zip(rng.integers(2, 26, 5), rng.integers(2, 18, 5))]
    return b


LEFT = {"chain": chain, "stockless": stockless, "anchor": anchor, "rope": rope, "drum": drum, "net": fishing_net, "tyre": tyre,
        "cable": cable_end, "crate": crate, "pot": lobster_pot, "heap": chain_heap, "plate": steel_plate}
LEFT_REACH = 2.9                           # m: the farthest any of them reaches from its middle (kept off the ways)


def shapes(lod: str = "DETAILED") -> dict:
    """Every shape by its group: {"rock": [...], "shell": [...], "kelp": [...] …, "left": [...]}."""
    return {"rock": [stone(i, lod) for i in range(VARIANTS["rock"])], "pebble": [pebble(i) for i in range(VARIANTS["pebble"])], "shell": [shell(i) for i in range(5)],
            "litter": [litter(i) for i in range(5)], "casts": [cast(0), cast(1)],
            **{p: [PLANT[p](i) for i in range(VARIANTS[p])] for p in PLANTS}, "left": [f() for f in LEFT.values()]}


def left_feet(bufs) -> list:
    """Where small weed grows on the things left behind (``shapes()["left"]``)."""
    return [np.array(getattr(b, "feet", np.zeros((0, 3))), float).reshape(-1, 3) for b in bufs]
