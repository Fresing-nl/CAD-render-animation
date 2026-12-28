"""The sling that ties a crane's hook block to the towing eye of its front bumper while it drives (task 0847f, owner 28 Dec 2026) – NumPy, no
Blender; ``blender/hook_tie.py`` draws it.

``solve`` gives how low the hook hangs while tied (``tied``: the sling just taut), how much lower it goes to take the sling off (``slack``)
and the sling at every moment as a line of points: first while the hook comes down (``LOWER`` shapes), then while the sling is
taken off over the hook's tip and hung back on the towing jaw (``OFF`` shapes). A rope of one length all the way, laid by its weight; it lies on
the hook's own steel (``lifting_hook.Seat``), on the ground and against the bumper. A double hook has one sling per horn.

**The frame**: the crane's model frame in metres – x ahead, y to the left, z up from the ground.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .lifting_hook import _hull

LOWER, OFF, RIDE = 10, 40, 18       # shapes while the hook comes down, while the sling is taken off, the horn's part of these
MAIN, LOOP, RING = 16, 28, 10       # pieces of line from the eye to the loop, round the loop, round the eye's pin
PIN = 0.020                         # m: the towing pin's radius (``lifting_model/mobile_carrier.front_bumper``)
JAW = (0.035, 0.045, 0.062)         # m: the jaw's front ahead of the pin, its top above it, half its width
JAW_UP, JAW_OUT = 0.135, 0.025      # m: the pin above the bumper's lower edge, and ahead of its face
LOW = 0.10                          # m: the hook's steel never comes nearer the ground than this
TAUT = 0.004                        # share of its length the sling between eye and loop is longer than the straight line, tied


@dataclass
class Tie:
    tied: float                     # m the hook hangs under its highest place while tied
    slack: float                    # … and while the sling is taken off
    r: float                        # the sling's radius
    lines: list                     # per sling: (shapes, points, 3)
    pieces: list                    # the lines between them, the same for every sling: (i, j)
    length: float                   # m, one sling


def _nodes() -> tuple:
    """(pieces, index of the eye's knot, of the loop's knot, the loop's nodes in order, the ring's nodes)."""
    main = list(range(MAIN + 1))
    loop = [MAIN, *range(MAIN + 1, MAIN + LOOP), MAIN]
    ring = [0, *range(MAIN + LOOP, MAIN + LOOP + RING), 0]
    ij = [(q[k], q[k + 1]) for q in (main, loop, ring) for k in range(len(q) - 1)]
    return ij, 0, MAIN, loop, ring


def _along(P, n: int) -> np.ndarray:
    """``n`` + 1 points evenly along the line P."""
    d = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0.0, d[-1], n + 1)
    return np.stack([np.interp(s, d, P[:, k]) for k in range(P.shape[1])], axis=1)


def _long(P) -> float:
    return float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())


def _band(S, r: float, pull, far: float) -> np.ndarray:
    """A loop laid taut over the bar whose outline is ``S`` (across, up; its top at 0), its knot ``far`` m along ``pull`` (across, up): the
    line from the knot round the bar back to it."""
    a = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    around = (S[:, None, :] + r * np.stack([np.cos(a), np.sin(a)], 1)[None]).reshape(-1, 2)
    K = np.asarray(pull, float) * far
    H = _hull(np.vstack([around, K]))
    k = int(np.argmin(np.linalg.norm(H - K, axis=1)))
    return np.vstack([np.roll(H, -k, axis=0), H[k]])


class _Steel:
    """The outlines of the hook's bar along its bow."""

    def __init__(self, seat):
        A, _R, _S, P = seat._bow
        self.A = A
        polys = []
        for i in range(len(A)):                                         # every outline, in (across, out of the bow's middle), 40 corners
            H = _hull(np.stack([P[i, :, 1], np.hypot(P[i, :, 0], P[i, :, 2])], 1))
            H = np.vstack([H, H[:1]])
            d = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))]
            t = np.linspace(0.0, d[-1], 41)
            polys.append(np.stack([np.interp(t, d, H[:, 0]), np.interp(t, d, H[:, 1])], 1))
        self.H = np.array(polys)[:, :-1]


