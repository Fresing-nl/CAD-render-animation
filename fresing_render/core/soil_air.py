"""Dust over the live ground, and the cloud under water (task 0861c). NumPy, no Blender.

**heard(before, after, …)**: which soil moved in a picture of a ``soil.Film`` (two states of the field's tiles) – puffs start there, as
much as moved, never by a rule in time. **Air.at(k)**: all puffs in picture k, carried by the wind or the current, turned by
eddies, led round what stands in their way, sinking and thinning. **box(puffs)**: them as a small block of sight (1/m) to draw.
No clock and no dice: the same film gives the same puffs, played, jumped to or on another PC. It looks right; it is no calculation.

Places are the core's coordinates (m), z up."""

from __future__ import annotations

import math

import numpy as np

from . import soil as C

F = np.float32
BORN = 14                          # puffs a picture at most while something moves soil
KEEP = 10                          # a state is kept every so many pictures
LEAST = 2e-6                       # m³: less soil than this in a picture raises nothing
STILL = 1.5e-3                     # m: ground that sinks by less a picture is only settling
# how much of the moved soil goes up as dust, and into the water
DUSTY = {"Dry sand": 0.55, "Wet sand": 0.0, "Clay": 1.0, "Gravel": 0.30, "Mud": 0.0}
CLOUDY = {"Dry sand": 0.35, "Wet sand": 0.40, "Clay": 1.0, "Gravel": 0.20, "Mud": 1.3}
SINKS = {"Dry sand": 0.030, "Wet sand": 0.022, "Clay": 0.004, "Gravel": 0.05, "Mud": 0.003}   # m/s in water
THICK = (6.0, 2.4)                 # how fast it gets thick with the soil in it (dust, cloud); never past ``CAP`` times the slider's
CAP = 3.0
DUST_LIFE, CLOUD_LIFE = 1.8, 9.0  # s until a puff has thinned to a third
GONE = 0.03                        # of its first mass: it is taken out
UNDER = 0.08                       # m: the middle of a puff in the water stays so far under the still water
HEAD = 0.30                        # m: how high the stirred water stands over the tool's foot at first
# puffs: x, y, z, mass (m³ of soil), age (s), spread² (m²), own number, 1 = in the water
X, Y, Z, M, AGE, WIDE, OWN, WET = range(8)


def _rand(own, salt):
    return C.noise(own.astype(np.int64), np.zeros(len(own), np.int64), 900 + salt)


def sees(dust: float) -> float:
    """The thickest dust (1/m) for the slider (0 … 100 %)."""
    return 1.1 * (dust / 100.0) ** 1.4


class Thing:
    """What stands in the way: a box in its own coordinates, its place in every picture (None = not there)."""

    def __init__(self, lo, hi, path):
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        self.mid, self.half, self.path = (lo + hi) / 2, np.maximum((hi - lo) / 2, 0.03), path

    def at(self, k: int):
        k = min(max(k, 0), len(self.path) - 1)
        return self.path[k] if self.path else None


def heard(before: dict, after: dict, flat, cell: float, k: int):
    """Where soil moved from ``before`` to ``after`` in picture ``k`` (tiles as ``soil.Field.tiles``; ``flat(tile)`` = one that lay as it was):
    (n, 5) x, y, z, m³ moved, own number – or None. As plain facts: whether it is dust or a cloud is seen when it is drawn."""
    n, at, much, high = C.TILE, [], [], []
    for q in sorted(after):
        t, old = after[q], before.get(q)
        if t is old:
            continue
        d = np.abs(t[0] - (old if old is not None else flat(q))[0])
        j, i = np.nonzero(d > STILL)
        if len(i):
            at.append(np.stack([(q[0] * n + i + 0.5) * cell, (q[1] * n + j + 0.5) * cell], 1))
            much.append(d[j, i])
            high.append(t[0][j, i])
    if not at:
        return None
    at, much, high = np.concatenate(at), np.concatenate(much).astype(float), np.concatenate(high)
    run = np.cumsum(much)
    total = run[-1] * cell ** 2 / 2
    if total < LEAST:
        return None
    m = min(BORN, len(at))
    own = (np.arange(m) + BORN * k) % (1 << 22)
    pick = np.minimum(np.searchsorted(run, (np.arange(m) + _rand(own, 0)) / m * run[-1]), len(at) - 1)
    out = np.zeros((m, 5), F)
    out[:, :2] = at[pick] + (np.stack([_rand(own, 1), _rand(own, 2)], 1) - 0.5) * 2 * cell
    out[:, 2], out[:, 3], out[:, 4] = high[pick], total / m, own
    return out


