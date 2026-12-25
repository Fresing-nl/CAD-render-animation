"""The way into a place: forwards and backwards with as few changes as needed, clear of everything, over ramps (task 0895a).

No Blender; ``core/park_plan.py`` uses it. A way is a start and **segments** (bend 1/m, metres; metres below 0 = backwards) – arcs and straights.

- ``words`` – every shortest way between two places without anything in between (Reeds and Shepp's 48 forms), for many places at once.
- ``World`` – the edges a vehicle must stay clear of, sorted by height: its body, its mirrors, its wheels. ``hits`` tests many poses at once,
  ``hits_high`` with heights and slopes, in slices along the vehicle (decks one above the other).
- ``find`` – the search: from the place outwards in small arcs, with a direct way tried from every step. Counts its steps, never the
  clock: the same question always gets the same answer.
- ``ease`` – the bends drawn in and out steadily, so that nobody has to stop to turn the wheel. ``Ramp`` – nose, tail and belly at a bend.
"""

from __future__ import annotations

import heapq
import math

import numpy as np

PI, TAU = math.pi, 2.0 * math.pi
CHANGE = 5.0                      # m of way a change between forwards and backwards is worth
BACK = 1.35                       # a metre backwards is worth this many forwards
REVERSED = 8.0                    # m driven backwards without a look at whether there is something better
IN, OUT = (1.0, BACK), (BACK, 1.0)    # what a metre (forwards, backwards) is worth: a way out is planned from its end, time running back
WHEEL = 0.03                      # m: a wheel rolls over anything lower
SLICE = 0.10                      # m: a vehicle's slices on a deck (a slice is as high as its highest point: coarser ones make a windscreen 0.2 m too thick)
CHECK = 0.05                      # m between the poses of the last check


def m2pi(a):
    return PI - np.remainder(PI - a, TAU)


# =====================================================================================================================
# arcs and straights
# =====================================================================================================================

def move(x, y, h, k, d):
    """Where one is after ``d`` metres with bend ``k`` (arrays or numbers)."""
    h1 = h + k * d
    straight = np.abs(k) < 1e-9
    kk = np.where(straight, 1.0, k)
    return (np.where(straight, x + d * np.cos(h), x + (np.sin(h1) - np.sin(h)) / kk),
            np.where(straight, y + d * np.sin(h), y - (np.cos(h1) - np.cos(h)) / kk), h1)


def trace(pose, segs, step: float = 0.25) -> np.ndarray:
    """The poses along segments: rows (x, y, heading, bend, gear, metres driven, segment); both ends of each segment are there."""
    x, y, h = pose[:3]
    out, s0 = [], 0.0
    for i, (k, d) in enumerate((q[0], q[1]) for q in segs):
        if abs(d) < 1e-9:
            continue
        n = max(1, math.ceil(abs(d) / step - 1e-9))
        t = d * np.arange(0 if not out else 1, n + 1) / n
        X, Y, H = move(x, y, h, k, t)
        m = len(t)
        out.append(np.column_stack([X, Y, H, np.full(m, k), np.full(m, math.copysign(1.0, d)), s0 + np.abs(t), np.full(m, i)]))
        x, y, h = (float(q) for q in move(x, y, h, k, d))
        s0 += abs(d)
    return np.vstack(out) if out else np.array([[x, y, h, 0.0, 1.0, 0.0, 0.0]])


def end_of(pose, segs) -> tuple:
    x, y, h = pose[:3]
    for q in segs:
        x, y, h = (float(v) for v in move(x, y, h, q[0], q[1]))
    return x, y, h


def cost(segs, per=IN) -> float:
    """What a way is worth: its metres, more for backwards, and its changes."""
    c, g = 0.0, 0
    for q in segs:
        if abs(q[1]) < 1e-6:
            continue
        s = 1 if q[1] > 0 else -1
        c += abs(q[1]) * per[s < 0] + (CHANGE if g and s != g else 0.0)
        g = s
    return c


def changes(segs) -> int:
    g = [q[1] > 0 for q in segs if abs(q[1]) > 1e-6]
    return sum(a != b for a, b in zip(g, g[1:]))


# =====================================================================================================================
# the shortest ways (J. A. Reeds, L. A. Shepp, "Optimal paths for a car that goes both forwards and backwards", 1990)
# =====================================================================================================================

def _polar(x, y):
    return np.hypot(x, y), np.arctan2(y, x)


def _lsl(x, y, p):
    u, t = _polar(x - np.sin(p), y - 1.0 + np.cos(p))
    v = m2pi(p - t)
    return (t, u, v), (t >= 0) & (v >= 0)


def _lsr(x, y, p):
    u1, t1 = _polar(x + np.sin(p), y - 1.0 - np.cos(p))
    u = np.sqrt(np.maximum(u1 * u1 - 4.0, 0.0))
    t = m2pi(t1 + np.arctan2(2.0, u))
    v = m2pi(t - p)
    return (t, u, v), (u1 >= 2.0) & (t >= 0) & (v >= 0)


def _lrl(x, y, p):
    u1, th = _polar(x - np.sin(p), y - 1.0 + np.cos(p))
    u = -2.0 * np.arcsin(np.minimum(u1 / 4.0, 1.0))
    t = m2pi(th + 0.5 * u + PI)
    v = m2pi(p - t + u)
    return (t, u, v), (u1 <= 4.0) & (t >= 0) & (u <= 0)


def _tau(u, v, xi, eta, p):
    d = m2pi(u - v)
    a, b = np.sin(u) - np.sin(d), np.cos(u) - np.cos(d) - 1.0
    t1 = np.arctan2(eta * a - xi * b, xi * a + eta * b)
    t2 = 2.0 * (np.cos(d) - np.cos(v) - np.cos(u)) + 3.0
    tau = np.where(t2 < 0, m2pi(t1 + PI), m2pi(t1))
    return tau, m2pi(tau - u + v - p)


