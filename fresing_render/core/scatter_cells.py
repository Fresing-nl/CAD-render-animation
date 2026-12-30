"""Big woods: which plants are drawn, how large and in which shape, far from the eye (task 0819, study 0799 idea B). Pure
Python + NumPy, no Blender.

**Few plants stand for many.** Far away a tree is a few picture points wide. From the distance where its crown is
``LEAST_POINTS`` wide, fewer and fewer of them are drawn and each that stays gets as much wider as others went: the wood
keeps its cover, its height, its colours and its speckle, and there is no line where one way of drawing ends and another
begins. At twice that distance one plant in four stands, at four times one in sixteen: how many plants a picture costs
hardly depends on how far the wood goes on.

* **Which stay** is a number of the plant's own place (``rank``): in every 2 x 2 cells of the scatter one of the four stays
  longest, in every 4 x 4 one of those, and so on, in an order drawn by chance per block – never two gaps side by side,
  never a pattern, the same plants on any PC and from any side.
* ``begin`` = the distance (m) from which a plant gets wider, ``gone`` = where it leaves (``leave``); both for a picture
  ``PICTURE`` points wide through a 35 mm lens. ``shown`` is the rule in NumPy; the node groups "FR scatter" (renders)
  and "FR woods" (the 3D view) work the same out (``tests/test_big_woods.py`` compares them).

**Squares.** The 3D view draws a big wood as one mesh per square of ground (``Grid``: the terrain's tiles, or 2 x 2, 4 x 4
… of them): near plants in their view shape, the rest as ``crown``s of eight triangles, all layers together. ``due`` says
which squares have to be worked out again when the eye has moved, the most wrong first."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import scatter as S
from .plant_shapes import MeshBuf

PICTURE = 1280.0                 # points: the picture's width the distances below are meant for
FOCAL = PICTURE * 35.0 / 36.0    # points per m at 1 m: a 35 mm lens on that picture
WIDEST = 1920.0                  # a wider picture than this keeps no more plants (a 4K picture shows them no better)
LEAST_POINTS = 3.0               # a crown narrower than this in the picture: fewer, wider ones
VIEW_POINTS = 8.0                # the same in the 3D view (chosen from pictures: 14 looks scaly, 4 costs a third more)
AWAY = 6.0                       # what the camera does not see (shadows, reflections) thins out as if so many times as far
LEAVE = 0.12                     # a plant shrinks over this share of the way before it leaves
NEAR_POINTS = 40.0               # the 3D view: a plant taller than this shows its view shape, a smaller one its crown
OWN = 0.15                       # each plant changes shape at a distance of its own: so much earlier or later
LEVELS = 5                       # 4 ** 5 plants for one at the most
BIG_PLANTS = 60_000              # from so many plants on a site is a big one
BIG_SIDE = 500.0                 # m: … and so wide
SQUARES_MAX = 400
MOVED = 0.10                     # the eye moved so much of a square's distance: the square is worked out again


def is_big(plants: int, side: float) -> bool:
    """Does this site need it? Below it everything is drawn as ever."""
    return plants >= BIG_PLANTS and side >= BIG_SIDE


# ---------------------------------------------------------------------------------------------- few stand for many


def rank(x, y, cell: float, seed: int = 0):
    """0 … 1 per plant: the smaller, the farther away it still stands."""
    i = np.floor(np.asarray(x, float) / cell).astype(np.int64)
    j = np.floor(np.asarray(y, float) / cell).astype(np.int64)
    out, part = np.zeros(i.shape), 1.0
    for lv in range(1, LEVELS + 1):
        a, b = i >> (lv - 1), j >> (lv - 1)
        child = ((a & 1) + 2 * (b & 1)).astype(np.uint64)
        h = S.cell_hash(a >> 1, b >> 1, seed, 40 + lv)
        first, turn = h & np.uint64(3), (h >> np.uint64(2)) % np.uint64(3)
        k = child ^ first                                       # which of the four comes first …
        k = np.where(k == 0, 0, (k + turn) % np.uint64(3) + np.uint64(1))       # … and the order of the other three
        part *= 0.25
        out += k.astype(float) * part
    return out + S._u(S.cell_hash(i, j, seed, 40), 1) * part


def distances(width, ranks) -> tuple:
    """(begin, gone) in m of plants with crowns ``width`` m wide."""
    begin = np.maximum(np.asarray(width, float), 1e-3) * FOCAL / LEAST_POINTS
    return begin, begin / np.sqrt(np.maximum(ranks, 1e-9))


def shown(dist, begin, gone):
    """(drawn?, times as wide, times as large) of plants ``dist`` m away in the picture meant above."""
    dist = np.asarray(dist, float)
    left = np.clip((gone - dist) / (gone * LEAVE), 0.0, 1.0)
    return dist < gone, np.maximum(dist / begin, 1.0), np.where(dist > begin, left, 1.0)


# ---------------------------------------------------------------------------------------------- the squares


@dataclass(frozen=True)
class Grid:
    """The squares of a terrain: ``per`` x ``per`` of its tiles each, as many as ``SQUARES_MAX`` allows."""
    per: int
    size: float                  # m

    @staticmethod
    def of(t) -> "Grid":
        x0, y0, x1, y1 = t.tiles
        per = 1
        while ((x1 - x0) // per + 2) * ((y1 - y0) // per + 2) > SQUARES_MAX + 4 * 20 and per < 64:
            per *= 2
        return Grid(per, per * S.T.TILE * t.step)

    def of_tile(self, tile) -> tuple:
        return tile[0] // self.per, tile[1] // self.per


class Columns:
    """A layer's plants as ``Scatter.layer_points`` gives them, each column put together only when it is asked for:
    millions of plants are never in memory a second time."""

    def __init__(self, per: dict):
        self.tiles = [per[k] for k in sorted(per)]

    def __getitem__(self, key):
        return np.concatenate([p[key] for p in self.tiles]) if self.tiles else np.zeros(0)


KEYS = ("x", "y", "z", "yaw", "scale", "wide", "nx", "ny", "nz")


def join(parts) -> dict:
    """The plants of one square, every layer's: ``parts`` = [(points, the layer's first shape, crown radius per shape,
    height per m of the shape, the layer kind's cell, seed)]. Gives ``KEYS`` + var, high (m), begin, gone."""
    out = {k: [] for k in (*KEYS, "var", "high", "begin", "gone")}
    for p, first, radius, height, cell, seed in parts:
        if not len(p["x"]):
            continue
        for k in KEYS:
            out[k].append(p[k])
        out["var"].append(p["var"] + first)
        out["high"].append(p["tall"] * height)
        b, g = distances(2.0 * radius[p["var"]] * np.abs(p["wide"] * p["scale"]), rank(p["x"], p["y"], cell, seed))
        out["begin"].append(b)
        out["gone"].append(g)
    if not out["x"]:
        return {k: np.zeros(0) for k in out}
    return {k: np.concatenate(v) for k, v in out.items()}


