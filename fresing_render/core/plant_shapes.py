"""The app-made plants and rocks (task 0628a; the plants made real in task 0814). Better shapes change nothing a project
stores: a layer names a kind, never a shape.

Every maker returns a :class:`MeshBuf` in metres, standing on z = 0 at the origin. ``shape(kind, variant, lod)`` gives
the shape of one of ``core/scatter.KINDS`` in one of four versions: ``"DETAILED"`` (near the camera), ``"LIGHT"`` (further
off), ``"FAR"`` (small in the picture, task 0818a: at most ``FAR_MAX`` triangles) and ``"VIEW"`` (the 3D view: at most
``VIEW_MAX`` triangles – 100k trees must still draw). Pure Python + NumPy; the same seed gives the same shape. These are
the plants of the Netherlands; the rest of the world's grow in ``core/plant_ways.py`` from the rows of
``core/plant_sets/`` (task 0818), with the helpers here.

**How a plant grows (0814).** ``_crown`` strews points through the crown – lumps with gaps between them, more points on
the outside than inside. ``_grow`` ties them together from the stems outwards: each time the point that is cheapest to
reach (its distance + a share of the way already gone) hangs itself on the nearest wood, which gives real forks. The
wood's thickness follows from what hangs on it. The last pieces carry short twigs (``_twigs``), and every leaf starts ON
a twig (``_leaves``) – never loose in the air. The light version is the SAME plant with a share of the same leaves, each
larger, so that the leaf area stays the same: the outline, the gaps and the speckle do not change at the switch.

Each face carries a number 0 … 1 (``MeshBuf.arrays()``): the leaf's own shade in the materials (below ``DRY`` a dry one).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .terrain import fbm

DRY = 0.008                       # leaves whose number is below this are dry (blade materials: ``DRY_GRASS``)
DRY_GRASS = 0.11


class MeshBuf:
    """A mesh being put together: points, faces of any number of corners with a material name and a number 0 … 1."""

    def __init__(self):
        self.v: list = []
        self._f: list = []        # (faces n x k with their final numbers, material, a number per face)
        self.n = 0

    def add(self, verts, faces, mat: str, u=None):
        verts = np.asarray(verts, np.float32).reshape(-1, 3)
        base = self.n
        self.v.append(verts)
        self.n += len(verts)
        self.faces(faces, mat, base, u)
        return base

    def faces(self, faces, mat: str, base: int = 0, u=None):
        """More faces on points already there (numbers from ``base``), all with the same number of corners."""
        faces = np.asarray(faces, np.int32)
        if len(faces):
            self._f.append((faces + base, mat, np.full(len(faces), 0.5, np.float32) if u is None
                            else np.asarray(u, np.float32)))

    def verts(self) -> np.ndarray:
        return np.concatenate(self.v) if self.v else np.zeros((0, 3))

    @property
    def f(self) -> list:
        return [tuple(r) for f, _m, _u in self._f for r in f.tolist()]

    @property
    def m(self) -> list:
        return [m for f, m, _u in self._f for _ in range(len(f))]

    @property
    def tris(self) -> int:
        return sum(len(f) * (f.shape[1] - 2) for f, _m, _u in self._f)

    def arrays(self):
        """(points, the faces' corners in a row, corners per face, material names, material number per face, the
        number 0 … 1 per face) – what a Blender mesh takes at once."""
        names = sorted({m for _f, m, _u in self._f})
        return (self.verts(), np.concatenate([f.ravel() for f, _m, _u in self._f]),
                np.concatenate([np.full(len(f), f.shape[1], np.int32) for f, _m, _u in self._f]), names,
                np.concatenate([np.full(len(f), names.index(m), np.int32) for f, m, _u in self._f]),
                np.concatenate([u for _f, _m, u in self._f]))

    def of(self, *mats) -> list:
        """The faces (n x k arrays) of these materials."""
        return [f for f, m, _u in self._f if m in mats]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def _cross(a, b):
    """``np.cross`` of n x 3 arrays, the same numbers in a quarter of the time (a tree has hundreds of small tubes)."""
    a, b = np.broadcast_arrays(a, b)
    out = np.empty(a.shape)
    out[:, 0] = a[:, 1] * b[:, 2] - a[:, 2] * b[:, 1]
    out[:, 1] = a[:, 2] * b[:, 0] - a[:, 0] * b[:, 2]
    out[:, 2] = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    return out


def _frames(d):
    """Two directions square to each direction of ``d`` (n x 3) and to each other."""
    d = _unit(d)
    a = np.where((np.abs(d[:, 2]) > 0.9)[:, None], np.array((1.0, 0.0, 0.0)), np.array((0.0, 0.0, 1.0)))
    s = _unit(_cross(d, a))
    return s, _cross(s, d)


def tube(buf: MeshBuf, pts, radii, mat: str, sides: int = 6, cap_end: bool = True):
    """A tapered tube along points (rings at each point)."""
    pts = np.asarray(pts, float)
    radii = np.asarray(radii, float)
    ang = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    d = np.empty_like(pts)
    d[1:-1] = pts[2:] - pts[:-2]
    d[0], d[-1] = pts[1] - pts[0], pts[-1] - pts[-2]
    s, u = _frames(d)
    V = pts[:, None] + radii[:, None, None] * (np.cos(ang)[None, :, None] * s[:, None]
                                               + np.sin(ang)[None, :, None] * u[:, None])
    k = len(pts)
    j, i = np.meshgrid(np.arange(k - 1), np.arange(sides), indexing="ij")
    i2 = (i + 1) % sides
    F = np.stack([j * sides + i, j * sides + i2, (j + 1) * sides + i2, (j + 1) * sides + i], 2).reshape(-1, 4)
    base = buf.add(np.concatenate([V.reshape(-1, 3), pts[-1:]]), F, mat)
    if cap_end:
        i = np.arange(sides)
        last = (k - 1) * sides
        buf.faces(np.stack([last + i, last + (i + 1) % sides, np.full(sides, k * sides)], 1), mat, base)


def icosphere(level: int = 2):
    t = (1 + 5 ** 0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    for _ in range(level):
        cache, F2 = {}, []

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = V[a] + V[b]
                V.append(m / np.linalg.norm(m))
                cache[k] = len(V) - 1
            return cache[k]
        for a, b, c in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            F2 += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = F2
    return np.array(V), F


def _noise3(p, scale, seed, octaves=4):
    return (fbm(p[:, 0], p[:, 1], scale, octaves, seed) + fbm(p[:, 1], p[:, 2], scale, octaves, seed + 7)
            + fbm(p[:, 2], p[:, 0], scale, octaves, seed + 13)) / 3


def blob(buf: MeshBuf, centre, radii, mat: str, seed: int, rough: float = 0.25, level: int = 2):
    V, F = icosphere(level)
    V = V * (1 + rough * _noise3(V * 3, 1.0, seed))[:, None] * np.asarray(radii)
    buf.add(V + np.asarray(centre), F, mat)


# ---------------------------------------------------------------------------
# growing: a crown's points tied together into wood, twigs on it, leaves on the twigs (task 0814)
# ---------------------------------------------------------------------------


_LAST: dict = {}             # the last wood grown: a tree's near, light and far versions stand on the same


def _grow(fixed, parent, pts, near: float):
    """``_tie`` – kept for the next version of the same tree (it is the slowest step)."""
    key = tuple((a.shape, a.tobytes()) for a in (np.asarray(fixed, float), np.asarray(parent), np.asarray(pts, float))) + (near,)
    got = _LAST.get(key)
    if got is None:
        got = _tie(fixed, parent, pts, near)
        _LAST.clear()
        _LAST[key] = got
    return got[0].copy(), got[1].copy()


def _tie(fixed, parent, pts, near: float):
    """Tie ``pts`` to the wood there is (``fixed`` points, their ``parent`` numbers, -1 = in the ground), one at a time:
    the point with the lowest (distance to a piece of wood + ``near`` x that piece's way to the ground) next. Returns
    (points, parents) with every parent before its child."""
    P = np.concatenate([np.asarray(fixed, float), np.asarray(pts, float)])
    nf, n = len(fixed), len(P)
    way = np.zeros(n)
    for i in range(nf):
        if parent[i] >= 0:
            way[i] = way[parent[i]] + float(np.linalg.norm(P[i] - P[parent[i]]))
    d = np.linalg.norm(P[nf:, None] - P[None, :nf], axis=2)
    cost = d + near * way[None, :nf]
    best = cost.argmin(1)
    low = cost[np.arange(len(best)), best]
    par, order = np.full(n, -1), list(range(nf))
    par[:nf] = parent
    # Contiguous coordinates avoid an N by 3 temporary and a reduction
    # for every new branch. Keep the same x, y, z order for ties.
    x, y, z = np.ascontiguousarray(P[nf:].T)
    for _ in range(n - nf):
        j = int(low.argmin())
        i = nf + j
        par[i] = best[j]
        way[i] = way[best[j]] + float(np.linalg.norm(P[i] - P[best[j]]))
        order.append(i)
        low[j] = np.inf
        c = np.sqrt((x - x[j])**2 + (y - y[j])**2 + (z - z[j])**2) + near * way[i]
        better = (c < low) & np.isfinite(low)
        best[better] = i
        low[better] = c[better]
    order = np.array(order)
    back = np.empty(n, int)
    back[order] = np.arange(n)
    par = par[order]
    return P[order], np.where(par >= 0, back[par], -1)


def _thick(P, par, tip: float, power: float):
    """The wood's radius at every point (what hangs on it, added up), and the thickest child of each point."""
    n = len(P)
    s = np.zeros(n)
    main = np.full(n, -1)
    for i in range(n - 1, -1, -1):
        if s[i] == 0.0:
            s[i] = tip ** power
        p = par[i]
        if p >= 0:
            s[p] += s[i]
            if main[p] < 0 or s[i] > s[main[p]]:
                main[p] = i
    return s ** (1.0 / power), main


def _soften(P, par, main, nf: int, rounds: int = 2):
    """Sharp zigzags along the branches taken off; the fixed wood (the first ``nf`` points) stays."""
    has = (main >= 0) & (par >= 0)
    has[:nf] = False
    k = np.flatnonzero(has)
    for _ in range(rounds):
        Q = P.copy()
        Q[k] = 0.5 * P[k] + 0.25 * (P[par[k]] + P[main[k]])
        P = Q
    return P


def _wood(buf, P, par, main, R, mat, detailed: bool, fine: float = 0.0, mat_top=None, top: float = 0.0, skip: int = 0):
    """The branches as tubes: each runs on along its thickest child. ``fine``: thinner ones are left out (the light
    version draws them as twigs only). ``mat_top``: another bark for what starts above ``top`` m. ``skip``: the first
    points (a trunk drawn another way) left out."""
    starts = [i for i in range(skip, len(P)) if par[i] < 0] + [i for i in range(skip, len(P)) if par[i] >= 0 and main[par[i]] != i]
    for i in starts:
        chain, rad = [], []
        if par[i] >= 0:                         # begins inside the branch it leaves
            chain, rad = [P[par[i]]], [R[i]]
        while i >= 0:
            chain.append(P[i])
            rad.append(R[i])
            i = main[i]
        if len(chain) < 2 or rad[0] < fine:
            continue
        r = rad[0]
        sides = (12 if r > 0.08 else 6 if r > 0.02 else 4 if r > 0.006 else 3) if detailed else (7 if r > 0.08 else 3)
        m = mat_top if mat_top is not None and chain[0][2] > top else mat
        tube(buf, chain, rad, m, sides)


def _wood_far(buf, P, par, main, R, mat, most: int = 60, mat_top=None, top: float = 0.0, skip: int = 0):
    """The far version's wood: the ``most`` pieces that show most (thickness x length), three-sided, every branch drawn
    with a third of its points."""
    starts = [i for i in range(skip, len(P)) if par[i] < 0] \
        + [i for i in range(skip, len(P)) if par[i] >= 0 and main[par[i]] != i]
    found = []
    for i in starts:
        chain = [par[i]] if par[i] >= 0 else []
        r0 = R[i]
        while i >= 0:
            chain.append(i)
            i = main[i]
        if len(chain) < 2:
            continue
        k = sorted({0, len(chain) - 1, *range(0, len(chain), 1 + max(len(chain) // 6, 2))})
        c = np.array(chain)[k]
        rad = np.minimum(R[c], r0) if par[c[0]] >= 0 else R[c]
        found.append((float(r0 * np.linalg.norm(np.diff(P[c], axis=0), axis=1).sum()), len(found), P[c], rad))
    left = most
    for _size, _n, pts, rad in sorted(found, key=lambda f: (-f[0], f[1])):
        if len(pts) - 1 > left:
            continue
        left -= len(pts) - 1
        m = mat_top if mat_top is not None and pts[0][2] > top else mat
        tube(buf, pts, rad, m, 3, False)
        if left <= 0:
            break


def _twigs(P, par, R, rng, count: int, length, bend: float, up: float, thin: float, centre, side: float = 0.8):
    """Short twigs on the thin ends of the wood: (start, direction, length, sag) – one at every end, the others spread
    over the thin pieces by their length, leaning out of the piece, outwards from ``centre`` and ``up``."""
    ends = np.ones(len(P), bool)
    ends[par[par >= 0]] = False
    ends = np.flatnonzero(ends & (par >= 0))
    k = np.flatnonzero((par >= 0) & (R < thin))
    k = k if len(k) else ends
    E = P[k] - P[par[k]]
    w = np.linalg.norm(E, axis=1)
    m = max(count - len(ends), 0)
    pick = rng.choice(len(k), m, p=w / w.sum())
    t = rng.random(m)
    start = np.concatenate([P[ends], P[par[k]][pick] + E[pick] * t[:, None]])
    along = _unit(np.concatenate([P[ends] - P[par[ends]], E[pick]]))
    out = _unit(start - np.asarray(centre))
    n = len(start)
    lean = np.concatenate([np.full(len(ends), 0.25), np.full(m, side)])[:, None]
    d = along * (1.15 - lean) + _unit(rng.normal(0, 1, (n, 3))) * lean + out * 0.45 + np.array((0, 0, up))
    L = rng.uniform(length[0], length[1], n) * np.where(rng.random(n) < 0.08, 1.7, 1.0)   # a few stick out
    return start, _unit(d), L, np.full(n, bend) * rng.uniform(0.4, 1.6, n)


def _on_twig(tw, i, t):
    """The point at share ``t`` along twig ``i`` and the twig's direction there (it sags by its own bend)."""
    start, d, L, bend = tw
    x = (t * L[i])[:, None]
    sag = (bend[i] * t * t * L[i])[:, None] * np.array((0.0, 0.0, -1.0))
    return start[i] + d[i] * x + sag, _unit(d[i] + (2 * bend[i] * t)[:, None] * np.array((0.0, 0.0, -1.0)))


def _sticks(buf, tw, radius: float, mat: str, detailed: bool, bent: bool = False, pieces: int = 0):
    """The twigs drawn: thin three-sided sticks with one bend, in the light version one flat blade each."""
    n = len(tw[0])
    i = np.arange(n)
    ts = (0.0, 0.5, 1.0) if detailed or bent else (0.0, 1.0)
    if pieces:                                              # a long hanging one: enough bends to stay with its leaves
        ts = tuple(np.linspace(0.0, 1.0, pieces + 1))
    rings = []
    for t in ts:
        p, d = _on_twig(tw, i, np.full(n, t))
        s, u = _frames(d)
        r = radius * (1.0 - 0.65 * t) * (1.0 if detailed else 1.8)
        ang = (0.0, 2.094, 4.189) if detailed else (0.0, math.pi)
        rings.append(np.stack([p + r * (math.cos(a) * s + math.sin(a) * u) for a in ang], 1))
    k = len(rings[0][0])
    V = np.concatenate(rings, 1).reshape(-1, 3)              # each twig: its rings one after the other
    F = [(r * k + a, r * k + (a + 1) % k, (r + 1) * k + (a + 1) % k, (r + 1) * k + a)
         for r in range(len(ts) - 1) for a in range(k if detailed else 1)]
    F = np.asarray(F)[None] + (np.arange(n) * k * len(ts))[:, None, None]
    buf.add(V, F.reshape(-1, 4), mat)


# a leaf's outline: (share of its length, share of its width, share of its width it folds up) – half of it; the other
# half is its mirror image
OUTLINES = {"oval": ((0.0, 0.0, 0.0), (0.30, 0.46, 0.16), (0.68, 0.40, 0.14), (1.0, 0.0, 0.0)),
            "round": ((0.0, 0.0, 0.0), (0.34, 0.52, 0.14), (0.80, 0.42, 0.12), (1.0, 0.0, 0.0)),
            "drop": ((0.0, 0.0, 0.0), (0.22, 0.50, 0.12), (0.55, 0.30, 0.10), (1.0, 0.0, 0.0)),
            "narrow": ((0.0, 0.0, 0.0), (0.38, 0.44, 0.18), (0.72, 0.36, 0.16), (1.0, 0.0, 0.0))}


def _leaves(buf, tw, rng, per: int, size: float, wide: float, mat: str, outline: str, stalk: float, up: float,
            droop: float, share: float, detailed: bool, spiral: float = 2.4, far: float = 0.0):
    """``per`` leaves on each twig, each starting on it (a stalk of ``stalk`` x its length first), spread round it,
    turned to the light (``up``) and hanging a little (``droop``). ``share`` < 1 (the light version): that share of the
    very same leaves, longer and wider by 1 / sqrt(share) – the same leaf area. ``far`` (x their size): a few big ones that stand for
    a twig full of leaves each – they lie across their place on the twig, so the outline stays where it is."""
    n = len(tw[0]) * per
    i = np.repeat(np.arange(len(tw[0])), per)
    t = (np.tile(np.arange(per), len(tw[0])) + rng.random(n)) / per
    t = 0.12 + 0.88 * t
    turn = np.arange(n) * spiral + rng.normal(0, 0.35, n)
    L = size * rng.uniform(0.65, 1.25, n)
    nod = rng.normal(0, 1, (n, 3))
    u = rng.random(n)
    fwd = rng.uniform(0.25, 0.75, n)
    if share < 1.0:
        keep = np.flatnonzero(rng.random(n) < share)
        i, t, turn, nod, u, fwd = (a[keep] for a in (i, t, turn, nod, u, fwd))
        L = L[keep] / math.sqrt(share)
    L = L * (far or 1.0)
    p, d = _on_twig(tw, i, t)
    s, q = _frames(d)
    way = _unit(np.cos(turn)[:, None] * s + np.sin(turn)[:, None] * q + fwd[:, None] * d
                + np.array((0.0, 0.0, -droop)) + 0.18 * nod)
    normal = nod * 0.45 + np.array((0.0, 0.0, up))
    normal = _unit(normal - (normal * way).sum(1)[:, None] * way)
    across = np.cross(normal, way)
    st = stalk if share >= 1.0 else stalk * 0.3           # a larger leaf stays as near its twig
    base = p + way * ((-0.5 if far else st) * L)[:, None]
    L = L[:, None]
    half = OUTLINES[outline]
    if not detailed:                                        # one fold less: four corners, the same area
        wide = wide * 1.12
        half = (half[0], (0.42, 0.5, 0.12), half[-1])
    right = [base + way * L * a + across * L * wide * b + normal * L * wide * c - np.array((0, 0, 0.16)) * L * a * a
             for a, b, c in half]
    left = [base + way * L * a - across * L * wide * b + normal * L * wide * c - np.array((0, 0, 0.16)) * L * a * a
            for a, b, c in half[1:-1]]
    V = np.stack(right + left[::-1], 1)
    m, k = len(p), V.shape[1]
    tip = len(half) - 1
    base_no = (np.arange(m) * k)[:, None]
    b0 = buf.add(V.reshape(-1, 3), base_no + np.arange(tip + 1)[None], mat, u)
    buf.faces(base_no + np.array([*range(tip, k), 0])[None], mat, b0, u)


def _crown(rng, n: int, lumps: int, lump: float, place, flat: float = 0.7, shell: float = 0.55):
    """``n`` points in ``lumps`` round lumps of radius ``lump`` (``flat`` = their height's share) whose middles
    ``place(k)`` gives; between ``shell`` and 1 of each lump's radius, more towards its upper side."""
    mid = np.array([place(k) for k in range(lumps)])
    j = rng.integers(0, lumps, n)
    d = _unit(rng.normal(0, 1, (n, 3)) + np.array((0, 0, 0.35)))
    r = lump * (shell + (1 - shell) * rng.random(n)) * (rng.uniform(0.7, 1.25, lumps)[j])
    return mid[j] + d * r[:, None] * np.array((1.0, 1.0, flat))


# ---------------------------------------------------------------------------
# the plants
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Bush:
    """One kind of bush. Sizes in m at scale 1."""
    name: str
    height: float
    radius: float
    foot: float                  # radius at the ground, a share of ``radius``
    middle: float                # height of the widest place, a share of the height
    stems: int
    points: int
    twigs: int
    twig: tuple                  # their length, shortest and longest
    up: float                    # how much the twigs turn up
    per: int                     # leaves on a twig
    leaf: float                  # a leaf's length
    wide: float
    outline: str
    bark: str
    mat: str
    lumpy: float                 # how uneven its outline is
    feet: float = 0.11           # how far apart its stems stand, a share of ``radius``
    mat_b: str = ""              # a second colour (berries, flowers) on ``part_b`` of its twigs
    part_b: float = 0.0


BUSHES = (                       # what grows beside a yard, a ditch or a dike in the Netherlands (tasks/0814/LOOK.md)
    Bush("Hawthorn", 1.45, 0.86, 0.78, 0.42, 9, 420, 1150, (0.07, 0.17), 0.25, 9, 0.040, 0.80, "round", "bark",
         "leaf_hawthorn", 0.24),
    Bush("Dogwood", 1.75, 0.68, 0.62, 0.62, 14, 330, 760, (0.10, 0.24), 0.70, 8, 0.066, 0.56, "oval", "bark_red",
         "leaf_dogwood", 0.30),
    Bush("Grey willow", 0.98, 0.98, 0.86, 0.36, 15, 460, 1100, (0.10, 0.22), 0.45, 9, 0.058, 0.42, "narrow", "bark",
         "leaf_willow", 0.28),
)
SHARE = {"bush": 0.24, "broadleaf": 0.22, "spruce": 0.22, "pine": 0.22}    # leaves the light version keeps
# A tree is never seen from as near as a bush: up close it draws this share of its leaves, each larger by the same
# rule – measured in a forest of 13,651 trees, the nearest trees' 200,000 triangles were what made a picture slow.
NEAR = {"broadleaf": 0.62, "spruce": 0.45, "pine": 0.45}
FAR_MAX = 1500                    # triangles of a "FAR" shape at most
# the leaves it keeps, and how much longer than their area asks (big leaves lie over each other: measured against the light
# version's outline at 40 points high, tests/test_plants_far_0818.py)
FAR_LEAVES = {"broadleaf": 600, "spruce": 620, "pine": 590, "bush": 420}
FAR_GROW = {"broadleaf": 1.12, "alder": 1.04, "birch": 1.18, "spruce": 1.10, "pine": 1.12, "bush": 1.09}


def _share(what: str, lod: str, leaves: int) -> float:
    """The share of a plant's leaves a version draws."""
    if lod == "FAR":
        return min(1.0, FAR_LEAVES[what] / max(leaves, 1))
    return NEAR.get(what, 1.0) if lod == "DETAILED" else SHARE[what]


def bush(seed: int = 1, size: float = 1.4, lod: str = "DETAILED", kind=None, room: int = 0) -> MeshBuf:
    """A bush of one of ``BUSHES`` (``kind``: its number or a ``Bush``; None = by the seed): stems from one foot, forks,
    twigs with leaves down to the ground, bare wood inside. ``size``: 1.4 = as it grows. ``room``: triangles it may cost
    (0 = the share of leaves of ``SHARE``)."""
    B = kind if isinstance(kind, Bush) else BUSHES[(seed - 1) % len(BUSHES) if kind is None else kind]
    rng = np.random.default_rng(1000 + seed)
    detailed = lod == "DETAILED"
    b = MeshBuf()
    k = size / 1.4
    # the crown's points: a rounded body with lumps, most of them near its outside
    n = B.points
    az = rng.uniform(0, 2 * math.pi, n)
    z = rng.beta(1.15, 1.15, n)
    r = np.where(z < B.middle, B.foot + (1 - B.foot) * np.sin(0.5 * math.pi * z / B.middle),
                 np.sqrt(np.maximum(1 - ((z - B.middle) / (1.0 - B.middle)) ** 2, 0.0)))
    d = np.column_stack([np.cos(az), np.sin(az), z * 1.6])
    lump = 1.0 + B.lumpy * 2.2 * _noise3(d * 2.1, 1.0, seed * 17, 3)
    rr = 1.0 - 0.62 * rng.random(n) ** 1.7                   # outside dense, the inside bare
    pts = np.column_stack([np.cos(az) * B.radius * r * lump * rr, np.sin(az) * B.radius * r * lump * rr,
                           0.05 + (B.height - 0.13) * z * (0.86 + 0.14 * lump) * (0.35 + 0.65 * rr)])
    lean = np.array((rng.normal(0, 0.08), rng.normal(0, 0.08)))
    pts[:, :2] += pts[:, 2:3] * lean
    pts[:, :2] *= min(1.0, 1.12 / float(np.hypot(pts[:, 0], pts[:, 1]).max()))      # inside the kind's reach
    # its stems out of one foot
    a = np.arange(B.stems) * 2.4 + rng.normal(0, 0.3, B.stems)
    q = B.feet * B.radius * np.sqrt(rng.random(B.stems))
    foot = np.column_stack([np.cos(a) * q, np.sin(a) * q, np.full(B.stems, -0.06)])
    P, par = _grow(foot, np.full(B.stems, -1), pts, 0.55)
    R, main = _thick(P, par, 0.0017, 2.15)
    P = _soften(P, par, main, B.stems)
    if lod == "FAR":
        _wood_far(b, P * k, par, main, R * k, B.bark, 24)
    else:
        _wood(b, P * k, par, main, R * k, B.bark, detailed, 0.0 if detailed else 0.0024 * k)
    tw = _twigs(P * k, par, R, rng, B.twigs, (B.twig[0] * k, B.twig[1] * k), 0.10, B.up, 0.0042,
                (0.0, 0.0, B.height * 0.35 * k))
    tw[0][:, 2] = np.maximum(tw[0][:, 2], 0.02 * k)
    low = tw[0][:, 2] + tw[1][:, 2] * tw[2] < 0.03 * k        # none grows into the ground
    tw[1][low] = _unit(tw[1][low] * np.array((1.0, 1.0, 0.0)) + np.array((0.0, 0.0, 0.35)))
    if lod != "FAR":
        _sticks(b, tw, 0.0013 * k, B.bark, detailed)
    share = _share("bush", lod, len(tw[0]) * B.per)
    if room and lod != "FAR":                               # no more than it may cost
        share = min(share, max(room - b.tris, 0.1 * room) / (len(tw[0]) * B.per * (4.0 if detailed and B.outline != "needle" else 2.0)))
    far = FAR_GROW["bush"] if lod == "FAR" else 0.0
    if B.mat_b and B.part_b:                                # berries or flowers: some of its twigs in another colour
        i = np.arange(len(tw[0]))
        pick = np.floor((i + 1) * B.part_b) > np.floor(i * B.part_b)
        _leaves(b, tuple(a[pick] for a in tw), rng, B.per, B.leaf * 0.8 * k, 0.9, B.mat_b, "round", 0.12, 0.5, 0.3, share, False,
                far=far)
        tw = tuple(a[~pick] for a in tw)
    if B.outline == "needle":
        _needles(b, tw, rng, B.per, B.leaf * k, B.wide, B.mat, 0.7, share, 0.25, far=far)
    else:
        _leaves(b, tw, rng, B.per, B.leaf * k, B.wide, B.mat, B.outline, 0.12, 0.85, 0.12, share, detailed, far=far)
    return b


@dataclass(frozen=True)
class Tree:
    """One kind of broad-leaved tree, 12 m high at scale 1."""
    name: str
    radius: float                # m, its crown
    base: float                  # m, where the crown starts
    widest: float                # where along the crown it is widest (0 = its foot, 1 = its top)
    top: float                   # how pointed the top is (0.5 round, 1 a cone)
    lumps: int
    lump: float                  # m, a lump's radius
    points: int
    leader: float                # how far up the crown the trunk runs on
    trunk: float                 # m, the trunk's radius at breast height
    twigs: int
    twig: tuple
    up: float
    bend: float                  # how much the twigs hang
    per: int
    leaf: float
    wide: float
    outline: str
    bark: str
    mat: str


TREES = (
    Tree("Oak", 5.0, 3.0, 0.42, 0.55, 32, 1.60, 1000, 0.45, 0.20, 4300, (0.22, 0.46), 0.25, 0.12, 10, 0.135, 0.56, "oval",
         "bark", "leaf_oak"),
    Tree("Birch", 3.0, 2.5, 0.36, 0.85, 36, 1.00, 850, 0.92, 0.12, 3700, (0.35, 0.80), -0.35, 0.55, 12, 0.085, 0.76,
         "drop", "bark_birch", "leaf_birch"),
    Tree("Alder", 3.5, 2.0, 0.30, 0.75, 34, 1.25, 900, 0.90, 0.15, 3900, (0.20, 0.42), 0.25, 0.12, 10, 0.110, 0.82, "round",
         "bark", "leaf_alder"),
)


def _trunk(rng, height: float, step: float, wobble: float):
    """A trunk's middle line (its points, each hanging on the one below), slightly off straight."""
    z = np.concatenate([[-0.3, 0.0, 0.12, 0.3, 0.6], np.arange(1.0, height, step), [height]])
    a = rng.uniform(0, 2 * math.pi, 2)
    s = np.maximum(z, 0) / height
    x = wobble * (np.sin(a[0] + s * 4.2) - math.sin(a[0]))
    y = wobble * (np.sin(a[1] + s * 3.4) - math.sin(a[1]))
    return np.column_stack([x, y, z]), np.arange(-1, len(z) - 1)


def _flare(P, R, nf: int, breast: float):
    """The trunk's thickness set to ``breast`` at 1.3 m and widened to its roots at the foot."""
    R = R.copy()
    j = int(np.argmin(np.abs(P[:nf, 2] - 1.3)))
    R[:nf] *= breast / R[j]
    R[:nf] = np.minimum(R[:nf], breast * 1.12)
    R[:nf] *= 1.0 + 0.75 * np.exp(-np.maximum(P[:nf, 2], 0.0) / 0.22)
    return R


def tree(seed: int = 1, height: float = 12.0, lod: str = "DETAILED", kind: int | None = None) -> MeshBuf:
    """A broad-leaved tree of one of ``TREES`` (``kind``; None = by the seed): a trunk wide at its foot, branches to
    lumps of leaves with gaps between them, every leaf on a twig."""
    T = TREES[(seed - 1) % len(TREES) if kind is None else kind]
    rng = np.random.default_rng(2000 + seed)
    detailed = lod == "DETAILED"
    b = MeshBuf()
    k = height / 12.0
    H = 12.0 * rng.uniform(0.92, 1.0)
    crown = H - T.base
    trunk, tpar = _trunk(rng, T.base + crown * T.leader, 0.55, 0.16)
    turn = rng.uniform(0, 6.28)
    ends = rng.permutation(T.lumps)

    def place(j):
        s = (ends[j] + rng.uniform(0.2, 0.8)) / T.lumps                  # its height in the crown
        s = s ** 0.85
        w = math.sin(0.5 * math.pi * min(s / T.widest, 1.0)) * 0.5 + 0.5 if s < T.widest else \
            max(1.0 - ((s - T.widest) / (1.0 - T.widest)) ** (1.0 / T.top), 0.0) ** T.top
        r = max(T.radius * w - T.lump * 0.95, 0.05) * (1.0 if rng.random() < 0.72 else rng.uniform(0.3, 0.8))
        az = turn + j * 2.39996 + rng.normal(0, 0.25)
        return (math.cos(az) * r, math.sin(az) * r, T.base + T.lump * 0.45 + s * (crown - T.lump * 1.05))
    pts = _crown(rng, T.points, T.lumps, T.lump, place)
    pts = np.concatenate([pts, trunk[-1] + rng.normal(0, 0.3, (12, 3)) + np.array((0, 0, 0.35))])
    pts[:, 2] = np.minimum(pts[:, 2], H - 0.15)
    P, par = _grow(trunk, tpar, pts, 0.42)
    nf = len(trunk)
    R, main = _thick(P, par, 0.0055, 2.05)
    P = _soften(P, par, main, nf)
    R = _flare(P, R, nf, T.trunk)
    if lod == "FAR":
        _wood_far(b, P * k, par, main, R * k, T.bark, 32)
    else:
        _wood(b, P * k, par, main, R * k, T.bark, detailed, 0.0 if detailed else 0.012 * k)
    tw = _twigs(P * k, par, R, rng, T.twigs, (T.twig[0] * k, T.twig[1] * k), T.bend, T.up, 0.016,
                (0.0, 0.0, (T.base + crown * 0.4) * k))
    if lod != "FAR":
        _sticks(b, tw, 0.0032 * k, "bark", False, detailed or T.bend > 0.3)  # a birch's hang: never drawn straight
    _leaves(b, tw, rng, T.per, T.leaf * k, T.wide, T.mat, T.outline, 0.14, 0.85, 0.25,
            _share("broadleaf", lod, len(tw[0]) * T.per), False, far=FAR_GROW.get(T.name.lower(), FAR_GROW["broadleaf"]) if lod == "FAR" else 0.0)
    return b


def _needles(buf, tw, rng, per: int, length: float, wide: float, mat: str, fwd: float, share: float, up: float = 0.0,
             far: float = 0.0):
    """Needles round each twig: ``per`` thin blades (four corners), leaning along it by ``fwd``; the light version as
    ``_leaves`` does it."""
    n = len(tw[0]) * per
    i = np.repeat(np.arange(len(tw[0])), per)
    t = (np.tile(np.arange(per), len(tw[0])) + rng.random(n)) / per
    turn = np.arange(n) * 2.4 + rng.normal(0, 0.4, n)
    L = length * rng.uniform(0.75, 1.2, n)
    u = np.repeat(rng.random(len(tw[0])), per) * 0.6 + rng.random(n) * 0.4
    if share < 1.0:
        keep = np.flatnonzero(rng.random(n) < share)
        i, t, turn, L, u = i[keep], t[keep], turn[keep], L[keep] / math.sqrt(share), u[keep]
    p, d = _on_twig(tw, i, t)
    s, q = _frames(d)
    way = _unit(np.cos(turn)[:, None] * s + np.sin(turn)[:, None] * q + fwd * d + np.array((0.0, 0.0, up)))
    if far:                                                 # a few that stand for a twig's needles: along it, as wide
        way = _unit(way + 1.2 * d)                          # as those stood out, across their place on it
        w = far * 0.5 * np.sqrt(2.0 * wide) * L
        L = far * np.sqrt(2.0 * wide) * L
        p = p - way * (0.5 * L)[:, None]
    else:
        w = wide * L
    across = _unit(np.cross(way, d))
    w = w[:, None]
    L = L[:, None]
    V = np.stack([p, p + way * L * 0.5 + across * w, p + way * L, p + way * L * 0.5 - across * w], 1)
    k = np.arange(len(p))[:, None] * 4
    buf.add(V.reshape(-1, 3), k + np.arange(4)[None], mat, u)


def spruce(seed: int = 1, height: float = 14.0, lod: str = "DETAILED") -> MeshBuf:
    """A spruce: rings of branches that sag and turn up at their ends, side branches in a flat fan, hanging twigs with
    needles; the rings are uneven, so gaps show the trunk."""
    rng = np.random.default_rng(3000 + seed)
    detailed = lod == "DETAILED"
    b = MeshBuf()
    k = height / 14.0
    H = 14.0 * rng.uniform(0.9, 1.0)
    wide = rng.uniform(0.86, 1.0) * 3.4
    trunk, tpar = _trunk(rng, H, 0.6, 0.05)
    P, par = [tuple(p) for p in trunk], list(tpar)
    nf = len(trunk)
    fans, ends = [], []
    z = 0.9
    while z < H - 0.35:
        s = z / H
        reach = wide * (1.0 - s) ** 0.82 + 0.12
        n = int(rng.integers(5, 8))
        a0 = rng.uniform(0, 6.28)
        for j in range(n):
            az = a0 + 2 * math.pi * j / n + rng.normal(0, 0.2)
            L = reach * rng.uniform(0.68, 1.08) * (0.55 if rng.random() < 0.08 else 1.0)
            out = np.array((math.cos(az), math.sin(az), 0.0))
            zz = z + rng.normal(0, 0.09)
            at = int(np.argmin(np.abs(trunk[:, 2] - zz)))
            rise = 0.55 * (s - 0.35)                       # the lower ones hang, the upper ones stand up
            last = at
            prev = None
            for q in np.linspace(0.12, 1.0, max(int(L / 0.32), 3)):
                p = np.array((trunk[at][0], trunk[at][1], zz)) + out * L * q \
                    + np.array((0, 0, L * (rise * q - 0.34 * q * (1 - q) * 1.2 + 0.10 * q * q)))
                P.append(tuple(p))
                par.append(last)
                last = len(P) - 1
                if prev is not None:
                    fans.append((prev, p - prev, out, L, q))
                prev = p
            ends.append((prev, out))
        z += (0.62 - 0.30 * s) * rng.uniform(0.8, 1.2)
    P, par = np.array(P), np.array(par)
    R, main = _thick(P, par, 0.005, 2.0)
    main[:nf - 1] = np.arange(1, nf)                       # the trunk runs on to its top
    R[:nf] = 0.15 * np.clip(1.0 - P[:nf, 2] / H, 0.05, 1.0) ** 0.9 * (1 + 0.8 * np.exp(-np.maximum(P[:nf, 2], 0) / 0.22))
    R[nf:] = np.minimum(R[nf:], 0.032)
    if lod == "FAR":
        _wood_far(b, P * k, par, main, R * k, "bark", 26)
    else:
        _wood(b, P * k, par, main, R * k, "bark", detailed, 0.0 if detailed else 0.014 * k)
    # the fans: side twigs left and right of every branch, shorter towards its end; each carries needles
    st, di, le, sg = [], [], [], []
    for p, step, out, L, q in fans:
        side = np.array((-out[1], out[0], 0.0))
        m = 11
        t = rng.random(m)
        sgn = np.where(np.arange(m) % 2 == 0, 1.0, -1.0)
        st.append(p + step * t[:, None])
        di.append(out * 0.75 + side * sgn[:, None] * rng.uniform(0.6, 1.1, (m, 1)) + rng.normal(0, 0.20, (m, 3))
                  + np.array((0, 0, -0.30)))
        le.append((0.16 + 0.42 * L / wide * (1.12 - q) + 0.05) * rng.uniform(0.7, 1.25, m))
        sg.append(np.full(m, 0.28) * rng.uniform(0.5, 1.6, m))
    for p, out in ends:
        st.append(p[None])
        di.append((out + np.array((0, 0, 0.25)))[None])
        le.append(np.array([0.22]))
        sg.append(np.array([0.0]))
    top = trunk[-1]
    st.append(np.repeat((top - np.array((0, 0, 0.25)))[None], 7, 0))
    di.append(np.concatenate([[(0, 0, 1.0)], np.column_stack([np.cos(np.arange(6) * 1.05), np.sin(np.arange(6) * 1.05),
                                                            np.full(6, 0.9)])]))
    le.append(np.array([0.55] + [0.3] * 6))
    sg.append(np.zeros(7))
    tw = (np.concatenate(st) * k, _unit(np.concatenate(di)), np.concatenate(le) * k, np.concatenate(sg))
    if lod != "FAR":
        _sticks(b, tw, 0.0045 * k, "bark", False, detailed)
    _needles(b, tw, rng, 17, 0.088 * k, 0.12, "needles_spruce", 0.8, _share("spruce", lod, len(tw[0]) * 17),
             far=FAR_GROW["spruce"] if lod == "FAR" else 0.0)
    return b


def pine(seed: int = 1, height: float = 14.0, lod: str = "DETAILED") -> MeshBuf:
    """A Scots pine: a long bare trunk, orange higher up, a few heavy branches and flat clouds of needle tufts."""
    rng = np.random.default_rng(4000 + seed)
    detailed = lod == "DETAILED"
    b = MeshBuf()
    k = height / 14.0
    H = 14.0 * rng.uniform(0.86, 0.97)
    base = H * rng.uniform(0.48, 0.56)
    trunk, tpar = _trunk(rng, H - 1.2, 0.6, 0.28)
    lumps = 21
    turn = rng.uniform(0, 6.28)

    def place(j):
        s = (j + 0.5) / lumps
        r = 3.0 * math.sin(math.pi * (0.30 + 0.62 * s)) * rng.uniform(0.62, 1.0)
        az = turn + j * 2.39996 + rng.normal(0, 0.3)
        c = trunk[-1]
        return (c[0] + math.cos(az) * r, c[1] + math.sin(az) * r, base + 0.4 + s * (H - base - 0.9))
    pts = _crown(rng, 720, lumps, 1.05, place, 0.5, 0.30)
    pts[:, 2] = np.minimum(pts[:, 2], H - 0.1)
    P, par = _grow(trunk, tpar, pts, 0.35)
    nf = len(trunk)
    R, main = _thick(P, par, 0.0065, 2.0)
    P = _soften(P, par, main, nf)
    R = _flare(P, R, nf, 0.16)
    if lod == "FAR":
        _wood_far(b, P * k, par, main, R * k, "bark_pine", 34)
    else:
        _wood(b, P * k, par, main, R * k, "bark_pine", detailed, 0.0 if detailed else 0.014 * k)
    tw = _twigs(P * k, par, R, rng, 3300, (0.12 * k, 0.28 * k), 0.0, 0.75, 0.016, (0.0, 0.0, base * k))
    if lod != "FAR":
        _sticks(b, tw, 0.005 * k, "bark_pine", False)
    _needles(b, tw, rng, 26, 0.110 * k, 0.060, "needles_pine", 0.75, _share("pine", lod, len(tw[0]) * 26), 0.1,
             far=FAR_GROW["pine"] if lod == "FAR" else 0.0)
    return b


def conifer(seed: int = 1, height: float = 14.0, lod: str = "DETAILED") -> MeshBuf:
    """A spruce, every third one a Scots pine."""
    return pine(seed, height, lod) if seed % 3 == 0 else spruce(seed, height, lod)


# the seeds of the conifers' variants: 4 spruces (0, 1, 3, 4) and 4 pines (2, 5, 6, 7) – neighbours of one kind need 4
CONIFER_SEEDS = (1, 2, 3, 4, 5, 6, 9, 12)


@dataclass(frozen=True)
class Clump:
    """One kind of grass clump (at 0.28 m)."""
    blades: int
    tall: float
    spread: float
    lean: float
    wide: float                  # m, half a blade
    stalks: int                  # with a seed head
    dry: float                   # share of dry blades on top of the usual
    head: float = 1.0            # its seed heads x this large


CLUMPS = (Clump(12, 1.0, 0.09, 0.42, 0.0043, 0, 0.0), Clump(15, 0.62, 0.11, 0.62, 0.0045, 0, 0.0),
          Clump(11, 1.45, 0.07, 0.36, 0.0047, 1, 0.05), Clump(13, 0.85, 0.12, 0.55, 0.0041, 0, 0.35),
          Clump(9, 1.15, 0.06, 0.50, 0.0055, 2, 0.12), Clump(14, 0.75, 0.10, 0.70, 0.0043, 0, 0.08))


def grass_clump(seed: int = 1, blades: int | None = None, height: float = 0.28, spread: float | None = None,
                clump: Clump | None = None, mat: str = "grass_blade") -> MeshBuf:
    """Bent blades from one spot (3 pieces, the last to a point), some of them dry, now and then a stalk with a seed
    head; ``CLUMPS`` by the seed: short and thick, tall, lying over, half dry."""
    C = clump or CLUMPS[(seed - 1) % len(CLUMPS)]
    rng = np.random.default_rng(5000 + seed)
    b = MeshBuf()
    n = C.blades if blades is None else blades
    ts = np.array((0.0, 0.38, 0.74, 1.0))
    st = C.stalks if blades is None else 0
    m = n + st
    stalk = np.arange(m) >= n
    foot = rng.normal(0, C.spread if spread is None else spread, (m, 2))
    az = np.arctan2(foot[:, 1], foot[:, 0]) + rng.normal(0, 1.1, m)           # they fall outwards
    lean = np.where(stalk, 0.18, np.clip(rng.gamma(3.0, C.lean / 3.0, m), 0.05, 1.5))
    h = height * C.tall * np.where(stalk, 1.55, rng.uniform(0.45, 1.25, m))
    w = np.where(stalk, 0.0011, C.wide * rng.uniform(0.7, 1.3, m))
    u = rng.random(m)
    parched = 0.2 if C.dry > 0.6 else 1.0                    # (a dry kind is dry everywhere, not only in dry patches)
    u = np.where(rng.random(m) < C.dry, u * DRY_GRASS * parched, DRY_GRASS * 0.6 + u * (1 - DRY_GRASS * 0.6))
    u = np.where(stalk, 0.0, u)                              # a stalk and its seeds are straw
    out = np.column_stack([np.cos(az), np.sin(az), np.zeros(m)])
    twist = rng.normal(0, 0.5, m)
    side = np.column_stack([-np.sin(az + twist), np.cos(az + twist), np.zeros(m)])
    c = np.column_stack([foot, np.zeros(m)])[:, None] + out[:, None] * (h * lean)[:, None, None] * (ts ** 2)[None, :, None] \
        + np.array((0, 0, 1.0)) * (h[:, None] * (ts - 0.42 * np.minimum(lean, 1.1)[:, None] * ts ** 2.2))[:, :, None]
    ww = w[:, None] * np.where(stalk[:, None], np.array((1.0, 0.9, 0.7, 0.5)), np.array((0.85, 1.0, 0.68, 0.05)))
    V = np.stack([c - side[:, None] * ww[:, :, None], c + side[:, None] * ww[:, :, None]], 2)
    F = np.array([(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)])
    F = (F[None] + (np.arange(m) * 8)[:, None, None]).reshape(-1, 4)
    b.add(V.reshape(-1, 3), F, mat, np.repeat(u, 3))
    for j in np.flatnonzero(stalk):                         # the seed head: small grains up the stalk's end
        g = 11
        t = np.linspace(0.0, 1.0, g)
        p = c[j, 2] + (c[j, 3] - c[j, 2]) * (0.35 + 0.65 * t[:, None])
        a = np.arange(g) * 2.4
        o = np.column_stack([np.cos(a), np.sin(a), np.full(g, 1.1)]) * (0.013 * C.head * (1.15 - t))[:, None]
        s = np.column_stack([-np.sin(a), np.cos(a), np.zeros(g)]) * 0.0022 * C.head
        V = np.stack([p, p + o * 0.5 + s, p + o, p + o * 0.5 - s], 1).reshape(-1, 3)
        b.add(V, np.arange(g * 4).reshape(-1, 4), mat, np.zeros(g))
    return b


def rock(seed: int = 1, size: float = 1.0, lod: str = "DETAILED") -> MeshBuf:
    rng = np.random.default_rng(seed)
    b = MeshBuf()
    V, F = icosphere(3 if lod == "DETAILED" else 1)
    stretch = np.array((1.0, rng.uniform(0.6, 0.9), rng.uniform(0.45, 0.7)))
    V = V * (1 + 0.35 * _noise3(V * 2.0, 1.0, seed, 5))[:, None] * stretch * size * 0.5
    V[:, 2] = np.maximum(V[:, 2], -0.2 * size)        # sunk a little, flat underneath
    b.add(V, F, "rock")
    return b


# ---------------------------------------------------------------------------
# one entry for the Blender side (0628b)
# ---------------------------------------------------------------------------

LODS = ("DETAILED", "LIGHT", "VIEW", "FAR")
VIEW_MAX = 40                     # triangles of a "VIEW" shape at most


def _lump(b: MeshBuf, centre, radii, mat: str, seed: int, rough: float = 0.25):
    blob(b, centre, radii, mat, seed, rough, 0)


def _view(kind: str, variant: int) -> MeshBuf:
    """The 3D view's shape: the size and outline of the plant it stands for in a few triangles."""
    b = MeshBuf()
    if kind == "broadleaf":
        T = TREES[variant % len(TREES)]
        tube(b, [(0, 0, -0.3), (0, 0, T.base + 1.5)], [T.trunk * 1.4, T.trunk], "bark", 3, False)
        mid = (T.base + 11.6) / 2
        _lump(b, (0, 0, mid), (T.radius * 0.95, T.radius * 0.95, (11.6 - T.base) / 2), T.mat, variant + 1)
        return b
    if kind == "conifer":
        if CONIFER_SEEDS[variant] % 3 == 0:                   # the pine: a flat crown on a long trunk
            tube(b, [(0, 0, -0.3), (0, 0, 9.0)], [0.22, 0.13], "bark_pine", 3, False)
            _lump(b, (0, 0, 10.0), (3.1, 3.1, 2.9), "needles_pine", variant + 1)
            return b
        ang = np.linspace(0, 2 * math.pi, 6, endpoint=False)
        ring = np.column_stack([np.cos(ang) * 3.2, np.sin(ang) * 3.2, np.full(6, 0.8)])
        i = np.arange(6)
        base = b.add(np.concatenate([ring, [(0.0, 0.0, 13.6)]]), np.stack([i, (i + 1) % 6, np.full(6, 6)], 1),
                     "needles_spruce")
        b.faces([tuple(range(5, -1, -1))], "needles_spruce", base)
        tube(b, [(0, 0, -0.3), (0, 0, 1.0)], [0.24, 0.18], "bark", 3, False)
        return b
    if kind == "bush":
        B = BUSHES[variant % len(BUSHES)]
        _lump(b, (0, 0, B.height * 0.46), (B.radius, B.radius, B.height * 0.52), B.mat, variant + 1, 0.3)
        return b
    if kind in ("boulder", "stones"):
        V, F = icosphere(0)
        V = V * np.array((0.5, 0.38, 0.28))
        V[:, 2] = np.maximum(V[:, 2], -0.1)
        b.add(V, F, "rock")
        return b
    if kind == "grass":
        return grass_clump(variant + 1, blades=4)
    raise ValueError(f"No shape for the kind '{kind}'")


def shape(kind: str, variant: int = 0, lod: str = "DETAILED") -> MeshBuf:
    """The shape of ``variant`` (0 … the kind's ``variants`` - 1) of a kind of ``core/scatter.KINDS`` at scale 1 –
    the same size the kind's ``height`` names – in version ``lod`` (``LODS``)."""
    if lod not in LODS:
        raise ValueError(f"A shape's version is one of {', '.join(LODS)}, not '{lod}'")
    from .scatter import KINDS
    if kind not in KINDS:
        raise ValueError(f"No shape for the kind '{kind}'")
    if not (isinstance(variant, (int, np.integer)) and not isinstance(variant, bool)
            and 0 <= variant < KINDS[kind].variants):
        raise ValueError(f"A {kind} has the shapes 0 … {KINDS[kind].variants - 1}, not {variant!r}")
    seed = int(variant) + 1
    if lod == "VIEW":
        return _view(kind, int(variant))
    if kind == "broadleaf":
        return tree(seed, 12.0, lod)
    if kind == "conifer":
        return conifer(CONIFER_SEEDS[int(variant)], 14.0, lod)
    if kind == "bush":
        return bush(seed, 1.4, lod)
    if kind == "boulder":
        return rock(seed, 1.0, lod)
    if kind == "stones":
        return rock(seed + 10, 1.0, lod)
    if kind == "grass":
        return grass_clump(seed, None if lod == "DETAILED" else 6 if lod == "LIGHT" else 5)
    raise ValueError(f"No shape for the kind '{kind}'")
