"""Parts hidden inside others (task 0341): which placed parts no air from outside the model can reach. Pure NumPy.

The test, in short
------------------
1. The model's box is cut into cubes ("cells", ``CELLS`` along its longest side, at most ``MAX_CELLS`` in all, never
   smaller than ``MIN_CELL``).
2. Every part's surface is sampled (its points, and points across each triangle no further than half a cell apart);
   each cell a sample falls in is *solid*. Nothing else is: a sample is always on a part's surface, so a gap between
   parts is closed only where it is narrower than a cell.
3. The *outside air* is flooded from the border of the grid (two empty cells all round): an empty cell is outside air
   when it touches outside air along x, y or z. The flood runs along whole lines of empty cells at once (``_sweep``)
   and repeats over the three axes until it stops growing.
4. A part is **kept** when any of its samples lies in a cell that is outside air or next to it (six neighbours); it is
   **hidden** only when none does: closed in by other parts on every side, at this grid's size.

What makes it careful (conservative) – every error goes towards keeping a part:

* a missed sample leaves a hole in a wall: air gets in, parts behind it are kept;
* a part touching the inside of a thin wall shares a cell with it, and that cell touches the air outside: kept;
* a part with no triangles (it could not be meshed) is kept;
* the air reaches round corners and into rooms with an opening, so a part visible from a camera *inside* the model
  (in a room with an open door) is kept too – more careful than "seen from outside".

What it cannot know: a gap narrower than a cell (a door shut to 1 cm) counts as closed, so a room behind a closed door
is "hidden inside" – its parts come back with a model update with the switch off. ``cell`` in the result says the
size.

    >>> import numpy as np
    >>> box = _test_box(1.0, 0.02)                       # a closed 1 m box with 20 mm walls
    >>> inner = _test_cube(0.2)                          # a 0.2 m cube inside it
    >>> r = hidden_parts({0: box, 1: inner}, [(0, np.eye(4)), (1, np.eye(4))])
    >>> r.hidden
    [1]
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

import numpy as np

CELLS = 320                   # cells along the model's longest side
MIN_CELL = 0.0005             # m: never finer than half a millimetre (a small model)
MAX_CELLS = 12e6              # cells in all at most (a cube-shaped model gets fewer than ``CELLS`` per side)
PAD = 2                       # empty cells all round: the outside air starts there
MAX_POINTS = 2_000_000       # samples worked out at once


@dataclass
class Result:
    hidden: list = field(default_factory=list)      # indices into ``placements``
    cell: float = 0.0                               # m: the size of one cell
    grid: tuple = ()                                # cells along x, y, z (with the padding)
    samples: int = 0                                # surface samples placed
    rounds: int = 0                                 # flood rounds over the three axes
    seconds: float = 0.0
    times: dict = field(default_factory=dict)


def _mesh_samples(pos: np.ndarray, tri: np.ndarray, step: float) -> np.ndarray:
    """Points on a mesh's surface no further than about ``step`` apart (its own coordinates): its points, and across
    each triangle longer than ``step`` rows along its longest side, each row from that side to the far corner's sides
    (so a long thin triangle – a tube 28 m long – gets length x width points, not length squared). Points in the same
    ``step`` / 2 cube are merged (a bolt far smaller than a cell keeps a few)."""
    pos = np.asarray(pos, dtype=np.float64).reshape(-1, 3)
    tri = np.asarray(tri, dtype=np.int64).reshape(-1, 3)
    if not len(pos):
        return pos
    pts = [_merged(pos, step)]
    if len(tri):
        p0, p1, p2 = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
        lens = np.stack([((p1 - p0) ** 2).sum(1), ((p2 - p1) ** 2).sum(1), ((p0 - p2) ** 2).sum(1)])
        big = np.flatnonzero(np.sqrt(lens.max(axis=0)) > step)
        if len(big):
            which = lens[:, big].argmax(axis=0)          # the longest side: a -> b, c the far corner
            corners = np.stack([p0[big], p1[big], p2[big]])
            n = np.arange(len(big))
            a, b, c = corners[which, n], corners[(which + 1) % 3, n], corners[(which + 2) % 3, n]
            ab = b - a
            L2 = np.maximum((ab ** 2).sum(1), 1e-30)
            f = np.clip(((c - a) * ab).sum(1) / L2, 0.0, 1.0)      # the foot of c on a -> b
            h = np.sqrt(np.maximum(((c - (a + f[:, None] * ab)) ** 2).sum(1), 0.0))
            n1 = np.ceil(np.sqrt(L2) / step).astype(np.int64) + 1
            n2 = np.ceil(h / step).astype(np.int64) + 1
            counts = n1 * n2
            done = 0
            while done < len(big):                       # (a few million points at a time)
                cum = np.cumsum(counts[done:])
                end = done + max(1, int(np.searchsorted(cum, MAX_POINTS)))
                sl = slice(done, end)
                cnt = counts[sl]
                r = np.arange(int(cnt.sum())) - np.repeat(np.cumsum(cnt) - cnt, cnt)
                t = np.repeat(np.arange(done, end), cnt)
                m1, m2 = n1[t], n2[t]
                x = (r // m2) / (m1 - 1)
                w = np.where(m2 > 1, (r % m2) / np.maximum(m2 - 1, 1), 0.0)
                ft = f[t]
                q = a[t] + x[:, None] * ab[t]
                on_ac = x <= ft                          # the row's far end: on a -> c or on b -> c
                ua = np.where(ft > 0, x / np.maximum(ft, 1e-30), 0.0)
                ub = np.where(ft < 1, (1 - x) / np.maximum(1 - ft, 1e-30), 0.0)
                rr = np.where(on_ac[:, None], a[t] + ua[:, None] * (c[t] - a[t]), b[t] + ub[:, None] * (c[t] - b[t]))
                pts.append(_merged(q + w[:, None] * (rr - q), step))
                done = end
    return _merged(np.concatenate(pts), step)


def _merged(pts: np.ndarray, step: float) -> np.ndarray:
    """One point per ``step`` / 2 cube."""
    if len(pts) < 2:
        return pts
    q = np.floor(pts / (step * 0.5)).astype(np.int64)
    q -= q.min(axis=0)
    span = q.max(axis=0) + 1
    key = (q[:, 0] * span[1] + q[:, 1]) * span[2] + q[:, 2]
    _u, first = np.unique(key, return_index=True)
    return pts[np.sort(first)]


class _Lines:
    """The runs of empty cells along one axis, worked out once (they depend only on what is solid)."""

    def __init__(self, empty: np.ndarray, axis: int):
        self.axis = axis
        e = np.ascontiguousarray(np.moveaxis(empty, axis, -1))
        self.shape = e.shape
        n = e.shape[-1]
        self.fe = e.reshape(-1)
        start = ~self.fe
        start[::n] = True                               # every line starts a new run
        self.run = np.cumsum(start, dtype=np.int32)
        self.n_runs = int(self.run[-1]) + 1

    def sweep(self, reach: np.ndarray) -> np.ndarray:
        """Outside air along this axis: a run of empty cells is outside air as a whole when any cell of it is."""
        fr = np.ascontiguousarray(np.moveaxis(reach, self.axis, -1)).reshape(-1)
        hit = np.zeros(self.n_runs, dtype=bool)
        hit[self.run[fr & self.fe]] = True
        out = (self.fe & hit[self.run]).reshape(self.shape)
        return np.ascontiguousarray(np.moveaxis(out, -1, self.axis))


def flood(empty: np.ndarray, max_rounds: int = 200) -> tuple:
    """(outside air, rounds): the empty cells connected to the grid's border."""
    reach = np.zeros_like(empty)
    for sl in ((0, slice(None), slice(None)), (-1, slice(None), slice(None)), (slice(None), 0, slice(None)),
               (slice(None), -1, slice(None)), (slice(None), slice(None), 0), (slice(None), slice(None), -1)):
        reach[sl] = empty[sl]
    lines = [_Lines(empty, axis) for axis in (0, 1, 2)]
    count = int(reach.sum())
    rounds = 0
    still = 0                                           # axes in a row that added nothing
    while rounds < max_rounds:
        rounds += 1
        for ln in lines:
            reach = ln.sweep(reach)
            new = int(reach.sum())
            still = still + 1 if new == count else 0
            count = new
            if still >= 3:
                return reach, rounds
    return reach, rounds


