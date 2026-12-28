"""From a recording to a ``Drive`` that can be edited, and a stretch driven again (task 0846a; DRIVE-API §11, 12, 17, 18).

- ``fit(samples, model)`` -> (``Drive``, report). As few points as keep the curve within the tolerance of **every raw row**
  and never tighter than the thing turns; speed keys that reach every place within 0.1 s of when it was driven; heading
  keys for a kind that slides sideways. Every piece keeps its rows: an unedited take plays exactly as driven.
- ``state_at(drive, model, i, at)`` -> (``State``, ``Controls``): how it really is at a place – a re-drive starts there.
- ``redrive(drive, model, i, at, samples)`` -> (``Drive``, info): the take put in from that place on; back on the old path
  when the take ended beside it.
- ``from_track(track, model, side, delay)``: a second thing beside or behind the first.

A stand-still ends a piece (it becomes the next one's ``wait``), a change of direction too; a turn on the spot is a piece of
its own. What counts as standing is the kind's (``still``), so a crawler creeping at 0.04 m/s is driving.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from . import drive as D, drive_plan as PL, path_c2
from .drive import COL, Drive, Piece, State
from .drive_controls import Controls

ON_TIME = 0.08                    # s: every place is reached within this of when it was driven
SPEED_TOL = 0.04                  # of the top speed: a key more only for a bigger difference
HEADING_TOL = math.radians(1.5)
COURSE_TOL = math.radians(5.0)    # the path's direction against the driven one
SPIN_TOL = math.radians(0.5)
FIRST = 25.0                      # m: the points it starts with
WINDOW = 7                        # points on each side of one that is taken out on trial


# =====================================================================================================================
# the path: few points, close to every row
# =====================================================================================================================

class _Path:
    """Rows of a driven line -> the points of a C2 curve (``core/path_c2.py``) near them. The points are rows."""

    def __init__(self, xy, d0, d1, tol, r_min=0.0, gap=1.0, course=None):
        self.xy, self.d0, self.d1, self.tol = xy, d0, d1, tol
        self.kmax = 1.02 / r_min if r_min > 0 else math.inf
        self.gap = gap
        d = np.diff(xy, axis=0)
        self.S = np.r_[0.0, np.cumsum(np.sqrt((d * d).sum(1)))]
        self.course = course

    def _look(self, K, d0, d1):
        """The curve through rows ``K``: per span (worst distance / tolerance, its row), (tightest / allowed), and for
        every row its place on the curve (in metres of chord)."""
        xy = self.xy
        Q, idx = path_c2.helpers(xy[K])
        T, h = path_c2.tangents(Q, d0, d1)
        tau = np.r_[0.0, np.cumsum(h)]
        kn = tau[np.nonzero(idx >= 0)[0]]
        a, b = int(K[0]), int(K[-1])
        rows = np.arange(a, b + 1)
        SK = self.S[K]
        span = np.minimum(np.searchsorted(K, rows, side="right") - 1, len(K) - 2)
        f = (self.S[rows] - SK[span]) / np.maximum(SK[span + 1] - SK[span], 1e-12)
        lo, hi = kn[span], kn[span + 1]
        w = lo + f * (hi - lo)
        P = xy[a:b + 1]
        for k in range(5):
            i = np.minimum(np.maximum(np.searchsorted(tau, w, side="right") - 1, 0), len(h) - 1)
            H = h[i]
            u = ((w - tau[i]) / H)[:, None]
            p0, p1, m0, m1 = Q[i], Q[i + 1], T[i] * H[:, None], T[i + 1] * H[:, None]
            c, e = 3 * (p1 - p0) - 2 * m0 - m1, 2 * (p0 - p1) + m0 + m1
            C = p0 + u * (m0 + u * (c + u * e))
            C1 = (m0 + u * (2 * c + 3 * u * e)) / H[:, None]
            v = C - P
            if k == 4:
                break
            C2 = (2 * c + 6 * u * e) / (H * H)[:, None]
            n1 = (C1 * C1).sum(1)
            g = (v * C1).sum(1) / np.maximum(n1 + (v * C2).sum(1), 0.3 * n1 + 1e-12)
            w = np.minimum(np.maximum(w - g, lo), hi)
        dev = np.sqrt((v * v).sum(1)) / self.tol
        if self.course is not None:
            n = np.sqrt((C1 * C1).sum(1))
            cr = self.course[a:b + 1]
            s = np.abs(C1[:, 0] * cr[:, 1] - C1[:, 1] * cr[:, 0]) / np.maximum(n, 1e-12)
            dev = np.maximum(dev, s / math.sin(COURSE_TOL))
        cut = np.nonzero(np.r_[True, np.diff(span) > 0])[0]
        worst = np.maximum.reduceat(dev, cut)
        bend = np.zeros(len(K) - 1)
        if math.isfinite(self.kmax):
            u = np.array([0.0, 0.25, 0.5, 0.75, 1.0])[None, :, None]
            H = h[:, None, None]
            p0, p1, m0, m1 = Q[:-1, None], Q[1:, None], T[:-1, None] * H, T[1:, None] * H
            c, e = 3 * (p1 - p0) - 2 * m0 - m1, 2 * (p0 - p1) + m0 + m1
            C1, C2 = m0 + u * (2 * c + 3 * u * e), 2 * c + 6 * u * e
            n = np.sqrt((C1 * C1).sum(2))
            k = (np.abs(C1[..., 0] * C2[..., 1] - C1[..., 1] * C2[..., 0]) / np.maximum(n * n * n, 1e-12)).max(1)
            bend = np.maximum.reduceat(k, np.nonzero(idx >= 0)[0][:-1]) / self.kmax
        return worst, dev, bend, w, tau, h

    def points(self) -> np.ndarray:
        n = len(self.S)
        L = self.S[-1]
        m = max(int(math.ceil(L / FIRST)), 1)
        K = np.unique(np.r_[0, np.searchsorted(self.S, np.linspace(0, L, m + 1)[1:-1]), n - 1])
        for gap in (self.gap, 0.3 * self.gap):
            K = self._refine(K, gap)
        K = self._prune(K)
        return self._refine(K, 0.3 * self.gap)

    def _refine(self, K, gap):
        S = self.S
        for _ in range(60):
            worst, dev, bend, *_ = self._look(K, self.d0, self.d1)
            new = []
            for i in np.nonzero((worst > 1.0) | (bend > 1.0))[0]:
                a, b = int(K[i]), int(K[i + 1])
                if b - a < 2 or S[b] - S[a] < 2.0 * gap:
                    continue
                j = a + int(np.argmax(dev[a - K[0]:b - K[0] + 1])) if worst[i] > 1.0 else -1
                lo, hi = np.searchsorted(S, S[a] + gap), np.searchsorted(S, S[b] - gap, side="right") - 1
                if j < 0:
                    j = int(np.searchsorted(S, 0.5 * (S[a] + S[b])))
                j = int(min(max(j, lo), hi))
                if a < j < b:
                    new.append(j)
            if not new:
                break
            K = np.unique(np.r_[K, new])
        return K

    def _directions(self, K):
        Q, idx = path_c2.helpers(self.xy[K])
        return path_c2.tangents(Q, self.d0, self.d1)[0][np.nonzero(idx >= 0)[0]]

    def _without(self, K, i, T):
        """Takes point ``i`` out on trial: how bad its neighbourhood gets (1 = at the limit)."""
        a, b = max(i - WINDOW, 0), min(i + WINDOW, len(K) - 1)
        q = np.r_[K[a:i], K[i + 1:b + 1]]
        worst, _d, bend, *_ = self._look(q, self.d0 if a == 0 else T[a], self.d1 if b == len(K) - 1 else T[b])
        return max(float(worst.max()), float(bend.max()))

    def _prune(self, K, limit=0.97):
        """Takes out points the curve does not need, the least needed first."""
        if len(K) < 3:
            return K
        T = self._directions(K)
        cost = np.array([math.inf] + [self._without(K, i, T) for i in range(1, len(K) - 1)] + [math.inf])
        fresh = np.ones(len(K), bool)
        while True:
            i = int(np.argmin(cost))
            if cost[i] > limit:
                return K
            if not fresh[i]:
                cost[i] = self._without(K, i, T)
                fresh[i] = True
                continue
            K, cost, fresh = np.delete(K, i), np.delete(cost, i), np.delete(fresh, i)
            T = self._directions(K)
            fresh[max(i - 3, 0):i + 3] = False


def path_points(xy, d0=None, d1=None, tol=0.05, r_min=0.0, gap=1.0, course=None):
    """Few points of a curve within ``tol`` of every row ``xy``. Returns (rows taken, distance of every row, place of every
    row in metres along the curve worked out every ``step``: a function)."""
    fp = _Path(xy, d0, d1, tol, r_min, gap, course)
    K = fp.points()
    _w, _d, _b, w, tau, h = fp._look(K, d0, d1)

    def along(cv, step):
        per = np.maximum(2, np.ceil(h / step)).astype(int)
        td = np.concatenate([[0.0]] + [tau[i] + h[i] * np.arange(1, m + 1) / m for i, m in enumerate(per)])
        if len(td) != len(cv.grid):                           # points a hair apart, that the curve took as one
            return np.maximum.accumulate(np.interp(w, [0.0, max(td[-1], 1e-9)], [0.0, cv.length]))
        return np.maximum.accumulate(np.interp(w, td, cv.grid))
    return K, along


def distances(cv, xy) -> np.ndarray:
    """How far every row lies from the curve, point to segment (rows in the order they were driven)."""
    out, near = np.empty(len(xy)), None
    for i, p in enumerate(xy):
        s, off = cv.locate(p, near, 10.0)
        if near is not None and abs(off) > 1.0:
            s, off = cv.locate(p)
        out[i], near = abs(off), s
    return out


# =====================================================================================================================
# keys
# =====================================================================================================================

def lines(x, y, tol) -> np.ndarray:
    """The rows that must be keys so that straight lines between them keep every value within ``tol``."""
    keep, todo = {0, len(x) - 1}, [(0, len(x) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = x[b] - x[a]
        f = (x[a + 1:b] - x[a]) / d if d > 0 else np.zeros(b - a - 1)
        e = np.abs(y[a] + f * (y[b] - y[a]) - y[a + 1:b])
        k = int(np.argmax(e))
        if e[k] > tol:
            j = a + 1 + k
            keep.add(j)
            todo += [(a, j), (j, b)]
    return np.array(sorted(keep))


def _times(ks, kv, s):
    """When every place ``s`` is reached with these speed keys."""
    V = np.maximum(kv[:-1] + kv[1:], 1e-9)
    tk = np.r_[0.0, np.cumsum(2.0 * np.diff(ks) / V)]
    i = np.minimum(np.maximum(np.searchsorted(ks, s, side="right") - 1, 0), len(ks) - 2)
    v = PL.keys_speed(ks, kv, s)
    return tk[i] + 2.0 * (s - ks[i]) / np.maximum(kv[i] + v, 1e-9), v, i


def speed_keys(s, t, v, top, on_time=ON_TIME, speed_tol=SPEED_TOL, most=math.inf) -> tuple:
    """Few (metre, speed) keys: every place within ``on_time`` of its moment, the speed within a share of the top speed,
    the whole as long as it was driven, never faster than ``most``. ``s`` metres, ``t`` seconds from 0, ``v`` speeds of the rows."""
    n = len(s)
    good = np.r_[True, np.diff(s) > 1e-9]
    good[-1] = True
    if n > 1 and s[-1] - s[-2] <= 1e-9:                       # the last rows on one spot: the first of them
        j = int(np.searchsorted(s, s[-1] - 1e-9))
        good[j:-1] = False
    s, t, v = s[good], t[good], v[good]
    if len(s) < 2 or s[-1] <= 0:
        return np.array([0.0]), np.array([0.0])
    fixed = (v[0] <= 1e-6, v[-1] <= 1e-6)
    K = _shape(s, v, speed_tol * top)
    if fixed[0] and fixed[1] and len(K) == 2 and len(s) > 2:
        K = [0, min(max(int(np.argmax(v)), 1), len(s) - 2), len(s) - 1]

    def bad(K):
        """(how far off, 1 = just within; the keys' speeds; every row's lateness)"""
        k = np.array(K)
        kv = _key_values(s[k], t[k], v[k], top, fixed)
        T, _v, _i = _times(s[k], kv, s)
        scale = T[-1] / max(t[-1], 1e-9)
        kv, T = kv * scale, T / scale
        if kv.max() > most:                                     # it cannot go faster: a key more where that is felt
            kv = np.minimum(kv, most)
            T, _v, _i = _times(s[k], kv, s)
        vv = PL.keys_speed(s[k], kv, s)
        return max(float(np.abs(T - t).max()) / on_time, float(np.abs(vv - v).max()) / (1.5 * speed_tol * top)), kv, T - t, vv - v
    best, stuck = None, 0
    while len(K) < len(s):
        w, kv, late, dv = bad(K)
        if best is None or w < best[0] - 1e-3:
            best, stuck = (w, list(K), kv), 0
        else:
            stuck += 1
        if w <= 1.0 or stuck > 12:
            break
        k = np.array(K)
        e = np.abs(late - np.interp(s, s[k], late[k])) / on_time + np.abs(dv) / (1.5 * speed_tol * top)
        e = np.where(np.minimum(np.abs(np.arange(len(s)) - k[np.searchsorted(k, np.arange(len(s)))]),
                                np.abs(np.arange(len(s)) - k[np.searchsorted(k, np.arange(len(s)), side="right") - 1])) < 2, -1.0, e)
        j = int(np.argmax(e))
        if e[j] <= 0.0:
            break
        K = sorted(K + [j])
    w, K, kv = best
    i = 1
    while w <= 1.0 and i < len(K) - 1:                          # keys it can do without
        q = K[:i] + K[i + 1:]
        w1, kv1, *_ = bad(q)
        if w1 <= 1.0 and not (fixed[0] and fixed[1] and len(q) == 2):
            K, kv = q, kv1
        else:
            i += 1
    return s[np.array(K)], kv


def _shape(s, v, tol):
    """The rows that must be keys so that v² running straight between them keeps every speed within ``tol``."""
    keep, todo = {0, len(s) - 1}, [(0, len(s) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        f = (s[a + 1:b] - s[a]) / (s[b] - s[a])
        e = np.abs(np.sqrt(v[a] ** 2 + f * (v[b] ** 2 - v[a] ** 2)) - v[a + 1:b])
        k = int(np.argmax(e))
        if e[k] > tol:
            keep.add(a + 1 + k)
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return sorted(keep)


def _key_values(s, t, v, top, fixed):
    """The keys' speeds: near the driven ones, and every stretch as long as it was driven (a tridiagonal least squares)."""
    n = len(s)
    if n == 2 and all(fixed):
        return v.copy()
    d, T = np.diff(s), np.maximum(np.diff(t), 1e-6)
    m = 2.0 * d / T                                            # what the two speeds of a stretch add up to
    wt = (T / np.maximum(m, 1e-6) / 0.01) ** 2                 # 0.01 s
    wv = 1.0 / (0.02 * top) ** 2
    di = np.full(n, wv)
    di[:-1] += wt
    di[1:] += wt
    rhs = wv * v
    rhs[:-1] += wt * m
    rhs[1:] += wt * m
    lo, up = np.r_[0.0, wt], np.r_[wt, 0.0]
    for k, f in ((0, fixed[0]), (n - 1, fixed[1])):
        if f:
            di[k], rhs[k] = 1.0, 0.0
            if k == 0:
                up[0] = 0.0
            else:
                lo[-1] = 0.0
    x = np.array(path_c2._thomas(lo.tolist(), di.tolist(), up.tolist(), rhs.tolist()))
    x = np.maximum(x, 0.25 * np.maximum(v, 1e-4 * top))
    for k, f in ((0, fixed[0]), (n - 1, fixed[1])):
        if f:
            x[k] = 0.0
    return x


