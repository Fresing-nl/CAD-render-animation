"""The sea and a big ship that sinks and rises (task 0890f, round 2); no Blender.

**On her deck.** Water comes over the edge that is lowest first, as a front that runs inwards, round what stands there, and meets in the middle. The rule is
the one used for water on ships' decks: the front of a broken dam with the sea's height over the edge as its head. Without friction it runs at 2 √(g h)
(Ritter 1892); measured fronts are slower (friction, what stands on the deck), so ``QUICK`` x √(g h) here. ``arrival`` works out when the front is where,
once (a fast-marching front, so it is round behind a corner); ``Flood`` holds that and when each place falls dry again: her edges first, her middle last.
**Round her.** ``swell``: the water her hull pushes aside as she goes down (and that runs in as she comes up), less what runs over her deck, as long waves on
a coarse grid; foam is made where water pours and at the corners of her towers, and drifts with it.

A film looks these up; nothing is worked out while it plays. It is a picture, not a calculation of her stability. Lengths in metres in the ship's own
frame, z = 0 her afloat waterline; ``S`` = (n, 4, 4) her movement at pictures 1 … n; times in pictures."""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field, replace

import numpy as np

G = 9.81
QUICK = 1.0                      # the front's speed as a share of √(g h)
FILL = 1.5                       # s: how fast the water behind the front rises to the sea's height
THIN = .035                      # m of water right behind the front
LEAST = .02                      # m of sea over an edge before anything runs over it
UNEVEN = .45                     # s: tongues of the front run so far ahead and stay behind
GONE = .012                      # m: less than this is a wet deck
DRY = .5                         # m: the drawn sea is kept so far under plates no front has reached
LEAN = .4                        # m/s: … and comes up to them so fast before the front, so that its line is sharp
CALM = 1.5                       # m over her deck from which the waves run over it as outside
RIM = .06                        # of the water that runs off, as high at her edge as in her middle
NEVER = 1e6


@dataclass
class Grid:
    """Her deck as points ``dx`` apart, rows along y: index = j (nx + 1) + i."""
    x0: float
    y0: float
    dx: float
    nx: int
    ny: int
    inside: np.ndarray           # (ny + 1, nx + 1) m inside her edge, below 0 outside
    solid: np.ndarray            # (…) something stands there
    main: np.ndarray             # (…) her low deck; elsewhere her hull is closed over it
    keel: np.ndarray             # (…) m inside her waterline as she floats
    deck: float
    rim: np.ndarray               # (2, m) x and half breadth of the open edge, including both ends
    slow: np.ndarray | None = None   # (…) 0 … 1 the share of its speed the front keeps there

    @property
    def x(self):
        return self.x0 + self.dx * np.arange(self.nx + 1)

    @property
    def y(self):
        return self.y0 + self.dx * np.arange(self.ny + 1)


def spacing(beam):
    return float(np.clip(beam / 44, .5, 1.25))


def rim(edge, x0, x1, dx):
    """Samples of the two edges including the exact corners, outside the clear loading rectangle."""
    along = np.r_[np.arange(x0, x1, dx), x1]
    return np.array([along, [float(edge(v)) for v in along]])


def grid(edge, side, x0: float, x1: float, bow: float, beam: float, deck: float, things, dx: float | None = None) -> Grid:
    """``edge(x)`` = half her deck's breadth, ``side(x)`` = half her breadth at the water; her low deck from ``x0`` (open) to ``x1`` (her house);
    ``things`` = (x0, x1, y0, y1) boxes that stand on it."""
    dx = dx or spacing(beam)
    m = 3
    nx, half = int(math.ceil((bow - x0) / dx)) + 2 * m, int(math.ceil(beam / 2 / dx)) + m
    g = Grid(x0 - m * dx, -half * dx, dx, nx, 2 * half, None, None, None, None, deck, rim(edge, x0, x1, dx))
    x, y = g.x, np.abs(g.y)[:, None]
    on = np.clip(x, x0, bow - 1e-3)
    e, s = (np.array([float(f(v)) for v in on]) for f in (edge, side))
    past = np.minimum(x - x0, bow - x)
    # (a corner that narrows: the way to the nearest point of the edge, not straight across)
    P = np.r_[np.c_[on, e], np.c_[np.full(99, x0), np.linspace(0, e[np.argmin(np.abs(x - x0))], 99)]]
    X, Y = np.meshgrid(x, y[:, 0])
    near = np.sqrt(((X[..., None] - P[:, 0]) ** 2 + (Y[..., None] - P[:, 1]) ** 2).min(-1))
    within = (Y < e[None]) & (past[None] > 0)
    g.inside = np.where(within, near, -near)
    g.keel = np.minimum(s[None] - Y, past[None])
    g.main = np.broadcast_to(x[None] < x1, g.inside.shape).copy()
    g.solid = np.zeros(g.inside.shape, bool)
    g.slow = np.ones(g.inside.shape)
    return stood(g, things)