def _lrlr1(x, y, p):
    xi, eta = x + np.sin(p), y - 1.0 - np.cos(p)
    rho = 0.25 * (2.0 + np.hypot(xi, eta))
    u = np.arccos(np.minimum(rho, 1.0))
    t, v = _tau(u, -u, xi, eta, p)
    return (t, u, -u, v), (rho <= 1.0) & (t >= 0) & (v <= 0)


def _lrlr2(x, y, p):
    xi, eta = x + np.sin(p), y - 1.0 - np.cos(p)
    rho = (20.0 - xi * xi - eta * eta) / 16.0
    u = -np.arccos(np.clip(rho, 0.0, 1.0))
    t, v = _tau(u, u, xi, eta, p)
    return (t, u, u, v), (rho >= 0.0) & (rho <= 1.0) & (t >= 0) & (v >= 0)


def _lrsl(x, y, p):
    rho, th = _polar(x - np.sin(p), y - 1.0 + np.cos(p))
    r = np.sqrt(np.maximum(rho * rho - 4.0, 0.0))
    t = m2pi(th + np.arctan2(r, -2.0))
    v = m2pi(p - PI / 2 - t)
    return (t, np.full_like(t, -PI / 2), 2.0 - r, v), (rho >= 2.0) & (t >= 0) & (2.0 - r <= 0) & (v <= 0)


def _lrsr(x, y, p):
    rho, th = _polar(-(y - 1.0 - np.cos(p)), x + np.sin(p))
    v = m2pi(th + PI / 2 - p)
    return (th, np.full_like(th, -PI / 2), 2.0 - rho, v), (rho >= 2.0) & (th >= 0) & (v <= 0)


def _lrslr(x, y, p):
    xi, eta = x + np.sin(p), y - 1.0 - np.cos(p)
    rho = np.hypot(xi, eta)
    u = 4.0 - np.sqrt(np.maximum(rho * rho - 4.0, 0.0))
    t = m2pi(np.arctan2((4.0 - u) * xi - 2.0 * eta, -2.0 * xi + (u - 4.0) * eta))
    v = m2pi(t - p)
    h = np.full_like(t, -PI / 2)
    return (t, h, u, h, v), (rho >= 2.0) & (u <= 0) & (t >= 0) & (v >= 0)


_FORMS = ((_lsl, (1, 0, 1), False), (_lsr, (1, 0, -1), False), (_lrl, (1, -1, 1), True), (_lrlr1, (1, -1, 1, -1), False),
          (_lrlr2, (1, -1, 1, -1), False), (_lrsl, (1, -1, 0, 1), True), (_lrsr, (1, -1, 0, -1), True), (_lrslr, (1, -1, 0, 1, -1), False))


def _signs() -> tuple:
    out = []
    for _f, turn, both in _FORMS:
        for back in ((False, True) if both else (False,)):
            q = turn[::-1] if back else turn
            for flip, mirror in ((0, 0), (1, 0), (0, 1), (1, 1)):
                out.append([(-a if mirror else a) for a in q] + [0] * (5 - len(q)))
    return np.array(out, float)


TURN = _signs()                   # forms x 5: +1 left, 0 straight, -1 right


def words(dx, dy, dh) -> np.ndarray:
    """For n places (ahead, left, turned; in turning radii) every form's five lengths, + forwards: (forms x n x 5), nan where there is none."""
    x, y, p = (np.atleast_1d(np.asarray(q, float)) for q in (dx, dy, dh))
    n = len(x)
    p = m2pi(p)
    c, s = np.cos(p), np.sin(p)
    xb, yb = x * c + y * s, x * s - y * c
    # the four mirror pictures at once
    X, Y, P = np.concatenate([x, -x, x, -x]), np.concatenate([y, y, -y, -y]), np.concatenate([p, -p, -p, p])
    XB, YB = np.concatenate([xb, -xb, xb, -xb]), np.concatenate([yb, yb, -yb, -yb])
    sign = np.repeat([1.0, -1.0, 1.0, -1.0], n)
    out = np.full((len(TURN), n, 5), np.nan)
    row = 0
    for f, _turn, both in _FORMS:
        for back in ((False, True) if both else (False,)):
            seg, ok = f(XB, YB, P) if back else f(X, Y, P)
            seg = seg[::-1] if back else seg
            a = np.zeros((4 * n, 5))
            for j, q in enumerate(seg):
                a[:, j] = q * sign
            a[~ok] = np.nan
            out[row:row + 4] = a.reshape(4, n, 5)
            row += 4
    return out


def worth(w: np.ndarray, r: float, per=IN) -> np.ndarray:
    """What each form costs (forms x n), as ``cost``; inf where there is none."""
    a = np.abs(w)
    g = np.where(a > 1e-6, np.sign(w), 0.0)
    for j in range(1, 5):                                         # a piece of nothing goes the way of the one before
        g[..., j] = np.where(g[..., j] == 0.0, g[..., j - 1], g[..., j])
    ch = ((g[..., 1:] * g[..., :-1]) < 0).sum(-1)
    c = r * np.where(w >= 0, per[0] * a, per[1] * a).sum(-1) + CHANGE * ch
    return np.where(np.isfinite(c), c, np.inf)


def relative(a, b):
    """Places ``b`` seen from places ``a`` (both n x 3)."""
    c, s = np.cos(a[:, 2]), np.sin(a[:, 2])
    x, y = b[:, 0] - a[:, 0], b[:, 1] - a[:, 1]
    return c * x + s * y, c * y - s * x, b[:, 2] - a[:, 2]


def segments(w, form: int, r: float) -> list:
    return [(float(TURN[form, j]) / r, float(w[j]) * r) for j in range(5) if abs(w[j]) * r > 1e-6]


# =====================================================================================================================
# what is in the way
# =====================================================================================================================

def edges_of(outline) -> np.ndarray:
    p = np.asarray(outline, float)[:, :2]
    return np.hstack([p, np.roll(p, -1, axis=0)])


