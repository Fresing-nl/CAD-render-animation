"""What the vans are made with (task 0887b; no Blender).

``Form`` = a van's outside as measured curves: the outline of its middle seen from the side (nose, bonnet, screen, roof, rear doors), how far
the front has gone back towards the corners, the half width up its height, the corners' radius along the outline. One function says how far
a point lies outside (``Form.field``), so an outline read from a drawing IS the outline of the shape, a reflection has no kink, and a
longer or higher van is other rows of numbers, never a stretched one. ``Sheet`` = that form as a skin with the words that cut and dress it;
``Van`` = the van while it is made: its ``done`` gives what ``make(v)`` of a file in ``vans_new/`` hands to the frame (``tasks/0887/VAN-API.md``).

Metres; x forward from the front axle, y left, z up from the road. Outlines on the front and the rear are (y, z), on the side (x, z), from
above (x, y). How to go from drawings to a van: ``tasks/0887/VAN-WAY.md``.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

from . import wheels
from .kit import (FRONT, LEVEL, SIDE, TOP, Door, Model, Part, Skin, bar, both, circle, at_level, cross, decimate, join, light_only, loops, m3, part, plate, prism, rbox, rect, rect_sd,
                  revolve, rounded, smoothstep, solid, thinned, triangles, tris, tube, vertex_normals, weld)
from .parts import (Lamp, both_sides, bowl, dress, fr_badge, lamp_box, lamp_over, number_plate, piece, resample, round_lamp, seat, split_doors, steering, tagged)
from .kit import cutter as _cutter
from .van_body import rim_of

MOST = {"close": 145000, "near": 48500, "light": 9000, "distant": 1000}   # triangles of the van itself, its wheels not counted (``van_frame.BUDGET``; the last: tasks/0885)


# --------------------------------------------------------------------------------------------- curves and outlines
def cutter(outline, frame, w0, w1):
    """The kit's cutter; its outline has only the points that count (Normal within 0.8 mm, Traffic 9): the pieces' borders stay light without being thinned."""
    if LEVEL[0] != "close":
        got = m3.CrossSection([np.asarray(outline, float)]).simplify(.009 if LEVEL[0] == "light" else .0008).to_polygons()
        outline = max(got, key=len) if got else outline
    return _cutter(outline, frame, w0, w1)


def curve(table):
    """[(at, value), …] -> a smooth function through the points that never overshoots them (Fritsch-Carlson); flat outside."""
    a, b = np.array(sorted(table), float).T
    if len(a) == 1:
        return lambda q: np.full(np.shape(q), b[0])
    h, d = np.diff(a), np.diff(b) / np.diff(a)
    m = np.concatenate([[d[0]], np.zeros(max(len(d) - 1, 0)), [d[-1]]])
    for i in range(1, len(a) - 1):
        if d[i] * d[i - 1] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def at(q):
        q = np.clip(np.asarray(q, float), a[0], a[-1])
        i = np.clip(np.searchsorted(a, q) - 1, 0, len(h) - 1)
        t = (q - a[i]) / h[i]
        return b[i] * (1 + 2 * t) * (1 - t) ** 2 + h[i] * m[i] * t * (1 - t) ** 2 + b[i + 1] * t * t * (3 - 2 * t) + h[i] * m[i + 1] * t * t * (t - 1)
    return at


def even(table, soft, step=.004):
    """The curve of a table, its bends spread over ``soft`` metres: what a sheet of steel does, and what a reflection needs."""
    f = curve(table)
    lo, hi = min(a for a, _b in table) - 4 * soft, max(a for a, _b in table) + 4 * soft
    q = np.arange(lo, hi + step, step)
    v = f(q)
    v[q < lo + 4 * soft], v[q > hi - 4 * soft] = f(lo + 4 * soft), f(hi - 4 * soft)
    k = np.exp(-.5 * (np.arange(-4 * soft, 4 * soft + step, step) / soft) ** 2)
    v = np.convolve(np.pad(v, len(k) // 2, "edge"), k / k.sum(), "valid")[:len(q)]
    return lambda x: np.interp(x, q, v)


def sym(right):
    """A closed outline from its right half (y >= 0, from the bottom to the top), mirrored to the left."""
    r = [tuple(p) for p in right]
    return np.array(r + [(-y, z) for y, z in r[::-1] if y > 1e-6])


def through(pts, step=.02, closed=False):
    """A smooth line through drawn points, as many points as it needs."""
    P = np.asarray(pts, float)
    Q = np.concatenate([P[-1:], P, P[:2]]) if closed else np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        ta, tb, tc = (max(np.linalg.norm(q) ** .5, 1e-6) for q in (b - a, c - b, d - c))
        m1 = tb * ((b - a) / ta - (c - a) / (ta + tb) + (c - b) / tb)
        m2 = tb * ((c - b) / tb - (d - b) / (tb + tc) + (d - c) / tc)
        for s in np.linspace(0, 1, max(1, int(np.ceil(np.linalg.norm(c - b) / step))), endpoint=False):
            out.append(b * (1 + 2 * s) * (1 - s) ** 2 + m1 * s * (1 - s) ** 2 + c * s * s * (3 - 2 * s) + m2 * s * s * (s - 1))
    return np.array(out if closed else out + [P[-1]])


def grown(outline, d):
    """An outline ``d`` metres larger (or smaller), its corners round; its largest piece."""
    c = cross(outline).offset(d, m3.JoinType.Round, 2.0, 32).to_polygons()
    return np.asarray(max(c, key=lambda p: abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))))


def less(outline, *holes, r=.01):
    """An outline without what lies in the others, its corners a little round."""
    c = cross(outline)
    for h in holes:
        c = c - cross(h)
    c = c.offset(-r, m3.JoinType.Miter, 2.0, 24).offset(r, m3.JoinType.Round, 2.0, 24)
    return np.asarray(max(c.to_polygons(), key=lambda p: abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))))


def span(o, v):
    """Where an outline (u, v) lies at v: the outermost two crossings, or None."""
    a, b = np.asarray(o), np.roll(o, -1, 0)
    hit = (a[:, 1] - v) * (b[:, 1] - v) < 0
    if hit.sum() < 2:
        return None
    a, b = a[hit], b[hit]
    u = a[:, 0] + (b[:, 0] - a[:, 0]) * (v - a[:, 1]) / (b[:, 1] - a[:, 1])
    return float(u.min()), float(u.max())


def poly_sd(P, o):
    """Signed distance of points (n, 2) to a closed outline, − inside."""
    a = np.asarray(o, float)
    b = np.roll(a, -1, 0)
    d, w = b - a, P[:, None] - a[None]
    t = np.clip(np.einsum("ijk,jk->ij", w, d) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    r = np.linalg.norm(w - t[:, :, None] * d[None], axis=2).min(1)
    y = P[:, 1:2]
    c = ((a[None, :, 1] > y) != (b[None, :, 1] > y)) & (P[:, :1] < d[None, :, 0] * (y - a[None, :, 1]) / np.where(np.abs(d[None, :, 1]) < 1e-12, 1e-12, d[None, :, 1]) + a[None, :, 0])
    return np.where(c.sum(1) % 2 == 1, -r, r)


# --------------------------------------------------------------------------------------------- the form
def _round(p, q, r):
    """Both conditions, the edge between them rounded to ``r``."""
    r = r * 1.24                                                                            # fuller than a circle (the same corner is cut off): its bend begins and ends at nothing,
    a, b = np.maximum(p + r, 0), np.maximum(q + r, 0)                                       # so the shine runs on from the flat into the round
    return np.maximum(np.maximum(p, q), (a ** 2.5 + b ** 2.5) ** .4 - r)


class Form:
    """``outline`` = [(x, z, radius of the corner between it and the side, soft)] round the middle of the van, from the lower edge of the nose up
    over bonnet, screen and roof to the rear doors and back along the underside; ``soft`` = over how many metres a bend is spread.
    ``back`` = [(z, [(y, metres the front has gone back there)])]: from height to height. ``half`` = [(z, half width)]; ``narrow`` =
    [(x, metres less on each side)]; ``crown`` = (z from which it counts, metres the roof falls at 1 m from the middle); ``stern`` = metres the rear goes in at 1 m;
    ``waist`` = ([(x, metres less on each side)], z0, z1): the same from z1 up, nothing below z0 (a cab that narrows towards the screen over full wings);
    ``wing`` = (outline, y0, y1, x0, x1): beside the middle, from y0 to y1 on, the outline goes over into this one, between x0 and x1 (both lines are the same there)."""
    def __init__(self, outline, back, half, narrow=((0, 0),), crown=(2.2, .06), soft=.03, stern=.03, wing=None, waist=None):
        P = np.array([(p[0], p[1]) for p in outline], float)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([P, P[:1]]), axis=0), axis=1))])
        Q = through(P, .01, closed=True)
        n = int(np.linalg.norm(np.diff(np.concatenate([Q, Q[:1]]), axis=0), axis=1).sum() / .004)
        C = resample(Q, n)
        # where each drawn point lies on the fine line: its own radius and softness there
        at = np.array([np.linalg.norm(C - p, axis=1).argmin() for p in P])
        order = np.argsort(at)
        ring = lambda v: np.interp(np.arange(n), np.concatenate([at[order] - n, at[order], at[order] + n]), np.tile(np.asarray(v, float)[order], 3))     # noqa: E731
        self.R = ring([p[2] for p in outline])
        w = ring([p[3] if len(p) > 3 else soft for p in outline]) / .004                       # spread, in points
        w = np.convolve(np.pad(w, 6, "wrap"), np.ones(13) / 13, "valid")
        steps = int(np.ceil((w.max() ** 2) / .5))
        for k in range(steps):                                                                  # a bend spreads as heat does
            C = C + (np.minimum(w * w, .5 * steps) / steps * .5)[:, None] * (np.roll(C, 1, 0) + np.roll(C, -1, 0) - 2 * C)
        self.R = np.convolve(np.pad(self.R, 12, "wrap"), np.ones(25) / 25, "valid")
        t = np.roll(C, -1, 0) - np.roll(C, 1, 0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        s = 1.0 if np.sum(C[:, 0] * np.roll(C[:, 1], -1) - np.roll(C[:, 0], -1) * C[:, 1]) > 0 else -1.0
        self.C, self.t, self.n, self.N = C, t, np.stack([t[:, 1], -t[:, 0]], 1) * s, n
        self.ds = float(np.linalg.norm(np.diff(C, axis=0), axis=1).mean())
        self.lo, self.hi = C.min(0) - .6, C.max(0) + .6
        self.g = .025
        gx, gz = np.arange(self.lo[0], self.hi[0], self.g), np.arange(self.lo[1], self.hi[1], self.g)
        G = np.stack(np.meshgrid(gx, gz, indexing="ij"), 2).reshape(-1, 2)
        near = np.empty(len(G), int)
        D = C[::4]
        for a in range(0, len(G), 4000):
            near[a:a + 4000] = ((G[a:a + 4000, None] - D[None]) ** 2).sum(2).argmin(1) * 4
        self.look = near.reshape(len(gx), len(gz))
        self.back = [(z, even(tab, .03)) for z, tab in back]
        self.half, self.narrow, self.crown = even(half, .022), even(narrow, .12), crown
        self.waist = None if waist is None else (even(waist[0], .12), *waist[1:])
        self.front, self.rear, self.stern = float(C[:, 0].max()), float(C[:, 0].min()), stern
        self.wide = max(b for _a, b in half)
        self.top, self.low = float(C[:, 1].max()), float(C[:, 1].min())
        self.wing = None if wing is None else (Form(wing[0], back, half, narrow, crown, soft, stern, None, waist), *wing[1:])      # ``wing`` = (an outline of its own beside the middle, from y, all of it from y)

    def gone(self, y, z):
        """How far the front has gone back at (y, z)."""
        a = np.abs(y)
        v = self.back[0][1](a)
        for (z0, _f), (z1, g) in zip(self.back[:-1], self.back[1:]):
            v = v + (g(a) - v) * smoothstep((z - z0) / (z1 - z0))
        return v

    def middle(self, x, z):
        """Signed distance to the outline of the middle, and the corner's radius there."""
        Q = np.stack([x, z], 1)
        i = np.clip(((Q - self.lo) / self.g + .5).astype(int), 0, np.array(self.look.shape) - 1)
        s = self.look[i[:, 0], i[:, 1]].astype(float)
        n = self.N
        for _ in range(3):
            j = np.floor(s).astype(int)
            f = (s - j)[:, None]
            a, b = j % n, (j + 1) % n
            c = self.C[a] * (1 - f) + self.C[b] * f
            t = self.t[a] * (1 - f) + self.t[b] * f
            s = s + np.clip(np.einsum("ij,ij->i", Q - c, t) / self.ds, -12, 12)
        j = np.floor(s).astype(int)
        f = (s - j)[:, None]
        a, b = j % n, (j + 1) % n
        c, m = self.C[a] * (1 - f) + self.C[b] * f, self.n[a] * (1 - f) + self.n[b] * f
        return np.einsum("ij,ij->i", Q - c, m), self.R[a] * (1 - f[:, 0]) + self.R[b] * f[:, 0]

    def side(self, x, z):
        """Half width at (x, z)."""
        w = self.half(z) - self.narrow(x)
        return w if self.waist is None else w - self.waist[0](x) * smoothstep((z - self.waist[1]) / (self.waist[2] - self.waist[1]))

    def field(self, P):
        """< 0 inside, > 0 outside, about metres near the surface."""
        x, y, z = np.asarray(P, float).T
        z0, fall = self.crown
        ahead, aft = smoothstep((x + 2.3) / 1.3), smoothstep((self.rear + 1.6 - x) / 1.2)
        u, v = x + self.gone(y, z) * ahead - self.stern * y * y * aft, z + fall * y * y * smoothstep((z - z0) / .20)
        p, r = self.middle(u, v)
        if self.wing:
            f, y0, y1, x0, x1 = self.wing
            on = (np.abs(y) > y0) & (u > x0) & (u < x1)
            if on.any():
                g, (q, rq) = smoothstep((np.abs(y[on]) - y0) / (y1 - y0)), f.middle(u[on], v[on])
                p[on], r[on] = p[on] + (q - p[on]) * g, r[on] + (rq - r[on]) * g
        return _round(p, np.abs(y) - self.side(x, z), r)

    def grad(self, P, e=5e-4):
        P = np.asarray(P, float)
        k = len(P)
        D = np.concatenate([P + d for d in e * np.eye(3)] + [P - d for d in e * np.eye(3)])
        f = self.field(D).reshape(6, k)
        return ((f[:3] - f[3:]) / (2 * e)).T

    def normals(self, P):
        g = self.grad(P)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)

    def onto(self, P, times=3):
        """Points put on the surface, straight along its normal."""
        P = np.array(P, float)
        for _ in range(times):
            g = self.grad(P)
            P -= np.clip(self.field(P) / np.maximum((g * g).sum(1), .05), -.03, .03)[:, None] * g
        return P

    def mesh(self, h=.035):
        """The surface as an even mesh of quads (surface nets on a grid of ``h``), its points put on it exactly -> (points, quads)."""
        lo = np.array([self.rear - 2.2 * h, 0, self.low - 2.2 * h])
        ny = int(np.ceil((self.wide + 2 * h) / h))
        lo[1] = -(ny - .5) * h
        N = np.array([int((self.front - lo[0]) / h) + 3, 2 * ny, int((self.top - lo[2]) / h) + 3])
        c = 4                                                                              # first a coarse look: most of the room is far from the skin
        F = np.full(N, 9.0)
        cn = -(-N // c)
        I = np.stack(np.meshgrid(*[np.arange(q) for q in cn], indexing="ij"), 3).reshape(-1, 3)
        f = self.field(lo + (I * c + (c - 1) / 2) * h)
        near = np.abs(f) < 1.5 * c * h
        for i, v in zip(I[~near], f[~near]):
            a = i * c
            F[a[0]:a[0] + c, a[1]:a[1] + c, a[2]:a[2] + c] = v
        q = np.stack(np.meshgrid(*[np.arange(c)] * 3, indexing="ij"), 3).reshape(-1, 3)
        J = (I[near][:, None] * c + q[None]).reshape(-1, 3)
        J = J[(J < N).all(1)]
        F[J[:, 0], J[:, 1], J[:, 2]] = self.field(lo + J * h)
        # one point in every cell the surface goes through, at the middle of its crossings
        S, V, n = F < 0, np.zeros((*(N - 1), 3)), np.zeros(N - 1)
        corner = [(a, b, d) for a in (0, 1) for b in (0, 1) for d in (0, 1)]
        cut = lambda A, o: A[o[0]:o[0] + N[0] - 1, o[1]:o[1] + N[1] - 1, o[2]:o[2] + N[2] - 1]                    # noqa: E731
        for o in corner:
            for ax in range(3):
                if o[ax]:
                    continue
                p = tuple(o[k] + (k == ax) for k in range(3))
                f0, f1 = cut(F, o), cut(F, p)
                x = (f0 < 0) != (f1 < 0)
                t = np.where(x, f0 / np.where(x, f0 - f1, 1), 0)
                for k in range(3):
                    V[..., k] += np.where(x, o[k] + (t if k == ax else 0), 0)
                n += x
        has = n > 0
        idx = np.full(N - 1, -1)
        idx[has] = np.arange(has.sum())
        P = lo + (np.argwhere(has) + V[has] / n[has][:, None]) * h
        Q = []
        for ax in range(3):
            b, d = (ax + 1) % 3, (ax + 2) % 3
            s0, s1 = [slice(1, -1)] * 3, [slice(1, -1)] * 3
            s0[ax], s1[ax] = slice(0, -1), slice(1, None)
            a, e = S[tuple(s0)], S[tuple(s1)]
            w = np.argwhere(a != e)
            i = w + 1
            i[:, ax] -= 1
            inside = a[tuple(w.T)]
            u, v = np.eye(3, dtype=int)[b], np.eye(3, dtype=int)[d]
            f4 = np.stack([idx[tuple((i - u - v).T)], idx[tuple((i - v).T)], idx[tuple(i.T)], idx[tuple((i - u).T)]], 1)
            Q.append(np.where(inside[:, None], f4, f4[:, ::-1]))
        return self.onto(P, 4), np.concatenate(Q)


# --------------------------------------------------------------------------------------------- the skin
def sewn(V, T, near=2e-4):
    """The slits closed that cutting leaves: where a border has a point between the two ends of the border across, the triangle there gets that point too.
    (Open, each slit would be given a rolled edge of its own: a hairline in the paint.) Edges shorter than ``near`` go first, crumbs last."""
    if not len(T):
        return T
    to = np.arange(len(V))
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    for a, b in E[np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) < near].tolist():
        while to[a] != a:
            a = to[a]
        while to[b] != b:
            b = to[b]
        to[max(a, b)] = min(a, b)
    while not np.array_equal(to, to[to]):
        to = to[to]

    def whole(T):
        """No triangle without a surface, and of two that lie over each other (they run along one border the same way) only the larger."""
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
        T = T[np.argsort(-area, kind="stable")]
        while True:
            E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
            _, first, inv = np.unique(E[:, 0] * 2 ** 31 + E[:, 1], return_index=True, return_inverse=True)
            low = np.full(len(first), len(T))
            np.minimum.at(low, inv.reshape(-1), np.tile(np.arange(len(T)), 3))
            over = (low[inv.reshape(-1)] < np.tile(np.arange(len(T)), 3)).reshape(3, -1).any(0)
            if not over.any():
                return T
            T = np.delete(T, np.flatnonzero(over)[-1], 0)
    T = whole(to[T])
    for _ in range(4):
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
        code = E[:, 0] * 2 ** 31 + E[:, 1]
        open_ = np.flatnonzero(~np.isin(E[:, 1] * 2 ** 31 + E[:, 0], code))
        if not len(open_):
            break
        rim, new, gone = np.unique(E[open_]), [], set()
        R = V[rim]
        for e in open_:
            a, b, t, k = E[e, 0], E[e, 1], int(e % len(T)), int(e // len(T))
            if t in gone:
                continue
            d = V[b] - V[a]
            long = math.sqrt(d @ d)
            if long < 2 * near:
                continue
            q = (R - V[a]) @ d / long
            on = np.flatnonzero((q > near) & (q < long - near))
            on = on[np.linalg.norm(R[on] - V[a] - q[on, None] * d / long, axis=1) < 1.5 * near]
            on = on[rim[on] != T[t, (k + 2) % 3]]
            if len(on):
                row = [a, *rim[on[np.argsort(q[on])]], b]
                gone.add(t)
                new += [(i, j, T[t, (k + 2) % 3]) for i, j in zip(row[:-1], row[1:])]
        if not new:
            break
        T = whole(np.concatenate([np.delete(T, list(gone), 0), np.array(new, T.dtype)]))
    own = np.arange(len(V))                                                                       # which triangles hang together
    while True:
        low = own[T].min(1)
        new = own.copy()
        for k in range(3):
            np.minimum.at(new, T[:, k], low)
        if np.array_equal(new, own):
            break
        own = new
    of = own[T[:, 0]]
    big = np.bincount(of, np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2, len(V))
    T = T[big[of] > min(3e-4, .02 * big.sum())]
    fill = []
    for ring in loops(T):
        Q = V[ring]
        c = Q.mean(0)
        round_ = np.linalg.norm(Q - np.roll(Q, 1, 0), axis=1).sum()
        if len(ring) < 16 and np.linalg.norm(np.cross(Q - c, np.roll(Q, -1, 0) - c).sum(0)) < .004 * round_:
            fill += [(ring[0], j, i) for i, j in zip(ring[1:-1], ring[2:])]
    return np.concatenate([T, np.array(fill, T.dtype)]) if fill else T


class Shape(Skin):
    """The kit's ``Skin`` on a :class:`Form`: every point of a piece lies on the form itself and takes its normal from it."""
    def __init__(self, form: Form, h=.035, tol=.0004, height=None, scores=(), keep=1.0, lips=True, fine=None, end=None):
        self.fine = fine
        self.form, self.height, self.keep, self.lips, self.bits = form, height, keep, lips, None
        self.scores = [(c, np.array(c.bounding_box())) for c in scores]
        V, F = form.mesh(h)
        self.Vm, self.Tm = V, tris(F)
        self.Nm = form.normals(V)
        self.bvh = BVHTree.FromPolygons(V.tolist(), self.Tm.tolist())
        S = m3.Manifold(m3.Mesh(V.astype(np.float32), self.Tm.astype(np.uint32)))
        assert S.status() == m3.Error.NoError and S.volume() > 0, (S.status(), S.volume())
        self.solid = (S.simplify(tol) if tol else S).as_original()
        self.sid = self.solid.original_id()
        if end is not None:                                                                # a chassis cab: nothing behind its back wall
            self.whole, self.solid = self.solid, self.solid.trim_by_plane((1.0, 0.0, 0.0), end)
        self.taken, self.parts = [], []

    def normals(self, P):
        return self.form.normals(P)

    def surface(self, M):
        if self.bits:                                                                # (what ``finish`` cut along the scores)
            got, n, self.bits = [super(Shape, self).surface(q) for q in self.bits], 0, None
            V, T = [], []
            for v, t in got:
                V.append(v), T.append(t + n)
                n += len(v)
            V, T = weld(np.concatenate(V), np.concatenate(T))
        else:
            V, T = super().surface(M)
        T = sewn(V, T)
        return self.finer(self.form.onto(V, 2), T) if len(V) else (V, T)

    def finer(self, V, T):
        """Points added where the shine between two of them is not what the sheet's is (``fine`` = radians off, metres off, the shortest edge)."""
        if not self.fine or not len(T):
            return V, T
        off, dent, least = self.fine
        look = lambda P: (lambda N: (self.lean(P, N), self.height(P) if self.height else np.zeros(len(P))))(self.form.normals(P))                 # noqa: E731
        N, h = look(V)
        good = np.zeros(0, np.int64)                                                       # edges looked at and right
        for _ in range(6):
            n = len(V)
            E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
            code, inv = np.unique(E[:, 0] * 2 ** 31 + E[:, 1], return_inverse=True)
            inv = inv.reshape(3, -1).T
            a, b = code >> 31, code & (2 ** 31 - 1)
            long = np.linalg.norm(V[a] - V[b], axis=1)
            ask = np.flatnonzero((long > 2 * least) & ~np.isin(code, good))
            if not len(ask):
                break
            P = self.form.onto((V[a[ask]] + V[b[ask]]) / 2, 2)
            Np, hp = look(P)
            m = N[a[ask]] + N[b[ask]]
            m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
            bad = (np.linalg.norm(m - Np, axis=1) > off) | (np.abs(hp - (h[a[ask]] + h[b[ask]]) / 2) > dent)
            good = np.concatenate([good, code[ask[~bad]]])
            cut = np.zeros(len(code), bool)
            cut[ask[bad]] = True
            top = inv[np.arange(len(T)), long[inv].argmax(1)]                              # a triangle is cut at its longest edge too: no slivers
            while True:
                more = cut[inv].any(1) & ~cut[top] & (long[top] > least)
                if not more.any():
                    break
                cut[top[more]] = True
            if not cut.any():
                break
            c = np.flatnonzero(cut)
            new = np.full(len(code), -1)
            new[c] = n + np.arange(len(c))
            Q = self.form.onto((V[a[c]] + V[b[c]]) / 2, 2)
            Nq, hq = look(Q)
            V, N, h = np.concatenate([V, Q]), np.concatenate([N, Nq]), np.concatenate([h, hq])
            k = new[inv]                                                                    # (triangle: the new point on edge 01, 12, 20)
            many = (k >= 0).sum(1)
            out = [T[many == 0]]
            for q in range(3):                                                              # turned until the pattern fits
                t, e = np.roll(T, -q, 1), np.roll(k, -q, 1)
                one = (many == 1) & (e[:, 0] >= 0)
                out += [np.stack([t[one, 0], e[one, 0], t[one, 2]], 1), np.stack([e[one, 0], t[one, 1], t[one, 2]], 1)]
                two = (many == 2) & (e[:, 2] < 0)
                out += [np.stack([e[two, 0], t[two, 1], e[two, 1]], 1), np.stack([t[two, 0], e[two, 0], e[two, 1]], 1), np.stack([t[two, 0], e[two, 1], t[two, 2]], 1)]
            w = many == 3
            t, e = T[w], k[w]
            out += [np.stack([t[:, 0], e[:, 0], e[:, 2]], 1), np.stack([e[:, 0], t[:, 1], e[:, 1]], 1), np.stack([e[:, 2], e[:, 1], t[:, 2]], 1), e]
            T = np.concatenate(out)
        return V, T

    def on(self, origin, direction):
        P, N = self.on_many([origin], direction)
        return (P[0], N[0]) if len(P) else None

    def on_many(self, origins, directions):
        """Where lines meet the skin -> points and normals (with the pressings); a line that misses is left out."""
        D = np.broadcast_to(np.asarray(directions, float), (len(origins), 3))
        got = [(h, d) for h, d in ((self.bvh.ray_cast(o, e)[0], d) for o, e, d in zip(np.asarray(origins, float).tolist(), D.tolist(), D)) if h is not None]
        if not got:
            return np.zeros((0, 3)), np.zeros((0, 3))
        P, d = np.array([g[0] for g in got], float), np.array([g[1] for g in got])
        d = d / np.linalg.norm(d, axis=1, keepdims=True)
        for _ in range(4):
            g = self.form.grad(P)
            P = P + d * np.clip(-self.form.field(P) / np.minimum(np.einsum("ij,ij->i", g, d), -.12), -.02, .02)[:, None]
        return self.shape(P, self.normals(P))

    def finish(self, name, M, mat, *a, **kw):
        """Cut along the scores that lie on this piece; each cuts only the bits it touches (what most of the time went to)."""
        bits = [(q, np.array(q.bounding_box())) for q in ([] if M.is_empty() else [M])]
        for c, k in self.scores:
            new = []
            for q, b in bits:
                if (k[:3] < b[3:]).all() and (k[3:] > b[:3]).all():
                    new += [(w, np.array(w.bounding_box())) for w in q.split(c) if not w.is_empty()]
                else:
                    new.append((q, b))
            bits = new
        self.bits, all_, self.scores = [q for q, _b in bits], self.scores, []
        try:
            return super().finish(name, M, mat, *a, **kw)
        finally:
            self.scores, self.bits = all_, None


# what is pressed into the sheet ------------------------------------------------------------------------------
class Pressed:
    """The pressings of a skin: a sum of functions of the points, and the prisms along whose borders points are wanted."""
    def __init__(self):
        self.of, self.scores = [], []

    def __call__(self, P):
        h = np.zeros(len(P))
        for f in self.of:
            h += f(P)
        return h

    def field(self, outline, depth, soft=.022, y=.70, side=0):
        """A field pressed ``depth`` into the sides (+: out), its step ``soft`` wide."""
        o = np.asarray(outline, float)

        def f(P):
            on = (P[:, 1] * (side or 1) > y) if side else np.abs(P[:, 1]) > y
            h = np.zeros(len(P))
            if on.any():
                h[on] = depth * smoothstep(-poly_sd(P[on][:, [0, 2]], o) / soft)
            return h
        self.of.append(f)
        for q in (-.7, 0, .5, 1, 1.7):                                                            # the outer rows lie on the flat: the step's light ends there
            c = cutter(o, SIDE, y, 1.6)(-q * soft)
            self.scores += [c, c.mirror([0, 1, 0])] if not side else [c if side > 0 else c.mirror([0, 1, 0])]
        return self

    def fold(self, line, drop, soft=.02, fade=.25, ends=.12, y=.70):
        """A fold along (x, z) on the sides: under it the sheet lies ``drop`` further in, coming back over ``fade`` metres."""
        a = np.asarray(line, float)
        a = a[np.argsort(a[:, 0])]

        def f(P):
            d = np.interp(P[:, 0], a[:, 0], a[:, 1]) - P[:, 2]
            e = smoothstep((P[:, 0] - a[0, 0]) / ends) * smoothstep((a[-1, 0] - P[:, 0]) / ends)
            return (np.abs(P[:, 1]) > y) * -drop * e * smoothstep(d / soft) * (1 - smoothstep((d - soft) / fade))
        self.of.append(f)
        for d in (0, soft / 2, soft):
            o = np.concatenate([a - [0, d], [[a[-1, 0], a[-1, 1] - .6], [a[0, 0], a[0, 1] - .6]]])
            c = cutter(o, SIDE, y, 1.6)(0)
            self.scores += [c, c.mirror([0, 1, 0])]
        return self

    def crease(self, line, drop, w=.07, look="roof", ends=.10, side=1):
        """A sharp fold with a hollow beside it, ``drop`` deep ``w`` metres from the fold and running out from there. ``roof``: line of (x, y) on the
        bonnet, the hollow towards the middle (``side`` -1: outwards); ``front``: line of (y, z), the hollow under it; ``side``: line of (x, z). Left and right."""
        a = np.asarray(line, float)
        a = a[np.argsort(a[:, 0])]
        i, j = {"roof": (0, 1), "front": (1, 2), "side": (0, 2)}[look]

        def f(P):
            u, v = P[:, i] if i == 0 else np.abs(P[:, 1]), np.abs(P[:, j])
            d = np.maximum((np.interp(u, a[:, 0], a[:, 1]) - v) * side, 0) / w
            on = {"front": P[:, 0] > -.5, "roof": smoothstep((P[:, 2] - .96) / .10) * (P[:, 0] > -.2), "side": np.abs(P[:, 1]) > .7}[look]
            e = smoothstep((u - a[0, 0]) / ends + (1 if look == "front" else 0)) * smoothstep((a[-1, 0] - u) / ends)
            return on * -drop * e * d * np.exp((1 - d * d) / 2)                                            # gone after three widths: a bonnet's fold must not reach the wing
        self.of.append(f)
        for q in (-.10, 0, .10, 1.1):                                                              # close rows at the fold itself: it shines as a sharp edge
            b = a - [0, side * w * q]
            o = np.concatenate([b, b[::-1] - [0, .35 if look == "roof" else side * .5]])                    # a prism's lower end must not come out through the wing
            c = cutter(o, TOP, 1.02, 1.5)(0) if look == "roof" else cutter(o, FRONT, 0, 2.0)(0) if look == "front" else cutter(o, SIDE, .7, 1.6)(0)
            self.scores += [c, c.mirror([0, 1, 0])]
        return self

    def waist(self, outline, arches, top, pit, out, wide=.10, flare=.017, lip=(.045, .009), below=-.008, hollow=.012, ahead=9.0, ends=(-9, 9), y=.70):
        """The lower half of the sides, as cuts through a real one show it: from ``top`` (a height) the sheet leans in, ``pit`` deep at ``outline`` (x, z);
        from there it comes out again over ``wide`` metres, to ``below`` between the wheels and to ``out`` at a wheel opening. So a flare grows out of the
        side by itself: widest over the wheel, gone where it meets the doors. ``arches`` = outlines of the openings; the last ``lip`` metres before one bend
        in again. ``hollow`` = the dip right above the line where the side is still upright (over a wheel); ahead of x = ``ahead`` the lean is less. ``ends`` = (x rear, x front): it runs out before them."""
        o = np.asarray(outline, float)
        low = float(np.median(o[o[:, 1] > .3][:, 1]))

        def away(q):
            return np.min([poly_sd(q, np.asarray(a, float)) for a in arches], axis=0)

        def f(P):
            on = (np.abs(P[:, 1]) > y) & (P[:, 2] < top + .16)
            h = np.zeros(len(P))
            if on.any():
                q = P[on][:, [0, 2]]
                lean = np.clip((top - q[:, 1]) / (top - low), 0, 1)
                lean = np.where(lean < .25, 2 * lean * lean, lean - .125) / .875                                           # bends in softly, then straight
                d, e = -poly_sd(q, o), np.maximum(away(q), 0)
                lean = (-pit * lean - hollow * (1 - lean) * np.exp(-np.maximum(-d, 0) / .035)) * (1 - .8 * smoothstep((q[:, 0] - ahead) / .30))
                to = np.maximum(out - flare * (e / .20) ** 1.3, below) - lip[1] * np.clip(1 - e / lip[0], 0, 1)
                a = np.clip(d / wide, 0, 1)
                h[on] = (lean + (to - lean) * (1 - (1 - a) ** 2.6)) * smoothstep((q[:, 0] - ends[0]) / .14) * smoothstep((ends[1] - q[:, 0]) / .32)
            return h
        self.of.append(f)
        lines = [(o, -q) for q in (-.004, 0, .004, wide)]
        for a in arches:
            lines += [(a, lip[0] + q) for q in (-.004, 0, .004)] 
        lines += [(rect(o[:, 0].min() - 9, z, 9, 5, 0, 1), 0) for z in (top,)]
        lines += [(rect(x - 9, -1, x, top, 0, 1), 0) for e, s in zip(ends, (.14, -.32)) for x in (e, e + s) if abs(e) < 8]
        for w, off in lines:
            c = cutter(np.asarray(w, float), SIDE, y, 1.6)(off)
            self.scores += [c, c.mirror([0, 1, 0])]
        return self

    def ribs(self, ys, x0, x1, w, out, z, soft=.02, r=.03, rows=(0, 1)):
        """Ribs along the roof between x0 and x1; ``rows`` = where points lie across their slope (with .5 it shines evenly along the whole rib)."""
        def f(P):
            h = np.zeros(len(P))
            on = P[:, 2] > z
            for y in ys:
                h[on] = np.maximum(h[on], smoothstep(-rect_sd(P[on, 0], P[on, 1], x0, y - w / 2, x1, y + w / 2, min(r, w * .48)) / soft))
            return h * out
        self.of.append(f)
        self.scores += [cutter(rect(x0, y - w / 2, x1, y + w / 2, min(r, w * .48), 3), TOP, z, 4)(-q * soft) for y in ys for q in rows]
        return self

    def more(self, f, *scores):
        self.of.append(f)
        self.scores += list(scores)
        return self


# --------------------------------------------------------------------------------------------- a skin and its words
class Cut:
    """An outline pushed through the van; ``one`` = its left (or only) half, calling it gives both."""
    def __init__(self, one, two=False):
        self.one, self.two = one, two

    def __call__(self, off=0.0):
        a = self.one(off)
        return a + a.mirror([0, 1, 0]) if self.two else a


def grown_cut(c, d):
    """The same outline ``d`` larger."""
    return Cut(lambda off=0.0: c.one(off + d), c.two)


def halves(p):
    """A piece that lies on both sides as two: left, right."""
    left = p.V[p.T].mean(1)[:, 1] > 0
    return piece(p, p.T[left], p.node), piece(p, p.T[~left], p.node)


class Sheet:
    """One form as a skin: cut, dressed, sunk. ``look``: ``front`` / ``pair`` (left and right on the front), ``side`` (both sides), ``left``,
    ``right``, ``back``, ``backs`` (left and right on the rear), ``roof``."""
    def __init__(self, van, form: Form, pressed=None, end=None, grid=(.046, .0016, .09), light=.08):
        """``grid`` = Normal's mesh of the form: its cells, how far it may be off, how far its shine may be off between two points (radians) (a form with corners rounder than a cell needs smaller ones), ``light`` = Traffic's cells."""
        near, close = van.near, van.close
        if PLAIN[0]:
            pressed = None
        self.S = Shape(form, .029 if close else grid[0] if near else .10 if PLAIN[0] else light, .00030 if close else grid[1] if near else .014 if PLAIN[0] else .004, height=pressed if pressed and pressed.of else None, scores=pressed.scores if pressed else (),
                       lips=near, end=end, fine=(.025, .0005, .008) if close else (grid[2], .0018, .030) if near else None if PLAIN[0] else (.13, .003, .045))
        self.S.parts = van.out
        self.van, self.B, self.out, self.near = van, form, van.out, near
        self.brow = lambda y: 0 * y + form.front + .3                                 # look "screen" = the front seen from here on, x at y: a windscreen whose foot lies lower than the bonnet's rear edge
        self.holes = []                                                              # where one looks through the lining behind the sheet

    # -- outlines through the skin
    def by(self, look, outline, deep=None):
        o, B = np.asarray(outline, float), self.B
        if look == "screen":
            y = np.linspace(-1.1, 1.1, 45)
            c, behind = Cut(cutter(o, FRONT, B.front - (deep or 1.2), B.front + .4)), cutter(np.concatenate([np.stack([self.brow(y), y], 1), [(B.rear - 1, 1.1), (B.rear - 1, -1.1)]]), TOP, B.low - 1, B.top + 1)(0)
            return Cut(lambda off=0.0: c.one(off) ^ behind)
        if look in ("front", "pair"):
            return Cut(cutter(o, FRONT, B.front - (deep or 1.2), B.front + .4), look == "pair")
        if look in ("back", "backs"):
            return Cut(cutter(o, FRONT, B.rear - .4, B.rear + (deep or .32)), look == "backs")
        if look == "roof":
            return Cut(cutter(o, TOP, B.top - (deep or .4), B.top + .4))
        a, b = deep or .55, 1.7
        return Cut(cutter(o, SIDE, -b, -a) if look == "right" else cutter(o, SIDE, a, b), look == "side")

    def wrap(self, front, side, back=False):
        """What lies inside one outline seen from the front (or the rear) and one from the side: a lamp round the corner. Both sides."""
        B = self.B
        a = cutter(np.asarray(front, float), FRONT, *((B.rear - .4, B.rear + 1.0) if back else (B.front - 1.2, B.front + .4)))
        b = cutter(np.asarray(side, float), SIDE, .30, 1.7)
        return Cut(lambda off=0.0: a(off) ^ b(off), True)

    def cut(self, name, c, mat="body", gap=.006, r=.003, depth=.020, lift=0.0, **kw):
        return self.S.cut(name, c, mat, gap=gap, r=r, depth=depth + max(lift, 0), lift=lift, **kw)

    def panel(self, name, look, outline, mat="body", deep=None, **kw):
        return self.cut(name, self.by(look, outline, deep), mat, **kw)

    def gone(self, c, hole=True):
        """Nothing is left there."""
        self.S.cut("GONE", c, "body", gap=0, keep=False, lip=False)
        if hole:
            self.holes.append(c(0))

    # -- recesses
    def sunk(self, name, c, depth=.08, wall="black", floor="dark", way=(-1, 0, 0), shrink=1.0, cut=True, gap=.004, r=.004, grow=0.0):
        """A recess: the skin's own piece set ``depth`` back along ``way``, with walls: its floor follows the surface. What lies behind the sheet (the black
        behind the joints 26 mm, the lining) is open there: a recess deeper than that would have it run through."""
        S = self.S
        if cut:
            self.cut(name, c, gap=gap, r=r, keep=False)
        V, T = S.surface(S.solid ^ c.one(grow))
        if not self.near and len(T) > 60:
            V, T = decimate(V, T, 40)
        N, w = S.normals(V), np.asarray(way, float)
        w = w / np.linalg.norm(w)
        m = (V.max(0) + V.min(0)) / 2
        Q = V + (V - m) * (shrink - 1) * (1 - np.abs(w)) + w * depth
        P = [Part(name, floor, Q, T, N)]
        A, X, n = [], [], 0
        for ring in loops(T):
            k = len(ring)
            i, j = np.arange(k), (np.arange(k) + 1) % k
            A += [V[ring] - N[ring] * .003, Q[ring]]
            X += [np.stack([i, j, k + i], 1) + n, np.stack([j, k + j, k + i], 1) + n]
            n += 2 * k
        P.append(part(name, wall, np.concatenate(A), np.concatenate(X), 40))
        self.holes.append(c(.042))
        P += [p.mirrored() for p in P] if c.two else []
        self.out += P
        return P

    def inset(self, name, mat, c, back=.02, wall=.03, wall_mat=None):
        """A trim plate behind the skin: it follows the surface ``back`` behind it, its edges (those of its openings too) run ``wall`` further back."""
        S = self.S
        V, T = S.surface(S.solid ^ c.one(0))
        N = S.normals(V)
        Q = V - N * back
        P, A, X, n = [Part(name, mat, Q, T, N)], [], [], 0
        for ring in loops(T):
            k = len(ring)
            i, j = np.arange(k), (np.arange(k) + 1) % k
            A += [Q[ring], Q[ring] - N[ring] * wall]
            X += [np.stack([i, k + i, j], 1) + n, np.stack([j, k + i, k + j], 1) + n]
            n += 2 * k
        P.append(part(name, wall_mat or mat, np.concatenate(A), np.concatenate(X), 40))
        P += [p.mirrored() for p in P] if c.two else []
        self.out += P
        return P

    # -- lines on the skin
    def ring(self, outline, look="side", n=110):
        """An outline as points on the skin and their normals (the left side when there are two)."""
        o = resample(outline, n if self.near else 28)
        return self.line(o, look)

    def line(self, pts, look="side"):
        p = np.asarray(pts, float)
        u, v, far = p[:, 0], p[:, 1], lambda q: np.full(len(p), q)
        if look == "screen":
            return self.S.on_many(np.stack([self.brow(u), u, v], 1), (-1, 0, 0))
        O, D = {"roof": (np.stack([u, v, far(9.0)], 1), (0, 0, -1)), "right": (np.stack([u, far(-3.0), v], 1), (0, 1, 0)), "front": (np.stack([far(3.0), u, v], 1), (-1, 0, 0)),
                "back": (np.stack([far(-12.0), u, v], 1), (1, 0, 0)), "side": (np.stack([u, far(3.0), v], 1), (0, -1, 0))}[{"pair": "front", "backs": "back", "left": "side"}.get(look, look)]
        return self.S.on_many(O, D)

    def seam(self, name, outline, look="side", out=0.0, w=.006, mat="rubber", deep=.012, n=110):
        """Something soft lying along an outline: a seal in a joint."""
        P, N = self.ring(outline, look, n)
        p = bar(name, mat, P, [(-deep, -w), (out - .001, -w), (out, 0), (out - .001, w), (-deep, w)], N, closed=True)
        self.out += [p, p.mirrored()] if look in ("pair", "side", "backs") else [p]

    def strip(self, name, mat, pts, section, look="side", lift=0.0, angle=30, closed=False):
        """A moulding along a line; ``section`` = [(out, across), …]."""
        pts = [tuple(p) for p in pts]
        P, N = self.line(pts if self.near else pts[::max(1, len(pts) // 5)], look)
        p = bar(name, mat, P + N * lift, section, N, angle=angle, closed=closed)
        self.out += [p, p.mirrored()] if look in ("pair", "side", "backs") else [p]
        return p

    def girdle(self, name, mat, z, c, half, section, back=False, n=73):
        """A bar round the nose (or the rear) at height ``z``: laid where rays from ``c`` = (x, y) inside meet the skin, ``half`` degrees to each side."""
        a = np.radians(np.linspace(-half, half, n if self.near else 9)) + (math.pi if back else 0)
        d = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
        P, N = self.S.on_many([c[0], c[1], z] + 4 * d, -d)
        N[:, 2] = 0
        self.out.append(bar(name, mat, P, section if not back else section, N, angle=34))

    # -- windows
    def pane(self, name, look, outline, band=.035, mat="pane", back=.007, gap=.009, deep=None, dots=(), rubber=True, inner=None, edge="frit", c=None):
        """A window as a piece in its frame: clear glass, on it the black printed border, both ``back`` metres behind the sheet; the rubber lies in the
        joint. ``dots`` = [(how far inside the border's edge, radius)]: the rows of the print. ``inner`` = the clear part's outline when the border is
        not the same all round."""
        o = np.asarray(outline, float)
        inner = grown(o, -band) if inner is None else np.asarray(inner, float)
        self.cut(name, self.by(look, inner, deep), mat, gap=0, lip=False, lift=-back)
        self.cut(name + " EDGE", self.by(look, o, deep), edge, gap=gap, r=.0012, depth=.005, lift=-back)
        self.holes.append(self.by(look, grown(inner, .012), deep)())
        two = look in ("pair", "side", "backs")
        if self.van.close and rubber:
            self.seam(name + " RUBBER", grown(o, .001), look, out=.0005 - back * .35, w=gap * .62, deep=.02)
        if self.van.close:
            for d, r in dots:
                ring = grown(inner, -d)
                n = max(8, int(np.linalg.norm(np.diff(np.concatenate([ring, ring[:1]]), axis=0), axis=1).sum() / .0125))
                P, N = self.line(resample(ring, n), look)
                u = np.cross(N, [0, 0, 1.0])
                u /= np.linalg.norm(u, axis=1, keepdims=True)
                w = np.cross(N, u)
                a = np.radians(np.arange(0, 360, 60))
                V = (P - N * (back - .0008))[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] - np.sin(a)[None, :, None] * w[:, None])
                f = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5]])
                T = (f[None] + 6 * np.arange(len(P))[:, None, None]).reshape(-1, 3)
                p = Part(name + " DOTS", "frit", V.reshape(-1, 3), T[:, ::-1], np.repeat(N, 6, 0))
                if np.einsum("ij,ij->i", np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]]), p.N[p.T[:, 0]]).sum() < 0:
                    p.T = p.T[:, ::-1]
                self.out += [p, p.mirrored()] if two else [p]

    # -- openings and what stands in them
    def front_x(self, y, z):
        """x of the front at (y, z): where a bar across an opening must lie."""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        a, b = np.full(y.size, self.B.front - 1.3), np.full(y.size, self.B.front + .1)
        for _ in range(24):
            m = (a + b) / 2
            out = self.B.field(np.stack([m, y.ravel(), z.ravel()], 1)) > 0
            a, b = np.where(out, a, m), np.where(out, m, b)
        return a.reshape(y.shape)

    def across(self, name, mat, outline, zs, section, back=.010, n=21, pair=False, short=0.0, rise=0.0):
        """Bars across an opening, each as long as it is there, ``back`` behind the front; ``rise`` = the ends this much higher than the middle."""
        n, zs = (n, zs) if self.near else (7, list(zs)[::2])
        o = np.asarray(outline, float)
        for z in zs:
            ys = span(o, z)
            if ys is None:
                continue
            y = np.linspace(ys[0] + short, ys[1] - short, n)
            zz = z + rise * (y / max(abs(ys[0]), abs(ys[1]))) ** 2
            k = np.polyfit(y / 1.0, self.front_x(y, zz), min(6, n - 1))                          # one even curve: a bar has no ripples
            x = np.polyval(k, y)
            p = bar(name, mat, np.stack([x - back, y, zz], 1), section, np.stack([np.ones(n), -np.polyval(np.polyder(k), y), 0 * y], 1))
            self.out += [p, p.mirrored()] if pair else [p]

    def upright(self, name, mat, outline, ys, section, back=.03, n=5, pair=False):
        """Bars up and down in an opening."""
        n, ys = (n, ys) if self.near else (2, list(ys)[::3])
        o = np.asarray(outline, float)[:, ::-1]
        for y in ys:
            zs = span(o, y)
            if zs is None:
                continue
            z = np.linspace(*zs, n)
            p = bar(name, mat, np.stack([self.front_x(np.full(n, y), z) - back, np.full(n, y), z], 1), section, [1.0, 0, 0])
            self.out += [p, p.mirrored()] if pair else [p]

    def cooler(self, outline, back=.11):
        o = np.asarray(outline, float)
        y1, z0, z1 = np.abs(o[:, 0]).max() - .05, o[:, 1].min() + .012, o[:, 1].max() - .012
        x = float(self.front_x(0, (z0 + z1) / 2)) - back
        y = np.linspace(.1, y1, 30)                                                       # no wider than the face is in front of it
        y1 = float(y[self.front_x(y, np.full(30, (z0 + z1) / 2)) > x + .022].max())
        self.out.append(rbox("COOLER", "dark", (.03, 2 * y1, z1 - z0), (x - .02, 0, (z0 + z1) / 2), .004, 0))
        if self.van.close:
            self.out += [rbox("COOLER TUBE", "castiron", (.012, 2 * y1 - .02, .006), (x, 0, z), 0, 0) for z in np.arange(z0 + .015, z1 - .01, .021)]

    # -- things on the sheet
    def handle(self, x, z, look="side", w=.250, high=.118, deep=.034, hinge=1, mat="black", lock=True):
        """A door handle; to be called before the door it is in. A bowl as wide as the grip is pressed into the sheet (the sheet's own colour, its edge folded
        in); in it the grip: its foot at the end ``hinge`` (1: towards +x, or +y at the rear), bent out and rounded for the hand, 35 mm and more free behind it; at
        the other end the fixed cap with the lock."""
        fine = self.van.close
        a, b, two = w / 2 + .004, high / 2, look in ("side", "pair", "backs")
        t = np.linspace(0, 2 * math.pi, 64 if fine else 26 if self.near else 20, endpoint=False)
        ring = np.stack([a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / 2.7), b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / 2.7)], 1)
        ring = resample(ring, len(t))
        k, out = len(ring), []
        S, press = self.S, self.S.height
        if self.near:
            c = self.by(look, ring + [x, z])
            self.cut("HANDLE BOWL", c, gap=0, keep=False, lip=False)
            self.holes.append(c(.012))
            rows = [(1.004, .0012), (1.0, .0), (.93, .0095), (.76, .0265), (.44, .0335)] if not fine else [(1.004, .0012), (1.0, .0), (.985, .0010), (.965, .0040), (.93, .0095), (.86, .0185), (.76, .0265), (.62, .0315), (.44, .0335), (.22, .034)]
            S.height = None
            pts = [np.array([x, z]) + ring * q for q, _d in rows] + [np.array([[x, z]])]
            got = [self.line(p, look) for p in pts]
            S.height = press
            edge = press(got[1][0]) if press else np.zeros(k)
            V = []
            for (q, d), (P, N) in zip(rows + [(0, .034)], got):
                h = np.interp(q, [.70, 1.0], [0, 1]) * edge[:len(P)] if len(P) == k else np.zeros(1)                      # a fold in the sheet runs out within the bowl
                V.append(P + N * (h - d * deep / .034)[:, None])
            i, j, T = np.arange(k), (np.arange(k) + 1) % k, []
            for r in range(len(rows) - 1):
                T += [np.stack([r * k + i, r * k + j, (r + 1) * k + j], 1), np.stack([r * k + i, (r + 1) * k + j, (r + 1) * k + i], 1)]
            T.append(np.stack([(len(rows) - 1) * k + i, (len(rows) - 1) * k + j, np.full(k, len(rows) * k)], 1))
            V, T = np.concatenate(V), np.concatenate(T)
            m = got[-1][1][0]
            if np.einsum("ij,j->i", np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), m).sum() < 0:
                T = T[:, ::-1]
            out.append(part("HANDLE BOWL", "body", V, T, 60))
        # the grip: from its foot to the gap before the cap
        S.height = None
        span = w - .052

        def lying(u0, u1, n, away, thick, tall):
            """A bar with round ends from u0 to u1 (metres from the middle, the hinge at +): ``away`` = its inner side above the sheet, ``thick``, ``tall`` along it."""
            u = (1 - np.cos(np.linspace(0, math.pi, n))) / 2
            at = u0 + (u1 - u0) * u
            P, N = self.line(np.stack([x + hinge * at, np.full(n, z)], 1), look)
            side = np.gradient(P, axis=0)
            side /= np.linalg.norm(side, axis=1, keepdims=True)
            up = np.cross(N, side)
            up *= np.sign(up[:, 2:3])
            m = 16 if fine else 8 if self.near else 6
            g = np.linspace(0, 2 * math.pi, m, endpoint=False) + (0 if self.near else math.pi / 6)
            sec = np.stack([np.sign(np.cos(g)) * np.abs(np.cos(g)) ** .72, np.sign(np.sin(g)) * np.abs(np.sin(g)) ** .8], 1)
            round_ = np.sqrt(np.clip(1 - (np.maximum(np.abs(at - (u0 + u1) / 2) - (abs(u1 - u0) / 2 - .013), 0) / .013) ** 2, .02, 1))
            V = [P[i] + N[i] * (away(at[i]) + thick(at[i]) / 2) + np.outer(sec[:, 0] * thick(at[i]) / 2 * (.35 + .65 * round_[i]), N[i]) + np.outer(sec[:, 1] * tall(at[i]) / 2 * round_[i], up[i]) for i in range(n)]
            i, j, T = np.arange(m), (np.arange(m) + 1) % m, []
            for r in range(n - 1):
                T += [np.stack([r * m + i, r * m + j, (r + 1) * m + j], 1), np.stack([r * m + i, (r + 1) * m + j, (r + 1) * m + i], 1)]
            for r, f in ((0, 1), (n - 1, -1)):
                e = np.stack([np.zeros(m - 2, int), np.arange(1, m - 1), np.arange(2, m)], 1) + r * m
                T.append(e[:, ::-1] if f > 0 else e)
            V, T = np.concatenate(V), np.concatenate(T)
            if np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() < 0:
                T = T[:, ::-1]
            return part("DOOR HANDLE", mat, V, T, 50)
        h0, h1 = span - w / 2 - .006, w / 2 - .002                                                           # (both counted towards the hinge)
        h0 = -w / 2 + .052
        bend = lambda q: .004 + .013 * smoothstep((h1 - q) / .075) + .003 * math.sin(math.pi * np.clip((q - h0) / (h1 - h0), 0, 1))                      # noqa: E731
        out.append(lying(h0, h1, 22 if fine else 10 if self.near else 6, bend, lambda q: .0165 - .004 * smoothstep((q - h1 + .05) / .05), lambda q: .034 - .005 * smoothstep((q - h1 + .07) / .07)))
        out.append(lying(-w / 2 + .002, h0 - .0015, 12 if fine else 6 if self.near else 4, lambda q: .001, lambda q: .031, lambda q: .034))
        if self.near:
            P, N = self.line([(x + hinge * (-w / 2 + .026), z), (x + hinge * (h1 - .022), z)], look)
            u = np.cross([0, 0, 1.0], N[0])
            u /= np.linalg.norm(u)
            M = np.stack([N[0], u, np.cross(N[0], u)], 1)
            out += [] if not lock else [revolve("DOOR LOCK", "alu", [(0, .0012), (.0072, .0012), (.0086, .0004), (.0086, -.004)], 20, "x").moved(M, P[0] + N[0] * .0322),
                    rbox("DOOR LOCK", "dark", (.0012, .0022, .0085), (0, 0, 0), 0, 0).moved(M, P[0] + N[0] * .0335)]
            u = np.cross([0, 0, 1.0], N[1])
            u /= np.linalg.norm(u)
            for q, (tall, wide) in enumerate(((.024, .026),)):                                                        # the hinge's foot down into the bowl
                out.append(rbox("DOOR HANDLE", mat, (.030, wide, tall), (0, 0, 0), .005, 1).moved(np.stack([N[1], u, np.cross(N[1], u)], 1), P[1] - N[1] * .008))
        S.height = press
        if two:
            out += [q.mirrored() for q in out]
        self.out += out
        return out

    def rest(self, name="BODY", mat="body"):
        self.S.rest(name, mat, r=.003, depth=.024)


