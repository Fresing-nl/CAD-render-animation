"""The milled block on the web page (task 0575), no Blender.

The app cuts the workpiece in Blender (``blender/machining.py``, ``core/machining.py``: Manifold booleans, a mesh per
frame). A web page cannot run those, and a mesh per frame is far too big for a page (measured on the landing page's
test mill program, 3,040 frames: one exact mesh per 20 mm column each time it changed was 970,000 triangles, 300,000
even at every 4th frame). What travels instead is the block as the program leaves it **seen from above**, which is
all a 3-axis program changes:

* a **grid** of points over the block's outline (``grid_for``: 0.5 mm apart, at most ``MAX_POINTS``), each with the
  height of the block's top there – the highest face of the app's own cut mesh above it (``tops``: the triangles
  rasterised; a point nothing covers lies at the block's bottom: a hole through it);
* the heights at the first frame (``h0``) and then, frame by frame, only the points whose height changed
  (``Recorder``): the cut mesh of each frame is compared with the frame before, and only the region where its
  triangles changed is looked at again;
* packed as one 32-bit number per change – the point (18 bits) and its height (14 bits over the block's height:
  a 30 mm block in 1.8 µm steps).

The page (``fresing_render/web/fr_stock.js``) builds the grid as a mesh in the block's own place, plays the changes up
to the frame shown and draws the faces that were cut in the cut look. ``heights_at`` here does the same as the page
(the tests compare both with the app's own mesh).

Units: the workpiece's own coordinates (metres unless the part is scaled); its z axis is the tool's axis.
"""

from __future__ import annotations

import math

import numpy as np

CELL = 0.0005            # m: the grid's spacing (0.5 mm): a vertical wall shows as a slope one cell wide
MAX_POINTS = 250_000     # most grid points (a bigger block gets a coarser grid); < 2 ** CELL_BITS
CELL_BITS = 18           # bits of a change's point number
HEIGHT_BITS = 14         # bits of its height (over the block's height)
HEIGHT_MAX = (1 << HEIGHT_BITS) - 1
AXIS_TOL = math.radians(0.5)   # a tool whose axis is further than this from the block's z: not a 3-axis cut
VERSION = 1              # of ``extras.fr_stock``


class Grid:
    """Points ``nx`` x ``ny`` from (x0, y0) to (x1, y1) (the block's outline), heights from ``z0`` (the block's
    bottom) to ``z1`` (its top)."""

    def __init__(self, x0: float, y0: float, x1: float, y1: float, z0: float, z1: float, nx: int, ny: int):
        self.x0, self.y0, self.x1, self.y1 = float(x0), float(y0), float(x1), float(y1)
        self.z0, self.z1 = float(z0), float(z1)
        self.nx, self.ny = int(nx), int(ny)
        self.xs = np.linspace(self.x0, self.x1, self.nx)
        self.ys = np.linspace(self.y0, self.y1, self.ny)

    @property
    def points(self) -> int:
        return self.nx * self.ny

    @property
    def dx(self) -> float:
        return (self.x1 - self.x0) / max(self.nx - 1, 1)

    @property
    def dy(self) -> float:
        return (self.y1 - self.y0) / max(self.ny - 1, 1)

    def quantise(self, z) -> np.ndarray:
        span = max(self.z1 - self.z0, 1e-12)
        q = np.rint((np.asarray(z, np.float64) - self.z0) / span * HEIGHT_MAX)
        return np.clip(q, 0, HEIGHT_MAX).astype(np.uint16)

    def height(self, q) -> np.ndarray:
        return self.z0 + np.asarray(q, np.float64) / HEIGHT_MAX * (self.z1 - self.z0)

    def spec(self) -> dict:
        return {"x0": self.x0, "y0": self.y0, "x1": self.x1, "y1": self.y1, "z0": self.z0, "z1": self.z1,
                "nx": self.nx, "ny": self.ny}

    @classmethod
    def from_spec(cls, s: dict) -> "Grid":
        return cls(s["x0"], s["y0"], s["x1"], s["y1"], s["z0"], s["z1"], s["nx"], s["ny"])