@dataclass
class Field:
    """How far every place round the hook is from its steel (m, negative inside), on a grid from ``low`` (the hook's frame) every ``cell`` m:
    what the sling is kept out of. ``blender/hook_tie.field`` measures it."""
    low: np.ndarray
    cell: float
    d: np.ndarray                   # (nx, ny, nz)

    def push(self, X, at, r: float) -> None:
        """``X`` (n, 3) in place, no nearer to the steel than ``r``; ``at`` = where the hook point is."""
        q = (X - at - self.low) / self.cell
        m = np.flatnonzero(((q > 0.0) & (q < np.array(self.d.shape) - 1.001)).all(axis=1))
        if not len(m):
            return
        q = q[m]
        i = q.astype(int)
        f = q - i
        c = np.empty((len(m), 2, 2, 2))
        for a in (0, 1):
            for b in (0, 1):
                for e in (0, 1):
                    c[:, a, b, e] = self.d[i[:, 0] + a, i[:, 1] + b, i[:, 2] + e]
        x, y, z = f[:, 0], f[:, 1], f[:, 2]
        cx = c[:, 0] * (1 - x)[:, None, None] + c[:, 1] * x[:, None, None]
        cy = cx[:, 0] * (1 - y)[:, None] + cx[:, 1] * y[:, None]
        d = cy[:, 0] * (1 - z) + cy[:, 1] * z
        hit = d < r
        if not hit.any():
            return
        dx = c[:, 1] - c[:, 0]
        dx = dx[:, 0] * (1 - y)[:, None] + dx[:, 1] * y[:, None]
        dy = cx[:, 1] - cx[:, 0]
        g = np.stack([dx[:, 0] * (1 - z) + dx[:, 1] * z, dy[:, 0] * (1 - z) + dy[:, 1] * z, cy[:, 1] - cy[:, 0]], 1)
        g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
        X[m[hit]] += g[hit] * np.minimum(r - d[hit], 2.0 * self.cell)[:, None]


def _colours(ij) -> list:
    """The pieces in groups in which no point comes twice."""
    sets: list = []
    for k, p in enumerate(ij):
        for q in sets:
            if not q[1] & set(p):
                q[0].append(k)
                q[1].update(p)
                break
        else:
            sets.append(([k], set(p)))
    return [np.array(q[0]) for q in sets]


class _Rope:
    """The sling as points that keep their distances; it falls and stays out of what is there."""

    def __init__(self, X, ij, L, hang: dict, steel, r, front):
        self.X, self.V, self.L, self.steel, self.r, self.front = X, np.zeros_like(X), L, steel, r, front
        self.hang = hang
        E = np.array(ij[:MAIN + LOOP])                                  # (the ring round the pin does not move)
        self.sets = [(E[q, 0], E[q, 1], q) for q in _colours(ij[:MAIN + LOOP])]

    def step(self, at, hold: dict | None = None, times: int = 10, turns: int = 10) -> None:
        """A tenth of a second later; ``hold`` = {node: where it is brought to}."""
        X, V, hold = self.X, self.V, {**self.hang, **(hold or {})}
        fixed, goal = np.array(list(hold)), np.array(list(hold.values()))
        w = np.ones(len(X))
        w[fixed] = 0.0
        plan = []
        for a, b, q in self.sets:
            ww = w[a] + w[b]
            plan.append((a, b, self.L[q], np.where(ww > 0, w[a] / np.maximum(ww, 1), 0)[:, None], np.where(ww > 0, w[b] / np.maximum(ww, 1), 0)[:, None]))
        dt, begin, free = 0.010, X[fixed].copy(), MAIN + LOOP
        for s in range(times):
            old = X.copy()
            X += V * (dt * 0.96)
            X[:, 2] -= 9.81 * dt * dt
            X[fixed] = here = begin + (goal - begin) * (s + 1) / times
            for k in range(turns):
                for a, b, L, wa, wb in plan:
                    d = X[b] - X[a]
                    g = np.sqrt((d * d).sum(1)) + 1e-12
                    d *= ((g - L) / g)[:, None]
                    X[a] += wa * d
                    X[b] -= wb * d
                if k % 2:
                    self.steel.push(X, at, self.r)
                    X[fixed] = here
            np.maximum(X[:, 2], self.r, out=X[:, 2])
            np.maximum(X[1:free, 0], self.front + self.r, out=X[1:free, 0])
            V[:] = (X - old) * (0.90 / dt)