def soft_box(name, mat, size, at=(0, 0, 0), near=True, taper=.12, r=.03):
    """A housing with soft edges, narrower at its front (+x)."""
    L = size[0]
    return rbox(name, mat, size, at, min(r, .45 * min(size)), 2 if near else 1, taper=lambda V: V * np.stack([np.ones(len(V)), *([1 - taper * (V[:, 0] / L + .5)] * 2)], 1))


# --------------------------------------------------------------------------------------------- the van
class Ended:
    """A skin that ends at x, for the far shape: made simple first, then cut (a cut one does not get simple)."""
    def __init__(self, skin, x):
        self.skin, self.x, self.normals, self.solid = skin, x, skin.normals, self

    def simplify(self, tol):
        return self.skin.whole.simplify(tol).trim_by_plane((1.0, 0.0, 0.0), self.x)


def ahead(p: Part, x0: float):
    """The part of ``p`` ahead of x0, or None."""
    d = p.V[:, 0] - x0
    inside = d[p.T] >= 0
    n = inside.sum(1)
    if not n.any():
        return None
    if (n == 3).all():
        return p
    V, N, T = [p.V], [p.N], [p.T[n == 3]]
    at = len(p.V)
    for t, ok in zip(p.T[(n == 1) | (n == 2)], inside[(n == 1) | (n == 2)]):
        k = int(np.argmax(ok)) if ok.sum() == 1 else int(np.argmin(ok))
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        q = [d[a] / (d[a] - d[j]) for j in (b, c)]
        V.append(np.array([p.V[a] + s * (p.V[j] - p.V[a]) for s, j in zip(q, (b, c))]))
        N.append(np.array([p.N[a] + s * (p.N[j] - p.N[a]) for s, j in zip(q, (b, c))]))
        T.append(np.array([[a, at, at + 1]] if ok.sum() == 1 else [[at, b, c], [at, c, at + 1]]))
        at += 2
    V, N, T = np.concatenate(V), np.concatenate(N), np.concatenate(T)
    used, T = np.unique(T, return_inverse=True)
    N = N[used] / np.maximum(np.linalg.norm(N[used], axis=1, keepdims=True), 1e-9)
    return replace(p, V=V[used], N=N, T=T.reshape(-1, 3), uv=None)