def stood(g: Grid, solid=(), slow=(), share: float = .55) -> Grid:
    """The same deck with more on it: ``solid`` = (x0, x1, y0, y1) boxes water runs round, ``slow`` = where it runs between things (timber blocks)."""
    g = replace(g, solid=g.solid.copy(), slow=g.slow.copy())
    X, Y = np.meshgrid(g.x, g.y)
    for boxes, is_solid in ((solid, True), (slow, False)):
        for a, b, c, d in boxes:
            q = (X >= a) & (X <= b) & (Y >= c) & (Y <= d)
            if is_solid:
                g.solid |= q
            else:
                g.slow[q] = share
    return g


def over(g: Grid, S) -> np.ndarray:
    """(n, 3): the sea over her deck = a x + b y + c at each picture (below 0: her deck is out of it)."""
    S = np.asarray(S, float)
    return -np.c_[S[:, 2, 0], S[:, 2, 1], S[:, 2, 2] * g.deck + S[:, 2, 3]]


def _first(ok) -> np.ndarray:
    """The first True of each column, len = none."""
    return np.where(ok.any(0), ok.argmax(0), len(ok))


def arrival(g: Grid, L, a: int, b: int, fps: float) -> np.ndarray:
    """When the front reaches each place of her deck (pictures from 1), between the pictures ``a`` and ``b`` (indices); ``NEVER`` = not at all."""
    x, y = g.x, g.y
    free = (g.inside > 0) & g.main & ~g.solid
    n = b - a
    # how far a front would have run by each picture at a place: a table for places along her, one for each row across would only matter when she heels
    H = np.maximum(L[a:b, 0, None, None] * x + L[a:b, 1, None, None] * y[:, None] + L[a:b, 2, None, None], 0.0)
    way = np.cumsum(QUICK * g.slow * np.sqrt(G * H), 0) / fps                       # (pictures, ny + 1, nx + 1)
    T = np.full(free.shape, np.inf)
    done = ~free
    rim = free & (g.inside <= g.dx * 1.02)
    begin = _first((H > LEAST).reshape(n, -1)).reshape(free.shape)
    heap = []

    def go(j, i, t0, d):
        """The picture at which a front that was ``d`` m away at ``t0`` is here."""
        if t0 >= n - 1:
            return np.inf
        w = way[:, j, i]
        k = int(t0)
        start = w[k] + (t0 - k) * (w[min(k + 1, n - 1)] - w[k])
        m = int(np.searchsorted(w, start + d))
        if m >= n:
            return np.inf
        lo = w[m - 1] if m else 0.0
        return max(m - 1 + (start + d - lo) / max(w[m] - lo, 1e-9), t0)
    for j, i in zip(*np.nonzero(rim)):
        if begin[j, i] < n:
            T[j, i] = go(j, i, float(begin[j, i]), float(g.inside[j, i]))
            if np.isfinite(T[j, i]):
                heap.append((T[j, i], int(j), int(i)))
    heapq.heapify(heap)
    ny, nx = free.shape
    while heap:
        t, j, i = heapq.heappop(heap)
        if done[j, i] or t > T[j, i]:
            continue
        done[j, i] = True
        for q, p in ((j, i - 1), (j, i + 1), (j - 1, i), (j + 1, i)):
            if not (0 <= q < ny and 0 <= p < nx) or done[q, p]:
                continue
            tx = min(T[q, p - 1] if p else np.inf, T[q, p + 1] if p + 1 < nx else np.inf)
            ty = min(T[q - 1, p] if q else np.inf, T[q + 1, p] if q + 1 < ny else np.inf)
            lo, hi = min(tx, ty), max(tx, ty)
            one = go(q, p, lo, g.dx)
            if np.isfinite(hi) and hi < one:                               # two fronts help: the usual upwind step, with this place's speed now
                step = max(one - lo, 1e-6)
                r = 2 * step * step - (hi - lo) ** 2
                if r > 0:
                    one = min(one, .5 * (lo + hi + math.sqrt(r)))
            if one < T[q, p]:
                T[q, p] = one
                heapq.heappush(heap, (one, q, p))
    T = T + UNEVEN * fps * _tongues(g) * np.clip(g.inside / 6.0, 0, 1)             # (no front runs as straight as a ruler)
    return np.where(np.isfinite(T), np.maximum(T, 0) + a + 1, NEVER)