# =====================================================================================================================
# a recording cut into pieces
# =====================================================================================================================

STAND, SPIN, DRIVE, HOLD = 0, 1, 2, 3


def _merge(runs):
    out = []
    for lab, a, b in runs:
        if out and out[-1][0] == lab:
            out[-1] = (lab, out[-1][1], b)
        else:
            out.append((lab, a, b))
    return out


def _runs_of(lab):
    e = np.nonzero(np.diff(lab))[0] + 1
    a = np.r_[0, e]
    b = np.r_[e, len(lab)]
    return [(int(lab[i]), int(i), int(j)) for i, j in zip(a, b)]


def _cut(a, model, tol):
    """The recording as runs (what, first row, last row): they share their end rows and cover it all."""
    dt = np.maximum(np.diff(a[:, 0]), 1e-9)
    dx, dy, dh = np.diff(a[:, 1]), np.diff(a[:, 2]), np.diff(a[:, 3])
    d = np.sqrt(dx * dx + dy * dy)
    still, yaw = D._of(model, "still"), D._of(model, "still_yaw")
    S = np.r_[0.0, np.cumsum(d)]
    piloted = model.follows == "piloted"
    if piloted:
        water = np.hypot(a[:-1, 4], a[:-1, 5])
        moving = water > still
        hold = (a[1:, COL["flags"]].astype(int) & D.HOLD) > 0
        turning = np.abs(dh) > yaw * dt
        quiet = (np.abs(a[1:, COL["go"]]) < 0.05) & (np.abs(a[1:, COL["side"]]) < 0.05)
        by_spin = (np.abs(a[1:, COL["spin"]]) > 0.05) & quiet & (water < 0.15 * model.limits(0.0).u_max)
        for k in range(1, len(by_spin)):                       # she goes on turning when the key is let go
            if by_spin[k - 1] and quiet[k] and abs(a[k + 1, COL["steer"]]) < 0.05 and \
                    abs(dh[k]) > math.radians(0.2) * dt[k]:
                by_spin[k] = True
        lab = np.where(hold, HOLD, np.where(by_spin, SPIN, np.where(moving | turning, DRIVE, STAND)))
        least = 0.5 * tol
    else:
        moving = d > still * dt
        turning = np.abs(dh) > yaw * dt
        lab = np.where(moving, DRIVE, np.where(turning, SPIN, STAND))
        least = 0.2 * tol
    runs = _runs_of(lab)
    out = []
    for w, i, j in runs:
        far = math.hypot(a[j, 1] - a[i, 1], a[j, 2] - a[i, 2])
        turn = np.abs(a[i:j + 1, 3] - a[i, 3]).max()
        if w in (STAND, SPIN) and not piloted and far > tol / 25.0:
            w = DRIVE                                          # slower than "standing", but it got somewhere
        elif w == DRIVE and S[j] - S[i] < least:
            w = SPIN if turn > math.radians(0.2) and model.limits(0.0).can_spin else STAND
        elif w == SPIN and turn < math.radians(1.0 if piloted else 0.1):
            w = STAND
        if w == STAND and piloted and a[j, 0] - a[i, 0] < 1.0 and out:
            w = out[-1][0]
        out.append((w, i, j))
    runs = _merge(out)
    if piloted:                                                # what is left of a turn on the spot or of a stop
        out = []
        for w, i, j in runs:
            far = np.hypot(a[i:j + 1, 1] - a[i, 1], a[i:j + 1, 2] - a[i, 2]).max()
            if w == DRIVE and out and out[-1][0] in (SPIN, STAND) and far < tol:
                w = out[-1][0]
            out.append((w, i, j))
        runs = _merge(out)
    out = []
    for w, i, j in runs:
        if w != DRIVE:
            out.append((w, i, j))
            continue
        for c in [i] + _turn_rounds(a, i, j, dx, dy, dt, model, S, least) + [j]:
            if c > i:
                out.append((DRIVE, i, c))
                i = c
    return out


