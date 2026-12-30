"""Machines that stand and drive in the sea (task 0874), without Blender. Four things:

* ``Waves`` – the sea as it is drawn, asked at points and a time: how high the water stands, how fast it runs. On a coast
  with the surf of ``core/surf.py`` (task 0842), else the open sea of ``core/sea.py``.
* ``SeaPatch`` – ``moving_water.Patch`` in that sea: the app's water it is held to is no still river but the sea's own waves,
  another height and another speed at every picture. So a leg stands in real waves, they run up against it, and a wake goes to
  and fro. What is drawn is the **difference** to the sea without the machine (``picture()["z"]``): 0 at the border, so the
  scene adds it to the waves it draws already and there is no seam.
* ``wet_paths`` – how far the water came on a part and how that dries (two numbers and a direction in the part, per picture).
* ``how_deep`` – the deepest water on a way, the room left under a deck, where a wave first touches it.

Looks right; it is no calculation of waves on a structure, of forces, stability or strength."""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass

import numpy as np

from . import moving_water as MW
from . import surf as U
from . import water as W
from .words import plural

F = np.float32
G = 9.81
SEA = "sea"                      # the sea's name among the waters (``water.Body.id``)
STEP = 0.8                       # m: the waves are asked at points this far apart and read between them
SHORE = 14.0                     # m of beach beside the water a window may take in (waves run up, a trench goes on)
FAST = 0.8                       # the water of a wave never runs faster than this x the speed of a wave there
WASH = (0.8, 0.25, 3.0)          # foam at a wall: per m/s of the wave there, from this much on, how fast
SPLASH = 0.05                    # m: a wave's last sheet stands at most so much higher than the swash's own edge
CALMS = (0.012, 0.35)            # how strongly the patch goes back to the sea by itself: in deep water, on the wet sand


# ------------------------------------------------------------------------------------------------------ the sea as drawn

