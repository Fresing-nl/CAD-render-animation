"""A track's line from a map's points (task 0904a; note ``tasks/0904/RAIL-API.md``). No Blender.

A map draws a track as a chain of points: a few metres off, with corners. ``fit`` finds the line of straights, arcs and
transitions with the fewest bends that stays within ``within`` metres of every point, as corners, radii and transitions –
so it can be edited like a drawn one:

1. the longest straights and arcs that pass the points closely enough, chained with as few as possible;
2. every arc becomes a corner with a radius;
3. corners and radii are moved until the points lie as near as they can (least squares);
4. where a point still lies too far off a bend is added, and bends that are not needed are left out again.

The same points give the same line, on every computer (plain arithmetic only, the result rounded to mm).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import rail_line as L
from . import rail_net as N
from . import rail_types as RT

STEP_LEAST = 0.05           # m: points nearer to each other are one
CHORD = 40.0                # m: on a longer piece without points the line is watched at places between
SQUEEZED = 10.0             # m a point would lie off: what a bend without any room counts
BETWEEN = 0.15              # how much such a place counts against a point of the map
ARC_TURN = math.radians(100.0)   # an arc that turns further becomes two corners or more
R_LEAST = 12.0              # m
STRAIGHT, ARC, KINK, TOUCH = 0.4, 1.0, 1.0, 0.25     # what a piece costs; a kink between two straights; two arcs that touch


@dataclass(frozen=True)
class Fit:
    """``points``, ``radii``, ``transitions``, ``closed``: for ``rail_net.Track``. ``off`` / ``mean``: how far the map's
    points lie from it, the farthest and on average (m); ``ok``: none farther than asked. ``line``: as it lies."""
    points: tuple
    radii: tuple
    transitions: tuple
    closed: bool
    off: float
    mean: float
    ok: bool
    line: L.Line = field(compare=False)


# --------------------------------------------------------------------------------------------------------------------
# one straight, one arc
# --------------------------------------------------------------------------------------------------------------------

class Stopped(Exception):
    """``fit`` was told to stop."""


def _solve(A, b):
    """A x = b by elimination, the same on every computer (symmetric, positive)."""
    A, b = A.copy(), b.copy()
    n = len(b)
    for i in range(n):
        d = A[i, i]
        if abs(d) < 1e-300:
            d = 1e-300
        f = A[i + 1:, i] / d
        j = np.nonzero(f)[0]
        if len(j):
            A[i + 1 + j, i:] -= f[j, None] * A[i, i:]
            b[i + 1 + j] -= f[j] * b[i]
    x = np.zeros(n)
    for i in range(n - 1, -1, -1):
        d = A[i, i]
        x[i] = (b[i] - (A[i, i + 1:] * x[i + 1:]).sum()) / (d if abs(d) > 1e-300 else 1e-300)
    return x


class _Data:
    """The points with the places watched between them."""

    stop = None

    def __init__(self, P, within: float):
        d = np.diff(P, axis=0)
        size = np.sqrt((d * d).sum(1))
        turn = np.zeros(len(P))
        for i in range(1, len(P) - 1):
            turn[i] = abs(L.wrap(L.direction(*d[i]) - L.direction(*d[i - 1])))
        rows, w, more, real = [P[0]], [1.0], [0.0], [0]
        for i in range(len(P) - 1):
            n = math.ceil(size[i] / CHORD)
            if n > 1:
                k = min(turn[i] / (0.5 * (size[i] + size[max(i - 1, 0)])), turn[i + 1] / (0.5 * (size[i] + size[
                    min(i + 1, len(size) - 1)])))
                for j in range(1, n):
                    f = j / n
                    rows.append(P[i] + f * d[i])
                    w.append(BETWEEN)
                    more.append(0.5 * k * size[i] * size[i] * f * (1.0 - f) + 0.25 * within)
            rows.append(P[i + 1])
            w.append(1.0)
            more.append(0.0)
            real.append(len(rows) - 1)
        self.P, self.w, self.more = np.array(rows), np.array(w), np.array(more)
        self.real = np.array(real)
        self.within = within
        self.longest = 1.03 * float(size.sum()) + 4.0 * within

    def straight(self, i, j):
        """(place, direction, farthest point beyond what is allowed) of the best straight through the points i … j."""
        p, w = self.P[i:j + 1], self.w[i:j + 1]
        W = w.sum()
        c = (p * w[:, None]).sum(0) / W
        q = p - c
        xx, xy, yy = ((w * a).sum() for a in (q[:, 0] * q[:, 0], q[:, 0] * q[:, 1], q[:, 1] * q[:, 1]))
        h = 0.5 * L.direction(xx - yy, 2.0 * xy)
        u = L.unit(h)
        v = p[-1] - p[0]
        if u[0] * v[0] + u[1] * v[1] < 0.0:
            u, h = -u, h + math.pi
        o = q[:, 1] * u[0] - q[:, 0] * u[1]
        return c, h, float((np.abs(o) - self.more[i:j + 1]).max())

    def arc(self, i, j):
        """(middle, radius, + 1 left / - 1 right, farthest point beyond what is allowed) of the best arc, or None."""
        p, w = self.P[i:j + 1], self.w[i:j + 1]
        c0 = (p * w[:, None]).sum(0) / w.sum()
        q = p - c0
        size = math.sqrt(float((q * q).sum(1).max()))
        q = q / size
        # a circle x² + y² = a x + b y + c, then three steps of Newton on the true distances
        z = (q * q).sum(1)
        M = np.stack([q[:, 0], q[:, 1], np.ones(len(q))], 1)
        A = (w[:, None, None] * M[:, :, None] * M[:, None, :]).sum(0) + 1e-12 * np.eye(3)
        a, b, c = _solve(A, (w[:, None] * M * z[:, None]).sum(0))
        x, y, r2 = 0.5 * a, 0.5 * b, c + 0.25 * (a * a + b * b)
        if not r2 > 0.0:
            return None
        r = math.sqrt(r2)
        for _ in range(4):
            e = q - np.array([x, y])
            d = np.sqrt((e * e).sum(1))
            if r > 1e4 or float(d.min()) < 1e-6:
                break
            M = np.stack([-e[:, 0] / d, -e[:, 1] / d, -np.ones(len(d))], 1)
            A = (w[:, None, None] * M[:, :, None] * M[:, None, :]).sum(0)
            A = A + 1e-9 * np.diag(np.diag(A)) + 1e-14 * np.eye(3)
            dx, dy, dr = _solve(A, -(w[:, None] * M * (d - r)[:, None]).sum(0))
            if not (math.isfinite(dx) and math.isfinite(dy) and math.isfinite(dr)) or r + dr <= 0.0:
                break
            x, y, r = x + dx, y + dy, r + dr
        e = q - np.array([x, y])
        d = np.sqrt((e * e).sum(1))
        off = float((np.abs(d - r) * size - self.more[i:j + 1]).max())
        a, b = p[-1] - p[0], p[len(p) // 2] - p[0]
        side = -1.0 if a[0] * b[1] - a[1] * b[0] > 0.0 else 1.0
        # all the way round the same way, and not back
        t = (e[:-1, 0] * e[1:, 1] - e[:-1, 1] * e[1:, 0]) * side
        if float(t.min()) < -0.05 * float(np.abs(t).max()) - 1e-9 * r * r:
            off += float(-t.min()) / r * size
        return c0 + size * np.array([x, y]), r * size, side, off


def _pieces(D: _Data, within: float) -> list:
    """[(kind, first point, last point)]: straights "s" and arcs "a" that pass every point within ``within``, as few and
    simple as possible."""
    n = len(D.P)
    far = {"s": np.zeros(n, int), "a": np.zeros(n, int)}

    def fits(kind, i, j):
        if kind == "s":
            return j - i < 2 or D.straight(i, j)[2] <= within
        if j - i < 3:
            return False
        a = D.arc(i, j)
        return a is not None and a[3] <= within and R_LEAST <= a[1] <= 2e4

    for kind in "sa":
        least = 1 if kind == "s" else 3
        e = 0
        for i in range(n - 1):
            lo = max(e, i + least)                         # (what fits from one point nearly always fits from the next)
            if lo > n - 1:
                far[kind][i] = i if kind == "a" else n - 1
                continue
            while lo > i + least and not fits(kind, i, lo):
                lo -= max(1, (lo - i) // 8)
            lo = max(lo, i + least)
            if kind == "a" and not fits(kind, i, lo):
                far[kind][i] = i
                continue
            step = 1
            while lo < n - 1:
                j = min(lo + step, n - 1)
                if fits(kind, i, j):
                    lo, step = j, step * 2
                elif step == 1:
                    break
                else:
                    step = max(1, step // 4)
            e = far[kind][i] = lo
        far[kind][n - 1] = n - 1
    # the cheapest chain
    cost = {"s": np.full(n, np.inf), "a": np.full(n, np.inf)}
    back = {"s": [None] * n, "a": [None] * n}
    for i in range(n - 1):
        for kind, own, least in (("s", STRAIGHT, 1), ("a", ARC, 3)):
            b = int(far[kind][i])
            if b < i + least:
                continue
            if i == 0:
                c, was = own, None
            else:
                same, other = cost[kind][i], cost["a" if kind == "s" else "s"][i]
                same += KINK if kind == "s" else TOUCH
                c, was = (other + own, "a" if kind == "s" else "s") if other <= same else (same + own, kind)
            if not math.isfinite(c):
                continue
            k = np.arange(i + least, b + 1)
            better = k[c < cost[kind][k] - 1e-9]
            cost[kind][better] = c
            for q in better:
                back[kind][q] = (i, was)
    kind = "s" if cost["s"][-1] <= cost["a"][-1] else "a"
    seq, j = [], n - 1
    while j > 0:
        i, was = back[kind][j]
        seq.append((kind, i, j))
        j, kind = i, was
    seq.reverse()
    # the chain puts each joint as early as it can; with the kinds kept it may also lie later: take the middle
    late = [n - 1]
    for kind, i, j in reversed(seq[1:]):
        k = late[0] - (1 if kind == "s" else 3)
        while k > i and far[kind][k] < late[0]:
            k -= 1
        late.insert(0, max(k, i))
    at, out = 0, []
    for (kind, i, j), b in zip(seq, late):
        m = j if j == n - 1 else (j + min(b, int(far[kind][at]))) // 2
        m = max(m, at + (1 if kind == "s" else 3)) if j < n - 1 else m
        out.append((kind, at, min(m, n - 1)))
        at = min(m, n - 1)
    ok = all(b - a >= (1 if k == "s" else 3) for k, a, b in out) and out[-1][2] == n - 1
    return out if ok else seq


def _corners(D: _Data, seq) -> tuple:
    """(corners, bends 1/m) from the pieces."""
    C, K = [], []
    for q, (kind, i, j) in enumerate(seq):
        if kind == "s":
            if q and seq[q - 1][0] == "s":
                C.append(D.P[i])
                K.append(None)
            continue
        c, r, side, _off = D.arc(i, j)
        h0 = L.direction(*(D.P[i] - c))
        turn, h = 0.0, h0                                  # (added up: it may go round more than once)
        for p in D.P[i + 1:j + 1]:
            h1 = L.direction(*(p - c))
            turn, h = turn + side * float(L.wrap(h1 - h)), h1
        turn = max(turn, 1e-3)
        m = max(1, math.ceil(turn / ARC_TURN))
        s, w = L.sc(0.5 * turn / m)
        for n in range(m):
            C.append(c + r / max(w, 0.05) * L.unit(h0 + side * turn * (n + 0.5) / m))
            K.append(1.0 / r)
    return C, K


# --------------------------------------------------------------------------------------------------------------------
# moved until it lies best
# --------------------------------------------------------------------------------------------------------------------

class _Shape:
    """Ends, corners and bends as one row of numbers, and the line they give. ``outer``: how much of its first and last
    leg a bend outside takes (a stretch cut out of a longer one). ``tight``: 1 / its smallest radius."""

    def __init__(self, P, k, rule, tight: float, outer=(0.0, 0.0)):
        self.P, self.k = np.array(P, float).reshape(-1, 2), np.array(k, float)
        self.rule, self.outer, self.tight = rule, outer, tight
        self.trans = None

    def copy(self):
        o = _Shape(self.P, self.k, self.rule, self.tight, self.outer)
        o.trans = self.trans
        return o

    def turns(self):
        d = np.diff(self.P, axis=0)
        h = [L.direction(*v) for v in d]
        return [float(L.wrap(b - a)) for a, b in zip(h, h[1:])]

    def ramps(self):
        """The transitions the rule gives the bends as they are now, shorter where a leg has no room for them."""
        leg = np.diff(self.P, axis=0)
        leg = np.sqrt((leg * leg).sum(1))
        turn, n, used, out = self.turns(), len(self.k), [], []
        for t, k in zip(turn, self.k):
            s, c = L.sc(abs(t))
            used.append(s / max(1.0 + c, 1e-3) / k)
        for i, k in enumerate(self.k):
            a = min(self.rule(turn[i], 1e9, 1.0 / k)[1], 0.5 * abs(turn[i]) / k)      # (an arc stays between them)
            w = [used[i - 1] if i else self.outer[0], used[i + 1] if i + 1 < n else self.outer[1]]
            free = [(leg[i + q] - used[i] - w[q]) * (1.0 if w[q] else 2.0) for q in (0, 1)]
            out.append(tuple(float(math.floor(min(a, max(f, 0.0)))) for f in free))
        self.trans = out

    def line(self):
        return L.from_corners(self.P, 1.0 / self.k, self.trans)

    def laid(self):
        """``line``, and the bends that had no room are from now on as small as they came out (the same line)."""
        line = self.line()
        self.trans = list(self.trans)
        for b in line.bends:
            if b.share < 1.0 and 1.0 / b.r <= self.tight:
                self.k[b.corner - 1], self.trans[b.corner - 1] = 1.0 / b.r, (b.into, b.out)
        return line


def _off(line, D: _Data):
    if D.stop is not None and D.stop():
        raise Stopped()
    m, o, past = line.locate(D.P[:, 0], D.P[:, 1])
    return m, np.where(past > 0.0, np.where(o < 0.0, -1.0, 1.0) * np.sqrt(o * o + past * past), o)


def _room(line, n: int):
    """Per corner: how much its bend had to be made smaller, as a distance."""
    out = np.zeros(n)
    for b in line.bends:
        if b.share < 1.0 - 1e-9:
            out[b.corner - 1] = SQUEEZED * (1.0 - b.share)
    return out


def _worst(o, D: _Data) -> float:
    return float((np.abs(o) - D.more).max())


def _mids(line, n: int):
    """The metre of the middle of each corner's bend (and the ends)."""
    mid = np.concatenate([[0.0], np.zeros(n), [line.length]])
    for b in line.bends:
        mid[b.corner] = 0.5 * (b.a + b.b)
    for i in range(1, n + 1):                              # (a corner with hardly a turn has no bend of its own)
        mid[i] = max(mid[i], mid[i - 1])
    return mid