def ribs(outline, apart: float = 1.0) -> np.ndarray:
    """Lines across the inside of an outline, so that what lies wholly inside it touches one."""
    p = np.asarray(outline, float)[:, :2]
    d = np.roll(p, -1, axis=0) - p
    k = int(np.argmax(np.hypot(d[:, 0], d[:, 1])))
    u = d[k] / math.hypot(*d[k])
    a, b = p @ u, p @ np.array([-u[1], u[0]])                     # along its longest side, and across that
    lo, hi = float(b.min()), float(b.max())
    n = max(1, math.ceil((hi - lo) / apart) - 1)
    out = []
    for y in lo + (hi - lo) * (np.arange(1, n + 1) / (n + 1)):
        a2, b2 = np.roll(a, -1), np.roll(b, -1)
        on = (b > y) != (b2 > y)
        x = np.sort(a[on] + (y - b[on]) / (b2[on] - b[on]) * (a2[on] - a[on]))
        out += [(x0 * u[0] - y * u[1], x0 * u[1] + y * u[0], x1 * u[0] - y * u[1], x1 * u[1] + y * u[0]) for x0, x1 in zip(x[::2], x[1::2])]
    return np.array(out).reshape(-1, 4)


def rect(pose, x0, x1, w) -> np.ndarray:
    """The corners of a rectangle on a vehicle: from ``x0`` to ``x1`` ahead, ``w`` to each side."""
    c, s = math.cos(pose[2]), math.sin(pose[2])
    return np.array([(pose[0] + c * a - s * b, pose[1] + s * a + c * b) for a, b in ((x0, -w), (x1, -w), (x1, w), (x0, w))])


def inside(poly, x, y) -> np.ndarray:
    """Which points lie in an outline."""
    e = edges_of(poly)
    x, y = np.atleast_1d(np.asarray(x, float))[:, None], np.atleast_1d(np.asarray(y, float))[:, None]
    up = (e[:, 1] > y) != (e[:, 3] > y)
    dy = np.where(np.abs(e[:, 3] - e[:, 1]) < 1e-15, 1e-15, e[:, 3] - e[:, 1])
    return ((up & (x < e[:, 0] + (y - e[:, 1]) / dy * (e[:, 2] - e[:, 0]))).sum(1) % 2).astype(bool)


def border(floors) -> np.ndarray:
    """The edge of several floors together: where two of them meet there is none."""
    polys = [np.asarray(f, float)[:, :2] for f in floors]
    out = []
    for i, p in enumerate(polys):
        for a, b in zip(p, np.roll(p, -1, axis=0)):
            d = b - a
            n = math.hypot(*d)
            if n < 1e-9:
                continue
            cuts = [0.0, 1.0]
            for j, q in enumerate(polys):
                if j == i:
                    continue
                for c, e in zip(q, np.roll(q, -1, axis=0)):
                    g = e - c
                    det = d[0] * g[1] - d[1] * g[0]
                    if abs(det) > 1e-9 * n * max(math.hypot(*g), 1e-9):
                        t = ((c[0] - a[0]) * g[1] - (c[1] - a[1]) * g[0]) / det
                        u = ((c[0] - a[0]) * d[1] - (c[1] - a[1]) * d[0]) / det
                        if 0 < t < 1 and -1e-9 <= u <= 1 + 1e-9:
                            cuts.append(t)
                    else:
                        cuts += [t for t in (float(np.dot(c - a, d)) / n ** 2, float(np.dot(e - a, d)) / n ** 2) if 0 < t < 1]
            cuts = sorted(cuts)
            nx, ny = -d[1] / n * 1e-3, d[0] / n * 1e-3
            for t0, t1 in zip(cuts, cuts[1:]):
                if t1 - t0 < 1e-6:
                    continue
                m = a + 0.5 * (t0 + t1) * d
                sides = [any(bool(inside(q, m[0] + s * nx, m[1] + s * ny)[0]) for q in polys) for s in (1, -1)]
                if sides[0] != sides[1]:
                    out.append((*(a + t0 * d), *(a + t1 * d)))
    return np.array(out).reshape(-1, 4)


def overlap(poses, edges, x0, x1, w, margin: float) -> np.ndarray:
    """Which edges touch the rectangle (``margin`` wider all round) at which poses: (poses x edges)."""
    x0, x1, w = x0 - margin, x1 + margin, w + margin
    c, s = np.cos(poses[:, 2])[:, None], np.sin(poses[:, 2])[:, None]
    px, py = poses[:, 0][:, None], poses[:, 1][:, None]
    ax, ay, bx, by = edges[:, 0] - px, edges[:, 1] - py, edges[:, 2] - px, edges[:, 3] - py
    mx = 0.5 * (x0 + x1)
    ax, ay, bx, by = c * ax + s * ay - mx, c * ay - s * ax, c * bx + s * by - mx, c * by - s * bx
    hx = 0.5 * (x1 - x0)
    dx, dy = bx - ax, by - ay
    return ((np.minimum(ax, bx) < hx) & (np.maximum(ax, bx) > -hx) & (np.minimum(ay, by) < w) & (np.maximum(ay, by) > -w)
            & (np.abs(dx * ay - dy * ax) < hx * np.abs(dy) + w * np.abs(dx)))


class Things:
    """Edges with what they belong to and from which height to which (planes: at the edge's middle, and how they lean)."""

    def __init__(self):
        self.e, self.lo, self.hi, self.who = [], [], [], []
        self._done = None

    def add(self, corners, lo, hi, who: str, full: bool = False) -> None:
        """An outline (n x 2); ``lo``, ``hi`` = (height at (0, 0), per metre x, per metre y). ``full``: big enough for a vehicle to lie inside it."""
        e = edges_of(corners)
        if full:
            e = np.vstack([e, ribs(corners)])
        self.e.append(e)
        self.lo.append(np.tile(lo, (len(e), 1)))
        self.hi.append(np.tile(hi, (len(e), 1)))
        self.who += [who] * len(e)
        self._done = None

    def add_edges(self, e, lo, hi, who: str) -> None:
        if len(e):
            self.e.append(np.asarray(e, float))
            self.lo.append(np.tile((lo, 0.0, 0.0), (len(e), 1)))
            self.hi.append(np.tile((hi, 0.0, 0.0), (len(e), 1)))
            self.who += [who] * len(e)
            self._done = None

    def arrays(self) -> tuple:
        if self._done is None:
            if self.e:
                e, lo, hi = np.vstack(self.e), np.vstack(self.lo), np.vstack(self.hi)
            else:
                e, lo, hi = np.zeros((0, 4)), np.zeros((0, 3)), np.zeros((0, 3))
            self._done = e, lo, hi, np.array(self.who, dtype=object)
        return self._done


