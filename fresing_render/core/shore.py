"""Waves on a shore (task 0842a): how the sea's waves turn, grow and break on the ground beside it. No Blender.

The sea is ``core/sea.Spec``'s rows of sines, the ground ``core/terrain.py``'s heights, the still level and the
shoreline ``core/water.shore``'s – nothing here keeps a sea level of its own. The hand-over note is
``tasks/0842/SHORE-API.md``; the study is ``tasks/0597/shore/``.

**What comes out** (``Maps``, made once, read by 0842b while the sea moves – pictures, no Python per frame): the rows of
the sea are put into a few **groups** of about one period and direction; each group has four maps over the ground and an
``APRON`` round it:

* ``dphi`` – the phase so far minus the open sea's own plane k (d . x): 0 where the water is as deep as the open sea;
* ``K`` – the wave's height over its height in the open sea (shoaling x refraction x what gets round an obstacle);
* ``tau``, ``turn`` – how ``dphi`` changes with the wave's frequency and its direction, so each row of the group gets its
  own phase: ``dphi + dw tau + da turn`` (``Maps.row_dw`` / ``row_da``).

Then for the whole coast: ``sat`` (the share of the height left after breaking), ``white`` (white water), ``setup`` /
``swash`` / ``r2`` (run-up) and ``fade`` (1 on the ground, 0 at the apron's outer edge: there the open sea goes on).
A row is drawn as ``amp K sat sin(k (d . x) + dphi + dw tau + da turn + phase - omega t)``.

**How.** Rays: along a ray dx/ds = cos a, dy/ds = sin a, da/ds = (sin a c_x - cos a c_y) / c, dPhi/ds = k, with
omega^2 = g k tanh(k h) and omega the row's frequency **in the water** (the current taken out: a row's own omega holds
it). Between neighbouring rays the energy flux stays the same: K = sqrt(cg0 / cg) sqrt(b0 / b). They start on one wave
crest in open water. Where the ground ends the coast is taken to go on as it is for ``COAST_ON`` metres sideways and to
fall away seaward (``Ground``), so a wave along the shore, at any angle, has somewhere to come from.

**Behind an island or a breakwater** (``_go_round``) a fan of rays starts at each end of the obstacle and carries the
wave round it; its height is Fresnel's knife edge (Sommerfeld's / Penney & Price's for a breakwater, without its
wiggles on the lit side), with the detour's own phase as argument; the two ends of one obstacle add up. Where nothing
gets to, waves as the wind makes them anew from that shore on (JONSWAP's fetch law) are left – also for waves that
come from the land. Where two wave trains cross, the first one counts (one phase per point and group).

**Breaking**: Baldock et al. 1998's share of breaking waves and energy loss along the main group's rays, never above
``HS_MAX_H`` x the depth; behind a bar the waves go on smaller. **Run-up**: ``water.runup`` (Stockdon et al. 2006) per
metre of shore from the waves that get there and the beach's own slope.

Units: metres, seconds, radians; maps are ``[row = y, column = x]`` float32, row 0 = south.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from dataclasses import dataclass, field

import numpy as np

from . import sea as S
from . import terrain as T
from . import water as W

VERSION = 1             # raise it when the same input gives other maps (it is part of ``key``)
G = S.G
APRON = 64.0            # m round the ground over which the shore's waves become the open sea's
COAST_ON = 1000.0       # m: past the ground's sides the coast goes on as it is this far
MAP_N = 320             # about this many map points along the longer side at most
MAP_STEPS = (2.0, 4.0, 8.0, 16.0, 32.0)
L_MIN = 20.0            # m: shorter waves (in deep water) get no phase of their own (they feel the bottom late)
FEEL = 0.9              # a wave feels nothing deeper than this x its deep-water length (tanh = 0.99998)
H_STOP = 0.05           # m: a ray ends where the water is this shallow
B_MIN = 0.25            # neighbouring rays may close up to this share of their distance (refraction at most x 2)
SMOOTH = 8.0            # m: the sea's bed is smoothed this far for the rays (not beside dry ground)
GROUPS = 12             # groups of rows with maps at most
GROUP_T, GROUP_A = 0.12, math.radians(12.0)     # what counts as "alike" in ln(period) and in direction
PHASE_TOL = 0.6         # rad: arrivals this close to the first are one wave
TIP_RUN = 30.0          # m a ray must run on past where its neighbour hit land: the end of an obstacle
MAX_TIPS = 10           # ends of obstacles followed per group at most (the longest shadows) …
TIPS = 48               # … and over all groups together, shared by their energy
NEAR = 3                # rays on each side the distance between rays is read over
FAN = 1201              # rays of a fan round an obstacle's end at most
GAMMA = 0.73            # breaker height / depth of single waves (Battjes & Stive 1985's mean; SWAN's default)
HS_MAX_H = 0.78         # Hs is never more than this x the depth (0597's rule)
STEEP = 0.2             # steepest beach the run-up formula is asked for: made for beaches, it grows without end on walls
WHITE_RUN = 25.0        # m: white water thins out over this distance once the waves stop breaking
BLOCK = 16.0            # m: what a group of rays has seen of the ground is kept in blocks of this size
DRY = -1.0              # dry ground higher than 1 m over the level counts as 1 m
BEACH_REACH = 60.0      # m: phase and run-up are carried this far up the dry beach


class ShoreError(T.TerrainError):
    """An input no maps can be made from, in plain words."""


# --------------------------------------------------------------------------------------------------- the waves

def _kh(q):
    """kh of q = omega^2 h / g (kh tanh kh = q): Eckart's guess, then Newton."""
    q = np.maximum(np.asarray(q, float), 1e-14)
    kh = q / np.sqrt(np.tanh(q))
    for _ in range(5):
        th = np.tanh(kh)
        kh = kh - (kh * th - q) / (th + kh * (1.0 - th * th))
    return kh


def speeds(omega, h):
    """(k, c, cg, dc/dh) of waves of frequency ``omega`` (rad/s in the water) in water ``h`` m deep."""
    h = np.maximum(np.asarray(h, float), 1e-6)
    q = omega * omega * h / G
    kh = _kh(q)
    th = np.tanh(kh)
    k = kh / h
    c = omega / k
    kh2 = np.minimum(2.0 * kh, 700.0)
    cg = 0.5 * c * (1.0 + kh2 / np.sinh(kh2))
    dkh = 1.0 / (th + kh * (1.0 - th * th))
    return k, c, cg, omega * (kh - q * dkh) / (kh * kh)


class _Table:
    """k, 1/cg and (dc/dh)/c of one wave against sqrt(depth): two look-ups instead of a Newton at every step. Deeper
    than ``cap`` the wave is the open sea's exactly (and feels no slope)."""
    N = 4096

    def __init__(self, omega: float, k_ref: float, open_depth: float):
        L0 = 2.0 * math.pi * G / omega ** 2
        self.cap = min(open_depth, FEEL * L0) if open_depth > 0 else FEEL * L0
        u = np.linspace(0.0, 1.0, self.N + 1)
        u[0] = 0.25 / self.N
        k, c, cg, dc = speeds(omega, self.cap * u * u)
        self.cg_ref = float(cg[-1])
        k[-1] = k_ref
        self.f = np.stack([k, 1.0 / cg, dc / c], 1)
        self.d = np.vstack([np.diff(self.f, axis=0), np.zeros((1, 3))])

    def __call__(self, h):
        u = np.sqrt(np.clip(h / self.cap, 0.0, 1.0)) * self.N
        i = u.astype(np.int64)
        out = np.take(self.f, i, 0) + np.take(self.d, i, 0) * (u - i)[:, None]
        return out[:, 0], out[:, 1], np.where(h < self.cap, out[:, 2], 0.0)


@dataclass
class Rows:
    """The sea's rows as arrays; ``wave`` = the frequency in the water (``omega`` holds the current)."""
    amp: np.ndarray
    dx: np.ndarray
    dy: np.ndarray
    k: np.ndarray
    phase: np.ndarray
    omega: np.ndarray
    wave: np.ndarray
    angle: np.ndarray

    def __len__(self):
        return len(self.amp)


def rows_of(spec: S.Spec) -> Rows:
    r = np.array(S.drawn(spec).rows, float).reshape(-1, 6)
    a, dx, dy, k, ph, om = r.T
    return Rows(a, dx, dy, k, ph, om, np.asarray(S.omega_of(k, spec.depth), float).reshape(-1), np.arctan2(dy, dx))


@dataclass
class Group:
    """Rows of about one period and direction: ``wave`` rad/s in the water, ``angle`` rad from +x, ``k`` in the open
    sea, ``rows`` = its rows' numbers."""
    wave: float
    angle: float
    k: float
    rows: list


