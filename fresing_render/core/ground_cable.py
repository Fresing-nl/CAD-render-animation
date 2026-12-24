"""How a cable that lies on land is drawn in a film (task 0870b): the numbers of ``core/land_lay.py`` packed so that Blender
draws every picture without Python. NumPy only, no Blender; metres.

A laid cable is long and nearly all of it lies still: only the few metres over the machine change their shape. So a cable
keeps ONE list of points (``Pack``) – the still line before the machine, the still line(s) in the slot, and per picture the
points over the machine – and a small table that says, for every picture, which of them follow each other:

    point i of picture f =  its own first point                      i = 0
                            the line before the machine              1 … nA            (it lies still)
                            its own points                           nA + 1 …
                            the line in the slot                     the nL before the last   (it lies still)
                            its own last point                       the last

``Pack.index`` is that rule; the node tree of ``blender/paths_ground.py`` is its twin (change both). A mark on the cable hangs on
its metres: a still point keeps ``s``, the table adds the picture's offset. Every point has a direction ``n`` square to the
cable (level where it lies), so a stripe on a cable that lies still never turns."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np

from . import land_lay as L
from . import paths as P

NEAR = 1e-4                             # m: points nearer than this are one
TOL = 0.0004                            # m: a line that lies still is drawn this near its true shape
COLS = 9                                # numbers per picture in the table (three points of a mesh)


@dataclass
class Pack:
    """``table`` (F, 9): own first, how many points, first of the line before the machine, how many, first of the line in the
    slot, how many, the metres to add on the first, on the second, 0. The indices count from the first point after the table."""
    table: np.ndarray
    co: np.ndarray                      # (N, 3)
    s: np.ndarray                       # (N,) metres (with the table's offsets: from the end before the machine)
    n: np.ndarray                       # (N, 3) unit, square to the cable

    def index(self, f: int):
        """(the points' numbers, the metres to add) of picture f, in order along the cable."""
        own, count, a0, na, l0, nl = (int(round(v)) for v in self.table[f, :6])
        i = np.arange(count)
        ahead = (i >= 1) & (i <= na)
        laid = (i >= count - 1 - nl) & (i < count - 1)
        k = own + i - na * (i > na) - nl * (i == count - 1)
        k = np.where(ahead, a0 + i - 1, np.where(laid, l0 + i - (count - 1 - nl), k))
        return k, np.where(ahead, self.table[f, 6], np.where(laid, self.table[f, 7], 0.0))

    def at(self, f: int):
        """(points (n, 3), metres (n,)) of picture f."""
        k, off = self.index(min(max(int(f), 0), len(self.table) - 1))
        return self.co[k], self.s[k] + off


def simple(p, tol: float = TOL):
    """The numbers of the points of a line (n, 3) that are enough to draw it within ``tol``."""
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    todo = [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = p[b] - p[a]
        ll = float(d @ d)
        rel = p[a + 1:b] - p[a]
        w = np.clip(rel @ d / ll, 0.0, 1.0) if ll > 1e-18 else np.zeros(len(rel))
        off = np.linalg.norm(rel - w[:, None] * d, axis=1)
        k = int(np.argmax(off))
        if off[k] > tol:
            k += a + 1
            keep[k] = True
            todo += [(a, k), (k, b)]
    return np.flatnonzero(keep)


def level(t):
    """The level direction square to ``t`` (…, 3), to one fixed side of it; something square to it where ``t`` stands upright."""
    n = np.stack([t[..., 1], -t[..., 0], np.zeros(t.shape[:-1])], axis=-1)
    size = np.linalg.norm(n, axis=-1, keepdims=True)
    return np.where(size > 1e-6, n / np.maximum(size, 1e-12), np.array([0.0, 1.0, 0.0]))


def _turn(v, k, a):
    """v turned by the angle a about the unit k."""
    c, s = np.cos(a)[..., None], np.sin(a)[..., None]
    return v * c + np.cross(k, v) * s + k * (np.sum(k * v, axis=-1, keepdims=True) * (1.0 - c))


def across(p, s):
    """(F, n, 3): directions square to the lines p (F, n, 3) that are level at both ends and turn as little as can be between
    them – and never jump from one picture to the next."""
    d = np.diff(p, axis=1)
    size = np.linalg.norm(d, axis=-1)
    F, m = size.shape
    first = np.argmax(size > NEAR, axis=1)
    way = np.empty_like(d)
    last = d[np.arange(F), first] / np.maximum(size[np.arange(F), first], 1e-12)[:, None]
    for i in range(m):
        good = size[:, i] > NEAR
        last = np.where(good[:, None], d[:, i] / np.maximum(size[:, i], 1e-12)[:, None], last)
        way[:, i] = last
    t = np.concatenate([way[:, :1], way[:, 1:] + way[:, :-1], way[:, -1:]], axis=1)
    t /= np.maximum(np.linalg.norm(t, axis=-1, keepdims=True), 1e-12)
    n = np.empty_like(p)
    n[:, 0] = level(t[:, 0])
    for i in range(1, p.shape[1]):
        v = n[:, i - 1] - t[:, i] * np.sum(n[:, i - 1] * t[:, i], axis=-1, keepdims=True)
        n[:, i] = v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
    want = level(t[:, -1])
    a = np.arctan2(np.sum(np.cross(n[:, -1], want) * t[:, -1], axis=-1), np.sum(n[:, -1] * want, axis=-1))
    a = np.unwrap(a) - 2.0 * np.pi * np.round(np.median(np.unwrap(a)) / (2.0 * np.pi))
    share = (s - s[:, :1]) / np.maximum(s[:, -1:] - s[:, :1], 1e-9)
    return _turn(n, t, a[:, None] * share)


def pack(c) -> Pack:
    """A ``land_lay.Laid`` as a :class:`Pack`."""
    F, L = len(c.middle), float(c.length)
    rows = np.arange(F)

    # the lines that lie still, in the order along the cable (from its end before the machine to the end laid first)
    lines = [c.ahead] + list(c.versions)
    co, s, n, at = [], [], [], [0]
    for line in lines:
        k = simple(line.points)[::-1]
        co.append(line.points[k])
        s.append(-line.s[k])
        n.append(level(-line.tangent[k]))
        at.append(at[-1] + len(k))

    def span(j, lo, hi):
        """(first, how many) points of the line j between the metres lo and hi (its own), per picture."""
        a = np.searchsorted(s[j], -hi + NEAR, side="left")
        b = np.searchsorted(s[j], -lo - NEAR, side="right")
        return at[j] + a, np.maximum(b - a, 0)

    has_a = c.ahead_to > c.ahead_from + NEAR
    has_l = c.lies > NEAR
    a0, na = span(0, c.ahead_from, c.ahead_to)
    na = np.where(has_a, na, 0)
    l0, nl = np.zeros(F, int), np.zeros(F, int)
    for v in range(len(c.versions)):
        g = np.flatnonzero(c.version == v)
        if len(g):
            l0[g], nl[g] = span(v + 1, c.laid_from[g], c.laid_to[g])
    nl = np.where(has_l, nl, 0)

    # each picture's own points: its end before the machine, what lies over the machine, the end laid first
    m = L - c.lies[:, None] - (c.middle_s[:, -1:] - c.middle_s)
    side = across(c.middle, c.middle_s)
    lo, hi = np.maximum(m[:, 0], 0.0), np.minimum(m[:, -1], L)

    def cut(x):
        i = np.clip((m <= x[:, None]).sum(axis=1) - 1, 0, m.shape[1] - 2)
        w = np.clip((x - m[rows, i]) / np.maximum(m[rows, i + 1] - m[rows, i], 1e-12), 0.0, 1.0)[:, None]
        return [arr[rows, i] * (1.0 - w) + arr[rows, i + 1] * w for arr in (c.middle, side)]

    p_lo, n_lo = cut(lo)
    p_hi, n_hi = cut(hi)
    end_a = c.ahead.at(c.ahead_to), level(-c.ahead.way(c.ahead_to))
    end_l = np.empty((F, 3)), np.empty((F, 3))
    for v, line in enumerate(c.versions):
        g = c.version == v
        end_l[0][g], end_l[1][g] = line.at(c.laid_from[g]), level(-line.way(c.laid_from[g]))
    some = hi > lo + NEAR
    gone = ~some & has_l                                    # all of it lies in the slot: its other end lies there too
    for v, line in enumerate(c.versions):
        g = gone & (c.version == v)
        p_lo[g], n_lo[g], lo[g] = line.at(c.laid_to[g]), level(-line.way(c.laid_to[g])), 0.0
    inner = (m > lo[:, None] + NEAR) & (m < hi[:, None] - NEAR)
    inner[:, 1:] &= np.diff(m, axis=1) > NEAR
    P = np.concatenate([end_a[0][:, None], p_lo[:, None], c.middle, p_hi[:, None], end_l[0][:, None]], axis=1)
    N = np.concatenate([end_a[1][:, None], n_lo[:, None], side, n_hi[:, None], end_l[1][:, None]], axis=1)
    S = np.concatenate([np.zeros((F, 1)), lo[:, None], m, hi[:, None], np.full((F, 1), L)], axis=1)
    on = np.concatenate([has_a[:, None], (some | gone)[:, None], inner & some[:, None], some[:, None], has_l[:, None]], axis=1)
    short = on.sum(axis=1) < 2                              # (a cable with nothing to show: a point twice)
    on[short, 1] = on[short, -2] = True
    own = on.sum(axis=1)
    first = at[-1] + np.concatenate([[0], np.cumsum(own)[:-1]])
    table = np.stack([first, own + na + nl, a0, na, l0, nl, c.ahead_to, L + c.laid_from, np.zeros(F)], axis=1).astype(float)
    return Pack(table, np.concatenate(co + [P[on]]), np.concatenate(s + [S[on]]), np.concatenate(n + [N[on]]))


def frames_in(text: str, first) -> str:
    """The core's "(picture 12)" in the user's frames ("at frame 236"); nothing about pictures for the pose shown
    (``first`` None)."""
    if first is None:
        return re.sub(r" ?\(picture \d+\)", "", re.sub(r" in picture \d+", "", text))
    text = re.sub(r"\(picture (\d+)\)", lambda k: f"(frame {int(first) + int(k[1]) - 1})", text)
    return re.sub(r"in picture (\d+)", lambda k: f"at frame {int(first) + int(k[1]) - 1}", text)


# ------------------------------------------------------------------------------------- a clicked guide: its inside

def section(verts, tris, point, normal):
    """(k, 2, 3): the pieces of line where a plane cuts a mesh."""
    v, t = np.asarray(verts, float).reshape(-1, 3), np.asarray(tris, int).reshape(-1, 3)
    d = (v - np.asarray(point, float)) @ np.asarray(normal, float)
    d = np.where(np.abs(d) < 1e-9, 1e-9, d)                 # (a corner on the plane counts as beside it)
    up = d[t] > 0.0
    t, up = t[up.any(axis=1) & ~up.all(axis=1)], up[up.any(axis=1) & ~up.all(axis=1)]
    if not len(t):
        return np.zeros((0, 2, 3))
    alone = np.where(up.sum(axis=1) == 1, np.argmax(up, axis=1), np.argmin(up, axis=1))
    rows = np.arange(len(t))
    a = t[rows, alone]
    out = []
    for k in (1, 2):
        b = t[rows, (alone + k) % 3]
        w = (d[a] / (d[a] - d[b]))[:, None]
        out.append(v[a] * (1.0 - w) + v[b] * w)
    return np.stack(out, axis=1)


def inside(verts, tris, top, foot, forward, room: float = 0.02):
    """The inside of a guide clicked at its ``top`` and its ``foot`` (world): (the middle of its top, the middle of the slot's
    bottom, its width inside). ``forward``: the way the machine drives (level). The clicks lie on its skin; the middle is read
    from the shape: level through the top, and square to the way at the foot, where its lowest point is the bottom."""
    f = np.asarray(forward, float)
    b = np.array([-f[1], f[0], 0.0])
    top, foot = np.asarray(top, float), np.asarray(foot, float)

    def across(seg, axis, at):
        """((lowest, highest) along b, the clear width round the middle) where the pieces cross the line axis = at."""
        q, w = seg @ axis - at, seg @ b
        both = float(w.min()), float(w.max())
        mid = 0.5 * (both[0] + both[1])
        cross = (q[:, 0] > 0.0) != (q[:, 1] > 0.0)
        x = np.sort([w[k, 0] + (w[k, 1] - w[k, 0]) * q[k, 0] / (q[k, 0] - q[k, 1]) for k in np.flatnonzero(cross)])
        left, right = x[x < mid - 1e-6], x[x > mid + 1e-6]
        clear = float(right[0] - left[-1]) if len(left) and len(right) else both[1] - both[0]
        return mid, clear

    v = np.asarray(verts, float).reshape(-1, 3)
    lo, hi = float(v[:, 2].min()), float(v[:, 2].max())
    z = min(max(top[2] - room, lo + 1e-3), hi - 1e-3)
    seg = section(v, tris, (0.0, 0.0, z), (0.0, 0.0, 1.0))
    if not len(seg):
        return None
    q = seg @ f
    mid_f = 0.5 * float(q.min() + q.max())
    mid_b, wide = across(seg, f, mid_f)
    entry = f * mid_f + b * mid_b + np.array([0.0, 0.0, top[2]])
    along = v @ f
    at = min(max(float(foot @ f), float(along.min()) + room), float(along.max()) - room)
    seg = section(v, tris, f * at, f)
    low = seg[seg[:, :, 2].min(axis=1) < foot[2] + 0.5] if len(seg) else seg       # (the foot, not the top over it)
    if not len(low):
        return None
    bottom = float(low[:, :, 2].min())
    mid_b, w2 = across(low, np.array([0.0, 0.0, 1.0]), min(bottom + 0.1, 0.5 * (bottom + float(low[:, :, 2].max()))))
    mouth = f * float(foot @ f) + b * mid_b + np.array([0.0, 0.0, bottom])
    return entry, mouth, min(wide, w2)


def groove(verts, tris, centre, axis, at: float, r: float):
    """The middle of the groove nearest to the place ``at`` (metres from ``centre`` along ``axis``) of a round part, for a cable of
    the radius ``r``: (place, radius from the axis to the cable's middle), or None when there is none within three cables."""
    step = r / 12.0
    far = 9.0 * r
    x, high = P._outline(P._edges_of(verts, tris, centre, axis), at - far, at + far, step)
    if len(x) < 24:
        return None
    grid = np.arange(float(x.min()), float(x.max()) + 0.5 * step, step)
    high = np.interp(grid, x, high)
    k = np.arange(-12, 13)
    arch = np.sqrt(np.maximum(r * r - (k * step) ** 2, 0.0))
    n = len(grid)
    sits = np.max(np.where((np.arange(n)[:, None] + k >= 0) & (np.arange(n)[:, None] + k < n),
                           high[np.clip(np.arange(n)[:, None] + k, 0, n - 1)] + arch, -np.inf), axis=1)
    rim, best = 0.05 * 2.0 * r, None
    i = 0
    while i < n:                                            # stretches that lie as low as each other, with a rim on both sides
        j = i
        while j + 1 < n and abs(sits[j + 1] - sits[i]) < 0.002 * r:
            j += 1
        if i and j < n - 1 and sits[:i].max() > sits[i] + rim and sits[j + 1:].max() > sits[i] + rim \
                and sits[i - 1] > sits[i] and sits[j + 1] > sits[i]:
            place = 0.5 * float(grid[i] + grid[j])
            key = max(float(grid[i]) - at, at - float(grid[j]), 0.0)
            if key < 6.0 * r and (best is None or key < best[0]):
                best = key, place, float(sits[i:j + 1].min())
        i = j + 1
    return None if best is None else best[1:]


LINE_STEP = 0.05                # m between two points of a guide's own line


def arc_line(entry, mouth, forward, radius: float):
    """(k, 3) from ``entry`` to ``mouth``: straight down, then an arc of ``radius`` that comes out level at the mouth – for a guide
    whose inside cannot be read (two side plates)."""
    f = np.asarray(forward, float)
    d = np.asarray(entry, float) - np.asarray(mouth, float)
    x, z = float(d @ f), float(d[2])
    side = d - x * f - np.array([0.0, 0.0, z])
    if x <= 0.05 or z <= 0.05:
        n = max(int(np.linalg.norm(d) / LINE_STEP), 4)
        return np.asarray(mouth, float) + d * np.linspace(1.0, 0.0, n + 1)[:, None]
    r = min(radius, 0.95 * (x * x + z * z) / (2.0 * z))
    run = math.sqrt(max(x * x + (z - r) ** 2 - r * r, 0.0))
    a = math.atan2(z - r, x) + math.atan2(r, run)
    full = run + r * a
    s = np.linspace(0.0, full, max(int(full / LINE_STEP), 6) + 1)       # from the mouth up
    t = np.minimum(s / r, a)
    rest = np.maximum(s - r * a, 0.0)
    X, Z = r * np.sin(t) + rest * math.cos(a), r * (1.0 - np.cos(t)) + rest * math.sin(a)
    q = np.asarray(mouth, float) + X[:, None] * f + Z[:, None] * np.array([0.0, 0.0, 1.0]) + (s / full)[:, None] * side
    return q[::-1]


def _smoothed(raw, stiff: float = 0.25):
    """``raw`` (n, 2), a point per ``LINE_STEP``, without its facets. Both ends go on along the parabola of their last 0.85 m
    meanwhile: a free end would straighten."""
    n, m = len(raw), int(4.0 * stiff / LINE_STEP)
    k = min(n, 18)

    def on(q):
        x = np.arange(k, dtype=float)
        fit = np.polyfit(x, q[:k], 2)
        out = -np.arange(m, 0, -1.0)[:, None]
        return fit[0] * out ** 2 + fit[1] * out + fit[2]
    long_ = np.concatenate([on(raw), raw, on(raw[::-1])[::-1]])
    return L._beam(np.ones(len(long_)), np.full(len(long_) - 2, (stiff / LINE_STEP) ** 4), long_)[m:m + n]


def floor_line(verts, tris, entry, mouth, forward, need: float = 0.0):
    """(k, 3): the bottom inside a guide from its top to its foot, read from its shape in the plane through its middle; at the top the
    line rises towards the guide's middle, as far as ``need`` (how high the cables lie on each other) leaves room. None when there
    is no bottom to follow (two side plates)."""
    f = np.asarray(forward, float)
    b = np.array([-f[1], f[0], 0.0])
    entry, mouth = np.asarray(entry, float), np.asarray(mouth, float)
    if len(np.asarray(tris)) == 0:
        return None
    seg = section(verts, tris, mouth, b)
    if not len(seg):
        return None
    flat = np.stack([(seg - mouth) @ f, seg[..., 2] - mouth[2]], axis=-1)       # (m, 2, 2): along, up
    top = np.array([float((entry - mouth) @ f), float(entry[2] - mouth[2])])

    def hit(p, d, most):
        """How far from p along d the first piece lies (inf: none within ``most``)."""
        a, e = flat[:, 0] - p, flat[:, 1] - flat[:, 0]
        det = d[1] * e[:, 0] - d[0] * e[:, 1]
        ok = np.abs(det) > 1e-12
        det = np.where(ok, det, 1.0)
        s = (a[:, 1] * e[:, 0] - a[:, 0] * e[:, 1]) / det
        w = (a[:, 1] * d[0] - a[:, 0] * d[1]) / det
        s = s[ok & (s > 1e-6) & (s < most) & (w > -1e-6) & (w < 1.0 + 1e-6)]
        return float(s.min()) if len(s) else math.inf

    d, probe = np.array([1.0, 0.0]), np.array([0.03, 0.12])
    out, high = [], []
    for _ in range(int(3.0 * np.linalg.norm(top) / LINE_STEP) + 20):
        n = np.array([-d[1], d[0]])
        down = hit(probe, -n, 0.6)
        if not math.isfinite(down):
            break
        foot = probe - down * n
        up = hit(foot + 1e-3 * n, n, 1.5)
        out.append(foot)
        high.append(up if math.isfinite(up) else math.nan)
        if len(out) > 3:
            way = out[-1] - out[-4]
            d = way / max(float(np.linalg.norm(way)), 1e-9)
            n = np.array([-d[1], d[0]])
        lift = 0.12 if math.isnan(high[-1]) else min(0.5 * high[-1], 0.12)
        probe = foot + LINE_STEP * d + lift * n
    if len(out) < 8 or np.linalg.norm(out[-1] - top) > 0.35 * np.linalg.norm(top):
        return None
    way = (out[2] - out[0]) / max(float(np.linalg.norm(out[2] - out[0])), 1e-9)
    raw = np.array([out[0] - out[0][0] * way, *out])        # (the first look was 3 cm inside: back to the click)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(raw, axis=0), axis=1))])
    even = np.arange(0.0, s[-1] + 0.5 * LINE_STEP, LINE_STEP)
    raw = np.stack([np.interp(even, s, raw[:, k]) for k in (0, 1)], axis=1)
    # (the facets of its bends smoothed: a beam 0.2 m stiff)
    raw = _smoothed(raw)
    t = np.gradient(raw, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    room = high[-min(6, len(high)):]
    room = 0.0 if np.isnan(room).any() else float(np.median(room))
    rise = max(min(0.5 * room - 0.5 * need, room - 1.25 * need), 0.0)
    w = np.linspace(0.0, 1.0, len(raw))
    raw = raw + (rise * w * w * (3.0 - 2.0 * w))[:, None] * np.stack([-t[:, 1], t[:, 0]], axis=1)
    side = float((entry - mouth) @ b)
    q = mouth + raw[:, :1] * f + raw[:, 1:] * np.array([0.0, 0.0, 1.0]) + (side * w)[:, None] * b
    return q[::-1]
