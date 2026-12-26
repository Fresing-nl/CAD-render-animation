"""A track's chain that gives with the ground (task 0922a) – no Blender here. Metres, radians.

A track is a closed chain of stiff links round its wheels. The rollers sit fast in the track's frame. A stone between two
rollers lifts the shoes there until the chain is tight; from then on it lifts the frame (``core/track_ride.py``). What the
lower run takes, the upper run gives back: its bow gets flatter.

**Coordinates:** the set's own upright plane, x forward, z up (``track_ride``'s machine coordinates with the set as drawn).
**Along the chain:** ``s`` metres of the loop from the middle of the drive wheel's wrap, counted in the direction that comes to
the lower run first.

- ``of_loop`` makes a ``Chain`` from ``core.tracks.Loop``. The loop as drawn is tight; the slack is the **play in the pins**:
  every link of the straight runs is ``play`` longer (at most ``PLAY`` = half a millimetre), enough for a bow of ``BOW`` of
  each span of the upper run.
- ``Chain.give(x)``: how far the ground may stand up into the track at x before the frame feels it.
- ``solve``: every pin at every frame. The **lower run** is a string of stiff links over the ground and under the rollers, with
  its weight (a stretch with nothing under it hangs down); the **drive wheel** keeps its pins, the wheel at the other end turns
  a little further or less; the **upper run** hangs over its carrier rollers in bows that close the chain exactly.

Every frame is worked out by itself: the same place gives the same chain, forwards and backwards.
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
FINE = 0.03                 # m between two places looked at along a link
STIFF, HELD = 300.0, 100.0  # of the ground and of a roller against the chain's own pull (1): soft enough that a stiff shoe
                            # rocking on a roller neither jumps nor digs in; some mm of both on the worst stones
TABLE = 0.004               # m between two points of the loop's table
FLAT = 0.0015               # m: ground this even lifts no shoe
ROUNDS = 4
AIR = -900.0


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

    def at(self, s) -> np.ndarray:
        """The loop as drawn, (…, 2)."""
        m = len(self.points)
        f = np.mod(np.asarray(s, float), self.length) / self.length * m
        i = np.minimum(f.astype(np.int64), m - 1)
        t = (f - i)[..., None]
        return self.points[i] * (1.0 - t) + self.points[(i + 1) % m] * t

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
        most = np.minimum(np.sqrt(0.5 * self.slack * share * room), np.minimum(MOST_GIVE, 0.25 * room))
        u = np.clip((x - a - dull) / np.maximum(room, 1e-6), 0.0, 1.0)
        return np.where((x > e[0]) & (x < e[-1]), 0.7 * most * (4.0 * u * (1.0 - u)) ** 2, 0.0)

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
    """``plane`` (2, 3): the loop's own x, y (, 1) -> x, z of the set. ``rollers`` / ``carriers``: loop x, y of the small wheels
    that run on the lower and the upper run; no rollers known: they are taken to be there, one every two and a half links.
    ``drive``: the drive wheel's place in ``loop.wheels``. None when the track has no lower or no upper run."""
    G = np.asarray(plane, float)
    L = loop.length
    m = max(64, int(math.ceil(L / TABLE)))
    c = np.arange(m) * (L / m)
    P = loop.point2(c) @ G[:, :2].T + G[:, 2]
    side = np.sign(np.linalg.det(G[:, :2])) or 1.0
    faces = []                                              # per piece: how much it faces down (1) or up (-1)
    for kind, data, n in zip(loop.kinds, loop.data, loop.lengths):
        if kind != "LINE" or n < 1e-6:
            faces.append(None)
            continue
        d = (np.asarray(data[1]) - np.asarray(data[0])) @ G[:, :2].T
        d = d / max(np.linalg.norm(d), 1e-12)
        faces.append(float(d[0] * side))                    # (anticlockwise: the outside is to the right of the way)
    K = len(faces)

    def run(want):
        """(first, last) piece of the longest row of lines that face this way, small wheels between them left out."""
        best = None
        good = [f is not None and f * want > 0.7 for f in faces]
        for i in range(K):
            if not good[i] or _good_before(good, faces, loop, i):
                continue
            j, n = i, 0.0
            last = i
            while True:
                if good[j % K]:
                    last = j
                    n += float(loop.lengths[j % K])
                elif faces[j % K] is not None or loop.wheels[loop.data[j % K][0]].wrap > 0.6:
                    break
                j += 1
                if j - i >= K:
                    break
            if best is None or n > best[2]:
                best = (i, last, n)
        return best
    lo, up = run(1.0), run(-1.0)
    if lo is None or up is None or lo[2] < 2.0 * loop.pitch or up[2] < 2.0 * loop.pitch:
        return None
    arc = next((i for i, (k, d) in enumerate(zip(loop.kinds, loop.data)) if k == "ARC" and d[0] == drive), 0)
    mid = float(loop.starts[arc]) + 0.5 * float(loop.lengths[arc])
    span = lambda r: (float(loop.starts[r[0] % K]), float(loop.starts[r[1] % K] + loop.lengths[r[1] % K]))  # noqa: E731
    (a, b), (u, v) = span(lo), span(up)
    ahead = np.mod(a - mid, L) <= np.mod(u - mid, L)
    sign = 1.0 if ahead else -1.0
    start = -sign * mid
    S = lambda x: float(np.mod(sign * x + start, L))        # noqa: E731
    low = (S(a), S(b)) if ahead else (S(b), S(a))
    top = (S(u), S(v)) if ahead else (S(v), S(u))
    if top[1] < 1e-9:
        top = (top[0], L)
    if not low[0] < low[1] <= top[0] < top[1]:
        return None
    pts = P if ahead else np.roll(P[::-1], 1, axis=0)
    # the table begins at s = 0
    f = np.mod(sign * (0.0 - start), L) if ahead else np.mod(L - np.mod(start * -sign, L), L)
    base = np.arange(m) * (L / m) + f
    k = np.mod(base, L) / L * m
    i = k.astype(int) % m
    t = (k - np.floor(k))[:, None]
    pts = pts[i] * (1 - t) + pts[(i + 1) % m] * t
    ch = Chain(int(links), float(loop.pitch), float(L), pts, start, sign, low, top, np.zeros(0), np.zeros(0), float(out), 0.0,
               0.0, max(0.5 * float(np.ptp(pts[:, 1])), float(loop.pitch)))
    inside = lambda q: np.asarray(q, float).reshape(-1, 2) @ G[:, :2].T + G[:, 2]                  # noqa: E731
    x0, x1 = sorted((ch.at(low[0])[0], ch.at(low[1])[0]))
    touch = [w.centre for w in loop.wheels if w.wrap <= 0.6]
    got = inside(list(rollers) + touch) if len(rollers) or len(touch) else np.zeros((0, 2))
    line = 0.5 * (ch.at(low[0])[1] + ch.at(low[1])[1])
    half = 0.5 * (line + 0.5 * (ch.at(top[0])[1] + ch.at(top[1])[1]))
    xs = np.unique(np.round([q[0] for q in got if q[1] < half and x0 + 0.3 * loop.pitch < q[0] < x1 - 0.3 * loop.pitch], 4))
    if not len(xs):
        n = max(1, int(round((x1 - x0) / (2.5 * loop.pitch))))
        xs = np.linspace(x0, x1, n + 1)[1:-1]
    ch.rollers = np.asarray(xs, float)
    sc = [top[0], top[1]]
    grid = np.linspace(top[0], top[1], 400)
    Q = ch.at(grid)[:, 0]
    for q in inside(list(carriers) + touch) if len(carriers) or len(touch) else ():
        if q[1] > half:
            j = int(np.argmin(np.abs(Q - q[0])))
            if abs(Q[j] - q[0]) < loop.pitch and 5 < j < 394:
                sc.append(float(grid[j]))
    ch.carriers = np.unique(np.round(sc, 5))
    spans = np.diff(ch.carriers)
    free = ((low[1] - low[0]) + (top[1] - top[0])) / loop.pitch
    ch.play = float(min(PLAY, PLAY_SHARE * loop.pitch, (8.0 / 3.0 * BOW ** 2 * spans).sum() / max(free, 1.0)))
    ch.slack = ch.play * free
    return ch