def _turn_rounds(a, i, j, dx, dy, dt, model, S, least):
    """The rows at which a movement turns round: ahead <-> astern, or straight back on itself."""
    ch, sh = np.cos(a[i:j, 3]), np.sin(a[i:j, 3])
    X, Y = dx[i:j], dy[i:j]
    along = (X * ch + Y * sh) / dt[i:j]
    th = max(D._of(model, "still"), 0.01 * model.limits(0.0).u_max if model.follows == "piloted" else 0.0)
    cuts, sign, zero = [], 0, i
    dot = X[1:] * X[:-1] + Y[1:] * Y[:-1]
    back = np.r_[False, dot < -1e-10]
    for k, v in enumerate(along.tolist()):
        if back[k]:
            cuts.append(i + k)
            sign = 0 if abs(v) <= th else (1 if v > 0 else -1)
            zero = i + k
        elif abs(v) > th:
            q = 1 if v > 0 else -1
            if sign and q != sign:
                cuts.append(zero)
            sign, zero = q, i + k + 1
        elif sign and v * sign > 0:
            zero = i + k + 1
    good, last = [], i
    for c in cuts:
        if S[c] - S[last] >= least and S[j] - S[c] >= least:
            good.append(c)
            last = c
    return good


# =====================================================================================================================
# fit
# =====================================================================================================================