def covers(b: MeshBuf, axes) -> float:
    """The area (m2) a shape covers seen along the third axis (its outline on a grid of 48 x 48)."""
    V, loops, sizes, *_ = b.arrays()
    P = V[:, axes]
    lo, hi = P.min(0), P.max(0)
    at = np.concatenate([[0], np.cumsum(sizes)[:-1]])
    tri = [np.stack([loops[at[f]], loops[at[f] + k], loops[at[f] + k + 1]], 1)
           for k in range(1, int(sizes.max()) - 1) for f in (np.nonzero(sizes > k + 1)[0],)]
    A, B, C_ = (P[np.concatenate(tri)[:, k]] for k in range(3))
    u, w = B - A, C_ - A
    det = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]
    ok = np.abs(det) > 1e-12
    A, u, w, det = A[ok], u[ok], w[ok], det[ok]
    n = 48
    g = np.stack(np.meshgrid(*(lo[k] + (np.arange(n) + 0.5) / n * (hi[k] - lo[k]) for k in (0, 1))), -1).reshape(-1, 1, 2)
    q = g - A
    s = (q[..., 0] * w[:, 1] - q[..., 1] * w[:, 0]) / det
    t = (u[:, 0] * q[..., 1] - u[:, 1] * q[..., 0]) / det
    return float(((s >= 0) & (t >= 0) & (s + t <= 1)).any(1).mean() * np.prod(hi - lo))