def _settle(S: _Shape, D: _Data, free, rounds: int = 8) -> tuple:
    """Moves the corners (those of ``free``, one per row of ``S.P``) and their bends until the points lie nearest.
    -> (shape, line, how far each point lies beside it)."""
    S = S.copy()
    if S.trans is None:
        S.ramps()
    n = len(S.k)
    W = np.concatenate([D.w, np.ones(n)])

    def seen(T, laid=False):
        line = T.laid() if laid else T.line()
        room = _room(line, n)
        if laid and room.any():                            # (its bends are smaller now: is there room for these?)
            room = _room(T.line(), n)
        m, o = _off(line, D)
        return line, m, np.concatenate([o, room])

    def nudged(T, m0, long):
        """How far beside ``T`` the points lie when it is a hair from a line whose metres ``m0`` are known: read there."""
        if D.stop is not None and D.stop():
            raise Stopped()
        line = T.line()
        m = np.where(m0 > long - 1e-6, line.length, np.minimum(m0, line.length))
        p, t, k = line.at(m)
        v = D.P - p
        m = m + (t * v).sum(1) / np.maximum(1.0 - k * (t[:, 0] * v[:, 1] - t[:, 1] * v[:, 0]), 0.2)
        m = np.clip(m, 0.0, line.length)
        p, t, _k = line.at(m)
        v = D.P - p
        side, along = t[:, 0] * v[:, 1] - t[:, 1] * v[:, 0], t[:, 0] * v[:, 0] + t[:, 1] * v[:, 1]
        past = np.where(m <= 1e-6, np.maximum(-along, 0.0), np.where(m >= line.length - 1e-6, np.maximum(along, 0.0), 0.0))
        o = np.where(past > 0.0, np.where(side < 0.0, -1.0, 1.0) * np.sqrt(side * side + past * past), side)
        return np.concatenate([o, _room(line, n)])

    line, m, o = seen(S, True)
    cost, lam = float((W * o * o).sum()), 1e-3
    longest = 1.1 * line.length + 10.0                     # (never a way round that the points do not take)
    free = np.asarray(free, bool)
    bend = free[1:-1]
    for _ in range(rounds):
        mid = _mids(line, n)                               # which points a change of a corner can move
        m0 = m[:len(D.w)]
        m = np.concatenate([m0, mid[1:-1]])
        J = np.zeros((len(o), 3 * n + 4))
        for axis in (0, 1):
            for c in range(4):
                who = np.arange(c, n + 2, 4)
                who = who[free[who]]
                if not len(who):
                    continue
                T = S.copy()
                T.P[who, axis] += 0.01
                try:
                    o2 = nudged(T, m0, line.length)
                except L.RailError:
                    continue
                for w in who:
                    on = (m >= mid[max(w - 2, 0)] - 1.0) & (m <= mid[min(w + 2, n + 1)] + 1.0)
                    J[on, 2 * w + axis] = (o2[on] - o[on]) / 0.01
        for c in range(2):
            who = np.arange(c, n, 2)
            who = who[bend[who]]
            if not len(who):
                continue
            T = S.copy()
            T.k[who] *= 1.001
            o2 = nudged(T, m0, line.length)
            for w in who:
                on = (m >= mid[w] - 1.0) & (m <= mid[w + 2] + 1.0)
                J[on, 2 * (n + 2) + w] = (o2[on] - o[on]) / 0.001
        use = np.nonzero(np.concatenate([np.repeat(free, 2), bend]))[0]
        J = J[:, use]
        JW = J * W[:, None]
        A = np.zeros((len(use), len(use)))
        for i in range(len(use)):
            on = np.nonzero(JW[:, i])[0]
            A[i] = (JW[on, i][:, None] * J[on]).sum(0)
        g = (JW * o[:, None]).sum(0)
        better = False
        for _try in range(6):
            d = np.zeros(3 * n + 4)
            d[use] = _solve(A + np.diag(lam * np.diag(A) + 1e-6), -g)
            T = S.copy()
            T.P += np.clip(d[:2 * (n + 2)].reshape(-1, 2), -50.0, 50.0)
            T.k = np.clip(T.k * (1.0 + np.clip(d[2 * (n + 2):], -0.5, 1.0)), 1e-5, S.tight)
            c2 = math.inf
            for again in (True, False):                    # with the transitions of the new bends, or as they were
                U = T.copy()
                try:
                    if again:
                        U.ramps()
                    lu, mu, ou = seen(U, True)
                    if lu.length > longest:
                        continue
                    cu = float((W * ou * ou).sum())
                except L.RailError:
                    continue
                if cu < c2:
                    c2, V, l2, m2, o2 = cu, U, lu, mu, ou
                if again and cu < 0.995 * cost:
                    break
            if c2 < cost:
                better = cost - c2 > 1e-3 * cost + 1e-9
                S, line, m, o, cost, lam = V, l2, m2, o2, c2, max(lam * 0.2, 1e-6)
                break
            lam *= 8.0
        if not better:
            break
    return S, line, o[:len(D.w)]