class Air:
    """``born``: picture -> ``heard`` (the caller fills it as the film is worked out, and may keep it for the next ``Air``)."""

    def __init__(self, kind: str, fps: float, born: dict, wind=(0.0, 0.0), current=(0.0, 0.0), water=None, dust: float = 0.0,
                 sight: float = 0.0, ground=None, things=()):
        self.kind, self.dt, self.born = kind, 1.0 / max(fps, 0.01), born
        self.wind, self.current = np.array(wind, float), np.array(current, float)
        self.water = water                                        # the water's height; None = there is none
        self.up = DUSTY[kind] if dust > 0 else 0.0
        self.down = CLOUDY[kind] if sight > 0 and water is not None else 0.0
        self.ground, self.things = ground, list(things)
        self.kept: dict = {}
        self.k, self.now = None, np.zeros((0, 8), F)

    def on(self) -> bool:
        return self.up > 0 or self.down > 0

    def puffs(self, k: int):
        """What starts in picture ``k``."""
        a = self.born.get(k)
        if a is None:
            return None
        own, P = a[:, 4], np.zeros((len(a), 8), F)
        P[:, X:M] = a[:, :3]
        P[:, OWN] = own
        wet = P[:, Z] < self.water - 0.02 if self.water is not None else np.zeros(len(a), bool)
        P[:, WET] = wet
        P[:, Z] += np.where(wet, HEAD * _rand(own, 3), 0.06 + 0.10 * _rand(own, 3))
        if self.ground is not None:                                # (task 0920: out of a trench it starts at the ground's level, where ``_move``
            #      puts it a picture later. Its one picture 10 m down in a slot changed the size of the cells from picture to picture)
            P[:, Z] = np.maximum(P[:, Z], self.ground(P[:, X], P[:, Y]) + 0.03)
        if wet.any():
            P[wet, Z] = np.minimum(P[wet, Z], self.water - UNDER)
        P[:, WIDE] = np.where(wet, 0.13, 0.11) ** 2
        P[:, M] = a[:, 3] * np.where(wet, self.down, self.up)
        P = P[P[:, M] > 0]
        return P if len(P) else None

    # ---- on its way --------------------------------------------------------------------------------------------------
    def at(self, k: int):
        """The puffs in picture ``k`` (what moved up to it is in ``born``)."""
        near = max((q for q in self.kept if q <= k), default=None)
        if self.k is None or self.k > k or (near is not None and near > self.k):
            self.k, self.now = (near, self.kept[near]) if near is not None else (-1, np.zeros((0, 8), F))
        while self.k < k:
            self.k += 1
            self.now = self._step(self.now, self.k)
            if self.k % KEEP == 0 and self.k not in self.kept:
                self.kept[self.k] = self.now
        return self.now

    def _step(self, P, k: int):
        new = self.puffs(k)
        if len(P):
            P = self._move(P.copy(), k)
        if new is not None:
            P = np.concatenate([P, new]) if len(P) else new
        return P

    def _eddies(self, P, t: float, size: float, speed: float):
        """Slow turning streets of air: divergence free, the same for neighbours, so puffs billow together."""
        v = np.zeros((len(P), 3))
        for n in range(6):
            a, b = 2.399 * n + 0.4, 1.0 + 0.55 * n
            q = 2 * math.pi * b / size / 2.2
            c = np.array([math.cos(a), math.sin(a), 0.75 * math.sin(3.1 * n + 1.0)])
            c /= np.linalg.norm(c)
            e = np.cross(c, (math.sin(1.7 * n), math.cos(2.9 * n), 0.4))
            e /= np.linalg.norm(e)
            v += np.sin((P[:, :3] @ (c * q)) + t * speed * q * 0.7 + 1.9 * n)[:, None] * e * (speed / b ** 0.6)
        return v

    def _move(self, P, k: int):
        dt, t = self.dt, k * self.dt
        wet = P[:, WET] > 0.5
        age, own = P[:, AGE], P[:, OWN]
        floor = self.ground(P[:, X], P[:, Y]) if self.ground is not None else np.zeros(len(P))
        if self.water is not None:                                 # (dust that drifts out over the water stays over it)
            floor = np.where(wet, floor, np.maximum(floor, self.water))
        over = np.maximum(P[:, Z] - floor, 0.02)
        V = np.zeros((len(P), 3))
        if not wet.all():
            d = ~wet
            U = float(np.hypot(*self.wind))
            V[d, :2] = self.wind * np.clip((over[d] / 3.0) ** 0.25, 0.25, 1.1)[:, None]
            V[d] += self._eddies(P[d], t, 2.6, 0.15 + 0.07 * U)
            V[d, 2] += 0.60 * np.exp(-age[d] / 0.6) * (0.2 + _rand(own[d], 4)) - 0.09
            V[d, :2] += 0.5 * np.exp(-age[d] / 0.5)[:, None] * (np.stack([_rand(own[d], 5), _rand(own[d], 6)], 1) - 0.5) * 2
        if wet.any():
            U = float(np.hypot(*self.current))
            V[wet, :2] = self.current * np.clip((over[wet] / 1.5) ** 0.2, 0.3, 1.1)[:, None]
            V[wet] += self._eddies(P[wet], t, 1.7, 0.035 + 0.10 * U)
            V[wet, 2] += 0.10 * np.exp(-age[wet] / 1.6) * (0.3 + _rand(own[wet], 4)) - SINKS[self.kind]
            V[wet, :2] += 0.22 * np.exp(-age[wet] / 1.0)[:, None] * (np.stack([_rand(own[wet], 5), _rand(own[wet], 6)], 1) - 0.5) * 2
        for th in self.things:
            self._round(P, V, th, k)
        P[:, :3] += V * dt
        self._out(P, k)
        rest = P[:, Z] < floor + 0.03
        P[:, Z] = np.maximum(P[:, Z], floor + 0.03)
        if wet.any():
            P[wet, Z] = np.minimum(P[wet, Z], self.water - UNDER)
        spread = np.where(wet, 0.006 + 0.05 * np.hypot(*self.current), 0.035 + 0.022 * np.hypot(*self.wind))
        P[:, WIDE] += 2 * spread * dt
        P[:, AGE] += dt
        life = np.where(wet, CLOUD_LIFE, DUST_LIFE) * np.where(rest, 0.5, 1.0)
        P[:, M] *= np.exp(-dt / life)
        return P[P[:, AGE] < np.where(wet, CLOUD_LIFE, DUST_LIFE) * -math.log(GONE)]

    def _round(self, P, V, th: Thing, k: int) -> None:
        """Lead the flow round a thing: near it, what would go into it goes along it instead, and a moving one takes some along."""
        A = th.at(k)
        if A is None:
            return
        R, half = A[:3, :3], th.half
        reach = 0.5 * float(half.max()) + 0.25
        q = (P[:, :3] - A[:3, 3]) @ R - th.mid                     # (R is a turn: its inverse is its transpose)
        near = np.nonzero((np.abs(q) < half + reach).all(1))[0]
        if not len(near):
            return
        q = q[near] / (half + 0.05)
        r = np.sqrt((q ** 2).sum(1))
        n = q / (half + 0.05)
        n = n / np.maximum(np.sqrt((n ** 2).sum(1)), 1e-9)[:, None] @ R.T
        by = np.clip(1.0 - (r - 1.0) * float(half.min() + 0.05) / reach, 0.0, 1.0) ** 2
        B = th.at(k - 1)
        own = (A[:3, 3] - B[:3, 3]) / self.dt if B is not None and k > 0 else np.zeros(3)
        rel = V[near] - own
        into = np.minimum((rel * n).sum(1), 0.0)
        V[near] = own + rel - (into * by)[:, None] * n
        V[near] += own * (0.25 * by)[:, None]

    def _out(self, P, k: int) -> None:
        for th in self.things:
            A = th.at(k)
            if A is None:
                continue
            R = A[:3, :3]
            q = (P[:, :3] - A[:3, 3]) @ R - th.mid
            inside = np.nonzero((np.abs(q) < th.half).all(1))[0]
            if len(inside):
                q = q[inside]
                gap = th.half - np.abs(q)
                a = gap.argmin(1)
                m = np.arange(len(a))
                q[m, a] += np.where(q[m, a] < 0, -1.0, 1.0) * np.minimum(gap[m, a], 0.12)      # (out by its nearest side, not in a jump)
                P[inside, :3] = (q + th.mid) @ R.T + A[:3, 3]


