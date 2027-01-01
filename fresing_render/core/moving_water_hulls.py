"""Hulls in rivers, canals, harbours and lakes (task 0862e), without Blender. For ``core/moving_water.py``:

* ``Hull`` – a vessel as **one body**: per upright column her lowest skin; everything above it up to her rail counts as hull. So an
  open barge stays dry inside, plates, frames and cargo in her cost nothing, and she rolls and pitches without being read again.
* ``going(cls)`` – a ``Patch`` that goes along with her. The water, the ground and the push that holds the river are laid once for
  the whole way (``whole``); worked out is a window of a fixed size in it, pushed along by the hull. What is drawn is the
  whole way (``paste``), so no seam and no hole ever moves. The window's place belongs to a kept state: a jump gives what playing gives.
* ``Push`` – the water a propeller throws back: a speed the water is pulled to, no body.
* ``hull_cell``, ``window_of`` – how fine, how large. ``harbour`` – **the one place** that says where moving water ends and the open
  sea's own wake (0838) begins.

It looks right; it is no calculation of resistance, squat or bank effects."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import moving_water as MW
from .moving_water_things import CHUNK, LIMIT, Columns, Dip, Thing, _rays, _turn_stretch

F = np.float32
ACROSS = 20                     # cells across the beam, when there is room for them
FINEST, COARSEST = 0.10, 1.0    # m: a hull's cells by themselves
WINDOW_PLAIN, WINDOW_CARD = 42_000, 160_000       # cells worked out at each picture
SHEET = 150_000                 # cells of the whole way (their points are drawn at every picture)
MOST_SHEET = 400_000            # … and never more: the way is cut and it is said
WAKE = 3.0                      # hull lengths of water kept behind her …
WAKE_MOST = 150.0               # … at most this much (m)
LEAN = 0.55                     # the cosine of a lean up to which the columns still hold (further: a ship on her side)
SLOW = 1.5                      # m/s: about 3 knots. Faster in the app's sea she draws 0838's wake
SHALLOW = 3.0                   # x her draught: a harbour's water is no deeper
BOW, STERN, SIDE = (0.7, 2.6, 1.0), (0.5, 2.6, 0.85), (1.6, 6.0, 0.35)       # ``white``
STAYS = 0.72                    # share of a hull's foam left after 1 s (a part's: ``moving_water.FADE``)


# ---------------------------------------------------------------------------------------------------- the hull

def _filled(there, small: int):
    """Holes of at most ``small`` columns in ``there`` (a crack between two plates) are hull too; a moon pool stays open."""
    ny, nx = there.shape
    free = np.pad(~there, 1, constant_values=True)
    seen = np.zeros_like(free)
    seen[0], seen[-1], seen[:, 0], seen[:, -1] = True, True, True, True

    def fill(seen, free):
        while True:
            was = int(seen.sum())
            for A, B in ((seen, free), (seen.T, free.T)):
                for i in range(1, len(A)):
                    A[i] |= A[i - 1] & B[i]
                for i in range(len(A) - 2, -1, -1):
                    A[i] |= A[i + 1] & B[i]
            if int(seen.sum()) == was:
                return seen
    left = free & ~fill(seen, free)
    out = there.copy()
    for _ in range(200):
        if not left.any():
            break
        one = np.zeros_like(left)
        one.flat[int(np.argmax(left))] = True
        one = fill(one, left)
        left &= ~one
        if int(one.sum()) <= small:
            out |= one[1:-1, 1:-1]
    return out


def _skirt(P, tri, x0, y0, d, nx, ny):
    """The lowest point of the skin in every cell, upright plates too (a ray from below misses those); inf = none."""
    low = np.full(nx * ny, np.inf)
    a, b, c = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
    for p, q in ((a, b), (b, c), (c, a)):
        n = np.clip(np.ceil(2 * np.abs(q - p)[:, :2].max(1) / d), 1, 4000).astype(np.int64)
        for k in range(0, len(n), CHUNK):
            m = n[k:k + CHUNK] + 1
            t = np.repeat(np.arange(len(m)), m)
            f = (np.arange(len(t)) - np.repeat(np.cumsum(m) - m, m)) / (m[t] - 1)
            X = p[k:k + CHUNK][t] + f[:, None] * (q - p)[k:k + CHUNK][t]
            i, j = np.floor((X[:, 0] - x0) / d).astype(np.int64), np.floor((X[:, 1] - y0) / d).astype(np.int64)
            np.minimum.at(low, np.clip(j, 0, ny - 1) * nx + np.clip(i, 0, nx - 1), X[:, 2])
    return low.reshape(ny, nx)


def _closed_below(L, roof, skirt, top: float):
    """``L`` where a deck lies over a hull without bottom plates, or with a hole in them: as deep there as the skin all round it."""
    deep = np.pad(np.maximum(top - np.minimum(L, skirt), 0.0), 1)              # (0 = open water)
    F_ = np.full(deep.shape, deep.max())
    F_[0], F_[-1], F_[:, 0], F_[:, -1] = 0.0, 0.0, 0.0, 0.0
    for _ in range(50):                                          # (as rain fills a bowl: up to the lowest place of its rim)
        was = F_.copy()
        for A, B in ((F_, deep), (F_.T, deep.T)):
            for i in range(1, len(A)):
                np.maximum(np.minimum(A[i], A[i - 1]), B[i], out=A[i])
            for i in range(len(A) - 2, -1, -1):
                np.maximum(np.minimum(A[i], A[i + 1]), B[i], out=A[i])
        if np.array_equal(was, F_):
            break
    return np.where(roof, np.minimum(L, top - F_[1:-1, 1:-1]), L)


def read_hull(P, tri, s_want: float, top: float) -> Columns:
    """The hull as columns of about ``s_want``: from the lowest skin that lies under ``top`` up to ``top``."""
    c = Columns()
    T = P[tri]
    lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
    size = np.maximum(hi[:2] - lo[:2], 1e-6)
    s = max(float(s_want), math.sqrt(float(size[0] * size[1]) / LIMIT))
    nx, ny = (max(int(math.ceil(v / s - 1e-9)), 1) for v in size)
    mid = 0.5 * (lo[:2] + hi[:2])
    x0, y0 = mid[0] - nx * s / 2, mid[1] - ny * s / 2
    sub = 3 if nx * ny <= 40000 else 1
    d = s / sub
    c.s, c.shape, c.n = s, (ny, nx), 0
    N = nx * ny
    low, roof = np.full(N * sub * sub, np.inf), np.zeros(N * sub * sub, bool)
    for a in range(0, len(tri), max(CHUNK // 4, 1)):
        ray, z, _sign = _rays(P, tri[a:a + max(CHUNK // 4, 1)], x0 + d * 0.50013, y0 + d * 0.49991, d, nx * sub, ny * sub)
        ok = z < top
        roof[ray] = True
        np.minimum.at(low, ray[ok], z[ok])
    L, roof = low.reshape(ny * sub, nx * sub), roof.reshape(ny * sub, nx * sub)
    if roof.any():
        L = _closed_below(L, roof, _skirt(P, tri, x0, y0, d, nx * sub, ny * sub), top)
        L = np.where(L < top - 1e-6, L, np.inf)
    there = np.isfinite(L)
    if there.any():
        full = _filled(there, max(int((2 * sub) ** 2), 4))
        new = full & ~there
        for _ in range(8 * sub):                                 # (a crack is as deep as what lies beside it)
            if not new.any():
                break
            Q = np.pad(np.where(np.isfinite(L), L, np.inf), 1, constant_values=np.inf)
            near = np.minimum.reduce([Q[:-2, 1:-1], Q[2:, 1:-1], Q[1:-1, :-2], Q[1:-1, 2:]])
            put = new & np.isfinite(near)
            L = np.where(put, near, L)
            new &= ~put
    j, i = np.nonzero(np.isfinite(L))
    col = (j // sub) * nx + i // sub
    key, back, cnt = np.unique(col, return_inverse=True, return_counts=True)
    mean = lambda v: np.bincount(back, v, len(key)) / np.maximum(cnt, 1)                     # noqa: E731
    c.x, c.y, c.lo = mean(x0 + (i + 0.5) * d), mean(y0 + (j + 0.5) * d), mean(L[j, i])
    c.n = len(key)
    c.hi, c.area = np.full(c.n, float(top)), cnt * d * d
    c.col, c.level, c.hold = key, np.zeros(c.n, np.int64), np.full(c.n, -1)
    c.rim, c.roof, c.holds, c.bore = np.full(c.n, -np.inf), np.full(c.n, np.inf), np.zeros((0, 4)), np.zeros(c.n, bool)
    c.B = np.eye(3)
    return c


class Hull(Thing):
    """A vessel's hull in her own frame: x along her, z up, metres, as she floats upright. ``top`` = her rail there."""

    hull = True

    def __init__(self, points, triangles, top: float, name: str = ""):
        P, T = np.asarray(points, np.float64).reshape(-1, 3), np.asarray(triangles, np.int64).reshape(-1, 3)
        if len(T):
            T = T[(P[T][..., 2].min(1) < top + 1e-3)]
        used, at = np.unique(T, return_inverse=True)
        super().__init__(P[used], at.reshape(-1, 3), name)
        self.top = float(top)
        X = self.P[self.tri].reshape(-1, 3) if len(self.tri) else np.zeros((1, 3))
        lo, hi = X.min(0), X.max(0)
        self.length, self.beam, self.keel = float(hi[0] - lo[0]), float(hi[1] - lo[1]), float(lo[2])

    def _columns(self, A, dx):
        R, K = _turn_stretch(A)
        if R[2, 2] < LEAN:                                      # on her side: read as she lies now
            return super()._columns(A, dx)
        unit = 10.0 ** math.floor(math.log10(float(np.abs(K).max())))
        K = np.round(K / unit, 4) * unit
        key = ("hull", round(dx, 6), tuple(K.ravel()))
        hit = self._shapes.get(key)
        if hit is None:
            n = 3 if self.beam / dx < 15 else 2
            hit = self._shapes[key] = read_hull(self.P @ K.T, self.tri, dx / n, self.top * float(K[2, 2]))
        return hit, R