# what nobody sees from 5 metres, by the start or the end of its name
SMALL = ("COOLER TUBE", "INSTRUMENTS", "WIPER FOOT", "RAIL ROLLER", "LEAF CLIP", "HOSE", "BOLT", "HINGE PIN", "SENSOR BOX LENS", "COWL SLAT")
HIDDEN = ("INNER SHELL", "JOINT BACK", "WHEEL ARCH LINER", "UNDERSIDE", "SEAT", "DASHBOARD", "INSTRUMENTS", "BULKHEAD", "STEERING", "STRUT", "ENGINE", "FUEL TANK", "CONTROL ARM", "COOLER", "HANDBRAKE", "SPRING", "DAMPER", "KNUCKLE",
          "TIE ROD", "DRIVE SHAFT", "FLOOR", "LOAD FLOOR", "WHEEL BOX", "SUBFRAME", "TAIL LAMP BOWL", "TAIL LAMP REFLECTOR", "HEAD LAMP REFLECTOR")           # seen through glass, or from below
FINE = ("HEAD LAMP MASK", "MIRROR", "WINDSCREEN", "DOOR GLASS", "QUARTER GLASS", "REAR GLASS", "SIDE GLASS", "HANDLE BOWL", "SLIDE GUARD", "DOOR GUARD", "WING GUARD", "SIDE GUARD")
KEEP = ("NUMBER PLATE", "BADGE", "HUB CAP", "DOOR HANDLE")                                                                # flat letters and small round things: thinned they go to pieces
FAR = ("VENT SLAT", "HANDLE BOWL", "DOOR LOCK", "GRILLE FIN", "INTAKE SLAT", "BELT SEAL", "WINDOW GUIDE", "LAMP EDGE", "WIPER", "HINGE", "AERIAL",
       "REAR DOOR HINGE", "DOOR RAIL BAR", "PARK SENSOR", "ROOF DITCH", "COWL SLAT", "MIRROR GLASS", "REAR STEP TREAD")             # not seen from where Traffic is used


