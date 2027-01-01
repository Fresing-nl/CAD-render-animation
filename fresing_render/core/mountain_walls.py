"""What a grid of heights cannot do (task 1035a): walls with ledges, cracks and overhangs, the ground close to the eye,
crevasses, boulders and stones. **No Blender.** Hand-over note: ``tasks/1035/a-API.md``.

``skin(shape, square, …)`` gives the rock that stands on the steep ground as one mesh: the square's own triangles there, cut
finer until every edge is as short as ``Fine`` asks at that distance from the camera, then pushed out by
``Shape.rock``. Its rim goes back into the ground, so nothing is open; an edge is cut by its own length only, so there is
no slit between a fine and a coarse part. Because the rock is asked at the place in the world, no two walls are alike and
the same wall comes out the same at every fineness.

``stones(shape, square, …)`` gives where boulders and scree stones lie, how they are turned and how large they are; ``boulder``
one of their shapes: a block with broken faces, never a ball.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import mountain_shape as MS

MOST = 6_000_000                # triangles of one skin: more is refused
TILE = 128.0                    # m: a wall's pieces are named and changed by tiles of this size
SHAPES = 24                     # different boulders (each turned and stretched its own way)


@dataclass
class Fine:
    """How short an edge must be (m) at a point: ``base`` anywhere, near one of ``eyes`` (x, y, z) shorter – ``per_m`` of the
    distance, never below ``least``. ``views``: [(eye, direction, half angle in degrees)]: outside them ``behind`` x longer."""
    base: float = 3.0
    eyes: tuple = ()
    per_m: float = 0.004
    least: float = 0.06
    views: tuple = ()
    behind: float = 5.0

    def __call__(self, p):
        out = np.full(len(p), float(self.base))
        for e in self.eyes:
            d = np.sqrt(((p - np.asarray(e, float)) ** 2).sum(1))
            out = np.minimum(out, np.maximum(d * self.per_m, self.least))
        if self.views:
            seen = np.zeros(len(p), bool)
            for e, way, half in self.views:
                v = p - np.asarray(e, float)
                w = np.asarray(way, float) / np.linalg.norm(way)
                d = np.sqrt((v * v).sum(1))
                seen |= (v @ w > math.cos(math.radians(min(half, 89.0))) * d) | (d < 12.0)
            out = np.where(seen, out, out * self.behind)
        return out


@dataclass
class Mesh:
    """``v`` points, ``f`` triangles, ``a`` {name: one value or colour per point}."""
    v: np.ndarray
    f: np.ndarray
    a: dict = field(default_factory=dict)
    under: np.ndarray | None = None        # on the square's grid: m the ground goes down below it, so that it never shows through

    @property
    def triangles(self) -> int:
        return len(self.f)


# --------------------------------------------------------------------------------------------------------- cut finer

def _once(p, f, too_long):
    """One round: every side of ``f`` for which ``too_long(a, b)`` is cut in its middle. (points, triangles left as they were,
    new triangles). A side is judged by itself, so both its triangles cut it or neither."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    a, b = e.min(1).astype(np.int64), e.max(1).astype(np.int64)
    key, back = np.unique(a * len(p) + b, return_inverse=True)
    a, b = key // len(p), key % len(p)
    cut = too_long(a, b)
    if not cut.any():
        return p, f, f[:0]
    no = np.full(len(key), -1, np.int64)
    no[cut] = len(p) + np.arange(int(cut.sum()))
    p = np.concatenate([p, 0.5 * (p[a[cut]] + p[b[cut]])])
    m = no[back].reshape(3, -1).T                                     # the new point on each side of each triangle
    n = (m >= 0).sum(1)
    out = []
    w = n == 3
    if w.any():
        (a, b, c), (x, y, z) = f[w].T, m[w].T
        out += [np.stack(t, 1) for t in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))]
    for k in range(3):
        r = [k, (k + 1) % 3, (k + 2) % 3]
        w = (n == 1) & (m[:, k] >= 0)
        if w.any():
            (a, b, c), x = f[w][:, r].T, m[w, k]
            out += [np.stack((a, x, c), 1), np.stack((x, b, c), 1)]
        w = (n == 2) & (m[:, (k + 2) % 3] < 0)                        # sides k and k + 1 are cut
        if w.any():
            (a, b, c), x, y = f[w][:, r].T, m[w, k], m[w, (k + 1) % 3]
            out += [np.stack((x, b, y), 1), np.stack((a, x, y), 1), np.stack((a, y, c), 1)]
    return p, f[n == 0], np.concatenate(out)


def _cut(p, f, how_long, rounds=14, most=MOST):
    """Triangles ``f`` over points ``p`` cut until no edge is longer than ``how_long`` says at its middle."""
    done, many = [], 0
    for _ in range(rounds):
        p, keep, f = _once(p, f, lambda a, b: np.sqrt(((p[a] - p[b]) ** 2).sum(1)) > how_long(0.5 * (p[a] + p[b])))
        done.append(keep)                                            # (their sides are not cut again: a length stays)
        many += len(keep)
        if not len(f):
            break
        if len(f) + many > most:
            raise MS.MountainError(f"This would be more than {most / 1e6:.0f} million triangles: choose a coarser level or a smaller part")
    return p, np.concatenate([*done, f])


def _off_the_edge(shape, cells: int = 5):
    """No piece reaches the square's edge: the ground is lowered under a piece, the land outside is not, and between them the
    eye would look through a slit."""
    on = np.zeros(shape, bool)
    on[cells:-cells, cells:-cells] = True
    return on


def _grid_of(square) -> MS.Measured:
    return MS.Measured(square.h, square.rect[0], square.rect[1], square.step)


