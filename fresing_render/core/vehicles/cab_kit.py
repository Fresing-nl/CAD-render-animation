"""What the truck cabs are made with (task 0883b; no Blender).

``Body`` = a cab's outside as measured curves: the middle of the front seen from the side, the half width along the cab and up it, the
corners' radius, the roof. One function says inside or outside (``Body.field``), so an outline read from a drawing IS the outline of the
shape, and a longer or higher cab is other rows of numbers, never a stretched one. ``Shell`` = that body as a skin with the words that cut
and dress it (panes, doors, recesses with their curved floor, lamps, grilles in layers, steps, mouldings); ``Cab`` = the cab while it is
made, one shell or more, and its things on arms, inside and at the back. ``Cab.done`` -> ``CabModel``.

Metres; x forward from the front axle, y left, z up from the road. Outlines on the front are (y, z), on the side (x, z).
How to go from drawings to a cab: ``tasks/0883/CAB-WAY.md``.
"""
from __future__ import annotations

import contextlib
import importlib
import math
import pkgutil
import threading
from dataclasses import dataclass, field, replace

import numpy as np

from . import cab_room, cabs as _cabs
from .kit import (FRONT, LEVEL, SIDE, TOP, Door, Part, Skin, add_lips, auto_smooth, bar, both, box_cage, circle, cross, cutter, loops, m3, part, plate, prism, rbox, rect, rect_sd, together, true_sides,
                  revolve, rounded, smooth, smoothstep, solid, tris, tube, vertex_normals, weld)
from .parts import (Lamp, both_sides, bowl, dress, fr_badge, front_line, inset_loop, lamp_box, lamp_over, light_bar, linings, number_plate, on_line, opened, resample, round_lamp,
                    seat, side_line, split_doors, steering, tagged)

__all__ = ["Body", "Cab", "CabModel", "CabType", "Shell", "arc", "cab", "cabs", "less", "sym"]


# --------------------------------------------------------------------------------------------- curves and outlines
def curve(table):
    """[(at, value), …] -> a smooth function along the points that does not overshoot them, whose bend changes evenly too: a mirror image runs on over it
    without a kink. Off a point by a millimetre at most where the table bends sharply. Straight on for a while outside, then flat."""
    a, b = np.array(sorted(table), float).T
    if len(a) == 1:
        return lambda q: np.full(np.shape(q), b[0])
    f, ext = _through(table), min(.12, .5 * (a[-1] - a[0]))
    s0, s1 = (b[1] - b[0]) / (a[1] - a[0]), (b[-1] - b[-2]) / (a[-1] - a[-2])

    def raw(q):
        return f(q) + s0 * np.clip(q - a[0], -ext, 0) + s1 * np.clip(q - a[-1], 0, ext)
    grid = np.unique(np.concatenate([np.linspace(a[0] - 2 * ext, a[-1] + 2 * ext, 700)]))
    h = np.diff(a)
    near = np.minimum(np.concatenate([[h[0]], h]), np.concatenate([h, [h[-1]]]))                   # how close the points lie: how far it may be evened out
    for _ in range(2):
        near = np.minimum(near, .5 * near + .5 * np.minimum(np.concatenate([[near[0]], near[:-1]]), np.concatenate([near[1:], [near[-1]]])) + 1e-4)
    sg = np.interp(grid, a, np.minimum(.36 * near, .09))
    t = np.linspace(-3, 3, 41)
    w = np.exp(-t * t / 2)
    y = (raw(grid[:, None] + sg[:, None] * t) * w).sum(1) / w.sum()
    d = grid[1] - grid[0]
    m = np.gradient(y, d)

    def at(q):
        u = np.clip((np.asarray(q, float) - grid[0]) / d, 0, len(grid) - 1.000001)
        i = u.astype(int)
        t = u - i
        return y[i] * (1 + 2 * t) * (1 - t) ** 2 + d * m[i] * t * (1 - t) ** 2 + y[i + 1] * t * t * (3 - 2 * t) + d * m[i + 1] * t * t * (t - 1)
    return at


def _through(table):
    """[(at, value), …] -> a smooth function through the points that never overshoots them (Fritsch-Carlson); flat outside."""
    a, b = np.array(sorted(table), float).T
    if len(a) == 1:
        return lambda q: np.full(np.shape(q), b[0])
    h, d = np.diff(a), np.diff(b) / np.diff(a)
    m = np.concatenate([[d[0]], np.where(d[1:] * d[:-1] > 0, 0, 0), [d[-1]]])
    for i in range(1, len(a) - 1):
        if d[i] * d[i - 1] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def at(q):
        q = np.clip(np.asarray(q, float), a[0], a[-1])
        i = np.clip(np.searchsorted(a, q) - 1, 0, len(h) - 1)
        t = (q - a[i]) / h[i]
        return (b[i] * (1 + 2 * t) * (1 - t) ** 2 + h[i] * m[i] * t * (1 - t) ** 2 + b[i + 1] * t * t * (3 - 2 * t) + h[i] * m[i + 1] * t * t * (t - 1))
    return at


def sym(right):
    """A closed outline from its right half (y >= 0, from the bottom to the top), mirrored to the left."""
    r = [tuple(p) for p in right]
    return np.array(r + [(-y, z) for y, z in r[::-1] if y > 1e-6])


def arc(cx, cz, r, a0, a1, n=26):
    a = np.radians(np.linspace(a0, a1, n))
    return [(cx + r * math.cos(t), cz + r * math.sin(t)) for t in a]


def _largest(cs):
    return np.asarray(max(cs.to_polygons(), key=lambda p: abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))))


def less(outline, *holes, r=.02):
    """An outline without what lies in the others, its corners a little round."""
    c = cross(outline)
    for h in holes:
        c = c - cross(h)
    return _largest(c.offset(-r, m3.JoinType.Miter, 2.0, 24).offset(r, m3.JoinType.Round, 2.0, 24))


def span(o, v):
    """Where an outline (u, v) lies at v: the outermost two crossings, or None."""
    a, b = np.asarray(o), np.roll(o, -1, 0)
    hit = (a[:, 1] - v) * (b[:, 1] - v) < 0
    if hit.sum() < 2:
        return None
    a, b = a[hit], b[hit]
    u = a[:, 0] + (b[:, 0] - a[:, 0]) * (v - a[:, 1]) / (b[:, 1] - a[:, 1])
    return float(u.min()), float(u.max())


# --------------------------------------------------------------------------------------------- the body
_EVEN = 2.5
_WIDER = (1 - 2 ** -.5) / (1 - 2 ** (-1 / _EVEN))                              # so that the corner itself lies where a circle has it


def _round(p, q, r):
    """Both conditions with the edge between them rounded like a circle of ``r``, but running into the faces without a jump in its bend."""
    r = _WIDER * r
    p, q, r = np.broadcast_arrays(p, q, r)
    out = np.maximum(p, q)
    k = np.minimum(p, q) > -r
    if k.any():
        r = r[k]
        a, b = p[k] + r, q[k] + r
        out[k] = (a * a * np.sqrt(a) + b * b * np.sqrt(b)) ** (1 / _EVEN) - r           # (to the power of _EVEN)
    return out


@dataclass
class Body:
    """The curves of a cab, each a table read from a drawing: ``front`` (z, x in the middle), ``roof`` (x, z in the middle), ``half`` (x, half
    width), ``tuck`` (z, share of it), ``bow`` (z, how far the front has gone back one metre from the middle), ``corner`` (z, radius of the
    upright corners), ``back`` (z, x of the back wall)."""
    front: list
    roof: list
    half: list
    tuck: list
    bow: list
    corner: list
    back: list
    low: float = .24
    rt: float = .12                         # radius of the roof's edges, of the back's, of the lower edge
    rb: float = .06
    rl: float = .02
    crown: float = .05                      # how far the roof falls towards 1 m from the middle
    rows: tuple = ()                        # heights at which the surface needs points of its own (a step, a shelf)
    core: float = .42                       # how far inside the front the rounding starts
    block: bool = False                     # a piece of its own before the cab (``piece``)

    def __post_init__(self):
        self._f, self._r, self._h, self._t, self._b, self._c, self._k = (curve(t) for t in (self.front, self.roof, self.half, self.tuck, self.bow, self.corner, self.back))
        self.nose, self.wide, self.top = max(b for _a, b in self.front), max(b for _a, b in self.half), max(b for _a, b in self.roof)
        self.rear = min(b for _a, b in self.back)

    def nose_at(self, y, z):
        """x of the front at (y, z), without its corners."""
        return self._f(z) - self._b(z) * np.asarray(y, float) ** 2

    def front_at(self, y, z):
        """x of the front at (y, z) with its corners rounded: where a bar across an opening must lie."""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        a, b = np.full(y.size, max(self.nose - 1.2, self.rear + .1)), np.full(y.size, self.nose + .1)
        for _ in range(26):
            m = (a + b) / 2
            out = self.field(np.stack([m, y.ravel(), z.ravel()], 1)) > 0
            a, b = np.where(out, a, m), np.where(out, m, b)
        return a.reshape(y.shape)

    def side_at(self, x, z):
        """Half width at (x, z), without the corners."""
        return self._h(x) * self._t(z)

    def back_at(self, z):
        return self._k(z)

    def roof_at(self, x, y=0.0):
        return self._r(x) - self.crown * np.asarray(y, float) ** 2

    def field(self, P):
        """< 0 inside, > 0 outside, about metres near the surface."""
        x, y, z = np.asarray(P, float).T
        f = _round(x - self.nose_at(y, z), np.abs(y) - self.side_at(x, z), self._c(z))
        f = _round(f, self._k(z) - x, self.rb)
        f = _round(f, z - self.roof_at(x, y), self.rt)
        return _round(f, self.low - z, self.rl)

    def cage(self, step=.085, fan=5):
        """A fine cage: points laid on the surface from inside, denser round the edges -> (points, quads)."""
        m = min(.30, .3 * (self.top - self.low))                                   # how far the core stays inside: less in a low piece
        if self.block:                                                             # as far from every face, so that the dense rows meet the edges
            m = min(.15, m)
        lo, mid = self.low + (m if self.block else min(.10, m)), min(2.62, self.top - 2 * m)
        rows = [q for q in self.rows if lo < q < mid]
        fixed = np.unique(np.round(np.concatenate([np.arange(lo, mid - .3 * step, step), [mid], rows]), 4))
        for r in rows:                                                     # nothing of the even rows close to one asked for
            fixed = fixed[(np.abs(fixed - r) > .35 * step) | np.isin(fixed, np.round([*rows, mid], 4))]
        up = np.linspace(0, 1, max(3, int((self.top - m - mid) / step) + 2))[1:]
        nz = len(fixed) + len(up)
        ys = np.linspace(-1, 1, 23)
        depth = self.nose - self.rear
        xs = np.linspace(0, 1, max(9, int(depth / step / 1.1)))
        t = np.tan(np.linspace(0, math.pi / 4, fan + 1))[1:]
        if self.block:                                                             # closer together at a tight edge
            t = 1 - (1 - t) ** 1.7

        def axis(n):                                                              # place inside the core, and how far outside it
            return np.concatenate([np.zeros(fan), np.arange(n), np.full(fan, n - 1)]).astype(int), np.concatenate([-t[::-1], np.zeros(n), t])
        (ix, ex), (iy, ey), (iz, ez) = axis(len(xs)), axis(len(ys)), axis(nz)
        G, F, _ = box_cage(len(ix), len(iy), len(iz), lambda i, j, k: (i, j, k))
        G = G.astype(int)
        i, j, k = G.T
        wz = np.concatenate([np.zeros(len(fixed)), up])[iz[k]]
        z = np.concatenate([fixed, np.full(len(up), mid)])[iz[k]]
        hw = self.wide * min(b for _a, b in self.tuck) - (m if self.block else .30)
        y = ys[iy[j]] * hw
        x = np.zeros(len(G))
        for _ in range(3):
            x1 = np.maximum(np.minimum(self._f(z), self._f(min(2.25, mid))) - (m + self._b(z) * y * y if self.block else min(self.core, .45 * depth)), self.rear + min(.30, .25 * depth) + .04)
            x = (self.rear + min(.30, .25 * depth)) + (x1 - self.rear - min(.30, .25 * depth)) * xs[ix[i]]
            z = np.where(wz > 0, mid + (np.minimum(self._r(x), self._r(x1)) - m - mid) * wz, z)
        C = np.stack([x, y, z], 1)
        D = np.stack([ex[i], ey[j], ez[k]], 1)
        last = np.array([len(ix) - 1, len(iy) - 1, len(iz) - 1])
        on = (G == 0) | (G == last)                                               # a point of a face looks straight out unless it lies in a fan
        D = np.where(on, np.sign(D + 1e-9), D)
        D = np.where((G == 0) & on, -1.0, D)
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        a, b = np.zeros(len(C)), np.full(len(C), 3.2)
        for _ in range(42):
            m = (a + b) / 2
            out = self.field(C + D * m[:, None]) > 0
            a, b = np.where(out, a, m), np.where(out, m, b)
        return C + D * a[:, None], F

    def piece(self, low, top, back, front=None, out=0.0, wide=0.0, rt=.03, rl=.03, core=.30, corner=0.0, rows=()):
        """A piece that stands before this body: its own block from ``low`` to ``top`` and back to ``back``, ``out`` further forward and ``wide`` wider on each
        side (its ``front`` may be another curve), its edges rounded by ``rt`` above and ``rl`` below."""
        return Body([(z, x + out) for z, x in (front or self.front)], [(back - .1, top), (self.nose + .2, top)], [(x, w + wide) for x, w in self.half], self.tuck, self.bow,
                    [(z, c + corner) for z, c in self.corner], [(low, back), (top, back)], low, rt, .02, rl, 0.0, tuple(rows), core, True)


# --------------------------------------------------------------------------------------------- a skin and its words
def _edges(T):
    """The edges inside a mesh -> (their two ends, the two triangles, the corner across in each)."""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    k = np.sort(E, 1)
    o = np.lexsort((k[:, 1], k[:, 0]))
    same = (k[o[1:]] == k[o[:-1]]).all(1)
    a, b = o[:-1][same], o[1:][same]
    n = len(T)
    far = np.concatenate([T[:, 2], T[:, 0], T[:, 1]])
    return E[a], a % n, b % n, far[a], far[b]


def _apart(V, N, i, j, true):
    """How far (as an angle) the shine halfway between two points is off the surface's own – and more, where the straight line between them cuts deep through a bend.
    Also the surface's point and normal there."""
    P = (V[i] + V[j]) / 2
    Q, M = true(P)
    n1, n2 = N[i], N[j]
    tilt = 4 * np.linalg.norm(P - Q, axis=1) / np.maximum(np.linalg.norm(V[i] - V[j], axis=1), 1e-6)
    m = n1 + n2
    m = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
    return np.linalg.norm(m - M, axis=1) + .2 * np.maximum(tilt - .12, 0), Q, M


def evened(V, T, N, true, most=.006, rounds=5, limit=1.6):
    """The triangles laid the way the surface bends, and more of them where the shine between two points would be off by more than ``most`` (an angle):
    a mirror image then runs on without a kink. ``true(P)`` -> (points on the surface, their normals). ``limit`` = at most so many times the triangles."""
    n0, cos = len(T), lambda t: _flat(V, t)
    for k in range(rounds):
        for _ in range(3 if k else 4):                                              # the other way across two triangles, where that follows the shape better
            E, t1, t2, c, d = _edges(T)
            now, new = np.split(_apart(V, N, np.r_[E[:, 0], c], np.r_[E[:, 1], d], true)[0], 2)
            A, B = np.stack([c, E[:, 0], d], 1), np.stack([d, E[:, 1], c], 1)
            now = now + .2 * np.maximum(np.maximum(_leaning(V, N, T[t1]), _leaning(V, N, T[t2])) - .08, 0)
            new = new + .2 * np.maximum(np.maximum(_leaning(V, N, A), _leaning(V, N, B)) - .08, 0)
            old = np.minimum(cos(T[t1]), cos(T[t2]))
            fine = np.minimum(cos(A), cos(B))
            nt = np.cross(V[T[t1, 1]] - V[T[t1, 0]], V[T[t1, 2]] - V[T[t1, 0]]) + np.cross(V[T[t2, 1]] - V[T[t2, 0]], V[T[t2, 2]] - V[T[t2, 0]])
            nt /= np.maximum(np.linalg.norm(nt, axis=1, keepdims=True), 1e-15)
            ok = np.ones(len(E), bool)
            for q in (A, B):
                m = np.cross(V[q[:, 1]] - V[q[:, 0]], V[q[:, 2]] - V[q[:, 0]])
                ok &= np.einsum("ij,ij->i", m, nt) > .85 * np.linalg.norm(m, axis=1) + 1e-12
                ok &= np.einsum("ij,ij->i", m, N[q].sum(1)) > 1.2 * np.linalg.norm(m, axis=1)
            gain = np.where(np.maximum(now, new) < .3 * most, .1 * most * (fine - old) / .1, now - new)
            ok &= (gain > .08 * most) & (fine > min(.03, 1) * 1) | ok & (fine > 2 * old) & (new < np.maximum(now, .5 * most))
            i = np.nonzero(ok)[0]
            if not len(i):
                break
            i = i[np.argsort(-gain[i], kind="stable")]
            used, take = np.zeros(len(T), bool), []
            for e, p, q in zip(i.tolist(), t1[i].tolist(), t2[i].tolist()):
                if not used[p] and not used[q]:
                    used[p] = used[q] = True
                    take.append(e)
            T = T.copy()
            T[t1[take]], T[t2[take]] = A[take], B[take]
        if k == rounds - 1 or len(T) > limit * n0:
            break
        E, *_r = _edges(T)
        E = np.sort(E, 1)
        off, P, M = _apart(V, N, E[:, 0], E[:, 1], true)
        cut = (M[:, 2] > -.75) & (off > most * np.maximum(1, .05 / np.maximum(np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1), 1e-6)))     # (a small thing need not be so even, nor one that looks at the road)
        if not cut.any():
            break
        at = {tuple(e): len(V) + i for i, e in enumerate(E[cut].tolist())}
        V, N = np.concatenate([V, P[cut]]), np.concatenate([N, M[cut]])
        out = []
        for a, b, c in T.tolist():
            x, y, z = at.get((min(a, b), max(a, b))), at.get((min(b, c), max(b, c))), at.get((min(c, a), max(c, a)))
            if x is None and y is None and z is None:
                out.append((a, b, c))
                continue
            while x is None or z is not None and y is None:                          # turned until the first side is one that is cut (and the second, when two are)
                a, b, c, x, y, z = b, c, a, y, z, x
            if y is None:
                out += [(a, x, c), (x, b, c)]
            elif z is None:
                out += [(x, b, y), (a, x, y), (a, y, c)]
            else:
                out += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
        T = np.array(out, int)
    return V, T, N