def _near(S: _Shape, D: _Data, line, m, lo: int, hi: int, hold, rounds: int = 6):
    """``_settle`` of the corners ``lo`` … ``hi`` alone, on the stretch they can move. -> the whole shape."""
    n = len(S.k)
    lo, hi = max(lo, 0), min(hi, n + 1)
    i0, i1 = max(lo - 2, 0), min(hi + 2, n + 1)
    by = {b.corner: b for b in line.bends}
    turn = S.turns()

    def takes(c):                                          # of the leg towards the stretch
        if not 1 <= c <= n:
            return 0.0
        s, q = L.sc(abs(turn[c - 1]))
        return s / max(1.0 + q, 1e-3) / S.k[c - 1] + 1.0

    a = by[i0].b if i0 in by else 0.0
    b = by[i1].a if i1 in by else line.length
    on = (m >= a) & (m <= b)
    if not on.any():
        return S
    E = _Data.__new__(_Data)
    E.P, E.w, E.more, E.within = D.P[on], D.w[on], D.more[on], D.within
    T = _Shape(S.P[i0:i1 + 1], S.k[i0:i1 - 1], S.rule, S.tight, (takes(i0), takes(i1)))
    free = np.array([lo <= c <= hi and not (c == 0 and hold[0]) and not (c == n + 1 and hold[1])
                     for c in range(i0, i1 + 1)])
    T.trans = S.trans[i0:i1 - 1]
    T, _l, _o = _settle(T, E, free, rounds)
    out = S.copy()
    out.trans = [*S.trans[:i0], *T.trans, *S.trans[i1 - 1:]]
    out.P[i0:i1 + 1] = T.P
    out.k[i0:i1 - 1] = T.k
    return out