def _rebased(a):
    a = np.array(a, float)
    a[:, 0] -= a[0, 0]
    return D.packed(a)


def _ground(a):
    """Every row's speed over the ground (n x 2)."""
    ch, sh = np.cos(a[:, 3]), np.sin(a[:, 3])
    v = np.column_stack([a[:, 4] * ch - a[:, 5] * sh, a[:, 4] * sh + a[:, 5] * ch])
    if a.shape[1] > COL["flow_y"]:
        v += a[:, COL["flow_x"]:COL["flow_y"] + 1]
    return v


def fit(samples, model, tol: float | None = None) -> tuple:
    """A recording (n x 12 or 18) -> (``Drive``, report). The report: per piece what was made of it, in numbers."""
    try:
        a = np.asarray(samples, float)
    except (TypeError, ValueError):
        a = np.zeros(0)
    if a.ndim != 2 or (len(a) and a.shape[1] < len(D.COLUMNS)):
        raise ValueError("A recording has 12 columns or more.")
    if not np.isfinite(a).all():
        raise ValueError("The recording holds something that is not a number.")
    tol = D.number(tol, "The tolerance is a number of metres above 0.", 1e-4) if tol else D.tolerance(model)
    drive = Drive(model.kind, model.name, [], made="driven")
    if len(a) < 2:
        return drive, []
    if (np.diff(a[:, 0]) <= 0).any():
        a = a[np.r_[True, np.diff(np.maximum.accumulate(a[:, 0])) > 0]]
        if len(a) < 2:
            return drive, []
    a = a.copy()
    a[:, 3] = np.unwrap(a[:, 3])
    report, lead = [], None                                    # lead = the first row of the standing before a piece
    runs = _cut(a, model, tol)
    piloted = model.follows == "piloted"
    for k, (w, i, j) in enumerate(runs):
        last = k == len(runs) - 1
        if w in (STAND, HOLD):
            if (not piloted or w == HOLD) and not last and runs[k + 1][0] in (DRIVE, SPIN):
                lead = i
                continue
            p = Piece(points=a[i:i + 1, 1:3].copy(), kind="wait", seconds=float(a[j, 0] - a[i, 0]),
                      hold=w == HOLD or not piloted, samples=_rebased(a[i:j + 1]))
            info = {"kind": "wait", "seconds": round(p.seconds, 2)}
        elif w == SPIN:
            p, info = _spin_piece(a, i, j, i if lead is None else lead, piloted)
        else:
            p, info = _drive_piece(a, i, j, i if lead is None else lead, model, tol)
        if lead is not None and piloted:
            p.hold = True
        lead = None
        drive.pieces.append(p)
        report.append(info)
    if drive.pieces[0].kind != "drive":
        drive.heading = float(a[0, 3])
    return drive, report


def _spin_piece(a, i, j, i0, piloted):
    t, h = a[i:j + 1, 0] - a[i, 0], a[i:j + 1, 3] - a[i, 3]
    k = lines(t, h, 2.0 * SPIN_TOL if piloted else SPIN_TOL)
    p = Piece(points=a[i:i + 1, 1:3].copy(), kind="spin", heading_keys=np.column_stack([t[k], h[k]]), seconds=float(t[-1]),
              wait=float(a[i, 0] - a[i0, 0]), hold=not piloted, samples=_rebased(a[i0:j + 1]))
    return p, {"kind": "spin", "turned_deg": round(math.degrees(h[-1]), 1), "heading_keys": len(k), "seconds": round(p.seconds, 2)}


def _onwards(b, keep, step, slides) -> np.ndarray:
    """The rows that get further. A few centimetres to and fro (too little for a piece of its own, ``_cut``) would else make a path that
    turns straight back, which nobody can drive again."""
    ahead = np.r_[0.0, (np.diff(b[:, 1:3], axis=0) * np.column_stack([np.cos(b[:-1, 3]), np.sin(b[:-1, 3])])).sum(1)]
    sense = -1.0 if ahead.sum() < (-0.5 if slides else 0.0) * step.sum() else 1.0
    way = np.r_[0.0, step]
    q = np.cumsum(np.where(sense * ahead < -0.5 * way, -way, way))[keep]
    far = np.r_[True, q[1:] > np.maximum.accumulate(q)[:-1] + 1e-5]
    return keep[far] if far.sum() > 1 else keep