class Waves:
    """The drawn water. ``sea`` = ``core/sea.Drawn``; ``level`` = its still height (world); ``shore`` = (``surf.Atlas``, the
    sea's rows, the level is the atlas's own) or None; ``moving`` False = the waves stand still. ``place`` =
    where the sea's own (0, 0) lies in the world: its rows and its atlas count from there (task 0842c)."""

    def __init__(self, sea, level: float, shore=None, moving: bool = True, place=(0.0, 0.0)):
        self.sea, self.level, self.moving = sea, float(level), bool(moving)
        self.place = (float(place[0]), float(place[1]))
        self.atlas, self.short = None, []
        if shore is not None:
            self.atlas, rows = shore
            self.short = [rows[i] for i in self.atlas.short if rows[i][0] > 0]
        self.F = U.Arrays(self.atlas) if self.atlas is not None else None

    def key(self) -> str:
        m = hashlib.sha1(repr((self.level, self.place, self.moving, tuple(self.sea.rows), self.sea.depth,
                               self.sea.current)).encode())
        if self.atlas is not None:
            m.update(self.atlas.tiles.tobytes())
        return m.hexdigest()

    def most(self) -> float:
        """No wave of the open sea is higher than this over the still level (m): the crests of all its rows at once."""
        return float(sum(abs(r[0]) for r in self.sea.rows))

    def wash(self, x, y):
        """How high over the still level the water can stand on dry ground there (m), at any time: up a beach the most of the
        swash (``surf.drawn``: the set-up, half the swash, the last waves' sheet), 0 out of its reach. Cheap: one look at the maps."""
        if self.atlas is None:
            return np.full(np.shape(x), self.most())
        up, half = self.F.tile(self.atlas.groups + 2, np.asarray(x, float) - self.place[0], np.asarray(y, float) - self.place[1])[:2]
        return np.where(half > 0.0, up + half + SPLASH, 0.0)

    def _open(self, x, y, t, depth):
        """The open sea: height and the mean speed over the depth, so that what flows in is what rises."""
        eta, u, v = np.zeros(x.shape), np.full(x.shape, self.sea.current[0]), np.full(x.shape, self.sea.current[1])
        cx, cy = self.sea.current
        for row in self.sea.rows:
            a, dx, dy, k, ph = row[:5]
            if 2.0 * math.pi / k < 1.0:
                continue
            om = row[5] if len(row) > 5 else math.sqrt(G * k)
            s = a * np.sin(k * (dx * x + dy * y) + ph - om * t)
            eta += s
            q = s * (om - k * (dx * cx + dy * cy)) / (k * depth)
            u += q * dx
            v += q * dy
        return eta, u, v

    def at(self, x, y, t: float, bed):
        """(height over the still level, speed x, speed y) at world points; ``bed`` = the ground there (world)."""
        x, y = np.asarray(x, float) - self.place[0], np.asarray(y, float) - self.place[1]
        b = np.asarray(bed, float) - self.level
        t = float(t) if self.moving else 0.0
        fade = 0.0
        if self.atlas is not None:
            d = U.drawn(self.F, self.atlas, x, y, t, b)
            fade = d["fade"]
        if np.all(np.asarray(fade) > 0.9999):
            eta = u = v = 0.0
        else:
            eta, u, v = self._open(x, y, t, np.maximum(-b, 1.0))
        if self.atlas is None:
            z = eta
        else:
            less = U.Arrays.smooth(d["deep"], 0.05, 1.2) * d["short"]
            s = np.zeros(x.shape)
            for row in self.short:
                a, dx, dy, k, ph = row[:5]
                if 2.0 * math.pi / k >= 1.0:
                    s += a * np.sin(k * (dx * x + dy * y) + ph - row[5] * t)
            h = np.maximum(d["deep"], 0.15)
            setup, _swash, _c, _s = self.F.tile(self.atlas.groups + 2, x, y)
            q = (d["z"] - setup * (1.0 - d["on"])) * self.atlas.omega / (d["k"] * np.maximum(h, 0.3)) * (1.0 - d["on"])
            ux, uy = self.F.tile(self.atlas.groups + 1, x, y)[:2]
            z = fade * (d["z"] + less * s) + (1.0 - fade) * eta
            u, v = fade * q * ux + (1.0 - fade) * u, fade * q * uy + (1.0 - fade) * v
        most = FAST * np.sqrt(G * np.maximum(z - b, 0.0))
        fast = np.hypot(u, v)
        less = np.where(fast > most, most / np.maximum(fast, 1e-9), 1.0) * np.clip((z - b - 0.03) / 0.3, 0.0, 1.0)
        return z, u * less, v * less


    def highest(self, x, y, times, bed):
        """(n,) how high the water comes over the still level at each of the points in all these moments."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        if self.atlas is None:                                    # (the open sea: ``_open``'s sum, all moments at once)
            out = np.full(len(x), -np.inf)
            rows = [r for r in self.sea.rows if 2.0 * math.pi / r[3] >= 1.0]
            if not rows:
                return np.zeros(len(x))
            R = np.array([(r[0], r[1], r[2], r[3], r[4], r[5] if len(r) > 5 else math.sqrt(G * r[3])) for r in rows], float)
            ot = np.asarray(times, float)[:, None] * (R[:, 5] if self.moving else 0.0)
            S, C = -R[:, 0] * np.sin(ot), R[:, 0] * np.cos(ot)
            for a in range(0, len(x), 2048):
                e = slice(a, a + 2048)
                p = R[:, 3, None] * (R[:, 1, None] * x[None, e] + R[:, 2, None] * y[None, e]) + R[:, 4, None]
                out[e] = (C @ np.sin(p) + S @ np.cos(p)).max(0)
            return out
        out = np.full(len(x), -np.inf)
        for t in times:
            out = np.maximum(out, self.at(x, y, t, bed)[0])
        return out


# ------------------------------------------------------------------------------------------------------ the sea as a water

@dataclass
class SeaBody(W.Body):
    """``shore`` = how far past it a window may reach (``moving_water_plan``: a pond's is 1 m)."""
    shore: float = SHORE


def body_of(t, shore, crest: float = 0.0):
    """The sea on the terrain ``t`` as one of its waters, from ``water.shore``; None = no sea there. It reaches as far as its
    waves do: up the beach and ``crest`` m over its still level."""
    if t is None or shore is None or not shore.sea.any():
        return None
    ny, nx = shore.sea.shape
    win, wet, surf = W._trim((slice(0, ny), slice(0, nx)), shore.sea | shore.band, np.full((ny, nx), shore.level + crest))
    return SeaBody(SEA, "sea", win, wet, surf, level=float(shore.level))


class Waters:
    """The terrain's waters with the sea among them: ``bodies``, ``body(id)`` as ``water.Water`` has them."""

    def __init__(self, own, sea):
        self.own, self.sea = own, sea
        self.bodies = [*(own.bodies if own is not None else ()), *(() if sea is None else (sea,))]
        self.version = getattr(own, "version", 0)

    def body(self, bid: str):
        return next((b for b in self.bodies if b.id == bid), None)


class SeaPatch(MW.Patch):
    """The sea in one window. ``waves`` (``Waves``), ``t0`` = the film's time at its first picture (s). Always worked out by
    the processor. ``picture()["z"]`` = how much higher the water stands than the sea without anything in it."""

    def __init__(self, x0, y0, dx, bed, waves: Waves, t0: float = 0.0, **kw):
        self.sea, self.t0, self.still = waves, float(t0), None
        bed = np.asarray(bed, F)
        self._grid(x0, y0, dx, *bed.shape, bed)
        super().__init__(x0, y0, dx, bed, np.full(bed.shape, waves.level), edge=np.zeros((bed.shape[0] + 1, bed.shape[1] + 1)), **kw)
        shallow = np.clip(1.0 - (waves.level - self.b0) / 0.6, 0.0, 1.0).astype(F)
        self.lead = np.maximum(self.ring, F(CALMS[0]) + F(CALMS[1] - CALMS[0]) * shallow)
        self._tide(0, False)
        self._reset()

    # ---- the background

    def _hold(self):
        """(The background is another one at every picture: ``_tide``.)"""

    def _grid(self, x0, y0, dx, ny, nx, bed):
        """The coarse points the waves are asked at, and how the cells read between them."""
        def line(n):
            m = max(int(math.ceil(n * dx / STEP)), 1) + 1
            at = np.linspace(0.0, n * dx, m)

            def read(p):
                q = np.clip(p / (n * dx) * (m - 1), 0, m - 1 - 1e-6)
                i = q.astype(np.int64)
                return i, (q - i).astype(F)
            return at, read((np.arange(n) + 0.5) * dx), read(np.arange(n + 1) * dx)
        ax, self._cx, self._ex = line(nx)
        ay, self._cy, self._ey = line(ny)
        self._px, self._py = np.meshgrid(x0 + ax, y0 + ay)
        i = np.clip((ax / dx).astype(int), 0, nx - 1)
        j = np.clip((ay / dx).astype(int), 0, ny - 1)
        self._pb = self._pb0 = bed[np.ix_(j, i)].astype(float)      # the ground there now, and as the sea is drawn over it

    @staticmethod
    def _spread(C, rows, cols):
        (i, f), (j, g) = cols, rows
        A = C[:, i] * (1 - f) + C[:, i + 1] * f
        g = g[:, None]
        return A[j] * (1 - g) + A[j + 1] * g

    def time(self, k: int) -> float:
        return self.still if self.still is not None else self.t0 + k / self.fps

    def _tide(self, k: int, move: bool) -> None:
        """The sea of picture ``k`` becomes the water this patch is held to. ``move``: the water in it goes along with it."""
        self._pt = self._pb                                      # (the ground this picture's sea was asked over: ``put``)
        z, u, v = (a.astype(F) for a in self.sea.at(self._px, self._py, self.time(k), self._pb))
        if self.still is not None:
            u, v = np.zeros_like(u), np.zeros_like(v)            # (the picture stands still: the water only rises and falls back)
        was, u_was, v_was, app_was = self.s0, self.u0, self.v0, self.app
        self.app = self._spread(z, self._cy, self._cx) + F(self.sea.level)
        self.drawn = self.app
        if self._pb is not self._pb0:                            # (the sea's own picture knows nothing of a trench)
            z = self.sea.at(self._px, self._py, self.time(k), self._pb0)[0].astype(F)
            self.drawn = self._spread(z, self._cy, self._cx) + F(self.sea.level)
        self.rise = (self.app - app_was) * F(self.fps) if move else np.zeros_like(self.app)
        self.s0 = np.maximum(self.app, self.b0)
        self.h0 = self.s0 - self.b0
        self.u0, self.v0 = self._spread(u, self._cy, self._ex), self._spread(v, self._ey, self._cx)
        self.u0[:, 1:-1] *= np.minimum(self.h0[:, 1:], self.h0[:, :-1]) > THIN
        self.v0[1:-1] *= np.minimum(self.h0[1:], self.h0[:-1]) > THIN
        self.u0c = F(.5) * (self.u0[:, 1:] + self.u0[:, :-1])
        self.v0c = F(.5) * (self.v0[1:] + self.v0[:-1])
        self._bounds()
        self._dips = {}
        self._k = k
        if move:
            less = 1 - F(MW.FULL) * self.al
            self.h = np.maximum(self.h + (np.maximum(self.s0 - self.B, 0) - np.maximum(was - self.B, 0)) * less, 0)
            self.u = (self.u + (self.u0 - u_was)) * (self.u != 0) + self.u0 * (self.u == 0) * (u_was == 0)
            self.v = (self.v + (self.v0 - v_was)) * (self.v != 0) + self.v0 * (self.v == 0) * (v_was == 0)
        # what must be added so that this water by itself stays as it is, as in ``Patch._hold``
        keep = self.h, self.u, self.v, self.B
        self.h, self.u, self.v, self.B = self.h0, self.u0, self.v0, self.b0
        self.fh, self.fu, self.fv = np.zeros_like(self.h0), np.zeros_like(self.u0), np.zeros_like(self.v0)
        dt = min(self._dt(), 0.01)
        h, u, v = self._step(dt)
        self.h, self.u, self.v, self.B = keep
        self.fh = (self.h0 - h) / F(dt)
        self.fu = np.clip((self.u0 - u) / F(dt), -30, 30)
        self.fv = np.clip((self.v0 - v) / F(dt), -30, 30)

    def _foam_drift(self, dt, new):
        """The river's rules, and a rim of foam where the waves wash up and down against what stands in them."""
        super()._foam_drift(dt, new)
        if self.awake and self.al.any():
            by = np.clip(MW._blur(self.al, 1.0).astype(F) * 3 - self.al * 2, 0, 1) * (self.Tw <= 0.02) * (self.h > THIN)
            wash = np.hypot(self.u0c, self.v0c) + np.abs(self.rise)
            wash = np.clip(wash * F(WASH[0]) - F(WASH[1]), 0, 1)
            self.foam = np.clip(self.foam + by * wash * (1 - self.foam) * F(dt * WASH[2] * self.foam_gain), 0, 1) * (1 - self.ring)

    # ---- what the film and the scene call

    def hold_time(self, t: float | None) -> None:
        """By hand: the picture stands still at time ``t``; None = the film's own time again."""
        self.still = None if t is None else float(t)

    def start(self, things=()):
        self._tide(0, False)
        super().start(things)
        return self

    def frame(self, things=(), bed=None, cloud=None, spray=True):
        self._tide(self.k + 1, self.awake)
        if not self.awake:
            self.h, self.u, self.v = self.h0.copy(), self.u0.copy(), self.v0.copy()
            self.B = self.b0.copy()
        return super().frame(things, bed, cloud, spray)

    def ground(self, bed):
        """The ground changed: here the sea is right there, so the trench fills as fast as the water runs in."""
        if not super().ground(bed):
            return False
        self._pb = self._under()
        return True

    def _under(self):
        if np.array_equal(self.b0, self.b_ref):
            return self._pb0
        i = np.clip(((self._px - self.x0) / self.dx).astype(int), 0, self.nx - 1)
        j = np.clip(((self._py - self.y0) / self.dx).astype(int), 0, self.ny - 1)
        return self.b0[j, i].astype(float)

    def state(self) -> dict:
        return {**super().state(), "under": self._pt}

    def put(self, d):
        """The state kept after a picture. Its sea was asked over the ground of the picture BEFORE (a tool that digs changes the
        ground within the picture): asked over the same again, else a jump shows another water than playing."""
        super().put(d)
        self._pb = d["under"]
        self._tide(self.k, False)
        self._pb = self._under()
        for n in ("h", "u", "v"):
            setattr(self, n, d[n])
        self._middles()

    def key(self) -> str:
        m = hashlib.sha1(repr((self.x0, self.y0, self.dx, self.fps, float(self.n2), self.seed, self.foam_gain,
                               self.spray_gain, self.t0)).encode())
        m.update(self.b_ref.tobytes() + self.sea.key().encode())
        return m.hexdigest()

    def picture(self) -> dict:
        """As ``Patch.picture``; ``z`` = metres over the sea as it is drawn, ``deeper`` = how much more water there is under it
        than the sea's own picture thinks (m), ``slope`` (…, 2) = how ``z`` leans."""
        p = super().picture()
        if self.drawn is not self.app:
            more = (self.app - self.drawn) * self.show
            # a heap that stands out of the water carries no skin of water: the sea goes on under it as it was drawn
            out = (self.h0 <= DRY) & (self.h <= DRY) & (self.b0 > self.b_ref)
            d = self._corners(np.where(out, np.minimum(more, 0), more))
            d[0], d[-1], d[:, 0], d[:, -1] = 0, 0, 0, 0
            p["z"] = p["z"] + d
        z = p["z"]
        p["deeper"] = z if self._pb is self._pb0 else z + self._corners(self.b_ref - self.b0)
        gx, gy = np.zeros_like(z), np.zeros_like(z)
        gx[:, 1:-1], gy[1:-1] = (z[:, 2:] - z[:, :-2]) / F(2 * self.dx), (z[2:] - z[:-2]) / F(2 * self.dx)
        p["slope"] = np.clip(np.stack([gx, gy], -1), -1.2, 1.2)
        return p


THIN = MW.THIN
DRY = 0.004                      # m: less water than this on a heap is not drawn (as ``Patch.surface``)


def raised(t, shore) -> np.ndarray:
    """The terrain's heights for the sea: a hollow it does not reach stays dry (its ground counts as just above the sea)."""
    H = t.h.astype(np.float64)
    return np.where(shore.dry_below, np.maximum(H, shore.level + 0.05), H) if shore.dry_below.any() else H


def lay(t, shore, waves: Waves, rect, dx: float, **kw) -> SeaPatch:
    """The sea's patch over the window ``rect`` on the terrain's own grid lines (as ``moving_water.lay``)."""
    s = float(t.step)
    dx = s / max(int(round(s / dx)), 1)
    X0, Y0, X1, Y1 = t.rect
    line = lambda v, o, top: min(max(o + round((v - o) / s) * s, o), top)          # noqa: E731
    x0, y0, x1, y1 = line(rect[0], X0, X1), line(rect[1], Y0, Y1), line(rect[2], X0, X1), line(rect[3], Y0, Y1)
    nx, ny = int(round((x1 - x0) / dx)), int(round((y1 - y0) / dx))
    if nx < 4 or ny < 4:
        raise W.WaterError("The sea: the window for moving water lies outside the ground or is too small")
    XC, YC = np.meshgrid(x0 + (np.arange(nx) + 0.5) * dx, y0 + (np.arange(ny) + 0.5) * dx)
    H = raised(t, shore)
    p = SeaPatch(x0, y0, dx, MW._on_mesh(H, X0, Y0, s, XC, YC), waves, **kw)
    p.water_id, p.rect = SEA, (x0, y0, x1, y1)
    return p


# ------------------------------------------------------------------------------------------------------ wet and dry

DRIES = 45.0                     # s: the wet edge creeps down to a third in this time once the water is gone
FILM = 150.0                     # s: … and what is left of the film of water fades in this time
EDGE = 0.06                      # m above the water that is wet with it


GROWS = 2.0                      # s: a part that went in turned round is wet all over after this time in the water
NEAR = 0.9                       # its water line follows the water at once while it leans no further than this (cosine) from before


def _cap(u, d, e, half):
    """The highest ``u . x`` among the places x of a box (``half`` (m, 3), round its middle) with ``d . x <= e``; -1e9 where
    there is none (m,)."""
    x = np.where(u >= 0, half, -half)
    top, over = (u * x).sum(1), (d * x).sum(1) - e
    most = 2.0 * half * np.maximum(d * np.sign(np.where(u == 0, d, u)), 0.0)       # what each axis can take off ``d . x`` …
    rate = np.abs(u) / np.maximum(np.abs(d), 1e-12)                              # … and what each metre of it costs
    order = np.argsort(rate, axis=1)
    over = np.maximum(over, 0.0)
    for i in range(3):
        k = order[:, i:i + 1]
        take = np.minimum(over, np.take_along_axis(most, k, 1)[:, 0])
        top, over = top - take * np.take_along_axis(rate, k, 1)[:, 0], over - take
    return np.where(over > 1e-9, -1e9, top)


def wet_paths(places, lo, hi, level, dt: float, dries: float = 1.0) -> tuple:
    """How wet parts are, picture by picture, all at once. ``places`` (n, p, 4, 4) their places (not a number: not there), ``lo``
    / ``hi`` (p, 3) their own boxes, ``level`` (n, p) the water's height at them (world; not a number: no water), ``dt`` = seconds
    between pictures. Returns ``high`` (n, p), ``way`` (n, p, 3) and ``film`` (n, p): wet is every place x of the part (its own
    coordinates) with ``way . x <= high``, and ``film`` 0 … 1 = how wet it still is. The mark belongs to the part: out of the water
    it turns with it (``way`` stays) and creeps back along itself. ``dries`` = times as slow as usual. A part that never touched
    the water: ``film`` 0 all the way.

    In the water the mark follows the water line. A part that goes in with another side down has two wet ends, which one line
    cannot say: it gets wet all over within ``GROWS`` seconds (a wheel, a link that turns under water), then dries down to the
    water it stands in."""
    M = np.asarray(places, float)
    n, m = M.shape[:2]
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    mid, half = 0.5 * (lo + hi), np.maximum(0.5 * (hi - lo), 1e-6)
    level = np.where(np.isfinite(level), level, -1e9)
    dries = max(float(dries), 1e-3)
    creep, fade = math.exp(-dt / (DRIES * dries)), math.exp(-dt / (FILM * dries))
    high, way, film = np.zeros((n, m)), np.zeros((n, m, 3)), np.zeros((n, m))
    way[..., 2] = 1.0
    ok = np.isfinite(M[:, :, :3]).all((2, 3))

    def reach(d, half=half):
        return np.maximum((np.abs(d) * half).sum(1), 1e-9)
    d, e, wet = np.tile([0.0, 0.0, 1.0], (m, 1)), np.full(m, -np.inf), np.zeros(m)       # the mark (round the box's middle), the film
    for k in range(n):
        here = ok[k]
        row = np.where(here[:, None], M[k, :, 2, :3], [0.0, 0.0, 1.0])                 # d(world z) / d(own place)
        size = np.maximum(np.linalg.norm(row, axis=1), 1e-9)
        u = row / size[:, None]
        r = reach(u)
        t = (level[k] + EDGE - np.where(here, M[k, :, 2, 3], 0.0)) / size - (u * mid).sum(1)          # the water line now
        t = np.clip(t, -1.05 * r, 1.05 * r)
        touch = here & (t > -r)
        # out of the water: the mark creeps back along itself
        rd = reach(d)
        old = np.maximum(e, -1.05 * rd)
        dry = -1.05 * rd + (old + 1.05 * rd) * creep
        d2, e2 = d.copy(), dry.copy()
        # in it: at once the water's own line where that takes in what was wet; else …
        new = touch & ((wet <= 0.05) | (_cap(u, d, dry, half) <= t + 1e-6))
        d2[new], e2[new] = u[new], t[new]
        lean = (d * u).sum(1)
        k_ = np.flatnonzero(touch & ~new)
        if len(k_):
            uu, dd, tt, hh, oo = u[k_], d[k_], t[k_], half[k_], old[k_]
            # … it turns towards the water's line while it dries down to it, and never lies under it
            turns = lean[k_] > 0.0
            q = np.where(turns[:, None], uu + (dd - uu) * creep, dd)
            long = np.linalg.norm(q, axis=1)
            q = q / long[:, None]
            c = np.where(turns, (tt + (oo - tt) * creep) / long, oo)
            rq = reach(q, hh)
            need = np.where(turns, _cap(q, uu, tt, hh), 1.05 * rq)
            slow = lean[k_] < NEAR
            grown = np.where(slow, np.minimum(need, c + 2.1 * rq * dt / GROWS), need)
            c = np.maximum(c, grown)
            full = slow & (c >= rq * (1.0 - 1e-9))                      # wet all over: from here on along the water's own line
            d2[k_] = np.where(full[:, None], uu, q)
            e2[k_] = np.where(full, 1.05 * r[k_], c)
        d, e = np.where(here[:, None], d2, d), np.where(here, e2, e)
        wet = np.where(here, np.where(touch, 1.0, wet * fade), wet)
        # (never wet yet: a line under it that goes with the water's)
        never = here & (wet <= 0.0)
        d[never], e[never] = u[never], -1.05 * r[never]
        high[k], way[k], film[k] = np.where(np.isfinite(e), e, -1.05 * reach(d)) + (d * mid).sum(1), d, wet
    return high, way, film


# ------------------------------------------------------------------------------------------------------ how deep

PLACES = 64                      # places of the way looked at in one go


@dataclass
class Deep:
    """``water`` = the deepest still water on the way (m); ``room`` = the least room between deck and still water (m, under 0:
    the deck is under water), None without a deck; ``touch`` = metres along the way where a wave first reaches the deck (None:
    none does); ``crest`` = the highest a wave came over the still level on the way (m); ``minutes`` = how long was looked."""
    water: float
    room: float | None = None
    touch: float | None = None
    crest: float = 0.0
    minutes: float = 0.0
    way: float = 0.0


def how_deep(places, deck, ground, waves: Waves, minutes: float = 5.0, stops: int = 24, most: int = 9,
             feet=None, strand=None) -> Deep:
    """The way of a machine through the sea, from its shapes only. ``places`` (n, 4, 4) = its places; ``deck`` (m, 3) = points
    of its deck's underside in the same coordinates (or None); ``ground(x, y)`` = the bed (world); ``feet`` (m, 3) =
    where it stands, in the same coordinates (its deepest foot counts; None: its own middle). Ground over the still water
    counts for the deck too while a wave of these minutes lies on it (task 0963); ``strand(x, y)`` -> where the sea can run up
    to (False: low ground behind a dune), None: everywhere."""
    M = np.asarray(places, float)
    M = M[np.isfinite(M).all((1, 2))]
    if not len(M):
        return Deep(0.0)
    xy = M[:, :2, 3]
    way = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]) if len(M) > 1 else np.zeros(1)
    U = np.zeros((1, 3)) if feet is None or not len(feet) else np.asarray(feet, float)
    U = np.einsum("kij,dj->kdi", M[:, :3, :3], U) + M[:, None, :3, 3]
    bed = np.asarray(ground(U[..., 0].ravel(), U[..., 1].ravel()), float)
    out = Deep(water=max(float((waves.level - bed).max()), 0.0), way=float(way[-1]), minutes=float(minutes))
    if deck is None or not len(deck):
        return out
    D = np.asarray(deck, float)[:most]
    P = np.einsum("kij,dj->kdi", M[:, :3, :3], D) + M[:, None, :3, 3]
    out.room = float(P[..., 2].min() - waves.level)
    B = np.asarray(ground(P[..., 0].ravel(), P[..., 1].ravel()), float).reshape(P.shape[:2])
    # what lies higher than any wave of this sea can come (all its rows at once, and as much again on the beach) is not asked
    near = (B < waves.level - 0.02) & (P[..., 2] < waves.level + 2.0 * waves.most())
    # … and up the beach only the strip a wave can run over, and there only what hangs lower than its water
    low = np.flatnonzero((B >= waves.level - 0.02) & (np.maximum(B, P[..., 2]) < waves.level + 2.0 * waves.most() + 1.0))
    if len(low):
        x, y, top = P[..., 0].ravel()[low], P[..., 1].ravel()[low], np.maximum(B, P[..., 2]).ravel()[low]
        on = top < waves.level + np.maximum(waves.wash(x, y), 0.0)
        if strand is not None and on.any():
            on[on] = strand(x[on], y[on])
        near.ravel()[low[on]] = True
    times = np.arange(0.0, 60.0 * minutes, 0.45) if waves.moving else np.zeros(1)
    if not near.any() or not len(times):
        return out

    def look(ks):
        """The first of the places ``ks`` where a wave reaches the deck, or None."""
        ks = ks[near[ks].any(1)]
        if not len(ks):
            return None
        at = near[ks]
        Q = P[ks]
        high = waves.highest(Q[..., 0][at], Q[..., 1][at], times, B[ks][at])
        wet = high + waves.level > B[ks][at]                      # (else the ground there stays dry: no water to touch it)
        if wet.any():
            out.crest = max(out.crest, float(high[wet].max()))
        hit = np.zeros(at.shape, bool)
        hit[at] = wet & (high + waves.level >= Q[..., 2][at])
        hit = np.flatnonzero(hit.any(1))
        return int(ks[hit[0]]) if len(hit) else None
    # a few places evenly along the way, then every one before the first that is reached: a short dip counts too
    first = look(np.unique(np.searchsorted(way, np.linspace(0.0, way[-1], min(stops, len(M)))).clip(0, len(M) - 1)))
    end = len(M) if first is None else first
    for a in range(0, end, PLACES):
        got = look(np.arange(a, min(a + PLACES, end)))
        if got is not None:
            first = got
            break
    if first is not None:
        out.touch = float(way[first])
    return out


def deep_words(d: Deep, sea: str = "") -> str:
    """One plain line."""
    if d.water <= 0.01:
        return "Stays on dry ground" if d.touch is None else \
            f"Stays out of the still water · a wave reaches the deck after {d.touch:.0f} m"
    text = f"Deepest water {d.water:.1f} m"
    if d.room is None:
        return text
    if d.room <= 0:
        text += f" · the deck goes {-d.room:.1f} m under water"
    else:
        text += f" · {d.room:.1f} m from the water to the deck"
    if d.minutes <= 0:
        return text
    if d.touch is not None:
        text += f" · a wave reaches the deck after {d.touch:.0f} m"
    elif d.room > 0:
        text += f" · no wave reaches it in {plural(max(round(d.minutes), 1), 'minute')}"
    return text