def _seen(S: _Shape, D: _Data):
    if S.trans is None:
        S.ramps()
    line = S.laid()
    if line.length > D.longest:
        raise L.RailError("The line goes round where the points do not")
    m, o = _off(line, D)
    return S, line, m, o


def _cost(S: _Shape, o, D: _Data) -> float:
    r = _room(S.line(), len(S.k))
    return float((D.w * o * o).sum() + (r * r).sum())


def _far_off(D: _Data, m, o, within: float) -> list:
    """The points that lie too far off, the farthest of every 60 m, worst first."""
    e, out = np.abs(o) - D.more, []
    for q in np.argsort(-e, kind="stable"):
        if e[q] <= within or len(out) == 4:
            break
        if all(abs(m[q] - m[j]) > 60.0 for j in out):
            out.append(int(q))
    return out


def _with_one_more(S: _Shape, D: _Data, line, m, o, hold, q: int):
    """One bend more where point ``q`` lies far off: the bend there in two, or a new one on the straight; the better one."""
    n = len(S.k)
    ways = []
    for b in line.bends:
        gap = max(b.a - m[q], m[q] - b.b, 0.0)
        ways.append((gap, b))
    ways.sort(key=lambda v: (v[0], v[1].a))
    trials = []
    for _gap, b in ways[:1]:
        if abs(b.turn) < 0.004:
            continue
        p, t, _k = line.at(0.5 * (b.a + b.b))
        c = S.P[b.corner]
        ends = []
        for other in (S.P[b.corner - 1], S.P[b.corner + 1]):
            v = other - c
            den = v[0] * t[1] - v[1] * t[0]
            w = p - c
            ends.append(c + v * ((w[0] * t[1] - w[1] * t[0]) / den))
        T = S.copy()
        T.P = np.concatenate([S.P[:b.corner], np.array(ends), S.P[b.corner + 1:]])
        T.k = np.concatenate([S.k[:b.corner - 1], [S.k[b.corner - 1]] * 2, S.k[b.corner:]])
        T.trans = None
        trials.append((T, b.corner))
    at = 1 + int((_mids(line, n)[1:-1] < m[q]).sum())      # a new corner on the leg there
    a, b, c = S.P[at - 1], D.P[q], S.P[at]
    u, v = b - a, c - b
    if float((u * u).sum()) > 1.0 and float((v * v).sum()) > 1.0 and \
            abs(L.wrap(L.direction(*v) - L.direction(*u))) < L.TURN_MAX - 0.05:
        T = S.copy()
        T.P = np.insert(S.P, at, b, 0)
        T.k = np.insert(S.k, at - 1, min(_kink(a, b, c, D.within), S.tight))
        T.trans = None
        trials.append((T, at))
    best = None
    for T, at in trials:
        try:
            T, l2, m2, o2 = _seen(T, D)
            T = _near(T, D, l2, m2, at - 1, at + 2, hold)
            got = _seen(T, D)
        except L.RailError:
            continue
        w = _worst(got[3], D)
        cost = _cost(got[0], got[3], D)
        if best is None or cost < best[0]:
            best = (cost, w, got)
    return best


