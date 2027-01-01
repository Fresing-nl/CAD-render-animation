"""A track's chain that gives with the ground (task 0922a) – no Blender here. Metres, radians.

A track is a closed chain of stiff links round its wheels. The rollers sit fast in the track's frame. A stone between two
rollers lifts the shoes there until the chain is tight; from then on it lifts the frame (``core/track_ride.py``). What the
lower run takes, the upper run gives back: its bow gets flatter.

**Coordinates:** the set's own upright plane, x forward, z up (``track_ride``'s machine coordinates with the set as drawn).
**Along the chain:** ``s`` metres of the loop from the middle of the drive wheel's wrap, counted in the direction that comes to
the lower run first.

- ``of_points`` makes a ``Chain`` from the loop's points (``of_loop``: from a ``core.tracks.Loop``). The loop as drawn is tight; the slack is the **play in the pins**:
  every link of the straight runs is ``play`` longer (at most ``PLAY`` = half a millimetre), enough for a bow of ``BOW`` of
  each span of the upper run.
- ``Chain.give(x)``: how far the ground may stand up into the track at x before the frame feels it.
- ``solve``: every pin at every frame. The **lower run** is a string of stiff links over the ground and under the rollers, with
  its weight (a stretch with nothing under it hangs down); the **drive wheel** keeps its pins, the wheel at the other end turns
  a little further or less; the **upper run** hangs over its carrier rollers in bows that close the chain exactly.

Every frame is worked out by itself: the same place gives the same chain, forwards and backwards.

**A hydraulic tensioner** (task 0922c, ``Chain.stroke`` > 0): the wheel at the end that does not drive slides along the lower
run, ``u`` metres in from where it is drawn (0 … ``stroke``), and that much chain comes free on both runs. ``tension`` = how far
the shoes on the ground pull it in at each frame, the upper run kept in its everyday bow; ``eased`` = that without jumps along
the way; ``solve(…, slide=u)`` = every pin with the wheel there. ``push`` (0 soft … 1 firm) is how steeply the shoes may lie
round a stone before the frame is lifted (``Chain.give``). ``stroke`` 0: all as without one.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import tracks as T

PLAY = 0.0005               # m: at most this much longer is a link drawn from pin to pin
PLAY_SHARE = 0.004          # … and at most this share of its pitch
BOW = 0.03                  # the bow of a span of the upper run on flat ground, as a share of the span
MOST_GIVE = 0.07            # m
DULL = 0.5                  # of a pitch: this near a roller no shoe gives
FINE = 0.03                 # m between two places of the ground
LOOK = 0.02                 # m between two places looked at along a link
STIFF, HELD = 300.0, 100.0  # of the ground and of a roller against the chain's own pull (1): soft enough that a stiff shoe
                            # rocking on a roller neither jumps nor digs in; some mm of both on the worst stones
WHEEL = 2000.0              # … of a wheel at an end: the pin that comes off it stays on its round, so the chain never shifts there
TABLE = 0.004               # m between two points of the loop's table
FLAT = 0.0015               # m: ground this even lifts no shoe
ROUNDS = 6              # how often the string is worked out anew
LEVER = 0.3                 # m of lift per metre from a wheel, at most
SHOULDER = 0.5              # how steep the ground goes down beside an edge, at most (0.5 = 27°)
AIR = -900.0
SHAPE = 1.6                 # with a tensioner: how softly the shoes begin to give beside a roller
STEEP = (0.7, 0.4)          # … the steepest a shoe lies beside a stone, soft … firm (without one: 0.5)
WRAP = 0.6                  # … and the highest it is lifted, as a share of the end wheels' round
EASE = 0.4                  # m the wheel slides per metre of chain, at most
CALM = 0.04                 # m of chain its way is smoothed over
STILL = 0.0006              # m of chain the tensioner does not answer to: on even ground it stands still
MOST_IN = 0.8               # … at most this share of its own round: further in the links no longer find their way round it
CLEAR = 0.01                # m that stay between the sliding wheel and the roller next to it


@dataclass
class Chain:
    links: int
    pitch: float
    length: float                   # of the loop, metres of chain
    points: np.ndarray              # (M, 2): the loop as drawn at s = k * length / M
    start: float                    # s of a hinge = ± (its place on the loop) + start
    sign: float
    low: tuple                      # (s where the lower run begins, ends)
    top: tuple                      # … the upper run
    rollers: np.ndarray             # x of the rollers over the lower run, along s
    carriers: np.ndarray            # s of what carries the upper run, its two ends in it
    out: float                      # from the pins to what stands on the ground
    play: float
    slack: float                    # metres of chain the play gives in all
    wheel: float                    # the round of the wheels at its ends
    stroke: float = 0.0             # m the wheel that does not drive can slide in; 0 = no tensioner
    push: float = 0.5               # how hard its cylinder pushes: 0 soft … 1 firm

    @property
    def inward(self) -> np.ndarray:
        """The way the wheel goes in: along the lower run, towards the drive."""
        d = self.at(self.low[0]) - self.at(self.low[1])
        return d / np.linalg.norm(d)

    def shorter(self, u) -> np.ndarray:
        """Metres the upper run gets shorter with the wheel ``u`` in (the lower run: ``u``)."""
        a, b = self.at(self.carriers[0]), self.at(self.carriers[1])
        u = np.asarray(u, float)
        return np.linalg.norm(b - a) - np.linalg.norm(a + u[..., None] * self.inward - b, axis=-1)

    @property
    def spare(self) -> float:
        """All the chain the shoes can take: the play in the pins and what the tensioner sets free."""
        return self.slack + (self.stroke + float(self.shorter(self.stroke)) if self.stroke else 0.0)

    def room(self, radius: float = 0.0) -> float:
        """How far the wheel can slide before it meets the roller next to it on the lower or the upper run (the rollers'
        ``radius``; the wheel's own is ``wheel`` less the links)."""
        d = self.inward
        end = self.at(self.low[1])
        gaps = [float((np.array([x, end[1]]) - end) @ d) for x in self.rollers]
        if len(self.carriers) > 2:
            a = self.at(self.carriers[0])
            gaps.append(float((self.at(self.carriers[1]) - a) @ d))
        near = min([g for g in gaps if g > 0.0], default=1e9)
        # two rounds on one line, r and R: they touch when their middles stand 2 √(r R) apart along it
        return max(near - 2.0 * math.sqrt(max(radius, 0.0) * self.wheel) - CLEAR, 0.0)

    def at(self, s) -> np.ndarray:
        """The loop as drawn, (…, 2)."""
        m = len(self.points)
        f = np.mod(np.asarray(s, float), self.length) / self.length * m
        i = np.minimum(f.astype(np.int64), m - 1)
        t = (f - i)[..., None]
        return self.points[i] * (1.0 - t) + self.points[(i + 1) % m] * t

    def drawn(self, travel) -> np.ndarray:
        """(n, links, 2): where the pins stand on the loop as drawn."""
        c = np.arange(self.links) * self.pitch + np.atleast_1d(np.asarray(travel, float))[:, None]
        return self.at(np.mod(self.sign * c + self.start, self.length))

    def ends(self) -> np.ndarray:
        """x of what holds the lower run down, from back to front: its ends and the rollers."""
        a, b = self.at(self.low[0])[0], self.at(self.low[1])[0]
        return np.sort(np.concatenate([[a, b], self.rollers]))

    def give(self, x, share: float = 1.0) -> np.ndarray:
        """How far the shoes can be lifted at ``x`` with ``share`` of the slack: 0 under a roller and beyond the ends."""
        x = np.asarray(x, float)
        e = self.ends()
        k = np.clip(np.searchsorted(e, x, side="right") - 1, 0, len(e) - 2)
        a, b = e[k], e[k + 1]
        gap, dull = np.maximum(b - a, 1e-6), DULL * self.pitch          # (a link under a roller stays flat)
        room = np.maximum(gap - 2.0 * dull, 0.0)
        most = np.sqrt(0.5 * self.spare * share * room)
        u = np.clip((x - a - dull) / np.maximum(room, 1e-6), 0.0, 1.0)
        if self.stroke:                                             # as steep as ``push`` lets it beside the rollers, too
            steep = STEEP[0] + (STEEP[1] - STEEP[0]) * self.push
            most = np.minimum(most, np.minimum(max(MOST_GIVE, WRAP * self.wheel), steep * room / math.pi))
            up = 0.9 * most * np.sin(math.pi * u) ** SHAPE
            # beside the wheels no more than the shoes can do there (``_most_ground``), the sliding one in as far as such a stone
            # needs it: a bow A over a gap g takes (πA)²/4g of chain
            in_ = min(self.stroke, float(((0.9 * math.pi * most) ** 2 / np.maximum(4.0 * room, 1e-6)).max(initial=0.0)))
            for s, more in ((self.low[0], 0.0), (self.low[1], in_)):
                up = np.minimum(up, _lever(self, np.abs(x - self.at(s)[0]) - more))
        else:
            up = 0.7 * np.minimum(most, np.minimum(MOST_GIVE, 0.25 * room)) * (4.0 * u * (1.0 - u)) ** 2
        return np.where((x > e[0]) & (x < e[-1]), up, 0.0)

    def need(self, x, lifted) -> np.ndarray:
        """(n,): metres of chain that shoes lifted by ``lifted`` (n, k) at ``x`` (k,) take, one bump per gap."""
        e = self.ends()
        out = np.zeros(len(lifted))
        for a, b in zip(e, e[1:]):
            k = np.flatnonzero((x > a + 1e-6) & (x < b - 1e-6))
            if len(k):
                d = np.maximum(lifted[:, k], 0.0)
                out += (0.5 * d * d * (1.0 / np.maximum(x[k] - a, 0.25 * self.pitch)
                                       + 1.0 / np.maximum(b - x[k], 0.25 * self.pitch))).max(1)
        return out


# ---------------------------------------------------------------------------------------------------------------------
# a loop -> a chain
# ---------------------------------------------------------------------------------------------------------------------

def of_loop(loop: T.Loop, links: int, plane, out: float, rollers=(), carriers=(), drive: int = 0) -> Chain | None:
    """``of_points`` of a ``core.tracks.Loop``. ``plane`` (2, 3): the loop's own x, y (, 1) -> x, z of the set. ``rollers`` /
    ``carriers``: loop x, y; the wheels the chain only touches count as both. ``drive``: its place in ``loop.wheels``. A machine
    made larger or smaller has a ``plane`` that does the same: the chain is as long as it is there."""
    G = np.asarray(plane, float)
    size = math.sqrt(abs(float(np.linalg.det(G[:, :2]))))
    to = lambda q: np.asarray(q, float).reshape(-1, 2) @ G[:, :2].T + G[:, 2]                   # noqa: E731
    m = max(64, int(math.ceil(loop.length / TABLE)))
    touch = [w.centre for w in loop.wheels if w.wrap <= 0.6]
    small = [to(list(q) + touch) if len(q) or touch else () for q in (rollers, carriers)]
    return of_points(to(loop.point2(np.arange(m) * (loop.length / m))), size * loop.length, links, size * loop.pitch, out, *small,
                     drive=to(loop.wheels[drive].centre)[0])


def of_points(P, length: float, links: int, pitch: float, out: float, rollers=(), carriers=(), drive=None) -> Chain | None:
    """The chain of a loop given as ``P`` (M, 2), x and z of the set at ``k * length / M`` metres of chain. ``rollers`` /
    ``carriers``: x, z of the small wheels that run on the lower and the upper run; no rollers known: they are taken to be
    there, one every two and a half links. ``drive``: x, z of the wheel that drives it. None when the track has no lower or no
    upper run."""
    P = np.asarray(P, float)
    L, p, M = float(length), float(pitch), len(P)
    if links < 6 or M < 32 or not np.isfinite(P).all():
        return None
    x, z = P[:, 0], P[:, 1]
    side = 1.0 if float((x * np.roll(z, -1) - np.roll(x, -1) * z).sum()) > 0.0 else -1.0
    w = max(1, int(round(0.02 / (L / M))))                          # directions over 2 cm: the table is float32
    d = np.roll(P, -w, 0) - P
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    n = np.roll(d, -w, 0)
    straight = np.abs(d[:, 0] * n[:, 1] - d[:, 1] * n[:, 0]) < 0.0015
    face = d[:, 0] * side                                           # 1 = this stretch looks down, -1 = up
    lo = _longest(straight & (face > 0.7))
    up = _longest(face < -0.7)
    if lo is None or up is None or min(lo[1], up[1]) * L / M < 2.0 * p:
        return None
    even = np.flatnonzero(straight[(up[0] + np.arange(up[1])) % M])  # (the round of the wheels at its ends is not the run)
    if not len(even):
        return None
    up = ((up[0] + int(even[0])) % M, int(even[-1] - even[0]) + 1)
    lo, up = ((a, n + 2 * w - 1) for a, n in (lo, up))              # (what a direction looks ahead belongs to it)
    # the two stretches between them: the drive's and the other wheel's
    ends = [((lo[0] + lo[1]) % M, (up[0] - lo[0] - lo[1]) % M), ((up[0] + up[1]) % M, (lo[0] - up[0] - up[1]) % M)]
    mids = [(a + b // 2) % M for a, b in ends]
    k = 1
    if drive is not None:
        k = int(np.argmin([np.linalg.norm(P[i] - np.asarray(drive, float)) for i in mids]))
    mid = mids[k]
    ahead = k == 1                                                  # from the drive on, the lower run comes first
    sign = 1.0 if ahead else -1.0
    pts = np.roll(P, -mid, 0) if ahead else np.roll(P[::-1], mid + 1, 0)
    h = L / M
    S = lambda i: float((sign * (i - mid)) % M) * h                 # noqa: E731
    low, top = ((S(r[0]), S(r[0] + r[1])) for r in (lo, up))
    if not ahead:
        low, top = low[::-1], top[::-1]
    if not 0.0 < low[0] < low[1] <= top[0] < top[1]:
        return None
    ch = Chain(int(links), p, L, pts, -sign * mid * h, sign, low, top, np.zeros(0), np.zeros(0), float(out), 0.0, 0.0,
               max(0.5 * float(np.ptp(pts[:, 1])), p))
    x0, x1 = sorted((ch.at(low[0])[0], ch.at(low[1])[0]))
    line = 0.5 * (ch.at(low[0])[1] + ch.at(low[1])[1])
    half = 0.5 * (line + 0.5 * (ch.at(top[0])[1] + ch.at(top[1])[1]))
    xs = np.unique(np.round([q[0] for q in rollers if q[1] < half and x0 + 0.3 * p < q[0] < x1 - 0.3 * p], 4))
    if not len(xs):
        xs = np.linspace(x0, x1, max(1, int(round((x1 - x0) / (2.5 * p)))) + 1)[1:-1]
    ch.rollers = np.asarray(xs, float)
    sc = [top[0], top[1]]
    grid = np.linspace(top[0], top[1], 400)
    Q = ch.at(grid)[:, 0]
    for q in carriers:
        if q[1] > half:
            j = int(np.argmin(np.abs(Q - q[0])))
            if abs(Q[j] - q[0]) < p and 5 < j < 394:
                sc.append(float(grid[j]))
    ch.carriers = np.unique(np.round(sc, 5))
    spans = np.diff(ch.carriers)
    free = ((low[1] - low[0]) + (top[1] - top[0])) / p
    ch.play = float(min(PLAY, PLAY_SHARE * p, (8.0 / 3.0 * BOW ** 2 * spans).sum() / max(free, 1.0)))
    ch.slack = ch.play * free
    return ch


def _longest(good) -> tuple | None:
    """(first, how many) of the longest row of True round the loop."""
    n = len(good)
    if good.all() or not good.any():
        return None
    first = int(np.flatnonzero(~good)[0])
    g = np.roll(good, -first).astype(int)
    e = np.diff(np.concatenate([[0], g, [0]]))
    a, b = np.flatnonzero(e > 0), np.flatnonzero(e < 0)
    k = int(np.argmax(b - a))
    return int((a[k] + first) % n), int(b[k] - a[k])


# ---------------------------------------------------------------------------------------------------------------------
# every pin at every frame
# ---------------------------------------------------------------------------------------------------------------------

def _tri(a, b, c, d):
    """Solve n systems of m equations at once: a (below), b (on), c (above) the diagonal, d the right side, all (m, n)."""
    m = len(b)
    c, d = c.copy(), d.copy()
    c[0] /= b[0]
    d[0] /= b[0]
    for k in range(1, m):
        w = 1.0 / (b[k] - a[k] * c[k - 1])
        c[k] *= w
        d[k] = (d[k] - a[k] * d[k - 1]) * w
    for k in range(m - 2, -1, -1):
        d[k] -= c[k] * d[k + 1]
    return d


def _read(ground, x0, step, x):
    """``ground`` (n, G) on an even grid from x0, read at x (n, ...); ``x0``: one number or one per row."""
    n, G = ground.shape
    x0 = np.reshape(x0, (-1,) + (1,) * (x.ndim - 1))
    f = np.clip((x - x0) / step, 0.0, G - 1.000001)
    i = f.astype(np.int64)
    f = f - i
    at = i + (np.arange(n) * G).reshape((n,) + (1,) * (x.ndim - 1))
    flat = ground.ravel()
    return flat[at] * (1.0 - f) + flat[at + 1] * f


def _shoulders(ground, step: float):
    """The ground with a slope of ``SHOULDER`` beside every upright side: a shoe whose middle has passed an edge goes down over it,
    in place of losing it from one picture to the next."""
    out = ground.copy()
    d = SHOULDER * step
    for k in range(1, out.shape[1]):
        np.maximum(out[:, k], out[:, k - 1] - d, out=out[:, k])
    for k in range(out.shape[1] - 2, -1, -1):
        np.maximum(out[:, k], out[:, k + 1] - d, out=out[:, k])
    return out


def _lever(ch, d):
    """How high the ground can lift a shoe ``d`` metres from where the chain comes off a wheel."""
    lever = LEVER if not ch.stroke else max(LEVER, 0.6 * (STEEP[0] + (STEEP[1] - STEEP[0]) * ch.push))
    d = np.maximum(d, 0.0)
    return lever * d * d / (d + ch.pitch)


def _most_ground(ch, x0, step, G, way, line, push):
    """The highest ground (n, G) that lifts a shoe beside a wheel: none under the wheel itself (the machine is up there), and from
    there on more and more, up to ``LEVER`` per metre – and nowhere higher than all of the chain's slack reaches. A link held at
    the wheel would stand up like a lever over an edge just beside it."""
    x = x0[:, None] + step * np.arange(G)
    out = np.full(x.shape, math.sqrt(0.5 * ch.spare * abs(ch.at(ch.low[1])[0] - ch.at(ch.low[0])[0])))
    for s, w, on in ((ch.low[0], way, 0.0), (ch.low[1], -way, 1.0)):
        d = w * (x - ch.at(s)[0] - on * push[:, None])
        up = ch.wheel - np.sqrt(np.maximum(ch.wheel ** 2 - np.clip(-d, 0.0, ch.wheel) ** 2, 0.0))
        out = np.minimum(out, up + _lever(ch, d))
    return out + line(x) - ch.out


def _bows(ch: Chain):
    """The spans of the upper run: (s of their ends, sum of their lengths cubed / 24)."""
    e = ch.carriers
    return e, float((np.diff(e) ** 3).sum()) / 24.0


def bow(ch: Chain) -> float:
    """How much the upper run bends on flat ground, 1 / m."""
    return math.sqrt(ch.slack / max(_bows(ch)[1], 1e-12))


def solve(ch: Chain, travel, x0: float = 0.0, step: float = FINE, ground=None, part: int = 1500, slide=None):
    """(n, links, 2): pin i of the chain at every frame – the pin that stands at ``i * pitch + travel`` on the loop as drawn, x and
    z of the set. ``ground`` (n, G): how high the ground stands (z of the set, ``AIR``: none) at
    x0 (one number, or one per frame) + k * step. ``slide`` (n,): how far a tensioner's wheel stands in."""
    T_ = np.atleast_1d(np.asarray(travel, float))
    n = len(T_)
    if ground is None:
        ground = np.full((n, 2), AIR)
    x0 = np.broadcast_to(np.asarray(x0, float), (n,))
    out = np.empty((n, ch.links, 2))
    u = np.zeros(n) if slide is None or not ch.stroke else np.clip(np.broadcast_to(np.asarray(slide, float), (n,)), 0.0, ch.stroke)
    for i in range(0, n, part):
        out[i:i + part] = _solve(ch, T_[i:i + part], x0[i:i + part], step, np.asarray(ground[i:i + part], float), u[i:i + part])
    return out


def tension(ch: Chain, travel, x0=0.0, step: float = FINE, ground=None, part: int = 1500) -> np.ndarray:
    """(n,): how far the shoes on the ground pull a tensioner's wheel in at every frame, 0 … ``stroke`` (arguments: ``solve``)."""
    T_ = np.atleast_1d(np.asarray(travel, float))
    n = len(T_)
    if not ch.stroke or ground is None:
        return np.zeros(n)
    x0 = np.broadcast_to(np.asarray(x0, float), (n,))
    took = np.concatenate([_solve(ch, T_[i:i + part], x0[i:i + part], step, np.asarray(ground[i:i + part], float), None)
                           for i in range(0, n, part)])
    us = np.linspace(0.0, ch.stroke, 200)
    free = us + ch.shorter(us)                                      # (rises with u: the chain set free)
    # the upper run hangs as on even ground: all the lower run takes comes from the wheel
    return np.interp(took - STILL, free, us)


def eased(way, u, stroke: float) -> np.ndarray:
    """``u`` (n,) without jumps along ``way`` (n,; metres of chain, never falling): the wheel is on its way in a little before the
    stone needs it and comes out again as smoothly. What it lacks at the very top (a few mm) the upper run gives: a wheel that is
    further in than needed lets that run hang and whip."""
    way, u = np.asarray(way, float), np.asarray(u, float)
    if len(u) < 2 or u.max() <= 0.0:
        return u.copy()
    w = EASE * way
    v = np.maximum(np.maximum.accumulate(u + w) - w, np.maximum.accumulate((u - w)[::-1])[::-1] + w)
    # smoothed over CALM metres of chain, on an even grid of the way
    m = int(min(max(math.ceil((way[-1] - way[0]) / (0.25 * CALM)), 1), 200000)) + 1
    if m < 3:
        return np.minimum(v, stroke)
    grid = np.linspace(way[0], way[-1], m)
    order = np.concatenate([[True], np.diff(way) > 0.0])
    g = np.interp(grid, way[order], v[order])
    r = max(1, int(round(CALM / (grid[1] - grid[0]))))
    pad = np.pad(g, r, mode="edge")
    k = np.hanning(2 * r + 3)[1:-1]
    g = np.convolve(pad, k / k.sum(), "valid")
    return np.clip(np.interp(way, grid, g), 0.0, stroke)


def _solve(ch: Chain, travel, x0, step, ground, slide):
    """``slide`` (n,): how far the tensioner's wheel stands in; None: only how much chain the lower run takes then, with the wheel as
    drawn and the run pulled tight."""
    n, N, L = len(travel), ch.links, ch.length
    p = L / N
    q = p + ch.play
    s0 = np.mod(ch.sign * travel + ch.start, L)                     # of pin 0
    o = np.mod(s0, p)
    row0 = np.rint((s0 - o) / p).astype(np.int64)
    lo0, lo1 = max(ch.low[0], 0.55 * p), ch.low[1]
    up0, up1 = ch.top[0], min(ch.top[1], L - 0.55 * p)
    ja = np.floor((lo0 - o) / p).astype(np.int64)                    # the last pin the drive holds before the lower run
    m = int(math.ceil((lo1 - lo0) / p)) + 1
    ask, slides = slide is None, ch.stroke > 0.0
    if slides:                                                      # (pins come onto the wheel later: the stone has them)
        m = min(m + int(math.ceil(ch.spare / p)), N - 3)
    in_ = np.zeros(n) if ask else slide
    push = in_[:, None] * (ch.inward if slides else np.zeros(2))    # how far the wheel and all on it has moved
    less = ch.shorter(in_) if slides else np.zeros(n)               # … and the upper run is shorter
    first = o + ja * p                                              # its s
    A = ch.at(first)
    way = 1.0 if ch.at(lo1)[0] >= ch.at(lo0)[0] else -1.0
    E0, E1 = ch.at(lo0), ch.at(lo1)
    slope = (E1[1] - E0[1]) / (E1[0] - E0[0])
    line = lambda x: E0[1] + slope * (x - E0[0])                    # noqa: E731
    s = first[None, :] + np.arange(m + 1)[:, None] * p              # (m + 1, n), as drawn
    on = s >= lo1 - 1e-9                                            # past the lower run: on the wheel
    pin = ch.at(s)
    start = lagged = np.full(n, -m * ch.play) - in_
    if slides:
        on = s - lagged >= lo1 - 1e-9
        pin = np.where(on[..., None], ch.at(s - lagged) + push, ch.at(np.minimum(s, lo1)))
        on[m] = True
    X, Z = pin[..., 0].copy(), pin[..., 1].copy()
    e, cube = _bows(ch)
    if slides:
        cube = cube - ((e[1] - e[0]) ** 3 - (e[1] - e[0] - less) ** 3) / 24.0
    looks = max(2, int(math.ceil(p / LOOK)))
    t = (np.arange(looks) + 0.5) / looks
    cube = np.maximum(cube, 1e-12)
    slack = ch.slack + less
    # how much both runs bend, squared: what the lower run leaves of the slack is what the upper run hangs with
    most = np.broadcast_to((slack + in_) / cube, (n,))
    lo_u, hi_u, lo_h, hi_h = np.zeros(n), most.copy(), slack + in_, -(slack + in_)
    square = np.zeros(n) if ask else 0.5 * most                     # (asked: pulled tight, as the cylinder does over a pit)
    ground = np.minimum(_shoulders(ground, step), _most_ground(ch, x0, step, ground.shape[1], way, line, push[:, 0]))
    for turn in range(ROUNDS):
        # the string: heights of the pins at the x they have now
        du = np.maximum(np.abs(np.diff(X, axis=0)), 0.2 * p)        # (m, n)
        xs = X[:-1, :, None] * (1 - t) + X[1:, :, None] * t         # (m, n, looks)
        g = _read(ground, x0, step, xs.transpose(1, 0, 2)).transpose(1, 0, 2) + ch.out
        hold = np.zeros((m + 1, n), bool)
        hold[0] = True
        hold |= on
        hold[m] = True
        want = np.where(hold, ch.at(s - np.where(on, lagged, 0.0))[..., 1] + np.where(on, push[:, 1], 0.0), 0.0)
        Z = _string(np.where(hold, want, Z), hold, du, np.sqrt(square), g, t, *_rollers(ch, X, way, line, push[:, 0]),
                    tol=1e-5 if turn == ROUNDS - 1 else 1e-4)
        X, Z, lag, over = _lay(ch, X, Z, on, s, A, q, way, line, lagged, push)
        lagged = lag
        if turn == ROUNDS - 1:
            break
        if slides:                                                  # (which pins are on the wheel now)
            wild = np.abs(np.hypot(X[1:] - X[:-1], Z[1:] - Z[:-1]) - q).max(0) > 1e-3
            lagged = np.where(wild, start, lagged)                  # (a run that hung too deep: no pin finds the wheel – once more)
            on = s - lagged >= lo1 - 1e-9
            on[m] = True
        if ask:
            if turn > 2:
                return over
            continue
        h = slack - over - cube * square                            # falls as they bend more; 0 is the answer
        up = h > 0.0
        lo_u, lo_h = np.where(up, square, lo_u), np.where(up, h, lo_h)
        hi_u, hi_h = np.where(up, hi_u, square), np.where(up, hi_h, h)
        if turn == 0:
            square = np.zeros(n)                                    # (straight: does the ground alone take all there is?)
        else:
            f = np.clip(lo_h / np.maximum(lo_h - hi_h, 1e-12), 0.0, 1.0)
            square = np.where(lo_h > 0.0, lo_u + f * (hi_u - lo_u), 0.0)
        if turn == 1:                                               # (its shape has settled: only now it counts)
            square = np.where(up, square, 0.0)
            hi_u = np.where(up, hi_u, 0.0)
    torn = lambda X, Z: np.flatnonzero(np.abs(np.hypot(np.diff(X, axis=0), np.diff(Z, axis=0)) - q).max(0) > 1e-3)     # noqa: E731
    w = torn(X, Z) if slides else ()
    if len(w):                                                      # (ground too wild for it: pulled tight, it always closes)
        few = [v[:, w] for v in (X, Z, s)]
        lag_, over_ = start[w], None
        flat = line(few[0])
        few[1] = flat
        for _turn in range(3):
            on_ = few[2] - lag_ >= lo1 - 1e-9
            on_[m] = True
            few[0], few[1], lag_, over_ = _lay(ch, few[0], np.where(on_, few[1], line(few[0])), on_, few[2], A[w], q, way, line, lag_,
                                               push[w])
        X[:, w], Z[:, w], on[:, w], lag[w], over[w] = few[0], few[1], on_, lag_, over_
    # (``over`` counts from the wheel as drawn: with it ``in_`` metres in, the lower run is that much shorter)
    much = over + in_ > 0.95 * (slack + in_)
    if much.any():                                                  # more than the chain has: the stone wins less
        w = np.flatnonzero(much)
        f = np.sqrt(0.95 * (slack + in_)[w] / (over + in_)[w])
        flat = line(X[:, w])
        Zw = np.where(on[:, w], Z[:, w], flat + f * (Z[:, w] - flat))
        Zw[0] = Z[0, w]
        X[:, w], Z[:, w], lag[w], over[w] = _lay(ch, X[:, w], Zw, on[:, w], s[:, w], A[w], q, way, line, lag[w], push[w])
    return _round(ch, X, Z, on, s, o, ja, lag, q, p, row0, up0, up1, push, less)


def _rollers(ch, X, way, line, push):
    """What holds the chain down, for each frame: (the link it stands on (n, holds), how far along it, the height it leaves the
    pins). The rollers, and the wheels at both ends: a pin near where the chain comes off a wheel stays outside its round."""
    u, ur = way * X, np.sort(way * ch.rollers)
    fr = np.arange(u.shape[1])[:, None]
    k = np.clip((u[:, :, None] <= ur).sum(0) - 1, 0, len(u) - 2)
    a, b = u[k, fr], u[k + 1, fr]
    w = np.clip((ur - a) / np.maximum(b - a, 1e-9), 0.0, 1.0)
    e = way * (np.array([ch.at(ch.low[0])[0], ch.at(ch.low[1])[0]]) + push[:, None] * [0.0, 1.0])       # (n, 2)
    near = np.abs(u[:, :, None] - e).argmin(0)
    near = np.clip(np.concatenate([near - 1, near, near + 1], 1), 1, len(u) - 2)
    off = np.minimum(np.abs(u[near, fr] - np.tile(e, (1, 3))), ch.wheel)
    return (np.concatenate([k, near], 1), np.concatenate([w, np.zeros(near.shape)], 1),
            np.concatenate([np.broadcast_to(line(way * ur), k.shape),
                            line(way * u[near, fr]) + ch.wheel - np.sqrt(ch.wheel ** 2 - off ** 2)], 1))


def _string(Z, hold, du, kappa, g, t, kr, wr, top, tol=1e-6):
    """The heights of the pins of the lower run (m + 1, n): the least of the pull along the links, the weight ``kappa``, the
    ground ``g`` (m, n, looks) under them and the rollers over them. A sum of squares, some one-sided: Newton's steps, each
    one cut short where the sum starts to grow again; a frame that has come to rest (``tol``, m) takes no part any more."""
    m, looks = len(du), len(t)
    k0 = STIFF * 4.0 / looks
    Z = Z.copy()
    go = np.arange(Z.shape[1])
    rest = 1.0 - t
    hard = np.where(np.arange(kr.shape[1]) < kr.shape[1] - 6, HELD, WHEEL)

    def look(z, w):
        """What presses, and the slope of the sum (m + 1, w)."""
        d, n = du[:, w], len(w)
        fr = np.arange(n)[:, None]
        push = (g if n == g.shape[1] else g[:, w]) - (z[:-1, :, None] * rest + z[1:, :, None] * t)
        on = push > 0.0
        push *= k0 * on
        K, W = kr[w], wr[w]
        lift = z[K, fr] * (1 - W) + z[K + 1, fr] * W - top[w]
        on_r = lift > 0.0
        pull = hard * np.where(on_r, lift, 0.0)
        flat = (K * n + fr).ravel()
        add = lambda v: np.bincount(flat, v.ravel(), m * n).reshape(m, n)       # noqa: E731
        f = np.diff(z, axis=0) / d
        s = np.zeros_like(z)
        half = 0.5 * d * kappa[w]
        s[:-1] += half - f - push @ rest + add(pull * (1 - W))
        s[1:] += half + f - push @ t + add(pull * W)
        s[hold[:, w]] = 0.0
        return s, on, on_r, add, W

    slope, on, on_r, add, W = look(Z, go)
    for _ in range(40):
        k, h, d = k0 * on, hard * on_r, du[:, go]
        mid = np.zeros((m + 1, len(go)))
        mid[:-1] += 1.0 / d + k @ rest ** 2 + add(h * (1 - W) ** 2)
        mid[1:] += 1.0 / d + k @ t ** 2 + add(h * W * W)
        off = -1.0 / d + k @ (t * rest) + add(h * W * (1 - W))
        lower, upper = np.zeros_like(mid), np.zeros_like(mid)
        lower[1:], upper[:-1] = off, off
        H = hold[:, go]
        mid[H], lower[H], upper[H] = 1.0, 0.0, 0.0
        way = _tri(lower, mid, upper, -slope)
        z = Z[:, go]
        s0 = (slope * way).sum(0)
        a = np.ones(len(go))
        got = look(z + way, go)
        s1 = (got[0] * way).sum(0)
        far = s1 > 0.1 * np.abs(s0) + 1e-15
        if far.any():
            lo, hi, f0, f1 = np.zeros(len(go)), np.ones(len(go)), s0.copy(), s1.copy()
            for _turn in range(4):
                a = np.where(far, lo + (hi - lo) * np.clip(-f0 / np.maximum(f1 - f0, 1e-30), 0.05, 0.95), a)
                got = look(z + a * way, go)
                f = (got[0] * way).sum(0)
                up = f > 0.0
                hi, f1 = np.where(up, a, hi), np.where(up, f, f1)
                lo, f0 = np.where(up, lo, a), np.where(up, f0, f)
                far &= np.abs(f) > 0.1 * np.abs(s0)
                if not far.any():
                    break
        Z[:, go] = z + a * way
        more = np.abs(a * way).max(0) > tol
        if not more.any():
            break
        slope, on, on_r, add, W = got
        if not more.all():
            go = go[more]
            slope, on, on_r, add, W = look(Z[:, go], go)
    return Z


def _lay(ch, X, Z, on, s, A, q, way, line, lagged, push):
    """The pins of the lower run one link apart from the drive on, the first one on the wheel at its other end where the last
    link reaches it. (X, Z, how far the chain lags behind the loop as drawn there, metres of chain more than flat.)"""
    m, n = len(X) - 1, X.shape[1]
    X, Z = X.copy(), Z.copy()
    X[0], Z[0] = A[:, 0], A[:, 1]
    lag = lagged.copy()
    far = (m + 1) * ch.play + ch.stroke, ch.pitch + (ch.spare if ch.stroke else 0.0)
    done = np.zeros(n, bool)
    for k in range(1, m + 1):
        dz = Z[k] - Z[k - 1]
        free = ~on[k]
        X[k] = np.where(free, X[k - 1] + way * np.sqrt(np.maximum(q * q - dz * dz, 0.25 * q * q)), X[k])
        new = np.flatnonzero(on[k] & ~done)
        if len(new):
            a = np.stack([X[k - 1, new], Z[k - 1, new]], 1) - push[new]
            u1 = s[k, new] - lagged[new]
            f1 = np.linalg.norm(ch.at(u1) - a, axis=1) - q
            for _ in range(5):
                u1 = u1 - f1 / 0.98
                f1 = np.linalg.norm(ch.at(u1) - a, axis=1) - q
            lag[new] = np.clip(s[k, new] - u1, -far[0], far[1])     # (whatever the ground: it goes round)
            done[new] = True
        old = np.flatnonzero(on[k])
        if len(old):
            P = ch.at(s[k, old] - lag[old]) + push[old]
            X[k, old], Z[k, old] = P[:, 0], P[:, 1]
    links = on.argmax(0)                                            # links between the drive and the first pin on the wheel
    return X, Z, lag, lag + links * ch.play


def _round(ch, X, Z, on, s, o, ja, lag, q, p, row0, up0, up1, push, less):
    """All pins: the drive's as drawn, the lower run, on over the other wheel, the upper run in bows; then by the pins' names.
    A tensioner's wheel moved by ``push`` (n, 2) makes the first span of the upper run ``less`` (n,) shorter: along that run ``s``
    counts back from the drive, so what is on the wheel stands ``less`` further on."""
    m, n = len(X) - 1, X.shape[1]
    N, L = ch.links, ch.length
    k = np.arange(N + 1)[None, :]                                   # pins from the drive's last one on: 0 … N = itself again
    sd = (o + ja * p)[:, None] + k * p                              # as drawn
    sl = sd - lag[:, None]
    P = ch.at(sl) + push[:, None]
    # the upper run
    jt = np.floor((up0 + lag - (o + ja * p)) / p + 1e-9).astype(np.int64)          # the last pin on the wheel
    je = np.ceil((up1 - (o + ja * p)) / p - 1e-9).astype(np.int64)                 # the first one the drive holds again
    st = sl[np.arange(n), jt] + less
    links = (je - jt).astype(float)
    dist = (o + ja * p) + je * p - st
    e, _cube = _bows(ch)
    E = np.repeat(e[None], n, 0)
    E[:, 0] += less
    wide = np.diff(E, axis=1)
    more = links * q - dist
    bend = np.sqrt(np.maximum(more, 0.0) / np.maximum((wide ** 3).sum(1) / 24.0, 1e-12))
    j = np.arange(int(links.max()) + 1)[None, :]
    way = j * q + np.minimum(more, 0.0)[:, None] * np.minimum(j / links[:, None], 1.0)
    cum = np.concatenate([np.zeros((n, 1)), np.cumsum(wide ** 3 / 24.0, axis=1)], 1)
    rows = np.arange(n)[:, None]

    def span(at):
        """(which span of the upper run, how long it is, how far along it)."""
        i = np.clip(np.searchsorted(e, at, side="right") - 1, 0, len(e) - 2)
        return i, wide[rows, i], np.clip(at - E[rows, i], 0.0, wide[rows, i])
    w = way
    for _ in range(3):
        i, len_, v = span(st[:, None] + w)
        # integral of (k/2 (len - 2 v))^2 / 2
        took = cum[rows, i] + (len_ ** 3 - (len_ - 2.0 * v) ** 3) / 48.0
        w = way - bend[:, None] ** 2 * took
    at = st[:, None] + w
    i, len_, v = span(at)
    down = 0.5 * bend[:, None] * v * (len_ - v)
    ends = ch.at(e)
    d = np.diff(ends, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    nrm = np.where(nrm[:, 1:] > 0.0, -nrm, nrm)
    flat_ = ch.at(at)
    if ch.stroke:                                                   # its first span runs from the wheel as it stands now
        k0 = at < e[1]
        f = np.clip((at - E[:, :1]) / wide[:, :1], None, 1.0)[..., None]
        a0 = ends[0] + push[:, None]
        flat_ = np.where((k0 & (at >= E[:, :1]))[..., None], a0 * (1.0 - f) + ends[1] * f,
                         np.where(k0[..., None], ch.at(at - less[:, None]) + push[:, None], flat_))
    U = flat_ + down[..., None] * nrm[i]
    # every link its own length (one that leaves a wheel bends there), what is over spread on all of them
    fr = np.arange(n)
    U[:, 0], U[fr, je - jt] = P[fr, jt], ch.at(sd[fr, je])
    step = np.diff(U, axis=1)
    step *= np.where(j[:, 1:] <= links[:, None], q / np.maximum(np.linalg.norm(step, axis=2), 1e-9), 0.0)[..., None]
    way = np.cumsum(step, axis=1) + U[:, :1]
    miss = (U[fr, je - jt] - way[fr, je - jt - 1]) / links[:, None]
    U[:, 1:] = way + miss[:, None] * j[:, 1:, None]
    # put together
    col = k - jt[:, None]
    in_top = (col > 0) & (k < je[:, None])
    fr = np.arange(n)[:, None]
    P = np.where(in_top[..., None], U[fr, np.clip(col, 0, U.shape[1] - 1)], P)
    P = np.where((k >= je[:, None])[..., None], ch.at(sd), P)
    low = np.stack([X.T, Z.T], -1)
    P[:, :m + 1] = np.where(on.T[..., None], P[:, :m + 1], low)
    P[:, 0] = low[:, 0]
    # pin i of the chain is row (row0 ± i): how many pins after the drive's last one?
    i = np.arange(N)[None, :]
    r = np.mod(row0[:, None] + int(ch.sign) * i - ja[:, None], N)
    return P[fr, r]


def flat(ch: Chain, ground, x0: float, step: float):
    """(n,) True where the ground under the lower run is so even that no shoe is lifted and none hangs."""
    a, b = sorted((ch.at(ch.low[0])[0], ch.at(ch.low[1])[0]))
    i, j = max(0, int(math.floor((a - x0) / step))), int(math.ceil((b - x0) / step)) + 1
    g = ground[:, i:j]
    x = x0 + step * np.arange(i, i + g.shape[1])
    A, B = ch.at(ch.low[0]), ch.at(ch.low[1])
    line = A[1] + (B[1] - A[1]) * (x - A[0]) / (B[0] - A[0]) - ch.out
    return np.abs(g - line).max(1) < FLAT