def _at(plane, x, y):
    return plane[:, 0] + plane[:, 1] * x + plane[:, 2] * y


class World:
    """All that one vehicle must stay clear of on a floor at height ``z``: the edges its body, its mirrors and its wheels can touch."""

    def __init__(self, v, things, z: float = 0.0):
        self.v, self.z = v, z
        a, b = v.model.ends
        low = min(v.clear, v.nose, v.tail)
        self.boxes = [(-b, a, v.width / 2, z + low, z + v.height, 1.0)]
        m = v.mirror_box()
        if m:
            self.boxes.append((m[0], m[1], m[2], z + m[3], z + m[4], 1.0))
        r, f, w = v.wheels
        self.boxes.append((r, f, w, z + WHEEL, z + low, 0.3))
        self.sets = [[] for _ in self.boxes]
        for t in things:
            self.add(t)
        self.radius = math.hypot(max(a, b), v.width / 2 + 0.3)

    def add(self, t: Things) -> None:
        e, lo, hi, who = t.arrays()
        if not len(e):
            return
        l1, l2 = _at(lo, e[:, 0], e[:, 1]), _at(lo, e[:, 2], e[:, 3])
        h1, h2 = _at(hi, e[:, 0], e[:, 1]), _at(hi, e[:, 2], e[:, 3])
        for (_x0, _x1, _w, z0, z1, _k), s in zip(self.boxes, self.sets):
            on = (np.minimum(l1, l2) < z1) & (np.maximum(h1, h2) > z0)
            if on.any():
                s.append((e[on], who[on]))
        self._flat = None

    _flat = None

    def _arrays(self):
        if self._flat is None:
            self._flat = [(np.vstack([q[0] for q in s]), np.concatenate([q[1] for q in s])) if s else (np.zeros((0, 4)), np.zeros(0, object))
                          for s in self.sets]
            self._bounds = [(np.minimum(e[:, 0], e[:, 2]), np.maximum(e[:, 0], e[:, 2]), np.minimum(e[:, 1], e[:, 3]),
                             np.maximum(e[:, 1], e[:, 3])) for e, _w in self._flat]
        return self._flat

    def _near(self, poses, i, margin):
        e, who = self._arrays()[i]
        if not len(e):
            return e, who
        x0, x1, y0, y1 = self._bounds[i]
        r = self.radius + margin
        on = ((x1 > poses[:, 0].min() - r) & (x0 < poses[:, 0].max() + r) & (y1 > poses[:, 1].min() - r) & (y0 < poses[:, 1].max() + r))
        return e[on], who[on]

    def hits(self, poses, margin: float) -> np.ndarray:
        """Which of the poses (n x 3) touch something."""
        bad = np.zeros(len(poses), bool)
        for i, (x0, x1, w, _a, _b, k) in enumerate(self.boxes):
            e, _who = self._near(poses, i, margin)
            if len(e):
                bad |= overlap(poses, e, x0, x1, w, k * margin).any(1)
        return bad

    def clear(self, poses, margin: float) -> bool:
        """Nothing touched on the whole way, looked at in stretches."""
        n = len(poses)
        for i in range(0, n, 48):
            if self.hits(poses[i:i + 48], margin).any():
                return False
        return True

    def names(self, poses, margin: float) -> list:
        """What the poses touch, the first one first."""
        out = []
        for i, (x0, x1, w, _a, _b, k) in enumerate(self.boxes):
            e, who = self._near(poses, i, margin)
            if len(e):
                hit = overlap(poses, e, x0, x1, w, k * margin)
                if hit.any():
                    first = np.where(hit.any(0), hit.argmax(0), len(poses))
                    out += [(int(first[j]), who[j]) for j in np.nonzero(first < len(poses))[0]]
        return list(dict.fromkeys(q[1] for q in sorted(out, key=lambda q: (q[0], str(q[1])))))

    def room(self, pose, most: float) -> float:
        """How far a pose is from everything (m), at most ``most``; below 0: it touches."""
        p = np.array([pose[:3]], float)
        if self.hits(p, 0.0)[0]:
            return -1.0
        if not self.hits(p, most)[0]:
            return most
        a, b = 0.0, most
        for _ in range(8):
            m = 0.5 * (a + b)
            a, b = (a, m) if self.hits(p, m)[0] else (m, b)
        return a


def slices(v) -> np.ndarray:
    """A vehicle in slices from tail to nose: rows (from, to, half the width, underside, top) round the reference point, on level ground."""
    a, b = v.model.ends
    n = max(2, round((a + b) / SLICE))
    x = np.linspace(-b, a, n + 1)
    lo = np.minimum(v.under(x[:-1]), v.under(x[1:]))
    hi = np.maximum(v.over(x[:-1]), v.over(x[1:]))
    out = np.column_stack([x[:-1], x[1:], np.full(n, v.width / 2), lo, hi])
    m = v.mirror_box()
    return np.vstack([out, m]) if m else out