# ---------------------------------------------------------------------------------------------------- a propeller

JET_SPEED = 6.0                 # m/s: a propeller's water at full load where it reaches the river (the sea's own streams: ``core/wash.py``)


class Push(Thing):
    """Water thrown by a propeller. Its place is a matrix: where the propeller is, x = the way the water goes, and in the last row
    first the speed it leaves with (m/s) – so its place at every picture says everything (a film compares and keeps places)."""

    hull = True

    def __init__(self, wide: float = 1.5, name: str = "propeller"):
        super().__init__(np.zeros((0, 3)), np.zeros((0, 3)), name)
        self.wide = float(wide)
        self.mid, self.reach = np.zeros(3), 3 * self.wide

    def place(self, M):
        if M is None:
            return None
        M = np.array(M, np.float64)
        return M if M.shape == (4, 4) and np.isfinite(M).all() else None

    def dip(self, patch, M, M0=None, dt=0.0, crest=0.0, full=None):
        v = float(M[3, 0])
        if v < 0.05:
            return None
        dx = patch.dx
        c, a = M[:3, 3], M[:2, 0] / max(float(np.hypot(M[0, 0], M[1, 0])), 1e-9)
        r = max(self.wide, 1.2 * dx)
        L = 6.0 * r                                             # it widens as it goes: a short cone
        x0, y0 = (c[0] - patch.x0) / dx, (c[1] - patch.y0) / dx
        m = int(math.ceil((L + r) / dx)) + 1
        j0, j1 = max(int(y0) - m, 0), min(int(y0) + m + 1, patch.ny)
        i0, i1 = max(int(x0) - m, 0), min(int(x0) + m + 1, patch.nx)
        if i1 <= i0 or j1 <= j0:
            return None
        X, Y = np.meshgrid((np.arange(i0, i1) + 0.5 - x0) * dx, (np.arange(j0, j1) + 0.5 - y0) * dx)
        s, n = X * a[0] + Y * a[1], np.abs(-X * a[1] + Y * a[0])
        w = np.clip(1.5 - n / (0.7 * r + 0.15 * np.maximum(s, 0)), 0, 1) * np.clip(s / r + 0.5, 0, 1) * np.clip((L - s) / L, 0, 1)
        deep = np.maximum(patch.h0[j0:j1, i0:i1], 0.05)
        share = np.clip(2 * self.wide / deep, 0, 1)             # (the jet fills that much of the water's depth)
        if not (w * share > 0.01).any():
            return None
        d = Dip()
        d.win = (slice(j0, j1), slice(i0, i1))
        zero = np.zeros(w.shape)
        d.T = d.lift = d.block = d.cover = d.pier = d.fall = zero
        d.drag = 0.8 * w * share / r
        d.vx, d.vy = np.full(w.shape, a[0] * v * share), np.full(w.shape, a[1] * v * share)
        d.speed, d.holds = min(v, 12.0), ()
        return d