def grid_for(lo, hi, cell: float = CELL, max_points: int = MAX_POINTS) -> Grid:
    """The grid over the box ``lo`` … ``hi`` (the uncut block's own box): points about ``cell`` apart, on its edges."""
    lo, hi = np.asarray(lo, np.float64), np.asarray(hi, np.float64)
    w, d = max(hi[0] - lo[0], 1e-9), max(hi[1] - lo[1], 1e-9)
    c = float(cell)
    while (math.ceil(w / c) + 1) * (math.ceil(d / c) + 1) > max_points:
        c *= 1.1
    return Grid(lo[0], lo[1], hi[0], hi[1], lo[2], hi[2], math.ceil(w / c) + 1, math.ceil(d / c) + 1)


def vertical(directions, tol: float = AXIS_TOL) -> bool:
    """True when every tool axis (N, 3; the block's coordinates) lies along the block's z (either way): what a
    3-axis program cuts is a height over the block's top."""
    d = np.asarray(directions, np.float64).reshape(-1, 3)
    if not len(d):
        return True
    n = np.linalg.norm(d, axis=1)
    ok = n > 1e-12
    return bool(np.all(np.abs(d[ok, 2]) / n[ok] >= math.cos(tol)))


# ---------------------------------------------------------------------------
# the block's top from a mesh
# ---------------------------------------------------------------------------