# ------------------------------------------------------------------------------------------------ to draw it

STEP, FLAT = 16, 8                 # the block grows in steps of so many cells
MOST, HIGH = 96, 96               # cells along x and y, and up, at most: taller than that, the cells get larger
FAR = 100.0                        # a camera so many cells away does not see their size


SOFT = (1, 2, 3, 5, 8, 13, 21)        # cells: the blurs there are, three boxes of this half width = a bell of ``r (r + 1)`` cells²
#                                       (never less than one: a fresh puff is no dot)


def _boxes(n: int, w: int):
    """Three boxes of ``w`` cells to each side ≈ a bell, over ``n`` cells with nothing beside them, as one matrix (its own transpose)."""
    i = np.arange(n)
    one = (np.abs(i[:, None] - i[None, :]) <= w) / (2.0 * w + 1.0)
    return (one @ one @ one).astype(F)


def _blur(a, w: int):
    """``a`` (nz, ny, nx) blurred along all three."""
    a = np.matmul(np.matmul(_boxes(a.shape[1], w), a), _boxes(a.shape[2], w))
    return (_boxes(a.shape[0], w) @ a.reshape(a.shape[0], -1)).reshape(a.shape)


LOW = 0.004                        # 1/m: thinner than this is nothing


def _widths(P, cell: float) -> tuple:
    """(the lower of the two blurs each puff lies between, its share of the upper one)."""
    have = np.array([r * (r + 1.0) for r in SOFT])
    w2 = np.clip(P[:, WIDE] / cell ** 2, have[0], have[-1])
    lower = np.clip(np.searchsorted(have, w2, side="right") - 1, 0, len(have) - 2)
    return lower, (w2 - have[lower]) / (have[lower + 1] - have[lower])