def hits_high(sl, poses, things, margin: float, up: float = 0.03) -> list:
    """What slices of a vehicle touch at poses (x, y, z, heading, pitch): names, the first touched first. ``up`` = kept above and below."""
    e, lo, hi, who = things.arrays()
    out = {}
    if not len(e) or not len(poses):
        return []
    r = float(np.abs(sl[:, :2]).max()) + float(sl[:, 2].max()) + margin
    ex0, ex1 = np.minimum(e[:, 0], e[:, 2]), np.maximum(e[:, 0], e[:, 2])
    ey0, ey1 = np.minimum(e[:, 1], e[:, 3]), np.maximum(e[:, 1], e[:, 3])
    x0, x1, w = float(sl[:, 0].min()), float(sl[:, 1].max()), float(sl[:, 2].max())
    down, top = float(sl[:, 3].min()), float(sl[:, 4].max())
    for at in range(0, len(poses), 24):                           # in stretches: only what is near, and only where the whole box touches
        p = poses[at:at + 24]
        on = np.nonzero((ex1 > p[:, 0].min() - r) & (ex0 < p[:, 0].max() + r) & (ey1 > p[:, 1].min() - r) & (ey0 < p[:, 1].max() + r))[0]
        if not len(on):
            continue
        flat = np.column_stack([p[:, 0], p[:, 1], p[:, 3]])
        lean = r * float(np.abs(np.sin(p[:, 4])).max()) + r * float(np.abs(np.hypot(lo[on, 1], lo[on, 2])).max())
        lean += r * float(np.abs(np.hypot(hi[on, 1], hi[on, 2])).max())
        l = lo[on, 0] + np.outer(p[:, 0], lo[on, 1]) + np.outer(p[:, 1], lo[on, 2])
        h = hi[on, 0] + np.outer(p[:, 0], hi[on, 1]) + np.outer(p[:, 1], hi[on, 2])
        near = (l < (p[:, 2] + top + up + lean)[:, None]) & (h > (p[:, 2] + down - up - lean)[:, None])
        keep = (near & overlap(flat, e[on], x0, x1, w, margin)).any(0)
        on = on[keep]
        if len(on):
            _hits_high(sl, p, flat, e[on], lo[on], hi[on], who[on], margin, up, at, out)
    return [q for q, _k in sorted(out.items(), key=lambda q: (q[1], str(q[0])))]


def _hits_high(sl, poses, flat, e, lo, hi, who, margin, up, at, out) -> None:
    for x0, x1, w, z0, z1 in sl:
        cp = np.cos(poses[:, 4])
        m = 0.5 * (x0 + x1)
        z = poses[:, 2] + m * np.sin(poses[:, 4])
        cx, cy = poses[:, 0] + m * cp * np.cos(poses[:, 3]), poses[:, 1] + m * cp * np.sin(poses[:, 3])
        l = lo[:, 0] + np.outer(cx, lo[:, 1]) + np.outer(cy, lo[:, 2])
        h = hi[:, 0] + np.outer(cx, hi[:, 1]) + np.outer(cy, hi[:, 2])
        high = (l < (z + z1 + up)[:, None]) & (h > (z + z0 - min(up, 0.02))[:, None])
        if not high.any():
            continue
        hit = high & overlap(flat, e, x0, x1, w, margin)
        for j in np.nonzero(hit.any(0))[0]:
            k = at + int(hit[:, j].argmax())
            if who[j] not in out or k < out[who[j]]:
                out[who[j]] = k


# =====================================================================================================================
# the search
# =====================================================================================================================

class _Grid:
    """How far it is at least from the starts to anywhere, round what is in the way (half-metre cells)."""

    def __init__(self, world: World, starts, goal, margin, cell: float = 0.5):
        v = world.v
        pts = np.vstack([np.asarray(starts)[:, :2], [goal[:2]]])
        cell = max(cell, float(np.ptp(pts, axis=0).max()) / 300.0)    # far away: coarser
        r = max(min(v.width / 2, *v.model.ends) + 0.8 * margin - 0.5 * cell, 0.2)     # rather too wide a gap than one that is not seen
        self.cell = cell
        sets = [e for e, _w in world._arrays()[:1]]
        wheel = world._arrays()[-1][0]
        x0, y0 = pts.min(0) - 25.0
        x1, y1 = pts.max(0) + 25.0
        self.x0, self.y0 = x0, y0
        self.n, self.m = int((x1 - x0) / cell) + 2, int((y1 - y0) / cell) + 2
        shut = np.zeros((self.n, self.m), bool)
        for e, rad in ((sets[0], r), (wheel, min(world.v.wheels[2], r))):
            for ax, ay, bx, by in e:
                i0, i1 = int((min(ax, bx) - rad - x0) / cell), int((max(ax, bx) + rad - x0) / cell) + 2
                j0, j1 = int((min(ay, by) - rad - y0) / cell), int((max(ay, by) + rad - y0) / cell) + 2
                i0, j0, i1, j1 = max(i0, 0), max(j0, 0), min(i1, self.n), min(j1, self.m)
                if i0 >= i1 or j0 >= j1:
                    continue
                X, Y = np.meshgrid(x0 + cell * np.arange(i0, i1), y0 + cell * np.arange(j0, j1), indexing="ij")
                dx, dy = bx - ax, by - ay
                f = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
                shut[i0:i1, j0:j1] |= (X - ax - f * dx) ** 2 + (Y - ay - f * dy) ** 2 < rad * rad
        d = np.full((self.n, self.m), np.inf)
        for s in starts:
            i, j = self._ij(s[0], s[1])
            shut[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2] = False
            d[i, j] = 0.0
        i, j = self._ij(goal[0], goal[1])
        shut[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2] = False
        a, b = cell, cell * math.sqrt(2.0)
        big = np.full((self.n + 2, self.m + 2), np.inf)
        for _ in range(self.n + self.m + 400):
            big[1:-1, 1:-1] = d
            q = np.minimum(np.minimum(np.minimum(big[:-2, 1:-1], big[2:, 1:-1]), np.minimum(big[1:-1, :-2], big[1:-1, 2:])) + a,
                           np.minimum(np.minimum(big[:-2, :-2], big[2:, 2:]), np.minimum(big[:-2, 2:], big[2:, :-2])) + b)
            q = np.where(shut, np.inf, np.minimum(d, q))
            if np.array_equal(q, d):
                break
            d = q
        self.d = d

    def _ij(self, x, y):
        return (min(max(int(round((x - self.x0) / self.cell)), 0), self.n - 1), min(max(int(round((y - self.y0) / self.cell)), 0), self.m - 1))

    def far(self, x, y) -> np.ndarray:
        i = np.clip(np.round((x - self.x0) / self.cell).astype(int), 0, self.n - 1)
        j = np.clip(np.round((y - self.y0) / self.cell).astype(int), 0, self.m - 1)
        d = self.d[i, j]
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):           # a place beside a shut cell is not shut itself
            d = np.minimum(d, self.d[np.clip(i + a, 0, self.n - 1), np.clip(j + b, 0, self.m - 1)] + self.cell)
        return np.maximum(0.92 * d - 2.0 * self.cell, 0.0)


