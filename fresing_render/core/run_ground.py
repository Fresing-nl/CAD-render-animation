"""The ground of a cable run (task 0879b): which part of the line lies in the water, on the beach, in the dune gap or inland, and what
the run leaves behind besides its slot. No Blender; metres, radians.

``sections_at``   the four kinds of ground along a line, short bits taken into their neighbours.
``Marks``         what tracks do that run at different speeds: they slide sideways over the ground and push a low ridge up beside them;
                  where the machine turned on the spot the ground is churned. It moves the live ground's own soil (``soil.Sim``), so the
                  tracks press the ridge down again where they come back over it, and no soil is won or lost.
``Pit``           the plain open pit with sloping sides at the inland end; what was in it is taken away.
``Trench``        the slot dug open behind the guide where the cables end, so that one sees them come out and lie down.
``Bank``          soil over cables that a turn on the spot left lying open.
``After``         all of them, called by ``soil.Film`` after every picture (``film.after``): the same every time, played or jumped to.
``turf``          the torn pieces of a grass cover beside the slot, with the picture each one appears at.

**It looks right; it is no calculation** of soil, grip or slopes that hold."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .cable_run import RunError, _num
from .soil import F, NONE, SOILS, noise, smooth_noise

WATER, BEACH, GAP, INLAND = "WATER", "BEACH", "GAP", "INLAND"
NAMES = {WATER: "In the water", BEACH: "Beach", GAP: "Dune gap", INLAND: "Inland"}
SHORT = 8.0                       # m: a shorter bit belongs to its neighbours
SIDE = 20.0                       # m to each side: a dune gap has higher ground there …
HIGHER = 1.5                      # … by this much
RIDGE = 0.06                      # m of soil a track pushes along as it slides sideways (marks at 100 %)
BAND = 0.35                       # m: the ridge beside a track is this wide
MOST = 0.30                       # m: and no higher over the ground as it was
ROUGH = 0.05                      # m: how uneven a churned patch is
UNEVEN = 0.03                     # m: the pit's floor is this uneven, upwards only: what lies on it never hangs over a dip
STEP = 0.15                        # m a machine that drives a bend goes between two looks at how its tracks slide


def sections_at(s, water, grass, higher) -> list:
    """[(start, kind)] along a line looked at every metre or so: ``water`` = under water, ``grass`` = a grass cover, ``higher`` = m the
    ground beside it stands over it on BOTH sides."""
    s = np.asarray(s, float)
    kind = np.where(np.asarray(water, bool), 0, np.where(np.asarray(higher, float) > HIGHER, 2, np.where(np.asarray(grass, bool), 3, 1)))
    cut = np.r_[0, np.flatnonzero(np.diff(kind)) + 1, len(kind)]
    bits = [[float(s[a]), float(s[b - 1] if b == len(s) else s[b]), int(kind[a])] for a, b in zip(cut[:-1], cut[1:])]
    while len(bits) > 1:
        i = min(range(len(bits)), key=lambda q: bits[q][1] - bits[q][0])
        if bits[i][1] - bits[i][0] >= SHORT:
            break
        near = [q for q in (i - 1, i + 1) if 0 <= q < len(bits)]
        j = max(near, key=lambda q: bits[q][1] - bits[q][0])
        bits[j][0], bits[j][1] = min(bits[i][0], bits[j][0]), max(bits[i][1], bits[j][1])
        del bits[i]
        bits = _joined(bits)
    bits = _joined(bits)
    for i in range(1, len(bits) - 1):                       # the last sand between the dunes and the grass is no beach again
        if bits[i][2] == 1 and {bits[i - 1][2], bits[i + 1][2]} == {2, 3}:
            bits[i][2] = 2
    return [(a, (WATER, BEACH, GAP, INLAND)[k]) for a, _b, k in _joined(bits)]


def _joined(bits) -> list:
    out = [bits[0]]
    for q in bits[1:]:
        if q[2] == out[-1][2]:
            out[-1][1] = q[1]
        else:
            out.append(q)
    return out


# ---------------------------------------------------------------------------------------------------------
# what the tracks do in a turn
# ---------------------------------------------------------------------------------------------------------

@dataclass
class Shoe:
    """What one track covers on the ground, in the machine's coordinates: its middle, half its length and half its width."""
    x: float
    y: float
    half: float
    wide: float