# ---------------------------------------------------------------------------------------------------- before the first picture

COMES = 8.0                     # s: so long the water flows round a hull before the first picture; under way then, she comes from there
UNDER_WAY = 0.2                 # m/s


def run_in(path, n: int, fps: float) -> np.ndarray | None:
    """(n, 4, 4): the places before the first of ``path`` (pictures, 4, 4) of a hull that is under way in it already, straight back
    the way she goes; None: she lies still. Without it a ship that sails in the first picture would have no wake yet."""
    A = np.asarray(path, float)
    k = min(len(A) - 1, 3)
    if k < 1 or n < 1 or not np.isfinite(A[[0, k]]).all():
        return None
    step = (A[k, :2, 3] - A[0, :2, 3]) / k
    if float(np.hypot(*step)) * fps < UNDER_WAY:
        return None
    out = np.repeat(A[:1], n, 0)
    out[:, :2, 3] -= step * np.arange(n, 0, -1)[:, None]
    return out


def coming(things, fps: float):
    """``Film(come=…)`` for these things, or None without a hull among them."""
    ships = [getattr(t, "hull", False) for t in things]
    if not any(ships):
        return None

    def come(path, n):
        rows = [path[f] for f in sorted(path)[:4]]
        got = [run_in([m if m is not None else np.full((4, 4), np.nan) for m in (r[k] for r in rows)], n, fps) if ship else None
               for k, ship in enumerate(ships)]
        if all(g is None for g in got):
            return None
        return [[rows[0][k] if g is None else g[i] for k, g in enumerate(got)] for i in range(n)]
    return come


