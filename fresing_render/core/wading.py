"""Machines that stand and drive in the sea (task 0874), without Blender. Four things:

* ``Waves`` – the sea as it is drawn, asked at points and a time: how high the water stands, how fast it runs. On a coast
  with the surf of ``core/surf.py`` (task 0842), else the open sea of ``core/sea.py``.
* ``SeaPatch`` – ``moving_water.Patch`` in that sea: the app's water it is held to is no still river but the sea's own waves,
  another height and another speed at every picture. So a leg stands in real waves, they run up against it, and a wake goes to
  and fro. What is drawn is the **difference** to the sea without the machine (``picture()["z"]``): 0 at the border, so the
  scene adds it to the waves it draws already and there is no seam.
* ``wet_path`` – how high the water came on a part and how that dries (three numbers and a direction per picture).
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

F = np.float32
G = 9.81
SEA = "sea"                      # the sea's name among the waters (``water.Body.id``)
STEP = 0.8                       # m: the waves are asked at points this far apart and read between them
SHORE = 14.0                     # m of beach beside the water a window may take in (waves run up, a trench goes on)
FAST = 0.8                       # the water of a wave never runs faster than this x the speed of a wave there
WASH = (0.8, 0.25, 3.0)          # foam at a wall: per m/s of the wave there, from this much on, how fast
CALMS = (0.012, 0.35)            # how strongly the patch goes back to the sea by itself: in deep water, on the wet sand


# ------------------------------------------------------------------------------------------------------ the sea as drawn

class Waves:
    """The drawn water. ``sea`` = ``core/sea.Drawn``; ``level`` = its still height (world); ``shore`` = (``surf.Atlas``, the
    sea's rows, the level is the atlas's own) or None; ``moving`` False = the waves stand still."""

    def __init__(self, sea, level: float, shore=None, moving: bool = True):
        self.sea, self.level, self.moving = sea, float(level), bool(moving)
        self.atlas, self.short = None, []
        if shore is not None:
            self.atlas, rows = shore
            self.short = [rows[i] for i in self.atlas.short if rows[i][0] > 0]
        self.F = U.Arrays(self.atlas) if self.atlas is not None else None

    def key(self) -> str:
        m = hashlib.sha1(repr((self.level, self.moving, tuple(self.sea.rows), self.sea.depth, self.sea.current)).encode())
        if self.atlas is not None:
            m.update(self.atlas.tiles.tobytes())
        return m.hexdigest()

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
        x, y = np.asarray(x, float), np.asarray(y, float)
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


# ------------------------------------------------------------------------------------------------------ the sea as a water

def body_of(t, shore):
    """The sea on the terrain ``t`` as one of its waters (``water.Body``), from ``water.shore``; None = no sea there."""
    if t is None or shore is None or not shore.sea.any():
        return None
    ny, nx = shore.sea.shape
    win, wet, surf = W._trim((slice(0, ny), slice(0, nx)), shore.sea, np.full((ny, nx), shore.level))
    return W.Body(SEA, "sea", win, wet, surf, level=float(shore.level))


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
        self._pb = bed[np.ix_(j, i)].astype(float)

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
        z, u, v = (a.astype(F) for a in self.sea.at(self._px, self._py, self.time(k), self._pb))
        if self.still is not None:
            u, v = np.zeros_like(u), np.zeros_like(v)            # (the picture stands still: the water only rises and falls back)
        was, u_was, v_was, app_was = self.s0, self.u0, self.v0, self.app
        self.app = self._spread(z, self._cy, self._cx) + F(self.sea.level)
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
        i = np.clip(((self._px - self.x0) / self.dx).astype(int), 0, self.nx - 1)
        j = np.clip(((self._py - self.y0) / self.dx).astype(int), 0, self.ny - 1)
        self._pb = self.b0[j, i].astype(float)
        return True

    def put(self, d):
        super().put(d)
        self._tide(self.k, False)
        for n in ("h", "u", "v"):
            setattr(self, n, d[n])
        self._middles()

    def key(self) -> str:
        m = hashlib.sha1(repr((self.x0, self.y0, self.dx, self.fps, float(self.n2), self.seed, self.foam_gain,
                               self.spray_gain, self.t0)).encode())
        m.update(self.b_ref.tobytes() + self.sea.key().encode())
        return m.hexdigest()

    def bed(self):
        """The ground now on the cells' corners (world)."""
        return self._corners(self.b0)


THIN = MW.THIN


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
    H = t.h.astype(np.float64)
    if shore.dry_below.any():                                  # (a hollow the sea does not reach stays dry)
        H = np.where(shore.dry_below, np.maximum(H, shore.level + 0.05), H)
    p = SeaPatch(x0, y0, dx, MW._on_mesh(H, X0, Y0, s, XC, YC), waves, **kw)
    p.water_id, p.rect = SEA, (x0, y0, x1, y1)
    return p


# ------------------------------------------------------------------------------------------------------ wet and dry

