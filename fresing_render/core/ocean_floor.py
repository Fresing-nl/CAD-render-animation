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

import numpy as np

from .plant_shapes import MeshBuf, icosphere, rock, tube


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


SAND = ((0.21, 0.175, 0.12), (0.125, 0.110, 0.080))
FLOORS = {f.key: f for f in (
    Floor("SAND", "Sand", "Rippled sand with shells, patches of coarser ground and a stone here and there",
          *SAND, waves=0.30, mega=0.09, hollows=0.10, ledges=0.0, ripples=0.022, gravel=0.30, rock=0.0, pits=0.0,
          pebbles=0.20, shells=0.42, stones=0.05, boulders=0.03, boulder_size=(0.4, 0.9)),
    Floor("GRAVEL", "Gravel and stones", "Gravel, shells and stones in every size, sand between them",
          (0.15, 0.128, 0.092), (0.075, 0.068, 0.054), waves=0.26, mega=0.05, hollows=0.12, ledges=0.0, ripples=0.008,
          gravel=0.85, rock=0.0, pits=0.0, pebbles=0.90, shells=0.30, stones=0.80, boulders=0.12,
          boulder_size=(0.4, 1.0)),
    Floor("BOULDERS", "Stones and boulders", "Boulders half sunk in, each in its hollow, stones and gravel round them",
          (0.15, 0.130, 0.095), (0.078, 0.070, 0.056), waves=0.34, mega=0.04, hollows=0.16, ledges=0.0, ripples=0.012,
          gravel=0.60, rock=0.0, pits=0.0, pebbles=0.60, shells=0.20, stones=0.75, boulders=0.72,
          boulder_size=(0.7, 2.6)),
    Floor("MUD", "Mud", "Smooth dark mud with burrows and small mounds, hardly a stone",
          (0.070, 0.062, 0.045), (0.036, 0.034, 0.028), waves=0.22, mega=0.0, hollows=0.10, ledges=0.0, ripples=0.003,
          gravel=0.04, rock=0.0, pits=1.0, pebbles=0.01, shells=0.08, stones=0.012, boulders=0.012,
          boulder_size=(0.4, 0.8)),
    Floor("ROCK", "Rock", "Bare rock in ledges and cracks, sand in the low places",
          (0.16, 0.136, 0.098), (0.080, 0.074, 0.060), waves=0.30, mega=0.0, hollows=0.05, ledges=1.1, ripples=0.012,
          gravel=0.30, rock=1.0, pits=0.0, pebbles=0.25, shells=0.12, stones=0.30, boulders=0.22,
          boulder_size=(0.5, 1.8)),
)}
DEFAULT_FLOOR = "SAND"

# the things: metres between the cells of each kind, one per cell at most
CELLS = {"pebbles": 0.35, "shells": 0.55, "stones": 1.15, "boulders": 4.5, "left": 8.0}
SIZES = {"pebbles": (0.03, 0.10), "shells": (0.035, 0.09), "stones": (0.12, 0.50)}
SEEDS = {"pebbles": 11, "shells": 23, "stones": 37, "boulders": 53, "left": 71}
LEFT_SHARE = 0.9                           # of the cells of the things people left behind
NEAR = (16.0, 26.0)                        # m from the camera: pebbles and shells whole … gone (smaller than a pixel)
SUNK = {"pebbles": 0.35, "shells": 0.25, "stones": 0.30, "boulders": 0.28}        # share of the size in the ground
WEED_DEPTH = (12.0, 35.0)                  # m: seaweed grows on the stones down to about here (it needs light)


def share(kind: str, floor: Floor, much: float) -> float:
    """The share of this kind's cells that hold one, ``much`` 0 … 1 (0.5 = the floor's own)."""
    return min(getattr(floor, kind) * 2.0 * min(max(float(much), 0.0), 1.0), 0.95)


def weed_share(depth: float, much: float = 0.5) -> float:
    a, b = WEED_DEPTH
    return 0.6 * min(max((b - float(depth)) / (b - a), 0.0), 1.0) * min(1.0, 0.4 + 1.2 * float(much)) * (much > 0)


# ---- where the detail is made ----------------------------------------------------------------------------------
MARGIN = (12.0, 48.0)                      # m: how far past the box's walls (what shows through the water fades)
STEP = (0.4, 1.2)                          # m between the ground's points: a render, the 3D view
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