def crown(view: MeshBuf) -> tuple:
    """(MeshBuf, radius m) – a plant in eight triangles: the outline of its view shape's leaves, its widest ring where
    theirs is, down to the foot where a trunk stands; as wide as makes it cover what the view shape covers, seen from
    the side and from above."""
    V, loops, sizes, names, idx, _u = view.arrays()
    leafy = [k for k, n in enumerate(names) if not n.startswith(("bark", "culm"))] or list(range(len(names)))
    face = np.isin(np.asarray(idx), leafy)
    L = V[np.unique(np.asarray(loops)[np.repeat(face, sizes)])]
    area = np.bincount(np.asarray(idx), weights=np.asarray(sizes, float), minlength=len(names))
    mat = names[max(leafy, key=lambda k: area[k])]
    mid, half = (L.max(0) + L.min(0)) / 2, np.maximum((L.max(0) - L.min(0)) / 2, 1e-3)
    r = np.hypot((L[:, 0] - mid[0]) / half[0], (L[:, 1] - mid[1]) / half[1])
    top, low = float(L[:, 2].max()), float(L[:, 2].min())
    ring = float(np.clip(L[r > 0.8 * r.max(), 2].mean(), low + 0.02 * (top - low), top - 0.1 * (top - low)))
    foot = low - min(0.35 * max(low - max(float(V[:, 2].min()), 0.0), 0.0), 0.3 * (top - low))
    a = np.arange(4) * (np.pi / 2)
    i, n = np.arange(4), (np.arange(4) + 1) % 4

    def made(k, foot=foot):
        P = np.concatenate([np.column_stack([mid[0] + np.cos(a) * half[0] * k, mid[1] + np.sin(a) * half[1] * k,
                                             np.full(4, ring)]), [(mid[0], mid[1], top), (mid[0], mid[1], foot)]])
        b = MeshBuf()
        b.add(P, np.concatenate([np.column_stack([i, n, np.full(4, 4)]), np.column_stack([n, i, np.full(4, 5)])]), mat)
        return b
    whole = made(1.0)
    k = np.prod([covers(view, ax) / covers(whole, ax) for ax in ((0, 2), (1, 2), (0, 1))]) ** 0.25  # (side, side, top: k, k, k2)
    k = float(np.clip(k, 0.3, 1.6))
    above = covers(made(k), (0, 1)) / covers(view, (0, 1))
    if above < 0.55:                       # a palm's flat, open crown (task 0818c): wider, and as much shallower
        wide = min(k * np.sqrt(0.70 / above), 1.6)
        foot, k = min(top - (top - foot) * k / wide, ring - 0.02 * (top - low)), float(wide)
    return made(k, foot), float(k * np.sqrt(half[0] * half[1]))


# ---------------------------------------------------------------------------------------------- which squares again


def due(box, eye, focal, was_eye, was_focal, near_to, thin_from):
    """How wrong each square is drawn for this eye: 0 = right, above ``MOVED`` = work it out again (sort by it).
    ``box``: (n, 6) least and largest corner; ``was_…``: the eye and lens it is drawn for (focal 0 = never);
    ``near_to`` / ``thin_from``: m at a focal length of 1 point – no plant of it changes shape / thins out between."""
    box = np.asarray(box, float).reshape(-1, 6)
    eye, was_eye = np.asarray(eye, float), np.asarray(was_eye, float).reshape(-1, 3)
    was_focal = np.asarray(was_focal, float)
    lo, hi = box[:, :3], box[:, 3:]

    def span(e):
        near = np.linalg.norm(np.maximum(np.maximum(lo - e, e - hi), 0.0), axis=1)
        far = np.linalg.norm(np.maximum(np.abs(lo - e), np.abs(hi - e)), axis=1)
        return near, far
    n1, f1 = span(eye)
    n0, f0 = span(was_eye)
    moved = np.linalg.norm(was_eye - eye, axis=1) / np.maximum(n1, 30.0)
    zoom = np.abs(np.log(np.maximum(was_focal, 1e-6) / focal))
    out = moved + zoom
    same = np.ones(len(box), bool)                              # every plant a crown of its own size, then and now
    for n, f, foc in ((n0, f0, was_focal), (n1, f1, focal)):
        same &= (n > near_to * foc) & (f < thin_from * foc)
    out = np.where(same, 0.0, out)
    return np.where(was_focal <= 0, 1e9 / (1.0 + n1), out)