@dataclass
class Marks:
    """``poses`` (n, 4) per picture: x, y, heading of the machine and 1 where its tracks are on the ground. ``amount`` 1 = as tracks in dry
    sand look, 0 = none."""
    shoes: list
    poses: np.ndarray
    amount: float = 1.0

    def __post_init__(self):
        self.amount = _num(self.amount, "How strong the turning marks are is a number, 0 or more.", 0.0)
        self.poses = np.asarray(self.poses, float).reshape(-1, 4)

    def __call__(self, k: int, sim) -> None:
        if k < 1 or k >= len(self.poses) or self.amount <= 0.0:
            return
        p, q = self.poses[k - 1], self.poses[k]
        turn, on = q[2] - p[2], math.hypot(q[0] - p[0], q[1] - p[1])
        if abs(turn) < 1e-5 or min(p[3], q[3]) < 0.5 or on > 1.5:
            return
        # in small steps along the way too: one print a picture is a row of rings where the film races on
        n = max(int(math.ceil(abs(turn) / math.radians(2.0))), int(math.ceil(on / STEP)), 1)
        for i in range(n):
            g = (i + 0.5) / n
            at = p + (q - p) * g
            for shoe in self.shoes:
                self._slide(sim, shoe, at, turn / n, k * 31 + i)

    def _slide(self, sim, shoe: Shoe, at, turn: float, seed: int) -> None:
        f = sim.f
        c = f.cell
        co, si = math.cos(at[2]), math.sin(at[2])
        mx, my = at[0] + shoe.x * co - shoe.y * si, at[1] + shoe.x * si + shoe.y * co
        a, b = shoe.half + c, shoe.wide + BAND + 2 * c
        ex, ey = abs(a * co) + abs(b * si), abs(a * si) + abs(b * co)
        i0, j0 = math.floor((mx - ex) / c), math.floor((my - ey) / c)
        nx, ny = math.floor((mx + ex) / c) + 1 - i0, math.floor((my + ey) / c) + 1 - j0
        if nx * ny > 4_000_000:
            return
        x = (np.arange(i0, i0 + nx) + 0.5) * c - mx
        y = ((np.arange(j0, j0 + ny) + 0.5) * c - my)[:, None]
        u, v = x * co + y * si, -x * si + y * co
        slip = turn * (u + shoe.x)                              # m it slides to its left there
        on = np.abs(u) < shoe.half
        under = on & (np.abs(v) < shoe.wide)
        out = v * np.sign(slip) - shoe.wide                     # m beyond the edge it pushes against
        beside = on & (out > 0.0) & (out < BAND)
        if not beside.any() or not under.any():
            return
        S, L = f.read(i0, j0, nx, ny)
        g0 = f.read_undug(i0, j0, nx, ny)
        K = f.read_slots(i0, j0, nx, ny)[3]
        free = K == 0                                           # not into a slot that stands open
        h = np.abs(slip) * RIDGE * self.amount
        lump = 0.4 + 1.2 * smooth_noise(np.arange(i0, i0 + nx)[None, :], np.arange(j0, j0 + ny)[:, None], max(0.18 / c, 1.0), 5)
        shape = np.clip(1.0 - np.abs(out / BAND - 0.35) / 0.65, 0.0, 1.0) * 2.0
        up = np.where(beside & free, h * lump * shape / BAND, 0.0)
        up = np.minimum(up, np.maximum(g0 + MOST * min(self.amount, 1.0) - S, 0.0))
        down = np.where(under & free, h, 0.0)
        have, need = float(down.sum()), float(up.sum())
        if have <= 0.0 or need <= 0.0:
            return
        change = up - down * (need / have)
        # churned: its links tear the ground up under it, more the farther it slid
        ii, jj = np.arange(i0, i0 + nx)[None, :], np.arange(j0, j0 + ny)[:, None]
        r = np.where(under & free, (noise(ii, jj, seed) - 0.5) * 2.0 * ROUGH * min(self.amount, 1.5)
                     * np.minimum(np.abs(slip) / 0.3, 1.0), 0.0)
        r[under & free] -= r[under & free].mean()
        change = (change + r).astype(F)
        loose = np.maximum(L + change, 0.0)                     # what was moved lies loose; what goes is loose soil first
        L1 = np.where(under & free, np.maximum(loose, F(0.5 * ROUGH)), loose).astype(F)
        S1 = S + change
        swell = f.soil.swell
        sim.packed += float((((S - L) + L / swell) - ((S1 - L1) + L1 / swell)).sum()) * c * c       # (the books stay right)
        ch = np.abs(change) > 1e-6
        _put(sim, i0, j0, S1, L1, ch)