def _drive_piece(a, i, j, i0, model, tol):
    b = a[i:j + 1]
    piloted = model.follows == "piloted"
    d = np.diff(b[:, 1:3], axis=0)
    step = np.sqrt((d * d).sum(1))
    keep = np.nonzero(np.r_[True, np.cumsum(step) > 1e-4])[0]
    keep = keep[np.r_[True, np.diff(np.r_[0.0, np.cumsum(step)][keep]) > 1e-5]]       # rows on one spot: the first
    if keep[-1] != len(b) - 1:
        keep[-1] = len(b) - 1
    if len(keep) < 2:
        keep = np.array([0, len(b) - 1])
    if not piloted:
        keep = _onwards(b, keep, step, D._can_slide(model))
    c = b[keep].copy()
    c[-1, 0] = b[-1, 0]
    xy = c[:, 1:3]
    g = _ground(c)
    sp = np.sqrt((g * g).sum(1))
    mean = float(((np.diff(xy, axis=0) * np.column_stack([np.cos(c[:-1, 3]), np.sin(c[:-1, 3])])).sum(1)).sum())
    way = float(np.sqrt((np.diff(xy, axis=0) ** 2).sum(1)).sum())
    reverse = mean < (-0.5 if D._can_slide(model) else 0.0) * way
    moves = sp > max(1e-4, 0.02 * sp.max())
    if not piloted and (moves & ((c[:, 4] < 0.0) == reverse)).any():      # a last millimetre the other way is no direction to end in
        moves &= (c[:, 4] < 0.0) == reverse
    fast = np.nonzero(moves)[0]
    slides = "side" in model.axes
    r_min = 0.0 if piloted or slides else model.limits(0.0).r_min
    d0 = d1 = course = None
    if len(fast):
        course = g / np.maximum(sp, 1e-12)[:, None]
        if fast[0] > 0:                                        # hardly moving at an end: the direction it then takes
            course[:fast[0]] = course[fast[0]]
        for q in range(1, len(fast)):
            if fast[q] - fast[q - 1] > 1:
                course[fast[q - 1] + 1:fast[q]] = course[fast[q]]
        course[fast[-1] + 1:] = course[fast[-1]]
        d0, d1 = tuple(course[0]), tuple(course[-1])
    gap = 0.15 * D._of(model, "length") if piloted else 1.0
    if r_min > 0.0:
        gap = min(gap, 0.4 * r_min)                            # something small that turns tightly: points closer together
    ends = math.hypot(*(xy[-1] - xy[0]))
    if not piloted and 1e-9 < ends and way <= 2.0 * tol:           # a hand's width: a straight line – its bends are only rounding
        K, share = np.array([0, len(xy) - 1]), np.r_[0.0, np.cumsum(np.sqrt((np.diff(xy, axis=0) ** 2).sum(1)))]
        d0 = d1 = tuple((xy[-1] - xy[0]) / ends)

        def along(cv, _step):
            return share / share[-1] * cv.length
    else:
        K, along = path_points(xy, d0, d1, tol, r_min, min(gap, 0.45 * way), None if piloted else course)
    p = Piece(points=xy[K].copy(), start_dir=d0, end_dir=d1, reverse=bool(reverse), wait=float(b[0, 0] - a[i0, 0]),
              samples=_rebased(a[i0:j + 1]))
    cv = D.curve_of(p, model)
    s = along(cv, D.curve_step(model))
    s[-1] = cv.length
    top = model.limits(0.0).u_max
    v = sp.copy()
    little = max(D._of(model, "still"), 1e-3 * top)
    if v[0] <= little or (i > 0 and v[0] < 0.03 * top):
        v[0] = 0.0
    if v[-1] <= little or (j < len(a) - 1 and v[-1] < 0.03 * top):
        v[-1] = 0.0
    ks, kv = speed_keys(s, c[:, 0] - c[0, 0], v, top, max(ON_TIME, 0.01 * (c[-1, 0] - c[0, 0])) if piloted else ON_TIME,
                        most=model.limits(0.0).u_reverse if reverse else top)
    p.speed_keys = np.column_stack([cv.s_to_at(ks), kv])
    p.speed_keys[-1, 0] = p.last
    p.heading_keys = _heading(c, cv, s, p.reverse, model)
    cv.insert(ks)
    p.pull = PL.hardness(p, cv, model, PL.keys_speed(ks, kv, cv.ss)) if not piloted else None
    e = distances(cv, xy) if len(xy) < 400 else _far(cv, xy, s)
    return p, {"kind": "drive", "driven_m": round(way, 2), "seconds": round(float(c[-1, 0] - c[0, 0]), 2), "points": len(p.points),
               "speed_keys": len(ks), "heading_keys": 0 if p.heading_keys is None else len(p.heading_keys),
               "reverse": bool(reverse), "max_dev_mm": round(float(e.max()) * 1000, 1), "mean_dev_mm": round(float(e.mean()) * 1000, 1),
               "within_tolerance": bool(e.max() <= tol)}


def _far(cv, xy, s):
    """As ``distances`` for a long line: against the segments round every row's own place."""
    k = np.minimum(np.maximum(np.searchsorted(cv.ss, s) - 1, 0), len(cv.ss) - 2)
    best = np.full(len(xy), math.inf)
    for o in range(-3, 4):
        q = np.minimum(np.maximum(k + o, 0), len(cv.ss) - 2)
        A, B = cv.xy[q], cv.xy[q + 1] - cv.xy[q]
        P = xy - A
        f = np.minimum(np.maximum((P * B).sum(1) / np.maximum((B * B).sum(1), 1e-18), 0.0), 1.0)[:, None]
        e = P - f * B
        best = np.minimum(best, np.sqrt((e * e).sum(1)))
    return best