def nothing(P, cell: float, dust: float, cloud: float) -> bool:
    """Is it sure, before the block is worked out, that ``box`` has nothing to show? The thickest it can get: for every blur, all the
    soil that can reach one place (cubes of half its reach, five each way) thinned by the blur's highest share."""
    wet = P[:, WET] > 0.5
    lower, up = _widths(P, cell)
    most = 0.0
    for sort, (kind, thick) in enumerate(((~wet, dust), (wet, cloud))):
        if thick <= 0 or not kind.any():
            continue
        total = 0.0
        for level, r in enumerate(SOFT):
            share = np.where(lower == level, 1.0 - up, np.where(lower + 1 == level, up, 0.0))
            on = kind & (share > 0)
            if not on.any():
                continue
            w = 2.0 * r + 1.0
            q = P[on, :3].astype(np.float64) / ((3 * r + 1) * cell / 2.0)
            q = np.floor(q - q.min(0)).astype(np.int64) + 2
            n = q.max(0) + 3
            a = np.bincount((q[:, 2] * n[1] + q[:, 1]) * n[0] + q[:, 0], P[on, M] * share[on], int(n.prod())).reshape(n[2], n[1], n[0])
            for ax in range(3):
                run = np.cumsum(np.moveaxis(a, ax, 0), 0)
                run = np.concatenate([np.zeros((1, *run.shape[1:])), run])
                a = np.moveaxis(run[5:] - run[:-5], 0, ax)
            total += float(a.max()) / cell ** 3 * ((3.0 * w * w + 1.0) / (4.0 * w ** 3)) ** 3      # (three boxes' highest share)
        most += CAP * thick * (1 - math.exp(-total * THICK[sort] / CAP))
    return most < 0.99 * LOW


