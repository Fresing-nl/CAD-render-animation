"""What the vans are made with (task 0887b; no Blender).

``Form`` = a van's outside as measured curves: the outline of its middle seen from the side (nose, bonnet, screen, roof, rear doors), how far
the front has gone back towards the corners, the half width up its height, the corners' radius along the outline. One function says how far
a point lies outside (``Form.field``), so an outline read from a drawing IS the outline of the shape, a reflection has no kink, and a
longer or higher van is other rows of numbers, never a stretched one. ``Sheet`` = that form as a skin with the words that cut and dress it;
``Van`` = the van while it is made. ``van(id, size, level)`` -> ``VanModel``.

Metres; x forward from the front axle, y left, z up from the road. Outlines on the front and the rear are (y, z), on the side (x, z), from
above (x, y). How to go from drawings to a van: ``tasks/0887/VAN-WAY.md``.
"""
from __future__ import annotations

import importlib
import math
import pkgutil
from dataclasses import dataclass, field

import numpy as np
from mathutils.bvhtree import BVHTree

from . import vans_new as _vans, wheels
from .kit import (FRONT, LEVEL, SIDE, TOP, Axle, Door, Part, Skin, at_level, bar, both, circle, cross, decimate, join, loops, m3, part, plate, prism, rbox, rect, rect_sd,
                  revolve, rounded, smoothstep, solid, thinned, triangles, tris, tube, vertex_normals, weld)
from .parts import (Lamp, both_sides, bowl, dress, fr_badge, lamp_box, lamp_over, linings, number_plate, opened, piece, resample, round_lamp, seat, split_doors, steering, tagged)
from .kit import cutter as _cutter
from .van_body import rim_of

CLOSE, NEAR, LIGHT = 200000, 60000, 6000                       # the most triangles of a van at each level (task 0887b, point 6)