def _good_before(good, faces, loop, i) -> bool:
    """Does the row of lines go on before piece ``i`` (over a wheel it hardly bends round)?"""
    K = len(good)
    j = (i - 1) % K
    if faces[j] is None and loop.kinds[j] == "ARC" and loop.wheels[loop.data[j][0]].wrap <= 0.6:
        j = (j - 1) % K
    return good[j] and j != i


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
    """``ground`` (n, G) on an even grid from x0, read at x (n, ...)."""
    n, G = ground.shape
    f = np.clip((x - x0) / step, 0.0, G - 1.000001)
    i = f.astype(np.int64)
    f = f - i
    at = i + (np.arange(n) * G).reshape((n,) + (1,) * (x.ndim - 1))
    flat = ground.ravel()
    return flat[at] * (1.0 - f) + flat[at + 1] * f


def _bows(ch: Chain):
    """The spans of the upper run: (s of their ends, sum of their lengths cubed / 24)."""
    e = ch.carriers
    return e, float((np.diff(e) ** 3).sum()) / 24.0


def bow(ch: Chain) -> float:
    """How much the upper run bends on flat ground, 1 / m."""
    return math.sqrt(ch.slack / max(_bows(ch)[1], 1e-12))


def solve(ch: Chain, travel, x0: float = 0.0, step: float = FINE, ground=None, part: int = 1500):
    """(n, links, 2): pin i of the chain at every frame – the pin that stands at ``i * pitch + travel`` on the loop as drawn, x and
    z of the set. ``ground`` (n, G): how high the ground stands (z of the set, ``AIR``: none) at x0 + k * step."""
    T_ = np.atleast_1d(np.asarray(travel, float))
    n = len(T_)
    if ground is None:
        ground = np.full((n, 2), AIR)
    out = np.empty((n, ch.links, 2))
    for i in range(0, n, part):
        out[i:i + part] = _solve(ch, T_[i:i + part], x0, step, np.asarray(ground[i:i + part], float))
    return out