def _put(sim, i0: int, j0: int, S, L, ch) -> None:
    """Write a window back and let the soil there run."""
    for q in sim.f.write(i0, j0, S, L, ch):
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if (q[0] + a, q[1] + b) in sim.f.tiles:
                    sim.awake.add((q[0] + a, q[1] + b))


# ---------------------------------------------------------------------------------------------------------
# the pit
# ---------------------------------------------------------------------------------------------------------

@dataclass
class Pit:
    """Its floor: ``x``, ``y`` the middle, ``along`` = the way the line goes there, ``long`` x ``wide`` m, ``deep`` m below the ground as it was.
    Its sides slope as the soil lies (``soil``). Open from picture ``k`` on. ``face``: its end ahead is cut upright, close behind the machine that
    stands there (it holds as a slot's walls do)."""
    x: float
    y: float
    along: float
    long: float = 8.0
    wide: float = 4.0
    deep: float = 2.0
    soil: str = "Dry sand"
    k: int = 0
    face: bool = False

    def __post_init__(self):
        for name, words in (("long", "length"), ("wide", "width"), ("deep", "depth")):
            setattr(self, name, _num(getattr(self, name), f"The pit needs a {words} above 0.", above=0.0))
        if self.soil not in SOILS:
            raise RunError(f"There is no soil {self.soil!r}.")

    @property
    def rise(self) -> float:
        """How steep its sides are: m up per m out, a little flatter than the soil would lie by itself."""
        q = SOILS[self.soil]
        return math.tan(math.radians(min(max(q.slope - 3.0, 15.0), 45.0)))

    @property
    def reach(self) -> float:
        """m from its middle to its farthest upper edge."""
        return math.hypot(0.5 * self.long, 0.5 * self.wide) + self.deep / self.rise

    def level(self, x, y, ground):
        """The pit's own surface at x, y: ``ground`` where it does not reach."""
        c, s = math.cos(self.along), math.sin(self.along)
        dx, dy = np.asarray(x) - self.x, np.asarray(y) - self.y
        on = dx * c + dy * s
        u, v = np.abs(on) - 0.5 * self.long, np.abs(-dx * s + dy * c) - 0.5 * self.wide
        out = np.hypot(np.maximum(u, 0.0), np.maximum(v, 0.0))
        z = np.minimum(ground, ground - self.deep + out * self.rise)
        return np.where(on > 0.5 * self.long, ground, z) if self.face else z

    def __call__(self, k: int, sim) -> None:
        if k != self.k:
            return
        f = sim.f
        c, r = f.cell, self.reach
        i0, j0 = math.floor((self.x - r) / c), math.floor((self.y - r) / c)
        n = int(math.ceil(2 * r / c)) + 1
        x = (np.arange(i0, i0 + n) + 0.5) * c
        y = ((np.arange(j0, j0 + n) + 0.5) * c)[:, None]
        g = f.read_undug(i0, j0, n, n)
        i, j = np.arange(i0, i0 + n)[None, :], np.arange(j0, j0 + n)[:, None]
        to = self.level(x, y, g).astype(F)
        inside = to < g - 0.01
        to = np.where(inside, to + UNEVEN * smooth_noise(i, j, max(0.5 / c, 1.0), 11) * np.minimum(g - to, 1.0), to).astype(F)
        S, L = f.read(i0, j0, n, n)
        old = f.read_slots(i0, j0, n, n)
        ch = inside & ((S > to) | (np.isfinite(old[0]) & (S < to - 0.002)))      # (a slot a little deeper than its floor is levelled)
        if not ch.any():
            return
        swell = f.soil.swell
        was = (S - L) + L / swell
        new = np.where(S > to, np.minimum(L, F(0.02)), L + np.maximum(to - S, 0)).astype(F)
        sim.taken += float((was - (to - new) - new / swell)[ch].sum()) * c * c
        away = ch & (old[3] != 0)                               # the slot's own bookkeeping: here it is gone
        shut = inside & np.isfinite(old[0]) & (to <= old[0] + UNEVEN + 0.02)       # (one that stands open to the pit's floor too)
        away |= shut
        if away.any():
            f.write_slots(i0, j0, tuple(np.full((n, n), a[0, 0], a.dtype) for a in NONE), away)
        if self.face:                                           # what lies at the foot of the upright end is held open: the end stands
            left = (0.5 * self.long - (x - self.x) * math.cos(self.along) - (y - self.y) * math.sin(self.along)).astype(F)
            foot = inside & (left < F(max(3.0 * c, 0.15)))
            if foot.any():
                B, W, U, K, E, X = f.read_slots(i0, j0, n, n)
                edge = foot | (left <= 0) & (left > F(-3.0 * c)) & (K == 0)       # (just behind it too: how far it is decides where it is drawn)
                f.write_slots(i0, j0, (np.where(foot, to, B), np.where(foot, F(0), W), U, np.where(foot, np.int16(-1), K),
                                       np.where(foot, left, np.maximum(E, left)), np.where(foot, F(0), X)), edge)
        _put(sim, i0, j0, np.where(ch, to, S), np.where(ch, new, L), ch)