def merged(ways: list, limit: int = 200) -> list:
    """The ways, without those that lie inside another flat one (bolts on a frame), at most ``limit`` (biggest first)."""
    def box(w):
        p = np.array(w.points)
        return (*p.min(0), *p.max(0))
    rows = sorted(((box(w), w) for w in ways), key=lambda r: -(r[0][2] - r[0][0]) * (r[0][3] - r[0][1]))
    out = []
    for b, w in rows:
        if any(inside(w.points, o.points) and (o.scour > 0 or w.scour == 0) for _b, o in out):
            continue
        out.append((b, w))
        if len(out) >= limit:
            break
    return [w for _b, w in out]


def inside(points, outline) -> bool:
    """Every point lies in the convex anticlockwise ``outline``."""
    p, q = np.asarray(points, float), np.asarray(outline, float)
    e = np.roll(q, -1, 0) - q
    d = p[:, None, :] - q[None]
    return bool(np.all(e[None, :, 0] * d[..., 1] - e[None, :, 1] * d[..., 0] >= -1e-9))


# ---- the shapes -------------------------------------------------------------------------------------------------
# All made here, about 1 m across at scale 1 (the things people left behind: their real size). ``MeshBuf.m`` = the
# material of each face: rock, shell, weed, iron, rope, rubber, wood, net.
VARIANTS = {"rock": 5, "shell": 2, "weed": 3}


def stone(seed: int, lod: str = "DETAILED") -> MeshBuf:
    """A worn stone 1 m long whose middle lies at its centre (:data:`SUNK` puts it in the ground)."""
    src = rock(seed, 1.0, lod)
    b = MeshBuf()
    v = src.verts()
    b.add(v / max(float(np.ptp(v[:, :2], axis=0).max()), 1e-6), src.f, "rock")
    return b


def shell(variant: int = 0) -> MeshBuf:
    """Half a shell lying on its rim, ribbed: a cockle, or longer as a mussel."""
    b = MeshBuf()
    n, m = 14, 5
    long = (1.0, 0.86) if variant == 0 else (1.0, 0.5)
    pts = [(0.0, -0.36 * long[1], 0.10)]
    for j in range(1, m + 1):
        r = j / m
        for i in range(n):
            a = math.pi * (0.5 + 1.0 * (2 * i / (n - 1) - 1.0) * 0.72)
            rib = 1.0 + (0.05 if i % 2 else 0.0) * r
            x, y = 0.5 * long[0] * math.cos(a) * r * rib, long[1] * (math.sin(a) * 0.86 * r * rib - 0.36)
            pts.append((x, y, 0.10 + 0.28 * math.sin(math.pi * min(r, 0.97)) ** 0.8 * (1.0 - 0.35 * r) - 0.1 * r ** 4))
    f = [(0, 1 + i, 2 + i) for i in range(n - 1)]
    for j in range(m - 1):
        p, q = 1 + j * n, 1 + (j + 1) * n
        f += [(p + i, q + i, q + i + 1, p + i + 1) for i in range(n - 1)]
    b.add(pts, f, "shell")
    return b


def weed(seed: int) -> MeshBuf:
    """A tuft of seaweed 1 m high: ribbon leaves from one foot, bent over by the current (+x)."""
    rng = np.random.default_rng(seed)
    b = MeshBuf()
    for _ in range(13):
        a, h = rng.uniform(0, 2 * math.pi), rng.uniform(0.45, 1.0)
        lean, wide = rng.uniform(0.35, 0.8), rng.uniform(0.035, 0.07)
        root = 0.10 * rng.uniform(-1, 1, 2)
        side = np.array((-math.sin(a), math.cos(a), 0.0))
        n = 7
        v, ph = [], rng.uniform(0, 6)
        for i in range(n):
            t = i / (n - 1)
            c = np.array((root[0] + 0.18 * math.cos(a) * t + lean * h * t * t, root[1] + 0.22 * math.sin(a) * t,
                          h * (t - 0.32 * lean * t * t)))
            c = c + side * 0.05 * math.sin(5 * t + ph)
            w = wide * (0.4 + 1.6 * t * (1.25 - t)) if i < n - 1 else 0.004
            v += [c - side * w, c + side * w]
        b.add(v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], "weed")
    return b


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