def _solve(ch: Chain, travel, x0, step, ground):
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
    first = o + ja * p                                              # its s
    A = ch.at(first)
    way = 1.0 if ch.at(lo1)[0] >= ch.at(lo0)[0] else -1.0
    E0, E1 = ch.at(lo0), ch.at(lo1)
    slope = (E1[1] - E0[1]) / (E1[0] - E0[0])
    line = lambda x: E0[1] + slope * (x - E0[0])                    # noqa: E731
    s = first[None, :] + np.arange(m + 1)[:, None] * p              # (m + 1, n), as drawn
    on = s >= lo1 - 1e-9                                            # past the lower run: on the wheel
    pin = ch.at(s)
    X, Z = pin[..., 0].copy(), pin[..., 1].copy()
    _e, cube = _bows(ch)
    looks = max(2, int(math.ceil(p / (1.4 * FINE))))
    t = (np.arange(looks) + 0.5) / looks
    lagged = np.full(n, -m * ch.play)
    low_k, high_k = np.zeros(n), np.full(n, math.sqrt(ch.slack / max(cube, 1e-12)))
    kappa = high_k.copy()
    for turn in range(ROUNDS):
        # the string: heights of the pins at the x they have now
        du = np.maximum(np.abs(np.diff(X, axis=0)), 0.2 * p)        # (m, n)
        xs = X[:-1, :, None] * (1 - t) + X[1:, :, None] * t         # (m, n, looks)
        g = _read(ground, x0, step, xs.transpose(1, 0, 2)).transpose(1, 0, 2) + ch.out
        hold = np.zeros((m + 1, n), bool)
        hold[0] = True
        hold |= on
        hold[m] = True
        want = np.where(hold, ch.at(s - np.where(on, lagged, 0.0))[..., 1], 0.0)
        Z = _string(np.where(hold, want, Z), hold, du, kappa, g, t, *_rollers(ch, X, way, line))
        X, Z, lag, over = _lay(ch, X, Z, on, s, A, q, way, line, lagged)
        got = np.sqrt(np.maximum(ch.slack - over, 0.0) / max(cube, 1e-12))                     # how the upper run bends with what is left
        high_k = np.where(got < kappa, np.minimum(high_k, kappa), high_k)
        low_k = np.where(got >= kappa, np.maximum(low_k, kappa), low_k)
        lagged = lag
        if turn < ROUNDS - 1:
            mid = 0.5 * (got + kappa)
            kappa = np.clip(mid, low_k, np.maximum(high_k, low_k))
    much = over > 0.95 * ch.slack
    if much.any():                                                  # more than the chain has: the stone wins less
        w = np.flatnonzero(much)
        f = np.sqrt(0.95 * ch.slack / over[w])
        flat = line(X[:, w])
        Zw = np.where(on[:, w], Z[:, w], flat + f * (Z[:, w] - flat))
        Zw[0] = Z[0, w]
        X[:, w], Z[:, w], lag[w], over[w] = _lay(ch, X[:, w], Zw, on[:, w], s[:, w], A[w], q, way, line, lag[w])
    return _round(ch, X, Z, on, s, o, ja, lag, q, p, row0, up0, up1)