@dataclass
class Trench:
    """``long`` m of the slot open again to its bottom, from (``x``, ``y``) back against ``along``; ``wide`` = m looked at across it. From picture ``k``
    until ``end``, also while the tool goes on."""
    x: float
    y: float
    along: float
    long: float
    wide: float
    k: int
    end: int
    deep: float = 0.0           # m the cables lie below the ground: no deeper than that (0: down to the slot's own bottom)

    def __call__(self, k: int, sim) -> None:
        if not self.k <= k < self.end:
            return
        f = sim.f
        c, co, si = f.cell, math.cos(self.along), math.sin(self.along)
        mx, my, r = self.x - 0.5 * self.long * co, self.y - 0.5 * self.long * si, 0.5 * math.hypot(self.long, self.wide) + c
        i0, j0, n = math.floor((mx - r) / c), math.floor((my - r) / c), int(math.ceil(2 * r / c)) + 1
        x = (np.arange(i0, i0 + n) + 0.5) * c - mx
        y = ((np.arange(j0, j0 + n) + 0.5) * c - my)[:, None]
        on = (np.abs(x * co + y * si) < 0.5 * self.long) & (np.abs(-x * si + y * co) < 0.5 * self.wide)
        B, W, U, K, E, X = f.read_slots(i0, j0, n, n)
        on &= np.isfinite(B)
        if not on.any():
            return
        S, L = f.read(i0, j0, n, n)
        swell = f.soil.swell
        to = np.maximum(B, f.read_undug(i0, j0, n, n) - F(self.deep)) if self.deep > 0.0 else B
        ch = on & (np.abs(S - to) > F(0.005))
        new = np.where(S > to, np.minimum(L, F(0.02)), L + np.where(on, to - S, 0)).astype(F)
        sim.taken += float(W[on].sum(dtype=np.float64)) * c * c     # (what waited to fall in lies elsewhere now)
        if ch.any():
            sim.taken += float((((S - L) + L / swell) - ((to - new) + new / swell))[ch].sum(dtype=np.float64)) * c * c
        f.write_slots(i0, j0, (B, np.where(on, F(0), W), U, np.where(on & (K == 0), np.int16(-1), K), E, np.where(on, F(0), X)), on)
        if ch.any():
            _put(sim, i0, j0, np.where(ch, to, S), np.where(ch, new, L), ch)