def tip_of(hook, V) -> tuple:
    """Of the hook's steel ``V`` (its own frame, m): (which way the bowl is open along its seat's ``ax``, how far out and how high that tip is, how
    far the hook reaches that way and the other)."""
    seat = hook.horns[1] if hook.kind == "double" and hook.horns else hook.seat
    x = V @ seat.ax
    c = float(seat.centre @ seat.ax)
    sides = {}
    for way in (1, -1):
        T = V[way * (x - c) > 0.7 * seat.R]
        if len(T):
            high = float(T[:, 2].max())
            sides[way] = (way, float((way * (T @ seat.ax))[T[:, 2] > high - 0.03].max()), high, float((way * x).max()), float((-way * x).max()))
    if hook.kind == "double" and hook.horns:
        return sides[1]
    return min(sides.values(), key=lambda q: q[2])


def _ride(seat, steel, at, way: float, out: float, high: float, r: float, pin, long: float) -> list:
    """How the loop comes off a horn: ``RIDE`` places of the whole loop (its knot first and last) along the bar and up over the tip."""
    end = way * min(1.30, abs(steel.A[-1 if way > 0 else 0]) - 0.03)
    w, rows, up = seat.across, [], RIDE // 3
    for k in range(1, RIDE + 1):
        f = min(k / (RIDE - up), 1.0)
        a = end * f
        H = steel.H[int(np.argmin(np.abs(steel.A - a)))]
        d0 = float(H[:, 1].min())
        S = np.stack([H[:, 0], d0 - H[:, 1]], 1)                         # (across, towards the bow's middle; the bar's inside at 0)
        n = seat.up * math.cos(a) - seat.ax * math.sin(a)
        o = at + seat.centre - n * d0
        if k > RIDE - up:                                                # past the bow: up the horn's tip and over it
            g = (k - RIDE + up) / up
            mid = 0.5 * float(H[:, 1].max() - d0)
            goal = at + seat.ax * way * (out - 0.6 * mid) + seat.up * (high + 3.0 * r)
            o = o + (goal - (o - n * mid)) * g
        t = seat.ax * math.cos(a) + seat.up * math.sin(a)
        u = np.array([(pin - o) @ w, (pin - o) @ n])
        flat = float(np.linalg.norm(u))
        u /= flat
        lean = float(np.clip((pin - o) @ t / flat, -1.5, 1.5))           # it hangs towards the towing eye, along the bar

        def loop(far):
            B = _band(S, r, u, far)
            return o + B[:, :1] * w + B[:, 1:] * n + np.maximum(B @ u, 0.0)[:, None] * lean * t
        lo, hi = 0.0, 2.0
        for _k in range(30):                                             # so far from the bar that the loop keeps its length
            far = 0.5 * (lo + hi)
            lo, hi = (far, hi) if _long(loop(far)) < long else (lo, far)
        rows.append(_along(loop(far), LOOP))
    return rows