def _heading(c, cv, s, reverse, model):
    """Heading keys: only for a kind that slides, for a piloted one only where the driver used side, spin or hold (18.2).
    They keep their value through a standstill."""
    piloted = model.follows == "piloted"
    if piloted:
        used = (np.abs(c[:, COL["side"]]) > 0.05) | (np.abs(c[:, COL["spin"]]) > 0.05)
        slides = np.abs(c[:, 5]) > 0.3 * np.abs(c[:, 4])       # let go, she still slides sideways for a while
        for k in range(1, len(used)):
            used[k] = used[k] or (used[k - 1] and slides[k])
    else:
        used = np.ones(len(c), bool) if "side" in model.axes else np.zeros(len(c), bool)
    if not used.any():
        return None
    base = cv.heading(s) + (math.pi if reverse else 0.0)
    ho = np.unwrap(D.wrap(c[:, 3] - base))
    ho -= 2.0 * math.pi * round(float(np.median(ho[used])) / (2.0 * math.pi))
    ho = np.where(used, ho, 0.0)
    tol = math.radians(4.0) if piloted else HEADING_TOL
    if np.abs(ho).max() <= tol:
        return None
    k = lines(s, ho, tol)
    at = cv.s_to_at(s[k])
    return np.column_stack([at, ho[k]])[np.r_[np.diff(at) > 1e-9, True]]


# =====================================================================================================================
# a stretch driven again
# =====================================================================================================================

KEEP = 0.005                      # m: the part of an old path that stays, stays within this
JOIN_ANGLE = math.radians(20.0)


class _Old:
    """The old line of one piece, as rows: metres along its curve, place, direction of travel, speed, heading off it."""

    def __init__(self, p: Piece, model, at: float | None = None):
        self.p, self.cv = p, D.curve_of(p, model)
        if at is not None:                                     # the place it is cut at is a row of its own
            self.cv.insert([self.cv.at_to_s(at)])
        if p.samples is not None:
            a = p.samples
            i = int(np.searchsorted(a[:, 0], p.wait + 1e-6, side="right")) - 1 if p.wait > 0 else 0
            self.first, self.a = max(i, 0), a[max(i, 0):]
            g = _ground(self.a)
            self.v = np.sqrt((g * g).sum(1))
            near, s = 0.0, []
            for q in self.a[:, 1:3]:
                near = max(self.cv.locate(q, near, 5.0)[0], near)
                s.append(near)
            self.s, self.xy = np.array(s), self.a[:, 1:3]
            self.dir = self.cv.heading(self.s)
            self.ho = D.wrap(self.a[:, 3] - self.dir - (math.pi if p.reverse else 0.0))
        else:
            self.first, self.a = 0, None
            self.s, self.xy, self.dir = self.cv.ss, self.cv.xy, self.cv.dir
            k = p.speed_keys
            self.v = PL.keys_speed(self.cv.at_to_s(k[:, 0]), k[:, 1], self.s) if k is not None else \
                np.full(len(self.s), 0.6 * model.limits(0.0).u_max)
            self.ho = PL._heading_off(p, self.cv, self.s)

    def row(self, s: float) -> int:
        """The row nearest to ``s`` metres (the first of several on one spot)."""
        i = int(np.searchsorted(self.s, s))
        if i >= len(self.s):
            i = len(self.s) - 1
        if i > 0 and s - self.s[i - 1] < self.s[i] - s:
            i -= 1
        return int(np.searchsorted(self.s, self.s[i]))


def _stretch(old: _Old, i0: int, i1: int, model) -> Piece | None:
    """Rows ``i0`` … ``i1`` of an old piece as a piece of its own: its points and keys there, the same line within 5 mm; the
    recording of that stretch goes with it."""
    p, cv = old.p, old.cv
    s0, s1 = float(old.s[i0]), float(old.s[i1])
    if s1 - s0 < 0.02:
        return None
    k = np.nonzero((cv.ss > s0 + 1e-6) & (cv.ss < s1 - 1e-6))[0]
    S = np.r_[s0, cv.ss[k], s1]
    xy = np.vstack([old.xy[i0], cv.xy[k], old.xy[i1]])
    way = np.column_stack([np.cos(cv.heading([s0, s1])), np.sin(cv.heading([s0, s1]))])
    fp = _Path(xy, tuple(way[0]), tuple(way[1]), KEEP)
    near = min(0.1 * (s1 - s0), 0.5 * D._of(model, "length"))
    ks = cv.knot_s[(cv.knot_s > s0 + near) & (cv.knot_s < s1 - near)]
    K = np.unique(np.r_[0, np.minimum(np.searchsorted(S, ks), len(S) - 2), len(S) - 1])
    K = fp._refine(K, min(0.1, 0.2 * (s1 - s0)))
    if len(K) > len(ks) + 6:
        K = min(fp._prune(K), fp.points(), key=len)            # points close together and far apart: set out anew
    q = replace(p, points=xy[K].copy(), start_dir=tuple(way[0]), end_dir=tuple(way[1]), closed=False, samples=None,
                wait=p.wait if i0 == 0 else 0.0, speed_keys=None, heading_keys=None)
    cq = D.curve_of(q, model)
    stretch = cq.length / (s1 - s0)

    def keys(old_keys, value0, value1):
        o = cv.at_to_s(old_keys[:, 0])
        m = (o > s0 + 1e-3) & (o < s1 - 1e-3)
        s = np.r_[0.0, (o[m] - s0) * stretch, cq.length]
        return np.column_stack([cq.s_to_at(s), np.r_[value0, old_keys[m, 1], value1]])
    if p.speed_keys is not None or p.samples is not None:
        k0 = p.speed_keys if p.speed_keys is not None else np.zeros((0, 2))
        q.speed_keys = keys(k0, 0.0 if i0 == 0 and old.v[0] < 0.02 else old.v[i0], old.v[i1])
    else:                                                      # no speeds of its own: it runs on where it is cut
        cr = 0.6 * model.limits(0.0).u_max
        ends = [0.0 if i0 == 0 else cr, 0.0 if i1 == len(old.s) - 1 else cr]
        g = min(0.05 * (s1 - s0), 0.01)
        q.speed_keys = np.column_stack([cq.s_to_at([0.0, g, cq.length - g, cq.length]), [ends[0], cr, cr, ends[1]]])
    if p.heading_keys is not None:
        h = PL._heading_off(p, cv, np.array([s0, s1]))
        q.heading_keys = keys(p.heading_keys, h[0], h[1])
    if p.samples is not None:
        j0 = 0 if i0 == 0 else old.first + i0
        q.samples = _rebased(p.samples[j0:old.first + i1 + 1])
        q.wait = p.wait if i0 == 0 else 0.0
    return q


def _track_state(trk, k):
    i = min(int(k), len(trk) - 2)
    f = k - i

    def at(name):
        q = getattr(trk, name)
        return float(q[i] + (q[i + 1] - q[i]) * f)
    s = State(at("x"), at("y"), at("heading"), at("u"), at("v"), at("r"), at("t"))
    return s, Controls(at("go"), at("steer"), at("side"), at("spin"))