@dataclass
class Lead:
    """Where the tool goes in as it drives, the guide behind it comes to ground that is not dug yet, or not as deep as it stands: it opens the slot
    there itself, down to its own lower edge. ``poses`` (n, 3) and ``depth`` (n,) per picture; ``foot`` (m, 2) = metres along the machine and how far
    its lower edge is over its deepest place there; ``dig`` = where the part ahead of it digs; ``half`` = half the slot's width."""
    poses: np.ndarray
    depth: np.ndarray
    s: np.ndarray
    foot: np.ndarray
    dig: float
    half: float

    def __post_init__(self):
        self.poses, self.foot = np.asarray(self.poses, float).reshape(-1, 3), np.asarray(self.foot, float).reshape(-1, 2)
        self.depth, self.s = np.asarray(self.depth, float), np.asarray(self.s, float)
        way = np.maximum.accumulate(self.s) + np.arange(len(self.s)) * 1e-9
        dug = np.interp(self.s - (self.dig - self.foot[0, 0]), way, self.depth, left=0.0)      # how deep it was dug where the mouth is now
        self.on = (self.depth > 0.02) & (self.depth - dug > 0.01)

    def __call__(self, k: int, sim) -> None:
        if k < 1 or k >= len(self.poses) or not self.on[k]:
            return
        p, q = self.poses[k - 1], self.poses[k]
        on = math.hypot(q[0] - p[0], q[1] - p[1])
        n = min(max(int(math.ceil(on / max(2.0 * sim.f.cell, 0.1))), 1), 40)
        for i in range(n):
            g = (i + 1.0) / n
            self._open(sim, p + (q - p) * g, float(self.depth[k - 1] + (self.depth[k] - self.depth[k - 1]) * g))

    def _open(self, sim, at, deep: float) -> None:
        f = sim.f
        c, co, si = f.cell, math.cos(at[2]), math.sin(at[2])
        low = self.foot[self.foot[:, 1] < deep]
        if not len(low):
            return
        a0, a1 = float(low[0, 0]) - 0.05, float(low[-1, 0]) + c
        mid, r = 0.5 * (a0 + a1), 0.5 * math.hypot(a1 - a0, 2 * self.half) + 3 * c
        mx, my = at[0] + mid * co, at[1] + mid * si
        i0, j0, n = math.floor((mx - r) / c), math.floor((my - r) / c), int(math.ceil(2 * r / c)) + 1
        x = (np.arange(i0, i0 + n) + 0.5) * c - at[0]
        y = ((np.arange(j0, j0 + n) + 0.5) * c - at[1])[:, None]
        u, v = x * co + y * si, -x * si + y * co
        E1 = np.minimum(self.half - np.abs(v), u - a0).astype(F)
        ground = f.read_undug(i0, j0, n, n)
        to = (ground - deep + np.interp(u, self.foot[:, 0], self.foot[:, 1])).astype(F)
        on = (np.abs(v) < self.half) & (u > a0) & (u < a1) & (to < ground - F(0.01))
        S, L = f.read(i0, j0, n, n)
        ch = on & (S > to + F(0.003))
        if not ch.any():
            return
        B, W, U, K, E, X = f.read_slots(i0, j0, n, n)
        firm = np.where(ch, (S - L) + L / f.soil.swell - to, 0).astype(F)
        mine = K > 0                                            # in the slot of the part ahead it waits again to fill it
        W = np.where(mine, W + np.maximum(firm, 0), W).astype(F)
        sim.taken += float(firm[~mine].sum(dtype=np.float64)) * c * c + float(np.minimum(firm[mine], 0).sum(dtype=np.float64)) * c * c
        near = (np.abs(v) < self.half + 2 * c) & (u > a0 - 2 * c) & (u < a1) & (to < ground - F(0.01)) & ~mine
        E = np.where(near, np.maximum(E, E1), E)
        f.write_slots(i0, j0, (np.where(ch, np.minimum(B, to), B), W, U, np.where(ch & (K == 0), np.int16(-1), K), E, np.where(ch, F(0), X)), ch | near)
        _put(sim, i0, j0, np.where(ch, to, S), np.where(ch, F(0), L), ch)