def _rollers(ch, X, way, line):
    """What holds the chain down, for each frame: (the link it stands on (n, holds), how far along it, the height it leaves the
    pins). The rollers, and the wheels at both ends: a pin near where the chain comes off a wheel stays outside its round."""
    u, ur = way * X, np.sort(way * ch.rollers)
    fr = np.arange(u.shape[1])[:, None]
    k = np.clip((u[:, :, None] <= ur).sum(0) - 1, 0, len(u) - 2)
    a, b = u[k, fr], u[k + 1, fr]
    w = np.clip((ur - a) / np.maximum(b - a, 1e-9), 0.0, 1.0)
    e = way * np.array([ch.at(ch.low[0])[0], ch.at(ch.low[1])[0]])
    near = np.abs(u[:, :, None] - e).argmin(0)
    near = np.clip(np.concatenate([near - 1, near, near + 1], 1), 1, len(u) - 2)
    off = np.minimum(np.abs(u[near, fr] - np.tile(e, 3)), ch.wheel)
    return (np.concatenate([k, near], 1), np.concatenate([w, np.zeros(near.shape)], 1),
            np.concatenate([np.broadcast_to(line(way * ur), k.shape),
                            line(way * u[near, fr]) + ch.wheel - np.sqrt(ch.wheel ** 2 - off ** 2)], 1))


def _string(Z, hold, du, kappa, g, t, kr, wr, top):
    """The heights of the pins of the lower run (m + 1, n): the least of the pull along the links, the weight ``kappa``, the
    ground ``g`` (m, n, looks) under them and the rollers over them. A sum of squares, some one-sided: Newton's steps, each
    one cut short where the sum starts to grow again; a frame that has come to rest takes no part any more."""
    m, looks = len(du), len(t)
    k0 = STIFF * 4.0 / looks
    Z = Z.copy()
    go = np.arange(Z.shape[1])
    rest = 1.0 - t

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
        pull = HELD * np.where(on_r, lift, 0.0)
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
        k, h, d = k0 * on, HELD * on_r, du[:, go]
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
        more = np.abs(a * way).max(0) > 1e-6
        if not more.any():
            break
        slope, on, on_r, add, W = got
        if not more.all():
            go = go[more]
            slope, on, on_r, add, W = look(Z[:, go], go)
    return Z