def _leaning(V, N, T):
    """How far (as an angle) a triangle leans off the shine its corners have: a needle across a bend does, and shows as a scratch."""
    g, n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), N[T].sum(1)
    c = np.einsum("ij,ij->i", g, n) / np.maximum(np.linalg.norm(g, axis=1) * np.linalg.norm(n, axis=1), 1e-15)
    return np.arccos(np.clip(c, -1, 1))


def _flat(V, T):
    """A triangle's shape: 0 = a needle, 1 = all sides equal."""
    a, b, c = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 1]], V[T[:, 0]] - V[T[:, 2]]
    s = (a * a).sum(1) + (b * b).sum(1) + (c * c).sum(1)
    return 2 * math.sqrt(3) * np.linalg.norm(np.cross(a, -c), axis=1) / np.maximum(s, 1e-15)


def slope(body, V, e=2e-4):
    """The field at points and its steepest way up."""
    n = len(V)
    f = body.field(np.concatenate([V, V + [e, 0, 0], V - [e, 0, 0], V + [0, e, 0], V - [0, e, 0], V + [0, 0, e], V - [0, 0, e]]))
    return f[:n], np.stack([f[n:2 * n] - f[2 * n:3 * n], f[3 * n:4 * n] - f[4 * n:5 * n], f[5 * n:6 * n] - f[6 * n:]], 1) / (2 * e)


def onto(body, V, steps=4):
    """Points moved the shortest way onto the body's true surface."""
    V = np.asarray(V, float)
    for _ in range(steps):
        f, g = slope(body, V)
        V = V - g * np.clip(f / np.maximum((g * g).sum(1), .2), -.03, .03)[:, None]
        if not len(f) or np.abs(f).max() < 2e-5:
            break
    return V


JOINTS = None                                                                        # a list while a test looks for light through them: (name, points of an edge, normals, radius)
GLASS = ("pane", "frit", "clear", "smoke", "screen")                                    # looked through: they stay one sheet


def _under(V, T, N, off, rounds=30):
    """The sheet ``off`` behind another one. Over a sharp crest it lies less deep: it would fold over itself there."""
    d, out = np.full(len(V), float(off)), np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    for _ in range(rounds):
        W = V - N * d[:, None]
        bad = np.einsum("ij,ij->i", np.cross(W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]]), out) <= 0
        if not bad.any():
            break
        d[np.unique(T[bad])] *= .7
        for _k in range(2):                                                          # and its neighbours a little: no steps
            low = d[T].mean(1)
            for c in range(3):
                np.minimum.at(d, T[:, c], low * 1.15)
    return W


def double(p, V0, T0, N0, r, depth, steps, share=.6, steel=.0015):
    """The other side of a panel (level "Full"): ``add_lips`` has rolled its edge down by ``r + depth``; the fold comes back up inside it, and the inner sheet closes
    it, ``share`` of that behind the outer one. ``V0, T0, N0`` = the sheet as it was before."""
    off, n, at = share * (r + depth), len(p.V), len(V0)
    V, T, N = [p.V, _under(V0, T0, N0, off)], [p.T, T0[:, ::-1] + n], [p.N, -N0]
    m = n + len(V0)
    for ring in loops(T0):
        k, ring = len(ring), np.asarray(ring)
        low = np.arange(at + steps * k, at + (steps + 1) * k)                         # the lip's last row, in the border's order
        at += (steps + 1) * k
        a = p.V[low] - p.N[low] * steel
        V += [p.V[low], a, a, a + N0[ring] * (r + depth - off)]                       # the fold's edge, and its way up on the inside
        N += [-N0[ring], -N0[ring], -p.N[low], -p.N[low]]
        i = np.arange(k)
        j = (i + 1) % k
        for x, y in ((m, m + k), (m + 2 * k, m + 3 * k)):
            T += [np.stack([x + j, x + i, y + i], 1), np.stack([x + j, y + i, y + j], 1)]
        q, u = m + 3 * k + i, m + 3 * k + j
        T += [np.stack([u, q, n + ring[i]], 1), np.stack([u, n + ring[i], n + ring[j]], 1)]
        m += 4 * k
    p.V, p.T, p.N = np.concatenate(V), np.concatenate(T), np.concatenate(N)


@dataclass
class Panel:
    """One panel of a cab at "Full", as it comes off (task 1017a; for ``tasks/1017`` g and for exploded views)."""
    name: str                                                                        # "CAB DOOR LEFT", "HATCH"; no two of a cab have the same
    part: Part
    node: str                                                                        # what it moves with
    zero: tuple                                                                      # its hinge, else the middle of it


def panels(parts, doors=None, hatch=()) -> list:
    """The skin of a cab at "Full" as single panels: every closed piece by itself, with a name of its own and its zero. ``doors`` and
    ``hatch`` = the model's: their hinges."""
    got = []
    for p in parts:
        if not p.panel:
            continue
        key = np.unique(np.round(p.V / 2e-5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
        of = together(int(key.max()) + 1, key[p.T])
        for k in np.unique(of):
            used, f = np.unique(p.T[of == k], return_inverse=True)
            got.append(replace(p, V=p.V[used], T=f.reshape(-1, 3), N=p.N[used], uv=None))
    out, seen = [], {}
    for q in got:
        lo, hi = q.V.min(0), q.V.max(0)
        side = (" REAR" if q.node in ("door_rl", "door_rr") else "") + (" LEFT" if lo[1] > -.05 else " RIGHT" if hi[1] < .05 else "")
        seen.setdefault((q.name + side, q.node), []).append(q)
    for (name, node), qs in seen.items():
        for i, q in enumerate(sorted(qs, key=lambda q: tuple(-q.V.mean(0)))):
            d = (doors or {}).get(node)
            zero = tuple(d.pivot) if d is not None else tuple(hatch[0]) if hatch and name.startswith("HATCH") else tuple(round(float(x), 3) for x in (q.V.min(0) + q.V.max(0)) / 2)
            out.append(Panel(f"{name} {i + 1}" if len(qs) > 1 else name, q, node, zero))
    return out


def two_sided(p, thick=.0015):
    """An open sheet with its other side and its edges (level "Full"); what is closed already stays as it is."""
    V, T = weld(p.V, p.T)
    rings = loops(T)
    if not rings:
        return p
    rings = loops(p.T)
    n, k0 = len(p.V), 2 * len(p.V)
    back = p.V - p.N * thick
    Vs, Ts, Ns = [p.V, back], [p.T, p.T[:, ::-1] + n], [p.N, -p.N]
    for ring in rings:
        ring, k = np.asarray(ring), len(ring)
        a, b = p.V[ring], back[ring]
        out = np.cross(np.roll(a, -1, 0) - np.roll(a, 1, 0), p.N[ring])
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
        i = np.arange(k)
        j = (i + 1) % k
        Vs += [a, b]
        Ns += [out, out]
        Ts += [np.stack([k0 + j, k0 + i, k0 + k + i], 1), np.stack([k0 + j, k0 + k + i, k0 + k + j], 1)]
        k0 += 2 * k
    more = np.concatenate([p.uv, p.uv, np.zeros((k0 - 2 * n, 2))]) if p.uv is not None else None
    q = replace(p, V=np.concatenate(Vs), T=np.concatenate(Ts), N=np.concatenate(Ns), uv=more)
    q.even = True
    return q


class TrueSkin(Skin):
    double = False                                                                    # at "Full": every panel has its inner sheet and its folded edge
    """A skin that knows its body: every point lies on the true surface and has its true normal, however few points there are."""
    def __init__(self, body, *a, even=0.0, rim=2, whole=False, **kw):
        self.body, self.even, self.rim, self.whole = body, even, rim, whole
        super().__init__(*a, **kw)

    def normals(self, P):
        g = slope(self.body, onto(self.body, np.asarray(P, float).reshape(-1, 3)), 4e-4)[1]
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)

    def shape(self, P, N):
        P = onto(self.body, P)
        return super().shape(P, N)

    def cut(self, name, cutter, mat, gap=0.004, r=0.0022, depth=0.012, node="body", lift=0.0, keep=True, minus=(), lip=True, take=None):
        if not self.whole:
            return super().cut(name, cutter, mat, gap, r, depth, node, lift, keep, minus, lip, take)
        more = .003 if keep and not take else 0.0                                     # no joints: every piece a little larger, so that no strip stays between two that were drawn a joint apart
        c, M = cutter(more), self.solid
        M = M ^ c
        for q in self.taken + list(minus):
            M = M - q
        self.taken.append(take(0.0) if take else c)
        return self.finish(name, M, mat, r, depth, node, lift, lip) if keep else None

    def finish(self, name, M, mat, r=0.0022, depth=0.012, node="body", lift=0.0, lip=True):
        keep, lips, self.lips = self.keep, self.lips, False
        up = np.array([1, 1, 0.0 if self.body.block else 1]) * lift                   # a block's top and foot stay at their height, so that the slots beside them stay even
        few = 0 < keep < 1 and self.even > .01 and mat in ("pane", "frit")             # glass and its frame at Normal: thinned by how far the outline may be off, so that no corner of a pane goes
        if few:
            self.keep = 1.0
        out = super().finish(name, M, mat, r, depth, node, 0.0, lip)
        if few and len(out.T) > 12:
            from .coarse import coarser
            used, T, _l = coarser(out.V, _one(out.V)[out.T], .0035, line=.0022)
            out.V, out.N, out.T = out.V[used], out.N[used], T
        self.keep, self.lips = keep, lips
        if self.keep < 1 and len(out.T) > 40 or self.even and len(out.T) > 1:
            def true(P):
                Q = onto(self.body, P)
                g = slope(self.body, Q, 4e-4)[1]
                return Skin.shape(self, Q, g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12))
            out.V, out.N = true(out.V)                                                # (thinning moves points: back they go)
            if self.even:                                                             # laid out before anything is lifted
                out.V, out.T, out.N = evened(out.V, out.T, out.N, true, self.even)
        out.V = out.V + out.N * up
        if lip and self.lips:
            was = out.V, out.T, out.N
            if JOINTS is not None:
                JOINTS.extend((name, out.V[q], out.N[q], r) for q in loops(out.T))
            add_lips(out, r, depth, self.rim)
            if self.double and mat not in GLASS:
                double(out, *was, r, depth, self.rim)
                out.panel = True
        out.even = bool(self.even)                                                    # (thinned already, as the surface wants it)
        out.skin = (id(self), lift) if self.whole else None                           # what is one sheet with its neighbours: thinned together (``far_off``)
        return out


def _outside(V, T, least=-.30):
    """Without the triangles that look back at the cab."""
    if not len(T):
        return V, T
    n, y = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), np.sign(V[T].mean(1)[:, 1])
    return weld(V, T[n[:, 0] + .5 * y * n[:, 1] > least * np.linalg.norm(n, axis=1)])


def pressing(fields=(), lines=(), bumps=()):
    """What is pressed into the sheet -> (height function, scores). ``fields`` = (x0, z0, x1, z1, corner, depth, soft) on the sides, −: inwards;
    ``lines`` = ([(x, z), …], drop, soft, side) a fold: below the line the sheet lies ``drop`` further in, fading over ``fade`` metres down;
    ``bumps`` = functions of the points."""
    def height(P):
        side = np.clip((np.abs(P[:, 1]) - .95) / .08, 0, 1)
        h = np.zeros(len(P))
        for x0, z0, x1, z1, r, depth, soft in fields:
            h += side * depth * smoothstep(-rect_sd(P[:, 0], P[:, 2], x0, z0, x1, z1, r) / soft)
        for xz, drop, soft, fade in lines:
            a = np.asarray(xz, float)
            z = np.interp(P[:, 0], a[:, 0], a[:, 1])
            d = z - P[:, 2]
            ends = smoothstep((P[:, 0] - a[0, 0]) / .10) * smoothstep((a[-1, 0] - P[:, 0]) / .10)
            h -= side * drop * ends * smoothstep(d / soft) * (1 - smoothstep((d - soft) / fade))
        for b in bumps:
            h += b(P)
        return h
    scores = []
    for x0, z0, x1, z1, r, _d, soft in fields:
        scores += [cutter(rect(x0, z0, x1, z1, r, 5), SIDE, a, b)(-q * soft) for q in (0, .5, 1) for a, b in ((.9, 1.5), (-1.5, -.9))]
    for xz, _drop, soft, _fade in lines:
        a = np.asarray(xz, float)
        for d in (0, soft * .25, soft * .5, soft * .75, soft):
            o = np.concatenate([a - [0, d], [[a[-1, 0], a[-1, 1] - .8], [a[0, 0], a[0, 1] - .8]]])
            scores += [cutter(o, SIDE, p, q)(0) for p, q in ((.9, 1.5), (-1.5, -.9))]
    return height, scores