def _on_path(drive: Drive, i: int, at) -> Piece:
    p = D.piece_of(drive, i)
    if p.kind != "drive":
        raise ValueError("Pick a place on a path: this piece stands or turns on the spot.")
    if not 0.0 <= D.number(at, "That place is not on the path.") <= p.last:
        raise ValueError("That place is not on the path.")
    return p


def state_at(drive: Drive, model, i: int, at: float, track=None) -> tuple:
    """How it is when it passes ``at`` of piece ``i``: (``State``, ``Controls``) – place, heading (crab angle included), speeds
    and the model's own state. ``track`` = a plan of this drive, when there is one already (a ship's takes a while)."""
    p = _on_path(drive, i, at)
    old = _Old(p, model)
    s = float(old.cv.at_to_s(at))
    if p.samples is not None:
        r = old.a[old.row(s)]
        c = Controls(*(float(q) for q in r[COL["go"]:COL["spin"] + 1]))
        st = State(*(float(q) for q in r[1:7]))
    else:
        trk = track if track is not None else PL.plan(drive, model, 50.0)
        rows = np.nonzero(trk.piece == i)[0]
        x, y = old.cv.point(s)
        d = np.hypot(trk.x[rows] - x, trk.y[rows] - y) + 0.05 * np.abs(trk.s[rows] - s)
        k = rows[int(np.argmin(d))]
        best, kk = math.inf, float(k)
        for a in (k - 1, k):                                   # the nearest place between two frames
            if a < rows[0] or a + 1 > rows[-1]:
                continue
            ax, ay = trk.x[a], trk.y[a]
            bx, by = trk.x[a + 1] - ax, trk.y[a + 1] - ay
            n2 = bx * bx + by * by
            f = min(max(((x - ax) * bx + (y - ay) * by) / n2, 0.0), 1.0) if n2 > 1e-12 else 0.0
            e = math.hypot(ax + f * bx - x, ay + f * by - y)
            if e < best:
                best, kk = e, a + f
        st, c = _track_state(trk, kk)
    st = replace(st, t=0.0)
    return D.resume(model, st, c), c


def join_distance(model) -> float:
    """How far beside the old path a take may end and still go back onto it."""
    return max(1.5, (1.0 if model.follows == "piloted" else 0.5) * D._of(model, "length"))


def redrive(drive: Drive, model, i: int, at: float, samples, tol: float | None = None) -> tuple:
    """The take ``samples`` (recorded from ``state_at(drive, model, i, at)``) put into the drive at that place. Ends the take
    within ``join_distance`` of the old path and 20° of its direction, the old path goes on from there; else everything after
    the place is replaced. A take that never moves changes nothing. Returns (the new drive, {"changed", "rejoined", "why",
    "first", "last": the new pieces' numbers, "dropped": pieces that went}).

    What is kept, is kept: the old stretches keep their recordings, or their line within 5 mm."""
    p = _on_path(drive, i, at)
    take, _rep = fit(samples, model, tol)
    new = list(take.pieces)
    if not any(q.kind != "wait" for q in new):
        return drive, {"changed": False, "rejoined": False, "why": "The take never moved: nothing is changed."}
    while new[-1].kind == "wait":                              # it stood at the end: the old path goes on, or the drive ends
        tail = new.pop()
    old = _Old(p, model, at)
    c0 = old.row(float(old.cv.at_to_s(at)))
    out = list(drive.pieces[:i])
    head = _stretch(old, 0, c0, model)
    if head is not None:
        out.append(head)
    elif p.samples is not None and p.samples[old.first + c0, 0] - p.samples[0, 0] > 1e-3:      # the first centimetres took their time as well (0916b)
        out.append(Piece(points=old.xy[:1].copy(), kind="wait", seconds=float(p.samples[old.first + c0, 0] - p.samples[0, 0]),
                         samples=_rebased(p.samples[:old.first + c0 + 1])))
    elif p.wait > 0.0:
        out.append(Piece(points=old.xy[:1].copy(), kind="wait", seconds=p.wait))
    first = len(out)
    out += new
    join = _join(old, c0, new[-1], np.asarray(samples, float), model, tol)
    info = {"changed": True, "rejoined": join is not None, "first": first, "last": len(out) - 1}
    if join is None:
        if len(np.asarray(samples)) and take.pieces[-1].kind == "wait":
            out.append(tail)
        info["dropped"] = len(drive.pieces) - 1 - i
        info["why"] = "The take did not end on the old path in time to go on along it: the drive ends there now."
    else:
        out += [q for q in join[:2] if q is not None]
        out += drive.pieces[i + 1:]
        info["dropped"] = 0
        info["back_on_at_m"] = round(join[2], 2)
        info["why"] = "Back on the old path."
    d = replace(drive, pieces=out)
    D.check(d)
    return d, info


def _join(old: _Old, c0: int, last: Piece, a, model, tol):
    """From the take's end back onto the old line: (the join, the rest of the old piece, where) or None."""
    if last.kind != "drive" or last.reverse != old.p.reverse:
        return None
    end = a[-1]
    E = np.array(end[1:3])
    way = float(D.curve_of(last, model).dir[-1])
    ahead = old.s >= old.s[c0]
    d = np.hypot(old.xy[:, 0] - E[0], old.xy[:, 1] - E[1])
    turned = np.abs(D.wrap(old.dir - way))
    ok = ahead & (d <= join_distance(model)) & (turned <= JOIN_ANGLE)
    if not ok.any():
        return None
    k = int(np.argmin(np.where(ok, d, math.inf)))
    s_e, theta = float(old.s[k]), float(D.wrap(way - old.dir[k]))
    n = np.array([-math.sin(old.dir[k]), math.cos(old.dir[k])])
    e = float((E - old.xy[k]) @ n)
    past = float((E - old.xy[k]) @ np.array([n[1], -n[0]]))       # ahead of that row
    left = float(old.s[-1] - s_e)
    g = _ground(a[-1:])[0]
    v = float(math.hypot(g[0], g[1]))
    lim = model.limits(0.0)
    k_ok = 0.35 / lim.r_min if lim.r_min > 0 else 0.35 / max(0.5 * D._of(model, "length"), 1.0)
    if math.isfinite(lim.a_lat) and v > 0.1:
        k_ok = min(k_ok, 0.3 * lim.a_lat / (v * v))
    t = abs(math.tan(theta))
    L = max(0.5 * (4.0 * t / k_ok + math.sqrt((4.0 * t / k_ok) ** 2 + 24.0 * abs(e) / k_ok)), 0.5 * D._of(model, "length"), 1.0)
    if abs(e) < 0.02 and abs(theta) < math.radians(0.5):
        L = min(L, 2.0)
    slower = max(v * v - float(old.v[-1]) ** 2, 0.0) / (2.0 * max(lim.dec, 1e-6))      # m of way to brake down to the old end
    if left < max(L, slower):
        if left < 0.05:                                        # it ended where the old path ends
            same = math.hypot(e, past) <= D.tolerance(model) and abs(v - float(old.v[-1])) <= max(0.03 * lim.u_max, 0.05)
            return (None, None, s_e) if same else None
        if left < 0.7 * slower:                                # too fast to stop where the old path stops
            return None
        if left < 0.4 * L:
            return None
        L = left
    best = None
    for _try in range(6):                                      # longer until it can be steered and the speed can be reached
        got = _join_over(old, k, L, e, theta, E, way, end, v, last, model, tol)
        if got is not None:
            best = got
            if got[3] == "":
                break
        if L >= left - 1e-6:
            break
        L = min(1.6 * L, left)
    if best is None or best[3] == "tight":
        return None
    if best[3] == "speed" and best[1] is not None:             # still too slow for the recording there: it speeds up on the way
        best[1].samples = None
    return best[:3]