DRIES = 45.0                     # s: the wet edge creeps down to a third in this time once the water is gone
FILM = 150.0                     # s: … and what is left of the film of water fades in this time
EDGE = 0.06                      # m above the water that is wet with it


def wet_path(places, lo, hi, level, fps: float, dries: float = 1.0):
    """How wet a part is, picture by picture. ``places`` (n, 4, 4) its places (not a number: not there), ``lo`` / ``hi`` its own
    box, ``level`` (n,) the water's height at it (world). Returns ``way`` (n, 3) = the world's up in the part's own axes,
    ``high`` (n,) = wet up to here along it, ``low`` (n,) = the water stands here now, ``film`` (n,) 0 … 1 = how wet what is
    above the water still is. In the part's own metres. ``dries`` = times as slow as usual."""
    M = np.asarray(places, float)
    n = len(M)
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    mid, half = 0.5 * (lo + hi), 0.5 * (hi - lo)
    way, high, low, film = np.zeros((n, 3)), np.zeros(n), np.zeros(n), np.zeros(n)
    dt = 1.0 / max(fps, 0.01)
    creep, fade = math.exp(-dt / (DRIES * dries)), math.exp(-dt / (FILM * dries))
    share, wet = -1.0, 0.0                    # the wet edge as a share of the part's height (-1 … 1), the film
    ok = np.isfinite(M[:, 0, 0])
    for k in range(n):
        if not ok[k]:
            if k:
                way[k], high[k], low[k], film[k] = way[k - 1], high[k - 1], low[k - 1], film[k - 1]
            continue
        up = M[k, 2, :3]                      # d(world z) / d(own place)
        size = max(float(np.linalg.norm(up)), 1e-9)
        u = up / size
        reach = max(float(np.abs(u) @ half), 1e-9)
        c = float(u @ mid)
        stands = (float(level[k]) + EDGE - float(M[k, 2, 3])) / size          # the water along ``u``
        s = (stands - c) / reach
        now = min(max(s, -1.05), 1.05)
        if s > -1.0:
            wet = 1.0
        else:
            wet *= fade
        share = now if now >= share else now + (share - now) * creep
        way[k], low[k], film[k] = u, c + s * reach, wet
        high[k] = c + share * reach
    return way, high, low, film


# ------------------------------------------------------------------------------------------------------ how deep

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


def how_deep(places, deck, ground, waves: Waves, minutes: float = 5.0, stops: int = 24, most: int = 6) -> Deep:
    """The way of a machine through the sea, from its shapes only. ``places`` (n, 4, 4) = its places; ``deck`` (m, 3) = points
    of its deck's underside in the same coordinates (or None); ``ground(x, y)`` = the bed (world)."""
    M = np.asarray(places, float)
    M = M[np.isfinite(M[:, 0, 0])]
    if not len(M):
        return Deep(0.0)
    xy = M[:, :2, 3]
    way = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]) if len(M) > 1 else np.zeros(1)
    bed = np.asarray(ground(xy[:, 0], xy[:, 1]), float)
    out = Deep(water=max(float((waves.level - bed).max()), 0.0), way=float(way[-1]), minutes=float(minutes))
    if deck is None or not len(deck):
        return out
    D = np.asarray(deck, float)[:most]
    P = np.einsum("kij,dj->kdi", M[:, :3, :3], D) + M[:, None, :3, 3]
    out.room = float(P[..., 2].min() - waves.level)
    # the places looked at: evenly along the way
    want = np.linspace(0.0, way[-1], min(stops, len(M)))
    ks = np.unique(np.searchsorted(way, want).clip(0, len(M) - 1))
    Q = P[ks]
    B = np.asarray(ground(Q[..., 0].ravel(), Q[..., 1].ravel()), float).reshape(Q.shape[:2])
    wet = B < waves.level - 0.02
    if not wet.any():
        return out
    top = np.full(Q.shape[:2], -np.inf)
    times = np.arange(0.0, 60.0 * minutes, 0.45) if waves.moving else [0.0]
    for t in times:
        top = np.maximum(top, waves.at(Q[..., 0], Q[..., 1], t, B)[0])
    top = np.where(wet, top, -np.inf)
    out.crest = float(max(top.max(), 0.0))
    hit = (top + waves.level >= Q[..., 2]).any(1)
    if hit.any():
        out.touch = float(way[ks[int(np.argmax(hit))]])
    return out


def deep_words(d: Deep, sea: str = "") -> str:
    """One plain line."""
    if d.water <= 0.01:
        return "Stays on dry ground"
    text = f"Deepest water {d.water:.1f} m"
    if d.room is None:
        return text
    if d.room <= 0:
        text += f" · the deck goes {-d.room:.1f} m under water"
    else:
        text += f" · {d.room:.1f} m from the water to the deck"
    if d.touch is not None and d.room > 0:
        text += f" · a wave reaches the deck after {d.touch:.0f} m"
    elif d.touch is None:
        text += f" · no wave reaches it in {d.minutes:.0f} minutes"
    return text