class Found:
    """A way: from which start, its segments, what it is worth. ``why`` when there is none: "shut" (no gap wide enough), "tight" (none found)."""

    def __init__(self, start=None, segs=(), worth=math.inf, why="", steps=0):
        self.start, self.segs, self.worth, self.why, self.steps = start, list(segs), worth, why, steps

    def __bool__(self):
        return self.start is not None


def lands(segs, last) -> bool:
    """Whether a way ends with at least ``last`` = (gear, metres) in one go."""
    if last is None:
        return True
    run = 0.0
    for _k, d in reversed(segs):
        if d * last[0] < 0:
            break
        run += abs(d)
    return run >= last[1] - 1e-6


def jerky(segs) -> bool:
    """Whether it goes to and fro over less than 15 cm somewhere."""
    run = 0.0
    for _k, d in segs:
        if run * d < 0:
            if abs(run) < 0.15:
                return True
            run = 0.0
        run += d
    return abs(run) < 0.15


def _shots(starts, extra, node, world, r, margin, bound, most: int, per=IN, tail=(), last=None):
    """The best direct way from any start to ``node`` that is clear: (worth, start, segs) or None. ``tail`` = the way on from there."""
    n = len(starts)
    w = words(*(q / f for q, f in zip(relative(starts, np.tile(node, (n, 1))), (r, r, 1.0))))
    c = worth(w, r, per) + extra
    order = np.argsort(c, axis=None, kind="stable")[:most if last is None else 6 * most]
    for o in order:
        f, i = divmod(int(o), n)
        if not c[f, i] < bound:
            return None
        segs = segments(w[f, i], f, r)
        if not lands([*segs, *tail], last) or jerky([*segs, *tail]):
            continue
        if world.clear(trace(starts[i], segs, 0.2)[:, :3], margin):
            return float(c[f, i]), i, segs
        most -= 1
        if not most:
            break
    return None


def find(world: World, starts, goal, radius: float, margin: float, extra=None, budget: int = 2500, wide: float = 1.5, per=IN,
         most: float = math.inf, last=None) -> Found:
    """The way from one of ``starts`` (n x 3; ``extra`` = what each is worth already) to ``goal``. ``radius`` = the tightest bend that may be
    drawn, ``wide`` = the easier bend tried first, in radii; a way worth ``most`` or more is of no use;
    ``last`` = (gear, metres): its last stretch is driven so, for so long at least."""
    starts = np.atleast_2d(np.asarray(starts, float))
    extra = np.zeros(len(starts)) if extra is None else np.asarray(extra, float)
    goal = np.array(goal[:3], float)
    ok = ~world.hits(starts, margin)
    if not ok.any() or world.hits(goal[None], margin)[0]:
        return Found(why="stands")
    index = np.nonzero(ok)[0]
    starts, extra = starts[ok], extra[ok]
    best = None
    for f in (wide, 1.0):                                         # straight there?
        q = _shots(starts, extra, goal, world, f * radius, margin, most if best is None else best[0] - 2.0, 24, per, (), last)
        if q is not None and (best is None or q[0] < best[0] - 2.0):
            best = q
    dear = -1.0 if per[1] > per[0] else 1.0                       # 30 m backwards in one go is no way yet
    if best is not None and changes(best[2]) == 0 and sum(abs(d) for _k, d in best[2] if d * dear > 0) < REVERSED:
        return Found(int(index[best[1]]), best[2], best[0])
    if best is None and most <= CHANGE:                           # not straight there: at least one change more
        return Found(why="worse")
    grid = _Grid(world, starts, goal, margin)
    if not np.isfinite(grid.far(goal[:1], goal[1:2])[0]):
        return Found(why="shut") if best is None else Found(int(index[best[1]]), best[2], best[0])
    q = _search(world, starts, extra, goal, radius, margin, grid, budget, best, per, most, last)
    if q[0] is None:
        return Found(why="tight", steps=q[1])
    return Found(int(index[q[0][1]]), q[0][2], q[0][0], steps=q[1])