def skin(shape, square, fine: Fine | None = None, near: float = 0.0, part=None, steep: float = 0.06, bare: bool = False, edits=None,
         most: int = MOST) -> Mesh | None:
    """The rock on the square's steep ground, and all ground within ``near`` m of ``fine``'s eyes; None: there is none.
    ``bare``: also on bare rock that is not a wall (for a picture; more triangles).
    ``part`` (x0, y0, x1, y1): only there. ``under`` tells how far the terrain must go down below it."""
    fine = fine or Fine()
    ny, nx = square.h.shape
    x, y = square.xy
    want = square.wall > steep
    if bare:
        want |= square.cover["rock"] > 0.35
    if part is not None:
        want &= (x[None] >= part[0]) & (x[None] <= part[2]) & (y[:, None] >= part[1]) & (y[:, None] <= part[3])
    if near > 0:
        for e in fine.eyes:
            want |= (x[None] - e[0]) ** 2 + (y[:, None] - e[1]) ** 2 + (square.h - e[2]) ** 2 < near ** 2
    if shape.sea is not None:
        want &= square.h > shape.sea - 6.0
    want = want & _off_the_edge(want.shape)
    if not want.any():
        return None
    much = _wall_edits(edits, x, y)
    if much is not None:
        want &= much > 0.02
        if not want.any():
            return None
    grown = MS._blur(want.astype(float), 1) > 1e-6
    inner = MS._blur(want.astype(float), 1)
    cell = grown[:-1, :-1] & grown[1:, :-1] & grown[:-1, 1:] & grown[1:, 1:]
    if not cell.any():
        return None
    j, i = np.nonzero(cell)
    a, b, c, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i
    f = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    used, f = np.unique(f, return_inverse=True)
    f = f.reshape(-1, 3)
    p = np.column_stack([x[used % nx], y[used // nx], square.h.ravel()[used]])
    p, f = _cut(p, f, fine, most=most)
    # ---- the ground's own way out, soft: from slopes over some metres
    n = max(int(round(3.0 / square.step)), 1)
    s = MS._blur(square.h, n)
    gy, gx = np.gradient(s, square.step)
    g = _grid_of(square)
    noise = MS.noise

    def stand(p):
        """What stands at points of the bare ground: (places, cover, white, tone)."""
        def soft(q):
            return MS._parts(lambda u, v: g.grid(q, u, v, "line"), len(p), p[:, 0], p[:, 1])
        p = p.copy()
        N = np.column_stack([-soft(gx), -soft(gy), np.ones(len(p))])
        N /= np.sqrt((N * N).sum(1))[:, None]
        rim = MS.smooth(0.12, 0.75, soft(inner))
        round_ = MS._parts(lambda u, v: g.grid(square.h, u, v), len(p), p[:, 0], p[:, 1])
        p[:, 2] = p[:, 2] * (1 - rim) + round_ * rim                  # between the grid's points the ground is round, not flat
        size = fine(p)
        share = _moraine({k: np.clip(soft(square.cover[k]), 0, 1) for k in MS.LAYERS})
        out, crack, bed = shape.rock(p, size)
        wall = np.clip(MS.smooth(0.0, 0.5, soft(square.wall)) + 0.6 * share["rock"], 0.0, 1.0)
        fineness = np.clip(0.9 / np.maximum(size, 0.05), 0.0, 1.0)    # small things only where there are points to show them
        lumps = stones_relief(p, shape.k.stone, shape.seed) * share["scree"] * fineness
        turf = (0.09 * noise(p[:, 0], p[:, 1], 0.9, shape.seed + 201, 2) + 0.05) * (share["turf"] + share["soil"]) * fineness
        snow = 0.25 * (share["snow"] + share["ice"]) + 0.06 * noise(p[:, 0], p[:, 1], 5.0, shape.seed + 202, 2) * share["snow"]
        dry = 1.0 - share["snow"] - share["ice"]
        push = (out - 0.5 * shape.k.stick) * wall * np.clip(share["rock"] + 0.55 * wall, 0, 1) * np.clip(dry + 0.35, 0, 1)
        push = push + np.maximum(lumps, 0) + np.maximum(turf, 0) + snow
        if much is not None:
            push = push * soft(much)
        push = push * rim - 0.30 * (1.0 - rim) + 0.05
        way = N * np.array([1.0, 1.0, 0.55]) * wall[:, None] + N * (1 - wall[:, None])
        way /= np.sqrt((way * way).sum(1))[:, None]
        tone = tones(shape, p, bed, crack * wall, out / max(shape.k.stick, 0.1))
        tone[:, :3] += (fallen(shape, p, soft(gx), soft(gy)) - tone[:, :3]) * share["scree"][:, None]
        return (p + way * push[:, None], np.column_stack([share[k] for k in ("rock", "scree", "turf", "soil")]).astype(np.float32),
                np.column_stack([share["snow"], share["ice"], np.maximum(np.clip(soft(square.wet), 0, 1), _tide(shape, p)), crack * wall]).astype(np.float32), tone)
    got = stand(p)
    for _ in range(2):                                                # the side of a block is long though its foot is short: cut there too
        v = got[0]
        was = len(p)
        p, keep, new = _once(p, f, lambda a, b: np.sqrt(((v[a] - v[b]) ** 2).sum(1)) > 1.7 * fine(0.5 * (v[a] + v[b])))
        if not len(new) or len(keep) + len(new) > 1.5 * most:
            p = p[:was]
            break
        f = np.concatenate([keep, new])
        got = tuple(np.concatenate(q) for q in zip(got, stand(p[was:])))
    got = (_even(got[0], f, fine), *got[1:])
    under = np.where(MS._blur((inner > 0.75).astype(float), 1) > 0.999, 1.2 + 0.75 * shape.k.stick, 0.0)
    return Mesh(got[0].astype(np.float32), f.astype(np.int32), dict(zip(("cover", "white", "tone"), got[1:])), under)


def wall_id(x: float, y: float) -> str:
    """The lasting name of the wall at a place."""
    return f"wall/{math.floor(x / TILE)}/{math.floor(y / TILE)}"


def walls(square, steep: float = 0.5) -> list:
    """[{id, middle (x, y, z), area m2}] of the walls of a square, one per tile."""
    x, y = square.xy
    j, i = np.nonzero(square.wall > steep)
    if not len(j):
        return []
    key, back = np.unique(np.stack([np.floor(x[i] / TILE), np.floor(y[j] / TILE)], 1).astype(int), axis=0, return_inverse=True)
    n = np.bincount(back.ravel()).astype(float)
    mid = [np.bincount(back.ravel(), v) / n for v in (x[i], y[j], square.h[j, i])]
    face = np.bincount(back.ravel(), 1.0 / np.cos(np.radians(np.minimum(square.slope[j, i], 85.0)))) * square.step ** 2
    return [{"id": f"wall/{a}/{b}", "middle": tuple(float(v[q]) for v in mid), "area": float(face[q])} for q, (a, b) in enumerate(key.tolist())]


def _wall_edits(edits, x, y):
    """How far the walls stand out on the grid x, y as a share (1 = as made), or None: nothing changed. Soft from tile to tile."""
    got = {}
    for key, e in (edits or {}).items():
        part = str(key).split("/")
        if part[0] != "wall" or len(part) != 3 or not isinstance(e, dict):
            continue
        try:
            i, j, v = int(part[1]), int(part[2]), 0.0 if e.get("delete") else float(e.get("size", 1.0))
        except (TypeError, ValueError):
            raise MS.MountainError(f"The change of '{key}' cannot be read") from None
        if not 0.0 <= v <= 2.0:
            raise MS.MountainError(f"'{key}': a wall stands out 0 to 2 times as far as made")
        got[i, j] = v
    if not got:
        return None
    i, j = np.floor(x / TILE).astype(int), np.floor(y / TILE).astype(int)
    out = np.ones((len(y), len(x)))
    for (a, b), v in got.items():
        out[np.ix_(j == b, i == a)] = v
    n = max(int(round(4.0 / max(x[1] - x[0], 0.1))), 1)
    return np.where(out <= 0.0, 0.0, MS._blur(out, n))


def _even(v, f, fine, rounds: int = 2):
    """Block edges without teeth: an edge runs across the mesh, so its points jump to and fro between two faces. Points whose
    sides are drawn out long go to the middle of their neighbours; flat faces stay as they are."""
    a = np.concatenate([f[:, 0], f[:, 1], f[:, 2]])
    b = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
    n = len(v)
    d = np.sqrt(((v[a] - v[b]) ** 2).sum(1))
    long_ = np.zeros(n)
    np.maximum.at(long_, a, d)
    np.maximum.at(long_, b, d)
    w = MS.smooth(1.3, 2.4, long_ / fine(v))
    # (a point on the piece's own rim stays: it lies in the ground)
    key = np.minimum(a, b).astype(np.int64) * n + np.maximum(a, b)
    one, at, count = np.unique(key, return_index=True, return_counts=True)
    rim = at[count == 1]
    w[a[rim]] = w[b[rim]] = 0.0
    use = (w[a] > 0) | (w[b] > 0)
    a, b = a[use], b[use]
    many = np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)
    v = np.asarray(v, float).copy()
    for _ in range(rounds):
        for c in range(3):
            mid = (np.bincount(a, v[b, c], n) + np.bincount(b, v[a, c], n)) / many
            v[:, c] += w * 0.75 * (mid - v[:, c])
    return v


def stones_relief(p, size, seed):
    """m that loose stones stand up at points: larger ones between smaller ones (the largest are ``stones`` of their own)."""
    out = np.zeros(len(p))
    for n, s in enumerate((0.45 * size[1], math.sqrt(size[0] * size[1]) * 0.6, size[0])):
        u, v = p[:, 0] / s, p[:, 1] / s
        i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
        best = np.zeros(len(p))
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                a, b = i + di, j + dj
                r = MS._hash(a, b, 1, seed + 210 + n)
                ox = u - a - 0.5 - 0.6 * (MS._hash(a, b, 2, seed + 210 + n) - 0.5)
                oy = v - b - 0.5 - 0.6 * (MS._hash(a, b, 3, seed + 210 + n) - 0.5)
                t = 6.28 * MS._hash(a, b, 4, seed + 210 + n)
                q = np.maximum(np.abs(ox * np.cos(t) + oy * np.sin(t)), np.abs(oy * np.cos(t) - ox * np.sin(t)) * 1.35)
                up = np.clip((0.30 + 0.22 * r - q) * 3.2, 0.0, 0.42) * (r > (0.72 if n == 0 else 0.25)) * (1.0 + 0.6 * ox)
                best = np.maximum(best, up)
        out = np.maximum(out, best * s)
    return out


def _spots(x, y, z, size, seed, more):
    """Patches in space: on ground of any steepness as high as they are wide (a pattern in x and y alone runs down a wall as stripes)."""
    return (MS.noise(x, y, size, seed, more) + MS.noise(x + 0.3 * y, z, size, seed + 1, more) + MS.noise(y - 0.3 * x, z, size, seed + 2, more)) / 1.5


def fallen(shape, p, gx, gy) -> np.ndarray:
    """The colour of scree at points: every slide left a streak down the slope, lighter or darker, finer or coarser."""
    q = np.sqrt(gx * gx + gy * gy) + 1e-6
    x, y = p[:, 0], p[:, 1]
    a, _ = MS._parts(lambda *v: MS._stripes(*v, 15.0, shape.seed + 230), len(p), x, y, -gy / q, gx / q)
    b, _ = MS._parts(lambda *v: MS._stripes(*v, 5.5, shape.seed + 231), len(p), x, y, -gy / q, gx / q)
    v = 0.92 + 0.26 * a * MS.smooth(-0.6, 0.6, MS.noise(x, y, 60.0, shape.seed + 232, 2)) + 0.17 * b + 0.22 * MS.noise(x, y, 85.0, shape.seed + 233, 3)
    c = np.asarray(shape.k.scree_col) * np.clip(v, 0.35, 1.7)[:, None]
    stain, share = shape.k.stain
    if share > 0:                                                     # … some of them from the rusty rock
        d, _ = MS._parts(lambda *v: MS._stripes(*v, 41.0, shape.seed + 237), len(p), x, y, -gy / q, gx / q)
        s = (0.7 * MS.smooth(0.75 - 2.0 * share, 1.25 - 2.0 * share, d + 0.35 * b + 0.5 * MS.noise(x, y, 160.0, shape.seed + 238, 2)))[:, None]
        c = c * (1 - s) + np.asarray(stain) * s
    return c


def _tide(shape, p):
    """0 … 1: the dark band the water keeps wet on a shore."""
    if shape.sea is None:
        return np.zeros(len(p))
    return MS.smooth(1.9, 0.9, p[:, 2] - shape.sea + 0.5 * MS.noise(p[:, 0], p[:, 1], 6.0, shape.seed + 235, 2))


def tones(shape, p, bed=None, crack=None, face=None) -> np.ndarray:
    """The rock's colour (linear) at points: its layer, its block, fresh and old faces, water streaks down the wall;
    alpha: how far up the height lets grass grow on its ledges."""
    k = shape.k
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    usual, pale, dark = (np.asarray(c) for c in k.rock)
    if bed is None:
        b = np.mod(shape.bed(x, y, z), shape.bed_top[-1])
        bed = np.minimum(np.searchsorted(shape.bed_top, b, side="right"), len(shape.bed_top) - 1)
    n = 0.7 * _spots(x, y, z, 95.0, shape.seed + 220, 2) + 0.8 * _spots(x, y, z, 26.0, shape.seed + 226, 3) + 0.4 * MS.noise(x - z, y + z, 3.1, shape.seed + 222, 2)
    if face is not None:
        n = n + 0.55 * (face - 0.45)
    up = np.clip(n, 0, 1)[:, None]
    dn = np.clip(-n, 0, 1)[:, None]
    c = usual * (1 - up) * (1 - dn * 0.75) + pale * up * (1 - dn * 0.75) + dark * dn * 0.75
    if k.tint:
        c = c * np.asarray(k.tint)[bed]
    if k.streak > 0:                                                  # narrow across the wall, long down it
        s = MS.noise(x + 0.05 * z, y - 0.05 * z, 4.2, shape.seed + 223, 3)
        o = MS.noise(x, y, 60.0, shape.seed + 224) + 0.9 * MS.noise(0.55 * z + x, 0.55 * z - y, 38.0, shape.seed + 225, 2)   # each starts and ends somewhere
        s = (k.streak * MS.smooth(0.16, 0.42, s) * MS.smooth(-0.05, 0.45, o))[:, None] * 0.8
        c = c * (1 - s) + dark * s
    stain, share = k.stain
    if share > 0:                                                     # fresh or rusty faces: patches with a border, longer down the wall
        s = _spots(x, y, 0.6 * z, 21.0, shape.seed + 236, 4)
        s = (MS.smooth(0.42 - 1.0 * share, 0.50 - 1.0 * share, s) * 0.75)[:, None]
        c = c * (1 - s) + np.asarray(stain) * s
    if crack is not None:
        c = c * (1.0 - 0.55 * np.clip(crack, 0, 1))[:, None]
    grow = 1.0 - MS.smooth(shape.tree + 300.0, shape.tree + 800.0, z + shape.above)       # may something green grow on its ledges
    return np.column_stack([np.clip(c, 0.0, 0.92), grow]).astype(np.float32)


# --------------------------------------------------------------------------------------------------------- the stones

def boulder(number: int, points: int = 3) -> tuple:
    """(points, triangles) of boulder ``number``, about 1 m across, middle at 0: a ball cut by planes as rock breaks, its
    edges worn a little. ``points``: 1 (80 triangles) … 5 (20,480)."""
    r = np.random.default_rng((1035, int(number)))
    v, f = _ball(points)
    k = int(r.integers(9, 15))
    n = r.normal(size=(k, 3))
    n /= np.sqrt((n * n).sum(1))[:, None]
    n = np.concatenate([n, [(0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]])       # (no spike where no plane happens to be)
    far = np.concatenate([r.uniform(0.34, 0.60, k), r.uniform(0.28, 0.42, 2), r.uniform(0.45, 0.62, 4)])
    dot = v @ n.T
    with np.errstate(divide="ignore"):
        reach = np.where(dot > 0.05, far / np.maximum(dot, 0.05), 9.0)
    s = 42.0
    d = -np.log(np.exp(-s * np.minimum(reach, 3.0)).sum(1)) / s          # the nearest plane, its edges rounded
    p = v * d[:, None]
    q = p * 1.0
    bump = MS.noise(q[:, 0] + q[:, 2], q[:, 1] - q[:, 2], 0.33, number + 11, 4) * 0.050 + MS.noise(q[:, 0] - q[:, 2], q[:, 1] + 0.7 * q[:, 2], 0.09, number + 12, 2) * 0.012
    p = p * (1.0 + bump / np.maximum(d, 0.1))[:, None] * r.uniform((0.85, 0.75, 0.65), (1.25, 1.1, 0.95))
    return p.astype(np.float32), f


def _ball(level: int):
    t = (1 + math.sqrt(5)) / 2
    v = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float)
    v /= np.sqrt((v * v).sum(1))[:, None]
    f = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4),
                  (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    for _ in range(level):
        v, _keep, f = _once(v, f, lambda a, b: np.ones(len(a), bool))
        v = v / np.sqrt((v * v).sum(1))[:, None]
    return v, f


@dataclass
class Stones:
    """Where stones lie: ``at`` (n x 3), ``turn`` (n x 3, radians round x, y, z), ``size`` m across, ``shape`` 0 … ``SHAPES`` - 1,
    ``tone`` (n x 3) their colour."""
    at: np.ndarray
    turn: np.ndarray
    size: np.ndarray
    shape: np.ndarray
    tone: np.ndarray
    cell: np.ndarray                # (n x 3) which toss gave it: its name

    def __len__(self):
        return len(self.at)

    @property
    def ids(self) -> list:
        """The lasting names: ``boulder/…``, or ``stone/…`` for the scree's own near the eye."""
        return [f"boulder/{i}/{j}" if n == 0 else f"stone/{n}/{i}/{j}" for n, i, j in self.cell.tolist()]

    def some(self, which) -> "Stones":
        return Stones(*(v[which] for v in (self.at, self.turn, self.size, self.shape, self.tone, self.cell)))


def settle(s: Stones, mesh, square) -> Stones:
    """Stones that lie on a drawn piece (``skin``) instead of on the bare ground below it, where that piece is."""
    if mesh is None or not len(s):
        return s
    c = 0.5
    v = np.asarray(mesh.v, float)
    lo = v[:, :2].min(0) - 1.0
    wide = int((v[:, 0].max() - lo[0]) / c) + 3
    code = ((v[:, 1] - lo[1]) / c).astype(np.int64) * wide + ((v[:, 0] - lo[0]) / c).astype(np.int64)
    order = np.argsort(code, kind="stable")
    code, z = code[order], v[order]
    bare = square.at(square.h, s.at[:, 0], s.at[:, 1])
    at = s.at.copy()
    for n in range(len(s)):
        x, y = s.at[n, :2]
        reach = min(max(0.35 * float(s.size[n]), 0.25), 2.0)
        i0, i1 = int((x - reach - lo[0]) // c), int((x + reach - lo[0]) // c)
        if i0 < 0 or i1 >= wide:
            continue
        got = []
        for j in range(int((y - reach - lo[1]) // c), int((y + reach - lo[1]) // c) + 1):
            a, b = np.searchsorted(code, (j * wide + i0, j * wide + i1 + 1))
            q = z[a:b]
            got.append(q[(q[:, 0] - x) ** 2 + (q[:, 1] - y) ** 2 < reach * reach])
        q = np.concatenate(got)
        q = q[np.abs(q[:, 2] - bare[n]) < 6.0]
        if len(q):
            at[n, 2] += np.percentile(q[:, 2], 30) - bare[n]
    return Stones(at, *[getattr(s, f) for f in list(s.__dataclass_fields__)[1:]])


def _stone_edits(s: Stones, edits) -> Stones:
    mine = {str(k): e for k, e in (edits or {}).items() if str(k).split("/")[0] in ("boulder", "stone")}
    if not mine:
        return s
    keep, at = np.ones(len(s), bool), {v: n for n, v in enumerate(s.ids)}
    for key, e in mine.items():
        n = at.get(key)
        if n is None:                               # (it lies outside this piece, or the land there has changed)
            continue
        try:
            if e.get("delete"):
                keep[n] = False
            s.at[n] += np.asarray(e.get("move", (0.0, 0.0, 0.0)), float)
            s.size[n] *= min(max(float(e.get("size", 1.0)), 0.05), 20.0)
            s.turn[n, 2] += float(e.get("turn", 0.0))
        except (TypeError, ValueError, AttributeError):
            raise MS.MountainError(f"The change of '{key}' cannot be read") from None
    return s.some(keep)


def _throw(rect, per_m2, seed, cell):
    """Places by chance, the same for the same ground however large the piece that is asked: one toss per ``cell`` m."""
    x0, y0, x1, y1 = rect
    i, j = np.meshgrid(np.arange(math.floor(x0 / cell), math.ceil(x1 / cell)), np.arange(math.floor(y0 / cell), math.ceil(y1 / cell)))
    i, j = i.ravel(), j.ravel()
    x, y = (i + MS._hash(i, j, 1, seed)) * cell, (j + MS._hash(i, j, 2, seed)) * cell
    w = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
    i, j, x, y = i[w], j[w], x[w], y[w]
    return x, y, MS._hash(i, j, 3, seed), i, j, per_m2 * cell * cell


def _apart(x, y, size):
    """Which stay so that no boulder stands in another: a smaller one goes where a larger one lies (whatever became of that one, so the
    answer depends on the neighbours only)."""
    c = 8.0
    at: dict = {}
    key = list(zip(np.floor(x / c).astype(int).tolist(), np.floor(y / c).astype(int).tolist()))
    for n, q in enumerate(key):
        at.setdefault(q, []).append(n)
    ok = np.ones(len(x), bool)
    for n, (i, j) in enumerate(key):
        for o in [o for a in (i - 1, i, i + 1) for b in (j - 1, j, j + 1) for o in at.get((a, b), ())]:
            if o != n and (size[o], x[o]) > (size[n], x[n]) and math.hypot(x[o] - x[n], y[o] - y[n]) < 0.55 * (size[o] + size[n]):
                ok[n] = False
                break
    return ok


def stones(shape, square, eyes=(), near: float = 45.0, most: int = 200_000, edits=None) -> Stones:
    """Boulders all over the square (large ones at the scree's foot, some below every wall) and, within ``near`` m of
    ``eyes``, the scree's own stones."""
    k, seed = shape.k, shape.seed
    got = []

    def lay(x, y, size, i, j, sink, no):
        z = square.at(square.h, x, y)
        a, b, c, d = (MS._hash(i, j, 10 + q + no, seed) for q in range(4))
        gx = (square.at(square.h, x + 1.0, y) - square.at(square.h, x - 1.0, y)) / 2
        gy = (square.at(square.h, x, y + 1.0) - square.at(square.h, x, y - 1.0)) / 2
        turn = np.column_stack([np.arctan(gy) + 0.9 * (a - 0.5), -np.arctan(gx) + 0.9 * (b - 0.5), 6.2832 * c])
        at = np.column_stack([x, y, z + size * (0.30 - sink)])
        t = tones(shape, at)[:, :3] * (0.8 + 0.45 * d)[:, None]
        got.append((at, turn, size, np.minimum((MS._hash(i, j, 14 + no, seed) * SHAPES).astype(int), SHAPES - 1), t,
                    np.column_stack([np.full(len(i), no // 20), i, j]).astype(np.int64)))
    if k.blocks > 0 and k.scree > 0:
        x, y, r, i, j, one = _throw(square.rect, 1.0, seed + 301, 7.0)
        scree, turf = square.at(square.cover["scree"], x, y), square.at(square.cover["turf"], x, y)
        fall = shape._fm.grid(shape.fall, x, y, "line")
        deg = square.at(square.slope, x, y)
        foot = MS.smooth(0.25, 1.2, fall) * (1.0 - MS.smooth(34.0, 40.0, deg))
        want = k.blocks / 1000.0 * one * (scree + 0.55 * foot * turf)
        if shape.m.ice is not None:
            # Lateral moraine beside the tongue. Use the same clearance,
            # stable stone ids and budget as the other talus.
            margin = shape.ice_in(x, y)
            bank = MS.smooth(-32., -6., margin) * MS.smooth(-1., -6., margin)
            bank *= MS.smooth(.12, 0., square.at(square.cover["ice"], x, y))
            want = np.maximum(want, .68 * bank)
        w = r < want
        q = MS._hash(i[w], j[w], 4, seed + 301)
        size = k.stone[1] * (0.7 + 2.6 * q ** 4)
        w = np.flatnonzero(w)
        ok = _apart(x[w], y[w], size)
        if square.off is not None:
            for a in range(9):
                t, rad = 6.2832 * a / 8, (0.6 * size + 0.5) * (a < 8)
                ok &= square.at(square.off, x[w] + rad * math.cos(t), y[w] + rad * math.sin(t)) < 0.05
        w, size = w[ok], size[ok]
        lay(x[w], y[w], size, i[w], j[w], 0.20 + 0.26 * turf[w] + 0.14 * MS._hash(i[w], j[w], 5, seed + 301), 0)       # (grass has grown up round it)
    if k.field > 0:                                                             # block fields: stone against stone
        cell = 1.35 * k.stone[1]
        x, y, r, i, j, _one = _throw(square.rect, 1.0, seed + 305, cell)
        w = np.flatnonzero(r < 1.7 * (shape.field(x, y, square.at(square.slope, x, y)) - 0.5) * (1.0 - square.at(square.cover["ice"], x, y)))
        if square.off is not None:
            w = w[square.at(square.off, x[w], y[w]) < 0.02]
        lay(x[w], y[w], k.stone[1] * (0.55 + 0.75 * MS._hash(i[w], j[w], 4, seed + 305)), i[w], j[w], 0.16, 100)
    if shape.sea is not None:                                                   # the shore: what fell off the wall into the water
        x, y, r, i, j, _one = _throw(square.rect, 1.0, seed + 306, 1.5 * k.stone[1])
        up = square.at(square.h, x, y) - shape.sea
        w = np.flatnonzero((up > -1.6) & (up < 2.2) & (r < 0.55 + 0.5 * MS.noise(x, y, 40.0, seed + 307, 2)))
        if square.off is not None:
            w = w[square.at(square.off, x[w], y[w]) < 0.02]
        lay(x[w], y[w], k.stone[1] * (0.6 + 1.2 * MS._hash(i[w], j[w], 4, seed + 306) ** 2), i[w], j[w], 0.2, 200)
    for e in eyes:
        rect = (max(e[0] - near, square.rect[0]), max(e[1] - near, square.rect[1]), min(e[0] + near, square.rect[2]), min(e[1] + near, square.rect[3]))
        if rect[0] >= rect[2] or rect[1] >= rect[3]:
            continue
        for no, (a, b, cell, reach) in enumerate(((0.45, 1.0, 1.1, 1.0), (0.12, 0.42, 0.42, 0.55), (0.03, 0.12, 0.17, 0.28))):
            lo, hi = k.stone[1] * a, k.stone[1] * b
            cell = cell * max(k.stone[1], 0.35)
            x, y, r, i, j, _one = _throw(rect, 1.0, seed + 310 + no, cell)
            d = np.sqrt((x - e[0]) ** 2 + (y - e[1]) ** 2)
            scree = square.at(square.cover["scree"], x, y) + 0.10 * square.at(square.cover["soil"], x, y) + 0.02 * square.at(square.cover["turf"], x, y)
            if square.off is not None:
                scree = scree * (square.at(square.off, x, y) < 0.05)
            w = (d < near * reach) & (r < 0.85 * scree * (1.0 - MS.smooth(0.7, 1.0, d / (near * reach))))
            q = MS._hash(i[w], j[w], 4, seed + 310 + no)
            lay(x[w], y[w], lo + (hi - lo) * q ** 2, i[w], j[w], 0.12, 20 + 20 * no)
    if not got:
        return Stones(np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0), np.zeros(0, int), np.zeros((0, 3)), np.zeros((0, 3), np.int64))
    out = [np.concatenate(v) for v in zip(*got)]
    if len(out[0]) > most:
        w = np.argsort(-out[2], kind="stable")[:most]
        out = [v[np.sort(w)] for v in out]
    return _stone_edits(Stones(*out), edits)


# ------------------------------------------------------------------------------------------------------------ the ice

def _moraine(c: dict) -> dict:
    """The shares as the ground is painted: under the ice's thin edge lies its rubble, no white rim."""
    if not np.any(c["ice"] > 0):
        return c
    ice = MS.smooth(0.80, 1.0, c["ice"])
    return {**c, "ice": ice, "scree": c["scree"] + c["ice"] - ice}


def glacier(shape, square, edge: float = 1.0) -> Mesh | None:
    """The ice as a surface of its own, with crevasses across its flow where it bends over a step and along its sides, dirt
    lines down its length; None: no ice here."""
    ice = square.cover["ice"] * _off_the_edge(square.h.shape)
    if square.off is not None:
        ice *= 1. - square.off
    if ice.max() < 0.5:
        return None
    ny, nx = square.h.shape
    want = ice > 0.02
    # Include the partially covered cells. Their dry corners give the
    # last triangles somewhere to run below the bed, even at a narrow tip.
    cell = want[:-1, :-1] | want[1:, :-1] | want[:-1, 1:] | want[1:, 1:]
    if not cell.any():
        return None
    j, i = np.nonzero(cell)
    a, b, c, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i
    f = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    used, f = np.unique(f, return_inverse=True)
    x, y = square.xy
    p = np.column_stack([x[used % nx], y[used // nx], square.h.ravel()[used]])
    p, f = _cut(p, f.reshape(-1, 3), lambda m: np.full(len(m), edge))
    g = _grid_of(square)
    n = max(int(round(24.0 / square.step)), 1)
    s = MS._blur(square.h, n)
    gy, gx = np.gradient(s, square.step)
    ly, lx = np.gradient(MS._blur(s, 3 * n), square.step)                  # which way the whole of it flows
    yy, _ = np.gradient(gy, square.step)
    _, xx = np.gradient(gx, square.step)
    side = MS._blur(ice, n)

    def at(q):
        return MS._parts(lambda u, v: g.grid(q, u, v, "line"), len(p), p[:, 0], p[:, 1])
    fx, fy = at(gx), at(gy)
    q = np.sqrt(fx * fx + fy * fy) + 1e-6
    fx, fy = at(lx), at(ly)
    fx, fy = fx / (np.hypot(fx, fy) + 1e-6) * q, fy / (np.hypot(fx, fy) + 1e-6) * q
    fx, fy = fx / q, fy / q
    over = MS.smooth(0.0006, 0.004, -at(xx + yy)) + MS.smooth(0.30, 0.55, q)       # it bends over: the ice tears
    rim = np.clip(at(side), 0, 1)
    along = MS.smooth(0.95, 0.55, rim) * 0.7
    X, Y = p[:, 0] + 5 * MS.noise(p[:, 0], p[:, 1], 40.0, shape.seed + 401, 2), p[:, 1] + 5 * MS.noise(p[:, 0], p[:, 1], 40.0, shape.seed + 402, 2)
    t = 0.6 * along + .36 * MS.noise(X, Y, 62., shape.seed+415, 2)                                                      # beside the walls they run up-stream at a slant
    sx, sy = fx * np.cos(t) - fy * np.sin(t), fx * np.sin(t) + fy * np.cos(t)
    c1, s1 = MS._stripes(X, Y, sx, sy, 27.0, shape.seed + 403)
    c2, s2 = MS._stripes(X, Y, sx, sy, 13.0, shape.seed + 404)
    much = np.clip(over + along, 0, 1) * MS.smooth(-0.35, 0.3, MS.noise(p[:, 0], p[:, 1], 75.0, shape.seed + 405, 2))
    much = np.clip(much + 0.8 * MS.smooth(-0.05, 0.4, MS.noise(p[:, 0], p[:, 1], 210.0, shape.seed + 413, 2)), 0, 1)        # fields of them, bare ice between
    ends = MS.smooth(-0.30, 0.05, MS.noise(p[:, 0], p[:, 1], 38.0, shape.seed + 414, 2))                  # each only some tens of metres long
    w1 = MS.smooth(0.90 - 0.12 * much, 0.97, c1) * much * ends
    w2 = MS.smooth(0.86 - 0.10 * much, 0.96, c2) * MS.smooth(0.5, 0.9, much) * MS.smooth(0.1, -0.2, MS.noise(p[:, 0], p[:, 1], 26.0, shape.seed + 415, 2))
    thin = MS.smooth(0.55, 0.95, c2) * MS.smooth(-0.25, 0.2, MS.noise(p[:, 0], p[:, 1], 30.0, shape.seed + 416, 2))      # hair cracks and melted furrows all over
    # Shear fractures break the toe into short, dirty blocks.
    shear = along * MS.smooth(.42, .93, c2) * ends
    deep = np.maximum.reduce((w1, .7*w2, .22*thin, shear))
    inside = MS.smooth(0.1, 0.8, at(ice.astype(float)))
    base = MS._parts(lambda u, v: g.grid(square.h, u, v), len(p), p[:, 0], p[:, 1])
    # the stones the walls drop on it travel with it: grey sides, and dark bands that keep their distance from the margin
    m = MS._parts(shape.ice_in, len(p), p[:, 0], p[:, 1])
    sway = MS.noise(p[:, 0], p[:, 1], 420.0, shape.seed + 407, 2)
    dirt = MS.smooth(75.0, 15.0, m + 26.0 * MS.noise(p[:, 0], p[:, 1], 45.0, shape.seed + 409, 3))
    ridge = np.zeros(len(p))
    for no, (at_, wide) in enumerate(((95.0, 15.0), (190.0, 24.0), (330.0, 11.0), (520.0, 30.0))):
        off = np.abs(m + (12 + 0.10 * at_) * sway - at_ - 0.2 * at_ * float(MS._hash(np.array([no]), np.array([0]), 1, shape.seed + 410)[0]))
        edge_ = off + 0.45 * wide * MS.noise(p[:, 0], p[:, 1], 16.0, shape.seed + 411 + no, 3)
        there = MS.smooth(-0.55, 0.0, MS.noise(p[:, 0], p[:, 1], 900.0, shape.seed + 420 + no) + 0.2)
        dirt = np.maximum(dirt, 0.95 * MS.smooth(wide, 0.35 * wide, edge_) * there)
        ridge = np.maximum(ridge, MS.smooth(1.3 * wide, 0.0, off) * there)
    dirt = np.clip(dirt, 0, 1) * (1 - 0.8 * deep)
    lump = 1.2 * MS.noise(p[:, 0], p[:, 1], 34.0, shape.seed + 406, 3) + 0.55 * np.abs(MS.noise(p[:, 0], p[:, 1], 9.0, shape.seed + 412, 3)) * (edge < 3.0)
    lump += 2.4 * along * MS.facets(X, Y, 9., shape.seed+428)
    v = np.column_stack([p[:, 0], p[:, 1], base + inside * (0.5 + lump + 4.5 * ridge - 5.5 * deep) - 2.0 * (1 - inside)])
    snow = np.clip(at(square.cover["snow"]) + MS.smooth(0.0, 0.5, 0.35 * MS.noise(p[:, 0], p[:, 1], 90.0, shape.seed + 408, 3)
                   + (p[:, 2] + shape.above - _ice_line(shape)) / 350.0), 0, 1)
    # Sliding rubble and open fractures interrupt even the high snow.
    debris = dirt * MS.smooth(-.52, .35, MS.noise(X, Y, 18., shape.seed+429, 2))
    snow *= 1. - MS.smooth(.10, .78, np.maximum(debris, deep))
    # Taper the bed below the fractured sides too. Leave the outside
    # ring untouched so that the lip still runs into solid ground.
    under = 7.0 * MS.smooth(.55, .97, MS._blur(ice, 2)) * MS.smooth(.2, .8, ice)
    a = {"cover": np.zeros((len(p), 4), np.float32), "white": np.column_stack([snow * (1 - deep), np.ones(len(p)), dirt, deep]).astype(np.float32),
         "tone": tones(shape, p)}
    return Mesh(v.astype(np.float32), f.astype(np.int32), a, under)


def _ice_line(shape):
    from . import mountain_kinds as MK
    return MK.ice_line(shape.k, shape.lat)


def ground(shape, square, under=None) -> Mesh:
    """The square itself as a mesh with the same values per point as ``skin`` (for who draws it without the app's terrain)."""
    ny, nx = square.h.shape
    X, Y = np.meshgrid(*square.xy)
    z = square.h - (0.0 if under is None else under)
    j, i = np.mgrid[:ny - 1, :nx - 1]
    a = (j * nx + i).ravel()
    f = np.concatenate([np.stack([a, a + 1, a + nx + 1], 1), np.stack([a, a + nx + 1, a + nx], 1)])
    p = np.column_stack([X.ravel(), Y.ravel(), square.h.ravel()])
    c = _moraine(square.cover)
    tone = MS._parts(lambda q: tones(shape, q), len(p), p)
    gy, gx = np.gradient(MS._blur(square.h, max(int(round(3.0 / square.step)), 1)), square.step)
    w = np.flatnonzero(c["scree"].ravel() > 0.01)
    if len(w):
        tone[w, :3] += (fallen(shape, p[w], gx.ravel()[w], gy.ravel()[w]) - tone[w, :3]) * c["scree"].ravel()[w][:, None]
    at = {"cover": np.column_stack([c[k].ravel() for k in ("rock", "scree", "turf", "soil")]).astype(np.float32),
          "white": np.column_stack([c["snow"].ravel(), c["ice"].ravel(), np.maximum(square.wet.ravel(), _tide(shape, p)), np.zeros(ny * nx)]).astype(np.float32),
          "tone": tone}
    return Mesh(np.column_stack([X.ravel(), Y.ravel(), z.ravel()]).astype(np.float32), f.astype(np.int32), at)


def far(shape, square, fine: Fine | None = None, cell: float = 64.0) -> Mesh:
    """All measured land around the square, coarser the farther away. **It takes over the square's own points along the edge**
    (they are the same function of the place), so there is no step and no slit. ``fine``: from the camera, else 3 m at the
    edge and a hundredth of the distance from it."""
    x0, y0, x1, y1 = square.rect
    a, b, c, d = shape.m.rect
    st = square.step
    for v in (x1 - x0, y1 - y0):
        if abs(v / cell - round(v / cell)) > 1e-6:
            cell = st * 2 ** max(int(math.log2(max((x1 - x0) / st / 8, 1))), 0)
    if abs((x1 - x0) / cell - round((x1 - x0) / cell)) > 1e-6 or abs((y1 - y0) / cell - round((y1 - y0) / cell)) > 1e-6:
        raise MS.MountainError("The square's sides must be a power of two times its detail for the far land to meet it")
    i0, i1 = -int((x0 - a) / cell + 1e-6), int(round((x1 - x0) / cell)) + int((c - x1) / cell + 1e-6)
    j0, j1 = -int((y0 - b) / cell + 1e-6), int(round((y1 - y0) / cell)) + int((d - y1) / cell + 1e-6)
    nx, ny = i1 - i0 + 1, j1 - j0 + 1
    I, J = np.meshgrid(np.arange(i0, i1), np.arange(j0, j1))
    own = (I >= 0) & (J >= 0) & (I < round((x1 - x0) / cell)) & (J < round((y1 - y0) / cell))
    i, j = (I - i0)[~own], (J - j0)[~own]
    q = j * nx + i
    f = np.concatenate([np.stack([q, q + 1, q + nx + 1], 1), np.stack([q, q + nx + 1, q + nx], 1)])
    X, Y = np.meshgrid(x0 + np.arange(i0, i1 + 1) * cell, y0 + np.arange(j0, j1 + 1) * cell)
    p = np.column_stack([X.ravel(), Y.ravel(), np.zeros(nx * ny)])
    used, f = np.unique(f, return_inverse=True)
    p, f = p[used], f.reshape(-1, 3)

    def long(q):
        away = np.hypot(np.maximum(np.maximum(x0 - q[:, 0], q[:, 0] - x1), 0), np.maximum(np.maximum(y0 - q[:, 1], q[:, 1] - y1), 0))
        if fine is None:
            return 1.5 * st + 0.010 * away
        g = np.column_stack([q[:, :2], shape.m.grid(shape.m.z, q[:, 0], q[:, 1], "line")])
        return np.minimum(np.maximum(fine(g), 1.5 * st), 1.5 * st + 0.10 * away)
    p, f = _cut(p, f, long)
    away = np.maximum(long(p) / 1.5, st)                                   # what a point stands for: at the edge the square's step
    at = shape.height
    z = at(p[:, 0], p[:, 1], away)
    gx = (at(p[:, 0] + away, p[:, 1], away) - z) / away
    gy = (at(p[:, 0], p[:, 1] + away, away) - z) / away
    p[:, 2] = z
    deg = np.degrees(np.arctan(np.hypot(gx, gy)))
    d = np.hypot(np.maximum(np.maximum(x0 - p[:, 0], p[:, 0] - x1), 0), np.maximum(np.maximum(y0 - p[:, 1], p[:, 1] - y1), 0))
    wall = MS.smooth(shape.k.wall - 6.0, shape.k.wall + 3.0, deg) * MS.smooth(0.0, 40.0, d)      # (nothing at the edge: no step)
    k = _moraine(MS._parts(lambda *u: shape.cover(*u), len(p), p[:, 0], p[:, 1], z, gx, gy))
    n = len(p)
    out, crack, bed = shape.rock(p, away)
    if shape.sea is not None:
        wall = wall * (z > shape.sea - 6.0)
    way = np.column_stack([-gx, -gy, np.full(n, 0.5)])
    way /= np.sqrt((way * way).sum(1))[:, None]
    q = p.copy()
    p += way * ((out - 0.5 * shape.k.stick) * wall * (1.0 - k["ice"]) * (1.0 - k["snow"]))[:, None]
    v = {"cover": np.column_stack([k[q] for q in ("rock", "scree", "turf", "soil")]).astype(np.float32),
         "white": np.column_stack([k["snow"], k["ice"], np.zeros(n), crack * wall]).astype(np.float32),
         "tone": tones(shape, q, bed, crack * wall, 0.45 + (out / max(shape.k.stick, 0.1) - 0.45) * wall), "wood": k["wood"].astype(np.float32), "dwarf": k["dwarf"].astype(np.float32)}
    return Mesh(p, f.astype(np.int32), v)