# ---------------------------------------------------------------------------------------------------- how fine, how large

def hull_cell(step: float, beam: float, want: float = 0.0) -> list:
    """The cell sizes to try for a hull, the finest first: whole shares or whole multiples of the terrain's ``step``."""
    if want > 0:
        return [step / max(int(round(step / want)), 1)]
    least = min(max(beam / ACROSS, FINEST), COARSEST)
    most = min(max(beam / 5, 2 * least), 4.0)
    out = [step / n for n in range(40, 1, -1)] + [step * n for n in range(1, 17)]
    ok = [d for d in out if 0.8 * least <= d <= most]
    return ok or [min(out, key=lambda d: abs(d - least))]


def margin(beam: float, length: float, dx: float) -> float:
    """m of water kept free round her: the wave before her bow lies in it, and it fades out in it."""
    return max(18 * dx, min(1.5 * beam, 0.5 * length + 5.0), 3.0)


def window_of(dx: float, box, whole, free: float, length: float, most: int) -> tuple | None:
    """(cells in x, cells in y) of the window that goes along: her largest box over the way (w, h) with ``free`` round it, then
    longer for the wake as far as ``most`` cells allow; None = she does not fit in so many cells."""
    size = [min(int(math.ceil((b + 2 * free) / dx)), n) for b, n in zip(box, whole)]
    if size[0] * size[1] > most:
        return None
    wake = int(min(WAKE * length, WAKE_MOST) / dx)
    top = [min(a + wake, n) for a, n in zip(size, whole)]
    k = 1.0
    while k > 0:                                                # (the same share of the wake in both directions that have room)
        got = [a + int((b - a) * k) for a, b in zip(size, top)]
        if got[0] * got[1] <= most:
            return tuple(got)
        k -= 0.02
    return tuple(size)


# ---------------------------------------------------------------------------------------------------- the window that goes along

_GOING: dict = {}
EDGES = ("u", "u0", "fu", "v", "v0", "fv")


def _cut(A, j, i, ny, nx, name=""):
    return A[j:j + ny + (name in ("v", "v0", "fv")), i:i + nx + (name in ("u", "u0", "fu"))]


def _pushed(A, dj, di, rest):
    """``A`` as a window that moved by (dj, di) sees it; what is new to it comes from ``rest``."""
    out = np.array(rest, A.dtype)
    ny, nx = A.shape[:2]
    if abs(dj) < ny and abs(di) < nx:
        a, b = (slice(max(dj, 0), ny + min(dj, 0)), slice(max(di, 0), nx + min(di, 0)))
        c, d = (slice(max(-dj, 0), ny + min(-dj, 0)), slice(max(-di, 0), nx + min(-di, 0)))
        out[c, d] = A[a, b]
    return out