def _search(world, starts, extra, goal, r, margin, grid, budget, best, per, most=math.inf, last=None):
    k = 1.0 / r
    bends = np.array([0.0, k, -k, 0.5 * k, -0.5 * k])
    K, G = np.tile(bends, 2), np.repeat([1.0, -1.0], 5)
    cell, turn = 0.4, math.radians(9.0)
    nodes = [(goal[0], goal[1], goal[2], 0, 0.0, -1, 0.0, 0.0)]   # x, y, heading, gear, worth so far, parent, bend, metres
    heap, seen, count = [(0.0, 0, 0)], {}, 0
    sub = 4
    since, low = 0, float(grid.far(np.array([goal[0]]), np.array([goal[1]]))[0] + extra.min()) + 2.0 * CHANGE
    while heap and count < budget:
        f, _o, i = heapq.heappop(heap)
        x, y, h, gear, g, _p, kb, _d = nodes[i]
        if f >= most or best is not None and (f >= best[0] - 0.5 or since > (150 if best[0] < 1.4 * low else budget)):
            break
        key = (int(math.floor(x / cell)), int(math.floor(y / cell)), int(math.floor((h % TAU) / turn)), gear)
        if key in seen and seen[key] <= g + 1e-9:
            continue
        seen[key] = g
        count += 1
        since += best is not None
        if i and (count < 60 or count % 3 == 0 or f - g < 4.0 * r):
            tail = _back(nodes, i)
            q = _shots(starts, extra, np.array([x, y, h]), world, r, margin, (most if best is None else best[0]) - g, 5, per, tail, last)
            if q is not None:
                segs = _merged(q[2] + tail)
                c = cost(segs, per) + extra[q[1]]
                if best is None or c < best[0] - 0.5:
                    best, since = (c, q[1], segs), 0
        step = 0.6 if count < 40 else 1.0 if count < 400 else 1.3
        # the vehicle comes from there: forwards into this node = seen from here it goes back
        t = np.linspace(step / sub, step, sub)
        X, Y, H = move(x, y, h, np.repeat(K, sub), -np.repeat(G, sub) * np.tile(t, len(K)))
        poses = np.column_stack([X, Y, H])
        bad = world.hits(poses, margin).reshape(len(K), sub).any(1)
        if last is not None:                                      # the last stretch is not done yet: no change of gear
            run, a = 0.0, i
            while nodes[a][5] >= 0 and run < last[1]:
                run += abs(nodes[a][7])
                a = nodes[a][5]
            if run < last[1]:
                bad |= G != last[0]
        if bad.all():
            continue
        ends = poses.reshape(len(K), sub, 3)[:, -1]
        c1 = g + step * np.where(G > 0, *per) + CHANGE * ((gear != 0) & (G != gear)) + 0.25 * np.abs(K - kb) * r * (G == gear)
        n = len(starts)
        near = np.hypot(ends[:, None, 0] - starts[None, :, 0], ends[:, None, 1] - starts[None, :, 1]) + extra
        s = starts[near.argmin(1)] if n > 1 else np.repeat(starts, len(K), 0)
        ex = extra[near.argmin(1)] if n > 1 else extra
        w = words(*(q / z for q, z in zip(relative(s, ends), (r, r, 1.0))))
        hh = np.maximum(worth(w, r, per).min(0) + ex, grid.far(ends[:, 0], ends[:, 1]) + extra.min())
        for j in range(len(K)):
            if bad[j] or not math.isfinite(hh[j]):
                continue
            e = ends[j]
            q = (int(math.floor(e[0] / cell)), int(math.floor(e[1] / cell)), int(math.floor((e[2] % TAU) / turn)), int(G[j]))
            if q in seen and seen[q] <= c1[j]:
                continue
            nodes.append((float(e[0]), float(e[1]), float(e[2]), int(G[j]), float(c1[j]), i, float(K[j]), float(G[j] * step)))
            heapq.heappush(heap, (float(c1[j] + 1.15 * hh[j]), len(nodes), len(nodes) - 1))
    return best, count


def _back(nodes, i) -> list:
    out = []
    while nodes[i][5] >= 0:
        out.append((nodes[i][6], nodes[i][7]))
        i = nodes[i][5]
    return out


def _merged(segs) -> list:
    """Neighbours with the same bend and gear as one."""
    out = []
    for q in segs:
        if abs(q[1]) < 1e-6:
            continue
        if out and abs(out[-1][0] - q[0]) < 1e-9 and out[-1][1] * q[1] > 0:
            out[-1] = (q[0], out[-1][1] + q[1])
        else:
            out.append((q[0], q[1]))
    return out


# =====================================================================================================================
# lines with corners, bends drawn in steadily
# =====================================================================================================================

def rounded(pts, radius: float, easy: float) -> tuple:
    """A line of points driven along: (first pose, segments, the tightest bend's room left: + = fine). Each corner gets the widest bend up to
    ``easy`` that its two sides leave room for."""
    p = np.asarray(pts, float)[:, :2]
    d = np.diff(p, axis=0)
    ln = np.hypot(d[:, 0], d[:, 1])
    dirs = np.arctan2(d[:, 1], d[:, 0])
    turn = [float(m2pi(b - a)) for a, b in zip(dirs, dirs[1:])]
    room, cut = math.inf, []
    for i, a in enumerate(turn):
        if abs(a) < 1e-4:
            cut.append((0.0, 0.0))
            continue
        t = math.tan(min(abs(a), PI - 1e-3) / 2)
        have = min(ln[i] * (1.0 if i == 0 or abs(turn[i - 1]) < 1e-4 else 0.5), ln[i + 1] * (1.0 if i + 2 > len(turn) or abs(turn[i + 1]) < 1e-4 else 0.5))
        r = min(easy, have / t)
        room = min(room, r - radius)
        r = max(r, radius)
        cut.append((r, r * t))
    segs = []
    for i in range(len(ln)):
        a = cut[i - 1][1] if i else 0.0
        b = cut[i][1] if i < len(cut) else 0.0
        if ln[i] - a - b > 1e-6:
            segs.append((0.0, float(ln[i] - a - b)))
        if i < len(cut) and cut[i][0]:
            segs.append((math.copysign(1.0 / cut[i][0], turn[i]), cut[i][0] * abs(turn[i])))
    return (float(p[0, 0]), float(p[0, 1]), float(dirs[0])), segs, room


def cut_to(segs, start: float, end: float) -> list:
    """The part of a way from ``start`` to ``end`` metres."""
    out, s = [], 0.0
    for k, d in segs:
        a, b = max(start, s), min(end, s + abs(d))
        if b - a > 1e-9:
            out.append((k, math.copysign(b - a, d)))
        s += abs(d)
    return out