class Stairs:
    """One shape thinned step by step: each count is made once, from the next larger one. What shines keeps its points across a fold."""
    def __init__(self, p, shine, turn=-1.0, smear=0.0):
        self.turn, self.smear = turn, smear
        self.p, self.shine, self.got, self.twin, self.tree = p, shine, [], None, None

    def like(self, other) -> bool:
        """The same shape elsewhere, or on the other side: it takes the other's triangles."""
        a, b = self.p, other.p
        if a.name != b.name or a.V.shape != b.V.shape or a.T.shape != b.T.shape or a.lamp and not b.lamp:
            return False
        for flip in (1, -1):
            T, V = b.T[:, ::flip], b.V * [1, flip, 1]
            if np.array_equal(a.T, T) and np.abs(np.ptp(a.V - V, axis=0)).max() < 1e-7:
                self.twin = (other, flip, (a.V - V)[0])
                return True
        return False

    def to(self, much=0.0, want=8):
        """The shape as far as nothing is more than ``much`` off (``decimate``'s ``until``), or with about ``want`` triangles."""
        p = self.p
        if self.twin:
            o, flip, t = self.twin
            q = o.to(much, want).moved(np.diag([1, flip, 1]), t, node=p.node)
            return replace(p, V=q.V, T=q.T, N=q.N, uv=q.uv)
        if not self.got:
            key = np.round(p.V / 1e-6).astype(np.int64)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            inv = inv.reshape(-1)
            N = np.zeros((len(first), 3))
            np.add.at(N, inv, p.N)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            T = inv[p.T]
            T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
            self.got.append((0.0, p.V[first], T, N, p))
        for was, V, T, N, q in reversed(self.got):
            if was <= much:
                break
        if was == much and much or len(T) <= want:
            return q
        W, F = decimate(V, T, int(want), shine=(N, self.shine), until=much, turn=self.turn, smear=self.smear, rim_least=.04)
        if len(F) == len(T):                                                                      # nothing goes yet
            self.got[self.got.index(next(g for g in self.got if g[4] is q))] = (much, V, T, N, q)
            return q
        at = {tuple(x): i for i, x in enumerate(V.tolist())}
        N = N[[at[tuple(x)] for x in W.tolist()]]
        q = self.shown(W, F)
        self.got.append((much, W, F, N, q))
        return q

    def shown(self, V, T):
        """The thinned triangles as a piece, its shine from the full shape."""
        p = self.p
        q = p.remeshed(V, T)
        if self.tree is None:                                                                   # (thinning keeps points where they were: each has its own shine)
            key = np.round(p.V / 1e-6).astype(np.int64)
            self.tree = {}
            for k, n in zip(map(tuple, key.tolist()), p.N):
                self.tree.setdefault(k, []).append(n)
        for i, k in enumerate(map(tuple, np.round(q.V / 1e-6).astype(np.int64).tolist())):
            had = self.tree.get(k, ())
            if len(had):
                d = [float(n @ q.N[i]) for n in had]
                j = int(np.argmax(d))
                if d[j] > .3:
                    q.N[i] = had[j]
        return q