def group_rows(rows: Rows, depth: float, n: int = GROUPS) -> list:
    """The rows of ``L_MIN`` and longer in at most ``n`` groups (k-means weighted by energy, always the same start)."""
    L0 = 2.0 * math.pi * G / rows.wave ** 2
    idx = np.nonzero((L0 >= L_MIN) & (rows.amp > 0))[0]
    if not len(idx):
        idx = np.nonzero(rows.amp > 0)[0]
        idx = idx[np.argsort(-L0[idx], kind="stable")][:1]
    if not len(idx):
        return []
    w = rows.amp[idx] ** 2
    mean = math.atan2(float((w * rows.dy[idx]).sum()), float((w * rows.dx[idx]).sum()))
    rel = (rows.angle[idx] - mean + math.pi) % (2.0 * math.pi) - math.pi
    f = np.stack([np.log(rows.wave[idx]) / GROUP_T, rel / GROUP_A], 1)
    n = max(1, min(int(n), len(idx)))
    c = [f[int(np.argmax(w))]]
    for _ in range(n - 1):
        d = np.min([((f - q) ** 2).sum(1) for q in c], 0) * w
        c.append(f[int(np.argmax(d))])
    c = np.array(c)
    lab = np.zeros(len(idx), int)
    for _ in range(40):
        new = ((f[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for g in range(n):
            m = new == g
            if m.any():
                c[g] = (f[m] * w[m, None]).sum(0) / w[m].sum()
        if (new == lab).all() and _:
            break
        lab = new
    out = []
    for g in range(n):
        m = lab == g
        if m.any():
            om = math.exp(c[g, 0] * GROUP_T)
            a = (c[g, 1] * GROUP_A + mean + math.pi) % (2.0 * math.pi) - math.pi
            out.append(Group(om, a, float(S.k_of(om, depth)), [int(i) for i in idx[m]]))
    out.sort(key=lambda g: -float((rows.amp[g.rows] ** 2).sum()))
    return out


# -------------------------------------------------------------------------------------------------- the ground

def _box(a, r: int):
    """Mean over (2 r + 1) x (2 r + 1) points; past the edge the ground goes on at its slope."""
    if r < 1:
        return a
    for ax in (0, 1):
        r_ = min(r, a.shape[ax] - 1)
        pad = [(0, 0), (0, 0)]
        pad[ax] = (r_ + 1, r_)
        p = np.pad(a, pad, mode="reflect", reflect_type="odd") if a.shape[ax] > r_ + 1 else np.pad(a, pad, mode="edge")
        c = np.cumsum(p, axis=ax, dtype=np.float64)
        n = 2 * r_ + 1
        a = (np.take(c, range(n, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - n), ax)) / n
    return a


def _any(m, r: int):
    """Points with a True within r points (a square)."""
    if r < 1:
        return m
    for ax in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[ax] = (r + 1, r)
        c = np.cumsum(np.pad(m, pad).astype(np.int32), axis=ax)
        n = 2 * r + 1
        m = (np.take(c, range(n, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - n), ax)) > 0
    return m


def _drop(s):
    """How far the bed falls (m) ``s`` metres out from the ground's edge: gently first, then 1 : 12, steeper far out (no
    kink: a kink would bend neighbouring rays differently)."""
    return s * s / (12.0 * (s + 80.0)) + (s / 50.0) ** 2


def _depths(t: T.Terrain, level: float, sea, need: float):
    """The depth under the level (m) as far as it matters here: no deeper than a wave feels, dry ground 1 m high at most."""
    d = level - t.h.astype(np.float64)
    return np.where(sea, np.minimum(d, need), np.clip(d, DRY, -1e-3))


class Ground:
    """The sea's bed as the rays read it: ``own`` = the depth on the ground itself every ``g`` metres (m under the
    still level, dry ground negative), ``D`` = the same with what is taken to lie round it.

    Outside, the coast goes on along itself (``along``: from where the waterline leaves the ground to where it comes
    back) for ``COAST_ON`` metres; then – and at once towards the open sea (``out``) – the bed falls to the open sea's
    depth. Ground with the sea all round lies in water as deep as its edge (``ref``): its waves come in as they are at
    that depth, for the ground's own square outline is no shoal."""

    def __init__(self, t: T.Terrain, level: float, sea: np.ndarray, open_depth: float, long_wave: float):
        x0, y0, x1, y1 = t.rect
        g = 2.0 if max(x1 - x0, y1 - y0) <= 1600.0 else 4.0
        r = max(1, int(round(g / t.step)))
        while ((t.shape[0] - 1) % r) or ((t.shape[1] - 1) % r):
            r //= 2
        self.g = g = r * t.step
        self.rect = (x0, y0, x1, y1)
        self.level = level
        self.need = min(open_depth, FEEL * long_wave) if open_depth > 0 else FEEL * long_wave
        raw = _depths(t, level, sea, self.need)
        dry = ~sea
        if r > 1:
            h = _box(raw, r // 2)[::r, ::r]
            full = self._foot(raw, t.step, r // 2 + 1)
            on = sea[::r, ::r]
            if full is not raw:                    # in front of a wall the water is as deep as it is, not half wall
                h = np.where(on, _box(full, r // 2)[::r, ::r], h)
                h = np.where(_any(dry & (full > 0.0), r // 2)[::r, ::r], np.minimum(h, -0.5), h)     # no wall is lost
            h = np.where(on, h, np.minimum(h, -1e-3))
        else:
            h = raw
        k = int(round(SMOOTH / g))
        wall = self._foot(h, g, 2 * k + 1)
        if wall is not h:                          # … nor has it a gap where it runs from corner to corner
            w = (h <= 0.0) & (wall > 0.0)
            a = w[:-1, :-1] & w[1:, 1:] & (h[:-1, 1:] > 0.0) & (h[1:, :-1] > 0.0)
            b = w[:-1, 1:] & w[1:, :-1] & (h[:-1, :-1] > 0.0) & (h[1:, 1:] > 0.0)
            h[:-1, 1:][a] = -0.5
            h[:-1, :-1][b] = -0.5
            wall = self._foot(h, g, 2 * k + 1)
        full = np.minimum(wall, self.need)
        near = np.clip(3.0 * _box((full <= 0.0).astype(float), 2 * k), 0.0, 1.0)
        h = np.where(h > 0.0, full + (_box(_box(full, k), k) - full) * (1.0 - near), h)
        self.own = np.clip(h, DRY, self.need).astype(np.float32)
        self.wet = self.own > 0.0

        ny, nx = self.own.shape
        self.out, self.along = self._coastline()
        s = 0.0
        while _drop(s) < 1.2 * self.need + 1.0:
            s += 10.0
        coast = self.out != (0.0, 0.0)
        self.margin = m = int(math.ceil((COAST_ON + s if coast else 2.5 * APRON + 250.0) / g))
        ex = np.arange(-m, nx + m)
        ey = np.arange(-m, ny + m)
        D = self.own[np.clip(ey, 0, ny - 1)[:, None], np.clip(ex, 0, nx - 1)[None, :]]
        self.ref = self.need
        if coast:
            D = self._beyond(D, ex * np.float32(g), ey * np.float32(g))
        else:
            e = np.concatenate([self.own[0], self.own[-1], self.own[:, 0], self.own[:, -1]])
            self.ref = float(np.median(e[e > 0.0])) if (e > 0.0).any() else self.need
            ox = ((ex - np.clip(ex, 0, nx - 1)) * g).astype(np.float32)[None, :]
            oy = ((ey - np.clip(ey, 0, ny - 1)) * g).astype(np.float32)[:, None]
            u = np.clip(np.hypot(ox, oy) / (2.5 * APRON), 0.0, 1.0)
            u = u * u * (3.0 - 2.0 * u) * np.clip(4.0 * D / self.ref, 0.0, 1.0)          # land goes on as land
            D = (D + (self.ref - D) * u).astype(np.float32)
        self.walls = False
        F = self._foot(D, g)
        if F is not D:
            self.L = np.where((D <= 0) & (F > 0), -2.0 * F, D).ravel()    # … so the wall's face is well before its middle
            self.walls, D = True, F
        self.D = D
        self.x0, self.y0 = x0 - m * g, y0 - m * g
        gy, gx = np.gradient(D, np.float32(g))
        self.flat = np.stack([D, gx, gy], -1).reshape(-1, 3)
        self.ny, self.nx = D.shape
        # where anything differs from the open sea (coarse): the rays start upwave of it
        c = slice(None, None, 16)
        yy, xx = np.nonzero(D[c, c] < self.ref - 1e-3)
        self.felt = np.stack([self.x0 + xx * 16 * g, self.y0 + yy * 16 * g], 1) if len(xx) else np.zeros((0, 2))

    def _coastline(self):
        """(out to sea, along the coast) as unit vectors, (0, 0) without a coast that leaves the ground."""
        none = (0.0, 0.0), (0.0, 0.0)
        ny, nx = self.own.shape
        i = np.concatenate([np.zeros(nx - 1), np.arange(ny - 1), np.full(nx - 1, ny - 1), np.arange(ny - 1, 0, -1)]).astype(int)
        j = np.concatenate([np.arange(nx - 1), np.full(ny - 1, nx - 1), np.arange(nx - 1, 0, -1), np.zeros(ny - 1)]).astype(int)
        h = self.own[i, j].astype(float)                       # once round the edge
        w = h > 0.0
        if w.all() or not w.any():
            return none
        size = self.g * max(nx, ny)
        v = np.array([j[w].mean() - j[~w].mean(), i[w].mean() - i[~w].mean()]) * self.g
        a = np.nonzero(w != np.roll(w, -1))[0]
        if len(a) == 2:
            b = (a + 1) % len(h)
            u = h[a] / (h[a] - h[b])
            x, y = j[a] + (j[b] - j[a]) * u, i[a] + (i[b] - i[a]) * u
            c = np.array([x[1] - x[0], y[1] - y[0]]) * self.g
            n = float(np.hypot(*c))
            one_side = (len({0, *x}) == 1 or len({float(nx - 1), *x}) == 1 or len({0, *y}) == 1 or
                        len({float(ny - 1), *y}) == 1)
            if one_side or n < 0.35 * size:        # a headland: the sea is round it, not beside it
                return none
            out = np.array([-c[1], c[0]]) / n
            out = out if out @ v > 0 else -out
            return (float(out[0]), float(out[1])), (float(-out[1]), float(out[0]))
        n = float(np.hypot(*v))
        if n <= 0.05 * size or w.mean() > 0.8:
            return none
        return (float(v[0] / n), float(v[1] / n)), (float(-v[1] / n), float(v[0] / n))

    def _beyond(self, D, X, Y):
        """``D`` (the nearest edge point's depth outside) with the coast going on along itself: a point outside takes the
        depth of the edge where the line through it along the coast meets the ground, a point further out to sea than all
        the ground that of the outermost corner, and falls away from there. Only right in front of an edge the coast
        runs along (that line would meet the ground a long way off) the nearest edge point counts."""
        f = np.float32
        ny, nx = self.own.shape
        W, H = f((nx - 1) * self.g), f((ny - 1) * self.g)
        (ox, oy), (ax, ay) = self.out, self.along
        X, Y = X.astype(f), Y.astype(f)
        i, j = np.nonzero((Y < 0)[:, None] | (Y > H)[:, None] | (X < 0)[None, :] | (X > W)[None, :])
        x, y = X[j], Y[i]
        cor = np.array([(0, 0), (W, 0), (0, H), (W, H)], float)
        n0, n1 = f((cor @ (ox, oy)).min()), f((cor @ (ox, oy)).max())
        ta, tb = f((cor @ (ax, ay)).min()), f((cor @ (ax, ay)).max())
        n = x * f(ox) + y * f(oy)
        side = x * f(ax) + y * f(ay)
        side = np.maximum(np.maximum(ta - side, side - tb), f(0))
        # the nearest edge point, and how far off and further out to sea than it this one is
        dx, dy = x - np.clip(x, 0, W), y - np.clip(y, 0, H)
        d = np.hypot(dx, dy)
        near_out = np.maximum(dx * f(ox) + dy * f(oy), 0)
        # along the coast to the ground (from as far out as its outermost corner at most)
        back = np.clip(n, n0, n1) - n
        px, py = x + back * f(ox), y + back * f(oy)
        big = f(1e9)

        def slab(P, a, top):                       # from where to where along the line P lies between 0 and top
            if abs(a) < 1e-5:
                return np.full(P.shape, -big), np.full(P.shape, big)
            u, v = -P / f(a), (top - P) / f(a)
            return np.minimum(u, v), np.maximum(u, v)
        (a0, a1), (b0, b1) = slab(px, ax, W), slab(py, ay, H)
        s0, s1 = np.maximum(a0, b0), np.minimum(a1, b1)
        s = np.where(s0 > 0, s0, np.minimum(s1, 0))            # the nearer end of the piece inside the ground
        fx = np.clip((px + s * f(ax)) / f(self.g), 0, nx - 1.001)
        fy = np.clip((py + s * f(ay)) / f(self.g), 0, ny - 1.001)
        jj, ii = fx.astype(int), fy.astype(int)
        u, v = fx - jj, fy - ii
        o = self.own
        at = (o[ii, jj] * (1 - u) + o[ii, jj + 1] * u) * (1 - v) + (o[ii + 1, jj] * (1 - u) + o[ii + 1, jj + 1] * u) * v
        w = np.clip((np.abs(s) / np.maximum(d, f(1e-3)) - 6) / 6, 0, 1)
        w = w * w * (3 - 2 * w)
        far = w * near_out + (1 - w) * np.maximum(n - n1, 0) + np.maximum(side - f(COAST_ON), 0)
        at = D[i, j] * w + at * (1 - w)
        soft = np.clip(far / 60, f(1e-3), 1) * f(min(1.5, 0.1 * self.need))
        fall = _drop(far) / soft                   # ground as deep as the open sea stays that deep
        over = np.logaddexp(0, (f(self.need) - at) / soft - fall) - np.logaddexp(0, -fall)
        D = D.astype(f)
        D[i, j] = np.where(far > 0, f(self.need) - soft * np.maximum(over, 0), at)
        return D

    @staticmethod
    def _foot(D, g, rows: int = 3):
        """Under a wall or a cliff (no beach: over 1 : 2 from the water's side) the water stays as deep as it is in front
        of it: else a ray beside a breakwater would bend round its end as on a beach."""
        wet = D > 0
        dry = ~wet
        cliff = np.zeros_like(D)
        d = np.where(wet, D, 0.0)
        for ax in (0, 1):
            for a, b in ((slice(1, None), slice(None, -1)), (slice(None, -1), slice(1, None))):
                to, of = [slice(None)] * 2, [slice(None)] * 2
                to[ax], of[ax] = a, b
                cliff[tuple(to)] = np.maximum(cliff[tuple(to)], d[tuple(of)])
        m = dry & (cliff > 0.5 * g)
        if not m.any():
            return D
        out = np.where(m, cliff, D)
        for _ in range(rows - 1):                  # some rows more: for the corners and for the slope's own reading
            up = np.zeros_like(D)
            f = np.where(m, out, 0.0)
            for ax in (0, 1):
                for a, b in ((slice(1, None), slice(None, -1)), (slice(None, -1), slice(1, None))):
                    to, of = [slice(None)] * 2, [slice(None)] * 2
                    to[ax], of[ax] = a, b
                    up[tuple(to)] = np.maximum(up[tuple(to)], f[tuple(of)])
            new = dry & ~m & (up > 0) & (up > out)
            out = np.where(new, up, out)
            m |= new
        return out.astype(D.dtype)

    def read(self, x, y):
        """(depth, its slope along x, along y) at points (1-D arrays); on land the depth is 0 or less."""
        fx = np.clip((x - self.x0) / self.g, 0.0, self.nx - 1.000001)
        fy = np.clip((y - self.y0) / self.g, 0.0, self.ny - 1.000001)
        j, i = fx.astype(np.int64), fy.astype(np.int64)
        u, v = (fx - j)[:, None], (fy - i)[:, None]
        f = i * self.nx + j
        a = self.flat
        out = (np.take(a, f, 0) * (1 - u) + np.take(a, f + 1, 0) * u) * (1 - v) + \
            (np.take(a, f + self.nx, 0) * (1 - u) + np.take(a, f + self.nx + 1, 0) * u) * v
        if self.walls:
            u, v, a = u[:, 0], v[:, 0], self.L
            land = (np.take(a, f) * (1 - u) + np.take(a, f + 1) * u) * (1 - v) + \
                (np.take(a, f + self.nx) * (1 - u) + np.take(a, f + self.nx + 1) * u) * v
            out[:, 0] = np.where(land > H_STOP, out[:, 0], np.minimum(land, out[:, 0]))
        return out[:, 0], out[:, 1], out[:, 2]

    def depth(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        return self.read(x.ravel(), y.ravel())[0].reshape(x.shape)


# ---------------------------------------------------------------------------------------------------- the rays

@dataclass
class _Rays:
    """Rays of one wave as arrays [step, ray]: place, phase, time so far, direction, k, 1/cg; ``last`` = each ray's last
    step in the water (-1: never), ``land`` = it ended on land; ``q`` = where it started along the crest."""
    x: np.ndarray
    y: np.ndarray
    phi: np.ndarray
    time: np.ndarray
    cos: np.ndarray
    sin: np.ndarray
    k: np.ndarray
    icg: np.ndarray
    last: np.ndarray
    land: np.ndarray
    ds: np.ndarray
    q: np.ndarray

    @property
    def alive(self):
        return np.arange(self.x.shape[0])[:, None] <= self.last[None, :]


def _trace(gr: Ground, tab: _Table, x, y, a, phi, time, ds_of, box, steps: int, q) -> _Rays:
    """Rays from (x, y) in direction ``a`` until land, or until they have left ``box`` and run away from it. ``ds_of(j)``
    = the length of step j (all rays the same: neighbours stay side by side)."""
    R = len(x)
    names = ("x", "y", "phi", "time", "cos", "sin", "k", "icg")
    out = np.zeros((len(names), steps + 1, R))
    h, hx, hy = gr.read(x, y)
    wet = h > H_STOP
    last = np.where(wet, 0, -1)
    land = ~wet
    k, icg, dc = tab(h)
    ca, sa = np.cos(a), np.sin(a)
    da = dc * (sa * hx - ca * hy)
    bx0, by0, bx1, by1 = box
    out[:, 0] = x, y, phi, time, ca, sa, k, icg
    live = np.nonzero(wet)[0]                      # only the rays still on their way are worked on
    x, y, a, phi, time, ca, sa, k, icg, da = (v[live] for v in (x, y, a, phi, time, ca, sa, k, icg, da))
    lens = []
    for j in range(steps):
        if not len(live):
            break
        ds = ds_of(j)
        lens.append(ds)
        am = a + 0.5 * ds * da
        hm, hxm, hym = gr.read(x + 0.5 * ds * ca, y + 0.5 * ds * sa)
        km, icgm, dcm = tab(hm)
        cm, sm = np.cos(am), np.sin(am)
        x = x + ds * cm
        y = y + ds * sm
        a = a + ds * dcm * (sm * hxm - cm * hym)
        hn, hxn, hyn = gr.read(x, y)
        kn, icgn, dcn = tab(hn)
        ca, sa = np.cos(a), np.sin(a)
        phi = phi + ds / 6.0 * (k + 4.0 * km + kn)
        time = time + ds / 6.0 * (icg + 4.0 * icgm + icgn)
        k, icg = kn, icgn
        da = dcn * (sa * hxn - ca * hyn)
        wet = (hn > H_STOP) & (hm > H_STOP)
        go = wet & ~(((x < bx0) & (ca < 0)) | ((x > bx1) & (ca > 0)) | ((y < by0) & (sa < 0)) | ((y > by1) & (sa > 0)))
        if not go.all():
            land[live[~wet]] = True
            live = live[go]
            x, y, a, phi, time, ca, sa, k, icg, da = (v[go] for v in (x, y, a, phi, time, ca, sa, k, icg, da))
        last[live] = j + 1
        if len(live) == R:
            out[:, j + 1] = x, y, phi, time, ca, sa, k, icg
        else:
            out[:, j + 1] = out[:, j]                          # an ended ray stays where it was
            for n, v in enumerate((x, y, phi, time, ca, sa, k, icg)):
                out[n, j + 1, live] = v
    arr = {m: out[i, :len(lens) + 1] for i, m in enumerate(names)}
    return _Rays(**arr, last=last, land=land, ds=np.array(lens), q=np.asarray(q, float))


def _spread(R: _Rays):
    """Per sample the distance between neighbouring rays over what it was at the start: over ``NEAR`` neighbours on
    each side, as far as they are still there; without any the last known."""
    n = R.x.shape[1]
    if n < 2:
        return np.ones_like(R.x)
    al = R.alive
    dq = np.maximum(np.diff(R.q), 1e-9)
    ok = al[:, 1:] & al[:, :-1]
    ddx, ddy = np.diff(R.x, axis=1), np.diff(R.y, axis=1)
    gap = 0.5 * (ddy * (R.cos[:, :-1] + R.cos[:, 1:]) - ddx * (R.sin[:, :-1] + R.sin[:, 1:]))
    # the sums of up to NEAR pairs on each side, over unbroken neighbours only
    s = np.zeros_like(R.x)
    w = np.zeros_like(R.x)
    left, right = ok, ok                                       # pair i = rays i, i + 1
    for m in range(NEAR):
        if m >= n - 1:
            break
        if m:                                                  # … reached only over the pairs between
            left = left[:, 1:] & ok[:, :-m]                    # pair i for ray i + 1 + m
            right = right[:, :-1] & ok[:, m:]                  # pair i + m for ray i
        s[:, 1 + m:] += np.where(left, gap[:, :n - 1 - m], 0.0)
        w[:, 1 + m:] += np.where(left, dq[:n - 1 - m], 0.0)
        s[:, :n - 1 - m] += np.where(right, gap[:, m:], 0.0)
        w[:, :n - 1 - m] += np.where(right, dq[m:], 0.0)
    have = w > 0
    b = np.where(have, s / np.maximum(w, 1e-9), 1.0)
    i = np.where(have, np.arange(len(b))[:, None], 0)
    np.maximum.accumulate(i, axis=0, out=i)
    return np.take_along_axis(b, i, 0)


# ------------------------------------------------------------------------------------------- rays -> map points

@dataclass
class _Grid:
    x0: float
    y0: float
    step: float
    ny: int
    nx: int

    def xy(self):
        return np.meshgrid(self.x0 + np.arange(self.nx) * self.step, self.y0 + np.arange(self.ny) * self.step)


def _between(gr: _Grid, R: _Rays, dk, extra: dict):
    """Samples in between two neighbouring rays that run further apart than the map's points (past a headland, through a
    harbour's mouth): the mean of the two by their place, the wave front between them an arc. None without any."""
    if R.x.shape[1] < 2:
        return None
    al = R.alive
    a, b = np.s_[:, :-1], np.s_[:, 1:]
    dx, dy = R.x[b] - R.x[a], R.y[b] - R.y[a]
    gap = np.hypot(dx, dy)
    x1, y1 = gr.x0 + (gr.nx - 1) * gr.step, gr.y0 + (gr.ny - 1) * gr.step
    mx, my = 0.5 * (R.x[a] + R.x[b]), 0.5 * (R.y[a] + R.y[b])
    cos = R.cos[a] * R.cos[b] + R.sin[a] * R.sin[b]
    ok = al[a] & al[b] & (gap > 0.9 * gr.step) & (gap < 60.0) & (cos > 0.94)
    ok &= (mx > gr.x0 - 30.0) & (mx < x1 + 30.0) & (my > gr.y0 - 30.0) & (my < y1 + 30.0)
    # neighbours side by side, not one behind the other
    ok &= np.abs(dx * R.cos[a] + dy * R.sin[a]) < 0.5 * gap
    s, i = np.nonzero(ok)
    if not len(s):
        return None
    n = np.ceil(gap[s, i] / (0.9 * gr.step)).astype(int)
    at = np.repeat(np.arange(len(s)), n - 1)
    no = np.arange(len(at)) - np.repeat(np.cumsum(n - 1) - (n - 1), n - 1) + 1
    u = no / n[at]
    s, i = s[at], i[at]

    def mix(v):
        v = np.broadcast_to(v, R.x.shape)
        return v[s, i] * (1.0 - u) + v[s, i + 1] * u
    c, z, k = mix(R.cos), mix(R.sin), mix(R.k)
    r = np.hypot(c, z)
    c, z = c / r, z / r
    # the front bulges forward (or back) between them: the chord's middle is gap x turn / 8 behind it
    turn = np.arcsin(np.clip(R.cos[s, i] * R.sin[s, i + 1] - R.sin[s, i] * R.cos[s, i + 1], -1.0, 1.0))
    side = np.sign(dy[s, i] * c - dx[s, i] * z)
    bulge = 0.5 * u * (1.0 - u) * gap[s, i] * turn * side
    x, y = mix(R.x) + bulge * c, mix(R.y) + bulge * z
    m = (x >= gr.x0) & (y >= gr.y0) & (x < x1 - 1e-6) & (y < y1 - 1e-6)
    return (x[m], y[m], c[m], z[m], k[m], mix(dk)[m], mix(R.phi)[m], {n_: mix(e)[m] for n_, e in extra.items()})


def _put(gr: _Grid, R: _Rays, wave, extra: dict):
    """The rays' samples on the map's points: every sample gives the four points round it its own phase carried on by
    its wave vector (and how k changes along the ray); of several arrivals the **first** counts. Returns the phase
    minus the plane, the ``extra`` channels' means and where anything came."""
    k_ref, a0 = wave
    c0, s0 = math.cos(a0), math.sin(a0)
    fx = (R.x - gr.x0) / gr.step
    fy = (R.y - gr.y0) / gr.step
    m = R.alive & (fx >= 0) & (fy >= 0) & (fx < gr.nx - 1) & (fy < gr.ny - 1)
    dk = np.zeros_like(R.k)
    if len(R.ds) > 0:
        d = np.diff(R.k, axis=0) / R.ds[:, None]
        dk[:-1] += d
        dk[1:] += d
        dk[1:-1] *= 0.5
    dk_all = dk
    x, y, ca, sa, k, dk = (v[m] for v in (R.x, R.y, R.cos, R.sin, R.k, dk))
    res = R.phi[m] - k_ref * (c0 * x + s0 * y)
    fx, fy = fx[m], fy[m]
    ex = {n: np.broadcast_to(e, m.shape)[m] for n, e in extra.items()}
    more = _between(gr, R, dk_all, extra)
    if more is not None:
        ox, oy, oc, os_, ok_, od, of, oe = more
        x, y, ca, sa, k, dk = (np.concatenate(v) for v in ((x, ox), (y, oy), (ca, oc), (sa, os_), (k, ok_), (dk, od)))
        res = np.concatenate([res, of - k_ref * (c0 * ox + s0 * oy)])
        fx, fy = np.concatenate([fx, (ox - gr.x0) / gr.step]), np.concatenate([fy, (oy - gr.y0) / gr.step])
        ex = {n: np.concatenate([e, oe[n]]) for n, e in ex.items()}
    j, i = fx.astype(np.int64), fy.astype(np.int64)
    u, v = fx - j, fy - i
    N = gr.nx * gr.ny
    idx, est, wt = [], [], []
    for di, dj in ((0, 0), (0, 1), (1, 0), (1, 1)):
        ax = (dj - u) * gr.step
        ay = (di - v) * gr.step
        al = ax * ca + ay * sa
        idx.append((i + di) * gr.nx + j + dj)
        est.append(res + k * al - k_ref * (c0 * ax + s0 * ay) + 0.5 * dk * al * al)
        wt.append((u if dj else 1.0 - u) * (v if di else 1.0 - v) + 1e-6)
    idx, est, wt = np.concatenate(idx), np.concatenate(est), np.concatenate(wt)
    first = np.full(N, np.inf)
    np.minimum.at(first, idx, est)
    take = est <= first[idx] + PHASE_TOL
    ii, ww = idx[take], wt[take]
    sw = np.bincount(ii, ww, N)
    have = sw > 1e-4
    div = np.where(have, sw, 1.0)

    def mean(v):
        return np.where(have, np.bincount(ii, ww * v[take], N) / div, 0.0).reshape(gr.ny, gr.nx)
    return mean(est), {n: mean(np.tile(e, 4)) for n, e in ex.items()}, have.reshape(gr.ny, gr.nx)


def _grow(a, have, times: int, need: int = 1, where=None):
    """Points without a value take the mean of their neighbours, ``times`` rings deep; ``need`` = how many of the eight
    must have one; only ``where``."""
    ny, nx = have.shape
    pad = [(0, 0)] * (a.ndim - 2) + [(1, 1), (1, 1)]
    A = np.pad(a, pad).reshape(-1, (ny + 2) * (nx + 2))
    H = np.pad(have, 1)
    may = np.pad(np.ones_like(have) if where is None else where, 1)
    w = nx + 2
    eight = np.array([-w - 1, -w, -w + 1, -1, 1, w - 1, w, w + 1])
    for _ in range(times):
        row = H.copy()
        row[:, 1:] |= H[:, :-1]
        row[:, :-1] |= H[:, 1:]
        by = row.copy()
        by[1:] |= row[:-1]
        by[:-1] |= row[1:]
        i = np.flatnonzero(by & ~H & may)
        nb = i[:, None] + eight
        got = H.ravel()[nb]
        n = got.sum(1)
        keep = n >= need
        if not keep.any():
            break
        i, nb, got, n = i[keep], nb[keep], got[keep], n[keep]
        A[:, i] = (A[:, nb] * got).sum(-1) / n
        H.ravel()[i] = True
    return A.reshape(a.shape[:-2] + (ny + 2, nx + 2))[..., 1:-1, 1:-1].copy(), H[1:-1, 1:-1].copy()


def _middle(a, have, where):
    """The maps ``a`` (the first decides) with every point of ``where`` taking the values of the middle one of itself and
    its eight neighbours, counted by the first map: single points off their neighbours' wave go."""
    ii, jj = np.nonzero(where)
    ny, nx = have.shape
    di, dj = (v.ravel() for v in np.meshgrid((-1, 0, 1), (-1, 0, 1), indexing="ij"))
    i = np.clip(ii[None, :] + di[:, None], 0, ny - 1)
    j = np.clip(jj[None, :] + dj[:, None], 0, nx - 1)
    ok = have[i, j]
    i, j = np.where(ok, i, ii), np.where(ok, j, jj)
    m = np.argsort(a[0][i, j], 0, kind="stable")[4]
    n = np.arange(len(ii))
    out = a.copy()
    out[:, ii, jj] = a[:, i[m, n], j[m, n]]
    return out


def _first(a, have, plane, k, step, times: int = 3):
    """Where rays run far apart, a later wave train shows in the gaps between the first one's. A wave that is at a point
    is at the next one a step later: a point (far) later than that takes the mean of its neighbours that are not."""
    a = a.copy()
    ny, nx = have.shape
    for _ in range(times):
        p = np.where(have, a[0] + plane, np.inf)
        P = np.pad(p, 1, constant_values=np.inf)
        Kp = np.pad(k, 1, mode="edge")
        may = np.full(have.shape, np.inf)
        for di in (0, 1, 2):
            for dj in (0, 1, 2):
                if di != 1 or dj != 1:
                    d = step * math.hypot(di - 1, dj - 1)
                    may = np.minimum(may, P[di:di + ny, dj:dj + nx] + 1.1 * d * np.maximum(k, Kp[di:di + ny, dj:dj + nx]))
        late = have & (p > may + 0.5)
        if not late.any():
            break
        a, _h = _grow(a, have & ~late, 1, need=2, where=late)
    return a


# ------------------------------------------------------------------------------------------- round an obstacle

def knife_edge(nu):
    """The height of a wave past the end of a wall over its height without it: 0.5 on the line behind the end, falling
    into the shadow (``nu`` > 0), rising to 1 on the lit side. ``nu`` = Fresnel's argument: pi nu^2 / 2 = the phase the
    way round the end is longer. |((1 + i) / 2) x the integral from nu of exp(-i pi u^2 / 2)| by Abramowitz & Stegun
    7.3.32–33 (within 0.002); on the lit side 1 - that of -nu: the real one wiggles up to 1.17 there."""
    z = np.abs(np.asarray(nu, float))
    f = (1.0 + 0.926 * z) / (2.0 + 1.792 * z + 3.104 * z * z)
    g = 1.0 / (2.0 + 4.142 * z + 3.492 * z * z + 6.670 * z ** 3)
    d = np.sqrt(0.5 * (f * f + g * g))
    return np.where(np.asarray(nu) >= 0.0, d, 1.0 - d)


@dataclass
class _Tip:
    ray: int            # the ray that goes on
    step: int           # where its neighbour hit the land
    lit: int            # +1: the open side lies towards larger q
    run: float


def _tips(R: _Rays, box, gr: Ground) -> list:
    """The ends of obstacles: a ray hits land and its neighbour runs on for ``TIP_RUN`` m or more. The end is where that
    neighbour has the land beside it for the last time (the far corner of a wall)."""
    out = []
    s = np.concatenate([[0.0], np.cumsum(R.ds)])
    for i in range(R.x.shape[1] - 1):
        a, b = int(R.last[i]), int(R.last[i + 1])
        if a < 1 and b < 1:
            continue
        for stop, on, lit, r in ((a, b, 1, i + 1), (b, a, -1, i)):
            hit = R.land[i if lit > 0 else i + 1]
            if hit and stop >= 0 and on > stop and s[on] - s[stop] >= TIP_RUN:
                x, y, c, z = R.x[:, r], R.y[:, r], R.cos[:, r], R.sin[:, r]
                j = np.arange(stop, on + 1)
                beside = np.zeros(len(j), bool)
                for off in (1.0, 2.0, 3.0):
                    d = off * gr.g * lit                       # towards the ray that hit
                    beside |= gr.depth(x[j] + d * z[j], y[j] - d * c[j]) <= H_STOP
                end = 0
                for m in np.nonzero(beside)[0]:                # (a gap of 10 m is still the same obstacle)
                    if s[j[m]] - s[j[end]] > 10.0:
                        break
                    end = m
                stop = min(int(j[end]) + 1, on)
                if s[on] - s[stop] < TIP_RUN:
                    continue
                x, y = x[stop], y[stop]
                if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
                    out.append(_Tip(r, stop, lit, s[on] - s[stop]))
    return out


def _shaded(co, R: _Rays, tp: _Tip, have) -> bool:
    """There is water without waves behind this end. (Where waves run along a beach, neighbouring rays land far apart
    too, but the water between them has its waves.)"""
    g = co.grid
    a = math.atan2(float(R.sin[tp.step, tp.ray]), float(R.cos[tp.step, tp.ray]))
    d = a - tp.lit * np.radians(np.array([10.0, 20.0, 30.0, 45.0, 60.0]))[:, None]
    r = np.array([12.0, 20.0, 30.0, 45.0, 60.0])[None, :]
    j = np.round((R.x[tp.step, tp.ray] + r * np.cos(d) - g.x0) / g.step).astype(int)
    i = np.round((R.y[tp.step, tp.ray] + r * np.sin(d) - g.y0) / g.step).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < g.ny) & (j < g.nx)
    dark = co.wet[i[ok], j[ok]] & ~have[i[ok], j[ok]]
    return bool(dark.sum() >= 0.25 * d.size * r.size)


def _pairs(tips: list) -> list:
    """One obstacle = its low-q end (open towards smaller q) and the next high-q end; else an end on its own."""
    out, i = [], 0
    while i < len(tips):
        if tips[i].lit < 0 and i + 1 < len(tips) and tips[i + 1].lit > 0:
            out.append((tips[i], tips[i + 1]))
            i += 2
        else:
            out.append((tips[i],))
            i += 1
    return out


# ----------------------------------------------------------------------------------------------------- one group

class _Coast:
    """What every group shares: the ground, the map's points, which are wet, how far waves run from the land."""

    def __init__(self, gr: Ground, step: float, bft: float):
        self.gr = gr
        x0, y0, x1, y1 = gr.rect
        n = int(math.ceil(APRON / step))
        self.apron = n
        self.grid = _Grid(x0 - n * step, y0 - n * step, step, int(math.ceil((y1 - y0) / step - 1e-9)) + 2 * n + 1,
                          int(math.ceil((x1 - x0) / step - 1e-9)) + 2 * n + 1)
        self.X, self.Y = self.grid.xy()
        self.depth = gr.depth(self.X, self.Y)
        self.wet = self.depth > 0.0
        g = self.grid
        self.box = (g.x0 - 20.0, g.y0 - 20.0, g.x0 + (g.nx - 1) * step + 20.0, g.y0 + (g.ny - 1) * step + 20.0)
        e = 250.0
        self.wide = (self.box[0] - e, self.box[1] - e, self.box[2] + e, self.box[3] + e)
        self.u10 = max(float(S.bft_to_ms(bft)), 1.0)

        # each dry point near the water -> the water beside it
        self.beach = np.where(self.wet, np.arange(self.wet.size).reshape(self.wet.shape), -1)
        I, J = np.indices(self.wet.shape)
        far = np.where(self.wet, 0.0, np.inf)
        for _ in range(int(math.ceil(BEACH_REACH / step))):
            pad = np.pad(self.beach, 1, constant_values=-1)
            for di, dj in ((0, 1), (1, 0), (1, 2), (2, 1), (0, 0), (0, 2), (2, 0), (2, 2)):
                src = pad[di:di + g.ny, dj:dj + g.nx]
                d = np.where(src >= 0, (src // g.nx - I) ** 2 + (src % g.nx - J) ** 2, np.inf)
                near = d < far
                self.beach = np.where(near, src, self.beach)
                far = np.where(near, d, far)

    def up_beach(self, a):
        """A map with the dry points near the water taking the value of the water beside them; 0 further inland."""
        return np.where(self.beach >= 0, a.ravel()[np.maximum(self.beach, 0)], 0.0)

    def apron_mask(self):
        """The map's points on the ground itself."""
        m = np.zeros((self.grid.ny, self.grid.nx), bool)
        m[self.apron:self.grid.ny - self.apron, self.apron:self.grid.nx - self.apron] = True
        return m

    def seen(self, *rays):
        """The blocks of the ground these rays read (and those beside them)."""
        x0, y0, x1, y1 = self.gr.rect
        ny, nx = int((y1 - y0) // BLOCK) + 1, int((x1 - x0) // BLOCK) + 1
        out = np.zeros((ny, nx), bool)
        for R in rays:
            i = np.floor((R.y - y0) / BLOCK).astype(int)
            j = np.floor((R.x - x0) / BLOCK).astype(int)
            m = (i >= 0) & (j >= 0) & (i < ny) & (j < nx)
            out[i[m], j[m]] = True
        return _any(out, 1)

    def from_land(self, wave: float, angle: float):
        """The height, over the open sea's, that the wind gives a wave of this length on its way from the nearest land
        upwave (JONSWAP, Hasselmann et al. 1973: a wind sea's peak is this wave after F = (22 / omega)^3 g^2 / U m,
        and heights grow with the root of the way)."""
        g = self.grid
        n = max(1, int(round(16.0 / g.step)))
        ys = np.arange(0, g.ny + n - 1, n)
        xs = np.arange(0, g.nx + n - 1, n)
        X, Y = np.meshgrid(g.x0 + xs * g.step, g.y0 + ys * g.step)
        far = 1500.0
        F = np.full(X.shape, far)
        c, s = math.cos(angle), math.sin(angle)
        for m in np.arange(far, -1.0, -12.0):
            F = np.where(self.gr.depth(X - m * c, Y - m * s) <= 0.0, m, F)
        F = F.astype(float)
        fy = np.arange(g.ny) / n
        fx = np.arange(g.nx) / n
        i, j = np.minimum(fy.astype(int), len(ys) - 2), np.minimum(fx.astype(int), len(xs) - 2)
        v, u = (fy - i)[:, None], (fx - j)[None, :]
        F = (F[i][:, j] * (1 - u) + F[i][:, j + 1] * u) * (1 - v) + (F[i + 1][:, j] * (1 - u) + F[i + 1][:, j + 1] * u) * v
        need = (22.0 / wave) ** 3 * G * G / self.u10
        return np.minimum(np.sqrt(np.maximum(F, 0.0) / need), 1.0)


def _side(co: _Coast, wave: Group, tab: _Table, q):
    """How the phase where a ray starts changes with the wave's direction (rad per rad), ``q`` m along the crest."""
    x0, y0, x1, y1 = co.gr.rect
    mid = 0.5 * ((y0 + y1) * math.cos(wave.angle) - (x0 + x1) * math.sin(wave.angle))
    return wave.k * mid + float(tab(np.array([co.gr.ref]))[0][0]) * (q - mid)


def _launch(co: _Coast, wave: Group):
    """The crest line in open water the rays start from: (its distance along the wave, from where on they step finely,
    the end)."""
    gr = co.gr
    c, s = math.cos(wave.angle), math.sin(wave.angle)
    cor = np.array([(x, y) for x in co.box[0::2] for y in co.box[1::2]])
    p = cor @ (c, s)
    start = p.min()
    if len(gr.felt):
        start = min(start, float((gr.felt @ (c, s)).min()))
    return start - 40.0, p.min() - 60.0, p.max()


def _main_rays(co: _Coast, wave: Group, tab: _Table):
    """The wave's rays: first a few to see which ones get to the map and how far they spread, then those, close enough
    that no map point between two of them stays empty."""
    c, s = math.cos(wave.angle), math.sin(wave.angle)
    s0, s1, s2 = _launch(co, wave)
    fine = min(4.0, co.grid.step)
    far = max(1, int(math.ceil((s1 - s0) / 8.0)))

    def shoot(q, fine=fine):
        def ds_of(j):
            return 8.0 if j < far else fine
        st = far + int((1.25 * (s2 - s1) + 240.0) / fine)
        x, y = s0 * c - q * s, s0 * s + q * c
        k, icg, _dc = tab(np.array([co.gr.ref]))
        return _trace(co.gr, tab, x, y, np.full(len(q), wave.angle), np.full(len(q), wave.k * mid + k[0] * (s0 - mid)),
                      np.full(len(q), mid / tab.cg_ref + icg[0] * (s0 - mid)), ds_of, co.wide, st, q)
    x0, y0, x1, y1 = co.gr.rect
    mid = 0.5 * ((x0 + x1) * c + (y0 + y1) * s)    # there the wave is in step with the open sea's
    cor = np.array([(x, y) for x in co.box[0::2] for y in co.box[1::2]])
    p = cor @ (-s, c)
    side = 900.0 if co.gr.out != (0.0, 0.0) else 300.0
    d0 = 16.0
    q = np.arange(p.min() - side, p.max() + side + d0, d0)
    R0 = shoot(q, 2.0 * fine)
    al = R0.alive
    b = co.box
    inside = al & (R0.x > b[0]) & (R0.x < b[2]) & (R0.y > b[1]) & (R0.y < b[3])
    hit = inside.any(0)
    if not hit.any():
        return None, R0
    both = al[:, 1:] & al[:, :-1]
    gap = np.hypot(np.diff(R0.x, axis=1), np.diff(R0.y, axis=1))
    # only what lies in the map counts, and the distance across the ray, not along it
    across = np.abs(np.diff(R0.y, axis=1) * R0.cos[:, :-1] - np.diff(R0.x, axis=1) * R0.sin[:, :-1])
    m = both & (inside[:, 1:] | inside[:, :-1])
    most = np.where(m, np.minimum(across, gap), 0.0).max(0)
    need = hit[1:] | hit[:-1]
    n = np.clip(np.ceil(np.maximum(most, d0) / (0.6 * co.grid.step)), 1, 48).astype(int)
    ends = R0.last[1:] != R0.last[:-1]
    n = np.where(ends & (np.abs(R0.last[1:] - R0.last[:-1]) * 2.0 * fine > TIP_RUN), np.maximum(n, 16), n)
    qs = [q[i] + d0 * np.arange(n[i]) / n[i] for i in np.nonzero(need)[0]]
    qs = np.concatenate(qs + [q[np.nonzero(need)[0][-1:] + 1]])
    return shoot(qs), R0


def _go_round(co: _Coast, wave: Group, tab: _Table, R: _Rays, K, main, have, most: int):
    """What gets round the ends of islands, headlands and breakwaters. ``main`` = the lit field's channels, ``have`` where
    it is. Returns (channels, the factor on K, where a fan reached, the fans); a generator, as ``_group_maps``."""
    tips = [tp for tp in _tips(R, co.box, co.gr) if _shaded(co, R, tp, have)]
    if len(tips) > most:
        keep = sorted(sorted(range(len(tips)), key=lambda i: (-tips[i].run, i))[:most])
        tips = [tips[i] for i in keep]
    lit = have
    factor = np.where(lit, 1.0, 0.0)
    if not tips:
        return main, factor, np.zeros_like(have), []
    g = co.grid
    c, s = math.cos(wave.angle), math.sin(wave.angle)
    plane = wave.k * (c * co.X + s * co.Y)
    phase = main["dphi"] + plane
    best = np.full(have.shape, np.inf)
    out = {n: v.copy() for n, v in main.items()}
    reached = np.zeros_like(have)
    fine = min(4.0, g.step)
    # all the fans at once: into the shadow up to 160 degrees, 90 to the lit side
    turns, start = [], []
    for tp in tips:
        j, r = tp.step, tp.ray
        x, y = float(R.x[j, r]), float(R.y[j, r])
        reach = max(math.hypot(x - bx, y - by) for bx in co.box[0::2] for by in co.box[1::2])
        N = int(min(FAN, max(181, math.radians(250.0) * reach / (2.0 * g.step))))    # (_between fills in)
        turns.append(np.radians(np.linspace(-90.0, 160.0, N)))                         # + into the shadow
        a = math.atan2(float(R.sin[j, r]), float(R.cos[j, r]))
        start.append(np.stack([np.full(N, x), np.full(N, y), a - tp.lit * turns[-1], np.full(N, float(R.phi[j, r])),
                               np.full(N, float(R.time[j, r]))]))
    A = _trace(co.gr, tab, *np.concatenate(start, 1), lambda _j: fine, co.box,
               int(1.6 * math.hypot(g.nx, g.ny) * g.step / fine), np.concatenate(turns))
    ends = np.cumsum([0] + [len(t) for t in turns])
    parts = []
    for no, (tp, i0, i1) in enumerate(zip(tips, ends[:-1], ends[1:])):
        if no % 4 == 0:
            yield
        j, r = tp.step, tp.ray
        n = max(int(A.last[i0:i1].max()), 0) + 1
        F = _Rays(*(getattr(A, m)[:n, i0:i1] for m in ("x", "y", "phi", "time", "cos", "sin", "k", "icg")),
                  last=A.last[i0:i1], land=A.land[i0:i1], ds=A.ds[:n - 1], q=A.q[i0:i1])
        k_tip = float(K[j, r]) * math.sqrt(float(R.icg[j, r]))
        nu = 2.0 * np.sqrt(np.maximum(F.phi - F.phi[0], 0.0) / math.pi) * np.sin(F.q[None, :] / 2.0)
        ph, ex, got = _put(g, F, (wave.k, wave.angle), {
            "nu": nu, "side": np.broadcast_to(-F.q[None, :], F.x.shape), "K": k_tip / np.sqrt(F.icg), "tau": F.time - (F.x * c + F.y * s) / tab.cg_ref,
            "turn": float(_side(co, wave, tab, R.q[r])) - wave.k * (F.y * c - F.x * s)})
        ex["dphi"] = ph
        names = ["dphi"] + [n for n in ex if n != "dphi"]
        v, got = _grow(np.stack([ex[n] for n in names]), got, 3, need=3)
        ex = dict(zip(names, v))
        # where the wave comes straight too, how much longer the way round the end is says how near the shadow lies
        late = np.sqrt(2.0 * np.maximum(ex["dphi"] + plane - phase, 0.0) / math.pi)
        nu = np.where(lit, late, ex.pop("nu"))
        # far out in the light, or far to the side: all of it
        t = np.clip(np.maximum((late - 2.0) / 3.0, (ex.pop("side") - math.radians(45.0)) / math.radians(40.0)), 0.0, 1.0)
        e = np.where(lit, knife_edge(nu) * (1.0 - t * t * (3.0 - 2.0 * t)), knife_edge(nu))
        parts.append((np.where(got, e, 0.0), np.where(got, np.abs(nu), np.inf)))
        win = got & ~lit & (ex["dphi"] < best)
        best = np.where(win, ex["dphi"], best)
        for n in out:
            out[n] = np.where(win, ex[n], out[n])
        reached |= got & ~lit
    number = {id(tp): i for i, tp in enumerate(tips)}
    light = np.ones(have.shape)
    dark = np.zeros(have.shape)
    for ob in _pairs(tips):
        sh = [parts[number[id(tp)]] for tp in ob]
        near = np.argmin([v[1] for v in sh], 0)                   # a lit point stands beside the end it is nearest to
        total = np.zeros(have.shape)
        for m, (e, nu) in enumerate(sh):
            total += np.where(lit & (near == m), 1.0 - e, e)
        total = np.minimum(total, 1.0)
        some = np.min([v[1] for v in sh], 0) < np.inf
        light *= np.where(some, total, 1.0)
        dark = np.maximum(dark, np.where(some, total, 0.0))      # behind several: what gets round the most open one
    return out, np.where(lit, light, np.where(reached, dark, 0.0)), reached, [A]


def _group_maps(co: _Coast, wave: Group, open_depth: float, most: int = MAX_TIPS):
    """One group's maps: a dict of arrays + ``seen`` (a generator: it yields between its pieces)."""
    g = co.grid
    tab = _Table(wave.wave, wave.k, open_depth)
    c, s = math.cos(wave.angle), math.sin(wave.angle)
    R, R0 = _main_rays(co, wave, tab)
    yield
    names = ("dphi", "K", "tau", "turn")
    zero = np.zeros((g.ny, g.nx))
    new = co.from_land(wave.wave, wave.angle)
    if R is None:                                  # from the land, or nothing gets here: only what the wind makes anew
        out = {"dphi": zero, "K": np.where(co.wet, new, 0.0), "tau": zero, "turn": zero}
        return dict({n: out[n].astype(np.float32) for n in names}, seen=co.seen(R0), lit=np.zeros_like(co.wet))
    b = np.maximum(np.abs(_spread(R)), B_MIN)      # (past a focus the rays lie the other way round)
    K = np.sqrt(R.icg * tab.cg_ref / b)
    yield
    ph, ex, have = _put(g, R, (wave.k, wave.angle), {
        "K": K, "tau": R.time - (R.x * c + R.y * s) / tab.cg_ref,
        "turn": _side(co, wave, tab, R.q)[None, :] - wave.k * (R.y * c - R.x * s)})
    ex["dphi"] = ph
    k_here = tab(np.maximum(co.depth, H_STOP).ravel())[0].reshape(co.depth.shape)
    v = _first(np.stack([ex[n] for n in names]), have, wave.k * (c * co.X + s * co.Y), k_here, g.step)
    v, have = _grow(v, have, 2, need=5)
    main = dict(zip(names, v))
    yield
    out, factor, reached, fans = yield from _go_round(co, wave, tab, R, K, main, have, most)
    got = have | reached
    out["K"] = out["K"] * factor
    # small gaps between rays that run apart, and the last step to the waterline
    v, got = _grow(np.stack([out[n] for n in names]), got, 3, need=3, where=co.wet)
    if reached.any():                              # where a fan's rays cross each other: the middle one of the nine
        v = _middle(v, got, got & ~have)
    out = dict(zip(names, v))
    weak = co.wet & ~got
    out["K"] = np.where(got, np.where(factor < 1.0, np.maximum(out["K"], new), out["K"]), np.where(weak, new, 0.0))
    # where two wave trains meet the phase jumps: no wall of water there, the height goes down to what the slope allows
    seam = np.ones_like(zero)
    d = out["dphi"]
    ok = co.wet & (co.depth > 0.3)
    for ax, kd in ((1, wave.k * c), (0, wave.k * s)):
        a = [slice(None)] * 2
        z = [slice(None)] * 2
        a[ax], z[ax] = slice(1, None), slice(None, -1)
        a, z = tuple(a), tuple(z)
        jump = np.abs(d[a] - d[z] + kd * g.step)
        may = 1.4 * np.maximum(k_here[a], k_here[z]) * g.step + 0.4
        f = np.where(ok[a] & ok[z], np.minimum(may / np.maximum(jump, 1e-9), 1.0) ** 2, 1.0)
        seam[a] = np.minimum(seam[a], f)
        seam[z] = np.minimum(seam[z], f)
    out["K"] = out["K"] * seam
    # up the beach: the phase and the height of the water beside it (the swash's own clock)
    maps = {n: co.up_beach(out[n]).astype(np.float32) for n in names}
    maps["seen"] = co.seen(R0, R, *fans)
    maps["lit"] = have
    return maps


# ---------------------------------------------------------------------------------------------------- breaking

def breaking_share(hrms, h):
    """The share of the waves that break (Baldock et al. 1998): exp(-(Hb / Hrms)^2), Hb = ``GAMMA`` x depth."""
    r = GAMMA * np.maximum(h, 1e-6) / np.maximum(hrms, 1e-9)
    return np.exp(-np.minimum(r * r, 700.0))


def _white(hrms, h):
    """White water 0 … 1: the root of the share that breaks, 1 where the waves are as high as the depth lets them be."""
    full = breaking_share(HS_MAX_H / math.sqrt(2.0), 1.0)
    return np.minimum(np.sqrt(breaking_share(hrms, h) / full), 1.0)


def _loss(hrms, h, f):
    """Energy lost (over rho g, m^2/s): 1/4 f Qb (Hb^2 + Hrms^2) (Baldock et al. 1998, alpha 1; f = 1 / Tp)."""
    hb = GAMMA * np.maximum(h, 0.0)
    return 0.25 * f * breaking_share(hrms, h) * (hb * hb + hrms * hrms)


def _break(co: _Coast, hs0, R, tab, tp: float):
    """(share of the height left, white water 0 … 1) on the map: the energy loss followed along the main group's rays;
    where none came, what the depth there allows."""
    g = co.grid
    h = co.depth
    cap = np.where(hs0 > 1e-6, np.minimum(HS_MAX_H * np.maximum(h, 0.0) / np.maximum(hs0, 1e-6), 1.0), 1.0)
    white0 = np.where(h > 0, _white(np.minimum(hs0, HS_MAX_H * h) / math.sqrt(2.0), h), 0.0)
    if R is None:
        return cap, white0
    x, y = R.x, R.y
    n = x.shape[0]
    al = R.alive
    fx = np.clip((x - g.x0) / g.step, 0.0, g.nx - 1.000001)
    fy = np.clip((y - g.y0) / g.step, 0.0, g.ny - 1.000001)
    inside = al & (x >= g.x0) & (y >= g.y0) & (x <= g.x0 + (g.nx - 1) * g.step) & (y <= g.y0 + (g.ny - 1) * g.step)
    j, i = fx.astype(np.int64), fy.astype(np.int64)
    u, v = fx - j, fy - i
    H = hs0
    hs = (H[i, j] * (1 - u) + H[i, j + 1] * u) * (1 - v) + (H[i + 1, j] * (1 - u) + H[i + 1, j + 1] * u) * v
    D = co.gr.depth(x, y)
    left = np.ones(x.shape[1])                     # the share of the energy left
    foam = np.zeros(x.shape[1])
    keep = np.ones_like(x)
    white = np.zeros_like(x)
    for s in range(n):
        ds = R.ds[s - 1] if s else 0.0
        E = np.maximum(hs[s] ** 2 / 16.0, 1e-12)              # rho g left out
        hr = hs[s] * np.sqrt(left / 2.0)
        lost = _loss(hr, D[s], 1.0 / tp) * R.icg[s] * ds
        go = inside[s]
        left = np.where(go, left * np.exp(-lost / np.maximum(E * left, 1e-12)), left)
        top = (HS_MAX_H * np.maximum(D[s], 0.0) / np.maximum(hs[s], 1e-9)) ** 2
        left = np.where(go, np.minimum(left, top), left)
        q = _white(hs[s] * np.sqrt(left / 2.0), D[s])
        foam = np.where(go, np.maximum(q, foam * math.exp(-ds / WHITE_RUN)), foam)
        keep[s], white[s] = np.sqrt(left), foam
    ph, ex, have = _put(g, R, (0.0, 0.0), {"keep": keep, "white": white})
    k_here = tab(np.maximum(co.depth, H_STOP).ravel())[0].reshape(co.depth.shape)
    v = _first(np.stack([ph, ex["keep"], ex["white"]]), have, 0.0, k_here, g.step)[1:]
    v, have = _grow(v, have, 3, need=3, where=co.wet)
    sat = np.where(have, np.minimum(v[0], cap), cap)
    wh = np.where(have, np.clip(v[1], 0.0, 1.0), white0)
    return np.where(co.wet, sat, 0.0), np.where(co.wet, wh, 0.0)


# ------------------------------------------------------------------------------------------------------- run-up

def _runup(co: _Coast, t: T.Terrain, sh: W.Shore, hs0, tab: _Table, tp: float):
    """Per map point near the waterline: set-up, swash and R2 (m above the still level) of the nearest shore, from the
    beach's slope there and the waves that get there (their height without shoaling and breaking = the deep-water height
    Stockdon asks for)."""
    g = co.grid
    zero = np.zeros((g.ny, g.nx))
    ii, jj = np.nonzero(sh.line)
    if not len(ii):
        return zero, zero.copy(), zero.copy(), np.zeros((g.ny, g.nx), bool)
    x = t.origin[0] + jj * t.step
    y = t.origin[1] + ii * t.step
    i = np.clip(np.round((y - g.y0) / g.step).astype(int), 0, g.ny - 1)
    j = np.clip(np.round((x - g.x0) / g.step).astype(int), 0, g.nx - 1)
    n = np.zeros((g.ny, g.nx))
    b = np.zeros((g.ny, g.nx))
    np.add.at(n, (i, j), 1.0)
    np.add.at(b, (i, j), sh.slope)
    # the waves just off the beach, taken back to deep water: Hs without breaking / the shoaling at that depth
    off = co.wet & (co.depth > 0.5)
    icg = tab(np.maximum(co.depth, 0.05).ravel())[1].reshape(co.depth.shape)
    H0 = np.where(off, hs0 / np.sqrt(icg * tab.cg_ref), 0.0)
    r = max(1, int(round(12.0 / g.step)))
    m = _box(off.astype(float), 2 * r)
    H0 = np.where(m > 1e-3, _box(H0, 2 * r) / np.maximum(m, 1e-3), 0.0)
    nn = np.maximum(_box(n, r), 0.0)
    line = n > 0
    beta = np.where(line, _box(b, r) / np.maximum(nn, 1e-9), 0.0)
    out = np.zeros((3, g.ny, g.nx))
    for a, c in zip(*np.nonzero(line)):
        r2, setup, swash = W.runup(float(H0[a, c]), tp, min(float(beta[a, c]), STEEP))
        out[:, a, c] = setup, swash, r2
    v, near = _grow(out, line, int(math.ceil(BEACH_REACH / g.step)))
    return v[0], v[1], v[2], near


def swash_level(setup, swash, phase, omega, t):
    """The water's edge on the beach (m above the still level) at time ``t``: the set-up and half the swash up and down
    with the main waves (``phase`` = ``Maps.peak_phase``)."""
    return setup + 0.5 * swash * np.sin(np.asarray(phase) - omega * t)


# --------------------------------------------------------------------------------------------------------- Maps

@dataclass
class Maps:
    """The shore's maps (the module's head says how a row is drawn). Points: ``x0 + j step``, ``y0 + i step``. ``groups``
    in the order of the maps; per row of ``rows``: ``row_group`` (-1: none), ``row_dw`` / ``row_da`` (its frequency and
    direction minus the group's; 0 for ``row_short`` rows, which are too short to be turned: only their height
    follows ``min(K, 1)``)."""
    x0: float
    y0: float
    step: float
    level: float
    rows: Rows
    groups: list
    row_group: np.ndarray
    row_dw: np.ndarray
    row_da: np.ndarray
    row_short: np.ndarray
    dphi: np.ndarray            # [group, y, x] rad
    K: np.ndarray
    tau: np.ndarray             # s
    turn: np.ndarray            # rad per rad
    depth: np.ndarray           # m under the still level, as the waves feel it
    fade: np.ndarray            # 1 = the shore's waves, 0 = the open sea
    hs: np.ndarray              # significant height after breaking, m
    sat: np.ndarray             # the share of the height left after breaking
    white: np.ndarray           # white water 0 … 1
    setup: np.ndarray           # m, near the waterline (``near``)
    swash: np.ndarray
    r2: np.ndarray
    near: np.ndarray
    peak: int                   # the group whose waves break: its phase times the white water and the swash
    key: str = ""
    made: list = field(default_factory=list)      # the groups worked out now (the others came from the old maps)
    own: np.ndarray = None      # what ``steps(old=)`` compares
    lit: np.ndarray = None
    seen: np.ndarray = None
    input: str = ""

    def read(self, a, x, y):
        """A map (or a stack) at points, bilinear; past the maps their edge's value."""
        ny, nx = a.shape[-2:]
        fx = np.clip((np.asarray(x, float) - self.x0) / self.step, 0.0, nx - 1.000001)
        fy = np.clip((np.asarray(y, float) - self.y0) / self.step, 0.0, ny - 1.000001)
        j, i = fx.astype(np.int64), fy.astype(np.int64)
        u, v = fx - j, fy - i
        return (a[..., i, j] * (1 - u) + a[..., i, j + 1] * u) * (1 - v) + \
            (a[..., i + 1, j] * (1 - u) + a[..., i + 1, j + 1] * u) * v

    def inside(self, x, y):
        ny, nx = self.fade.shape
        x, y = np.asarray(x, float), np.asarray(y, float)
        return (x >= self.x0) & (y >= self.y0) & (x <= self.x0 + (nx - 1) * self.step) & \
            (y <= self.y0 + (ny - 1) * self.step)

    def height(self, x, y, t: float, breaking: bool = True):
        """The water's height (m over the still level) at points and time ``t``: what the scene must draw (without the
        sea's sideways crest push). Outside the maps it is ``sea.height`` of the same rows."""
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        r = self.rows
        fade = np.where(self.inside(x, y), self.read(self.fade, x, y), 0.0)
        got = [self.read(a, x, y) for a in (self.dphi, self.K, self.tau, self.turn)]
        sea = np.zeros(x.shape)
        shore = np.zeros(x.shape)
        for n in range(len(r)):
            p = r.k[n] * (r.dx[n] * x + r.dy[n] * y) + r.phase[n] - r.omega[n] * t
            sea += r.amp[n] * np.sin(p)
            g = int(self.row_group[n])
            if g < 0:
                shore += r.amp[n] * np.sin(p)
            elif self.row_short[n]:
                shore += r.amp[n] * np.minimum(got[1][g], 1.0) * np.sin(p)
            else:
                shore += r.amp[n] * got[1][g] * np.sin(p + got[0][g] + self.row_dw[n] * got[2][g] +
                                                      self.row_da[n] * got[3][g])
        if breaking:
            shore *= self.read(self.sat, x, y)
        return fade * shore + (1.0 - fade) * sea

    @property
    def peak_omega(self) -> float:
        """The main group's frequency seen from the shore (rad/s; the current in it)."""
        g = self.groups[self.peak]
        w = self.rows.amp[g.rows] ** 2
        return float((w * self.rows.omega[g.rows]).sum() / w.sum())

    @property
    def peak_phase(self) -> np.ndarray:
        """The main group's phase at time 0 on the map (rad): a crest passes where sin(peak_phase - peak_omega t) = 1."""
        g = self.groups[self.peak]
        X, Y = _Grid(self.x0, self.y0, self.step, *self.fade.shape).xy()
        r = g.rows[int(np.argmax(self.rows.amp[g.rows]))]
        return self.dphi[self.peak] + g.k * (math.cos(g.angle) * X + math.sin(g.angle) * Y) + self.rows.phase[r]

    # ---- the cache file (never in the project) -------------------------------------------------------------------
    _ARRAYS = ("row_group", "row_dw", "row_da", "row_short", "dphi", "K", "tau", "turn", "depth", "fade", "hs", "sat",
               "white", "setup", "swash", "r2", "near", "own", "lit", "seen")
    _PLAIN = ("x0", "y0", "step", "level", "peak", "key", "input")

    def save(self, path: str) -> None:
        """Write the maps to a file (whole or not at all)."""
        head = {n: getattr(self, n) for n in self._PLAIN}
        head["version"] = VERSION
        head["groups"] = [[g.wave, g.angle, g.k, g.rows] for g in self.groups]
        arr = {n: getattr(self, n) for n in self._ARRAYS}
        for n in Rows.__dataclass_fields__:
            arr["rows_" + n] = getattr(self.rows, n)
        part = f"{path}.{os.getpid()}.part"
        try:
            with open(part, "wb") as f:
                np.savez(f, head=np.array(json.dumps(head)), **arr)
            os.replace(part, path)
        finally:
            if os.path.exists(part):
                os.remove(part)

    @classmethod
    def load(cls, path: str) -> "Maps | None":
        """The maps of a file, or None when it is not there, damaged or of another version (then make them again)."""
        try:
            with np.load(path, allow_pickle=False) as z:
                head = json.loads(str(z["head"]))
                if head.pop("version") != VERSION:
                    return None
                groups = [Group(w, a, k, list(r)) for w, a, k, r in head.pop("groups")]
                rows = Rows(**{n: z["rows_" + n] for n in Rows.__dataclass_fields__})
                return cls(rows=rows, groups=groups, **head, **{n: z[n] for n in cls._ARRAYS})
        except Exception:  # noqa: BLE001 – any broken file (cut short, not a zip, fields missing) = no maps
            return None


# --------------------------------------------------------------------------------------------------- making them

def map_step(t: T.Terrain) -> float:
    x0, y0, x1, y1 = t.rect
    long = max(x1 - x0, y1 - y0)
    return next((s for s in MAP_STEPS if long / s <= MAP_N), MAP_STEPS[-1])


def _check(t, level, spec, shore=None, groups=GROUPS, step=None):
    if not isinstance(t, T.Terrain):
        raise ShoreError("The shore needs the terrain it lies on")
    if not isinstance(spec, S.Spec):
        raise ShoreError("The shore needs the sea's settings")
    vals = [spec.hs, spec.tp, spec.toward, spec.spread, spec.gamma, spec.depth, spec.height_scale, *spec.current]
    vals += [v for s in spec.swells for v in (s.hs, s.tp, s.toward, s.spread, s.gamma)]
    vals += [spec.wind_bft] if spec.wind_bft is not None else []

    def bad(v):
        return isinstance(v, bool) or not isinstance(v, (int, float, np.integer, np.floating)) or not math.isfinite(v)
    if any(bad(v) for v in vals):
        raise ShoreError("The sea's settings must be numbers")
    if bad(level):
        raise ShoreError("The sea's level must be a number")
    if bad(groups) or groups < 1 or groups != int(groups):
        raise ShoreError("The number of wave groups must be 1 or more")
    if step is not None and (bad(step) or not 0.25 <= step <= 100.0):
        raise ShoreError("The distance between the map's points must be 0.25 to 100 m")
    if not np.isfinite(t.h).all():
        raise ShoreError("The ground has heights that are not numbers")
    if shore is not None and (shore.sea.shape != t.h.shape or abs(shore.level - float(level)) > 1e-9):
        raise ShoreError("The shore was worked out for another ground or another sea level")
    return float(level)


def _about(level, spec, step, groups, rect, tstep) -> str:
    """Everything but the heights that decides the maps, as text."""
    sea = [S.motion_key(spec), round(S.spec_bft(spec), 6)]
    return json.dumps([VERSION, sea, level, float(step), int(groups), list(rect), tstep])


def key(t: T.Terrain, level: float, spec: S.Spec, *, shore: W.Shore | None = None, groups: int = GROUPS,
        step: float | None = None) -> str:
    """A short name for these maps: the same ground, level and sea give the same one. Ground higher above the sea than
    the waves run up, and the depth where no wave feels it, are not in it – a hill moved inland changes nothing.
    '' without a coast."""
    level = _check(t, level, spec, shore, groups, step)
    sh = shore if shore is not None else W.shore(t, level, spec)
    rows = rows_of(spec)
    if not _coast(sh, rows):
        return ""
    return _key(t, level, spec, sh, _long(rows), _about(level, spec, step or map_step(t), groups, t.rect, t.step))


def _key(t, level, spec, sh, long_wave, about) -> str:
    need = min(spec.depth, FEEL * long_wave) if spec.depth > 0 else FEEL * long_wave
    beside = _any(sh.sea, int(math.ceil((2.0 * SMOOTH + 8.0) / t.step)))      # dry ground further in is never read
    d = np.where(beside, _depths(t, level, sh.sea, need), DRY)
    m = hashlib.sha1(about.encode())
    m.update(np.packbits(sh.sea).tobytes())
    m.update(d.tobytes())
    m.update(np.asarray(sh.slope, float).tobytes())
    return m.hexdigest()[:16]


def _long(rows: Rows) -> float:
    w = rows.wave[rows.amp > 0]
    return 2.0 * math.pi * G / float(w.min()) ** 2 if len(w) else 0.0


def _coast(sh: W.Shore, rows: Rows) -> bool:
    return bool(sh.sea.any() and sh.line.any() and (rows.amp > 0).any())


def steps(t: T.Terrain, level: float, spec: S.Spec, *, shore: W.Shore | None = None, old: Maps | None = None,
          groups: int = GROUPS, step: float | None = None):
    """Make the maps in pieces: a generator that yields (done 0 … 1, words) after each piece – stop by not asking on – and
    returns the ``Maps`` (``StopIteration.value``; None without a coast). ``shore`` = ``water.shore`` of the same three
    if there is one; ``old`` = the maps before a change: a group whose rays never came near a changed place is taken
    from them as it is (``Maps.made`` = the groups worked out again)."""
    level = _check(t, level, spec, shore, groups, step)
    sh = shore if shore is not None else W.shore(t, level, spec)
    rows = rows_of(spec)
    if not _coast(sh, rows):
        return None
    step = float(step or map_step(t))
    about = _about(level, spec, step, groups, t.rect, t.step)
    long_wave = _long(rows)
    k = _key(t, level, spec, sh, long_wave, about)
    if old is not None and old.key == k:
        return old
    gr = Ground(t, level, sh.sea, spec.depth, long_wave)
    co = _Coast(gr, step, S.spec_bft(spec))
    gs = group_rows(rows, spec.depth, groups)
    e_ = np.array([float((rows.amp[gp.rows] ** 2).sum()) for gp in gs])
    ends = np.clip(np.ceil(TIPS * e_ / max(float(e_.sum()), 1e-12)), 3, MAX_TIPS).astype(int)
    yield 0.04, "Reading the coast"

    # what changed since the old maps, in blocks; None = everything
    diff = None
    if old is not None and old.input == about and old.own is not None and old.own.shape == gr.own.shape:
        e = np.zeros(gr.own.shape, bool)
        e[0], e[-1], e[:, 0], e[:, -1] = True, True, True, True
        ch = old.own != gr.own
        if not (ch & e).any() and ((old.own > 0) == (gr.own > 0)).all():
            diff = ch
    names = ("dphi", "K", "tau", "turn", "lit")
    got, seen, made = [], [], []
    shape = (g_ := co.grid).ny, g_.nx
    for n, gp in enumerate(gs):
        reuse = False
        if diff is not None and n < len(old.dphi):
            cap = min(spec.depth, FEEL * 2 * math.pi * G / gp.wave ** 2) if spec.depth > 0 else FEEL * 2 * math.pi * G / gp.wave ** 2
            ch = _any(np.minimum(old.own, np.float32(cap)) != np.minimum(gr.own, np.float32(cap)), 2)
            i, j = np.nonzero(ch)
            i, j = (i * gr.g // BLOCK).astype(int), (j * gr.g // BLOCK).astype(int)
            reuse = not old.seen[n][i, j].any()
        if reuse:
            got.append({m: getattr(old, m)[n] for m in names})
            seen.append(old.seen[n])
        else:
            job = _group_maps(co, gp, spec.depth, ends[n])
            part = 0
            while True:
                try:
                    next(job)
                except StopIteration as e_:
                    m = e_.value
                    break
                part += 1
                yield 0.04 + 0.86 * (n + part / (part + 2.0)) / len(gs), f"Waves {n + 1} of {len(gs)}"
            got.append(m)
            seen.append(m["seen"])
            made.append(n)
        yield 0.04 + 0.86 * (n + 1) / len(gs), f"Waves {n + 1} of {len(gs)}"
    st = {m: np.stack([a[m] for a in got]) for m in names}

    # each row's group; a row too short for a phase of its own follows the height of the group nearest in direction
    N = len(rows)
    row_group = np.full(N, -1)
    dw, da = np.zeros(N), np.zeros(N)
    for n, gp in enumerate(gs):
        for r in gp.rows:
            row_group[r] = n
            dw[r] = rows.wave[r] - gp.wave
            da[r] = (rows.angle[r] - gp.angle + math.pi) % (2.0 * math.pi) - math.pi
    short = (row_group < 0) & (rows.amp > 0)
    for r in np.nonzero(short)[0]:
        d = np.abs((rows.angle[r] - np.array([g.angle for g in gs]) + math.pi) % (2.0 * math.pi) - math.pi)
        row_group[r] = int(np.argmin(d))
    E = np.zeros(shape)
    for n in range(len(gs)):
        own = row_group == n
        Kn = st["K"][n].astype(float)
        E += float((rows.amp[own & ~short] ** 2).sum()) * Kn ** 2
        E += float((rows.amp[own & short] ** 2).sum()) * np.minimum(Kn, 1.0) ** 2
    hs0 = np.sqrt(8.0 * E)

    # the group that brings the most energy to the coast: its rays carry the breaking
    shallow = co.wet & (co.depth < max(3.0, 2.0 * sh.hs)) & (co.apron_mask())
    score = [float((rows.amp[g.rows] ** 2).sum()) * (float((st["K"][n][shallow] ** 2 * st["lit"][n][shallow]).mean())
                                                    if shallow.any() else 1.0) for n, g in enumerate(gs)]
    peak = int(np.argmax(score))
    tab = _Table(gs[peak].wave, gs[peak].k, spec.depth)
    yield 0.94, "Where they break"
    tp = 2.0 * math.pi / gs[peak].wave
    sat, white = _break(co, hs0, _main_rays(co, gs[peak], tab)[0], tab, tp)
    yield 0.97, "Where they run up the beach"
    setup, swash, r2, near = _runup(co, t, sh, hs0, tab, sh.tp)
    X0, Y0, X1, Y1 = t.rect
    out = np.maximum(np.maximum(X0 - co.X, co.X - X1), np.maximum(Y0 - co.Y, co.Y - Y1))
    u = np.clip(1.0 - out / (co.apron * step), 0.0, 1.0)
    f32 = np.float32
    return Maps(co.grid.x0, co.grid.y0, step, level, rows, gs, row_group, dw, da, short, st["dphi"], st["K"], st["tau"],
                st["turn"], co.depth.astype(f32), (u * u * (3.0 - 2.0 * u)).astype(f32), (hs0 * sat).astype(f32),
                sat.astype(f32), white.astype(f32), setup.astype(f32), swash.astype(f32), r2.astype(f32), near, peak, k,
                made, gr.own, st["lit"], np.stack(seen), about)


def make(t: T.Terrain, level: float, spec: S.Spec, *, tick=None, **kw) -> Maps | None:
    """``steps`` in one go. ``tick(done, words)`` is called after each piece; False stops it (None comes back)."""
    job = steps(t, level, spec, **kw)
    while True:
        try:
            done, words = next(job)
        except StopIteration as e:
            return e.value
        if tick is not None and tick(done, words) is False:
            job.close()
            return None