def going(cls):
    """``cls`` (``Patch`` or its twin on the card) as a window that goes along."""
    if cls in _GOING:
        return _GOING[cls]

    class Going(cls):
        STILL = ("b_ref", "b0", "app", "s0", "h0", "u0", "v0", "fh", "fu", "fv", "u0c", "v0c")
        ZERO = ("T", "al", "Tw", "cover", "pier", "foam", "cloud", "settled")

        def __init__(self, whole, size, free: float, **kw):
            """``whole`` = the patch of the whole way (at rest), ``size`` = (cells in x, in y), ``free`` = metres kept round her."""
            self.whole, self.free = whole, float(free)
            nx, ny = min(size[0], whole.nx), min(size[1], whole.ny)
            self.o = (0, 0)
            q = lambda n: _cut(getattr(whole, n), 0, 0, ny, nx, n)                          # noqa: E731
            super().__init__(whole.x0, whole.y0, whole.dx, q("b_ref"), q("app"), q("u0"), q("v0"), whole.fps,
                             edge=None, waves=False, seed=whole.seed, closed=whole.closed, foam=whole.foam_gain,
                             spray=whole.spray_gain)
            self.n2 = whole.n2
            self.water_id, self.rect = getattr(whole, "water_id", ""), getattr(whole, "rect", None)
            edge = max(MW.RING * 1.5, 0.10 * min(nx, ny))       # it fades out over more cells than a small window does
            show = np.clip((self.near_edge - 1) / F(edge), 0, 1)
            self._show, self._ring = show * show * (3 - 2 * show), np.clip(1 - self.near_edge / F(MW.RING), 0, 1) ** 2
            soft = np.clip(1 - self.near_edge / F(2 * edge), 0, 1)
            self._ring = np.maximum(self._ring, F(0.02) * soft * soft)
            self.fades = STAYS
            if whole.waves is not None:
                self.waves = MW.Waves(self, (whole.waves.H, whole.waves.U, whole.waves.V))
            self._still(0, 0)
            self._reset()

        def _hold(self):
            """(Worked out for the whole way: ``whole``.)"""

        def _still(self, j, i):
            """The app's water, the ground and the border under the window at row ``j``, column ``i`` of the way."""
            w, ny, nx = self.whole, self.ny, self.nx
            self.o = (j, i)
            self.x0, self.y0 = w.x0 + i * w.dx, w.y0 + j * w.dx
            for n in self.STILL:
                setattr(self, n, _cut(getattr(w, n), j, i, ny, nx, n))
            if w.edge_app is not None:
                self.edge_app = w.edge_app[j:j + ny + 1, i:i + nx + 1]
            # (where the window lies at the way's own end, that end's border holds)
            self.ring = self._ring if not self.closed else np.zeros_like(self._ring)
            self.lead = np.maximum(self.ring, w.lead[j:j + ny, i:i + nx])
            show = self._show
            if self.closed:                                      # (a basin's wall is no border)
                show = np.ones_like(show)
            self.show = np.minimum(show, w.show[j:j + ny, i:i + nx]) if not self.closed else show
            self._bounds()
            self._dips = {}
            if hasattr(self, "_g"):
                self._g = self._cur = None                      # (the card's copies: ``moving_water_gpu``)

        def _go_to(self, j, i, cloud=None):
            """The window moved; what stays in it stays as it is."""
            dj, di = j - self.o[0], i - self.o[1]
            if not (dj or di):
                return cloud
            self._still(j, i)
            z = np.zeros((self.ny, self.nx), F)
            for n in self.ZERO:
                setattr(self, n, _pushed(getattr(self, n), dj, di, z))
            for n, rest in (("h", self.h0), ("u", self.u0), ("v", self.v0)):
                setattr(self, n, _pushed(getattr(self, n), dj, di, rest))
            self.c = [_pushed(c, dj, di, np.zeros_like(c)) for c in self.c]
            if self.waves is not None:
                self.waves.z, self.waves.p = _pushed(self.waves.z, dj, di, z), _pushed(self.waves.p, dj, di, z)
            wins = {}
            for who, (a, b) in self.wins.items():
                a = slice(max(a.start - dj, 0), min(a.stop - dj, self.ny))
                b = slice(max(b.start - di, 0), min(b.stop - di, self.nx))
                if a.stop > a.start and b.stop > b.start:
                    wins[who] = (a, b)
            self.wins, self.marks = wins, []
            self.B = self.b0 + self.T
            self._middles()
            return None if cloud is None else _pushed(np.asarray(cloud, F), dj, di, z)

        def _want(self, things):
            """Where the window must lie: pushed just so far that every hull keeps ``free`` metres round her."""
            lo, hi = np.full(2, np.inf), np.full(2, -np.inf)
            for t, m in things:
                M = t.place(m)
                if M is None or isinstance(t, Push):
                    continue
                P = t.P[t.tri].reshape(-1, 3)
                a, b = P.min(0), P.max(0)
                C = np.array([(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
                C = (C @ M[:3, :3].T + M[:3, 3])[:, :2]
                lo, hi = np.minimum(lo, C.min(0)), np.maximum(hi, C.max(0))
            return lo - self.free, hi + self.free

        def _where(self, things, fresh=False):
            w, dx = self.whole, self.whole.dx
            lo, hi = self._want(things)
            if not np.isfinite(lo).all():
                return self.o
            out = []
            for k, (n, all_, at, o) in enumerate(((self.nx, w.nx, w.x0, self.o[1]), (self.ny, w.ny, w.y0, self.o[0]))):
                a, b = math.floor((lo[k] - at) / dx), math.ceil((hi[k] - at) / dx)
                if fresh:
                    o = (a + b - n) // 2
                elif b - a >= n:                                # (she is wider than was thought: kept in the middle)
                    o = (a + b - n) // 2
                else:
                    o = min(max(o, b - n), a)
                out.append(int(min(max(o, 0), all_ - n)))
            return out[1], out[0]

        # ---- what a film calls

        def start(self, things=()):
            self._still(*self._where(things, fresh=True))
            super().start(things)
            return self

        def frame(self, things=(), bed=None, cloud=None, spray=True):
            cloud = self._go_to(*self._where(things), cloud)
            return super().frame(things, None, cloud, spray)

        def ground(self, bed):
            """(The ground of a way does not change: no trench is dug under a sailing hull.)"""
            return False

        def state(self):
            return {**super().state(), "o": self.o}

        def put(self, d):
            if d["o"] != self.o:
                self._still(*d["o"])
            d = dict(d)
            d["b0"] = self.b0
            super().put(d)

        def key(self):
            return f"{self.whole.key()}:{self.nx}x{self.ny}:{self.free:g}:{self.CARD}"

        def corners(self):
            """Which corners of the whole way the window lies on."""
            j, i = self.o
            return slice(j, j + self.ny + 1), slice(i, i + self.nx + 1)

    Going.__name__ = Going.__qualname__ = "Going" + cls.__name__
    _GOING[cls] = Going
    return Going


def base(patch):
    """The patch whose cells are drawn: the whole way of one that goes along, else itself."""
    return getattr(patch, "whole", patch)


def corners(patch):
    return patch.corners() if hasattr(patch, "corners") else (slice(0, patch.ny + 1), slice(0, patch.nx + 1))


def cells(patch):
    """Which cells of the whole way the window lies on."""
    j, i = getattr(patch, "o", (0, 0))
    return slice(j, j + patch.ny), slice(i, i + patch.nx)


def paste(patch, pic: dict, old: dict | None = None) -> dict:
    """The window's picture in one of the whole way: the app's own water all round it. ``old`` = the last one, written over."""
    w = base(patch)
    if w is patch:
        return pic
    q = patch.corners()
    if old is None or "_at" not in old or old["z"].shape != (w.ny + 1, w.nx + 1):
        out = {"_rest": {"z": (w.edge_app if w.edge_app is not None else w._corners(w.app)).astype(F),
                         "depth": w._corners(w.h0).astype(F),
                         "flow": np.stack([w._corners(w.u0c), w._corners(w.v0c)], -1).astype(F)}}
        for k, v in pic.items():
            if isinstance(v, np.ndarray) and v.shape[:2] == (patch.ny + 1, patch.nx + 1):
                rest = out["_rest"].get(k)
                out[k] = rest.copy() if rest is not None else np.zeros((w.ny + 1, w.nx + 1, *v.shape[2:]), F)
    else:
        out = dict(old)
        for k, v in out.items():
            if k in pic and isinstance(v, np.ndarray):
                rest = out["_rest"].get(k)
                v[old["_at"]] = rest[old["_at"]] if rest is not None else 0
    for k, v in pic.items():
        if k in out and isinstance(out[k], np.ndarray):
            out[k][q] = v
        else:
            out[k] = v
    out["_at"] = q
    return out


EASE = 1.0                      # cells over which a hull's ends and sides are eased


def eased(p, T) -> np.ndarray:
    """The raised bed of the hulls with soft edges: she comes at the water steadily, not cell by cell."""
    out = T
    for thing, d in p.marks:
        if not getattr(thing, "hull", False) or not d.T.any():
            continue
        q = tuple(slice(max(a.start - 4, 0), min(a.stop + 4, n)) for a, n in zip(d.win, (p.ny, p.nx)))
        if out is T:
            out = T.copy()
        out[q] = np.minimum(MW._blur(T[q], EASE).astype(F), np.maximum(p.h0[q] * F(0.97), T[q]))
    return out


def white(p, dt) -> np.ndarray:
    """The patch's foam with what its hulls make: the bow that pushes the water away, the stern it closes in behind, a little along
    the sides – by how fast she goes through the water there (``BOW`` …: from, over how many m/s, how much)."""
    foam = p.foam
    if p.foam_gain <= 0:
        return foam
    for thing, d in p.marks:
        if isinstance(thing, Push):                             # a propeller's water boils white where it comes up
            if foam is p.foam:
                foam = foam.copy()
            f = foam[d.win]
            boil = np.clip(d.drag * thing.wide * 1.4, 0, 1) * F(min(d.speed / 4, 1) * min(dt * 4 * p.foam_gain, 1))
            foam[d.win] = np.clip(f + boil * (1 - f), 0, 1) * (1 - p.lead[d.win]) * (p.h[d.win] > MW.THIN)
            continue
        if not getattr(thing, "hull", False) or d.speed <= 0.3 or not d.cover.any():
            continue
        q = tuple(slice(max(a.start - 2, 0), min(a.stop + 2, n)) for a, n in zip(d.win, (p.ny, p.nx)))
        grow = [(a.start - b.start, b.stop - a.stop) for a, b in zip(d.win, q)]
        C, vx, vy = np.pad(d.cover, grow), np.pad(d.vx * d.cover, grow), np.pad(d.vy * d.cover, grow)
        S = lambda A: MW._blur(A, 1.0).astype(F)                                     # noqa: E731
        c = S(C)
        near = np.maximum(c, F(1e-4))
        wx, wy = S(vx) / near - p.uc[q], S(vy) / near - p.vc[q]
        gx, gy = np.zeros_like(c), np.zeros_like(c)
        gx[:, 1:-1], gy[1:-1] = c[:, 2:] - c[:, :-2], c[2:] - c[:-2]
        n = np.maximum(np.hypot(gx, gy), F(1e-3))
        hit = -(wx * gx + wy * gy) / n                          # > 0: she comes at this water, < 0: she leaves it behind
        left = ((S(vx) / near - p.u0c[q]) * gx + (S(vy) / near - p.v0c[q]) * gy) / n        # (the water in her wake runs after her)
        along = np.sqrt(np.maximum(wx * wx + wy * wy - hit * hit, 0))
        beside = (c > 0.02) & (C < 0.6) & (p.h[q] > MW.THIN) & (n > 0.02)
        rate = sum(np.clip((v - a) / b, 0, 1) * w for v, (a, b, w) in ((hit, BOW), (left, STERN), (along, SIDE)))
        f = foam[q]
        rate = np.clip(rate * np.clip(c * 4, 0, 1), 0, 1) * beside * F(min(p.foam_gain, 1.3))
        if foam is p.foam:
            foam = foam.copy()
        foam[q] = np.maximum(f, f + (rate - f) * F(min(dt * 9, 1))) * (1 - p.lead[q])        # (as white as it breaks there, no more)
    return foam


def sink(patch, pic: dict, moves: bool = False) -> None:
    """Inside a hull the drawn water lies under her bottom: none stands in an open barge's hold. ``moves``: the drawn corners just inside
    her skin are put onto it (``pic["move"]``, m), so the water ends at her side and does not reach through a thin one."""
    if moves:
        pic["move"] = np.zeros((*pic["z"].shape, 2), F)
    for win in patch.hulls[1]:
        q = (slice(win[0].start, win[0].stop + 1), slice(win[1].start, win[1].stop + 1))
        # (the sea's picture counts from the sea as it is drawn, a river's from the world's 0: ``core/wading.SeaPatch.picture``)
        app = patch.app[win] - patch.drawn[win] if hasattr(patch, "drawn") else patch.app[win]
        T, app = np.pad(patch.T[win], 1), np.pad(app, 1, mode="edge")
        deep = np.maximum.reduce([T[:-1, :-1], T[1:, :-1], T[:-1, 1:], T[1:, 1:]])
        z = pic["z"][q]
        if not moves:
            a = np.pad(patch.cover[win] > 0.97, 1)
            inside = a[:-1, :-1] & a[1:, :-1] & a[:-1, 1:] & a[1:, 1:]
            pic["z"][q] = np.where(inside, np.minimum(z, app[1:, 1:] - F(1.3) * deep - F(0.05)), z)
            continue
        c = np.pad(np.clip(patch.cover[win], 0, 1), 1)                       # how far a corner lies inside her, from the shares of
        a, b, d, e = c[:-1, :-1], c[:-1, 1:], c[1:, :-1], c[1:, 1:]          # the four cells round it that she covers
        s = (a + b + d + e) / 4 - F(0.5)                                     # (x 2 cells: 0 at her skin, 0.5 a cell or more inside)
        out = np.pad(s <= 0, 1, constant_values=True)
        near = np.zeros(s.shape, bool)
        for y in (0, 1, 2):
            for x in (0, 1, 2):
                near |= out[y:y + s.shape[0], x:x + s.shape[1]]
        inside = s > 0
        gx, gy = (b + e - a - d) / 2, (d + e - a - b) / 2
        g = np.hypot(gx, gy)
        rim = inside & near & (g > 0.05)
        go = np.where(rim, np.maximum(2 * s * patch.dx - F(0.04), 0) / np.maximum(g, F(0.05)), 0)
        pic["move"][q] = np.where(rim[..., None], -np.stack([gx * go, gy * go], -1), pic["move"][q])
        pic["z"][q] = np.where(inside & ~rim, np.minimum(z, app[1:, 1:] - F(1.3) * deep - F(0.05)), z)


# ---------------------------------------------------------------------------------------------------- harbour or open sea

@dataclass
class Place:
    """What the rule looks at: her ``length`` and ``draught``, her horizontal ``speed`` (m/s), water ``depth`` and distance to
    the nearest dry ``wall`` (m, inf = none) at one point of her way."""
    length: float
    draught: float
    speed: float
    depth: float
    wall: float


def harbour(p: Place) -> tuple[bool, str]:
    """Where the harbour is preferred if a wake is available. A stopped ship stays local. A slow
    ship stays local in shallow water or within a ship length of land."""
    if p.speed < UNDER_WAY:
        return True, ""
    if p.speed > SLOW:
        return False, f"Sails {p.speed * 3.6 / 1.852:.0f} knots: the sea draws her wake itself"
    if p.depth <= SHALLOW * max(p.draught, 0.1) or p.wall <= max(p.length, 10.0):
        return True, ""
    return False, "Open sea: her wake is drawn there already"


def wake_share(places, available, fps):
    """The sea wake's share at every frame. Smooth the local choice over 1.5 s, symmetrically so reversing
    a voyage reverses the answer. Finish returning the wave *before* a stop or a gap in the drive data.
    Padding repeats the end conditions (a film can start with the vessel already under way)."""
    if not places:
        return np.zeros(0)
    can = np.asarray(available, bool) & np.array([p.speed >= UNDER_WAY for p in places])
    prefer = np.array([not harbour(p)[0] for p in places])
    half = max(round(0.75 * fps), 1)
    share = np.convolve(np.pad((can & prefer).astype(float), half, mode="edge"), np.ones(2 * half + 1), "valid")
    share /= 2 * half + 1
    # Distance to a frame with no usable wave, in either direction. A centred average alone
    # would still give the wake half of the bow at the very frame where it disappears.
    i = np.arange(len(places))
    far = len(i) + fps
    left = i - np.maximum.accumulate(np.where(can, -far, i))
    right = np.minimum.accumulate(np.where(can, far, i)[::-1])[::-1] - i
    return np.minimum(share, np.minimum(left, right) / fps)


class HarbourHull(Hull):
    """The sea film's copy of a hull that hands over to a mapped wake. Scale only its own displaced
    water and drag, before the solver combines neighbours. A river sharing the shape keeps the original."""

    def __init__(self, hull, outside):
        self.__dict__.update(vars(hull))
        self.original = hull
        self.outside = outside

    def dip(self, patch, M, M0=None, dt=0.0, crest=0.0, full=None):
        # Patch.k counts from zero, including on a jump. All substeps end in the same picture.
        k = 0 if M0 is None and dt in (0.0, 1e6) else min(max(patch.k + 1, 0), len(self.outside) - 1)
        local = 1.0 - self.outside[k]
        if local <= 0:
            return None
        d = super().dip(patch, M, M0, dt, crest, full)
        if d is not None and local < 1:
            for field in ("T", "lift", "block", "cover", "drag", "pier"):
                setattr(d, field, getattr(d, field) * local)
        return d


__all__ = ["Hull", "HarbourHull", "run_in", "coming", "Push", "Place", "going", "harbour", "wake_share", "hull_cell",
           "window_of", "margin", "paste", "base", "corners"]