def cell_of(P, cell: float, look=None, most: int = MOST) -> float:
    """The size of a cell for these puffs: ``cell``, twice, four times … that where the block would be higher than ``HIGH`` cells:
    what lies deep and what lies high are both in it. The same where they reach farther than ``most`` cells to the side and the
    camera ``look`` (x, y) is more than ``FAR`` cells from all of them: from there larger cells are not seen, a missing cloud is."""
    if P is not None and len(P):
        room = 2.0 * np.sqrt(P[:, WIDE])
        tall = float((P[:, Z] + room).max() - (P[:, Z] - room).min())
        broad = float(((P[:, :2] + room[:, None]).max(0) - (P[:, :2] - room[:, None]).min(0)).max())
        far = 0.0 if look is None else float(np.sqrt(((P[:, :2] - np.asarray(look, float)) ** 2).sum(1).min()))
        while tall / cell + 3 > HIGH or (broad / cell + 2 > most and far > FAR * cell):
            cell *= 2.0
    return cell


def _storeys(z0, z1) -> list:
    """The puffs in groups with nothing between them (from ``z0`` to ``z1`` each): a block of a deep and a high source is mostly
    empty."""
    order = np.argsort(z0, kind="stable")
    top = np.maximum.accumulate(z1[order])
    cuts = np.flatnonzero(z0[order][1:] > top[:-1]) + 1
    return np.split(order, cuts)