def _tongues(g: Grid) -> np.ndarray:
    """−1 … 1, smooth, the same for the same deck: a few waves of 6 to 30 m across each other."""
    X, Y = np.meshgrid(g.x, g.y)
    rng, out = np.random.default_rng(890), np.zeros(X.shape)
    for long in (31.0, 19.0, 13.0, 9.0, 6.5):
        for _ in range(2):
            a, p = rng.uniform(0, math.pi), rng.uniform(0, 2 * math.pi)
            out += np.sin(2 * math.pi / long * (X * math.cos(a) + Y * math.sin(a)) + p)
    return np.clip(out / 4.5, -1, 1)


def _filled(v, known) -> np.ndarray:
    """``v`` carried on into the places that are not ``known`` (mean of the neighbours that are), so that reading between points holds at a tower or an edge."""
    v, known = v.copy(), known.copy()
    for _ in range(200):
        if known.all():
            break
        K, V = np.pad(known, 1), np.pad(np.where(known, v, 0.0), 1)
        n = K[:-2, 1:-1].astype(int) + K[2:, 1:-1] + K[1:-1, :-2] + K[1:-1, 2:]
        s = V[:-2, 1:-1] + V[2:, 1:-1] + V[1:-1, :-2] + V[1:-1, 2:]
        new = ~known & (n > 0)
        if not new.any():
            break
        v[new] = s[new] / n[new]
        known |= new
    return v


@dataclass
class Flood:
    """One time that the sea comes over her deck: the pictures ``begin`` … ``end`` with water on it."""
    begin: int
    end: int
    rise: int                    # from here on she comes up
    came: np.ndarray             # (ny + 1, nx + 1) the picture the front is there
    gone: np.ndarray             # (…) the picture the last water leaves


def share(g: Grid) -> np.ndarray:
    """How high the water that runs off stands at a place, 1 = as in her middle."""
    most = max(float(g.inside[g.main].max()), 1.0)
    return RIM + (1 - RIM) * np.clip(g.inside / most, 0, 1) ** .8