def _ramps(segs, over: float):
    """The bend along the way as points (metres, bend), drawn over at each joint; the segments go one way."""
    L = [abs(d) for _k, d in segs]
    s = np.r_[0.0, np.cumsum(L)]
    S, K = [0.0], [segs[0][0]]
    for i in range(1, len(segs)):
        w = min(over * abs(segs[i][0] - segs[i - 1][0]), L[i - 1] * (1.0 if i > 1 else 1.6), L[i] * (1.0 if i < len(segs) - 1 else 1.6)) / 2
        S += [s[i] - w, s[i] + w]
        K += [segs[i - 1][0], segs[i][0]]
    return np.array(S + [s[-1]]), np.array(K + [segs[-1][0]])


def _walk(pose, S, K, gear, ds: float = 0.05) -> np.ndarray:
    """Poses (x, y, heading, bend, metres) along a bend that changes steadily between the points."""
    n = max(4, math.ceil(S[-1] / ds))
    s = np.linspace(0.0, S[-1], n + 1)
    S = S + 1e-12 * np.arange(len(S))
    k = np.interp(s, S, K)
    area = np.r_[0.0, np.cumsum(0.5 * (K[1:] + K[:-1]) * np.diff(S))]
    j = np.clip(np.searchsorted(S, s, side="right") - 1, 0, len(S) - 2)
    h = pose[2] + gear * (area[j] + 0.5 * (K[j] + k) * (s - S[j]))
    m = 0.5 * (h[1:] + h[:-1])
    d = gear * np.diff(s) * (1.0 - np.diff(h) ** 2 / 24.0)
    return np.column_stack([pose[0] + np.r_[0.0, np.cumsum(d * np.cos(m))], pose[1] + np.r_[0.0, np.cumsum(d * np.sin(m))], h, k, s])


def ease(pose, segs, over: float) -> np.ndarray | None:
    """One stretch in one gear with its bends drawn in over ``over`` metres per 1/m, ending where the arcs end; None: it cannot be. First by the
    lengths of its parts alone, else (a left bend straight after a right one) by how tight they are too."""
    q = _eased(pose, segs, over, 0.0)
    return q if q is not None else _eased(pose, segs, over, 0.05)


def _eased(pose, segs, over: float, bends: float) -> np.ndarray | None:
    segs = [q for q in segs if abs(q[1]) > 1e-6]
    if len(segs) < 2:
        return None
    gear = 1.0 if segs[0][1] > 0 else -1.0
    goal = np.array(end_of(pose, segs))
    L = np.array([abs(q[1]) for q in segs])
    ks = np.array([q[0] for q in segs])
    n = len(L)
    if bends:                                                     # each bend's tightness as well, counted so that 1 is ``bends`` 1/m
        L = np.r_[L, np.zeros(n)]

    def end(L):
        k = ks + bends * L[n:] if bends else ks
        q = _walk(pose, *_ramps([(b, max(a, 1e-3)) for b, a in zip(k, L)], over), gear)
        return q, q[-1, :3] - goal
    for _ in range(12):
        q, e = end(L)
        if abs(e[0]) + abs(e[1]) < 1e-5 and abs(e[2]) < 1e-6:
            return q
        J = np.column_stack([(end(L + 1e-4 * u)[1] - e) / 1e-4 for u in np.eye(len(L))])
        try:
            dL = np.linalg.lstsq(J, -e, rcond=1e-6)[0]
        except np.linalg.LinAlgError:
            return None
        L = L + np.clip(dL, -1.0, 1.0)
        if (L[:n] < 0.02).any() or not np.isfinite(L).all():
            return None
    return None


# =====================================================================================================================
# ramps
# =====================================================================================================================

class Ramp:
    """The ground's height along a way (``s``, ``z``: points; level before and behind it) and how a vehicle lies on it."""

    def __init__(self, s, z, v, backwards: bool = False):
        self.v, self.way = v, -1.0 if backwards else 1.0
        self.s, self.z = np.asarray(s, float), np.asarray(z, float)
        r = v.axles[2]
        far = v.length + 2.0
        self.g = np.arange(self.s[0] - far, self.s[-1] + far, 0.025)
        G = self.ground(self.g)
        n = int(r / 0.025)
        u = np.arange(-n, n + 1) * 0.025
        lift = np.sqrt(np.maximum(r * r - u * u, 0.0)) - r
        P = np.pad(G, n, mode="edge")
        self.h = np.max([P[i:len(P) - 2 * n + i] + lift[i] for i in range(2 * n + 1)], axis=0)     # where a wheel's lowest point comes

    def ground(self, s):
        return np.interp(s, self.s, self.z)

    def lie(self, s) -> tuple:
        """(height of the reference point, pitch: + = the vehicle's nose is higher) with the reference point at ``s`` metres."""
        s = np.asarray(s, float)
        f, r, _ = self.v.axles
        zf, zr = np.interp(s + self.way * f, self.g, self.h), np.interp(s + self.way * r, self.g, self.h)
        t = (zf - zr) / (f - r)
        return zr - r * t, np.arctan(t)

    def room(self, s) -> tuple:
        """(least room under it in m, which part: "nose", "tail", "belly", at which ``s``) over the places ``s``."""
        s = np.atleast_1d(np.asarray(s, float))
        a, b = self.v.model.ends
        x = np.r_[np.arange(-b, a, 0.05), a]
        z, p = self.lie(s)
        G = self.ground(s[:, None] + self.way * x)
        gap = z[:, None] + np.tan(p)[:, None] * x + self.v.under(x) - G
        i, j = np.unravel_index(int(gap.argmin()), gap.shape)
        f, r, _ = self.v.axles
        return float(gap[i, j]), "nose" if x[j] > f else "tail" if x[j] < r else "belly", float(s[i])

    def head(self, s, height: float) -> float:
        """The least room over its roof under something ``height`` above the ground."""
        s = np.atleast_1d(np.asarray(s, float))
        a, b = self.v.model.ends
        x = np.r_[np.arange(-b, a, 0.1), a]
        z, p = self.lie(s)
        return float((self.ground(s[:, None] + self.way * x) + height - z[:, None] - np.tan(p)[:, None] * x - self.v.over(x)).min())