def tops(v, t, grid: Grid, i0: int = 0, i1: int | None = None, j0: int = 0, j1: int | None = None) -> np.ndarray:
    """The highest point of the mesh (``v`` (N, 3) points, ``t`` (M, 3) triangles) above each grid point of the
    window [i0, i1) x [j0, j1): (i1 - i0, j1 - j0) heights; ``grid.z0`` where no triangle lies above the point.
    A triangle covers a point on its edge too (a wall straight above a grid point counts as its top)."""
    i1 = grid.nx if i1 is None else i1
    j1 = grid.ny if j1 is None else j1
    out = np.full((max(i1 - i0, 0), max(j1 - j0, 0)), grid.z0, np.float64)
    if out.size == 0 or not len(t):
        return out
    p = np.asarray(v, np.float64)[np.asarray(t, np.int64)]            # (M, 3, 3)
    ax, ay = p[:, 1, 0] - p[:, 0, 0], p[:, 1, 1] - p[:, 0, 1]
    bx, by = p[:, 2, 0] - p[:, 0, 0], p[:, 2, 1] - p[:, 0, 1]
    area = ax * by - ay * bx                                            # twice the area seen from above
    span = np.maximum(np.abs(p[..., :2]).max(axis=(1, 2)), 1.0)
    keep = np.abs(area) > 1e-15 * span * span                           # walls (seen edge on) cover nothing
    xs, ys = grid.xs[i0:i1], grid.ys[j0:j1]
    lo, hi = p[..., :2].min(axis=1), p[..., :2].max(axis=1)
    eps = 1e-9 * span
    keep &= (hi[:, 0] >= xs[0] - eps) & (lo[:, 0] <= xs[-1] + eps) & (hi[:, 1] >= ys[0] - eps) & (lo[:, 1] <= ys[-1] + eps)
    if not keep.any():
        return out
    p, area, lo, hi, eps = p[keep], area[keep], lo[keep], hi[keep], eps[keep]
    ia = np.searchsorted(xs, lo[:, 0] - eps, "left")
    ib = np.searchsorted(xs, hi[:, 0] + eps, "right")
    ja = np.searchsorted(ys, lo[:, 1] - eps, "left")
    jb = np.searchsorted(ys, hi[:, 1] + eps, "right")
    ni, nj = np.maximum(ib - ia, 0), np.maximum(jb - ja, 0)
    count = ni * nj
    has = count > 0
    if not has.any():
        return out
    p, area, ia, ja, ni, nj, count = p[has], area[has], ia[has], ja[has], ni[has], nj[has], count[has]
    chunk = 4_000_000                                                   # cells looked at a time (memory)
    starts = np.concatenate([[0], np.cumsum(count)])
    k0 = 0
    while k0 < len(count):
        k1 = int(np.searchsorted(starts, starts[k0] + chunk, "right")) - 1
        k1 = max(k1, k0 + 1)
        cnt = count[k0:k1]
        tri = np.repeat(np.arange(k0, k1), cnt)
        local = np.arange(int(cnt.sum())) - np.repeat(starts[k0:k1] - starts[k0], cnt)
        ii = ia[tri] + local // nj[tri]
        jj = ja[tri] + local % nj[tri]
        px, py = xs[ii], ys[jj]
        q = p[tri]
        # barycentric weights of the point in the triangle seen from above
        w1 = ((px - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (py - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])) / area[tri]
        w2 = ((q[:, 1, 0] - q[:, 0, 0]) * (py - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (px - q[:, 0, 0])) / area[tri]
        w0 = 1.0 - w1 - w2
        tol = -1e-7
        inside = (w0 >= tol) & (w1 >= tol) & (w2 >= tol)
        z = w0 * q[:, 0, 2] + w1 * q[:, 1, 2] + w2 * q[:, 2, 2]
        np.maximum.at(out, (ii[inside], jj[inside]), z[inside])
        k0 = k1
    return out


def _keys(v, t) -> np.ndarray:
    """One key per triangle (its corners rounded to 0.1 µm): the triangles two meshes share have the same keys."""
    if not len(t):
        return np.zeros(0, "V36")
    c = np.rint(np.asarray(v, np.float64)[np.asarray(t, np.int64)] * 1e7).astype(np.int32).reshape(len(t), 9)
    return np.ascontiguousarray(c).view("V36").ravel()


def changed_box(v0, t0, v1, t1):
    """The box (lo xy, hi xy) round every triangle of one mesh the other does not have, or None when both are the
    same. A cut changes the block only where its faces changed."""
    k0, k1 = _keys(v0, t0), _keys(v1, t1)
    gone = ~np.isin(k0, k1)
    new = ~np.isin(k1, k0)
    pts = []
    if gone.any():
        pts.append(np.asarray(v0, np.float64)[np.asarray(t0)[gone]].reshape(-1, 3))
    if new.any():
        pts.append(np.asarray(v1, np.float64)[np.asarray(t1)[new]].reshape(-1, 3))
    if not pts:
        return None
    a = np.concatenate(pts)
    return a[:, :2].min(axis=0), a[:, :2].max(axis=0)


# ---------------------------------------------------------------------------
# recording the cut, frame by frame
# ---------------------------------------------------------------------------

class Recorder:
    """The heights at the first frame, then the changes of each frame after it. ``add(v, t)`` once per frame, in
    order (the first call is the first frame)."""

    def __init__(self, grid: Grid):
        if grid.points >= (1 << CELL_BITS):
            raise ValueError(f"a grid of {grid.points} points is more than a change can name")
        self.grid = grid
        self.h0 = None                    # uint16 (ny, nx)
        self.now = None
        self.cells: list = []             # per frame: the points that changed (row-major: j * nx + i)
        self.heights: list = []
        self.prev = None
        self.looked = 0                   # grid points looked at again after the first frame

    def add(self, v, t) -> int:
        """The mesh of the next frame. Returns how many points changed."""
        g = self.grid
        v = np.asarray(v, np.float64)
        t = np.asarray(t, np.int64)
        if self.h0 is None:
            self.h0 = g.quantise(tops(v, t, g)).T.copy()          # (ny, nx)
            self.now = self.h0.copy()
            self.prev = (v, t)
            return 0
        box = changed_box(*self.prev, v, t)
        self.prev = (v, t)
        if box is None:
            self.cells.append(np.zeros(0, np.uint32))
            self.heights.append(np.zeros(0, np.uint16))
            return 0
        lo, hi = box
        i0 = max(int(np.searchsorted(g.xs, lo[0], "left")) - 1, 0)
        i1 = min(int(np.searchsorted(g.xs, hi[0], "right")) + 1, g.nx)
        j0 = max(int(np.searchsorted(g.ys, lo[1], "left")) - 1, 0)
        j1 = min(int(np.searchsorted(g.ys, hi[1], "right")) + 1, g.ny)
        q = g.quantise(tops(v, t, g, i0, i1, j0, j1)).T                # (j, i)
        self.looked += q.size
        old = self.now[j0:j1, i0:i1]
        jj, ii = np.nonzero(q != old)
        self.now[j0 + jj, i0 + ii] = q[jj, ii]
        self.cells.append(((j0 + jj) * g.nx + (i0 + ii)).astype(np.uint32))
        self.heights.append(q[jj, ii].astype(np.uint16))
        return len(jj)

    @property
    def frames(self) -> int:
        return 0 if self.h0 is None else len(self.cells) + 1

    @property
    def changes(self) -> int:
        return int(sum(len(c) for c in self.cells))

    def arrays(self) -> dict:
        """{"h0": uint16 per point, "ev": uint32 per change (point << HEIGHT_BITS | height), "fo": uint32 per frame
        + 1 (the changes of frame k are ev[fo[k]:fo[k + 1]])}."""
        counts = [0, 0] + [len(c) for c in self.cells]
        fo = np.cumsum(counts)[: self.frames + 1].astype(np.uint32)
        if self.cells:
            cells = np.concatenate(self.cells).astype(np.uint32)
            hts = np.concatenate(self.heights).astype(np.uint32)
        else:
            cells, hts = np.zeros(0, np.uint32), np.zeros(0, np.uint32)
        ev = (cells << np.uint32(HEIGHT_BITS)) | hts
        return {"h0": self.h0.ravel().astype(np.uint16), "ev": ev.astype(np.uint32), "fo": fo}

    def spec(self, fps: float) -> dict:
        return dict(self.grid.spec(), v=VERSION, n=self.frames, fps=float(fps))


# ---------------------------------------------------------------------------
# what the page shows (fresing_render/web/fr_stock.js does the same)
# ---------------------------------------------------------------------------

def frame_at(spec: dict, t: float) -> int:
    """The frame whose cut the page shows at the time ``t`` (s): the last frame started (never ahead of the tool)."""
    n = int(spec["n"])
    k = int(math.floor(float(t) * float(spec["fps"]) + 1e-6))
    return min(max(k, 0), max(n - 1, 0))


def heights_at(spec: dict, arrays: dict, k: int) -> np.ndarray:
    """The quantised heights (ny, nx) at frame ``k``."""
    h = np.asarray(arrays["h0"], np.uint16).copy()
    fo = np.asarray(arrays["fo"], np.int64)
    ev = np.asarray(arrays["ev"], np.uint32)
    k = min(max(int(k), 0), int(spec["n"]) - 1)
    e = ev[: int(fo[k + 1])]
    h[(e >> np.uint32(HEIGHT_BITS)).astype(np.int64)] = (e & np.uint32(HEIGHT_MAX)).astype(np.uint16)
    return h.reshape(int(spec["ny"]), int(spec["nx"]))


def removed_volume(spec: dict, arrays: dict, k: int) -> float:
    """m³ taken off the top by frame ``k`` (the grid's cells times the height lost at their points)."""
    g = Grid.from_spec(spec)
    h0 = g.height(np.asarray(arrays["h0"]).reshape(g.ny, g.nx))
    hk = g.height(heights_at(spec, arrays, k))
    return float((h0 - hk).sum() * g.dx * g.dy)