def floods(g: Grid, S, high, fps: float, on_it=None) -> list:
    """``on_it(i)`` = the deck with what stands on it at the picture ``i`` (an index), when that changes.
    ``high`` = (n,) the water that still stands in her deck's middle as she comes up (``ship_moves.water``)."""
    L = over(g, S)
    n = len(L)
    on = (g.inside > 0) & g.main
    X, Y = g.rim
    top = (L[:, :1] * X + np.abs(L[:, 1:2]) * Y + L[:, 2:]).max(1)
    wet = top > LEAST
    out, s = [], share(g)
    A = np.flatnonzero(np.diff(np.r_[0, wet.astype(int), 0]))
    mid = L[:, 2] + L[:, 0] * float(g.x[on.any(0)].mean())
    for a, b in zip(A[::2], A[1::2]):
        h = on_it(int(a)) if on_it is not None else g
        came = arrival(h, L, int(a), int(b), fps)
        rise = int(a + np.argmax(mid[a:b]))
        while rise < b - 1 and mid[rise + 1] >= mid[rise] - 1e-4:
            rise += 1
        end = int(b)
        while end < n and high[end] > GONE and not wet[end]:
            end += 1
        # the last picture with the sea over a place, then as long as what is left stands there
        H = L[a:b, 0, None, None] * g.x + L[a:b, 1, None, None] * g.y[:, None] + L[a:b, 2, None, None]
        last = b - 1 - _first((H[::-1] > 0).reshape(b - a, -1)).reshape(came.shape)
        F = np.minimum.accumulate(np.r_[high[b - 1:end], 0.0]) if end > b - 1 else np.zeros(1)
        dry = np.searchsorted(-F, -GONE / s) + b - 1      # (F falls)
        gone = np.where(b >= n, NEVER, np.maximum(dry, last) + 1.0)
        # Interpolate across towers and beyond the outline only. A free plate that
        # the water never reached is a known dry point, even on the last frame.
        known = on & ~h.solid
        came[came > b] = NEVER
        gone[came >= NEVER] = NEVER
        came, gone = _filled(came, known), _filled(gone, known)
        last_frame = end if end == n or wet[end] else end + 1
        out.append(Flood(int(a) + 1, last_frame, rise + 1, came, gone))
    return out


def depth(g: Grid, fl: Flood | None, S_i, picture: float, high: float, fps: float, wave=0.0) -> np.ndarray:
    """(ny + 1, nx + 1) how high the drawn sea stands over her deck (m); below 0 it is under her plates. ``wave`` = how far the sea is off its still level
    there. ``blender/ship_flood.py`` holds the same formula as nodes: change both."""
    L = over(g, np.asarray(S_i)[None])[0]
    H = L[0] * g.x + L[1] * g.y[:, None] + L[2]
    dry = np.minimum(H + wave, -DRY)
    if fl is None or not fl.begin <= picture <= fl.end:
        return dry
    age = (picture - fl.came) / fps
    full = 1 - np.exp(-np.maximum(age, 0) / FILL)
    if picture < fl.rise:
        d = np.where(H > 0, H * full + THIN * np.clip(age / .3, 0, 1) * np.clip(H / .05, 0, 1), H)
    else:
        d = H * full + high * share(g)
    d = d + wave * full * np.clip(H / CALM, 0, 1)
    before = np.minimum(H + wave, np.maximum(age * LEAN, -DRY))
    return np.where(g.main, np.where(age > 0, d, before), dry)


def on_deck(g: Grid, fl: Flood, S, high, fps: float) -> np.ndarray:
    """(n,) m³ of water on her deck at every picture."""
    out, on = np.zeros(len(S)), (g.inside > 0) & g.main & ~g.solid
    for i in range(fl.begin - 1, min(fl.end, len(S))):
        out[i] = (np.maximum(depth(g, fl, S[i], i + 1, high[i], fps), 0) * on).sum() * g.dx ** 2
    return out


# ------------------------------------------------------------------------------------------------- round her

@dataclass
class Swell:
    """The sea round her: rows of points (ny + 1, nx + 1) at the pictures ``first`` + k ``every``; ``eta`` m, ``foam`` 0 … 1, ``u`` / ``v`` m/s."""
    x0: float
    y0: float
    dx: float
    nx: int
    ny: int
    first: int
    every: int
    eta: np.ndarray
    foam: np.ndarray
    u: np.ndarray
    v: np.ndarray
    busy: tuple = field(default=(1, 1))

    def at(self, what: str, picture: float) -> np.ndarray:
        a = getattr(self, what)
        q = float(np.clip((picture - self.first) / self.every, 0, len(a) - 1))
        k = min(int(q), len(a) - 2) if len(a) > 1 else 0
        return a[k] * (1 - (q - k)) + a[min(k + 1, len(a) - 1)] * (q - k)