def fewer(parts, level="near", limit=0, fine=(), quick=(), begin=0.0, hold=None):
    """The same van with at most ``limit`` triangles (0 = ``MOST``): small things left out, then every piece thinned until all are the same little bit off,
    twice as much on what is no paint, four times inside or below (but the lining keeps clear of every recess). Outline, lamps and places stay.
    ``begin`` sets the first tolerance and ``hold`` overrides weights by part name.
    ``fine`` = names that stay as exact as paint (a bus's large panes).
    ``quick`` = (where it begins away from close, the least it grows each time): bigger strides, half the time, a few triangles fewer than it could have."""
    if level != "close":
        parts = [p for p in parts if p.lamp or not p.name.startswith(SMALL if level == "near" else SMALL + FAR) and not p.name.endswith((" RUBBER", " DOTS"))]
    limit = limit or MOST[level]
    if triangles(parts) <= limit:
        return parts
    ease = [0 if p.name in KEEP or len(p.T) <= 12 else .1 if p.name in ("JOINT BACK", "INNER SHELL") and level != "light" else 16 if p.name.startswith(HIDDEN) else .35 if (p.name in ("SIDE PANEL", "BODY") or p.name in fine) and level == "near" else 1.5 if p.name == "ROOF" and level == "near" else 1 if p.mat == "body" or p.name.startswith(FINE) else 4 for p in parts]
    ease = [(hold or {}).get(p.name, k) if k else k for p, k in zip(parts, ease)]
    steps, kinds = [Stairs(p, .12 if (p.mat == "body" or "GUARD" in p.name) and level == "near" else .050, .77 if p.mat == "body" and level != "light" else -1.0, .012 if p.mat == "body" and level == "near" else 0) for p in parts], {}
    for q in steps:
        group = kinds.setdefault((q.p.name, len(q.p.T), len(q.p.V)), [])
        if not any(q.like(o) for o in group):
            group.append(q)
    all_ = lambda e: [q.to(e * k) if k else q.p for q, k in zip(steps, ease)]                                   # noqa: E731
    e = begin or {"close": 2.6e-7, "near": 6.5e-6}.get(level, 1.5e-5)                                        # begins where it is known to be too many still
    least = 1.06 if level == "light" else 1.15
    if quick and level != "close":
        e, least = quick[0] * (1 if level == "near" else 4), quick[1]
    out, more = all_(e), e
    while triangles(out) > limit and e < 1:                                                         # (what is kept whole may be more than the limit by itself)
        more = e
        e *= min(2.0, max(least, (triangles(out) / limit) ** (1.1 if level == "light" else 2.5)))
        out = all_(e)
    for _ in range(6):                                                                              # the last step went too far: nearer to the limit again
        if triangles(out) >= .95 * limit or more >= e:
            break
        half = math.sqrt(more * e)
        if triangles(got := all_(half)) <= limit:
            e, out = half, got
        else:
            more = half
    return out