def solve(pin, front: float, hook_z: float, hook_x: float, hook, field: Field, tip: tuple, below: float, most: float = 1e9) -> Tie:
    """``pin`` = the middle of the towing eye's pin, ``front`` = the bumper's front (x); ``hook_x``, ``hook_z`` = the hook point at its highest;
    ``hook`` = ``lifting_hook.Hook``, ``field`` = its steel; ``tip`` = ``tip_of``;
    ``below`` = the hook's steel under the hook point; ``most`` = how far down the hoist can go.
    ValueError in words when it cannot be tied."""
    pin = np.asarray(pin, float)
    seat = hook.seat if hook.kind != "double" or not hook.horns else hook.horns[1]
    way, out, high, wide, back = tip
    r = float(np.clip(0.11 * seat.width, 0.010, 0.014))
    ij, _e, K, loop, ring = _nodes()
    S = seat.section
    side = abs(float(seat.across @ np.array([1.0, 0.0, 0.0]))) > 0.5      # a horn: the sling pulls across its bar
    low = seat.on(0.0)                                                   # (from the hook point)
    far = 1.4 * (seat.depth + 0.5 * seat.width) + 0.06                   # from the bar to the loop's knot

    # taking it off: the loop's far end goes up over the tip, out and down before the hook, its knot stays behind it
    steel, s_hat = _Steel(seat), seat.ax * way
    z_off = max(pin[2] - 0.02 - high / 2.0, LOW + below)
    z_off = min(z_off, hook_z)
    at_off = np.array([hook_x, 0.0, z_off])
    over = at_off + np.array([0.0, 0.0, high + 2.5 * r])
    beyond = [over + s_hat * (out * 0.55), over + s_hat * (out + 2.0 * r)]
    g = 3.0 * r
    round_ = [*beyond, at_off + s_hat * (wide + g) + [0.0, 0.0, 0.5 * high], at_off + s_hat * (wide + g) + [0.0, 0.0, -0.4 * below],
              at_off + s_hat * 0.5 * wide + [0.0, 0.0, -below - g]]      # over the tip, down before the hook, under it
    behind = at_off - s_hat * (back + g)                                 # its knot waits behind the hook, on the line to the towing eye
    f = float(np.clip((behind[0] - pin[0]) / (beyond[1][0] - pin[0]), 0.0, 1.0))
    behind[2] = max(pin[2] + f * (beyond[1][2] - pin[2]), z_off - 0.3 * below)
    half = max(float(np.linalg.norm(q - behind)) for q in round_) * 1.02 + 0.3 * seat.width
    need = float(np.linalg.norm(behind - pin)) * 1.02 + half

    def tied_way(z):
        """(the whole line, taut, with the hook point at height z)."""
        at = np.array([hook_x, 0.0, z])
        o = at + low
        u = pin - o
        u /= np.linalg.norm(u)
        w = seat.across
        if side:
            p2, turn = np.array([u @ w, u[2]]), None
        else:                                                            # it lies where the bow stands square to the pull
            th = seat.keep(seat.square(u))
            n, _t, w = seat.frame(th)
            o, turn = at + seat.on(th), n
            u = pin - o
            u /= np.linalg.norm(u)
            p2 = np.array([0.0, u @ n])
        p2 = p2 / np.linalg.norm(p2)
        if side:
            B = _band(S, r, p2, far)
        else:
            Q, lo, hi = seat.under(seat.angle(o - at)), 0.0, 2.0
            for _k in range(30):
                f = 0.5 * (lo + hi)
                lo, hi = (f, hi) if _long(_band(Q, r, p2, f)) < 2.0 * half else (lo, f)
            B = _band(Q, r, p2, f)
        up = seat.up if side else turn
        L3 = o + B[:, :1] * w + B[:, 1:] * up
        knot = L3[0]
        eye = pin + (knot - pin) / np.linalg.norm(knot - pin) * (2.2 * PIN + 2.0 * r)
        return eye, knot, L3
    ride: list = []
    if side:
        B0 = _long(tied_way(z_off)[2])
        ride = _ride(seat, steel, at_off, way, out, high, r, pin, B0)
        need = max(float(np.linalg.norm(q[0] - pin)) for q in ride) * 1.003 + B0 / 2.0

    def total(z):                                                        # its length from there; the hook hangs so high that it is taut
        eye, knot, B = tied_way(z)
        return np.linalg.norm(eye - pin) + np.linalg.norm(knot - eye) + _long(B) / 2.0
    need = max(need, total(z_off) * 1.003)
    if total(hook_z) < need < 1.03 * total(hook_z):                      # (hangs as low as that already: a hand's give in the ride)
        need = total(hook_z)
    lo, hi = z_off, hook_z
    if total(hi) > need:
        for _k in range(40):
            z = 0.5 * (lo + hi)
            lo, hi = (z, hi) if total(z) < need else (lo, z)
    z = hi
    n = MAIN + LOOP + RING
    mid = loop[LOOP // 2]
    rr = PIN + r
    eye, knot, B = tied_way(z)
    main = need - np.linalg.norm(eye - pin) - _long(B) / 2.0
    X = np.zeros((n, 3))
    X[:MAIN + 1] = np.linspace(eye, knot, MAIN + 1)
    X[loop] = _along(B, LOOP)
    d = (eye - pin) / np.linalg.norm(eye - pin)
    q = np.cross([0.0, 1.0, 0.0], d)
    a0 = math.acos(min(rr / np.linalg.norm(eye - pin), 1.0))
    X[ring[1:-1]] = [pin + rr * (d * math.cos(a) + q * math.sin(a)) for a in np.linspace(a0, 2.0 * math.pi - a0, RING)]
    L = np.linalg.norm(X[[p[0] for p in ij]] - X[[p[1] for p in ij]], axis=1)
    L[:MAIN] = main / MAIN
    L[MAIN:MAIN + LOOP] = _long(B) / LOOP
    rope = _Rope(X, ij, L, {k: X[k].copy() for k in [0, *ring[1:-1]]}, field, r, front)
    if total(z) < need / (1.0 + TAUT):                                   # its highest place, and still a little loose: it sags
        for _q in range(8):
            rope.step(np.array([hook_x, 0.0, z]))
    tied, slack = hook_z - z, hook_z - z_off
    if slack > most:
        raise ValueError("its rope does not reach down to the bumper")
    shapes = [rope.X.copy()]
    for k in range(1, LOWER + 1):
        at = np.array([hook_x, 0.0, z + (z_off - z) * k / LOWER])
        for _q in range(2):
            rope.step(at)
        shapes.append(rope.X.copy())
    # … off: along these places
    jaw = pin + np.array([0.3 * JAW[0], 0.0 if not side else JAW[2] * way * 0.4, JAW[1] + r])
    for q in ride:
        for _q in range(2):
            rope.step(at_off, dict(zip(loop[:-1], q[:-1], strict=True)))
        shapes.append(rope.X.copy())
    here = rope.X[mid].copy()
    if side:                                                             # past the horn's tip, back in front of the bumper
        path = [here, here + s_hat * 0.04 + [0.0, 0.0, 0.10], over + s_hat * (out + 0.06) + [-0.10, 0.0, -0.3 * high],
                np.array([0.5 * (front + hook_x), way * 0.35 * out, pin[2] + 0.05]), jaw + [0.09, 0.0, 0.03], jaw]
    else:                                                                # over the tip, down before the hook and back under it
        path = [here, *round_, at_off - s_hat * 0.5 * back + [0.0, 0.0, -below - g], at_off - s_hat * (back + g) + [0.0, 0.0, -0.5 * below],
                jaw + [0.12, 0.0, 0.0], jaw + [0.09, 0.0, 0.03], jaw]
    P = _along(np.array(path), 400)
    held = 0.0 if side else _long(np.array(path[:7])) / _long(np.array(path))        # its knot is held until the loop is under the hook
    last, knot = OFF - len(ride), rope.X[K].copy()
    for k in range(1, last + 1):
        s = k / last
        goal = P[round(400 * s)]
        hold = {mid: goal}
        if s < held:
            hold[K] = knot + (behind - knot) * min(1.0, k / 4.0)
        for _q in range(2 if k < last else 12):
            rope.step(at_off, hold)
        shapes.append(rope.X.copy())
    A = np.array(shapes)
    lines = [A]
    if side:
        lines.append(A * np.array([1.0, -1.0, 1.0]))
    return Tie(tied, slack, r, lines, ij, float(L[:MAIN].sum() + L[MAIN:MAIN + LOOP].sum() / 2.0 + np.linalg.norm(eye - pin)))