class Shell:
    """One body as a skin. For traffic it is cut without joints, whole, and thinned at the end (``far_off``)."""
    ahead = 3.0                         # where the search for the front face starts, metres before x = 0: a train's cab is longer than a lorry's

    def __init__(self, cab, body: Body, height=None, scores=(), keep=.74, step=.085, fixed=False, tol=.0005):
        near = not cab.away
        V, F = body.cage(step, 7 if body.block else 5)
        V, F = smooth(V, F, 1)                                                        # smoothing takes a tight edge away unevenly: once smoothed, then back onto the true shape
        V, fine = onto(body, V), cab.close and body.block
        self.S = TrueSkin(body, V, F, solid=0, master=0, even=.0075 if cab.close else .036 if near else 0, rim=2 if cab.close else 1, tol=(.0003 if fine else tol) if cab.close else .0015, height=height, scores=scores, whole=not near,
                      keep=.55 * keep if cab.close else .27 * keep if near else 1.0, lips=near)
        self.S.double = cab.full
        if body.block:                                                                # a piece before the cab: its back is never seen, and is where the next piece is
            whole, self.S.surface = self.S.surface, lambda M: _outside(*whole(M))
        self.fixed = fixed                                                            # stays on the frame when the cab moves
        self.S.parts = cab.fixed if fixed else cab.out
        self.cab, self.B, self.out, self.near, self.clear = cab, body, self.S.parts, True, None
        self.holes = []                                                              # where one looks through the inner shell

    # -- outlines through the skin
    def f(self, outline, deep=.85):
        return cutter(np.asarray(outline, float), FRONT, self.B.nose - deep, self.B.nose + .4)

    def f2(self, outline, deep=.85):
        return both_y(self.f(outline, deep))

    def s2(self, outline, side=0, inner=.55):
        o = np.asarray(outline, float)
        if side:
            return cutter(o, SIDE, *((inner, 1.6) if side > 0 else (-1.6, -inner)))
        return both(o, SIDE, inner, 1.6)

    def by(self, look, outline, deep=.85, side=0):
        """``front`` = once, ``pair`` = left and right on the front, ``side`` = both sides, ``back`` = the back wall, ``roof``."""
        o = np.asarray(outline, float)
        if look == "back":
            return cutter(o, FRONT, self.B.rear - .3, self.B.rear + .45)
        if look == "roof":
            return cutter(o, TOP, self.B.top - .35, self.B.top + .3)
        return {"front": self.f, "pair": self.f2}[look](outline, deep) if look != "side" else self.s2(outline, side)

    def over(self, name, cutter_, mat="body", lift=.02, gap=.004, r=.003, depth=.02):
        """A piece that stands ``lift`` before the skin, which goes on under it."""
        n = len(self.S.taken)
        p = self.S.cut(name, cutter_, mat, gap=gap, r=r, depth=depth, lift=lift)
        del self.S.taken[n:]
        return p

    def seal(self, name, z0, z1, back, x0, mat="rubber", node="body"):
        """The rubber skirt behind the lower edge of this block, from corner to corner: nobody looks through the slot under it. ``back`` = how far behind the front;
        ``x0`` = where its ends lie."""
        z, a = self.B.low + .25, np.radians(np.linspace(-90, 90, 73 if self.cab.close else 25))
        D = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        lo, hi = np.zeros(len(a)), np.full(len(a), 2.0)
        for _ in range(22):
            m = (lo + hi) / 2
            inside = self.B.field([x0, 0, z] + D * m[:, None]) < -back
            lo, hi = np.where(inside, m, lo), np.where(inside, hi, m)
        P = [x0, 0, 0] + D * lo[:, None]
        P[:, 0] += (float(self.B.front_at(0, self.B.low + .03)) - float(self.B.front_at(0, z))) * D[:, 0]
        end = self.B.rear + .004                                                    # and on along the sides, to the back of the block
        P = np.concatenate([[[end, P[0, 1], 0]], P, [[end, P[-1, 1], 0]]])
        V = np.concatenate([P + [0, 0, z0], P + [0, 0, z1]])
        n = len(P)
        i = np.arange(n - 1)
        T = np.concatenate([np.stack([i, i + 1, i + 1 + n], 1), np.stack([i, i + 1 + n, i + n], 1)])
        if self.cab.full:                                                            # its other side comes with a thickness (``two_sided``)
            self.out.append(part(name, mat, V, T, 40, node))
            return
        self.out.append(part(name, mat, np.concatenate([V, V]), np.concatenate([T, T[:, ::-1] + len(V)]), 40, node))

    def backing(self, off=.05, mat="dark", keep=None):
        """The dark inside of this piece: what one sees through its joints. ``keep`` = a cutter for the part wanted."""
        if not self.near:
            return
        C = self.S.coarse(.008)
        C.__dict__.pop("surface", None)                                              # its own, not the whole skin's
        M = C.solid
        for w in self.holes:
            M = M - w
        V, T = C.surface(M ^ keep(0) if keep else M)
        if self.B.block and not self.cab.full:                                       # ("Full": closed below and behind too, or one looks out under it)
            V, T = _outside(V, T)
        N = self.S.normals(V)
        self.out.append(Part("JOINT BACK", mat, V - N * off, T, N))

    def cut(self, name, cutter_, mat="body", gap=.006, r=.003, depth=.020, lift=0.0, **kw):
        return self.S.cut(name, cutter_, mat, gap=gap, r=r, depth=depth, lift=lift, **kw)

    def panel(self, name, outline, look="front", mat="body", deep=.85, **kw):
        return self.cut(name, self.by(look, outline, deep), mat, **kw)

    # -- recesses
    def patch(self, outline, look, way, depth, deep=.85, grow=0.0, shrink=1.0, tilt=0.0):
        """The skin's own piece inside an outline, moved ``depth`` along ``way`` -> (rim points per ring, floor points, triangles, rings): a floor that
        follows the surface. The left side only when the look has two."""
        S = self.S
        c = self.f(outline, deep) if look in ("front", "pair") else self.s2(outline, 1) if look == "side" else self.by(look, outline)
        V, T = S.surface(S.solid ^ c(grow))
        n, y = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), np.sign(V[T].mean(1)[:, 1])
        out = {"side": y * n[:, 1], "back": -n[:, 0], "roof": n[:, 2]}.get(look, n[:, 0] + .5 * y * n[:, 1])
        V, T = weld(V, T[out > 0])                                                   # only the outside: a block before the cab has a back too
        if not self.near and len(T) > 60:
            from .kit import decimate
            V, T = decimate(V, T, 40)
        N = S.normals(V)
        w = np.asarray(way, float)
        w = w / np.linalg.norm(w)
        m = (V.max(0) + V.min(0)) / 2
        Q = V + (V - m) * (shrink - 1) * (1 - np.abs(w)) + w * depth
        if tilt:
            Q = Q + w * tilt * ((V[:, 2] - m[2]) / max(np.ptp(V[:, 2]), 1e-6))[:, None]
        return V, Q, N, T

    def sunk(self, name, outline, look="front", depth=.08, wall="dark", floor="dark", way=None, deep=.85, shrink=1.0, tilt=0.0, cut=True, gap=.004, hole=True, r=.004, lift=0.0):
        """A recess: the skin's piece set back, with walls. ``pair`` and ``side`` give both sides."""
        two = look in ("pair", "side")
        way = way or {"side": (0, -1, 0), "back": (1, 0, 0), "roof": (0, 0, -1)}.get(look, (-1, 0, 0))
        if cut:
            self.cut(name, self.by(look, outline, deep), "gloss", gap=gap, r=r, keep=False)
        V, Q, N, T = self.patch(outline, look, way, depth, deep, shrink=shrink, tilt=tilt)
        V = V + N * lift
        through = self.cab.full and (name == "INTAKE" or (name == "GRILLE" and isinstance(self.B, Tapered)))
        P = [] if through else [Part(name, floor, Q, T, N)]
        A, X, n = [], [], 0
        for ring in loops(T):
            a, b = V[ring] - N[ring] * .004, Q[ring]
            k = len(ring)
            i, j = np.arange(k), (np.arange(k) + 1) % k
            A += [a, b]
            X += [np.stack([i, j, k + i], 1) + n, np.stack([j, k + j, k + i], 1) + n]
            n += 2 * k
        P.append(part(name, wall, np.concatenate(A), np.concatenate(X), 40))
        if hole:
            self.holes.append(self.by(look, outline, .45 if look in ("front", "pair") else deep)(.012))
        P += [p.mirrored() for p in P] if two else []
        self.out += P
        return P

    # -- windows
    def pane(self, name, outline, look="side", band=.045, side=0, mat="pane", rubber=.007, lift=-.004):
        """A window: bent clear glass, a black printed edge on it, set a little deep in its rubber."""
        cut = lambda o: self.by(look, o, side=side)                                                                               # noqa: E731
        inner = _largest(cross(outline).offset(-band, m3.JoinType.Round, 2.0, 24))
        self.cut(name, cut(inner), mat, gap=0, lip=False, lift=lift)
        self.cut(name + " EDGE", cut(outline), "frit", gap=rubber, r=.0015, depth=.010, lift=lift)
        self.holes.append(cut(_largest(cross(outline).offset(-band * .6, m3.JoinType.Round, 2.0, 24)))())
        if self.near:                                                                                                            # the rubber lies in the joint
            self.seam(name + " RUBBER", outline, look, side=side, out=.0025, w=.0085, mat="rubber", deep=.004 - 2 * lift)

    def ring(self, outline, look="side", n=64, side=0):
        """An outline as points on the skin and their normals (the left side when there are two)."""
        o = resample(outline, n if self.near else 28)
        if look in ("front", "pair"):
            return front_line(self.S, o, self.ahead)
        if look == "back":
            return on_line(self.S, [(-9.0, y, z) for y, z in o], (1, 0, 0), 0)
        if look == "roof":
            return on_line(self.S, [(x, y, 9.0) for x, y in o], (0, 0, -1), 0)
        return side_line(self.S, o, 3.0 if side >= 0 else -3.0)

    def seam(self, name, outline, look="side", side=0, out=0.0, w=.006, mat="rubber", deep=.012, n=110):
        """Something soft lying along an outline: a seal in a joint."""
        P, N = self.ring(outline, look, n, side)
        s = [(-deep, -w), (out - .001, -w), (out, 0), (out - .001, w), (-deep, w)]
        p = bar(name, mat, P, s, N, closed=True)
        two = look in ("pair", "side") and not side
        self.out += [p, p.mirrored()] if two else [p]
        return p

    # -- things laid on the skin
    def on_front(self, yz):
        return front_line(self.S, yz, self.ahead)

    def on_side(self, xz):
        return side_line(self.S, xz)

    def strip(self, name, mat, line, section, look="front", lift=0.0, two=False, angle=30):
        """A moulding along a line on the front (y, z) or the side (x, z); ``section`` = (out, across)."""
        line = [tuple(p) for p in line]
        line = line if self.near else line[::max(1, len(line) // 4)]
        P, N = front_line(self.S, line, self.ahead) if look == "front" else side_line(self.S, line)
        p = bar(name, mat, P + N * lift, section, N, angle=angle)
        self.out += [p, p.mirrored()] if two or look == "side" else [p]
        return p

    def frame(self, name, mat, outline, section, look="front", n=100):
        """A frame along the edge of an opening."""
        P, N = self.ring(outline, look, n)
        p = bar(name, mat, P, section, N, closed=True)
        self.out += [p, p.mirrored()] if look in ("pair", "side") else [p]

    def across(self, name, mat, outline, zs, section, back=.010, n=15, pair=False, bend=0.0, short=0.0):
        """Bars across an opening, each as long as it is there; they follow the front ``back`` behind it; ``bend`` = the middle this much higher."""
        if not self.near:
            n, zs = 5, list(zs)[::2]
        o, B = np.asarray(outline, float), self.B
        for z in zs:
            ys = span(o, z)
            if ys is None:
                continue
            y = np.linspace(ys[0] + short, ys[1] - short, n)
            zz = z + bend * (1 - (y / max(abs(ys[0]), abs(ys[1]))) ** 2)
            x = B.front_at(y, zz)
            P = np.stack([x - back, y, zz], 1)
            N = np.stack([np.ones(n), -np.gradient(x, y), 0 * y], 1)
            p = bar(name, mat, P, section, N)
            self.out += [p, p.mirrored()] if pair else [p]

    def upright(self, name, mat, outline, ys, section, back=.010, n=6, pair=False, lean=0.0):
        """Bars up and down in an opening; ``lean`` = how far the upper end stands sideways, away from the middle."""
        if not self.near:
            n, ys = 2, list(ys)[::3]
        o, B = np.asarray(outline, float)[:, ::-1], self.B
        for y in ys:
            zs = span(o, y + 1e-4)                                          # (never through a corner of the outline)
            if zs is None:
                continue
            z = np.linspace(*zs, n)
            q = y + lean * np.sign(y) * (z - zs[0])
            P = np.stack([B.front_at(q, z) - back, q, z], 1)
            p = bar(name, mat, P, section, [1.0, 0, 0])
            self.out += [p, p.mirrored()] if pair else [p]

    def mesh(self, name, mat, outline, back=.05, cell=(.080, .030), web=.007, slant=.4, thick=.012, pair=False):
        """A pressed grille: rows of slots, each row half a cell on, their ends slanted, bent with the front."""
        c = cross(outline)
        if self.cab.away:
            M, back = c.simplify(.01), .3 * back
        else:
            (w, h), o = cell, np.asarray(outline, float)
            if not self.cab.close:                                                  # from further off: fewer, larger holes, the same share of dark
                a, b = (3.0, 2.4) if name.startswith("INTAKE") else (1.8, 1.5)
                w, h, web = a * w, b * h, .87 * a * web
            z0, z1, y0, y1 = o[:, 1].min(), o[:, 1].max(), o[:, 0].min(), o[:, 0].max()
            a, b, s = (w - web) / 2, (h - web) / 2, slant * (h - web) / 2
            holes = []
            for k in range(int((z1 - z0) / h) + 2):
                z = z0 + (k + .5) * h
                way = 1 if k % 2 else -1
                for q in range(int((y1 - y0) / w) + 3):
                    y = y0 + (q + (.5 if k % 2 else 0)) * w
                    holes.append(np.array([(y - a - way * s, z - b), (y + a - way * s, z - b), (y + a + way * s, z + b), (y - a + way * s, z + b)]))
            M = c - (m3.CrossSection(holes) ^ c.offset(-web * .7, m3.JoinType.Miter, 2.0))
        p = solid(name, mat, prism(M, FRONT, -thick, 0.0), 50)
        p.V[:, 0] += self.B.front_at(p.V[:, 1], p.V[:, 2]) - back
        self.out += [p, p.mirrored()] if pair else [p]

    def radiator(self, outline, back=.11, top=9.0):
        """What stands behind a grille: a cooler with its fins, dark."""
        o = np.asarray(outline, float)
        y1, z0, z1 = np.abs(o[:, 0]).max() - .03, o[:, 1].min() + .01, min(o[:, 1].max() - .01, top)
        x = float(self.B.nose_at(y1, (z0 + z1) / 2)) - back
        self.out.append(rbox("COOLER", "dark", (.03, 2 * y1, z1 - z0), (x - .02, 0, (z0 + z1) / 2), .004, 0))
        if self.near:
            self.out += [rbox("COOLER TUBE", "chassis", (.012, 2 * y1 - .02, .007), (x, 0, z), 0, 0) for z in np.arange(z0 + .02, z1 - .01, .026)]

    # -- lamps
    def headlamp(self, name, outline, way=(-1, -.25, 0), depth=.15, modules=(), lines=(), fins=(), deep=.85, bezel="bezel", shrink=.90, tilt=0.0, cover="clear", lift=0.0, floor=None):
        """A lamp unit on both sides: a bent clear cover, its housing, and what stands in it.
        ``modules`` = (lamp, kind, y, z, radius, lens?, how far behind the cover); ``lines`` = (lamp, kind, [(y, z) …], radius, behind): rods of
        light; ``fins`` = (z or [(y, z) …], how deep, how thick): blades of the housing between them."""
        cab = self.cab
        self.cut(name + " COVER", self.f2(outline, deep), cover, gap=.006, r=.004, depth=.022, lift=lift)
        self.sunk(name, outline, "pair", depth, bezel, floor or bezel, way, deep, shrink, tilt, cut=False, lift=lift)
        L, lamps = [], []
        for nm, kind, y, z, r, lens, behind in modules:
            P, _n = front_line(self.S, [(y, z)])
            c = P[0] - [behind, 0, 0]
            L += bowl("INDICATOR" if kind == "indicator" else name, nm, c, r, .75 * r, 1, lens)
            if self.near:                                                                                                        # a square mask round each
                q = 1.22 * r
                M = m3.CrossSection([rect(y - q, z - q, y + q, z + q, .3 * r, 3)]) - cross(circle(y, z, r + .004, 24))
                m = solid(name + " MASK", "gloss" if lens else "bezel", prism(M, FRONT, c[0] - .012, c[0] + .004), 40)
                L.append(m)
            lamps.append(round_lamp(nm, kind, c, r, function="left" if kind == "indicator" else ""))
        for nm, kind, yz, r, behind in lines:
            yz = yz if self.near else yz[::max(1, len(yz) - 1)]
            g = tagged(light_bar(self.S, "DAY LIGHT", yz, r if self.near else max(r, .012), behind, "lens_amber" if kind == "indicator" else "white_lamp"), nm, "source" if self.near else "face")
            L.append(g)
            lamps.append(lamp_over(nm, kind, [g], function="left" if kind == "indicator" else ""))
        if self.near:
            for yz, d, t in fins:
                P, N = front_line(self.S, yz)
                L.append(bar(name + " FIN", bezel, P - [.012, 0, 0], [(-d, -t), (0, -t * .4), (0, t * .4), (-d, t)], [1.0, 0, 0]))
        cab.pair(L, lamps, self.fixed)

    def marker(self, x, z, name="side_1.L", kind="side_marker", fn="", size=(.13, .04, .020), mat="reflex_amber"):
        P, N = side_line(self.S, [(x, z)])
        p = tagged(dress(self.S, "SIDE MARKER", mat, P[0] + N[0] * .008, N[0], size, .006), name, "face")
        self.cab.pair([p], [lamp_over(name, kind, [p], (0, 1, 0), function=fn)], self.fixed)

    def roof_marker(self, x, y, mat="lens_white"):
        P, _N = on_line(self.S, [(x, y, 9)], (0, 0, -1), 0)
        k = sum(q.kind == "outline_front" for q in self.cab.lamps) // 2 + 1
        p, q = lamp_box("MARKER LAMP", f"outline_front_{k}.L", "outline_front", (.05, .13, .03), P[0] + [0, 0, .012], (1, 0, 0), .012, mat)
        self.cab.pair([p], [q])

    # -- on the front and the sides
    def badge(self, z, h=.16):
        P, N = front_line(self.S, [(0, z)])
        self.out += fr_badge(P[0], N[0], h, self.near)

    def plate(self, z, out=.006):
        P, N = front_line(self.S, [(0, z)])
        self.out += number_plate(P[0] + N[0] * out, N[0])

    def handle(self, x, z, w=.27, h=.150, mat="black", rise=.02):
        """A door handle: a bowl pressed into the door with a hand's room in it, a grip across it that stands free of its floor, a lock beside it."""
        o = rounded([(x - w / 2, z - h / 2), (x + w / 2, z - h / 2 + rise), (x + w / 2, z + h / 2 + rise), (x - w / 2, z + h / 2)], .045, 5)
        self.sunk("HANDLE POCKET", o, "side", .056, "body", "body", shrink=.66, gap=.002, r=.006, hole=False)
        xs = np.linspace(-.45, .45, 9)
        P, N = side_line(self.S, [(x + w * q, z + .012 + rise * q) for q in xs])
        lift = .002 - .020 * np.abs(xs / .45) ** 4
        L = [bar("DOOR HANDLE", mat, P + N * lift[:, None], [(-.012, -.017), (-.002, -.021), (.008, -.014), (.010, .008), (.002, .021), (-.012, .017)], N)]
        if self.cab.close:
            P, N = side_line(self.S, [(x + w * .40, z - h * .16)])
            L.append(dress(self.S, "DOOR HANDLE LOCK", "steel", P[0] - N[0] * .020, N[0], (.022, .022, .020), .008))
        self.cab.pair(L)

    def flare(self, over, half=1.0, w=.085, out=.030, mat="black", to=-.62, lip=.030):
        """The wheel arch as a piece on top: a moulding with a body of its own along the line ``over`` (x, z), thick at the wheel and thin at the door."""
        a = np.asarray(over, float)[::1 if self.near else 4]
        a = a[a[:, 0] > to]
        P, N = side_line(self.S, a)
        P[:, 1] = np.maximum(P[:, 1], np.median(P[:, 1]) - .02)
        N[:] = [0, 1.0, 0]
        # across: + away from the wheel
        c = np.array([a[:, 0].mean(), a[:, 1].min()])
        t = np.gradient(P, axis=0)
        side = np.cross(N, t)
        sign = 1.0 if np.einsum("ij,ij->i", side[:, [0, 2]], a - c).mean() > 0 else -1.0
        sec = [(-.060, -lip), (out - .012, -lip), (out, .012 - lip), (out * .92, .010), (out * .55, w * .62), (.006, w), (-.006, w)]
        p = bar("ARCH FLARE", mat, P, [(q, sign * v) for q, v in sec], N, angle=28)
        self.out += [p, p.mirrored()]

    def rear_arch(self, x, z, r, a0, a1, y=1.215, wide=.10, thick=.045, mat="black"):
        """The arch behind the wheel, on the frame: it takes over where the cab's flare ends and runs down to the skirt."""
        a = np.radians(np.linspace(a0, a1, 14 if self.near else 4))
        ring = [(x + (r + thick) * math.cos(q), z + (r + thick) * math.sin(q)) for q in a] + [(x + r * math.cos(q), z + r * math.sin(q)) for q in a[::-1]]
        p = plate("ARCH REAR", mat, np.array(ring[::-1]), SIDE, y - wide, y, .008 if self.near else 0)
        self.cab.fixed += [p, p.mirrored()]

    def wipers(self, z, feet, blade=.66, rise=.09, foot=-.055):
        """Wipers at rest along the lower edge of the screen: a stout bent arm from the shelf, the blade lying on the glass."""
        L = []
        for y in feet:
            tip, end = (y - blade * .55, z + rise * .75), (y - blade - .06, z + rise * .35)
            (F, T), (Nf, Nt) = front_line(self.S, [(y, z + foot), tip])
            k, _nk = front_line(self.S, [(y - .05, z + rise)])
            L.append(revolve("WIPER FOOT", "black", [(0, .035), (.020, .034), (.026, .020), (.026, 0)], 16, "z").moved(t=F + [0, 0, -.004]))
            L.append(tube("WIPER", "black", [F + [0, 0, .015], F * .45 + k[0] * .55 + [.045, 0, .012], k[0] + [.050, 0, .010], T + Nt * .034], .013, 8, spline=4))
            b, bn = front_line(self.S, [(y - .03 + (end[0] - y + .03) * s, z + rise * .85 + (end[1] - z - rise * .85) * s) for s in np.linspace(0, 1, 11)])
            L.append(bar("WIPER BLADE", "black", b + bn * .010, [(.020, -.008), (.020, .008), (.004, .012), (-.009, .002), (-.009, -.002), (.004, -.012)], bn))
        self.out += L if self.near else L[1::3] + L[2::3]

    def steps(self, outline, treads, deep=.26, mat="black", lamp=True):
        """The way in: a deep well in the side, treads of punched plate with a bright nose, a small light over them."""
        o = np.asarray(outline, float)
        self.sunk("STEP WELL", o, "side", deep, "chassis", "black", gap=0, r=.006)
        side = []
        for z in treads:
            got = span(o, z + .012) or (o[:, 0].min(), o[:, 0].max())
            a, b = got[0] + .006, got[1] - .006
            P, _N = side_line(self.S, [((a + b) / 2, max(z + .02, o[:, 1].min() + .03))])
            y1 = float(P[0][1]) - .004
            holes = [rect(p - .018, q - .008, p + .018, q + .008, 0, 1) for p in np.arange(a + .06, b - .05, .095) for q in np.arange(y1 - deep + .10, y1 - .05, .075)] if self.cab.close else ()
            side += [plate("STEP", mat, rect(a, y1 - deep + .01, b, y1, .012, 3), TOP, z - .028, z, .003 if self.near else 0, holes=holes),
                     rbox("STEP GRIP", "alu", (b - a - .02, .016, .012), ((a + b) / 2, y1 - .006, z - .004), .003, 1)]
        if lamp and self.near:
            top = o[:, 1].max()
            a, b = span(o, top - .03) or (o[:, 0].min(), o[:, 0].max())
            side.append(rbox("STEP LIGHT", "lens_white", (.09, .03, .015), ((a + b) / 2, float(P[0][1]) - .09, top - .012), .004, 1))
        self.cab.pair(side, (), self.fixed)

    def arch(self, over, trim=.07, to=-.62, mat="black", lift=.014, keep_from=-9.0):
        """The wheel opening: everything under the line ``over`` [(x, z) from its front foot to the back wall] is gone; a flare of ``trim`` along it as
        far back as ``to``."""
        o = np.asarray(list(over) + [(over[-1][0], -1.0), (over[0][0], -1.0)], float)
        gone = cross(o)
        self.gone = cutter(o, SIDE, -1.7, 1.7)
        self.cut("ARCH", self.gone, "body", gap=0, keep=False, lip=False)
        self.holes.append(self.gone(.0))
        self.clear = cutter(np.asarray(_largest(gone.offset(.09, m3.JoinType.Round, 2.0, 24)), float), SIDE, -1.7, 1.7)     # what lines the cab stays off the wheel
        if trim:
            band = (gone.offset(trim, m3.JoinType.Round, 2.0, 32) - gone.offset(-.02, m3.JoinType.Miter, 2.0)) ^ cross(rect(to, self.B.low - .1, over[0][0] + trim + .1, 3, 0))
            self.cut("ARCH TRIM", both(_largest(band), SIDE, .55, 1.6), mat, gap=.004, r=.008, depth=.055, lift=lift)

    def room(self, name, cutter_):
        """Room for something that is not the cab's: skin and what lies behind it are gone there."""
        self.cut(name, cutter_, keep=False, gap=0, lip=False)
        self.holes.append(cutter_(.0))

    def rest(self, name="CAB", mat="body"):
        self.S.rest(name, mat, r=.003, depth=.022)


def both_y(one):
    return lambda off=0.0: one(off) + one(off).mirror([0, 1, 0])


# --------------------------------------------------------------------------------------------- free shapes
def sheet(name, mat, fn, nu=12, nv=10, thick=.018, near=True, angle=40):
    """A bent sheet: ``fn(u, v)`` (0 … 1 each) -> points, the outside where du x dv points; closed with its edges."""
    nu, nv = (nu, nv) if near else (max(3, nu // 3), max(3, nv // 3))
    U, W = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    P = np.asarray(fn(U, W), float)
    P = np.moveaxis(P, 0, -1) if P.shape == (3, *U.shape) else P
    V = P.reshape(-1, 3)
    F = np.array([(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)])
    N = vertex_normals(V, tris(F))
    n = len(V)
    edge = [i * nv for i in range(nu)] + [(nu - 1) * nv + j for j in range(1, nv)] + [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + [j for j in range(nv - 2, 0, -1)]
    a, b = np.array(edge), np.roll(edge, -1)
    T = np.concatenate([tris(F), tris(F)[:, ::-1] + n, np.stack([b, a, a + n], 1), np.stack([b, a + n, b + n], 1)])
    return part(name, mat, np.concatenate([V, V - N * thick]), T, angle)


def prismed(name, mat, outline, w0, w1, side=1, frame=None):
    """A thick plate: across the truck (y, z) at x from w0 to w1, on the left or right; or in ``frame``."""
    o = np.asarray(outline, float)
    if frame is None:
        frame, o = FRONT, o * [side, 1] if side > 0 else (o * [-1, 1])[::-1]
    return plate(name, mat, o, frame, min(w0, w1), max(w0, w1), .003)


def soft_box(name, mat, size, at=(0, 0, 0), hollow=.0, near=True, taper=.12, r=.03):
    """A housing with soft edges, narrower at its front (+x)."""
    L, _w, _h = size
    return rbox(name, mat, size, at, min(r, .45 * min(size)), 2 if near else 1, taper=lambda V: V * np.stack([np.ones(len(V)), *([1 - taper * (V[:, 0] / L + .5)] * 2)], 1))


# --------------------------------------------------------------------------------------------- what stands between cab and frame
@dataclass
class Link:
    """One thing between the frame and the cab: its foot ``a`` stays on the frame, its head ``b`` goes with the cab. ``kind`` = bellows, coil, damper,
    cylinder, lock, hose. :func:`link_parts` draws it at any two places, so it follows the cab by itself."""
    name: str
    kind: str
    a: tuple
    b: tuple
    r: float = .03
    mat: str = "chassis"
    sag: tuple = ()                                                                     # a hose: where its loop hangs
    stroke: float = 0.  # positive for the two-stage tilt ram


def _along(p, a, b):
    """A shape drawn up from 0 along z -> from a towards b."""
    d = np.asarray(b, float) - a
    d = d / np.linalg.norm(d)
    x = np.cross([0, 1.0, 0], d) if abs(d[1]) < .9 else np.cross([1.0, 0, 0], d)
    x /= np.linalg.norm(x)
    return p.moved(np.stack([x, np.cross(d, x), d], 1), a)


def link_parts(k: Link, a=None, b=None, near=True) -> list:
    """The link between ``a`` and ``b`` (else its own places at rest)."""
    a, b = np.asarray(k.a if a is None else a, float), np.asarray(k.b if b is None else b, float)
    L, L0, n = float(np.linalg.norm(b - a)), float(np.linalg.norm(np.subtract(k.b, k.a))), 20 if near else 8
    r = k.r
    if k.stroke:
        from .cab_behind._cradle import ram
        return ram(k, a, b)
    if k.kind == "bellows":
        q = min(r * 1.12, r * (L0 / L) ** .35)                                               # two folds, fatter when pressed
        prof = [(0, L), (r * .62, L), (r * .62, L - .012)] + [(q * (.80 + .20 * abs(math.sin(t))), L - .012 - (L - .040) * t / (2 * math.pi)) for t in np.linspace(.35, 2 * math.pi - .35, 15)] \
            + [(r * .66, .028), (r * .58, 0), (0, 0)]
        return [_along(revolve(k.name, "rubber", prof, n, "z"), a, b)] + [_along(revolve(k.name + " PLATE", "steel", [(0, z + .010), (r * .78, z + .010), (r * .78, z), (0, z)], n, "z"), a, b) for z in ((0, L - .010) if near else ())]
    if k.kind == "coil":
        t = np.linspace(0, 1, 70 if near else 12)
        w = 2 * math.pi * 5 * t
        P = np.stack([r * np.cos(w), r * np.sin(w), .02 + (L - .04) * t], 1)
        return [_along(tube(k.name, k.mat, P, .0085, 6), a, b)] + [_along(revolve(k.name + " SEAT", "chassis", [(0, z + .016), (r * 1.25, z + .016), (r * 1.25, z), (0, z)], n, "z"), a, b) for z in (0, L - .016)]
    if k.kind in ("damper", "cylinder"):
        barrel = min(.62 * L0, L - .06)
        out = [_along(revolve(k.name, k.mat, [(0, barrel), (r * .55, barrel), (r, barrel - .010), (r, .03), (0, .03)], n, "z"), a, b),
               _along(revolve(k.name + " ROD", "chrome", [(0, L), (r * .42, L), (r * .42, .04), (0, .04)], max(8, n // 2), "z"), a, b)]
        if near:
            out += [revolve(k.name + " EYE", "rubber", [(0, .022), (r * .9, .022), (r * .9, -.022), (0, -.022)], 14, "y").moved(t=q) for q in (a, b)]
        return out
    if k.kind == "lock":
        out = [_along(revolve(k.name, "steel", [(0, L), (r, L), (r, 0), (0, 0)], max(8, n // 2), "z"), a, b)]
        if near:
            out += [rbox(k.name + " HOUSING", "castiron", (.095, .075, .11), a + [0, 0, .035], .014, 1), rbox(k.name + " CLAW", "castiron", (.07, .05, .05), b - [0, 0, .01], .010, 1)]
        return out
    m = np.asarray(k.sag, float) + ((b - k.b) * .5 if len(k.sag) else 0)
    return [tube(k.name, k.mat, [a, a * .55 + m * .45 + [0, 0, -.03], m, b * .55 + m * .45 + [0, 0, -.03], b], r, 6 if near else 4, spline=5 if near else 2)]


def turned(parts, R, at, t=(0, 0, 0)):
    """Parts turned about a place and moved."""
    R, at = np.asarray(R, float), np.asarray(at, float)
    return [p.moved(R, at - R @ at + np.asarray(t, float)) for p in parts]


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])


# --------------------------------------------------------------------------------------------- the cab
@dataclass
class CabModel:
    """A finished cab. ``back`` = x of its back wall, ``under`` = z of its underside there, ``roof`` = z of its roof, ``high`` = its highest part,
    ``nose`` = its foremost x, ``width`` = over the bodywork, without mirrors. ``mounts`` = {name: (place, direction)} for what is put on it."""
    cab: list                                    # what moves with the cab
    fixed: list                                  # what stays on the frame: bumper, steps, wheel houses, the springs' feet
    links: list                                  # what follows both: :class:`Link`
    lamps: list
    doors: dict
    steer: tuple
    skin: object
    back: float
    under: float
    roof: float
    high: float
    nose: float
    width: float
    mounts: dict
    logo: list = field(default_factory=list)
    pivot: tuple = (1.36, 0.0, 1.0)              # it tilts forward about this line (along y) ...
    tilt: float = 62.0                           # ... so many degrees, once the hatch is open
    hatch: tuple = ()                            # the hatch: (its hinge's place, degrees, names of its parts)
    travel: dict = field(default_factory=dict)   # on its springs: "up" (down, up) in metres, "nod" and "lean" in degrees each way
    close: bool = True
    ties: list = field(default_factory=list)     # the links as they stand at rest

    station: tuple = ()
    carrier: list = field(default_factory=list)  # sprung frame stays down on tilt

    @property
    def parts(self) -> list:
        return self.cab + self.fixed + self.carrier + self.ties

    def posed(self, up=0.0, nod=0.0, lean=0.0, tilt=0.0, hatch=0.0) -> list:
        """The parts with the cab moved: ``up`` metres, ``nod`` degrees nose down, ``lean`` degrees to the left, ``tilt`` and ``hatch`` 0 … 1. Springs, dampers, tilt
        cylinder and hoses go along."""
        out, at = list(self.cab), np.asarray(self.pivot, float)
        if hatch and self.hatch:
            hinge, deg, names = self.hatch
            is_it = [p.name.startswith(names) and p.V[:, 0].min() > hinge[0] - .45 for p in out]
            out = [q for p, k in zip(out, is_it) for q in (turned([p], _ry(-math.radians(deg * hatch)), hinge) if k else [p])]
        mid = np.array([(self.pivot[0] + self.back) / 2, 0, self.pivot[2]])                   # nods and leans about the middle of its four springs
        R1 = _ry(math.radians(nod)) @ _rx(-math.radians(lean))
        R2 = _ry(math.radians(self.tilt * tilt))
        if nod or lean or up:
            out = turned(out, R1, mid, (0, 0, up))
        if self.carrier:
            at = R1 @ (at - mid) + mid + [0, 0, up]
        if tilt:
            out = turned(out, R2, at)
        if self.carrier:
            from .cab_behind._cradle import release
            out += turned([p.moved(t=(-release(tilt * self.tilt), 0, 0)) if p.name == "CAB LOCK CLAW" else p
                           for p in self.carrier], R1, mid, (0, 0, up))

        def head(b):
            b = R1 @ (np.asarray(b, float) - mid) + mid + [0, 0, up]
            return R2 @ (b - at) + at
        ties = []
        for k in self.links:
            b = head(k.b)
            if self.carrier and k.kind != "cylinder":
                ties += link_parts(k, None, R1 @ (k.b - mid) + mid + [0, 0, up], self.close)
            elif k.kind == "lock" and tilt:                                                     # open: the hook stays with the cab
                ties += turned([p for p in link_parts(k, near=self.close) if p.name.endswith("CLAW")], R2, at) + [p for p in link_parts(k, near=self.close) if p.name.endswith("HOUSING")]
            elif tilt > .05 and k.kind in ("bellows", "coil") or tilt > .05 and k.name.startswith("CAB REAR DAMPER"):       # they let go of the cab
                ties += link_parts(k, near=self.close)
            else:
                ties += link_parts(k, None, b, self.close)
        return out + self.fixed + ties


@dataclass(frozen=True)
class CabSize:
    id: str
    title: str
    says: str = ""


@dataclass(frozen=True)
class CabType:
    """A type of cab: ``make(size, level, doors, look)`` -> ``CabModel``. A file of ``cabs/`` with a line ``CAB = CabType(…)`` is found by itself."""
    id: str
    title: str
    sizes: tuple
    make: object
    colour: str = "RAL 9010"
    frame: float = 1.02                      # what its seam was drawn on: the frame's upper edge, the front axle's height, the tyre's radius
    axle: float = .496
    tyre: float = .507


def cabs() -> dict:
    """{id: CabType} of every file in ``cabs/`` that has one."""
    out = {}
    for m in sorted(pkgutil.iter_modules(_cabs.__path__), key=lambda m: m.name):
        c = getattr(importlib.import_module(f"{_cabs.__name__}.{m.name}"), "CAB", None)
        if c is not None:
            out[c.id] = c
    return out


FULL = "full"
LEVELS = ("close", "near", "light", "distant")                                         # 1 – 5 m, 5 – 25, 25 – 70, 70 – 250 (task 0885's table)
CLOSE, NEAR, LIGHT, DISTANT = 120000, 25000, 6500, 900                                # the most triangles of a cab at each


def cab(kind: str, size: str = "", level: str = "near", drive: str = "left", **choices) -> CabModel:
    """One cab at one level: ``full`` (both sides of every sheet, nothing thinned), ``close`` (1 – 5 m), ``near`` (5 – 25 m, the same drawing thinned), ``light``
    (25 – 120 m); ``size`` = one of its ``sizes``, else its first; ``drive`` = the side the driver sits on."""
    from .kit import at_level, thinned
    if level not in (FULL, *LEVELS):
        raise ValueError(f"no level '{level}': one of {', '.join((FULL, *LEVELS))}")
    c = cabs()[kind]
    size = size or c.sizes[0].id
    if size not in [s.id for s in c.sizes]:
        raise ValueError(f"{c.title} has no size '{size}': one of {', '.join(s.id for s in c.sizes)}")
    if level == FULL:
        r = cab_room.room(kind, size, drive, **{k: v for k, v in choices.items() if k not in ("split", "open_doors")})
    with at_level("near"), driven_from(drive, r.blocks[0].vent if level == FULL else ()):      # the kit's simple shapes know these two
        m = c.make(size, level, **choices)
    if level == FULL:
        from . import cab_move
        from .cab_behind import _frame, _cradle
        if m.station:
            dx, dz = cab_move.HINGE.get(kind, (0., 0.))
            m.pivot = (m.pivot[0]+dx, 0., m.pivot[2]+dz)
            _cradle.draw(m, r, m.station)
        _frame.draw(m, r)
        m.cab, m.fixed, m.carrier, m.ties = ([p if p.mat in GLASS or p.lamp else true_sides(two_sided(p)) for p in q] for q in (m.cab, m.fixed, m.carrier, m.ties))
        if m.station:
            _cradle.recess(m)
    elif level == "close":                                                              # what one only sees dark, through a gap or a pane, needs no fine skin
        m.cab, m.fixed = ([thinned(p, .35) if p.name in BEHIND and len(p.T) > 200 else p for p in q] for q in (m.cab, m.fixed))
    else:
        n, k = len(m.cab), len(m.cab) + len(m.fixed)
        tag = {id(p): 0 if i < n else 1 if i < k else 2 for i, p in enumerate(m.parts)}
        if level == "near":
            got = fewer(m.parts, NEAR, tag, flare=.3 if kind == "town" else .6)
        else:
            got, m.off = far_off(m.parts, level, tag)
        m.cab, m.fixed, m.ties = ([p for p, t in got if t == q] for q in (0, 1, 2))
    return m


def as_module(kind: str, v, size: str = "", **more):
    """The cab as the frame of a truck wants it (``tasks/0883/TRUCK-API.md``): ``make(v)`` of a file in ``cabs/`` -> kit.Model."""
    from .kit import Model
    drive = v._got.get("drive", "left")                                               # (only a truck driven from the right says it: ``truck_space.cab_values``)
    if v.level == "room":                                                             # ``cab_room.room_of`` measures it: only notes come back
        with driven_from(drive):
            return cabs()[kind].make(size or v.cab_size, "room", **more)
    c = cab(kind, size or v.cab_size, v.level, drive, split=v.split, open_doors=("door_fl" if drive == "left" else "door_fr",) if v.doors == "driver" else (), **more)
    if v.split:                                                                       # in parts: the cab moves on its springs (task 0886)
        from . import cab_move
        parts, doors, springs = cab_move.split(c, kind)
        return Model(parts, skin=c.skin, lamps=c.lamps, doors=doors, logo=c.logo, steer=c.steer, made=True, springs=springs)
    return Model(c.parts, skin=c.skin, lamps=c.lamps, doors=c.doors, logo=c.logo, steer=c.steer, made=True)


BEHIND = ("FRONT WALL", "JOINT BACK", "INNER SHELL", "INTAKE", "FOG LAMP POCKET", "WHEEL HOUSE", "CURTAIN", "BUNK", "STEP WELL")
# what nobody sees from 5 metres, by the start of its name
SMALL = ("DOOR SEAL", "MIRROR RIM", "CAB SPRING", "CAB LOCK HOOK", "TUNNEL RIB", "COOLER TUBE", "STEP GRIP", "HEAD LAMP FIN", "HEAD LAMP RING", "INSTRUMENTS", "PILLOW", "STEERING COLUMN",
         "VISOR FOOT", "FAIRING STAY", "INTAKE RIB", "INTAKE TRIM", "ANTENNA", "STEP LIGHT", "CURTAIN", "BUNK BASE", "ROOF SHELF", "CAB DAMPER ROD", "WIPER FOOT")
UNDER = ("CAB REAR", "CAB FRONT", "CAB LOOM", "CAB LOCK", "CAB ROLL", "CAB HINGE", "CAB TILT", "INNER SHELL", "SEAT", "STEERING WHEEL")      # in the shade, under or in the cab: thinned most
HIDDEN = ("BUNK", "DASHBOARD", "SEAT", "CAB SPRING", "ENGINE", "FLOOR", "WHEEL HOUSE", "JOINT BACK", "SKID BOLT")                                    # Normal: in the shade or behind the panes
ROUND = ("ARCH", "BADGE", "MIRROR", "HEAD LAMP", "SUN VISOR", "BEACON", "ROOF HATCH")                                             # … and what is seen first against the light


# traffic: how far (metres) a shape may be off, and the most triangles of all; what is left out, by the start of its name
OFF = {"light": (.008, LIGHT), "distant": (.022, DISTANT)}
UNSEEN = ("CAB REAR", "CAB FRONT", "CAB LOOM", "CAB LOCK", "CAB ROLL", "CAB HINGE", "CAB TILT", "CAB SPRING", "LOOM", "DAMPER", "COOLER", "ENGINE", "FOG LAMP GLASS", "FLAP CATCH", "FAIRING ST",
          "MIRROR RIM", "STEP GRIP", "STEP LIGHT", "VISOR FOOT", "NUMBER PLATE EDGE", "TOW PIN", "SKID BOLT", "WIPER BLADE", "WIPER FOOT", "BELT STRIP",
          "HEAD LAMP FIN", "HEAD LAMP RING", "HEAD LAMP MASK", "HEAD LAMP REFLECTOR", "HEAD LAMP SOURCE", "GRILLE SLAT", "INTAKE RIB", "INTAKE TRIM", "BOLT", "DOOR SEAL", "JOINT BACK", "TUNNEL",
          "HANDLE POCKET", "SIDE MARKER", "CAB BACK FIELD", "DOOR HANDLE FOOT")
FAR_UNSEEN = UNSEEN + ("FAIRING SEAL", "LAMP GUARD", "BADGE", "PLATE RECESS", "FOG LAMP BLADE", "HATCH SEAL", "MIRROR FRAME", "GRILLE BAR", "LOUVRE", "SIDE LOUVRE", "FOG LAMP", "TOW", "WIPER", "DOOR HANDLE", "ROOF LAMP", "ROOF GUTTER", "INTAKE SLAT", "GRILLE EDGE",
                       "MIRROR GLASS", "MIRROR FOOT", "SEAT", "ANTENNA", "LOW STEP STRAP", "STEP WELL", "NAME BOARD", "GRILLE FRAME", "INTAKE FRAME", "INNER SHELL", "COWL LIP", "VANE CHANNEL", "FAIRING EDGE", "WHEEL HOUSE", "ROOF HATCH FRAME", "HEAD LAMP LENS",
                       "PILLAR", "DASHBOARD", "INSTRUMENTS", "STEERING", "BUNK", "FLOOR", "CURTAIN", "PILLOW", "ROOF SHELF", "GRILLE SLIT", "GRILLE MESH", "INTAKE MESH", "HEAD LAMP COVER", "FRONT WALL",
                       "NUMBER PLATE HOLDER", "SIDE MARKER")
KEPT = ("BEACON", "AIR INTAKE", "ROOF HATCH", "ARCH FLARE", "BADGE", "LETTERS")                                     # small, but seen: kept closer to their shape
THIN = ("SIDE FAIRING", "SUN VISOR", "ROOF DEFLECTOR", "ARCH FLARE", "ARCH REAR", "MUD FLAP")
SHADE = ("INNER SHELL", "STEP WELL", "FOG LAMP POCKET", "ROOF LAMP POCKET", "TOW EYE POCKET", "INTAKE FRAME", "AIR INTAKE")       # dark, or behind something: may be off more
COARSE = {"STEP HOUSING": 2.0, "STEP": 2.0, "ARCH REAR": 2.0, "MUD FLAP": 2.0, "DAY LIGHT": 5.0, "MIRROR FOOT": 2.0, "MIRROR ARM": 1.6, "BEACON": 1.0}       # distant: how much more than the bodywork these may be off
LAMPS_UNSEEN = ("HEAD LAMP REFLECTOR", "HEAD LAMP RING", "HEAD LAMP COVER", "SIDE MARKER", "HEAD LAMP MASK", "HEAD LAMP SOURCE", "FOG LAMP", "ROOF LAMP")


def _one(P, eps=1e-4):
    """Points that lie on each other -> for every point, which one it is."""
    of = np.arange(len(P))
    for shift in (0.0, .5):
        _u, at, inv = np.unique(np.floor(P[of] / eps + shift), axis=0, return_index=True, return_inverse=True)
        of = of[at[inv.reshape(-1)]]
    return of


def _stubs(p, all_, tag):
    """A mirror's bent arm for the distance: what of it stands between cab and mirror, as two plain bars (the rest hides behind the mirror)."""
    glass = [q for q in all_ if q.name == "MIRROR" and q.V[:, 1].mean() * p.V[:, 1].mean() > 0]
    if p.name != "MIRROR ARM" or not glass or np.ptp(p.V[:, 2]) < .5:
        return [p]
    y, z = np.abs(p.V[:, 1]), p.V[:, 2]
    near, out = min(np.abs(q.V[:, 1]).min() for q in glass) + .03, []
    for half in (z > z.mean(), z <= z.mean()):
        v = p.V[half & (y < near)]
        if len(v) < 4:
            continue
        lo, hi = v.min(0), v.max(0)
        w = np.minimum(hi - lo, [.04, 9, .04]) / 2                                  # a round arm of about 40 mm
        c = (lo + hi) / 2
        P = np.array([c + w * (i, j, k) for j in (-1, 1) for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        F = np.array([t for i in range(4) for t in ((i, (i + 1) % 4 + 4, (i + 1) % 4), (i, i + 4, (i + 1) % 4 + 4))])
        q = part(p.name, p.mat, P, F, 40, p.node)
        tag[id(q)] = tag[id(p)]
        out.append(q)
    return out or [p]


def far_off(parts, level, tag):
    """The cab for traffic -> ([(part, tag), …], how far off it may be). Small things left out, every shape with as few triangles as keep it within ``OFF`` of itself. The
    panels of one sheet go together, so that no joint opens, and keep the shine of the true surface. From 70 metres on a sheet has one line per colour only."""
    from .coarse import closed, once, pick, shaded
    off, limit = OFF[level]
    away = level == "distant"
    lamp_unseen, plain_unseen = (*LAMPS_UNSEEN, *SMALL), (*FAR_UNSEEN, *SMALL) if away else (*UNSEEN, *SMALL)
    if not away:
        lamp_unseen = ("HEAD LAMP MASK", "HEAD LAMP RING", "HEAD LAMP REFLECTOR", *SMALL)
    parts = [p for p in parts if not p.name.startswith(lamp_unseen if p.lamp else plain_unseen) and not p.name.endswith((" RUBBER", " RIM"))]
    sheets, alone = {}, []
    for p in parts:
        tag_of = tag[id(p)]
        if away and any(w in p.name for w in ("WINDSCREEN", "DOOR GLASS", "QUARTER WINDOW")):
            p.mat = "gloss"                                                           # a window is a dark, shining field from here, with its edge
        if getattr(p, "skin", None):
            sheets.setdefault((p.skin[0], 0 if away else p.skin[1], tag[id(p)]), []).append(p)
        else:
            if away and p.name.startswith(THIN):                                      # a bent plate: its outer side is enough from here
                a, b, c = (p.V[p.T[:, k]] for k in range(3))
                out = np.einsum("ij,ij->i", np.cross(b - a, c - a), (a + b + c) / 3 - [.2, 0, 1.8]) > 0
                p = replace(p, T=p.T[out])
                tag[id(p)] = tag_of
            alone.append(p)
    if away:
        alone = [q for p in alone for q in _stubs(p, alone, tag)]
    todo = []
    for ps in [*sheets.values(), *([p] for p in alone)]:
        V, N, at = np.concatenate([p.V for p in ps]), np.concatenate([p.N for p in ps]), np.cumsum([0] + [len(p.V) for p in ps])
        names = [p.mat if away else i for i, p in enumerate(ps)]                      # what has a line of its own
        lead = {n: p for n, p in reversed(list(zip(names, ps)))}
        which = np.repeat([list(lead).index(n) for n in names], [len(p.T) for p in ps])
        W = _one(V)[np.concatenate([p.T + a for p, a in zip(ps, at)])]
        ok = (W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2])
        W, which = W[ok], which[ok]
        if away and getattr(ps[0], "skin", None) and np.ptp(V[:, 2]) > 1.8:        # the cab itself; lamps and intakes stand behind the holes of the bumper
            W, which = closed(V, W, which, list(lead).index("gloss") if "gloss" in lead else 0)
        todo.append((list(lead.values()), getattr(ps[0], "skin", None), V, N, W, which, tag[id(ps[0])]))
    steps, seen = [], {}
    for lead, sheet, V, N, W, which, t in todo:
        n = next((k for k in COARSE if away and lead[0].name.startswith(k)), "")
        shade = COARSE[n] if n else 2.0 if lead[0].name.startswith(SHADE) else ((.25 if np.ptp(V[:, 2]) > 1.8 else .4) if away else .7) if sheet else .4 if lead[0].name.startswith(KEPT) else 1.0      # the bodywork first: a bent edge of it is seen before a rough mirror foot
        most = .03 if lead[0].name == "AIR INTAKE" else .06 if lead[0].name in ("MIRROR", "BEACON", "ARCH REAR", "LOWER LIP") else 9.0                           # what stands out by itself keeps its corners whatever the others need
        steps.append((shade, most, once(seen, V, W, which, .5 * off * min(1, shade), (6 if away else 4) * off, sheet is not None, away and sheet is None, 1.3)))
    while sum(len(pick(k, min(off * f, most))[2]) for f, most, k in steps) > limit and off < 1:
        off *= 1.03
    out = []
    for (lead, sheet, V, N, W, which, t), (shade, most, k) in zip(todo, steps):
        _e, P, F, lab, used = pick(k, min(off * shade, most))
        for i, p in enumerate(lead):
            own, f = np.unique(F[lab == i], return_inverse=True)
            if not len(own):
                continue
            f = f.reshape(-1, 3)
            if p.uv is not None:                                                      # a picture on it: as it is
                q = p
            elif sheet:
                q = replace(p, V=P[own], T=f, N=shaded(V, N, W[which == i], P[own], f, N[used[own]], around=.9 if away else 0))
            else:
                q = p.remeshed(P[own], f, 40)
            out.append((q, t))
    return out, off


def fewer(parts, limit, tag, flare=.6):
    """The same cab at Normal with at most ``limit`` triangles: the small things left out, the skin as it was drawn, every other shape as coarse as it may be by how far it
    is then really off – the same distance for all, more in the shade and behind the panes. (A share of its triangles leaves a big shape rough and a small one a splinter.)"""
    from .coarse import once, pick
    from .kit import triangles
    parts = [p for p in parts if not p.name.startswith(SMALL) and not p.name.endswith(" RUBBER") or p.lamp]
    if triangles(parts) <= limit:
        return [(p, tag[id(p)]) for p in parts]
    todo, seen = [], {}
    for p in parts:
        if len(p.T) <= 12 or p.uv is not None or getattr(p, "even", False) or p.name.endswith((" MESH", " SLAT", "PANE", "WINDSCREEN", "DOOR GLASS", "QUARTER WINDOW")):
            todo.append((p, 1.0, None))
            continue
        # A long chord across the town cab arch can cut into the tyre at full steering travel.
        weight = flare if p.name == "ARCH FLARE" else 3.0 if p.name.startswith((*UNDER, *HIDDEN)) else .6 if p.name.startswith(ROUND) else 1.0
        todo.append((p, weight, once(seen, p.V, _one(p.V)[p.T], np.zeros(len(p.T), int), .0008, .02, grow=1.45)))
    off = .0008
    while sum(len(p.T) if k is None else len(pick(k, off * w, whole=True)[2]) for p, w, k in todo) > limit and off < .03:
        off *= 1.06
    out = []
    for p, w, k in todo:
        if k is not None:
            e, P, F, _lab, _used = pick(k, off * w, whole=True)
            if e > 0:
                # A slim damper rod or spring plate may collapse to an inverted tetrahedron.
                if len(F) == 4 and len(np.unique(F)) == 4:
                    a, b, c = (P[F] - P[F[0, 0]]).transpose(1, 0, 2)
                    if np.sum(a * np.cross(b, c)) < 0:
                        F = F[:, ::-1]
                q = p.remeshed(P, F, 40)
                tag[id(q)] = tag[id(p)]
                p = q
        out.append((p, tag[id(p)]))
    return out


SURVEY: list = []                                                                    # the class that only takes notes, while ``cab_room`` measures a cab


_HAND = threading.local()


@contextlib.contextmanager
def driven_from(drive: str, vent=()):
    """Cabs made in here have the driver on this side: "left" or "right"."""
    if drive not in ("left", "right"):
        raise ValueError(f"the driver sits on the left or on the right, not '{drive}'")
    previous, _HAND.vent = getattr(_HAND, "vent", ()), vent
    was, _HAND.side = getattr(_HAND, "side", 1), 1 if drive == "left" else -1
    try:
        yield
    finally:
        _HAND.side, _HAND.vent = was, previous


class Cab:
    def __new__(cls, level="close"):
        return object.__new__(SURVEY[-1] if level == "room" else cls)

    def __init__(self, level="close"):
        self.away, self.close = level not in ("full", "close", "near"), level in ("full", "close")      # for traffic: drawn as at Normal, thinned as a whole at the end
        self.full, self.hand = level == "full", getattr(_HAND, "side", 1)             # "Full": Close-up with both sides of every sheet; 1 = the driver sits on the left
        self.near, self.far = True, level == "distant"
        self.back = .0345 if self.full else .024                                      # how deep behind the skin the dark back of the joints lies: at "Full" clear of the panels' folds
        self.out, self.fixed, self.lamps, self.doors, self.with_, self.links = [], [], [], {}, {}, []
        self.shells, self.mounts, self.steer, self.door_line = [], {}, (), None

    def shell(self, body, **kw) -> Shell:
        s = Shell(self, body, **kw)
        vent = getattr(_HAND, "vent", ())
        if self.full and not self.shells and vent and vent[1]:
            # Punch the aperture before cutting the separate roof panel.
            # The same tool goes through the backing and the simple lining.
            from .cab_behind.roof import opening
            s.room("VENT OPENING", cutter(opening(*vent), TOP, body.top-.60, body.top+.25))
        self.shells.append(s)
        return s

    def pair(self, parts, lamps=(), fixed=False):
        a, b = both_sides(list(parts), list(lamps))
        (self.fixed if fixed else self.out).extend(a)
        self.lamps += b

    # ------------------------------------------------------------------ doors
    MOVES = ("CAB DOOR", "DOOR GLASS", "DOOR HANDLE", "HANDLE POCKET", "MIRROR", "DOOR LINING", "KERB WINDOW", "DOOR TRIM", "BELT STRIP", "DOOR RUBBER")

    def door(self, s: Shell, outline, hinge, degrees=70, mat="body"):
        """The door: its panel, a seal lying deep in the joint all round, and what goes with it when it opens."""
        self.door_axis = hinge[1]
        self.door_line = o = np.asarray(outline)
        x0 = o[:, 0].min() - .02
        self.doors = {"door_fl": Door((*hinge, 0), "z", -degrees), "door_fr": Door((hinge[0], -hinge[1], 0), "z", degrees)}
        self.with_ = {"door_fl": (self.MOVES, 1, (x0, 3)), "door_fr": (self.MOVES, -1, (x0, 3))}
        s.cut("CAB DOOR", s.s2(o), mat, gap=.0075, r=.002 if self.full else .0035, depth=.003 if self.full else .030)
        if self.near:
            s.seam("DOOR SEAL", o, "side", out=-.010, w=.007, deep=.030, n=84)

    # ------------------------------------------------------------------ on arms
    def mirror_head(self, h, w, d, mat="black", glass=((-.46, .46),)):
        """A mirror head round its own middle, the glass looking back: a housing bowed like a drop of water, a rear frame as a piece of its own, the
        glass set deep in it. ``glass`` = its panes as shares of the height."""
        near = self.near

        def bow(V):
            u, a, b = V[:, 0] / d + .5, V[:, 1] / (w / 2), V[:, 2] / (h / 2)                # 0 at the glass, 1 at the nose
            V = V.copy()
            V[:, 1] *= 1 - .20 * u ** 2
            V[:, 2] *= 1 - .13 * u ** 2
            V[:, 0] -= .34 * d * u * (np.abs(a) ** 2.2 + .7 * np.abs(b) ** 3) - .06 * d * u
            return V
        shell = rbox("MIRROR", mat, (d, w, h), (.012, 0, 0), min(.055, .32 * d), 3 if self.close else 2 if near else 1, taper=bow)
        out = [shell]
        if near:
            o = rounded([(-w * .47, -h * .485), (w * .47, -h * .485), (w * .47, h * .485), (-w * .47, h * .485)], .035, 5)
            out.append(solid("MIRROR FRAME", "gloss", prism(cross(o) - cross(o).offset(-.013, m3.JoinType.Round, 2.0, 24), FRONT, -d / 2 - .010, -d / 2 + .030), 40))
        for a, b in glass:
            o = rounded([(-w * .435, a * h + .006), (w * .435, a * h + .006), (w * .435, b * h - .006), (-w * .435, b * h - .006)], .026, 4)
            out.append(plate("MIRROR GLASS", "mirror", o, FRONT, -d / 2 + (.002 if near else -.004), -d / 2 + .014, 0))
        return out

    def mirrors(self, heads, tubes=(), blocks=(), mat="black"):
        """``heads`` = (place, height, width, depth, turn in degrees, material, panes); ``tubes`` = (points, radius) smooth bars; ``blocks`` = (size, place) hinges."""
        L = []
        for at, h, w, d, turn, m, glass in heads:
            a = math.radians(turn)
            R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            L += [p.moved(R, at) for p in self.mirror_head(h, w, d, m, glass)]
        for pts, r in tubes:
            L.append(tube("MIRROR ARM", mat, pts, r, 9, spline=4 if len(pts) > 2 else 0))
        for size, at in blocks:
            if self.full and at[1] < self.door_axis + .10:
                # The upper foot stays behind the raked A-post. The lower
                # foot lands ahead of the descending edge of the glass.
                if at[2] < self.door_line[:, 1].min() + .75 * np.ptp(self.door_line[:, 1]):
                    at = (max(at[0], self.doors["door_fl"].pivot[0]-.004), at[1], at[2])
            L.append(soft_box("MIRROR FOOT", mat, size, at, near=self.near, r=.014))
            if self.close:
                w, d, h = size
                foot = np.asarray(at)
                L.append(rbox("MIRROR FOOT SEAL", "rubber", (w+.006, .010, h+.006),
                              foot-[0, d/2, 0], .004, 1))
                for dx in (-.34*w, .34*w):
                    L.append(tube("MIRROR FOOT SCREW", "steel", [foot+[dx, d/2-.002, 0],
                                                                foot+[dx, d/2+.005, 0]], .006, 6))
            if self.full and at[1] < self.door_axis + .10:
                L.extend(self.spreader((at[0], at[1]-size[1]/2, at[2]), min(.062, size[0]*.63)))
        self.pair(L)

    @staticmethod
    def spreader(at, pitch, camera=False):
        x, y, z = at
        out = [rbox("MIRROR DOUBLER", "galv", (pitch+.034, .008, .059), (x, y-.003, z), .003, 1)]
        for dx in (-pitch/2, pitch/2):
            out.append(tube("MIRROR SLEEVE", "steel", [(x+dx, y+t, z) for t in (-.016, .012)], .007, 12))
            out.append(tube("MIRROR NUT", "zinc", [(x+dx, y+t, z) for t in (-.016, -.008)], .010, 6))
        if camera:
            out.append(tube("MIRROR GLAND", "rubber", [(x, y+t, z) for t in (-.018,.022)], .010, 12))
        return out

    def front_mirror(self, s: Shell, y=-.98, z=3.02, drop=.15, reach=.12):
        """The mirror over the screen on the far side: one sees the bumper in it."""
        P, _N = front_line(s.S, [(y, z)])
        a = P[0]
        c = a + [reach, -.02, -drop]
        t = math.radians(-34)
        R = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]) @ np.array([[math.cos(.35), -math.sin(.35), 0], [math.sin(.35), math.cos(.35), 0], [0, 0, 1]])
        self.out += [p.moved(R, c) for p in self.mirror_head(.17, .27, .085, "black")]
        self.out.append(tube("MIRROR ARM", "black", [a - [.02, 0, 0], a + [reach * .55, 0, .012], c + [-.01, 0, .05]], .015, 8, spline=4))

    def camera_wing(self, s: Shell, x, z, length=.34):
        """A camera in place of a mirror: a slim wing over the door."""
        P, N = side_line(s.S, [(x, z)])
        c = P[0]
        if self.full:
            self.pair(self.spreader(c-[0, .020, 0], .065, True))
        fn = lambda u, v: np.stack([c[0] + (v - .5) * (.16 - .05 * u) - .02 * u, c[1] - .02 + u * length, c[2] + .012 * np.sin(v * math.pi) + .02 * u], 0)        # noqa: E731
        self.pair([sheet("MIRROR ARM", "gloss", fn, 7, 7, .028, self.near), soft_box("MIRROR", "body", (.15, .07, .075), c + [-.03, length, .015], near=self.near),
                   rbox("MIRROR GLASS", "gloss", (.01, .04, .045), c + [-.108, length, .015], .004, 1)])

    # ------------------------------------------------------------------ over the screen and on the roof
    def visor(self, s: Shell, z, half, reach=.16, drop=.13, mat="smoke", sag=.03, off=.045, up=.02, feet=(.35, .90)):
        """A sun visor: one bent sheet on feet, its ends turned towards the cab."""
        B = s.B

        def fn(u, v):
            y = (u * 2 - 1) * half
            e = np.abs(y / half) ** 6
            zz = z - sag * (y / half) ** 2
            x = B.nose_at(y, zz) + off * (1 - e * .8) + reach * (np.sin(v * math.pi / 2) * .55 + v * .45) * (1 - .55 * e) - .12 * e
            return np.stack([x, y, zz + up - drop * v ** 1.25], 0)
        self.out.append(sheet("SUN VISOR", mat, lambda u, v: fn(1 - u, 1 - v), 25, 7, .006, not self.away))
        for y in [q * k for q in feet for k in (1, -1)]:
            P, _N = front_line(s.S, [(y, z)])
            self.out.append(rbox("VISOR FOOT", "black", (off + .05, .03, .03), P[0] + [off / 2, 0, .006], .008, 1))
            if self.close:
                self.out.append(rbox("SUN VISOR FOOT PAD", "rubber", (.014, .078, .049),
                                     P[0]+[0, 0, .006], .004, 1))
                for dy in (-.028, .028):
                    self.out.append(tube("SUN VISOR FOOT BOLT", "steel",
                                         [P[0]+[0, dy, .006], P[0]+[.013, dy, .006]], .006, 6))

    def roof_deflector(self, s: Shell, x, top, half, mat="body"):
        """The fairing on a low roof: a bowed shield that leads the air over the trailer, cheeks turned back at its ends, open behind, on stays."""
        B, (x1, x0) = s.B, x

        def fn(u, v):
            y = (1 - 2 * u) * half
            e = np.abs(y / half)
            foot = B.roof_at(x1 - .20 * e ** 5, y) + .030
            q = 1 - (1 - v) ** 1.35
            return np.stack([x1 - (x1 - x0) * v ** 1.15 * (1 - .10 * e ** 4) - .20 * e ** 5, y * (1 - .06 * v), foot + (top - .10 * e ** 5 - foot) * q], 0)
        self.out.append(sheet("ROOF DEFLECTOR", mat, fn, 31, 12, .020, self.near))

        def cheek(k):                                                                 # from the shield's end straight back, on the roof below
            def at(u, v):
                e = fn(np.full(np.shape(v), 0.0 if k > 0 else 1.0), v)
                t = u if k < 0 else 1 - u
                x = e[0] + (x0 - .15 - e[0]) * t
                foot = B.roof_at(x, half) + .030
                z1_ = top - .10 - .05 * t
                return np.stack([x, e[1] - k * .05 * t * v, foot + (z1_ - foot) * (e[2] - e[2].min()) / max(np.ptp(e[2]), 1e-6)], 0)
            return at
        for k in (1, -1):
            self.out.append(sheet("ROOF DEFLECTOR", mat, cheek(k), 8, 12, .020, self.near))
            self.out.append(sheet("ROOF DEFLECTOR EDGE", "rubber", lambda u, v, k=k: fn(np.where(k > 0, 0.0, 1.0) + 0 * u, v) + np.stack([-(.03 + .05 * u), 0 * u, 0 * u], 0) if k < 0 else fn(0 * u, v) + np.stack([-(.08 - .05 * u), 0 * u, 0 * u], 0), 3, 12, .012, self.near))
            y = k * half * .62
            self.out += [tube("DEFLECTOR STAY", "chassis", [(x0 + .10, y, float(B.roof_at(x0 + .10, y)) - .01), (x0 + .05, y * .98, top - .06)], .014, 7), tube("DEFLECTOR STAY", "chassis", [(x0 + .10, y, float(B.roof_at(x0 + .10, y)) + .02), (x1 - .30, y, top - .30)], .012, 7)]

    def hatch(self, s: Shell, x, y=0.0, size=(.62, .72)):
        """The roof hatch, a little higher than the roof."""
        P, _N = on_line(s.S, [(x, y, 9)], (0, 0, -1), 0)
        P2, _N = on_line(s.S, [(x + .2, y, 9)], (0, 0, -1), 0)
        a = math.atan2(P2[0][2] - P[0][2], .2)
        R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
        o = rect(-size[0] / 2, -size[1] / 2, size[0] / 2, size[1] / 2, .09, 5)
        holes = [inset_loop(o, .035)] if self.full else []
        self.out += [plate("ROOF HATCH FRAME", "black", inset_loop(o, -.03), TOP, -.05,
                           .010 if self.full else .016, .006, holes=holes).moved(R, P[0]),
                     plate("ROOF HATCH", "smoke", o, TOP, .012, .044, .012).moved(R, P[0])]

    def antenna(self, s: Shell, x, y, h=.42):
        P, _N = on_line(s.S, [(x, y, 9)], (0, 0, -1), 0)
        self.out.append(revolve("ANTENNA FOOT", "black", [(0, .05), (.012, .05), (.030, .012), (.034, 0)], 14, "z").moved(t=P[0] - [0, 0, .006]))
        if self.close:
            self.out.append(revolve("ANTENNA SEAL", "rubber", [(.037, -.008), (.037, .004), (.031, .005)],
                                    16, "z").moved(t=P[0]))
            self.out.append(tube("ANTENNA NUT", "steel", [P[0]+[0, 0, .041], P[0]+[0, 0, .053]], .013, 6))
            self.out.append(tube("ANTENNA LEAD", "black", [P[0]-[0, 0, .025], P[0]+[0, 0, .014]], .004, 6))
        if self.near:
            self.out.append(tube("ANTENNA", "black", [P[0] + [0, 0, .04], P[0] + [-.10 * h, 0, h]], .0035, 5))

    def beacons(self, s: Shell, x, y):
        """Two flashing beacons on short stems on the roof."""
        P, _N = on_line(s.S, [(x, y, 9)], (0, 0, -1), 0)
        at = P[0]
        parts = [revolve("BEACON", "black", [(0, .035), (.075, .035), (.075, 0), (0, 0)], 20, "z").moved(t=at),
                 tagged(revolve("BEACON", "lens_amber", [(0, .15), (.05, .145), (.066, .12), (.07, .035)], 20, "z").moved(t=at), "beacon.L", "lens" if self.near else "face")]
        if self.near:
            parts.append(tagged(revolve("BEACON", "white_lamp", [(0, .11), (.022, .11), (.022, .04)], 10, "z").moved(t=at), "beacon.L", "source"))
        self.pair(parts, [Lamp("beacon.L", "beacon", tuple((at + [0, 0, .09]).tolist()), (1.0, 0.0, 0.0), .14, .12)])

    # ------------------------------------------------------------------ behind
    def deflectors(self, s: Shell, z0, z1, long=.46, mat="body", edge=.10, slant=.12, curl=.05, gap=.006, drop=.10):
        """Upright air deflectors behind the cab's corners: a bent panel that goes on where the side ends, with a rubber edge."""
        B = s.B

        def fn(a, b, off=0.0):
            def at(u, v):
                z = z0 + (z1 - z0) * v
                x0 = B.back_at(z) - gap
                q = a + (b - a) * u
                x = x0 - q * (long + slant * (1 - v))
                y = B.side_at(x0, z) - .006 - curl * np.maximum(q, 0) ** 1.8 + off
                return np.stack([x, y, z - drop * np.maximum(q, 0) ** 1.6 * v ** 6], 0)
            return at
        share = 1 - edge / long
        rev = lambda g: (lambda u, v: g(1 - u, v))                                                                      # noqa: E731
        self.pair([sheet("SIDE FAIRING", mat, rev(fn(0, 1 if self.far else share)), 9, 20, .022, self.near), sheet("FAIRING EDGE", "rubber", rev(fn(share + .012, 1, -.003)), 4, 20, .016, self.near),
                   sheet("FAIRING SEAL", "rubber", rev(fn(-.13, .05, -.011)), 4, 20, .008, self.near)])                     # the soft strip that shuts the gap to the cab
        if self.near:
            for z in np.linspace(z0 + .25, z1 - .25, 3):
                x0 = float(B.back_at(z))
                self.pair([tube("FAIRING STAY", "chassis", [(x0 + .01, .80, z), (x0 - long * .55, float(B.side_at(x0, z)) - .030, z)], .012, 6)])

    def back_fields(self, s: Shell, z0, z1, half=1.02, n=4, gap=.085, lift=.012):
        """Fields stamped outwards into the back wall, as the real sheet has them to keep it stiff. Before the rest of the skin is cut."""
        if self.near:
            w = 2 * half / n
            for k in range(n):
                a = -half + k * w
                s.over("CAB BACK FIELD", s.by("back", rect(a + gap / 2, z0, a + w - gap / 2, z1, .055, 6)), lift=lift, gap=0, r=.008, depth=.022)

    def back_wall(self, s: Shell, tunnel=(.46, .46), intake=None):
        """What one sees from behind: the window or none, the engine's tunnel, two dampers and the lock of the tilting cab, the air intake."""
        B, out = s.B, self.out
        under = s.under
        xb = float(B.back_at(under + .1))
        if tunnel:
            w, h = tunnel
            out += [rbox("ENGINE TUNNEL REAR", "black", (.10, 2 * w, h), (xb + .02, 0, under + h / 2 - .02), .05, 2)]
            if self.near:
                out += [rbox("TUNNEL RIB", "black", (.012, .03, h - .12), (xb - .035, y, under + h / 2 - .02), .005, 1) for y in np.linspace(-w + .10, w - .10, 5)]
        if intake:
            y, z0, z1, d, w = intake
            x0 = float(B.back_at((z0 + z1) / 2))
            out += [soft_box("AIR INTAKE", "black", (d, w, z1 - z0), (x0 - d / 2 - .015, y, (z0 + z1) / 2), near=self.near, taper=.0, r=.04)]
            if self.near:
                out += [rbox("INTAKE RIB", "chassis", (d * .8, .010, .012), (x0 - d / 2 - .015, y + math.copysign(w / 2 + .001, y), z), .002, 1) for z in np.linspace(z1 - .42, z1 - .06, 9)]

    def suspension(self, s: Shell, zf=1.02, rail=.425, x0=-.735, front=.92, kind="bellows", under=None, y=None, wall=None):
        """The cab on four springs. Rear: a cross member hung under the rails on two brackets, two springs, two dampers, two locks. Front: a bracket on each rail
        with the hinge the cab tilts about, a spring, an anti-roll bar from side to side. The tilt cylinder, a loom of hoses and cables in a loop. A cab that ends over
        the wheel has its rear springs behind its back wall (``wall`` = its x) and close to the rails (``y``): there the steered wheel comes."""
        u, near, F, K = under or s.under, self.near, self.fixed, self.links
        P, y = self.out, y or rail + .175
        if self.full:
            self.station = zf, rail, x0, front, kind, u, y
            return
        yd = y + (.055 if wall is None else 0)
        arm = (x0 - .065, max(x0 + .065, -9 if wall is None else wall + .14))
        zb = zf - .185                                                                           # the cross member's upper edge
        a, b, deep = (rail + .010, y + .100, .15) if wall is None else (rail, y + .058, .11)
        F += [rbox("CAB SPRING BEAM", "alu", (deep, b - a, .05), (x0, k * (a + b) / 2, zb - .025), .012, 1) for k in (1, -1)]
        for k in (1, -1):
            F += [rbox("CAB SPRING BRACKET", "chassis", (.17, .014, .24), (x0, k * (rail + .008), zf - .15), .004, 0),
                  prismed("CAB SPRING BRACKET", "castiron", [(rail + .015, zb), (y + .06, zb), (rail + .015, zb + .13)], x0 - .008, x0 + .008, k)]
            P += [rbox("CAB SPRING ARM", "alu", (arm[1] - arm[0], .20 if wall is None else .13, .035), (sum(arm) / 2, k * y, u + .012), .010, 1), rbox("CAB SPRING ARM", "chassis", (.10, .07, .10), (x0, k * (y - .13), u + .05), .012, 1)]
            K.append(Link("CAB REAR SPRING", kind, (x0, k * y, zb), (x0, k * y, u - .005), .082 if kind == "bellows" else .062))
            K.append(Link("CAB REAR DAMPER", "damper", (x0 - .10, k * yd, zb - .11), (x0 - .10, k * yd, u + .09), .029))
            K.append(Link("CAB LOCK", "lock", (x0 - .085, k * (rail - .11), zf - .02), (x0 - .085, k * (rail - .11), u - .01), .013))
            if near:
                F += [rbox("DAMPER LUG", "chassis", (.09, .05, .12), (x0 - .06, k * yd, zb - .09), .010, 1)]
                P += [rbox("DAMPER LUG", "chassis", (.10, .05, .07), (x0 - .06, k * yd, u + .075), .010, 1)]
                F += [revolve("BOLT", "steel", [(0, .010), (.013, .010), (.015, 0)], 6, "y").moved(np.diag([1.0, k, 1.0]) if k > 0 else np.diag([-1.0, -1.0, 1.0]), (x0 + dx, k * (rail + .016), zf - .15 + dz)) for dx in (-.055, .055) for dz in (-.08, 0, .08)]
        P += [rbox("CAB REAR BEAM", "chassis", (.09, 2 * rail + .30, .07), (x0 - .06, 0, u + .045), .012, 1)]
        # the front: brackets on the rails' ends, the hinge, springs, the bar that keeps it level
        px, _py, pz = self.pivot
        for k in (1, -1):
            F += [prismed("CAB FRONT BRACKET", "castiron", [(front - .10, zf - .25), (front + .16, zf - .27), (px + .035, pz - .06), (px + .035, pz + .045), (px - .035, pz + .040), (px - .060, pz - .035), (front + .10, zf - .03), (front - .10, zf - .01)], k * rail - .022,
                          k * rail + .022, 0, SIDE)]
            P += [tube("CAB HINGE ARM", "chassis", [(px, k * (rail + .065), pz), (px - .20, k * (rail + .065), pz + .05), (front - .12, k * (rail + .065), u + .16)], .030, 8, spline=3), revolve("CAB HINGE", "steel", [(0, .06), (.034, .06), (.034, -.06), (0, -.06)], 16, "y").moved(t=(px, k * (rail + .03), pz))]
            K.append(Link("CAB FRONT SPRING", kind, (front + .02, k * (rail + .11), zf - .16), (front + .02, k * (rail + .11), u + .06), .070 if kind == "bellows" else .058))
            K.append(Link("CAB FRONT DAMPER", "damper", (front - .17, k * (rail + .10), zf - .17), (front - .19, k * (rail + .10), u + .14), .026))
            F += [rbox("CAB FRONT SPRING SEAT", "chassis", (.32, .20, .03), (front - .06, k * (rail + .10), zf - .178), .008, 1)]
            P += [rbox("CAB FRONT SPRING HEAD", "chassis", (.20, .17, .05), (front - .01, k * (rail + .10), u + .085), .010, 1)]
        F += [rbox("ENGINE SHIELD", "dark", (.012, w, .34), (px - .13, y, u - .20), .003, 0) for y, w in ((-.80, .52), (0, .72), (.80, .52))]        # no daylight over the bumper
        P += [tube("CAB ROLL BAR", "steel", [(px - .10, rail + .065, pz + .020), (px - .10, rail + .040, pz + .058), (px - .10, 0, pz + .068), (px - .10, -rail - .040, pz + .058), (px - .10, -rail - .065, pz + .020)], .017, 8, spline=5)]
        K.append(Link("CAB TILT CYLINDER", "cylinder", (front - .42, -(rail + .07), zf - .20), (front + .02, -(rail + .07), u + .13), .034, "chassis"))
        # hoses and cables: from the frame up to the floor, each with a loop long enough for the tilted cab
        for q, (m, w, dy) in enumerate((("black", .017, .0), ("black", .013, .045), ("dark", .010, .08), ("red_hose", .009, .11), ("yellow_hose", .009, .135))):
            y0 = .10 + dy
            K.append(Link("CAB LOOM", "hose", (x0 + .20, y0, zf - .12), (x0 - .02, y0 + .02, u + .06), w, m, (x0 - .085 - .012 * q, y0 + .01, zf - .13 - .012 * q)))
        if near:
            F += [rbox("LOOM CLIP", "chassis", (.03, .20, .03), (x0 + .19, .165, zf - .12), .006, 1)]
            P += [rbox("LOOM CLIP", "chassis", (.03, .20, .03), (x0 - .02, .185, u + .05), .006, 1)]

    # ------------------------------------------------------------------ inside
    def inside(self, s: Shell, floor, sill, dash=.92, seats=(.22, .62), wheel=.66, bunk=False, curtain=False, low=None, split_z=None, seat_z=None, upper=False, shelf=None, up=.0):
        """What one sees through the windows by day: light above the belt line, a dark two-level dashboard, seats, wheel, bunk, curtains, a shelf."""
        S, out, B, near = s.S, self.out, s.B, not self.away
        self.floor, self.belt = floor, low or sill
        g = cab_room.Given(floor, sill, dash, seats, wheel, bunk, curtain, low, split_z, seat_z, upper, shelf, up)
        box = cab_room.laid(B, g)                                                    # the numbers of the room: ``cab_room`` measures the same ones
        C = S.coarse(.010 if near else .02)
        M = C.solid
        for w in s.holes:
            M = M - w
        if s.clear is not None:
            M = M - s.clear(.0)
        out_ = M                                                                    # the outside of it, black: what shows in the joints
        V, T = C.surface(out_)
        N = S.normals(V)
        few = near and not self.close                                               # both by how far they may be off, never by a share: thinned, one came through the other

        def lined(name, mat, V, T, N, off):
            if few:
                from .coarse import coarser
                used, T, _l = coarser(V, T, .005)
                V, N = V[used], N[used]
            p = Part(name, mat, V - N * off, T, N)
            p.even = few
            return p
        if near:
            out.append(lined("JOINT BACK", "dark", V, T, N, self.back))
        M = M - s.f(np.array([(-1.5, .1), (1.5, .1), (1.5, (low or sill) - .30), (-1.5, (low or sill) - .30)]), .42)()
        if self.door_line is not None and self.swing:
            M, more = linings(C, M, {"door_fl": cutter(self.door_line, SIDE, .55, 1.6), "door_fr": cutter(self.door_line, SIDE, -1.6, -.55)}, .055)
            for p in more:
                p.mat = "trim"
            out += more
        big = m3.Manifold.cube([40, 10, 20], True).translate([0, 0, (split_z or sill + .02) + 10])
        for q, mat in ((M - big, "trim"), (M ^ big, "headliner")):
            V, T = C.surface(q)
            if len(T):
                N = S.normals(V)
                p = lined("INNER SHELL", mat if near else "dark", V, T, N, .040 if near else .075)
                p.T, p.N = p.T[:, ::-1], -p.N
                out.append(p)
        if not near:                                                                # traffic: a dark room behind the panes, nothing in it
            self.steer = ((wheel, seats[1] * self.hand, sill + up + .05), (-.58, 0, .81))
            return
        sill, h, rear, sy, seat_z = box["sill"], box["half"], box["rear"], seats[1] * self.hand, box["seat_z"]
        if self.full:
            # Leave the space under the raised tunnel for the engine and its fuel lines.
            (length, width, thick), (cx, _, cz) = box["FLOOR"]
            gap = box["ENGINE TUNNEL"][0][1]
            for sign in (-1, 1):
                out.append(rbox("FLOOR", "interior", (length, (width-gap)/2, thick),
                                (cx, sign*(width+gap)/4, cz), .005, 1))
        else:
            out.append(rbox("FLOOR", "interior", *box["FLOOR"], .005, 1))
        out.append(rbox("ENGINE TUNNEL", "interior", *box["ENGINE TUNNEL"], .04, 1))
        ys = np.linspace(-(h - .10), h - .10, 15 if near else 5)
        front = float(B.nose_at(0, sill + .05)) - .10
        path = np.stack([np.minimum(dash - .10 * (ys / h) ** 2, B.nose_at(ys, sill) - .3), ys, np.full(len(ys), sill)], 1)
        deep = front - dash
        sec = [(-deep, -.02), (-.03, -.055), (.06, -.060), (.14, -.045), (.18, .02), (.20, .11), (.13, .27), (.10, .50), (-.24, .50)]
        out.append(self.kept(S, bar("DASHBOARD", "interior", path, sec, [-1.0, 0, 0], angle=30)))
        a = .95
        c, d = math.cos(a), math.sin(a)
        out += [soft_box("INSTRUMENTS", "dark", (.20, .54, .13), (dash - .10, sy, sill + .10), near=near, r=.05), rbox("INSTRUMENTS", "gloss", (.015, .40, .10), (dash - .205, sy, sill + .09), .008, 1),
                rbox("INSTRUMENTS", "gloss", (.02, .30, .17), (dash - .215, .12 * self.hand, sill - .01), .008, 1)]
        for y in (sy, -sy):
            out += [p.moved(t=(seats[0], y, seat_z)) for p in seat(w=.52, near=near)]
        out += [p.moved([[c, 0, d], [0, 1, 0], [-d, 0, c]], (wheel, sy, sill + .05)) for p in steering(.225)]
        out.append(tube("STEERING COLUMN", "dark", [(wheel + .01, sy, sill + .01), (dash - .06, sy, sill - .25)], .045, 8))
        self.steer = ((wheel, sy, sill + .05), (-c, 0, d))
        if bunk:
            z = box["bunk_z"]
            out += [rbox("BUNK", "seat", *box["BUNK"], .05, 2), rbox("BUNK BASE", "trim", *box["BUNK BASE"], .02, 1),
                    rbox("PILLOW", "headliner", (.42, .56, .13), (rear + .34, h - .42, z + .13), .06, 2)]
            if upper:
                out += [rbox("BUNK", "seat", *box["BUNK HIGH"], .04, 2), rbox("BUNK BASE", "trim", (.64, 2 * h - .16, .04), (rear + .34, 0, z + .91), .015, 1)]
        if shelf:
            x1 = float(B.nose_at(0, shelf)) - .08
            out.append(self.kept(S, bar("ROOF SHELF", "trim", np.stack([np.full(9, x1 - .22) - .08 * (np.linspace(-1, 1, 9)) ** 2, np.linspace(-h + .08, h - .08, 9), np.full(9, shelf + .12)], 1),
                                        [(-.18, -.13), (.16, -.10), (.20, -.04), (.18, .14), (-.18, .16)], [-1.0, 0, 0], angle=30), .07))
        if curtain:
            for y in (h - .06, -h + .06):
                k = np.linspace(0, 1, 27 if near else 5)
                out.append(bar("CURTAIN", "seat", np.stack([-.06 - .24 * k, y + .022 * np.sin(k * 44), np.full(len(k), sill + .42)], 1), [(-.004, -.46), (.004, -.46), (.004, .46), (-.004, .46)], [0, 1.0, 0], angle=60))

    def kept(self, S, p, off=.055):
        """A part's points kept behind the skin."""
        from mathutils import Vector
        for i, v in enumerate(p.V.tolist()):
            co, no, _t, _d = S.bvh.find_nearest(v)
            o = (Vector(v) - co).dot(no) + off
            if o > 0:
                p.V[i] = np.array(v) - np.array(no) * o
        return p

    # ------------------------------------------------------------------ the end
    pivot = (1.36, 0.0, 1.0)
    swing = False                                                                    # the doors come as pieces of their own

    def mount(self, name, at, aim):
        self.mounts[name] = (tuple(round(float(v), 4) for v in at), tuple(round(float(v), 4) for v in np.asarray(aim, float) / np.linalg.norm(aim)))

    def usual_mounts(self, s: Shell, bumper, grille, over=None, door=(.55, 1.70), roof=(None, None)):
        """The places other parts are put on: roof front and rear, over the screen, bumper, grille, door sides, back wall."""
        B = s.B
        x1, x0 = roof[0] or B._f(B.top - .35) - .30, roof[1] or B.rear + .25
        for n, x in (("roof_front", x1), ("roof_rear", x0)):
            P, N = on_line(s.S, [(x, 0, 9)], (0, 0, -1), 0)
            self.mount(n, P[0], N[0])
        for n, z, sh in (("over_screen", over, s), ("bumper", bumper, self.shells[-1]), ("grille", grille, s)):
            if z:
                P, N = front_line(sh.S, [(0, z)])
                self.mount(n, P[0], N[0])
        P, N = side_line(s.S, [door])
        self.mount("door_left", P[0], N[0]), self.mount("door_right", P[0] * [1, -1, 1], N[0] * [1, -1, 1])
        self.mount("back_wall", (B.back_at(1.9), 0, 1.9), (-1, 0, 0))

    def done(self, s: Shell, under, open_doors=(), logo=(), **more) -> CabModel:
        out = self.out
        if self.full and self.swing and not any(p.name in ("ENTRY RUBBER", "DOOR LINING ARM") for p in out):          # "Full": nobody looks at the dark back of the joints through an open door
            x = float(np.mean([self.door_line[:, 0].min(), self.door_line[:, 0].max()]))
            doorways(self, s, [(self.door_line, ("door_fl", "door_fr"), (x - .02, self.belt - .16), (x + .18, self.floor - .01))], self.floor)
        if self.swing or open_doors:
            out[:] = split_doors(out, self.with_)
            out[:] = opened(out, self.doors, {k: 1.0 for k in open_doors})
        ties = [q for k in self.links for q in link_parts(k, near=self.near)]
        V = np.concatenate([p.V for p in out + self.fixed if not any(w in p.name for w in ("MIRROR", "ANTENNA", "CAMERA"))])
        B = s.B
        return CabModel(out, self.fixed, self.links, self.lamps, self.doors, self.steer, s.S, B.rear, under, B.top, float(V[:, 2].max()), float(V[:, 0].max()), float(2 * np.abs(V[:, 1]).max()), self.mounts, list(logo), close=self.near, ties=ties, station=getattr(self, "station", ()), **more)


def shield(low, high, z0, z1, depth, nose, soft=.030, ends=None, to=9.0, fade=(.11, .05)):
    """The middle of the front pressed in between two leaning edges (|y| at z0 and at z1) -> (bump, scores). ``ends`` = where it runs
    out, below and above, over ``fade``: a pressing over a tight edge would fold it;
    ``to`` = the |y| where it stops."""
    e0, e1 = ends or (z0, z1)
    def bump(P):
        q = np.clip((P[:, 2] - z0) / (z1 - z0), 0, 1)
        d = low + (high - low) * q - np.abs(P[:, 1])
        return -depth * smoothstep(d / soft + .5) * np.clip((P[:, 0] - nose + .55) / .05, 0, 1) * smoothstep((P[:, 2] - e0) / fade[0]) * smoothstep((e1 - P[:, 2]) / fade[1]) * smoothstep((to - np.abs(P[:, 1])) / .022)
    scores = []
    for k in (-.5, -.2, .2, .5):
        a, b = low + k * soft, high + k * soft
        scores.append(cutter([(-a, z0), (a, z0), (b, z1), (-b, z1)], FRONT, nose - .5, nose + .3)(0))
    return bump, scores


def ribs(ys, z0, z1, w, out, rear, soft=.025):
    """Upright ribs pressed into the back wall -> (bump for :func:`pressing`, scores)."""
    def bump(P):
        behind = np.clip((rear + .16 - P[:, 0]) / .04, 0, 1)
        h = np.zeros(len(P))
        for y in ys:
            h = np.maximum(h, smoothstep(-rect_sd(P[:, 1], P[:, 2], y - w / 2, z0, y + w / 2, z1, min(.03, w * .45)) / soft))
        return h * behind * out
    scores = [cutter(rect(y - w / 2, z0, y + w / 2, z1, min(.03, w * .45), 3), FRONT, rear - .3, rear + .12)(-q) for y in ys for q in (0, soft)]
    return bump, scores


# --------------------------------------------------------------------------------------------- four doors (task 0883c)
def rear_doors(c: Cab, s: Shell, outline, hinge, degrees=70):
    """The second pair of a crew cab's doors, ``door_rl`` and ``door_rr``; call it after ``c.door`` and before the header and the roof. Its window and its bowl are cut before it, as the first door's."""
    o, split = np.asarray(outline), float(np.asarray(c.door_line)[:, 0].min()) - .02
    x0 = float(o[:, 0].min()) - .02
    c.doors |= {"door_rl": Door((*hinge, 0), "z", -degrees), "door_rr": Door((hinge[0], -hinge[1], 0), "z", degrees)}
    box = (x0, float(o[:, 0].max()) + .02)
    c.with_ |= {"door_rl": (c.MOVES, 1, box), "door_rr": (c.MOVES, -1, box)}
    s.cut("CAB DOOR", s.s2(o), "body", gap=.0075, r=.002 if c.full else .0035, depth=.003 if c.full else .030)
    if c.near:
        s.seam("DOOR SEAL", o, "side", out=-.010, w=.007, deep=.030, n=84)
    turn = lambda q: q if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) > 0 else q[::-1]
    a, b = turn(np.asarray(c.door_line, float)), turn(o)
    c.door_line = np.concatenate([a, a[:1], b, b[:1]])                              # both as one line, there and back between them: their linings are cut out together …
    return split


def _share(p, T, node):
    """Some triangles of a part as a part of their own."""
    from dataclasses import replace
    used, f = np.unique(T, return_inverse=True)
    return replace(p, V=p.V[used], N=p.N[used], T=f.reshape(-1, 3), node=node, uv=None if p.uv is None else p.uv[used])


def rear_linings(c: Cab, x):
    """… and shared out after ``c.inside``: what lies behind ``x`` goes with the rear doors."""
    out = []
    for p in c.out:
        node = {"door_fl": "door_rl", "door_fr": "door_rr"}.get(p.node) if p.name == "DOOR LINING" else None
        at = p.V[p.T].mean(1)[:, 0] < x if node else np.zeros(1, bool)
        if not at.any():
            out.append(p)
            continue
        out.append(_share(p, p.T[at], node))
        if not at.all():
            out.append(_share(p, p.T[~at], p.node))
    c.out[:] = out


# --------------------------------------------------------------------------------------------- slots, read off the shape (task 0883c; ``tasks/0903/PARTS-API.md``)
def front_slot(Q: Body, name, outline, ys=None, zs=5, back=None, out=0.0, **kw):
    """A slot at the front whose zero, bow and lean are read off the piece ``Q`` it lies on; ``outline`` in the cab's (y, z). ``ys`` = where its bow has points (|y|), ``back`` = the x
    where it ends when it goes round the corners, ``out`` = metres its surface stands before the piece."""
    from .slots import Slot, about
    P = np.asarray(outline, float)
    (y0, z0), (y1, z1) = P.min(0), P.max(0)
    mid = 0.0 if y0 < 0 < y1 else round(float(y0 + y1) / 2, 3)
    z = round(float(z0 + z1) / 2, 3)
    x = round(float(Q.front_at(mid, z)), 3)
    a = np.linspace(y0, y1, 9) if ys is None else np.array(sorted({k * q for q in ys for k in (1, -1)}))
    X, b = Q.front_at(a, z), np.linspace(z0, z1, zs)
    if back is not None:
        X = np.maximum(X, back)
    lines = [tuple((round(float(q - c), 3), round(float(w - x), 3)) for q, w in zip(L, W)) for L, c, W in ((a, mid, X), (b, z, Q.front_at(np.full(zs, mid), np.clip(b, z0 + .006, z1 - .012))))]
    at = (round(x + out, 3), mid, z)
    P = np.asarray(max(cross(P).simplify(.005).to_polygons(), key=len))                          # (a hole for it is cut into every bumper: few corners)
    return Slot(name, at, about(at, P), bow=lines[0], lean=lines[1], **kw)


def side_slot(B: Body, name, x, z, box, **kw):
    """The same at the left side: ``box`` = (from x, from z, to x, to z) round (x, z)."""
    from .slots import Slot, corners
    y = float(B.side_at(x, z))
    a, b = np.linspace(box[0], box[2], 5), np.linspace(box[1], box[3], 5)
    line = lambda q, w: tuple((round(float(i), 3), round(float(j - y), 3)) for i, j in zip(q, w))                      # noqa: E731
    return Slot(name, (x, round(y, 3), z), corners(*box), look="side", bow=line(a, B.side_at(x + a, np.full(5, z))), lean=line(b, B.side_at(np.full(5, x), z + b)), **kw)


# what more of task 0883c's cabs nobody sees from far away
FAR_UNSEEN += ("GRILLE ROD", "GRILLE STAY", "INTAKE ROD", "INTAKE BAR", "LOWER SLOT", "HATCH GRIP", "CORNER SLOT", "ROOF DEFLECTOR EDGE", "INDICATOR", "CORNER SEAL", "DEFLECTOR STAY")


# --------------------------------------------------------------------------------------------- open doors, and what an open cab shows (task 0883c)
def _shrunk(o, d):
    q = np.asarray(max(cross(np.asarray(o, float)).offset(-d).to_polygons(), key=len))
    n = np.maximum(1, np.ceil(np.linalg.norm(np.roll(q, -1, 0) - q, axis=1) / .06)).astype(int)              # a point every 6 cm: read along its edges
    return np.concatenate([a + (b - a) * np.linspace(0, 1, k, False)[:, None] for a, b, k in zip(q, np.roll(q, -1, 0), n)])


def doorways(c: Cab, s: Shell, doors, floor, tread=None):
    """What one sees when a door stands open; call it last, before ``done``. ``doors`` = (outline, ("door_fl", "door_fr"), (x, z) of the arm rest, (x, z) of the pocket) each.
    The dark back of the joints is opened, a rubber lies round the hole, under the floor's edge a sill box with a tread, two handles; the door gets a rim, an arm rest, a pull, a pocket."""
    if not c.swing or c.away:
        return
    S, B = s.S, s.B
    C = S.coarse(.010)
    M = C.solid
    for w in s.holes:
        M = M - w
    if s.clear is not None:
        M = M - s.clear(.0)
    for o, *_ in doors:
        for a, b in ((.5, 1.7), (-1.7, -.5)):
            M = M - cutter(_shrunk(o, .040), SIDE, a, b)()
    V, T = C.surface(M)
    N = S.normals(V)
    if not c.close:
        from .coarse import coarser
        used, T, _l = coarser(V, T, .005)
        V, N = V[used], N[used]
    p = Part("JOINT BACK", "dark", V - N * c.back, T, N)
    p.even = not c.close
    c.out[:] = [q for q in c.out if q.name != "JOINT BACK"] + [p]
    n, inner = 52 if c.close else 36, B.wide - .17
    at = lambda x, z: float(side_line(S, [(x, z)])[0][0][1])                                                                   # noqa: E731
    for o, nodes, arm, pocket in doors:
        s.seam("ENTRY RUBBER", _shrunk(o, .040), "side", out=-.010, w=.010, deep=.060, n=n)
        q = _shrunk(o, .030)
        low = float(q[:, 1].min())
        if low < floor - .04:
            A = cross(q)
            under = cross(rect(-9, 0, 9, floor + .004, 0))
            ring = ((A - A.offset(-.014)) ^ under).simplify(.002)
            for w in ring.to_polygons():
                if len(w) > 3 and abs(np.sum(w[:, 0] * np.roll(w[:, 1], -1) - np.roll(w[:, 0], -1) * w[:, 1])) > 2e-3:
                    c.pair([plate("ENTRY SILL", "black", w, SIDE, inner, at(float(w[:, 0].mean()), low + .06) - .050, 0)])
            for w in (A ^ under).simplify(.002).to_polygons():
                c.pair([plate("ENTRY RISER", "trim", w, SIDE, inner - .012, inner, 0)])
        x0, x1 = float(q[:, 0].min()), float(q[(q[:, 1] < floor), 0].max(initial=q[:, 0].max()))
        c.pair([rbox("ENTRY EDGE", "alu", (x1 - x0 - .06, .035, .008), ((x0 + x1) / 2, inner - .010, floor + .024), .003, 1)])
        if tread and tread > low + .06:
            w = q[np.abs(q[:, 1] - tread) < .12]
            a = max(float(w[:, 0].min()), x1 - .42) + .03
            c.pair([rbox("ENTRY TREAD", "alu", (x1 - a - .03, .085, .016), ((x1 + a) / 2, inner + .045, tread), .005, 1)])
        # handles: one along each edge of the hole
        for rear in (True, False):
            z = (floor + .42, floor + 1.02)
            x = [float(q[(np.abs(q[:, 1] - k) < .16), 0].min() if rear else q[(np.abs(q[:, 1] - k) < .16), 0].max()) + (.055 if rear else -.055) for k in z]
            y = [at(a, k) for a, k in zip(x, z)]
            c.pair([tube("GRAB HANDLE", "black", [(x[0], y[0] - .055, z[0]), (x[0], y[0] - .105, z[0] + .03), (x[1], y[1] - .105, z[1] - .03), (x[1], y[1] - .055, z[1])], .013, 8 if c.close else 5)])
        # the door itself
        P, W = s.ring(_shrunk(o, .012), "side", n, 0)
        mine = [bar("DOOR RIM", "black", P, [(-.062, -.006), (-.026, -.007), (-.024, 0), (-.026, .007), (-.062, .006)], W, closed=True)]
        x, z = arm
        y = at(x, z) - .055
        mine += [soft_box("DOOR ARM REST", "interior", (.46, .085, .075), (x, y - .030, z), near=c.close, r=.022), rbox("DOOR SWITCHES", "gloss", (.15, .040, .010), (x + .13, y - .046, z + .038), .003, 1),
                 tube("DOOR PULL", "black", [(x - .10, y + .01, z + .10), (x - .09, y - .045, z + .10), (x + .10, y - .045, z + .10), (x + .11, y + .01, z + .10)], .012, 8 if c.close else 5),
                 rbox("DOOR LATCH", "alu", (.09, .016, .026), (x - .21, y - .008, z + .11), .006, 1)]
        x, z = pocket
        y = at(x, z) - .055
        mine += [soft_box("DOOR POCKET", "interior", (.46, .075, .17), (x, y - .024, z), near=c.close, r=.020), rbox("DOOR POCKET EDGE", "dark", (.40, .040, .008), (x, y - .030, z + .083), .002, 1)]
        for p in mine:
            for node, w in zip(nodes, (p, p.mirrored())):
                w.node = node
                c.out.append(w)


def front_arch(c: Cab, x, z, r, a0, a1, y):
    """The arch before the wheel, on the frame: it lies inside the cab's flare and runs down to the steps, so that nothing stands open there."""
    a = np.radians(np.linspace(a0, a1, 14 if c.close else 4 if c.far else 7))
    ring = [((x + k * math.cos(q)), z + k * math.sin(q)) for k, line in ((r + .027, a), (r, a[::-1])) for q in line]
    p = plate("ARCH FRONT", "black", np.array(ring[::-1]), SIDE, y - .10, y, 0 if c.away else .008)
    c.fixed += [p, p.mirrored()]


def behind_hatch(c: Cab, s: Shell, z, half, blue=True):
    """What the daily look needs, on the wall behind the front lid: fillers for washer and coolant, the dipstick, the wipers' motor with its rods, the heater's air grille. ``z`` = (low, high)."""
    if c.away:
        return
    (P,), (N,) = front_line(s.S, [(0, z[0])])
    on = lambda y, q: front_line(s.S, [(y, q)])[0][0]                                                                         # noqa: E731
    out, m = [], 14 if c.close else 8
    for y, mat in ((half * .80, "mark_blue"), (half * .62, "black"), (-half * .80, "yellow_hose")):
        p = on(y, z[0])
        out += [revolve("FILLER NECK", "dark", [(0, .022), (.036, .022), (.040, 0)], m, "x").moved(t=p), revolve("FILLER CAP", mat, [(0, .036), (.026, .036), (.031, .031), (.031, .020)], m, "x").moved(t=p)]
    a, b, k = on(-half * .72, z[1]), on(half * .55, z[1]), on(0, z[1])
    out += [tube("WIPER ROD", "steel", [a + [.018, 0, 0], k + [.022, 0, -.015], b + [.018, 0, 0]], .007, 6), rbox("WIPER MOTOR", "dark", (.035, .13, .075), k + [.012, .10, -.020], .010, 1)]
    w = (z[0] + z[1]) / 2
    out.append(rbox("HEATER GRILLE", "black", (.020, half * .55, (z[1] - z[0]) * .5), on(-half * .30, w) + [.006, 0, 0], .008, 1))
    if c.close:
        out += [rbox("HEATER BLADE", "dark", (.010, half * .50, .006), on(-half * .30, w + q) + [.018, 0, 0], 0, 0) for q in np.linspace(-.18, .18, 6) * (z[1] - z[0])]
    c.out += out


def intake_bellows(c: Cab, x, y, z0, z1, r=.075, to=.16):
    """The air pipe under the stack on the back wall: a rubber bellows that stays on the frame, then a bend inwards to the filter."""
    k = 1 if y > 0 else -1
    # The inlet opens into a horizontal filter canister on the chassis side.
    inlet = y - k * to
    c.fixed.append(revolve("AIR FILTER", "black", [(0, 0), (r, 0), (1.3 * r, .03), (1.3 * r, .20), (r, .22), (0, .22)],
                           18 if c.close else 9, "y").moved(t=(x, inlet - (.22 if k > 0 else 0), z0)))
    # A saddle below the filter reaches the outer web of the chassis rail.
    rail = .42
    span = abs(inlet) - .10 - rail
    c.fixed.append(rbox("FILTER BRACKET", "chassis", (.04, span, .15),
                        (x - .062, k * (rail + span / 2), z0 - .125), .004, int(c.close)))
    if c.away:
        c.fixed.append(tube("AIR PIPE", "black", [(x, y, z1), (x, y, z0 + .05), (x, y - k * .05, z0 + .005), (x, y - k * to, z0)], r * .95, 4 if c.far else 6))
        return
    n = 9 if c.close else 4
    zs = np.linspace(z1 - .004, z0 + .16, 2 * n + 1)
    c.fixed.append(revolve("AIR BELLOWS", "rubber", [(r * (1.0 if i % 2 else .82), float(q)) for i, q in enumerate(zs)], 20 if c.close else 10, "z").moved(t=(x, y, 0)))
    c.fixed.append(tube("AIR PIPE", "black", [(x, y, z0 + .17), (x, y, z0 + .06), (x, y - k * .05, z0 + .015), (x, y - k * to, z0)], r * .80, 14 if c.close else 7, spline=3 if c.close else 0))
COARSE["ARCH FRONT"] = COARSE["AIR PIPE"] = 2.0
COARSE["ROOF DEFLECTOR"] = .6                                                          # it stands out by itself against the sky


# --------------------------------------------------------------------------------------------- with a bonnet (task 0883d)
# what nobody sees of it from 25 metres, and from 70
UNSEEN += ("COWL SLOT", "BUMPER BOLT", "BONNET CATCH", "INNER WING", "INDICATOR RIM", "CAB MOUNT", "CAB SILL", "BUMPER IRON", "SUN VISOR FOOT", "BUMPER BACK")
HIDDEN += ("BUMPER BACK",)
SMALL += ("SUN VISOR FOOT",)
FAR_UNSEEN += (*UNSEEN[-10:], "BUMPER RECESS", "BONNET LOUVRE", "BONNET LINE", "BONNET STRIP", "WING EDGE", "SCREEN BAR", "WING LAMP", "HEAD LAMP POCKET", "GRILLE RIB", "LIGHT LINE MIDDLE")


@dataclass
class Tapered(Body):
    """A long piece whose width and height change along it: a bonnet, the wings. The same tables as ``Body``; ``inset`` = how far inside every face its cage starts."""
    inset: float = .12
    step: float = .075
    sides: tuple = ()                        # how far apart the rows across lie: () = evenly

    def cage(self, step=.085, fan=5):
        step, m = min(step, self.step), self.inset
        t = np.tan(np.linspace(0, math.pi / 4, fan + 1))[1:]
        t = 1 - (1 - t) ** 1.7                                                     # closer together at a tight edge
        nx = max(9, int((self.nose - self.rear - 2 * m) / step))
        ny = max(9, 2 * int(self.wide / step / 1.6) + 1)
        nz = max(4, int((self.top - self.low - 2 * m) / step))

        def axis(n):
            return np.concatenate([np.zeros(fan), np.arange(n), np.full(fan, n - 1)]).astype(int), np.concatenate([-t[::-1], np.zeros(n), t])
        (ix, ex), (iy, ey), (iz, ez) = axis(nx), axis(ny), axis(nz)
        G, F, _ = box_cage(len(ix), len(iy), len(iz), lambda i, j, k: (i, j, k))
        G = G.astype(int)
        i, j, k = G.T
        u, v, w = np.linspace(0, 1, nx)[ix[i]], np.linspace(-1, 1, ny)[iy[j]], np.linspace(0, 1, nz)[iz[k]]
        narrow = min(b for _a, b in self.tuck)
        x, z = self.rear + m + (self.nose - self.rear - 2 * m) * u, np.full(len(u), self.low + m)
        for _ in range(6):                                                         # the core follows all four faces
            y = v * np.maximum(self._h(x) * narrow - m, .03)
            z = self.low + m + np.maximum(self.roof_at(x, y) - self.low - 2 * m, .02) * w
            x = self.rear + m + (self.nose_at(y, z) - m - self.rear - m) * u
        C = np.stack([x, y, z], 1)
        D = np.stack([ex[i], ey[j], ez[k]], 1)
        last = np.array([len(ix) - 1, len(iy) - 1, len(iz) - 1])
        on = (G == 0) | (G == last)
        D = np.where(on, np.sign(D + 1e-9), D)
        D = np.where((G == 0) & on, -1.0, D)
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        a, b = np.zeros(len(C)), np.full(len(C), 3.0)
        for _ in range(42):
            q = (a + b) / 2
            out = self.field(C + D * q[:, None]) > 0
            a, b = np.where(out, a, q), np.where(out, q, b)
        return C + D * a[:, None], F


def doorway(c: Cab, s: Shell, x, arm, pocket, back=.055):
    """For a door that stands open, after ``inside``: what closes the joints is cut out of its opening, so that one looks in, and its inside gets an arm rest,
    a handle to pull, a speaker and a pocket round ``x`` at the heights ``arm`` and ``pocket``."""
    i = next((i for i, p in enumerate(c.out) if p.name == "JOINT BACK"), None)
    if not c.swing or i is None:
        return
    C = s.S.coarse(.010)
    M = C.solid
    for w in (*s.holes, *(() if s.clear is None else (s.clear(.0),)), both(np.asarray(c.door_line), SIDE, .55, 1.6)(.0)):
        M = M - w
    V, T = C.surface(M)
    N = s.S.normals(V)
    c.out[i] = Part("JOINT BACK", "dark", V - N * .024, T, N)
    P, _n = side_line(s.S, [(x, arm), (x, pocket)])
    a, b = P[:, 1] - back
    c.pair([rbox("DOOR LINING ARM", "dark", (.46, .075, .060), (x, a - .030, arm), .022, 2), rbox("DOOR LINING ARM", "interior", (.50, .024, .150), (x, a - .006, arm + .01), .011, 1),
            tube("DOOR LINING PULL", "gloss", [(x + .15, a - .015, arm + .10), (x + .15, a - .065, arm + .13), (x + .13, a - .065, arm + .24), (x + .13, a - .015, arm + .27)], .012, 8, spline=4),
            rbox("DOOR LINING POCKET", "dark", (.52, .050, .150), (x, b - .018, pocket), .016, 1), revolve("DOOR LINING SPEAKER", "dark", [(0, .008), (.070, .008), (.082, .002), (.084, -.012)], 24, "y").moved(np.diag([1.0, -1.0, 1.0]) @ np.diag([-1.0, 1.0, 1.0]), (x - .02, b - .002, (arm + pocket) / 2 - .01))])


# --------------------------------------------------------------------------------------------- taken apart into slots (task 0903b)
def for_slots(m, sill=1.2):
    """A cab as a type with slots wants it: the names that stand for two things are told apart. The bumper has a dark back of its own (below ``sill``), the mirror over the
    screen is none of the door's, the rubber under the hatch stays whatever hatch hangs there."""
    from .kit import Model
    if not isinstance(m, Model):                                    # cab_room's survey has measurements only
        return m
    for p in m.parts:
        if p.name == "JOINT BACK" and p.V[:, 2].max() < sill:
            p.name = "BUMPER BACK"
        # Only the side mirrors have feet. The site's upper ones also lie inside the screen's width.
        elif p.name.startswith("MIRROR") and not p.name.startswith(("MIRROR FOOT", "MIRROR DOUBLER", "MIRROR SLEEVE", "MIRROR NUT", "MIRROR GLAND")) and p.V[:, 0].min() > .9 and abs(p.V[:, 1]).max() < 1.18:
            p.name, p.node = "FRONT " + p.name, "cab" if m.springs else "body"
        elif p.name == "HATCH SEAL":
            p.name = "FRONT SEAL"
        elif p.name == "VISOR FOOT":
            p.name = "SUN VISOR FOOT"
        elif p.name.startswith(("ROOF DEFLECTOR", "DEFLECTOR STAY")):
            p.name = "FAIRING " + p.name
    return m


def band(cx, cz, r0, r1, a0, a1, n=12):
    """The outline of a wheel arch's edge from its zero (the slot stands at ``cx``, ``cz``): from r0 to r1, from ``a0`` to ``a1`` degrees round from the front. The outer line first,
    then the inner one back: a part finds both again (``cab_parts/arches.py``)."""
    a = np.radians(np.linspace(a0, a1, n))
    return tuple((round(float(r * math.cos(q)), 3), round(float(r * math.sin(q)), 3)) for r, w in ((r1, a), (r0, a[::-1])) for q in w)