# --------------------------------------------------------------------------------------------- curves and outlines
def cutter(outline, frame, w0, w1):
    """The kit's cutter; for Traffic its outline has only the points that count (within 9 mm): the pieces' borders stay light without being thinned."""
    if LEVEL[0] == "light":
        got = m3.CrossSection([np.asarray(outline, float)]).simplify(.009).to_polygons()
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
    [(x, metres less on each side)]; ``crown`` = (z from which it counts, metres the roof falls at 1 m from the middle); ``stern`` = metres the rear goes in at 1 m."""
    def __init__(self, outline, back, half, narrow=((0, 0),), crown=(2.2, .06), soft=.03, stern=.03):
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
        self.front, self.rear, self.stern = float(C[:, 0].max()), float(C[:, 0].min()), stern
        self.wide = max(b for _a, b in half)
        self.top, self.low = float(C[:, 1].max()), float(C[:, 1].min())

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
        return self.half(z) - self.narrow(x)

    def field(self, P):
        """< 0 inside, > 0 outside, about metres near the surface."""
        x, y, z = np.asarray(P, float).T
        z0, fall = self.crown
        ahead, aft = smoothstep((x + 2.3) / 1.3), smoothstep((self.rear + 1.6 - x) / 1.2)
        p, r = self.middle(x + self.gone(y, z) * ahead - self.stern * y * y * aft, z + fall * y * y * smoothstep((z - z0) / .20))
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
class Shape(Skin):
    """The kit's ``Skin`` on a :class:`Form`: every point of a piece lies on the form itself and takes its normal from it."""
    def __init__(self, form: Form, h=.035, tol=.0004, height=None, scores=(), keep=1.0, lips=True):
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
        return (self.form.onto(V, 2) if len(V) else V), T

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
        for q in (0, .28, .72, 1):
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
        for q in (-.10, 0, .10, .5, 1.1, 1.9):                                                              # close rows at the fold itself: it shines as a sharp edge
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
        lines = [(o, -q) for q in (-.090, -.045, -.018, -.004, 0, .004, .014, .032, .060, wide)]
        for a in arches:
            lines += [(a, lip[0] + q) for q in (-.004, 0, .004)] + [(a, .10), (a, .15)]
        lines += [(rect(o[:, 0].min() - 9, z, 9, 5, 0, 1), 0) for z in (top, top - .25 * (top - low), (top + low) / 2)]
        lines += [(rect(x - 9, -1, x, top, 0, 1), 0) for e, s in zip(ends, (.14, -.32)) for x in (e, e + s / 2, e + s) if abs(e) < 8]
        for w, off in lines:
            c = cutter(np.asarray(w, float), SIDE, y, 1.6)(off)
            self.scores += [c, c.mirror([0, 1, 0])]
        return self

    def ribs(self, ys, x0, x1, w, out, z, soft=.02, r=.03):
        """Ribs along the roof between x0 and x1."""
        def f(P):
            h = np.zeros(len(P))
            on = P[:, 2] > z
            for y in ys:
                h[on] = np.maximum(h[on], smoothstep(-rect_sd(P[on, 0], P[on, 1], x0, y - w / 2, x1, y + w / 2, min(r, w * .48)) / soft))
            return h * out
        self.of.append(f)
        self.scores += [cutter(rect(x0, y - w / 2, x1, y + w / 2, min(r, w * .48), 3), TOP, z, 4)(-q) for y in ys for q in (0, soft)]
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
    def __init__(self, van, form: Form, pressed=None):
        near, close = van.near, van.close
        self.S = Shape(form, .029 if close else .036 if near else .10, .00030 if close else .0014 if near else .014, height=pressed if near and pressed and pressed.of else None, scores=pressed.scores if near and pressed else (),
                       lips=near)
        self.S.parts = van.out
        self.van, self.B, self.out, self.near = van, form, van.out, near
        self.holes = []                                                              # where one looks through the lining behind the sheet

    # -- outlines through the skin
    def by(self, look, outline, deep=None):
        o, B = np.asarray(outline, float), self.B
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
        self.holes.append(c(.008))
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
        if self.near and rubber:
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
        self.out.append(rbox("COOLER", "dark", (.03, 2 * y1, z1 - z0), (x - .02, 0, (z0 + z1) / 2), .004, 0))
        if self.van.close:
            self.out += [rbox("COOLER TUBE", "castiron", (.012, 2 * y1 - .02, .006), (x, 0, z), 0, 0) for z in np.arange(z0 + .015, z1 - .01, .021)]

    # -- things on the sheet
    def handle(self, x, z, look="side", w=.250, high=.118, deep=.034, hinge=1, mat="black"):
        """A door handle; to be called before the door it is in. A bowl as wide as the grip is pressed into the sheet (the sheet's own colour, its edge folded
        in); in it the grip: its foot at the end ``hinge`` (1: towards +x, or +y at the rear), bent out and rounded for the hand, 35 mm and more free behind it; at
        the other end the fixed cap with the lock."""
        a, b, two = w / 2 + .004, high / 2, look in ("side", "pair", "backs")
        t = np.linspace(0, 2 * math.pi, 64 if self.near else 20, endpoint=False)
        ring = np.stack([a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / 2.7), b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / 2.7)], 1)
        ring = resample(ring, len(t))
        k, out = len(ring), []
        S, press = self.S, self.S.height
        if self.near:
            c = self.by(look, ring + [x, z])
            self.cut("HANDLE BOWL", c, gap=0, keep=False, lip=False)
            self.holes.append(c(.012))
            rows = [(1.004, .0012), (1.0, .0), (.985, .0010), (.965, .0040), (.93, .0095), (.86, .0185), (.76, .0265), (.62, .0315), (.44, .0335), (.22, .034)]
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
            m = 16 if self.near else 6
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
        out.append(lying(h0, h1, 22 if self.near else 6, bend, lambda q: .0165 - .004 * smoothstep((q - h1 + .05) / .05), lambda q: .034 - .005 * smoothstep((q - h1 + .07) / .07)))
        out.append(lying(-w / 2 + .002, h0 - .0015, 12 if self.near else 4, lambda q: .001, lambda q: .031, lambda q: .034))
        if self.near:
            P, N = self.line([(x + hinge * (-w / 2 + .026), z), (x + hinge * (h1 - .022), z)], look)
            u = np.cross([0, 0, 1.0], N[0])
            u /= np.linalg.norm(u)
            M = np.stack([N[0], u, np.cross(N[0], u)], 1)
            out += [revolve("DOOR LOCK", "alu", [(0, .0012), (.0072, .0012), (.0086, .0004), (.0086, -.004)], 20, "x").moved(M, P[0] + N[0] * .0322),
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
@dataclass
class VanModel:
    """A finished van. ``size`` = (x of its rear, x of its nose, width without mirrors, height); ``rows`` = the numbers it was made from."""
    parts: list
    lamps: list
    axles: list
    doors: dict
    steer: tuple
    skin: object
    size: tuple
    rows: object = None
    logo: list = field(default_factory=list)
    boxes: list = field(default_factory=list)
    warp: object = None


@dataclass(frozen=True)
class VanSize:
    id: str
    title: str
    says: str = ""


@dataclass(frozen=True)
class VanType:
    """A type of van: ``make(size, level, **choices)`` -> ``VanModel``. A file of ``vans_new/`` with a line ``VAN = VanType(…)`` is found by itself."""
    id: str
    title: str
    sizes: tuple
    make: object
    colour: str = "RAL 9010"


def vans() -> dict:
    """{id: VanType} of every file in ``vans_new/`` that has one."""
    out = {}
    for m in sorted(pkgutil.iter_modules(_vans.__path__), key=lambda m: m.name):
        v = getattr(importlib.import_module(f"{_vans.__name__}.{m.name}"), "VAN", None)
        if v is not None:
            out[v.id] = v
    return out


def van(kind: str, size: str = "", level: str = "near", **choices) -> VanModel:
    """One van at one level: ``close`` (1 – 5 m), ``near`` (5 – 25 m, the same drawing thinned), ``light`` (25 – 120 m)."""
    if level not in ("close", "near", "light"):
        raise ValueError(f"no level '{level}': close, near or light")
    v = vans()[kind]
    size = size or v.sizes[0].id
    if size not in [s.id for s in v.sizes]:
        raise ValueError(f"{v.title} has no size '{size}': one of {', '.join(s.id for s in v.sizes)}")
    with at_level("light" if level == "light" else "near"):                          # the kit's simple shapes know these two
        m = v.make(size, level, **choices)
    m.parts = fewer(m.parts, {"close": CLOSE, "near": NEAR, "light": LIGHT}[level], level)
    return m


# what nobody sees from 5 metres, by the start or the end of its name
SMALL = ("COOLER TUBE", "INSTRUMENTS", "WIPER FOOT", "RAIL ROLLER", "LEAF CLIP", "HOSE", "BOLT", "HINGE PIN", "SENSOR BOX LENS", "COWL SLAT")
SHEET = ("BODY", "PANEL", "BUMPER", "ROOF", "DOOR", "WINDSCREEN", "GLASS", "PILLAR", "COWL", "BONNET", "WING", "FLAP", "GUARD", "ARCH", "MIRROR")   # paint and glass: thinned last


SHARE = {"close": .9, "near": .6, "light": .6}                                                            # what of the paint stays before the limit is asked, against a third of it for the rest
KEEP = ("NUMBER PLATE", "BADGE", "HUB CAP")                                                                # flat letters and small round things: thinned they go to pieces
FAR = ("VENT SLAT", "HANDLE BOWL", "DOOR LOCK", "GRILLE FIN", "TAIL LAMP BOWL", "INTAKE SLAT", "BELT SEAL", "WINDOW GUIDE", "BADGE", "WHEEL ARCH LINER", "LAMP EDGE", "MIRROR ARM", "WIPER", "HINGE", "AERIAL",
       "REAR DOOR HINGE", "DOOR RAIL BAR", "PLATE LAMP", "PARK SENSOR", "ROOF DITCH", "STOP LAMP HOUSING", "PLATE PANEL", "HEAD LAMP MASK", "COWL SLAT", "MIRROR GLASS", "REAR STEP TREAD")             # not seen from where Traffic is used


class Stairs:
    """One shape thinned step by step: each count is made once, from the next larger one. What shines keeps its points across a fold."""
    def __init__(self, p, shine):
        self.p, self.shine, self.got, self.twin = p, shine, [], None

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

    def to(self, want):
        """The shape with about ``want`` triangles."""
        p = self.p
        if want >= .97 * len(p.T):
            return p
        if self.twin:
            o, flip, t = self.twin
            q = o.to(want).moved(np.diag([1, flip, 1]), t, node=p.node)
            q.mat, q.lamp, q.zone = p.mat, p.lamp, p.zone
            return q
        if not self.got:
            key = np.round(p.V / 1e-6).astype(np.int64)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            inv = inv.reshape(-1)
            N = np.zeros((len(first), 3))
            np.add.at(N, inv, p.N)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            T = inv[p.T]
            T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
            self.got.append((len(T), p.V[first], T, N))
        have = [g for g in self.got if g[0] >= want]
        n, V, T, N = min(have or self.got[:1], key=lambda g: g[0])
        if n > 1.02 * want:
            W, F = decimate(V, T, int(want), shine=(N, self.shine))
            at = {tuple(q): i for i, q in enumerate(V.tolist())}
            N = N[[at[tuple(q)] for q in W.tolist()]]
            V, T = W, F
            self.got.append((len(T), V, T, N))
        q = part(p.name, p.mat, V, T, 35, p.node)
        q.lamp, q.zone = p.lamp, p.zone
        if p.T.size:                                                                      # its shine from the full shape
            near = BVHTree.FromPolygons(p.V.tolist(), p.T.tolist()).find_nearest
            # a hair towards the middle of its own triangle: at a rolled edge the right one of two faces
            mid, cnt = np.zeros_like(q.V), np.zeros(len(q.V))
            for c in range(3):
                np.add.at(mid, q.T[:, c], q.V[q.T].mean(1))
                np.add.at(cnt, q.T[:, c], 1)
            aim = q.V + .02 * (mid / np.maximum(cnt, 1)[:, None] - q.V)
            t = p.T[[near(v)[2] for v in aim.tolist()]]
            w = 1 / (np.linalg.norm(p.V[t] - q.V[:, None], axis=2) + 1e-6) * (np.einsum("ijk,ik->ij", p.N[t], q.N) > .5)
            m = (p.N[t] * w[:, :, None]).sum(1)
            k = np.linalg.norm(m, axis=1)
            q.N[k > .1] = (m / np.maximum(k, 1e-9)[:, None])[k > .1]
        return q


def fewer(parts, limit, level="near"):
    """The same van with at most ``limit`` triangles: small things left out, the rest thinned, paint and glass least. Outline, lamps and places stay."""
    if level != "close":
        parts = [p for p in parts if p.lamp or not p.name.startswith(SMALL if level == "near" else SMALL + FAR) and not p.name.endswith((" RUBBER", " DOTS"))]
    if triangles(parts) <= limit:
        return parts
    paint = lambda p: any(w in p.name for w in SHEET) and p.mat in ("body", "bumper_black", "black", "clear", "gloss")                                      # noqa: E731
    share = [1.0 if len(p.T) <= {"close": 420, "near": 120}.get(level, 24) or p.name in KEEP or p.node.startswith("wheel") and level != "light" or level == "light" and p.name in ("GRILLE BLADE", "MIRROR INDICATOR") else SHARE[level] if paint(p) else 1.0 / 3 * SHARE[level]
             for p in parts]
    steps = [Stairs(p, .030 if paint(p) else .010) for p in parts]
    kinds = {}
    for q in steps:
        group = kinds.setdefault((q.p.name, len(q.p.T), len(q.p.V)), [])
        if not any(q.like(o) for o in group):
            group.append(q)
    free = [k < 1 for k in share]
    fixed = sum(len(p.T) for p, q in zip(parts, free) if not q)
    f = 1.0
    for _ in range(6):
        n = sum(min(1.0, f * k) * len(p.T) for p, k, q in zip(parts, share, free) if q)
        f *= (.985 * limit - fixed) / max(n, 1)
    for _ in range(4):
        out = [s.to(max(10, f * k * len(p.T))) if q else p for p, s, k, q in zip(parts, steps, share, free)]
        n = triangles(out)
        if n <= limit:
            break
        f *= .97 * (limit - fixed) / max(n - fixed, 1)
    return out


def wheels_on(van, r, tyre, track, x, kind="steel", mat="rim_satin"):
    """Four wheels: ``r`` outside radius, ``tyre`` = (width, the rim's radius), at x = 0 and ``x``. Rounder than round 1's: the tyre has 88 sides."""
    w, rim = tyre
    near = van.near
    b = w / 2
    if near:
        got = [wheels.tyre(r, w, rim + .012, 88 if van.close else 44, near, block=0.0)] + rim_of(kind, rim, w, near)
        if not van.close:
            got = [thinned(p, .62 if p.name == "TYRE" else .42) for p in got]
    else:
        got = [revolve("TYRE", "rubber", [(rim, b * .8), (r - .05, b), (r - .012, b * .88), (r - .012, -b * .88), (r - .05, -b), (rim, -b * .8)], 16, angle=60),
               revolve("RIM", "rim", [(0, b * .62), (.066, b * .55), (.075, b * .35), (rim - .05, b * .55), (rim + .004, b * .84)], 16, angle=50)]
    if van.close:
        for q, y in ((.30, .9995), (.62, 1.0)):
            c = rim + q * (r - rim)
            got.append(revolve("TYRE LINE", "rubber", [(c - .0035, y * w / 2 - .003), (c - .001, y * w / 2 + .0022), (c + .001, y * w / 2 + .0022), (c + .0035, y * w / 2 - .003)], 60))
    if near and kind == "steel":                                                                  # a flat cap instead of the round one
        z = b * .80 - .034
        got = [p for p in got if p.name != "HUB CAP"] + [revolve("HUB CAP", "black", [(0, z), (.022, z - .0005), (.024, z - .003), (.050, z - .004), (.060, z - .008), (.064, z - .016), (.065, z - .045)], 32, angle=30)]
    for p in got:
        p.mat = mat if p.mat == "rim" else p.mat
    out = []
    for nm, at, s in (("wheel_fl", 0, 1), ("wheel_fr", 0, -1), ("wheel_rl", x, 1), ("wheel_rr", x, -1)):
        for p in got:
            q = p.moved(t=(at, track, r), node=nm)
            out.append(q if s > 0 else q.mirrored(node=nm))
    return out


class Van:
    """A van while it is made: its pieces, lamps and doors, and the things that are not sheet: mirrors, inside, below, wheels."""
    def __init__(self, level="close"):
        self.near, self.close = level != "light", level == "close"
        self.out, self.lamps, self.doors, self.with_, self.steer = [], [], {}, {}, ()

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
        n = 34 if self.near else 9
        a = np.radians(np.linspace(-14, 194, n))
        y0, y1 = liner
        ring = lambda rr, y: np.stack([x + rr * np.cos(a), np.full(n, y), z + rr * np.sin(a)], 1)                                                   # noqa: E731
        A, B_ = ring(r + .012, y1), ring(r + .012, y0)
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
    def mirror_shell(self, name, mat, x, y, z, lean=0.0, r=(.018, .05, .06, .03)):
        """Half a mirror housing: a domed front over a rectangle y0 … y1, z0 … z1, its back open at x[0]; ``x`` = (rear edge, nose)."""
        o = rounded([(y[0], z[0]), (y[1], z[0]), (y[1], z[1]), (y[0], z[1])], r, 5 if self.near else 2)
        o = resample(o, 44 if self.near else 10)
        c = o.mean(0)
        rows, k = [], len(o)
        depth = x[1] - x[0]
        for q in np.linspace(0, 1, 9 if self.near else 3):                                                # from the rear edge round to the nose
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
        M = M - m3.Manifold.cube([40, 10, 10], True).translate([0, 0, floor - 5.0])
        big = m3.Manifold.cube([40, 10, 20], True).translate([0, 0, split + 10])
        for q, mat in ((M - big, "van_trim"), (M ^ big, "headliner")):
            V, T = C.surface(q)
            if len(T):
                N = S.normals(V)
                self.out.append(Part("INNER SHELL", mat if near else "dark", V - N * (.042 if near else .07), T[:, ::-1], -N))

    def room(self, s: Sheet, floor, sill, dash, seats, wheel, wall, single=True):
        """The driver's place: floor, dashboard in two levels, seats, wheel, the wall behind. ``dash`` = x of its edge towards the seats, ``seats`` =
        (x, y of the driver), ``wheel`` = (x, z, lean), ``wall`` = x of the bulkhead."""
        out, S, B, near = self.out, s.S, s.B, self.near
        sx, sy = seats
        wx, wz, lean = wheel
        c, d = math.cos(-lean), math.sin(-lean)
        self.steer = ((wx, sy, wz), (-math.cos(lean), 0, math.sin(lean)))
        if not near:
            return
        h = float(B.side(np.array([wall]), np.array([1.2]))[0]) - .06
        out += [rbox("FLOOR", "interior", (dash + .50 - wall, 2 * h - .1, .04), ((dash + .50 + wall) / 2, 0, floor), .005, 1)]
        ys = np.linspace(-(h - .03), h - .03, 21)
        path = np.stack([dash - .10 * (ys / h) ** 2, ys, np.full(21, sill)], 1)
        sec = [(-.62, .02), (-.30, -.030), (-.05, -.045), (.05, -.035), (.075, .01), (.06, .10), (.02, .13), (.02, .33), (-.06, .46), (-.60, .46)]
        out.append(self.kept(S, bar("DASHBOARD", "van_trim", path, sec, [-1.0, 0, 0], angle=34), .05))
        out += [soft_box("INSTRUMENTS", "dark", (.20, .42, .10), (dash + .03, sy, sill + .055), r=.045), rbox("INSTRUMENTS", "gloss", (.012, .30, .075), (dash - .072, sy, sill + .05), .008, 1),
                rbox("INSTRUMENTS", "gloss", (.018, .26, .15), (dash - .075, 0, sill - .045), .008, 1), rbox("DASHBOARD LINE", "alu", (.006, .52, .010), (dash - .080, -.58, sill - .07), .002, 1)]
        for y in np.linspace(-(h - .10), h - .10, 5)[[0, 1, 3, 4]]:
            out.append(rbox("INSTRUMENTS", "dark", (.03, .13, .065), (dash - .070, y, sill - .03), .012, 1))
        out += [p.moved(t=(sx, sy, floor + .06)) for p in seat(w=.52, near=near)]
        for y in ((-sy - .12, -sy + .34 - .02) if not single else (-sy,)):
            out += [p.moved(t=(sx, y, floor + .06)) for p in seat(w=.52 if single else .43, near=near)]
        out += [p.moved([[c, 0, d], [0, 1, 0], [-d, 0, c]], (wx, sy, wz)) for p in steering(.20)]
        out.append(tube("STEERING COLUMN", "dark", [(wx + .02, sy, wz - .02), (dash + .04, sy, sill - .16)], .04, 8))
        zs = np.linspace(floor, B.top - .10, 16)
        yy = np.array([float(B.side(np.array([wall]), np.array([z]))[0]) for z in zs]) - .050
        o = np.concatenate([np.stack([yy, zs], 1), np.stack([-yy[::-1], zs[::-1]], 1)])
        out.append(plate("BULKHEAD", "van_trim", o, FRONT, wall - .012, wall + .012, .003))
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
        out += [rbox("BULKHEAD RIB", "van_trim", (.012, .05, 1.25), (wall + .016, y, floor + .75), .005, 1) for y in (-.6, -.2, .2, .6)]

    # ------------------------------------------------------------------ below
    def under(self, s: Sheet, wb, z, track, arch, width, floor=.42, tail=None):
        """What hangs below: floor, subframe, struts and arms in front, a rigid axle on leaf springs behind, exhaust, spare wheel, tank, engine tray."""
        out, near, B = self.out, self.near, s.B
        tail = tail if tail is not None else B.rear
        out += [rbox("UNDERSIDE", "dark", (B.front - B.rear - .35, 2 * width - .62, .02), ((B.front + B.rear) / 2, 0, floor), .004, 0),
                rbox("UNDERSIDE", "dark", (wb - 2 * arch - .04, 2 * width - .10, .02), (-wb / 2, 0, floor - .06), .004, 0)]
        back = -wb - arch - .02
        if back - B.rear > .15:
            out.append(rbox("UNDERSIDE", "dark", (back - B.rear - .10, 2 * width - .16, .02), ((back + B.rear) / 2 + .02, 0, floor - .06), .004, 0))
        out += [rbox("SUBFRAME", "chassis", (.46, 1.02, .07), (.05, 0, z - .115), .02, 1), tube("REAR AXLE", "chassis", [(-wb, -track + .13, z), (-wb, track - .13, z)], .045, 14)]
        if not near:
            return
        L = [bar("CONTROL ARM", "castiron", [(-.10, .46, z - .11), (.0, .60, z - .115), (.02, track - .10, z - .11)], [(-.012, -.035), (.012, -.035), (.012, .035), (-.012, .035)], [0, 0, 1.0]),
             tube("STRUT", "chassis", [(-.02, track - .165, z + .04), (-.07, track - .245, z + .42)], .030, 12), tube("STRUT ROD", "steel", [(-.07, track - .245, z + .30), (-.085, track - .27, z + .50)], .013, 8),
             tube("DRIVE SHAFT", "chassis", [(.0, .28, z - .01), (.0, track - .10, z)], .017, 8), rbox("KNUCKLE", "castiron", (.09, .06, .19), (0, track - .135, z), .02, 1),
             tube("TIE ROD", "steel", [(-.15, .40, z - .06), (-.13, track - .13, z - .05)], .010, 7)]
        a = np.linspace(0, 11 * math.pi, 90)
        L.append(tube("STRUT SPRING", "black", np.stack([-.045 - .05 * a / a[-1] + .062 * np.cos(a), track - .21 - .05 * a / a[-1] + .062 * np.sin(a), z + .20 + .24 * a / a[-1]], 1), .0065, 6))
        y = track - .26
        for k, (long, dz) in enumerate(((.66, 0), (.42, -.014))):                                         # leaf springs under the axle
            x = np.linspace(-long, long, 13)
            L.append(bar("LEAF SPRING", "castiron", np.stack([-wb + x, np.full(13, y), z - .070 + dz + .10 * (x / .66) ** 2], 1), [(-.006, -.035), (.006, -.035), (.006, .035), (-.006, .035)], [0, 0, 1.0]))
        L += [rbox("LEAF CLIP", "castiron", (.11, .09, .035), (-wb, y, z - .062), .008, 1), rbox("SPRING HANGER", "chassis", (.09, .07, .13), (-wb + .66, y, z + .06), .012, 1),
              rbox("SPRING HANGER", "chassis", (.05, .07, .14), (-wb - .67, y, z + .07), .012, 1), tube("DAMPER", "chassis", [(-wb - .09, y - .10, z - .03), (-wb - .22, y - .17, z + .28)], .026, 10),
              rbox("BUMP STOP", "rubber", (.06, .06, .09), (-wb, y, z + .12), .02, 1), rbox("SILL RAIL", "chassis", (wb - 2 * arch - .10, .07, .09), (-wb / 2, width - .22, floor - .10), .012, 1)]
        self.pair(L)
        e = floor - .13
        out += [tube("EXHAUST", "steel", [(-.35, -.30, e), (-1.0, -.34, e), (-wb * .55, -.34, e), (-wb * .55 - .7, -.36, e), (-wb + .30, -.40, e + .01), (-wb, -.42, e + .13), (-wb - .30, -.46, e + .06), (tail + .38, -.52, e - .01)], .029, 12, spline=5),
                rbox("SILENCER", "steel", (.62, .27, .15), (-wb * .55 - .30, -.35, e), .065, 3), tube("SILENCER", "steel", [(-.62, -.31, e), (-1.0, -.33, e)], .062, 16),
                soft_box("FUEL TANK", "black", (.78, .52, .20), (-1.15, .34, floor - .13), taper=.05, r=.05), rbox("ENGINE TRAY", "black", (.50, 1.10, .04), (.52, 0, .235), .015, 1),
                rbox("ENGINE", "castiron", (.46, .58, .42), (.36, .02, .60), .05, 1), tube("HANDBRAKE HOSE", "black", [(-.8, .05, floor - .03), (-wb + .4, .08, floor - .04), (-wb + .06, .30, z + .06)], .008, 6, spline=4)]
        for x in np.arange(-.75, -wb + .55, -.62):
            out.append(rbox("CROSS MEMBER", "chassis", (.07, 2 * width - .50, .05), (x, 0, floor - .045), .010, 1))

    # ------------------------------------------------------------------ the end
    def done(self, s: Sheet, axles, rows=None, ride=0.0, split=False, open_doors=(), logo=()) -> VanModel:
        """``ride`` = how much higher the empty van stands on its springs than the drawing shows it: everything but wheels and axles goes up."""
        out = self.out
        if split or open_doors:
            out[:] = split_doors(out, self.with_)
            out[:] = opened(out, self.doors, {k: 1.0 for k in open_doors})
        if ride:
            still = ("REAR AXLE", "KNUCKLE", "CONTROL ARM", "LEAF CLIP")
            for p in out:
                if not p.node.startswith("wheel") and p.name not in still:
                    p.V = p.V + [0, 0, ride]
            from dataclasses import replace
            self.lamps = [replace(q, at=(q.at[0], q.at[1], q.at[2] + ride)) for q in self.lamps]
            self.steer = ((*self.steer[0][:2], self.steer[0][2] + ride), self.steer[1]) if self.steer else ()
        V = np.concatenate([p.V for p in out if not any(w in p.name for w in ("MIRROR", "AERIAL"))])
        size = (float(V[:, 0].min()), float(V[:, 0].max()), float(2 * np.abs(V[:, 1]).max()), float(V[:, 2].max()))
        return VanModel(out, self.lamps, axles, self.doors, self.steer, s.S, size, rows, list(logo))