def _join_over(old: _Old, k: int, L: float, e, theta, E, way, end, v, last: Piece, model, tol):
    """The join over ``L`` metres from the old row ``k``: (the join, the rest, where, what is wrong with it: "", "tight", "speed")."""
    lim, s_e = model.limits(0.0), float(old.s[k])
    i1 = old.row(s_e + L)
    if old.s[-1] - old.s[i1] < 0.05 * L:
        i1 = len(old.s) - 1
    s1 = float(old.s[i1])
    L = s1 - s_e
    if L < 0.05:
        return None
    m = np.unique(np.r_[s_e, old.s[(old.s > s_e) & (old.s < s1)], np.linspace(s_e, s1, 41), s1])
    f = (m - s_e) / L
    base = np.column_stack([np.interp(m, old.s, old.xy[:, 0]), np.interp(m, old.s, old.xy[:, 1])])
    h = np.interp(m, old.s, old.dir)
    lat = e * (1 + 2 * f) * (1 - f) ** 2 + math.tan(theta) * L * f * (1 - f) ** 2
    xy = base + np.column_stack([-np.sin(h), np.cos(h)]) * lat[:, None]
    xy[0], xy[-1] = E, old.xy[i1]
    keep = np.r_[True, np.hypot(*np.diff(xy, axis=0).T) > 1e-4]
    keep[-1] = True
    if len(xy) > 2 and np.hypot(*(xy[-1] - xy[-2])) <= 1e-4:
        keep[-2] = False
    xy = xy[keep]
    d0, d1 = (math.cos(way), math.sin(way)), (math.cos(old.dir[i1]), math.sin(old.dir[i1]))
    K, _along = path_points(xy, d0, d1, 0.5 * (tol or D.tolerance(model)), 0.0, min(1.0, 0.3 * L))
    v1 = float(old.v[i1])
    if v <= D._of(model, "still"):
        v = 0.0
    if i1 == len(old.s) - 1 and v1 < 0.03 * lim.u_max:
        v1 = 0.0
    q = Piece(points=xy[K].copy(), start_dir=d0, end_dir=d1, reverse=old.p.reverse)
    if v == 0.0 and v1 == 0.0:
        q.speed_keys = np.array([(0.0, 0.0), (0.5 * q.last, min(0.3 * lim.u_max, 1.0)), (q.last, 0.0)])
    else:
        q.speed_keys = np.array([(0.0, v), (float(q.last), v1)])
    ho0 = float(D.wrap(end[3] - way - (math.pi if q.reverse else 0.0)))
    if D._can_slide(model) and "side" in model.axes and max(abs(ho0), abs(old.ho[i1])) > HEADING_TOL and \
            (model.follows != "piloted" or old.p.heading_keys is not None or last.heading_keys is not None):
        q.heading_keys = np.array([(0.0, ho0), (float(q.last), float(old.ho[i1]))])
    cv, bad = D.curve_of(q, model), ""
    if lim.r_min > 0:
        there = (old.cv.ss >= s_e) & (old.cv.ss <= s1)
        own = np.abs(PL.turn_of(old.p, old.cv, model)[there]).max() if there.any() else 0.0
        if np.abs(PL.turn_of(q, cv, model)).max() > max(D.TIGHT / lim.r_min, 1.05 * own):
            bad = "tight"
    if not bad and v1 > v and v1 * v1 - v * v > 2.2 * lim.acc * L:
        bad = "speed"
    return q, _stretch(old, i1, len(old.s) - 1, model), s1, bad


# =====================================================================================================================
# beside another
# =====================================================================================================================

def from_track(track, model, side: float = 0.0, delay: float = 0.0, tol: float | None = None) -> Drive:
    """A drive of ``model`` that goes where another one went (18.10): ``side`` metres to its left, ``delay`` seconds later – two
    in formation. It is worked out from the other's track once and can be edited like any other."""
    words = "The distance beside it and the delay are numbers, the delay 0 or more."
    side, delay = D.number(side, words), D.number(delay, words, 0.0)
    if len(track) < 2:
        raise ValueError("There is nothing to go beside: the other one does not move.")
    a = np.zeros((len(track), len(D.COLUMNS) + len(D.EXTRA)))
    ch, sh = np.cos(track.heading), np.sin(track.heading)
    a[:, 0] = track.t
    a[:, 1], a[:, 2], a[:, 3] = track.x - sh * side, track.y + ch * side, track.heading
    a[:, 4], a[:, 5], a[:, 6] = track.u - track.r * side, track.v, track.r
    a[:, COL["flow_x"]], a[:, COL["flow_y"]] = track.flow_x, track.flow_y
    if "side" in model.axes:
        a[:, COL["side"]] = track.side
    d, _rep = fit(a, model, tol)
    d.pieces = [replace(p, samples=None) for p in d.pieces]
    d.made = "drawn"
    if delay > 0.0 and d.pieces:
        d.pieces[0].wait += delay
    return d
