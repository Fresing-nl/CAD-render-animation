"""The bed of a modular transporter over uneven ground (task 0889c; no Blender): every arm finds its height, the bed stays as it was asked.

``level`` – for every frame the bed's plane from the ground under every wheel pair. It keeps the lean that was asked (level, as a rule) as long as
every pair reaches the ground within its stroke; when one cannot, the bed first goes up or down, then leans by the least that helps, and never more
than was allowed. What is still out of reach hangs, and ``Bed.said`` tells which line, where, and what lean it would take.
``dilated`` – a wheel is round: it is up on a plate's edge before its middle is there.
``linkage`` – how the arm, axle and cylinder of a pair stand for a bed that is so high above the ground there.
``Barge`` – a ship or barge goes down and leans as the lines come on: a box's own numbers, or not at all when its ballast keeps it level.

Metres, radians; a plane = height in the middle + ``a`` x + ``b`` y (x forward, y left). It looks right; it is no transport plan (``spmt.SAID``).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .vehicles import spmt

SPARE = 0.006                           # m of the stroke kept at each end when it leans to reach
MOST_LEAN = 8.0                         # degrees a bed may be let lean (the setting's end)
CALM = 0.6                              # s over which the bed's movements are softened
EMPTY_LEAN = 0.105                      # rad (6°): so much an empty one may lean along with the ground


@dataclass
class Bed:
    z: np.ndarray                       # (frames,) the bed's top in its middle
    a: np.ndarray                       # its slope lengthwise (+ = the front up) …
    b: np.ndarray                       # … and sideways (+ = the left up)
    pairs: np.ndarray                   # (frames, pairs) the bed's top above the ground there, as the pair stands (within its stroke)
    hangs: np.ndarray                   # (frames, pairs) m a pair does not reach the ground
    needs: np.ndarray                   # (frames,) rad the bed would have to lean for every pair to reach the ground
    said: list = field(default_factory=list)
    least: np.ndarray | None = None     # (frames,) between ``least`` and ``top`` every pair reaches the ground …
    top: np.ndarray | None = None
    want: np.ndarray | None = None      # … and where it would like to be


def dilated(ground, along, r: float) -> np.ndarray:
    """The height a round wheel stands at: ``ground`` (rows, wheels) under its middle, ``along`` (rows, wheels) the metres it has gone, falling or
    rising. A step up lifts it before its middle is there; a gap narrower than the wheel hardly lets it down."""
    g, s = np.asarray(ground, float), np.asarray(along, float)
    out = g.copy()
    if len(g) < 2:
        return out
    for i in range(g.shape[1]):
        if np.ptp(g[:, i]) < 1e-5:
            continue
        order = np.argsort(s[:, i], kind="stable")
        q, v = s[order, i], g[order, i]
        for u in (-.85, -.6, -.35, .35, .6, .85):
            out[:, i] = np.maximum(out[:, i], np.interp(s[:, i] + u * r, q, v) - r * (1 - math.sqrt(1 - u * u)))
    return out


def least_lean(P, d, room: float, most: int = 40) -> tuple:
    """The smallest slope (a, b) after which no two of the heights ``d`` differ by more than ``room``: |change| least with d_i - d_j - (P_i - P_j) . change
    <= room for all pairs. The two farthest apart are taken in turn until none is too far."""
    rows, x, best = [], np.zeros(2), (math.inf, None)
    for _ in range(most):
        f = d - P @ x
        i, j = int(np.argmax(f)), int(np.argmin(f))
        if f[i] - f[j] <= room + 1e-7:
            return float(x[0]), float(x[1])
        best = min(best, (float(f[i] - f[j]), (float(x[0]), float(x[1]))))
        rows.append((P[i, 0] - P[j, 0], P[i, 1] - P[j, 1], d[i] - d[j] - room))              # q . x >= c
        got = _nearest(rows)
        if got is None:
            break
        x = got
    return best[1]                                              # no lean helps them all: the one that helps most


def _nearest(rows):
    """The point nearest to 0 with q . x >= c for every row (2-D: one row holds it, or two), or None."""
    best, far = None, math.inf
    ok = lambda x: all(q0 * x[0] + q1 * x[1] >= c - 1e-9 * (1 + abs(c)) for q0, q1, c in rows)            # noqa: E731
    for q0, q1, c in rows:
        n = q0 * q0 + q1 * q1
        if n < 1e-12:
            return None
        x = (q0 * c / n, q1 * c / n)
        if math.hypot(*x) < far and ok(x):
            best, far = x, math.hypot(*x)
    for i, (a0, a1, c) in enumerate(rows):
        for b0, b1, d in rows[:i]:
            det = a0 * b1 - a1 * b0
            if abs(det) < 1e-9:
                continue
            x = ((c * b1 - a1 * d) / det, (a0 * d - c * b0) / det)
            if math.hypot(*x) < far and ok(x):
                best, far = x, math.hypot(*x)
    return None if best is None else np.array(best)


def soft(v, n: int) -> np.ndarray:
    """A running mean over 2 n + 1 frames, its ends kept."""
    v = np.asarray(v, float)
    n = min(n, (len(v) - 1) // 2)
    if n < 1 or np.ptp(v) < 1e-12:
        return v.copy()
    k = np.arange(len(v))
    w = np.minimum(np.minimum(k, len(v) - 1 - k), n)
    c = np.r_[0.0, np.cumsum(v)]
    return (c[k + w + 1] - c[k - w]) / (2 * w + 1)


def _far(v, w: int, most: bool) -> np.ndarray:
    """The highest (else the lowest) value within ``w`` frames before and after every one."""
    if w < 1:
        return v
    p = np.pad(v, w, mode="edge")
    q = np.lib.stride_tricks.sliding_window_view(p, 2 * w + 1)
    return q.max(1) if most else q.min(1)


def between(want, least, top, fps: float) -> np.ndarray:
    """A calm way near ``want`` that never goes under ``least`` nor over ``top`` (where ``top`` is lower than ``least``: at ``least``). It begins to
    rise or sink before an edge comes: the mean over a stretch of what holds for the whole stretch holds in its middle."""
    top = np.maximum(top, least)
    if ((want >= least - 1e-9) & (want <= top + 1e-9)).all():
        return np.clip(want, least, top)
    best = None
    for seconds in (2.5, 1.5, .8, .4, 0.0):
        w = int(round(seconds * fps / 2))
        lo, hi = _far(least, 2 * w, True), _far(top, 2 * w, False)
        z = np.clip(want, lo, np.maximum(lo, hi))
        off = _far((np.abs(z - want) > 1e-9).astype(float), 2 * w, True)      # (elsewhere it stays just as asked)
        f = soft(soft(_far(off, 2 * w, True), w), w)
        z = f * soft(soft(z, w), w) + (1 - f) * np.clip(want, least, top)
        z = np.clip(z, least, top)
        step = float(np.abs(np.diff(z)).max(initial=0.0))
        if best is None or step < .8 * best[0]:
            best = (step, z)
        if (lo <= hi + 1e-9).all():
            break
    return best[1]


def level(ground, places, low: float, high: float, height, lean=(0.0, 0.0), most=0.0, fps: float = 25.0, numbers=None, metres=None, shared=None, say: bool = True) -> Bed:
    """``ground`` (frames, pairs) under every pair, ``places`` (pairs, 2). ``height`` = the bed asked above the mean ground, ``lean`` = the slopes
    asked, ``most`` = the most it may lean in all when the ground asks for it (each a number or one a frame; what was asked is always allowed).
    ``shared`` = (want, least, top, needs) of two beds under one load (``together``)."""
    g, P = np.asarray(ground, float), np.asarray(places, float).reshape(-1, 2)
    n = len(g)
    full = lambda v: np.broadcast_to(np.asarray(v, float), (n,)).copy()                      # noqa: E731
    ask, a0, b0, cap = full(height), full(lean[0]), full(lean[1]), full(most)
    room = high - low - 2 * SPARE
    a, b, needs = a0.copy(), b0.copy(), np.hypot(a0, b0)
    f = g - a0[:, None] * P[:, 0] - b0[:, None] * P[:, 1]
    need = np.nonzero(np.ptp(f, axis=1) > room)[0]
    last = None
    for k in need.tolist():
        if last is None or np.abs(f[k] - last[0]).max() > 1e-6:
            last = (f[k], least_lean(P, f[k], room))
        da, db = last[1]
        needs[k] = math.hypot(a0[k] + da, b0[k] + db)
        top = max(cap[k], math.hypot(a0[k], b0[k]))
        if needs[k] > top + 1e-9:                               # as far that way as it may
            lo, hi = 0.0, 1.0
            for _ in range(30):
                m = .5 * (lo + hi)
                lo, hi = (m, hi) if math.hypot(a0[k] + m * da, b0[k] + m * db) <= top else (lo, m)
            da, db = lo * da, lo * db
        a[k], b[k] = a0[k] + da, b0[k] + db
    w = int(round(CALM * fps / 2))
    if len(need):
        a, b = a0 + soft(a - a0, w), b0 + soft(b - b0, w)
        f = g - a[:, None] * P[:, 0] - b[:, None] * P[:, 1]
    lo, hi = f.max(1) + low, f.min(1) + high                    # between these every pair reaches the ground
    want = soft(f.mean(1) + ask, w) if np.ptp(f.mean(1)) > 1e-6 else f.mean(1) + ask
    if shared is not None:
        z = np.maximum(np.minimum(between(*shared[:3], fps), np.maximum(lo, hi)), lo)
        needs = np.maximum(needs, shared[3])
    else:
        z = between(want, lo, hi, fps)
    up = z[:, None] - f
    hangs = np.maximum(up - high, 0.0)
    out = Bed(z, a, b, np.clip(up, low, high), hangs, needs, least=lo, top=hi, want=want)
    if say and hangs.max() > .004:
        first = math.degrees(math.atan(float(needs[hangs.max(1) > .004].max())))
        helps = None
        for deg in dict.fromkeys(min(math.ceil(first * q * 10) / 10, MOST_LEAN) for q in (1.0, 1.25, 1.6, 2.2, 9e9)):
            if shared is not None or math.radians(deg) > 0 and level(g, P, low, high, height, lean, math.tan(math.radians(deg)), fps, say=False).hangs.max() <= .004:
                helps = deg
                break
        out.said = _say(out, numbers, metres, helps)
    return out


def together(one: Bed, two: Bed, apart: float, slope, most, fps: float) -> tuple:
    """Two beds under one long load, their middles ``apart`` metres, the first one ahead: what each gets as ``shared`` so the load keeps the slope asked
    (``slope``), and leans more only as far as it may (``most``) when one of the two cannot reach;
    and by how much more both lean."""
    n = len(one.z)
    slope, most = (np.broadcast_to(np.asarray(v, float), (n,)) for v in (slope, most))
    o = .5 * apart * slope
    # the lead's and the other's bounds, seen from the middle between them
    l1, t1, l2, t2 = one.least - o, one.top - o, two.least + o, two.top + o
    gap = np.where(l1 > t2, l1 - t2, np.where(l2 > t1, t1 - l2, 0.0))                          # + = the front one has to stand higher
    w = int(round(fps))
    reach = np.where(np.abs(gap) > 1e-9, gap + np.sign(gap) * 2 * SPARE, 0.0)
    wide = np.where(_far(reach, w, True) > -_far(reach, w, False), _far(reach, w, True), _far(reach, w, False))
    more = soft(np.clip(wide / apart, -np.maximum(most - np.abs(slope), 0.0), np.maximum(most - np.abs(slope), 0.0)), w)
    e = .5 * apart * more
    least, top = np.maximum(l1 - e, l2 + e), np.minimum(t1 - e, t2 + e)
    want = .5 * (one.want + two.want)
    z = between(want, least, top, fps)
    needs = np.where(np.abs(gap) > 1e-9, np.abs(slope) + np.abs(gap) / apart, 0.0)
    free = np.full(n, -np.inf), np.full(n, np.inf)
    return (z + o + e, *free, needs), (z - o - e, *free, needs), more


def _say(bed: Bed, numbers, metres, helps) -> list:
    bad = bed.hangs.max(1) > .004
    from . import drive as D
    k = int(np.argmax(bad))
    i = int(np.argmax(bed.hangs[k]))
    who = f"line {numbers[i]}" if numbers is not None else f"pair {i + 1}"
    where = f" at {D.length_text(float(metres[k]))}" if metres is not None else ""
    return [f"{who} runs out of stroke{where} and hangs up to {1000 * float(bed.hangs.max()):.0f} mm over the ground: "
            + (f"let the bed lean up to {helps:g}°, or take a gentler ramp" if helps else "leaning does not help there; take a gentler ramp")]


# ------------------------------------------------------------------------------------------------- one pair's parts

def linkage(t: spmt.Type, height, drawn: float, pivots: dict) -> dict:
    """How the parts of a pair stand with the bed ``height`` (any shape) above the ground there, for shapes drawn at ``drawn``: radians about the
    pair's own left (+ = the front goes down): ``arm``, ``barrel``, ``rod`` (on the arm), and ``x`` = the axle before the turntable's axis.
    ``pivots``: "up" = the cylinder's upper eye, "lo" = its lower one, "hinge" – (x, z) from the turntable's middle on the bed's top, as drawn."""
    h = np.asarray(height, float)
    down = np.clip(h - t.r - t.hinge, -t.arm, t.arm)
    was = np.clip(drawn - t.r - t.hinge, -t.arm, t.arm)
    arm = -(np.arcsin(down / t.arm) - math.asin(was / t.arm))
    # the arm points backwards and down from its hinge: more down = it turns the other way
    x = t.ahead - np.sqrt(t.arm ** 2 - down ** 2)
    (ux, uz), (lx, lz), (hx, hz) = pivots["up"], pivots["lo"], pivots["hinge"]
    c, s = np.cos(arm), np.sin(arm)
    ex, ez = hx + c * (lx - hx) + s * (lz - hz), hz - s * (lx - hx) + c * (lz - hz)          # about +y
    aim = _wrap(np.arctan2(ez - uz, ex - ux) - math.atan2(lz - uz, lx - ux))
    return {"arm": arm, "barrel": -aim, "rod": -aim - arm, "x": x}


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


# ------------------------------------------------------------------------------------------------- it floats

@dataclass
class Barge:
    """A box that floats. ``gives`` = m it goes down in its middle with the whole transporter on it (0 = ballast keeps it where it is).
    ``long``, ``wide`` = its size, ``slow`` = s until it has settled."""
    long: float
    wide: float
    gives: float = 0.0
    slow: float = 4.0

    def settle(self, share, at, fps: float) -> tuple:
        """(down, slope lengthwise, slope sideways) a frame for the ``share`` (0 … 1) of the weight that is on it, its middle ``at`` (frames, 2) from
        the barge's. A box floats so: sinks by the weight, leans by twelve times its lever over its length squared."""
        w, at = np.asarray(share, float) * self.gives, np.asarray(at, float)
        want = np.stack([-w, -12.0 * w * at[:, 0] / self.long ** 2, -12.0 * w * at[:, 1] / self.wide ** 2], -1)
        out, now, k = np.empty_like(want), want[0].copy(), 1.0 - math.exp(-1.0 / max(self.slow * fps / 3.0, 1e-6))
        for i, v in enumerate(want):
            now = now + (v - now) * k
            out[i] = now
        return out[:, 0], out[:, 1], out[:, 2]
