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

import re
from dataclasses import dataclass

import numpy as np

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