@dataclass
class Bank:
    """A low bank along ``line`` (n, 2), ``wide`` m to each side and ``high`` over the ground, thrown on in picture ``k``."""
    line: np.ndarray
    wide: float
    high: float
    k: int

    def __call__(self, k: int, sim) -> None:
        if k != self.k:
            return
        p = np.asarray(self.line, float).reshape(-1, 2)
        f = sim.f
        c, r = f.cell, self.wide + f.cell
        i0, j0 = (int(v) for v in np.floor((p.min(axis=0) - r) / c))
        nx, ny = (int(v) for v in np.ceil((np.ptp(p, axis=0) + 2 * r) / c) + 1)
        if nx * ny > 4_000_000:
            return
        x = (np.arange(i0, i0 + nx) + 0.5) * c
        y = ((np.arange(j0, j0 + ny) + 0.5) * c)[:, None]
        far = np.full((ny, nx), np.inf)
        for a, b in zip(p[:-1], p[1:]):
            d = b - a
            g = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / max(float(d @ d), 1e-12), 0.0, 1.0)
            far = np.minimum(far, np.hypot(x - a[0] - g * d[0], y - a[1] - g * d[1]))
        S, L = f.read(i0, j0, nx, ny)
        lump = 0.75 + 0.5 * smooth_noise(np.arange(i0, i0 + nx)[None, :], np.arange(j0, j0 + ny)[:, None], max(0.4 / c, 1.0), 17)
        to = f.read_undug(i0, j0, nx, ny) + self.high * lump * np.clip(1.0 - (far / self.wide) ** 2, 0.0, 1.0)
        B, W, U, K, E, X = f.read_slots(i0, j0, nx, ny)
        shut = (far < self.wide) & (K == -1) & (to - S < 1.0)       # the shallow end of a slot that stands open is filled with it
        if shut.any():
            f.write_slots(i0, j0, (B, W, U, np.where(shut, np.int16(0), K), np.where(shut, F(NONE[4][0, 0]), E), X), shut)
        add = np.where((far < self.wide) & ((K == 0) | shut), np.maximum(to - S, 0.0), 0.0).astype(F)
        ch = add > 1e-4
        if not ch.any():
            return
        sim.taken -= float(add[ch].sum(dtype=np.float64)) / f.soil.swell * c * c
        _put(sim, i0, j0, S + add, L + add, ch)