def _kink(a, b, c, within: float) -> float:
    """1 / the widest radius that keeps a bend at corner ``b`` near it."""
    u, v = b - a, c - b
    t = abs(L.wrap(L.direction(*v) - L.direction(*u)))
    s, q = L.sc(min(t, 3.0))
    half = s / (1.0 + q)
    leg = 0.4 * min(math.sqrt(float((u * u).sum())), math.sqrt(float((v * v).sum())))
    return 1.0 / max(min(leg / max(half, 1e-6), 2.0 * within / max(half * half, 1e-9), 1e4), R_LEAST)


def fit(points, within: float = 1.5, use: str = "side", speed: float = 0.0, closed: bool | None = None,
        hold=(True, True), stop=None) -> Fit:
    """The simplest track line within ``within`` metres of a map's ``points`` (metres, in the order one drives). Its
    transitions are those of ``use`` at ``speed`` (0 = the use's) where there is room. ``hold``: whether it begins / ends
    exactly at the first / last point; ``closed`` None = when they are the same. Points that lie further apart from any
    such line than ``within`` give the nearest one found (``ok`` False). ``stop``: asked many times a second; when it says True,
    ``Stopped`` is raised."""
    U = RT.need(RT.USES, use, "use")
    within = N._num(within, "The distance", 0.01)
    rule = N.rule_for(U, float(speed or U.speed))
    try:
        P = [(p[0], p[1]) for p in points]
    except (TypeError, IndexError, KeyError):
        raise L.RailError("A track needs points with x and y") from None
    P = np.array([[N._num(x, "A point"), N._num(y, "A point")] for x, y in P], float).reshape(-1, 2)
    keep = [0] if len(P) else []
    for i in range(1, len(P)):
        d = P[i] - P[keep[-1]]
        if d[0] * d[0] + d[1] * d[1] >= STEP_LEAST ** 2:
            keep.append(i)
    P = P[keep]
    if len(P) < 2:
        raise L.RailError("A track needs two points that do not lie on each other")
    d = P[-1] - P[0]
    ring = bool(d[0] * d[0] + d[1] * d[1] < 1.0) if closed is None else bool(closed)
    if ring and len(P) < 4:
        ring = False
    if ring:                                               # begin in the middle of its longest straight piece
        if d[0] * d[0] + d[1] * d[1] < 1.0:
            P = P[:-1]
        got = _round(P, within)
        if got is not None:
            return got
        P = _opened(P, within)
        hold = (False, False)
    D = _Data(P, within)
    D.stop = stop
    tight = 1.0 / max(R_LEAST, 0.5 * U.r_min)
    best = None
    for start, k in ((lambda: _corners(D, _pieces(D, within)), tight), (lambda: _simple(D, 0.7 * within), tight),
                     (lambda: _simple(D, 0.3 * within), 1.0 / R_LEAST)):       # (at last also bends too tight for the use)
        try:
            got = _found(D, *_in_order(D, *start()), rule, k, hold)
        except L.RailError:
            continue
        if best is None or got[0] <= within or got[0] < 0.5 * best[0]:      # (more bends only for much nearer)
            best = got
        if best[0] <= within:
            break
    if best is None:
        raise L.RailError("These points turn too sharply for a track")
    _w, S, line = best
    pts = [(round(float(x), 3), round(float(y), 3)) for x, y in S.P]
    by = {b.corner: b for b in line.bends}
    radii, trans, C = [], [], []
    for i in range(len(S.k)):
        b = by.get(i + 1)
        if b is None:
            continue
        C.append(pts[i + 1])
        radii.append(round(b.r, 1))
        a = rule(b.turn, 1e9, radii[-1])[1]
        trans.append(None if b.into == b.out == a else (round(b.into, 1), round(b.out, 1)))
    if ring and len(C) >= 3:
        out, line2 = tuple(C), L.from_corners(C, radii, trans, rule, True)
    else:
        ring, out = False, (pts[0], *C, pts[-1])
        line2 = L.from_corners(out, radii, trans, rule)
    _m, o = _off(line2, D)
    o = np.abs(o[D.real])
    return Fit(out, tuple(radii), tuple(trans) if any(t is not None for t in trans) else (), ring, float(o.max()),
               float(o.sum() / len(o)), bool(o.max() <= within + 0.01), line2)