def box(P, cell: float, dust: float, cloud: float, look=None, most: int = MOST, surface=None):
    """(block (nz, n, n) of 1/m, its first cell's middle (x, y, z)) – None when there is nothing to see. ``dust`` / ``cloud``: the thickest of
    each (1/m). ``look``: (x, y) it lies round when the puffs reach farther than a block. ``cell``: from ``cell_of``. ``surface``:
    the water's height, a number or f(x, y): no cloud is drawn over it."""
    if P is None or not len(P) or nothing(P, cell, dust, cloud):
        return None
    wide = np.sqrt(P[:, WIDE])
    room = 2.0 * wide
    lo, hi = (P[:, :3] - room[:, None]).min(0), (P[:, :3] + room[:, None]).max(0)
    n = int(max(math.ceil((hi[:2] - lo[:2]).max() / cell) + 2, STEP))
    n = min(-(-n // STEP) * STEP, most)
    nz = int(min(-(-int(math.ceil((hi[2] - lo[2]) / cell) + 2) // FLAT) * FLAT, HIGH))
    mid = (lo + hi)[:2] / 2
    if look is not None and (hi[:2] - lo[:2]).max() > (n - 2) * cell:
        reach = np.maximum((hi - lo)[:2] / 2 - (n - 2) * cell / 2, 0.0)
        # round the dust nearest to the camera – not simply as near the camera as it goes, where there may be none
        near = P[((P[:, :2] - np.asarray(look, float)) ** 2).sum(1).argmin(), :2]
        by = P[(np.abs(P[:, :2] - near) < n * cell / 2).all(1)]
        w = by[:, M] / (((by[:, :2] - np.asarray(look, float)) ** 2).sum(1) + (n * cell / 4) ** 2)
        look = (by[:, :2] * w[:, None]).sum(0) / w.sum() if w.sum() > 0 else near
        mid = np.clip(np.asarray(look, float), mid - reach, mid + reach)
    o = np.array([*np.floor(mid / cell - n / 2), math.floor(lo[2] / cell)])               # (whole cells: the block never swims)
    g = P[:, :3] / cell - o
    out = np.zeros((nz, n, n), F)
    z = P[:, Z]
    for one in _storeys(z - 3.5 * wide - 2 * cell, z + 3.5 * wide + 2 * cell):
        a = int(np.clip(math.floor((g[one, 2] - 3.5 * wide[one] / cell).min()) - 1, 0, nz - 1))
        b = int(np.clip(math.ceil((g[one, 2] + 3.5 * wide[one] / cell).max()) + 2, a + 1, nz))
        _fill(out[a:b], P[one], g[one] - (0.0, 0.0, a), cell, dust, cloud, _wet_part(surface, o, cell, a, b, n))
    if n == most:                                                                       # it runs out softly at the block's edge
        e = np.minimum(np.arange(n), np.arange(n)[::-1]) / F(6.0)
        e = np.minimum(e, 1.0)
        out *= e[None, :, None] * e[None, None, :]
    out[out < LOW] = 0.0
    if not out.any():
        return None
    out[-1] = 0.0
    return out, (o * cell).astype(float)


def _wet_part(surface, o, cell: float, a: int, b: int, n: int):
    """How much of a cloud the layers ``a`` … ``b`` show: 1 under the water, 0 from one cell under its surface on (what is drawn runs
    on to the next cell's middle), so none of it comes out into the air."""
    if surface is None:
        return None
    z = (o[2] + np.arange(a, b))[:, None, None] * cell
    if callable(surface):                                                                # (the waves: asked at fewer places)
        m = min(n, 25)
        at = np.linspace(0.0, n - 1.0, m)
        X, Y = np.meshgrid((o[0] + at) * cell, (o[1] + at) * cell)
        S = np.asarray(surface(X, Y), float).reshape(m, m)
        q = np.arange(n) / (n - 1.0) * (m - 1)
        i = np.minimum(q.astype(int), m - 2)
        f = q - i
        S = S[i] * (1 - f)[:, None] + S[i + 1] * f[:, None]
        surface = S[:, i] * (1 - f) + S[:, i + 1] * f
    return np.clip(((np.asarray(surface, float) - z) / cell - 1.0) * 2.0, 0.0, 1.0).astype(F)


def _fill(out, P, g, cell: float, dust: float, cloud: float, under) -> None:
    """The puffs ``P`` at the cells ``g`` into the layers ``out`` (nz, n, n)."""
    nz, n = out.shape[:2]
    for wet, thick in ((False, dust), (True, cloud)):
        some = (P[:, WET] > 0.5) == wet
        if not some.any() or thick <= 0:
            continue
        sumd = np.zeros((nz, n, n), F)
        # a puff's mass lies between the two blurs its own width is between: as it grows it slides from one to the next (a whole
        # group that took the next blur in one picture made the cloud jump)
        lower, up = _widths(P, cell)
        for level, r in enumerate(SOFT):
            share = np.where(lower == level, 1.0 - up, np.where(lower + 1 == level, up, 0.0))
            on = some & (share > 0)
            if not on.any():
                continue
            q = g[on]
            base = np.floor(q).astype(int)
            f = q - base
            m = P[on, M] * share[on] / F(cell ** 3)
            # only the cells these puffs reach (task 0920: a cloud takes a small part of its block; a third of the time)
            lo = np.clip(base.min(0) - 3 * r, 0, (n, n, nz))
            hi = np.clip(base.max(0) + 3 * r + 2, 0, (n, n, nz))
            if (hi <= lo).any():
                continue
            wx, wy, wz = (int(v) for v in hi - lo)
            part = np.zeros(wz * wy * wx, F)
            for c in range(8):
                e = np.array([c & 1, c >> 1 & 1, c >> 2])
                i = base + e - lo
                ok = ((i >= 0) & (i < (wx, wy, wz))).all(1)
                s = np.where(e, f, 1 - f).prod(1) * m
                part += np.bincount((i[ok, 2] * wy + i[ok, 1]) * wx + i[ok, 0], s[ok], len(part)).astype(F)
            sumd[lo[2]:hi[2], lo[1]:hi[1], lo[0]:hi[0]] += _blur(part.reshape(wz, wy, wx), r)
        sumd = F(CAP * thick) * (1 - np.exp(-sumd * F(THICK[wet] / CAP)))
        out += sumd if under is None or not wet else sumd * under