def anchor() -> MeshBuf:
    """An old stocked anchor on its side, 1.8 m, one arm in the ground, a ring at its end."""
    b = MeshBuf()
    tube(b, [(-0.9, 0, 0.10), (0.75, 0, 0.16)], [0.055, 0.075], "iron", 10)
    arc = [(0.75 - 0.62 * (1 - math.cos(t)) * 0.9, 0.62 * math.sin(t), 0.16 + 0.10 * math.sin(t))
           for t in np.linspace(-1.25, 1.25, 13)]
    tube(b, arc, [0.045 + 0.035 * math.cos(1.2 * t) for t in np.linspace(-1.25, 1.25, 13)], "iron", 8)
    for sgn in (-1, 1):                                   # the flukes
        p = np.array(arc[-1 if sgn > 0 else 0])
        b.add([p + d for d in ((-0.22, sgn * 0.02, 0.0), (0.02, sgn * 0.02, 0.17), (0.12, sgn * -0.10, 0.0),
                               (0.02, sgn * 0.02, -0.17), (-0.03, sgn * 0.07, 0.0))],
              [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 3, 2)], "iron")
    tube(b, [(-0.72, -0.02, -0.45), (-0.72, 0.02, 0.62)], [0.04, 0.04], "iron", 8)       # the stock, upright
    _ring(b, (-1.0, 0, 0.11), 0.13, 0.022, "iron")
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
    """A piece of anchor chain, 34 links."""
    b = MeshBuf()
    path = _curl(np.random.default_rng(seed), 34 * 0.13, 35, 0.10)
    for i in range(34):
        d = path[i + 1] - path[i]
        d3 = np.array((d[0], d[1], 0.0)) / max(float(np.hypot(*d)), 1e-9)
        side = np.array((-d3[1], d3[0], 0.0))
        flat = i % 2 == 0
        v = side if flat else np.array((0, 0, 1.0))
        _ring(b, (*(path[i] + path[i + 1]) / 2, 0.035), 0.095, 0.017, "iron", d3, v, 10, 5, 0.6)
    return b


def rope(seed: int = 5) -> MeshBuf:
    """A lost end of mooring rope, 7 m in loops."""
    b = MeshBuf()
    p = _curl(np.random.default_rng(seed), 7.0, 70, 0.10)
    z = 0.075 + 0.025 * np.sin(np.arange(70) * 0.45)          # (on the ripples' crests, here and there under the sand)
    tube(b, np.column_stack([p, z]), [0.045] * 70, "rope", 8)
    return b


def tyre() -> MeshBuf:
    """A car tyre lying askew, half filled with sand."""
    b = MeshBuf()
    prof = [(0.20, -0.09), (0.27, -0.105), (0.32, -0.085), (0.335, 0.0), (0.32, 0.085), (0.27, 0.105), (0.20, 0.09),
            (0.225, 0.0)]
    n, k = 28, len(prof)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        for j, (r, z) in enumerate(prof):
            rr = r + (0.008 if j in (2, 3, 4) and i % 2 else 0.0)
            x, y = rr * math.cos(a), rr * math.sin(a)
            pts.append((x, y, z + 0.05 + 0.22 * x))
    f = [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k)
         for i in range(n) for j in range(k)]
    b.add(pts, f, "rubber")
    return b


def lobster_pot() -> MeshBuf:
    """A half-round lobster pot: wooden base, hoops, net bars, 0.9 m."""
    b = MeshBuf()
    for y in (-0.24, -0.08, 0.08, 0.24):
        _box(b, (0, y, 0.02), (0.45, 0.035, 0.018), "wood")
    for x in (-0.43, 0.0, 0.43):
        a = np.linspace(0, math.pi, 13)
        tube(b, np.column_stack([np.full(13, x), 0.27 * np.cos(a), 0.03 + 0.36 * np.sin(a)]), [0.016] * 13, "wood", 6)
    for a in np.linspace(0.25, math.pi - 0.25, 10):
        y, z = 0.265 * math.cos(a), 0.03 + 0.355 * math.sin(a)
        tube(b, [(-0.43, y, z), (0.43, y, z)], [0.006, 0.006], "net", 4)
    for x in np.linspace(-0.36, 0.36, 9):
        a = np.linspace(0, math.pi, 11)
        tube(b, np.column_stack([np.full(11, x), 0.262 * np.cos(a), 0.03 + 0.35 * np.sin(a)]), [0.005] * 11, "net", 4)
    return b


LEFT = {"anchor": anchor, "chain": chain, "rope": rope, "tyre": tyre, "pot": lobster_pot}
LEFT_REACH = 2.6                           # m: the farthest any of them reaches from its middle (kept off the ways)


def shapes(lod: str = "DETAILED") -> dict:
    """Every shape by its group: {"rock": [...], "shell": [...], "weed": [...], "left": [...]}."""
    return {"rock": [stone(s + 1, lod) for s in range(VARIANTS["rock"])], "shell": [shell(0), shell(1)],
            "weed": [weed(s + 1) for s in range(VARIANTS["weed"])], "left": [f() for f in LEFT.values()]}


def view_rock() -> MeshBuf:
    """The 3D view's stone (20 triangles)."""
    b = MeshBuf()
    v, f = icosphere(0)
    b.add(v * (0.5, 0.38, 0.28), f, "rock")
    return b