def _lay(ch, X, Z, on, s, A, q, way, line, lagged):
    """The pins of the lower run one link apart from the drive on, the first one on the wheel at its other end where the last
    link reaches it. (X, Z, how far the chain lags behind the loop as drawn there, metres of chain more than flat.)"""
    m, n = len(X) - 1, X.shape[1]
    X, Z = X.copy(), Z.copy()
    X[0], Z[0] = A[:, 0], A[:, 1]
    lag = lagged.copy()
    done = np.zeros(n, bool)
    for k in range(1, m + 1):
        dz = Z[k] - Z[k - 1]
        free = ~on[k]
        X[k] = np.where(free, X[k - 1] + way * np.sqrt(np.maximum(q * q - dz * dz, 0.25 * q * q)), X[k])
        new = np.flatnonzero(on[k] & ~done)
        if len(new):
            a = np.stack([X[k - 1, new], Z[k - 1, new]], 1)
            u1 = s[k, new] - lagged[new]
            f1 = np.linalg.norm(ch.at(u1) - a, axis=1) - q
            for _ in range(5):
                u1 = u1 - f1 / 0.98
                f1 = np.linalg.norm(ch.at(u1) - a, axis=1) - q
            lag[new] = s[k, new] - u1
            done[new] = True
        old = np.flatnonzero(on[k])
        if len(old):
            P = ch.at(s[k, old] - lag[old])
            X[k, old], Z[k, old] = P[:, 0], P[:, 1]
    links = on.argmax(0)                                            # links between the drive and the first pin on the wheel
    return X, Z, lag, lag + links * ch.play


def _round(ch, X, Z, on, s, o, ja, lag, q, p, row0, up0, up1):
    """All pins: the drive's as drawn, the lower run, on over the other wheel, the upper run in bows; then by the pins' names."""
    m, n = len(X) - 1, X.shape[1]
    N, L = ch.links, ch.length
    k = np.arange(N + 1)[None, :]                                   # pins from the drive's last one on: 0 … N = itself again
    sd = (o + ja * p)[:, None] + k * p                              # as drawn
    sl = sd - lag[:, None]
    P = ch.at(sl)
    # the upper run
    jt = np.floor((up0 + lag - (o + ja * p)) / p + 1e-9).astype(np.int64)          # the last pin on the wheel
    je = np.ceil((up1 - (o + ja * p)) / p - 1e-9).astype(np.int64)                 # the first one the drive holds again
    st = sl[np.arange(n), jt]
    links = (je - jt).astype(float)
    dist = (o + ja * p) + je * p - st
    e, cube = _bows(ch)
    more = links * q - dist
    bend = np.sqrt(np.maximum(more, 0.0) / max(cube, 1e-12))
    j = np.arange(int(links.max()) + 1)[None, :]
    way = j * q + np.minimum(more, 0.0)[:, None] * np.minimum(j / links[:, None], 1.0)
    cum = np.concatenate([[0.0], np.cumsum(np.diff(e) ** 3 / 24.0)])
    w = way
    for _ in range(3):
        at = st[:, None] + w
        i = np.clip(np.searchsorted(e, at, side="right") - 1, 0, len(e) - 2)
        a, len_ = e[i], np.diff(e)[i]
        v = np.clip(at - a, 0.0, len_)
        # integral of (k/2 (len - 2 v))^2 / 2
        took = cum[i] + (len_ ** 3 - (len_ - 2.0 * v) ** 3) / 48.0
        w = way - bend[:, None] ** 2 * took
    at = st[:, None] + w
    i = np.clip(np.searchsorted(e, at, side="right") - 1, 0, len(e) - 2)
    a, len_ = e[i], np.diff(e)[i]
    v = np.clip(at - a, 0.0, len_)
    down = 0.5 * bend[:, None] * v * (len_ - v)
    ends = ch.at(e)
    d = np.diff(ends, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    nrm = np.where(nrm[:, 1:] > 0.0, -nrm, nrm)
    U = ch.at(at) + down[..., None] * nrm[i]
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