# seen from 70 m and more (tasks/0885): these go, the rest hangs together by its colour
AWAY = ("BADGE", "GRILLE FIN", "STOP LAMP HOUSING", "MIRROR ARM", "DOOR HANDLE", "HEAD LAMP COVER", "PLATE BOWL", "BUMPER SLOT", "GRILLE BLADE", "COOLER", "BUMPER LIP", "MIRROR INDICATOR", "MIRROR FOOT", "SIDE MARKER", "REFLECTOR", "PLATE LAMP", "POSITION LAMP",
        "NUMBER PLATE EDGE", "DOOR RAIL", "PILLAR FOOT", "COWL", "BUMPER VENT", "FOG LAMP", "DOOR LOCK")


PLAIN = [False]                                                                                     # the sheet without its folds, for further away


def far_off(make, v, gap=.006):
    """A van for further away from its own ``make``: Traffic's, drawn on the smooth sheet, as one skin, joints up to ``gap`` wide closed. -> ``kit.Model``"""
    PLAIN[0] = True
    try:
        with at_level("light"):
            m = make(v)
    finally:
        PLAIN[0] = False
    m.parts = distant(light_only(m.parts), gap=gap)
    return m


def distant(parts, limit=0, gap=.006):
    """Traffic's van (its wheels not among ``parts``) for further away: one skin over the joints (its outline counts more than its shine), one piece a colour, every lamp that shines a small patch;
    at most ``limit`` triangles (0 = ``MOST``)."""
    limit = limit or MOST["distant"]
    rows, lamps, out, shines = {}, [], [], []
    for p in parts:
        if p.name.startswith(AWAY):
            continue
        if p.lamp:
            lamps.append(p)
        elif p.name == "NUMBER PLATE":                                                            # its letters are a picture on it
            shines.append(p)
        elif p.name.startswith(("INNER SHELL", "CORE")):
            rows.setdefault(("INNER SHELL", p.mat, p.node), []).append(p)
        elif p.mat == "body":
            rows.setdefault(("BODY", "body", p.node), []).append(p)
        elif p.mat == "pane":
            rows.setdefault((p.name, "pane", p.node), []).append(p)
        elif p.name.startswith("MIRROR"):
            rows.setdefault(("MIRROR", "black", p.node), []).append(p)
        elif p.name.startswith(("UNDERSIDE", "SUBFRAME", "FUEL TANK", "ENGINE TRAY")):
            rows.setdefault(("UNDERSIDE", "dark", p.node), []).append(p)
        elif p.mat == "bumper_black":
            rows.setdefault(("BUMPER", "bumper_black", p.node), []).append(p)
        elif p.mat in ("black", "dark", "gloss", "frit", "rubber", "bezel"):
            rows.setdefault((p.name if p.name.endswith("EDGE") else "BLACK", "black", p.node), []).append(p)
        else:
            rows.setdefault((p.name, p.mat, p.node), []).append(p)
    for (name, mat, node), group in rows.items():
        if name == "MIRROR":                                                                      # two rounded boxes
            for side in (1, -1):
                Q = np.concatenate([p.V for p in group if side * p.V[:, 1].mean() > 0])
                a, b = np.percentile(Q, 6, 0), np.percentile(Q, 94, 0)                                # (it stands askew: its whole box would be too big)
                shines.append(plate_box("MIRROR", mat, a, b, node))
            continue
        p = join(group, name, mat, node)
        V, T = one_skin(p.V, p.T, gap) if name != "INNER SHELL" else (p.V, p.T)
        out.append(part(name, mat, V, T, 35, node))
    for p in lamps:
        q = Stairs(p, .01).to(1.0, 6 if p.name.startswith("TAIL") else 2)
        shines.append(replace(q, lamp=p.lamp, zone=p.zone))
    left, e = limit - triangles(shines), 1e-5
    steps = [(Stairs(p, .008), .5 if p.name == "BODY" else 400 if p.name == "INNER SHELL" else 8 if p.name == "UNDERSIDE" else 2 if p.name.endswith("EDGE") else 1) for p in out]
    while True:
        got = [q.to(e * k) if len(q.p.T) > 12 else q.p for q, k in steps]
        if triangles(got) <= left or e > 1:
            return got + shines
        e *= 1.25


def plate_box(name, mat, a, b, node):
    """A box from ``a`` to ``b`` with its four upright and lying edges cut (seen from the front and from the side a rounded block): 28 triangles."""
    c = np.minimum(b - a, .20) * .22
    o = [(a[1] + c[1], a[2]), (b[1] - c[1], a[2]), (b[1], a[2] + c[2]), (b[1], b[2] - c[2]), (b[1] - c[1], b[2]), (a[1] + c[1], b[2]), (a[1], b[2] - c[2]), (a[1], a[2] + c[2])]
    V = [(x, y, z) for x in (a[0], b[0]) for y, z in o]
    T = [(0, i + 1, i) for i in range(1, 7)] + [(8, 8 + i, 9 + i) for i in range(1, 7)]
    for i in range(8):
        j = (i + 1) % 8
        T += [(i, j, 8 + j), (i, 8 + j, 8 + i)]
    return part(name, mat, np.array(V, float), np.array(T), 50, node)