FAR = 55.0                       # m of sea round her that moves
PUSH = .55                       # the share of the water she moves that shows as swell (the rest goes under her)
LONG = 10.5                      # m/s: the long waves' speed (that of water about 11 m deep)
MOST = .8                        # m the sea is pushed up or down at the most
LIVES = 7.0                     # s a patch of foam lives


def swell(g: Grid, side, S, corners, water, fps: float, stern: float, bow: float, beam: float) -> Swell | None:
    """``side(x)`` = half her breadth at the water, ``corners`` = (x, y) of her towers' corners, ``water`` = (n,) m³ on her deck."""
    S = np.asarray(S, float)
    n = len(S)
    down = np.gradient(-S[:, 2, 3], axis=0) * fps if n > 1 else np.zeros(1)                       # m/s she sinks
    move = np.abs(down) > .02
    if not move.any():
        return None
    move = np.convolve(move, np.ones(int(12 * fps)), "full")[:n] > .5
    a, b = int(np.argmax(move)), n - int(np.argmax(move[::-1]))
    c = float(np.clip(beam / 14, 1.0, 3.25))
    x0, y0 = stern - FAR, -beam / 2 - FAR
    nx, ny = int(math.ceil((bow - stern + 2 * FAR) / c)), int(math.ceil((beam + 2 * FAR) / c))
    y0 = -ny * c / 2
    x, y = x0 + c * np.arange(nx + 1), y0 + c * np.arange(ny + 1)
    X, Y = np.meshgrid(x, y)
    half = np.array([float(side(v)) if stern < v < bow else 0.0 for v in x])
    hull = (np.abs(Y) < half) & (X > stern) & (X < bow)
    # what she pushes away goes out at her side, strip by strip; her ends take what is nearest to them
    out = np.zeros(hull.shape)
    ring = ~hull & (np.pad(hull, 1)[:-2, 1:-1] | np.pad(hull, 1)[2:, 1:-1] | np.pad(hull, 1)[1:-1, :-2] | np.pad(hull, 1)[1:-1, 2:])
    R = np.argwhere(ring)
    for j, i in np.argwhere(hull):
        out[tuple(R[np.argmin(((R - (j, i)) ** 2).sum(1))])] += 1.0
    out *= c * c
    low = ring & (X < g.x[g.main.any(0)].max() + c)
    rim = low / max(low.sum(), 1)
    fade = np.minimum.reduce([X - x0, x0 + nx * c - X, Y - y0, y0 + ny * c - Y])
    fade = np.clip(fade / 16.0, 0, 1)
    calm = np.exp(-(1 - fade) * .22)
    eta, U, V, foam = np.zeros(hull.shape), np.zeros((ny + 1, nx)), np.zeros((ny, nx + 1)), np.zeros(hull.shape)
    shut_x, shut_y = hull[:, 1:] | hull[:, :-1], hull[1:] | hull[:-1]
    sub = max(int(math.ceil(LONG * 1.5 / c / fps)), 1)
    dt = 1.0 / fps / sub
    pour = np.gradient(water) * fps
    pour = np.convolve(np.pad(pour, 4, "edge"), np.ones(9) / 9, "valid")
    every = max(int(round(fps / 2)), 1)
    keep: dict = {k: [] for k in ("eta", "foam", "u", "v")}
    # inside her outline: from one side to the other
    lean = over(g, S)
    near = np.exp(-(np.maximum(np.maximum(np.abs(Y) - half.max(), 0), np.maximum(stern - X, X - bow)).clip(0)) / 12.0)
    J = np.arange(ny + 1)
    lo = np.where(hull.any(0), np.argmax(hull, 0) - 1, 0)
    hi = np.where(hull.any(0), ny + 1 - np.argmax(hull[::-1], 0), 0)
    s = np.clip((J[:, None] - lo) / np.maximum(hi - lo, 1), 0, 1)
    whirl = [np.zeros(hull.shape), np.zeros(hull.shape)]
    drop = np.zeros(hull.shape)
    for q, (cx, cy) in enumerate(corners):
        r2 = (X - cx) ** 2 + (Y - cy) ** 2
        w = np.exp(-r2 / 32.0) * (1 if q % 2 else -1)
        whirl[0] -= w * (Y - cy) / 4.0
        whirl[1] += w * (X - cx) / 4.0
        drop += np.exp(-r2 / 9.0)
    deckside = np.where(hull, np.sign(Y) * np.clip(np.abs(Y) / max(beam / 2, 1), 0, 1), 0.0)
    col = np.arange(nx + 1)
    for f in range(a, b):
        v0, p = float(down[f]), float(pour[f])
        src = PUSH * (out * v0 - rim * p)
        for _ in range(sub):
            U -= dt * LONG * LONG * np.diff(eta, axis=1) / c
            V -= dt * LONG * LONG * np.diff(eta, axis=0) / c
            U[shut_x], V[shut_y] = 0.0, 0.0
            div = np.zeros_like(eta)
            div[:, :-1] += U
            div[:, 1:] -= U
            div[:-1] += V
            div[1:] -= V
            eta += dt * (-div / c + src / (c * c))
            eta *= calm ** (dt * 25) * (1 - .06 * dt)
            U *= 1 - .06 * dt
            V *= 1 - .06 * dt
        # the water's own way at the surface, and the foam on it
        su, sv = np.zeros_like(eta), np.zeros_like(eta)
        su[:, 1:-1], sv[1:-1] = (U[:, 1:] + U[:, :-1]) / 2 / 4.0, (V[1:] + V[:-1]) / 2 / 4.0
        busy = min(abs(v0) + abs(p) / 900.0, 1.6)
        flow = float(np.clip(p / max(float(low.sum()) * c, 1.0) / 2.0, -1.4, 1.4))                # over her edge: in (above 0) or off
        sv -= flow * deckside
        su += .7 * busy * whirl[0]
        sv += .7 * busy * whirl[1]
        su, sv = np.clip(su, -1.5, 1.5), np.clip(sv, -1.5, 1.5)
        px, py = np.clip(X - su / fps - x0, 0, nx * c - 1e-6) / c, np.clip(Y - sv / fps - y0, 0, ny * c - 1e-6) / c
        i0, j0 = px.astype(int), py.astype(int)
        fx, fy = px - i0, py - j0
        foam = ((foam[j0, i0] * (1 - fx) + foam[j0, i0 + 1] * fx) * (1 - fy) + (foam[j0 + 1, i0] * (1 - fx) + foam[j0 + 1, i0 + 1] * fx) * fy) * (1 - 1 / (LIVES * fps))
        shallow = math.exp(-max(float(lean[f, 2]), 0.0) / 1.8)               # (over an edge deep under water nothing breaks)
        made = ring * (.03 * abs(v0) * shallow + .30 * shallow * min(abs(p) / max(float(low.sum()) * c, 1.0) / 2.5, 1.0) * low) + .22 * (.3 + .7 * shallow) * np.minimum(drop, 1) * min(busy, 1.0) * (water[f] > 1)
        foam = np.minimum(foam + made / fps * (1 - foam), 1.0)
        if (f - a) % every == 0:
            e = MOST * np.tanh(eta / MOST) * fade
            over_ = lean[f, 0] * X + lean[f, 1] * Y + lean[f, 2]           # beside her deck the sea stands no lower than what runs over it, no higher than her edge
            e = np.maximum(e, -(.1 + .3 * np.abs(over_) + MOST * (1 - near)))
            e = np.minimum(e, np.where(over_ < 0, .5 * np.abs(over_), .05 + .6 * over_) + MOST * (1 - near))
            e = np.where(hull, e[np.maximum(lo, 0), col] * (1 - s) + e[np.minimum(hi, ny), col] * s, e)
            keep["eta"].append(e)
            keep["foam"].append(foam * fade)
            keep["u"].append(su * fade)
            keep["v"].append(sv * fade)
    if keep["eta"]:
        for k in keep:                                                     # (it ends as it began: a flat sea)
            keep[k].append(keep[k][-1] * 0)
    return Swell(x0, y0, c, nx, ny, a + 1, every, *(np.array(keep[k], np.float32) for k in ("eta", "foam", "u", "v")), (a + 1, b))
