"""Where a jet of water has landed: wet, dark ground, pools, streaks down a wall, foam that lies (task 0898c). NumPy only.

**A formula of the time too.** ``spots`` = where the water came down, from when to when and how much (from the ``Hits`` of
``jets.py``); ``patches`` lays a fine grid over each surface it came down on, and notes for every place of the grid from when
on how many millimetres a second reach it – the wet place grows, water runs down a wall and over the floor below it.
``Patch.values(t)`` adds that up for a moment: a jump gives what playing gives.

The surfaces themselves are asked through ``cast(body, o, d, far) -> (distance (n,), direction (n, 3))`` (``inf``: nothing
there), so nothing here knows Blender. A *body* is a thing that moves as one; its patches are in its rest coordinates and ride
with it. Metres, seconds, millimetres of water."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import jets as J

F = np.float32
MOST_CELLS = 24000               # places on all patches of a nozzle together
MOST_EVENTS = 320000
WET_MM = 0.07                    # this much and a surface looks wet
POOL_MM = 1.2                    # from here on it stands
RUN = 3.0                        # m it runs down a wall
ABOVE = 0.004                    # m the wet skin lies over what it wets


def noise2(x, y, seed: int = 0):
    """Smooth noise 0 … 1, nodes 1 apart."""
    i, j = np.floor(x), np.floor(y)
    f, g = x - i, y - j
    i, j = i.astype(np.int64), j.astype(np.int64)
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)

    def h(a, b):
        k = (a * 73856093) ^ (b * 19349663) ^ (seed * 83492791 + 12345)
        return J._U[(k ^ (k >> 13)) % J._N, 0]
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


@dataclass
class Spots:
    """Where water came down: from ``t0`` for ``dur`` s, ``mm`` millimetres a second within ``r`` m of the way from ``p`` to
    ``to`` (the water moved on meanwhile) on body ``on``."""
    t0: np.ndarray
    dur: np.ndarray
    p: np.ndarray
    n: np.ndarray
    r: np.ndarray
    mm: np.ndarray
    on: np.ndarray
    to: np.ndarray
    bar: bool = False

    def __len__(self):
        return len(self.t0)

    def pick(self, q) -> "Spots":
        return Spots(*(getattr(self, k)[q] for k in PARTS), bar=self.bar)


PARTS = ("t0", "dur", "p", "n", "r", "mm", "on", "to")
FAST = 110.0                     # m/s: a landing place that moves faster has jumped to something else


def _join(parts) -> Spots:
    return Spots(*(np.concatenate([getattr(p, k) for p in parts]) for k in PARTS), bar=parts[0].bar)


def _next(p, n, on, dt, rows):
    """Where the water that came down at ``p`` (one row a step) moved on to within its step: the next row's place, when
    that is on the same thing and the same face; else it stays."""
    to = p.copy()
    if len(p) > 1:
        d = p[1:] - p[:-1]
        ok = (rows[1:] == rows[:-1] + 1) & (on[1:] == on[:-1]) & (np.abs((d * n[:-1]).sum(1)) < 0.3) & ((n[1:] * n[:-1]).sum(1) > 0.8) \
            & ((d * d).sum(1) < (FAST * dt[:-1]) ** 2)
        to[:-1][ok] = p[1:][ok]
    return to


def spots(paths: J.Paths, hits: J.Hits) -> Spots:
    w, R = paths.way, paths.R
    e = hits.rows(w.E)
    K = len(e)
    on = w.on[e]
    dt = np.full(K, hits.step / w.fps) if not w.still else np.full(K, 1e6)
    litres = paths.spec.flow / 60.0
    ray = np.broadcast_to(np.arange(R), (K, R))
    age = hits.age
    good = (age < J.NONE / 2) & (hits.on >= 0) & (on[:, None] > 0.02)
    gone = J._gone(paths, ray.ravel(), np.minimum(age, 60).ravel())
    wide = J._wide(paths, ray.ravel(), np.minimum(age, 60).ravel(), gone)[0].reshape(K, R)
    t0 = (e / w.fps)[:, None] + age
    if paths.k.shape == J.JET:                                   # the rays of a full jet come down as one …
        same = good.all(1) & (hits.on == hits.on[:, :1]).all(1) & ((hits.n * hits.n[:, :1]).sum(-1) > 0.75).all(1)
        c = hits.at.mean(1)
        far = np.sqrt(((hits.at - c[:, None]) ** 2).sum(-1)).max(1)
        same &= far < 6 * wide[:, 0] + 1.0
        r = np.maximum(wide.mean(1) * 0.9 + 0.35 * far, 0.05)
        q = np.flatnonzero(same)
        got = [_merge(Spots(t0[q].mean(1), dt[q], c[q], hits.n[q, 0], r[q], (litres * on / (math.pi * r * r))[q], hits.on[q, 0],
                            _next(c[q], hits.n[q, 0], hits.on[q, 0], dt[q], q)))]
        good = good & ~same[:, None]                             # … or each on its own thing
    else:
        got = []
    bar = paths.k.shape == J.BAR
    skip = 2 if R > 20 and not bar else 1                                    # (they lie closer together than one splashes)
    share = litres / len(range(0, R, skip))
    for c in range(0, R, skip):
        q = np.flatnonzero(good[:, c])
        if len(q):
            r = np.maximum(wide[q, c] * (1.0 if R > 10 else 0.8), 0.17)
            if bar:
                # The fan has actual outer hits. A wide minimum splash at each
                # of those hits makes a square-ended roller mark.
                r = np.clip(wide[q, c] * 1.65, .13, .45)
                # The outer half fans scatter a little water beyond the main strip.
                if c in (0, R - 1):
                    r = np.minimum(.45, r * 1.7)
            p, n, b = hits.at[q, c], hits.n[q, c], hits.on[q, c]
            got.append(_merge(Spots(t0[q, c], dt[q], p, n, r, share * on[q] / (math.pi * r * r), b, _next(p, n, b, dt[q], q))))
    if got:
        lane = _join(got)
        lane.bar = bar
        return lane
    return Spots(*(np.zeros(0) for _ in range(2)), np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0), np.zeros(0),
                                        np.zeros(0, np.int64), np.zeros((0, 3)))


def _merge(s: Spots) -> Spots:
    """A nozzle that stands still wets one place for long, not a place at every picture."""
    n = len(s)
    if n < 2:
        return s
    # (from the first of a run: a slow swing makes a new spot every third of its width)
    new = np.zeros(n, bool)
    new[0], k = True, 0
    p, r, on, end = s.p, s.r, s.on, s.t0 + s.dur
    for i in range(1, n):
        if on[i] != on[k] or s.t0[i] > end[i - 1] + 0.35 or s.t0[i] < s.t0[i - 1] \
                or abs(p[i, 0] - p[k, 0]) + abs(p[i, 1] - p[k, 1]) + abs(p[i, 2] - p[k, 2]) > 0.35 * r[k]:
            new[i], k = True, i
    a = np.flatnonzero(new)
    last = np.r_[a[1:], n] - 1
    dur = np.maximum(end[last] - s.t0[a], 1e-3)
    mm = np.add.reduceat(s.mm * s.dur, a) / dur
    return Spots(s.t0[a], dur, s.p[a], s.n[a], s.r[a], mm, s.on[a], s.to[last])


@dataclass
class Patch:
    body: int
    up: bool                     # a floor (else a wall)
    P: np.ndarray                # (n, 3) in the body's rest coordinates, on the surface
    N: np.ndarray                # (n, 3)
    faces: np.ndarray            # (m, 4)
    edge: np.ndarray             # (n,) 0 at the rim of the grid
    cell: np.ndarray             # events: which place …
    t0: np.ndarray               # … from when …
    dur: np.ndarray
    mm: np.ndarray               # … millimetres a second
    rnd: np.ndarray              # (n, 2) noise per place: how low it lies, how lumpy foam lies there
    foam: bool = False
    size: float = 0.1            # m between two places
    fringe: np.ndarray | None = None  # spray bar coverage per event
    trails: np.ndarray | None = None  # events carrying a rivulet

    def values(self, t: float) -> np.ndarray:
        """(n, 3): how wet 0 … 1, pool or running sheen 0 … 1, how high foam lies (m)."""
        k = int(np.searchsorted(self.t0, t))                     # (sorted by t0)
        mm = np.bincount(self.cell[:k], self.mm[:k] * np.minimum(t - self.t0[:k], self.dur[:k]), len(self.P))
        out = np.empty((len(self.P), 3), F)
        out[:, 0] = (1 - np.exp(-mm / WET_MM)) * self.edge
        if self.fringe is not None:
            # Add overlapping fans only after they arrive. A later pass may
            # darken an edge, but must not change an earlier picture.
            cover = np.bincount(self.cell[:k], self.fringe[:k], len(self.P))
            out[:, 0] *= 1 - np.exp(-1.6 * cover)
        low = self.rnd[:, 0] if self.up else 1.0
        deep = np.clip((mm - POOL_MM * (0.5 + 5 * low)) / 6.0, 0, 1)
        out[:, 1] = (deep if self.up else 0.0) * self.edge
        if self.trails is not None:
            # Glints travel down with the arrival front and drain off.
            # The stain itself remains when no more water is moving.
            q = self.trails[:np.searchsorted(self.trails, k)]
            age = t - self.t0[q]
            live = age < self.dur[q] + 1.1
            q, age = q[live], age[live]
            light = (.15 + .85 * (.5 + .5 * np.cos(age * 19)) ** 4) * (1 - J._smooth(age - self.dur[q], 0, 1.1))
            out[:, 1] = out[:, 0] * np.minimum(np.bincount(self.cell[q], light, len(self.P)), 1.)
        out[:, 2] = np.minimum(mm * 0.022, 0.30 if self.up else 0.05) * (0.35 + 1.0 * self.rnd[:, 1]) * self.edge if self.foam else 0.0
        return out


def _axes(n, up: bool):
    if up:
        return np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])
    n = n / max(np.linalg.norm(n), 1e-9)
    v = np.array([0, 0, 1.0]) - n * n[2]
    v = v / max(np.linalg.norm(v), 1e-9)
    return np.cross(v, n), v, n


# Fraction of the wet radius either side of the impact and terminal speed
# down the face in m/s. The same paths feed both skins.
_TRAILS = ((-.69, .74), (-.34, 2.45), (.04, 1.54), (.29, 1.04), (.64, 2.19))


def _channel(x):
    """Nearby splashes collect into the same little channels on a face."""
    slot = np.rint(x / .176)
    return slot * .176 + .024 * np.sin(slot * 8.19)


def _delay(drop, speed):
    """Accelerate under gravity, then slide at a limited speed."""
    t = speed / J.G
    return np.sqrt(2 * np.minimum(drop, .5 * speed * t) / J.G) + np.maximum(drop / speed - .5 * t, 0)


def run_off(s: Spots, cast) -> Spots:
    """Trace each rivulet to the first floor below its own foot."""
    q = np.flatnonzero(np.abs(s.n[:, 2]) < 0.7)
    if not len(q):
        return s
    q = q[np.linspace(0, len(q) - 1, min(len(q), 400)).astype(int)]
    parts = [s]
    for b in np.unique(s.on[q]):
        i = np.repeat(q[s.on[q] == b], len(_TRAILS))
        shift, speed = np.tile(_TRAILS, (len(i) // len(_TRAILS), 1)).T
        out = s.n[i] * [1, 1, 0]
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
        across = np.cross([0, 0, 1.], out)
        u = (across * s.p[i]).sum(1)
        offset = _channel(u + shift * s.r[i]) - u
        o = s.p[i] + out * .075 + across * offset[:, None]
        z, n, on = cast(int(b), o, np.array([0, 0, -1.0]), 60., any_body=True)
        ok = (z >= 0) & (z <= 60.) & (n[:, 2] > 0.7)
        if ok.any():
            i, z = i[ok], z[ok]
            at = o[ok] - np.array([0, 0, 1.0]) * z[:, None]
            r = s.r[i] * .50 + .29
            parts.append(Spots(s.t0[i] + _delay(z, speed[ok]), s.dur[i], at, n[ok], r,
                               s.mm[i] * (s.r[i] / r) ** 2 * (.6 / len(_TRAILS)), on[ok], at))
    return _join(parts)


def patches(s: Spots, cast, foam: bool = False, most: int = MOST_CELLS) -> list:
    """The grids over what became wet. Spots on one body that face alike share a grid."""
    if not len(s):
        return []
    up = s.n[:, 2] > 0.7
    az = np.round(np.arctan2(s.n[:, 1], s.n[:, 0]) / (math.pi / 4)).astype(int) % 8
    z = np.round(s.p[:, 2] / 0.6).astype(int)                    # floors one above the other are not one floor
    off = np.round((s.p * s.n).sum(1) / 0.5).astype(int)
    keys = np.stack([s.on, np.where(up, 9, az), np.where(up, 0, off)], 1)
    kinds, which = np.unique(keys, axis=0, return_inverse=True)
    which = which.ravel()
    groups = []
    for g in range(len(kinds)):
        i = np.flatnonzero(which == g)
        if up[i[0]]:                                             # floors: steps in height part them, a slope does not
            levels, li = np.unique(z[i], return_inverse=True)
            part = np.cumsum(np.r_[0, np.diff(levels) > 2])[li.ravel()]
            groups += [(True, i[part == c]) for c in np.unique(part)]
        else:
            groups.append((False, i))
    groups.sort(key=lambda g: -float((s.mm[g[1]] * np.minimum(s.dur[g[1]], 30) * s.r[g[1]] ** 2).sum()))
    groups = groups[:12]
    out = []
    # one size for all: small spots fine, together within ``most``
    area = sum(_area(s.pick(i), u) for u, i in groups)
    fine = float(np.clip(np.median(s.r) / 6.0, 0.025, 0.35))
    size = max(fine, math.sqrt(area / most))
    for u, i in groups:
        part = s.pick(i)
        # A long sweep across the road must not make wall cells wider than
        # the rivulets. Give the smaller surfaces their own bounded grid.
        cell = size if u else min(size, max(.026, math.sqrt(_area(part, False) / (most * .6))))
        p = _patch(part, u, cell, cast, foam)
        if p is not None:
            out.append(p)
    return out


SPREAD, SLOW = 2.1, 0.24


def _area(s: Spots, up: bool) -> float:
    r = s.r * (SPREAD if up else 1.3)
    m = max(float(np.median(r)), 0.05)
    many = np.minimum(np.ceil(np.linalg.norm(s.to - s.p, axis=1) / m).astype(int) + 1, 40)
    i = np.repeat(np.arange(len(s)), many)
    f = (np.arange(len(i)) - np.repeat(np.cumsum(many) - many, many)) / many[i]
    p = s.p[i] + (s.to[i] - s.p[i]) * f[:, None]
    p = p[:, :2] if up else p
    # overlapping spots count once: cells of the spots' own size
    q = np.unique(np.floor(p / max(float(np.median(r)), 0.05)).astype(int), axis=0)
    return float(len(q) * np.median(r) ** 2 * 2.4 + (0 if up else RUN * 2 * float(np.median(r)) * len(np.unique(q[:, :2], axis=0))))


def _patch(s: Spots, up: bool, size: float, cast, foam: bool):
    U, V, N = _axes(s.n.mean(0), up)
    o = s.p[0]
    uv = np.stack([(s.p - o) @ U, (s.p - o) @ V], 1)
    go = np.stack([(s.to - s.p) @ U, (s.to - s.p) @ V], 1)
    far = np.linalg.norm(go, axis=1)
    ev_i, ev_c, ev_t, ev_m, ev_d = [], [], [], [], []
    ev_weight, ev_trail = [], []
    budget = MOST_EVENTS / max(len(s), 1)
    for k in range(len(s)):
        r0 = float(s.r[k])
        long = float(s.dur[k])
        reach = r0 * (min(1 + SLOW * math.sqrt(long * 2 + 0.6), SPREAD)) * 1.25
        down = 0.0 if up else RUN
        n = (2 * reach / size + 1) * ((2 * reach + down + far[k]) / size + 1)
        skip = 1
        if n > budget * 4:                                       # (very many big spots: every other place, the ones between follow)
            skip = min(int(math.ceil(math.sqrt(n / (budget * 4)))), 3)
        gu, gv = go[k]
        a0, a1 = math.floor((uv[k, 0] + min(gu, 0) - reach) / size), math.ceil((uv[k, 0] + max(gu, 0) + reach) / size)
        b0, b1 = math.floor((uv[k, 1] + min(gv, 0) - reach - down) / size), math.ceil((uv[k, 1] + max(gv, 0) + reach) / size)
        A, B = np.meshgrid(np.arange(a0, a1 + 1, skip), np.arange(b0, b1 + 1, skip), indexing="ij")
        A, B = A.ravel(), B.ravel()
        x, y = A * size, B * size
        du, dv = x - uv[k, 0], y - uv[k, 1]
        along = np.clip((du * gu + dv * gv) / far[k] ** 2, 0, 1) if far[k] > 1e-4 else 0.0
        du, dv = du - along * gu, dv - along * gv
        wx, wy = (x + o @ U), (y + o @ V)
        rough = 0.78 + 0.34 * noise2(wx / (r0 * 0.7), wy / (r0 * 0.7), 3) + 0.22 * noise2(wx / (r0 * 0.22), wy / (r0 * 0.22), 4)
        d = np.sqrt(du * du + dv * dv) / r0 * rough
        late = np.where(d > 1, ((d - 1) / SLOW) ** 2, 0.0)
        late = late + along * long
        m = np.where(d < 1, 1.3 - 0.6 * d * d, 0.7 / np.maximum(d, 1) ** 2) / (1 + 2 * far[k] / (math.pi * r0))
        ok = (d < SPREAD) & (late < long * 3 + 0.6)
        if up and s.bar:
            # Thin the deposit continuously to zero at the outer rim of
            # each fan. Adjacent landings still add up across the middle.
            edge = d / 1.5
            m *= np.maximum(0, 1 - edge ** 2) ** 3
            ok &= edge < 1
        if not up:
            # Keep a dry border on either side of a trail so the mesh can
            # show a stripe even where it is only one cell wide.
            drop = np.maximum(0, uv[k, 1] - y)
            band = (drop > 0) & (drop <= RUN) & (np.abs(x - uv[k, 0]) < r0 + .11 + 2 * size)
            m = np.where(ok, m, 0.)
            late = np.where(ok, late, np.inf)
            width = max(1.05 * size, min(.043, r0 * .09))
            wander = .013 * np.sin(12 * wy + 5 * wx) * np.minimum(drop, 1.)
            thread = np.zeros(len(x), bool)
            for shift, speed in _TRAILS:
                channel = _channel(s.p[k] @ U + shift * r0)
                side = np.abs(wx - channel + wander) / width
                line = band & (side < 1)
                thread |= line & (side < .75) & (drop > .6 * r0)
                late = np.where(line, np.minimum(late, _delay(drop, speed)), late)
                m = np.where(line, np.maximum(m, .22 * (1 - side ** 2)), m)
            ok |= band
            late = np.where(np.isfinite(late), late, 0.)
        q = np.flatnonzero(ok)
        if not up:
            ev_trail.append(thread[q])
        if s.bar and up:
            weathering = noise2(wx[q] / .19, wy[q] / .19, 51)
            ev_weight.append(1 - J._smooth(edge[q] + .76 * (weathering - .5), .08, .93))
        ev_i.append(A[q])
        ev_c.append(B[q])
        ev_t.append(s.t0[k] + late[q])
        ev_m.append(m[q] * s.mm[k])
        ev_d.append(np.full(len(q), long))
    A, B = np.concatenate(ev_i), np.concatenate(ev_c)
    if not len(A):
        return None
    key = (A - A.min() + 1) * (int(B.max() - B.min()) + 4) + (B - B.min() + 1)
    uniq, first, cell = np.unique(key, return_index=True, return_inverse=True)
    cell = cell.ravel()
    A, B = A[first], B[first]
    base = o + np.outer(A * size, U) + np.outer(B * size, V)
    # how far off the surface may lie from the nearest spot: a little, more the farther away
    # (from both ends of its way)
    uv = np.concatenate([uv, uv + go])
    near = _nearest(np.stack([A * size, B * size], 1), uv)
    off = (np.concatenate([s.p, s.to])[near] - base) @ N                                 # the spot's own height
    dist = np.hypot(A * size - uv[near, 0], B * size - uv[near, 1])
    slack = 0.18 + 0.35 * dist if up else np.full(len(dist), 0.4)
    top = base + N * (off + slack)[:, None]
    got = cast(int(s.on[0]), top, -N, 2 * float(slack.max()) + 0.05)
    z, nn = got[0], got[1]
    ok = (z < 2 * slack + 0.02) & (nn @ N > 0.35)
    if ok.sum() < 4:
        return None
    P = top - N * np.where(ok, z, 0)[:, None]
    H = off + slack - np.where(ok, z, 0)
    index = {int(k): i for i, k in enumerate(uniq)}
    w = int(B.max() - B.min()) + 4
    left = np.array([[index.get(int(k), -1), index.get(int(k) + w, -1), index.get(int(k) + w + 1, -1), index.get(int(k) + 1, -1)] for k in uniq])
    full = (left >= 0).all(1)
    f = left[full]
    f = f[ok[f].all(1)]
    f = f[np.ptp(H[f], axis=1) < 0.7 * size + 0.02]              # (no skirt over a step)
    if not len(f):
        return None
    used = np.unique(f)
    new = np.full(len(P), -1)
    new[used] = np.arange(len(used))
    count = np.bincount(new[f].ravel(), minlength=len(used))
    # the grid's own rim fades, the rim of a roof does not
    lonely = np.bincount(left[full].ravel(), minlength=len(P)) < 4
    edge = np.where(lonely[used] & (count < 4), 0.0, 1.0)
    keep = new[cell] >= 0
    cell, t0, mm, dur = new[cell][keep], np.concatenate(ev_t)[keep], np.concatenate(ev_m)[keep], np.concatenate(ev_d)[keep]
    order = np.argsort(t0, kind="stable")
    x, y = P[used] @ U, P[used] @ V
    rnd = np.stack([0.65 * noise2(x / 1.7, y / 1.7, 11) + 0.35 * noise2(x / 0.45, y / 0.45, 12),
                    0.5 * noise2(x / 0.55, y / 0.55, 13) + 0.5 * noise2(x / 0.16, y / 0.16, 14)], 1)
    fringe = np.concatenate(ev_weight)[keep][order].astype(F) if ev_weight else None
    trails = np.flatnonzero(np.concatenate(ev_trail)[keep][order]) if ev_trail else None
    return Patch(int(s.on[0]), up, P[used].astype(F), nn[used].astype(F), new[f].astype(np.int32), edge.astype(F), cell[order], t0[order],
                 dur[order], mm[order], rnd.astype(F), foam, size, fringe, trails)


def _nearest(a, b) -> np.ndarray:
    """For each of ``a`` the number of the nearest of ``b`` (2D), in blocks."""
    out = np.empty(len(a), np.int64)
    step = max(int(4e6 // max(len(b), 1)), 1)
    for i in range(0, len(a), step):
        q = a[i:i + step]
        out[i:i + step] = ((q[:, None, 0] - b[None, :, 0]) ** 2 + (q[:, None, 1] - b[None, :, 1]) ** 2).argmin(1)
    return out