@dataclass
class After:
    """What ``soil.Film`` calls after every picture. ``key`` says when something of it changed (then the film is worked out anew)."""
    marks: Marks | None = None
    pits: list = field(default_factory=list)
    trench: Trench | None = None
    banks: list = field(default_factory=list)
    lead: Lead | None = None

    def __call__(self, k: int, sim) -> None:
        for one in (*([self.lead] if self.lead is not None else []), *self.pits, *self.banks, *([self.trench] if self.trench is not None else [])):
            one(k, sim)
        if self.marks is not None:
            self.marks(k, sim)

    @property
    def key(self) -> tuple:
        m, t, q = self.marks, self.trench, self.lead
        return (None if q is None else (q.poses.tobytes(), q.depth.tobytes(), q.foot.tobytes(), q.dig, q.half),
                None if t is None else (t.x, t.y, t.along, t.long, t.wide, t.k, t.end, t.deep),
                tuple((np.asarray(b.line).tobytes(), b.wide, b.high, b.k) for b in self.banks),
                tuple((p.x, p.y, p.along, p.long, p.wide, p.deep, p.soil, p.k, p.face) for p in self.pits),
                None if m is None else (m.amount, tuple((q.x, q.y, q.half, q.wide) for q in m.shoes), m.poses.tobytes()))


# ---------------------------------------------------------------------------------------------------------
# torn grass
# ---------------------------------------------------------------------------------------------------------

@dataclass
class Turf:
    """The pieces: ``at`` (n, 2), ``turn`` (rad about the vertical), ``tilt`` (rad), ``size`` (m), ``shape`` (which of the variants), ``k`` = the picture
    from which each lies there."""
    at: np.ndarray
    turn: np.ndarray
    tilt: np.ndarray
    size: np.ndarray
    shape: np.ndarray
    k: np.ndarray

    def __len__(self):
        return len(self.at)


def turf(walls_left, walls_right, s, when, grass, amount: float = 1.0, seed: int = 0, shapes: int = 4) -> Turf:
    """Torn sods along both edges of the slot. ``walls_left`` / ``walls_right`` (n, 2) = the slot's edges at the ground, ``s`` = m along,
    ``when`` = the picture in which the slot is dug there, ``grass(x, y)`` -> bool: is there a grass cover. About 3 a metre and side."""
    s = np.asarray(s, float)
    long = float(s[-1] - s[0]) if len(s) else 0.0
    n = int(long * 3.0 * max(amount, 0.0))
    none = np.zeros(0)
    if n < 1:
        return Turf(np.zeros((0, 2)), none, none, none, none.astype(int), none.astype(int))
    rng = np.random.default_rng(seed + 7)
    parts = []
    for edge, other in ((walls_left, walls_right), (walls_right, walls_left)):
        edge, other = np.asarray(edge, float), np.asarray(other, float)
        at = s[0] + long * (np.arange(n) + rng.random(n)) / n
        p = np.stack([np.interp(at, s, edge[:, a]) for a in (0, 1)], axis=1)
        o = np.stack([np.interp(at, s, other[:, a]) for a in (0, 1)], axis=1)
        d = p - o
        d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
        size = 0.14 + 0.34 * rng.random(n) ** 1.8
        off = 0.06 + 0.5 * size + 0.9 * rng.random(n) ** 2.2                 # most of them lie right at the edge
        way = np.arctan2(d[:, 1], d[:, 0])
        parts.append((p + d * off[:, None], way + rng.normal(0.0, 0.9, n), rng.normal(0.0, 0.35, n) + 0.25, size,
                      rng.integers(0, max(shapes, 1), n), np.interp(at, s, np.asarray(when, float))))
    got = [np.concatenate(q) for q in zip(*parts)]
    keep = np.asarray(grass(got[0][:, 0], got[0][:, 1]), bool)
    got = [q[keep] for q in got]
    return Turf(got[0], got[1], got[2], got[3], got[4].astype(int), np.ceil(got[5]).astype(int))


__all__ = ["After", "Bank", "Lead", "Marks", "Pit", "Shoe", "Trench", "Turf", "sections_at", "turf"]