def _near(air: np.ndarray, reach: int = 1) -> np.ndarray:
    """Outside air and the cells up to ``reach`` steps from it (six neighbours a step)."""
    if reach > 1:
        air = _near(air, reach - 1)
    out = air.copy()
    out[1:] |= air[:-1]
    out[:-1] |= air[1:]
    out[:, 1:] |= air[:, :-1]
    out[:, :-1] |= air[:, 1:]
    out[:, :, 1:] |= air[:, :, :-1]
    out[:, :, :-1] |= air[:, :, 1:]
    return out


def hidden_parts(meshes: dict, placements: list, cells: int = CELLS, min_cell: float = MIN_CELL,
                 reach: int = 2, threads: int = 0, max_cells: float = MAX_CELLS) -> Result:
    """The placed parts no outside air reaches.

    ``meshes``: {mesh id: (points (n, 3), triangles (m, 3))} in the part's own coordinates (m); ``placements``: [(mesh
    id, 4 x 4 matrix to the model's coordinates)] – one per placed part. Returns a ``Result`` whose ``hidden`` lists
    indices into ``placements``."""
    t0 = time.perf_counter()
    res = Result()
    if threads <= 0:
        threads = max(1, min(8, (os.cpu_count() or 2) - 1))
    if not placements:
        return res
    by_mesh: dict = {}
    for i, (mid, m) in enumerate(placements):
        by_mesh.setdefault(mid, []).append(i)
    # the model's box from every mesh's box, turned
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    boxes = {}
    for mid in by_mesh:
        pos = meshes.get(mid, (np.zeros((0, 3)), None))[0]
        pos = np.asarray(pos, dtype=np.float64).reshape(-1, 3)
        if not len(pos):
            continue
        boxes[mid] = (pos.min(axis=0), pos.max(axis=0))
    for mid, idx in by_mesh.items():
        if mid not in boxes:
            continue
        b0, b1 = boxes[mid]
        mats = np.array([np.asarray(placements[i][1], dtype=np.float64).reshape(4, 4) for i in idx])
        c = (b0 + b1) / 2.0
        e = (b1 - b0) / 2.0
        centre = np.einsum("nij,j->ni", mats[:, :3, :3], c) + mats[:, :3, 3]
        half = np.einsum("nij,j->ni", np.abs(mats[:, :3, :3]), e)
        lo = np.minimum(lo, (centre - half).min(axis=0))
        hi = np.maximum(hi, (centre + half).max(axis=0))
    if not np.all(np.isfinite(lo)):
        return res
    size = float(np.max(hi - lo))
    vol = float(np.prod(np.maximum(hi - lo, size / max(1, cells))))
    cell = max(size / max(1, cells), (vol / max_cells) ** (1.0 / 3.0), min_cell)   # a cube-shaped model: fewer per side
    dims = tuple(int(np.ceil((hi[k] - lo[k]) / cell)) + 1 + 2 * PAD for k in range(3))
    origin = lo - PAD * cell
    res.cell, res.grid = cell, dims
    res.times["box"] = time.perf_counter() - t0
    # samples: once per mesh in its own coordinates, then placed
    t1 = time.perf_counter()
    solid = np.zeros(dims, dtype=bool)
    flat_solid = solid.reshape(-1)
    part_cells: list = []
    part_ids: list = []
    stride = np.array([dims[1] * dims[2], dims[2], 1], dtype=np.int64)
    top = np.array(dims, dtype=np.int64) - 1
    todo = [mid for mid in by_mesh if mid in boxes]

    def sample(mid):
        pos, tri = meshes[mid]
        return _mesh_samples(pos, tri if tri is not None else np.zeros((0, 3), np.int64), cell * 0.5)
    if threads > 1 and len(todo) > 8:              # NumPy lets go of the lock in its big steps: a few threads help
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(threads) as pool:
            samples = dict(zip(todo, pool.map(sample, todo)))
    else:
        samples = {mid: sample(mid) for mid in todo}
    res.times["mesh samples"] = time.perf_counter() - t1
    for mid in todo:
        idx = by_mesh[mid]
        local = samples.pop(mid)
        mats = np.array([np.asarray(placements[i][1], dtype=np.float64).reshape(4, 4) for i in idx])
        ids = np.asarray(idx, dtype=np.int64)
        per = max(1, MAX_POINTS // max(1, len(local)))
        for c0 in range(0, len(idx), per):
            m = mats[c0:c0 + per]
            world = np.einsum("nij,pj->npi", m[:, :3, :3], local) + m[:, None, :3, 3]
            ijk = np.floor((world - origin) / cell).astype(np.int64)
            np.clip(ijk, 0, top, out=ijk)
            lin = (ijk * stride).sum(axis=-1).reshape(-1)    # (placements x samples)
            flat_solid[lin] = True
            part_cells.append(lin)
            part_ids.append(np.repeat(ids[c0:c0 + per], len(local)))
            res.samples += len(lin)
    res.times["samples"] = time.perf_counter() - t1
    t2 = time.perf_counter()
    air, res.rounds = flood(~solid)
    res.times["flood"] = time.perf_counter() - t2
    t3 = time.perf_counter()
    near = _near(air, reach).reshape(-1)
    seen = np.zeros(len(placements), dtype=bool)
    if part_cells:
        cells_all = np.concatenate(part_cells)
        ids_all = np.concatenate(part_ids)
        seen = np.bincount(ids_all, weights=near[cells_all].astype(np.float64), minlength=len(placements)) > 0
    for mid, idx in by_mesh.items():                          # no triangles: kept
        if mid not in boxes:
            seen[idx] = True
    res.hidden = [int(i) for i in np.flatnonzero(~seen)]
    res.times["parts"] = time.perf_counter() - t3
    res.seconds = time.perf_counter() - t0
    return res


# ---- small shapes for the examples and tests -----------------------------------------------------------------------

def _test_cube(size: float, centre=(0.0, 0.0, 0.0)) -> tuple:
    """A closed cube (8 points, 12 triangles)."""
    h = size / 2.0
    c = np.asarray(centre, dtype=np.float64)
    pts = np.array([[x, y, z] for x in (-h, h) for y in (-h, h) for z in (-h, h)]) + c
    tris = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1],
                     [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    return pts, tris


def _test_box(size: float, wall: float, open_side: str = "") -> tuple:
    """A hollow box: six wall plates of thickness ``wall`` round a cube of ``size`` (``open_side`` "+z" leaves the top
    plate out)."""
    pts_all, tris_all = [], []
    h = size / 2.0
    for axis in range(3):
        for sign in (-1, 1):
            if open_side == f"{'+' if sign > 0 else '-'}{'xyz'[axis]}":
                continue
            ext = np.array([size, size, size], dtype=np.float64)
            ext[axis] = wall
            c = np.zeros(3)
            c[axis] = sign * (h - wall / 2.0)
            p, t = _test_cube(1.0)
            p = p * ext + c
            tris_all.append(t + sum(len(q) for q in pts_all))
            pts_all.append(p)
    return np.concatenate(pts_all), np.concatenate(tris_all)