def _round(P, within: float):
    """The points of a ring that all lie on one circle: that circle, as four corners."""
    c = P.mean(0)
    q = P - c
    x, y, z = q[:, 0], q[:, 1], (q * q).sum(1)
    A = np.array([[float((x * x).sum()), float((x * y).sum())], [float((x * y).sum()), float((y * y).sum())]])
    det = A[0, 0] * A[1, 1] - A[0, 1] * A[1, 0]
    if det <= 1e-9 * (A[0, 0] + A[1, 1]) ** 2:
        return None
    u, v = 0.5 * float((x * z).sum()), 0.5 * float((y * z).sum())
    m = np.array([(u * A[1, 1] - v * A[0, 1]) / det, (v * A[0, 0] - u * A[1, 0]) / det])
    d = q - m
    e = np.sqrt((d * d).sum(1))
    r = float(0.5 * (e.max() + e.min()))
    d2 = np.roll(d, -1, 0)
    turn = L.atan2(d[:, 0] * d2[:, 1] - d[:, 1] * d2[:, 0], (d * d2).sum(1))
    if r < R_LEAST or np.abs(e - r).max() > within or not (np.all(turn > 0) or np.all(turn < 0)) or np.abs(turn).max() > 1.6 \
            or abs(abs(float(turn.sum())) - 2.0 * math.pi) > 0.1:
        return None
    r, c = round(r, 1), c + m
    way = 1.0 if turn.sum() > 0 else -1.0
    out = tuple((round(float(c[0] + r * i), 3), round(float(c[1] + way * r * j), 3))
                for i, j in ((1, -1), (1, 1), (-1, 1), (-1, -1)))
    line = L.from_corners(out, (r,) * 4, (0.0,) * 4, None, True)
    _m, o, _p = line.locate(P[:, 0], P[:, 1])
    o = np.abs(o)
    return Fit(out, (r,) * 4, (0.0,) * 4, True, float(o.max()), float(o.sum() / len(o)), bool(o.max() <= within + 0.01), line)