def distant_wheels(parts):
    """Traffic's wheels for further away: a tyre and a disc with 16 corners in the place of each."""
    out, pairs = [], {}
    for p, q in ((p, q) for p in parts for q in parts if p.name == "TYRE" and q.name == "RIM" and q.mat != "black" and p.node == q.node):
        if id(p) not in pairs or np.ptp(q.V[:, 2]) > np.ptp(pairs[id(p)][1].V[:, 2]):                                      # one disc to a tyre: a closed wheel's is made of two
            pairs[id(p)] = p, q
    for tyre, rim in pairs.values():
        a, b = tyre.V.min(0), tyre.V.max(0)
        mid, r, half, hole = (a + b) / 2, (b[2] - a[2]) / 2, (b[1] - a[1]) / 2, np.ptp(rim.V[:, 2]) / 2 * .82                              # (smaller: its holes and its dark cap are left out)
        side = 1.0 if mid[1] > 0 else -1.0
        with at_level("near"):
            q = [revolve("TYRE", tyre.mat, [(r, -half), (r, .9 * half), (hole, half)], 16, angle=50), revolve("RIM", rim.mat, [(hole, half), (0, .7 * half)], 16, angle=50)]
        out += [(w if side > 0 else w.mirrored()).moved(np.eye(3), mid, node=tyre.node) for w in q]
    return out