def _found(D: _Data, C, K, rule, tight: float, hold) -> tuple:
    """(farthest point, shape, line) from a first guess at the corners."""
    within = D.within
    S = _Shape([D.P[0], *C, D.P[-1]], np.minimum(K, tight), rule, tight)
    ends = np.ones(len(S.P), bool)
    ends[0], ends[-1] = not hold[0], not hold[1]
    S, line, m, o = _seen(_settle(S, D, ends)[0], D)
    cost = _cost(S, o, D)
    for _ in range(4 + min(len(D.P) // 3, int(line.length / 80.0))):                       # a bend more where it does not reach
        if _worst(o, D) <= within:
            break
        for q in _far_off(D, m, o, within):
            got = _with_one_more(S, D, line, m, o, hold, q)
            if got is not None and got[0] < 0.97 * cost:
                break
        else:
            break
        cost, _w, (S, line, m, o) = got
    tried = set()                                          # (by where the bends round it lie: the same try gives the same)

    def there(q):
        return S.P[max(q - 3, 0):q + 6].tobytes() + S.k[max(q - 3, 0):q + 5].tobytes()
    while _worst(o, D) <= within and len(S.k):              # is each bend needed? the least turning ones first
        turn = S.turns()
        left = [q for q in range(len(S.k)) if there(q) not in tried]
        if not left:
            break
        q = min(left, key=lambda i: (abs(turn[i]), i))
        tried.add(there(q))
        legs = np.diff(S.P[q:q + 3], axis=0)
        legs = np.sqrt((legs * legs).sum(1))
        if 0.04 * abs(turn[q]) * float(legs.min()) > within:       # (its neighbours cannot turn that much for it)
            continue
        try:
            T = S.copy()
            T.P, T.k, T.trans = np.delete(S.P, q + 1, 0), np.delete(S.k, q), None
            T, l2, m2, o2 = _seen(T, D)
            got = _seen(_near(T, D, l2, m2, q, q + 1, hold), D)
        except L.RailError:
            continue
        if _worst(got[3], D) <= within:
            S, line, m, o = got
    return _worst(o, D), S, line


def _simple(D: _Data, small: float) -> tuple:
    """The points themselves as corners, those left out that lie within ``small`` of the line without them."""
    P = D.P[D.real]
    keep, todo = {0, len(P) - 1}, [(0, len(P) - 1)]
    while todo:
        i, j = todo.pop()
        if j - i < 2:
            continue
        v, w = P[j] - P[i], P[i + 1:j] - P[i]
        size = float((v * v).sum())
        t = np.clip((w[:, 0] * v[0] + w[:, 1] * v[1]) / max(size, 1e-12), 0.0, 1.0)
        e = w - t[:, None] * v
        e = (e * e).sum(1)
        q = int(e.argmax())
        if e[q] > small * small:
            keep.add(i + 1 + q)
            todo += [(i, i + 1 + q), (i + 1 + q, j)]
    c = [P[i] for i in sorted(keep)[1:-1]]
    return c, [None] * len(c)


def _in_order(D, C, K):
    """Corners that lie on each other or behind the one before are left out; a kink gets the widest bend that keeps near."""
    pts, ks, last = [], [], D.P[0]
    for c, k in zip(C, K):
        v = c - last
        if v[0] * v[0] + v[1] * v[1] < 1.0:
            continue
        pts.append(np.asarray(c, float))
        ks.append(k)
        last = c
    while pts:
        v = D.P[-1] - pts[-1]
        if v[0] * v[0] + v[1] * v[1] >= 0.25:
            break
        pts.pop()
        ks.pop()
    out = []
    Q = [D.P[0], *pts, D.P[-1]]
    for i, k in enumerate(ks):
        if k is None:
            k = _kink(Q[i], Q[i + 1], Q[i + 2], D.within)
        out.append(min(k, 1.0 / R_LEAST))
    # one that would have to turn straight back goes
    i = 0
    while i < len(out):
        a, b = Q[i + 1] - Q[i], Q[i + 2] - Q[i + 1]
        if abs(L.wrap(L.direction(*b) - L.direction(*a))) > L.TURN_MAX - 0.05:
            del Q[i + 1], out[i]
            i = max(i - 1, 0)
        else:
            i += 1
    return Q[1:-1], out


def _opened(P, within):
    """A ring cut open in the middle of its longest straight, its first place again at the end."""
    n = len(P)
    two = np.concatenate([P, P])
    D = _Data(P, within)
    D.P, D.w, D.more = two, np.ones(2 * n), np.zeros(2 * n)
    best = (-1.0, 0, 1)
    j = 1
    for i in range(n):
        j = max(j, i + 1)
        while j < i + n - 2 and D.straight(i, j + 1)[2] <= within:
            j += 1
        v = two[j] - two[i]
        size = float((v * v).sum())
        if size > best[0] + 1e-9:
            best = (size, i, j)
    _s, i, j = best
    c, h, _w = D.straight(i, j) if j - i > 1 else (0.5 * (two[i] + two[j]), 0.0, 0.0)
    mid = 0.5 * (two[i] + two[j])
    if j - i > 1:
        u = L.unit(h)
        f = (mid[0] - c[0]) * u[0] + (mid[1] - c[1]) * u[1]
        mid = c + f * u
    else:
        u = (two[j] - two[i]) / math.sqrt(max(best[0], 1e-12))
    along = [(two[q][0] - mid[0]) * u[0] + (two[q][1] - mid[1]) * u[1] for q in range(i, j + 1)]
    q = i + next((a for a, v in enumerate(along) if v > 0.5), len(along) - 1)
    return np.concatenate([mid[None], two[q:q + n], mid[None]])