def one_skin(V, T, gap=.006):
    """The pieces of a sheet as one, the joints between them closed."""
    V, T = np.asarray(V, float), np.asarray(T, np.int64)
    key = np.unique(np.round(V / 1e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    V, T = V[key[1]], key[2].reshape(-1)[T]
    rim = np.unique(np.concatenate([np.array(r) for r in loops(T)] or [np.zeros(0, int)])).astype(int)
    to = np.arange(len(V))
    if len(rim):
        tree = KDTree(len(rim))
        for i, k in enumerate(rim):
            tree.insert(V[k], i)
        tree.balance()
        for i, k in enumerate(rim):
            for _co, j, _d in tree.find_range(V[k], gap):
                a, b = to[k], to[rim[j]]
                to[to == max(a, b)] = min(a, b)
    T = sewn(V, to[T], .0025)
    used, T = np.unique(T, return_inverse=True)
    return V[used], T.reshape(-1, 3)


def wheel(v):
    """A left wheel with its middle at 0; ``v`` = level, ``tyre_r``, ``tyre_w``, ``rim_r``, ``rim``, ``twin``. Steel: satin silver, a flat black cap on the hub."""
    r, w, rim, kind, near = v.tyre_r, v.tyre_w, v.rim_r, v.rim, v.near
    b, steel = w / 2, v.rim in ("steel", "slots")
    if not near:                                                       # in traffic: a round tyre, a disc in it, a dark cap on steel
        deep, mat = b - (.10 if v.twin else .035), "rim_satin" if steel else "rim"
        with at_level("near"):
            return [revolve("TYRE", "rubber", [(rim, -b), (r * .97, -b), (r, -.8 * b), (r, .8 * b), (r * .97, b), (rim, b), (rim, deep)], 24, angle=50),
                    revolve("RIM", mat, [(rim, deep), (.62 * rim, deep - .025), (.55 * rim, deep + .01), (.075, deep + .02)], 20, angle=50),
                    revolve("RIM", "black" if steel else mat, [(.075, deep + .02), (0, deep + .03)], 10, angle=50)]
    got = [wheels.tyre(r, w, rim + .012, 72 if v.close else 40, True, block=0.0)] + rim_of(kind, rim, w, True)
    if v.close:
        for q, y in ((.30, .9995), (.62, 1.0)):
            c = rim + q * (r - rim)
            got.append(revolve("TYRE LINE", "rubber", [(c - .0035, y * b - .003), (c - .001, y * b + .0022), (c + .001, y * b + .0022), (c + .0035, y * b - .003)], 60))
    if kind == "steel":                                                # a flat cap instead of the round one
        z = b * .80 - .034
        got = [p for p in got if p.name != "HUB CAP"] + [revolve("HUB CAP", "black", [(0, z), (.022, z - .0005), (.024, z - .003), (.050, z - .004), (.060, z - .008), (.064, z - .016), (.065, z - .045)], 32 if v.close else 18, angle=30)]
    for p in got:
        p.mat = "rim_satin" if p.mat == "rim" and steel else p.mat
    if v.twin:
        turn, inner = np.diag([-1., -1., 1.]), (0, -w - .03, 0)
        got += [wheels.tyre(r, w, rim + .012, 24, False).moved(turn, inner), got[1].moved(turn, inner)]
    if not v.close:                                                    # a round tyre without its grooves; of the steel only the disc with the holes is thinned
        h = r - rim - .012
        side = [(rim + .008, b * .74), (rim + .012 + .16 * h, b * .93), (rim + .012 + .45 * h, b), (r - .085 * h, b * .895), (r, b * .78)]
        got[0] = revolve("TYRE", "rubber", side + [(q, -y) for q, y in side[::-1]], 40, angle=50)
        got = [Stairs(p, .02).to(1.0, 640 if p.name == "RIM" else 60) if p.name == "RIM" and len(p.T) > 640 or p.name == "BRAKE DISC" else p for p in got]
    return got


class Van:
    """A van while it is made: its pieces, lamps and doors, and the things that are not sheet: mirrors, inside, below, wheels."""
    def __init__(self, v):
        self.near, self.close, self.level = v.near, v.close, "close" if v.close else "near" if v.near else "light"
        self.out, self.lamps, self.doors, self.with_, self.steer = [], [], {}, {}, ()
        self.begin, self.hold = 0.0, {}                                              # ``fewer``: its first try, what is thinned less or more than usual

    def pair(self, parts, lamps=()):
        a, b = both_sides(list(parts), list(lamps))
        self.out += a
        self.lamps += b

    # ------------------------------------------------------------------ the arches
    def arch(self, s: Sheet, outline, x, z, r, liner, trim=.046, stand=.006, trim_mat="black"):
        """A wheel opening: the sheet is gone inside ``outline`` (x, z), a black ring of ``trim`` along its edge, the liner behind it."""
        o = np.asarray(outline, float)
        c = Cut(cutter(o, SIDE, .52, 1.7), True)
        s.gone(c)
        s.holes.append(Cut(cutter(o, SIDE, .30, .53), True)())
        if trim:
            q = (cross(o).offset(trim, m3.JoinType.Round, 2.0, 32) - cross(o).offset(-.02, m3.JoinType.Miter, 2.0)) ^ cross(rect(x - 2 * r, s.B.low - .1, x + 2 * r, 3, 0))
            band = np.asarray(max(q.to_polygons(), key=len))
            s.cut("ARCH TRIM", Cut(cutter(band, SIDE, .55, 1.7), True), trim_mat, gap=.002, r=.006, depth=.05, lift=stand)
        n, out_ = 34 if self.near else 9 if PLAIN[0] else 17, .012 if self.near else .022
        a = np.radians(np.linspace(-14, 194, n))
        y0, y1 = liner
        ring = lambda rr, y: np.stack([x + rr * np.cos(a), np.broadcast_to(y, n), z + rr * np.sin(a)], 1)                                                   # noqa: E731
        A, B_ = ring(r + out_, y1 + .045 * np.clip(1.6 * np.sin(a), 0, 1)), ring(r + out_, y0)                      # above the wheel up to the sheet, below it the sheet runs in
        i = np.arange(n - 1)
        shell = np.concatenate([np.stack([i, i + 1, n + i], 1), np.stack([i + 1, n + i + 1, n + i], 1)])
        L = [part("WHEEL ARCH LINER", "black", np.concatenate([A, B_]), shell, 40)]
        c_ = np.array([[x, y0, z]])
        V = np.concatenate([c_, B_])
        L.append(part("WHEEL ARCH LINER", "dark", V, np.stack([np.zeros(n - 1, int), 1 + i, 2 + i], 1), 40))
        for p in L:                                                                                       # all of it looks at the wheel
            f = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
            m = p.V[p.T].mean(1)
            to = np.array([x, y1, z]) - m
            if np.einsum("ij,ij->i", f, to).sum() < 0:
                p.T, p.N = p.T[:, ::-1], -p.N
        self.pair(L)

    # ------------------------------------------------------------------ mirrors
    def mirror_shell(self, name, mat, x, y, z, lean=0.0, r=(.018, .05, .06, .03), outline=None):
        """Half a mirror housing: a domed front over a rectangle y0 … y1, z0 … z1, its back open at x[0]; ``x`` = (rear edge, nose); ``outline`` (y, z)
        instead of the rectangle."""
        o = rounded(outline or [(y[0], z[0]), (y[1], z[0]), (y[1], z[1]), (y[0], z[1])], r, 5 if self.near else 2)
        o = resample(o, 44 if self.close else 26 if self.near else 10)
        c = o.mean(0)
        rows, k = [], len(o)
        depth = x[1] - x[0]
        for q in np.linspace(0, 1, 9 if self.close else 6 if self.near else 3):                                                # from the rear edge round to the nose
            a = q * math.pi / 2
            s = 1 - (1 - math.cos(a)) * .92 if q else 1
            f = np.stack([np.full(k, x[0] + depth * math.sin(a) ** .8), c[0] + (o[:, 0] - c[0]) * s ** .55, c[1] + (o[:, 1] - c[1]) * s ** .55], 1)
            f[:, 0] -= lean * (f[:, 1] - y[0])
            rows.append(f)
        V = np.concatenate(rows + [rows[-1].mean(0)[None]])
        i, j = np.arange(k), (np.arange(k) + 1) % k
        T = []
        for q in range(len(rows) - 1):
            T += [np.stack([q * k + i, q * k + j, (q + 1) * k + j], 1), np.stack([q * k + i, (q + 1) * k + j, (q + 1) * k + i], 1)]
        T.append(np.stack([(len(rows) - 1) * k + i, (len(rows) - 1) * k + j, np.full(k, len(V) - 1)], 1))
        T = np.concatenate(T)
        N = vertex_normals(V, T)
        if (N[:, 0] * (V[:, 0] - V[:, 0].min())).sum() < 0:
            T, N = T[:, ::-1], -N
        return Part(name, mat, V, T, N), rows[0]

    def glass_in(self, rim, inset=.012, deep=.010, mat="mirror"):
        """A mirror's glass, set into the housing's rear edge with a rim."""
        o = rim[:, 1:]
        lean = np.polyfit(o[:, 0], rim[:, 0], 1)
        at = lambda q, d: np.stack([np.polyval(lean, q[:, 0]) + d, q[:, 0], q[:, 1]], 1)                    # noqa: E731
        g = grown(o, -inset)
        g = g[::max(1, len(g) // 40)]
        t = np.asarray(m3.triangulate([g]), int)
        V = at(g, deep)
        f = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
        if f[:, 0].sum() > 0:
            t = t[:, ::-1]
        n = np.array([-1.0, lean[0], 0]) / math.hypot(1, lean[0])
        out = [Part("MIRROR GLASS", mat, V, t, np.tile(n, (len(V), 1)))]
        a, b = resample(o, 48 if self.near else 12), resample(grown(o, -inset + .001), 48 if self.near else 12)
        b = np.roll(b, -np.linalg.norm(b - a[0], axis=1).argmin(), 0)
        k = len(a)
        i, j = np.arange(k), (np.arange(k) + 1) % k
        W = np.concatenate([at(a, 0), at(b, deep + .002)])
        T = np.concatenate([np.stack([i, k + i, j], 1), np.stack([j, k + i, k + j], 1)])
        f = np.cross(W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]])
        out.append(part("MIRROR", "black", W, T if f[:, 0].sum() < 0 else T[:, ::-1], 40))
        return out

    # ------------------------------------------------------------------ inside
    def kept(self, S, p, off=.055):
        """A part's points kept behind the skin."""
        d = S.form.field(p.V) + off
        on = d > 0
        if on.any():
            p.V[on] -= d[on][:, None] * S.form.normals(p.V[on])
        return p

    def lining(self, s: Sheet, split, floor, doors=()):
        """What lies behind the sheet: black right behind the joints, the lining further in, light above ``split``."""
        S, near = s.S, self.near
        C = S.coarse(.008 if near else .06)
        M = C.solid
        for w in s.holes:
            M = M - w
        V, T = C.surface(M)
        N = S.normals(V)
        if near:
            self.out.append(Part("JOINT BACK", "dark", V - N * .026, T, N))
        if not near:                                                                             # a dark sheet along the middle: nobody looks through lamps and vents from side to side
            q = S.solid.rotate([-90, 0, 0]).slice(0).offset(-.004, m3.JoinType.Round, 2.0, 8).simplify(.004) ^ cross([(-20, -5), (20, -5), (20, 1.3), (-20, 1.3)])
            if not q.is_empty():
                b = prism(cross(max(q.to_polygons(), key=len)), SIDE, -.004, .004).to_mesh()
                self.out.append(part("CORE", "dark", np.asarray(b.vert_properties)[:, :3], np.asarray(b.tri_verts), 20))
        M = M - m3.Manifold.cube([40, 10, 10], True).translate([0, 0, floor - 5.0])
        big = m3.Manifold.cube([40, 10, 20], True).translate([0, 0, split + 10])
        for q, mat in ((M - big, "van_trim"), (M ^ big, "headliner")):
            V, T = C.surface(q)
            if len(T):
                N = S.normals(V)
                self.out.append(Part("INNER SHELL", mat if near else "dark", V - N * (.042 if near else .07), T[:, ::-1], -N))

    def room(self, s: Sheet, floor, sill, dash, seats, wheel, wall, single=True, behind="solid", low=0.0):
        """The driver's place: floor, dashboard in two levels, seats, wheel, the wall behind. ``dash`` = x of its edge towards the seats, ``seats`` =
        (x, y of the driver), ``wheel`` = (x, z, lean), ``wall`` = x of the bulkhead, ``behind`` = ``solid``, ``window`` or ``none`` of it; ``low`` = metres the seats stand lower than a large van's (a car's have no box under them)."""
        out, S, B, near = self.out, s.S, s.B, self.near
        sx, sy = seats
        wx, wz, lean = wheel
        c, d = math.cos(lean), math.sin(lean)
        self.steer = ((wx, sy, wz), (-math.cos(lean), 0, math.sin(lean)))
        if not near:
            return
        h = float(B.side(np.array([wall]), np.array([1.2]))[0]) - .06
        # Leave the front wheel houses open, including the swept corners at full lock.
        side = [(wall, h - .05), (-.46, h - .05), (-.34, .54), (dash + .50, .54)]
        out.append(plate("FLOOR", "interior", side + [(x, -y) for x, y in reversed(side)], TOP, floor - .02, floor + .02, .005))
        ys = np.linspace(-(h - .03), h - .03, 21)
        path = np.stack([dash - .10 * (ys / h) ** 2, ys, np.full(21, sill)], 1)
        q = .60 if low else 1.0                                                                  # (in a low van the wheels stand beside its lower half)
        sec = [(-.62, .02), (-.30, -.030), (-.05, -.045), (.05, -.035), (.075, .01), (.06, .10), (.02, .13), (.02, .33 * q), (-.06, .46 * q), (-.60, .46 * q)]
        out.append(self.kept(S, bar("DASHBOARD", "van_trim", path, sec, [-1.0, 0, 0], angle=34), .05))
        out += [soft_box("INSTRUMENTS", "dark", (.20, .42, .10), (dash + .03, sy, sill + .055), r=.045), rbox("INSTRUMENTS", "gloss", (.012, .30, .075), (dash - .072, sy, sill + .05), .008, 1),
                rbox("INSTRUMENTS", "gloss", (.018, .26, .15), (dash - .075, 0, sill - .045), .008, 1), rbox("DASHBOARD LINE", "alu", (.006, .52, .010), (dash - .080, -.58, sill - .07), .002, 1)]
        for y in np.linspace(-(h - .10), h - .10, 5)[[0, 1, 3, 4]]:
            out.append(rbox("INSTRUMENTS", "dark", (.03, .13, .065), (dash - .070, y, sill - .03), .012, 1))
        out += [p.moved(t=(sx, sy, floor + .06 - low)) for p in seat(w=.52, near=near)]
        for y in ((-sy - .12, -sy + .34 - .02) if not single else (-sy,)):
            out += [p.moved(t=(sx, y, floor + .06 - low)) for p in seat(w=.52 if single else .43, near=near)]
        out += [p.moved([[c, 0, d], [0, 1, 0], [-d, 0, c]], (wx, sy, wz)) for p in steering(.20)]
        out.append(tube("STEERING COLUMN", "dark", [(wx + .02, sy, wz - .02), (dash + .04, sy, sill - .16)], .04, 8))
        zs = np.linspace(floor, B.top - .10, 16)
        yy = np.array([float(B.side(np.array([wall]), np.array([z]))[0]) for z in zs]) - .050
        o = np.concatenate([np.stack([yy, zs], 1), np.stack([-yy[::-1], zs[::-1]], 1)])
        if behind != "none":
            hole = rect(-.55, 1.42, .55, 1.86, .05, 4)
            M = cross(o) - cross(hole) if behind == "window" else cross(o)
            out.append(solid("BULKHEAD", "van_trim", prism(M, FRONT, wall - .012, wall + .012), 30))
            if behind == "window":
                out.append(plate("BULKHEAD GLASS", "pane", hole, FRONT, wall - .003, wall + .003, 0))
            top = min(.75, (B.top - floor) / 2) if behind == "solid" else .42
            out += [rbox("BULKHEAD RIB", "van_trim", (.012, .05, 2 * top - .25), (wall + .016, y, floor + top), .005, 1) for y in (-.6, -.2, .2, .6)]
        for p in [p for p in out if p.name == "SEAT"]:                                          # the middle of cushion and back in a darker cloth, a little proud of the sides
            p.mat = "cloth"
            m, w = p.V.mean(0), np.ptp(p.V[:, 1])
            if w > .3:
                on = p.V[p.T].mean(1)
                on = (np.abs(on[:, 1] - m[1]) < .30 * w) & ((p.N[p.T].mean(1) @ [.6, 0, .8]) > .55)
                if on.any():
                    q = piece(p, p.T[on], p.node)
                    q.V, q.mat = q.V + q.N * .004, "seat"
                    out.append(q)

    # ------------------------------------------------------------------ below
    def under(self, s: Sheet, wb, z, track, arch, width, floor=.42, tail=None, tank=True):
        """What hangs below: floor, subframe, struts and arms in front, the spring's hangers and dampers behind, tank, engine tray. (Axles, springs, exhaust and
        battery are the frame's: ``van_base/below.py``.)"""
        out, near, B = self.out, self.near, s.B
        tail = tail if tail is not None else B.rear
        out += [rbox("UNDERSIDE", "dark", (B.front - B.rear - .35, 2 * width - .62, .02), ((B.front + B.rear) / 2, 0, floor), .004, 0),
                rbox("UNDERSIDE", "dark", (wb - 2 * arch - .04, 2 * width - .10, .02), (-wb / 2, 0, floor - .06), .004, 0)]
        back = -wb - arch - .02
        if back - B.rear > .15:
            out.append(rbox("UNDERSIDE", "dark", (back - B.rear - .10, 2 * min(width - .08, s.S.form.side(np.array([B.rear + .10]), np.array([floor]))[0] - s.S.form.stern * .7 - .13), .02), ((back + B.rear) / 2 + .02, 0, floor - .06), .004, 0))
        out += [rbox("SUBFRAME", "chassis", (.46, 1.02, .07), (.05, 0, z - .115), .02, 1)]
        if not near:                                                                              # what shows below the sill from the side
            out.append(rbox("ENGINE TRAY", "dark", (.50, 1.10, .04), (.52, 0, .235), .01, 0))
            if tank:
                out.append(rbox("FUEL TANK", "dark", (.77, .52, .20), (-1.145, .34, floor - .13), .02, 0))
            return
        L = [bar("CONTROL ARM", "castiron", [(-.10, .46, z - .11), (.0, .60, z - .115), (.02, track - .10, z - .11)], [(-.012, -.035), (.012, -.035), (.012, .035), (-.012, .035)], [0, 0, 1.0]),
             tube("STRUT", "chassis", [(-.02, track - .165, z + .04), (-.07, track - .245, z + .42)], .030, 12), tube("STRUT ROD", "steel", [(-.07, track - .245, z + .30), (-.085, track - .27, z + .50)], .013, 8),
             tube("DRIVE SHAFT", "chassis", [(.0, .28, z - .01), (.0, track - .10, z)], .017, 8), rbox("KNUCKLE", "castiron", (.09, .06, .19), (0, track - .135, z), .02, 1),
             tube("TIE ROD", "steel", [(-.15, .40, z - .06), (-.13, track - .13, z - .05)], .010, 7)]
        a = np.linspace(0, 11 * math.pi, 90)
        L.append(tube("STRUT SPRING", "black", np.stack([-.045 - .05 * a / a[-1] + .062 * np.cos(a), track - .21 - .05 * a / a[-1] + .062 * np.sin(a), z + .20 + .24 * a / a[-1]], 1), .0065, 6))
        y = track - .26
        L += [rbox("SPRING HANGER", "chassis", (.09, .07, .13), (-wb + .60, .52, z + .14), .012, 1),
              rbox("SPRING HANGER", "chassis", (.05, .07, .14), (-wb - .60, .52, z + .14), .012, 1), tube("DAMPER", "chassis", [(-wb - .09, y - .10, z - .03), (-wb - .22, y - .17, z + .28)], .026, 10),
              rbox("BUMP STOP", "rubber", (.06, .06, .09), (-wb, y, z + .12), .02, 1), rbox("SILL RAIL", "chassis", (wb - 2 * arch - .10, .07, .09), (-wb / 2, width - .22, floor - .10), .012, 1)]
        self.pair(L)
        e = floor - .13
        if tank:
            out.append(soft_box("FUEL TANK", "black", (.78, .52, .20), (-1.15, .34, floor - .13), taper=.05, r=.05))
        # Cable equaliser clamped to the rear axle, with the inlet facing forward.
        out.append(rbox("BRAKE EQUALISER", "steel", (.07, .13, .065), (-wb + .045, .30, z + .025), .005, 1))
        out += [rbox("ENGINE TRAY", "black", (.50, 1.10, .04), (.52, 0, .235), .015, 1),
                rbox("ENGINE", "castiron", (.46, .58, .42), (.36, .02, .60), .05, 1), tube("HANDBRAKE HOSE", "black", [(-.8, .05, floor - .03), (-wb + .4, .08, floor - .04), (-wb + .08, .30, z + .03)], .008, 6, spline=4)]
        for x in np.arange(-.75, -wb + .55, -.62):
            out.append(rbox("CROSS MEMBER", "chassis", (.07, 2 * width - .50, .05), (x, 0, floor - .045), .010, 1))

    # ------------------------------------------------------------------ the end
    def done(self, s: Sheet, ride=0.0, split=False, end=None, logo=()) -> Model:
        """``ride`` = how much higher the empty van stands on its springs than the drawing shows it. ``end`` = x of a chassis cab's back wall."""
        out = self.out
        if split and self.with_:
            out = split_doors(out, self.with_)
        if end is not None:
            out = [q for q in (ahead(p, end) for p in out) if q is not None]
            self.lamps = [q for q in self.lamps if q.at[0] > end]
        if ride:
            out = [p.moved(t=(0, 0, ride)) for p in out]
            self.lamps = [replace(q, at=(q.at[0], q.at[1], q.at[2] + ride)) for q in self.lamps]
            self.steer = ((*self.steer[0][:2], self.steer[0][2] + ride), self.steer[1]) if self.steer else ()
        skin = s.S if end is None else Ended(s.S, end)
        skin.warp = (lambda P: np.asarray(P, float) + [0, 0, ride]) if ride else None
        return Model(fewer(out, self.level, begin=self.begin, hold=self.hold), skin=skin, lamps=self.lamps, doors=self.doors, steer=self.steer, logo=list(logo), warp=skin.warp)
