"""What the forklifts, telehandlers and working machines are made with (task 0891b; no Blender).

A machine is castings, sheet metal, plates and tubes, each a piece of its own. Two tools do most of it:

* ``Sd`` = a body as one function that says how far a point lies outside it. ``ext`` pushes a drawn outline through space, ``meet`` / ``join`` /
  ``less`` put bodies together **with a fillet of the radius you say**, ``cast`` makes the mesh: its points lie on the function itself and the
  shine comes from it, so a reflection has no facets. For everything cast, pressed or moulded.
* ``slab`` = a plate cut to an outline with a true round edge. For everything flat.

Then what every machine has: ``pane_in`` (glass in its rubber), ``tyre`` (tread blocks laid round a carcass), ``leaf_chain``, ``hose``, ``ram`` (a hydraulic
cylinder that follows its two pins), ``bolt``, ``hinge``, ``letters``. ``Machine`` = the machine while it is made, ``machine(id, level, …)`` -> ``MachineModel``.

Metres; x forward from the front axle, y left, z up from the ground. Outlines: side (x, z), front (y, z), top (x, y). How to make one: ``tasks/0891/MACHINE-WAY.md``.
"""
from __future__ import annotations

import importlib
import math
import os
import pkgutil
from dataclasses import dataclass, field

import numpy as np

from . import machine_looks as _looks
from .kit import (FRONT, LEVEL, SIDE, TOP, Axle, Part, at_level, bar, circle, cross, flats_keep, join as joined, m3, part, prism, rbox, rect, revolve, rounded, smoothstep, solid,
                  thinned, triangles, tris, tube, weld)
from .machines import Hull, bent, block, on_axle, unit
from .parts import tagged
from ..lamps import Lamp

CLOSE, NEAR, LIGHT = 200000, 60000, 6000                       # the most triangles of a machine at each level (0885's table)
DETAIL = ["close"]                                             # what is being made: close, near, light


def close() -> bool:
    return DETAIL[0] == "close"


def light() -> bool:
    return DETAIL[0] == "light"


# --------------------------------------------------------------------------------------------- bodies as a function
FAR = .10                                                      # beyond this only roughly how far


class Sd:
    """How far points lie outside a body (− inside), and the box it lies in."""
    def __init__(self, f, lo, hi):
        self.f, self.lo, self.hi = f, np.asarray(lo, float), np.asarray(hi, float)
        self.was = (None, None)

    def __call__(self, P):
        w = self.was
        if w[0] is not P:                                                                        # asked twice by what is made from it
            w = self.was = (P, self.f(P))
        return w[1]

    def by(self, P):
        """The same, but far from its box only how far the box is: cheap for a small thing in a large body."""
        d = np.linalg.norm(np.maximum(np.maximum(self.lo - P, P - self.hi), 0), axis=1)
        k = d < FAR
        if k.all():
            return self(P)
        d[k] = self.f(P[k])
        return d

    def mirrored(self):
        return Sd(lambda P: self.f(P * [1, -1, 1]), [self.lo[0], -self.hi[1], self.lo[2]], [self.hi[0], -self.lo[1], self.hi[2]])

    def both(self):
        """This one (on the left) and its mirror image, as one body."""
        w = max(abs(self.lo[1]), abs(self.hi[1]))
        return Sd(lambda P: self.f(np.stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]], 1)), [self.lo[0], -w, self.lo[2]], [self.hi[0], w, self.hi[2]])

    def at(self, t=(0, 0, 0), R=None):
        """Moved (and turned with R first)."""
        t, R = np.asarray(t, float), np.eye(3) if R is None else np.asarray(R, float)
        c = np.array([[a, b, d] for a in (self.lo[0], self.hi[0]) for b in (self.lo[1], self.hi[1]) for d in (self.lo[2], self.hi[2])]) @ R.T + t
        return Sd(lambda P: self.f((P - t) @ R), c.min(0), c.max(0))

    def shell(self, thick, r=.002):
        """Only its skin, ``thick`` deep."""
        return less(self, Sd(lambda P: self(P) + thick, self.lo, self.hi), r)

    def grown(self, d):
        return Sd(lambda P: self(P) - d, self.lo - d, self.hi + d)

    def warped(self, back, pad=.1):
        """The body bent: ``back(P)`` = where a point of the bent one was before."""
        return Sd(lambda P: self.f(back(P)), self.lo - pad, self.hi + pad)


SMOOTH = 14.0                                                  # an outline that turns less than this at a point (degrees) means a curve there, not a corner


class _Outline:
    """Signed distance to a closed outline; every place knows the few edges that can be nearest. The points of a round stretch are points **on a curve**:
    between them it runs on evenly, and so does the way out - a corner drawn in 9° steps shines like a turned one."""
    def __init__(self, o, keep=6):
        a = np.asarray(o, float)[:, :2]
        if len(a) > 3:
            a = a[np.linalg.norm(a - np.roll(a, 1, 0), axis=1) > 1e-7]
        self.a, self.b = a, np.roll(a, -1, 0)
        self.d = self.b - self.a
        self.q = np.maximum((self.d ** 2).sum(1), 1e-12)
        L = np.sqrt(self.q)
        e = self.d / L[:, None]
        ccw = 1.0 if np.sum(self.a[:, 0] * self.b[:, 1] - self.b[:, 0] * self.a[:, 1]) > 0 else -1.0
        out = np.stack([e[:, 1], -e[:, 0]], 1) * ccw                                                   # each edge's way out
        e0, L0 = np.roll(e, 1, 0), np.roll(L, 1)
        t = e0 * L[:, None] + e * L0[:, None]                                                          # the circle through three points
        t = np.where((L > 2.5 * L0)[:, None], e, np.where((L0 > 2.5 * L)[:, None], e0, t))             # a long edge is straight and keeps its way
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
        n = np.stack([t[:, 1], -t[:, 0]], 1) * ccw
        run = np.einsum("ij,ij->i", e0, e) > math.cos(math.radians(SMOOTH))
        self.n0 = np.where(run[:, None], n, out)
        self.n1 = np.where(np.roll(run, -1)[:, None], np.roll(n, -1, 0), out)
        self.out, self.L, self.e, self.run = out, L, e, run
        self.g0, self.g1 = np.einsum("ij,ij->i", self.n0, e), np.einsum("ij,ij->i", self.n1, e)        # how the way out leans along the edge at its two ends
        self.few = None
        if len(a) > 4:
            keep = min(keep, len(a) - 1)
            before, after = ~run, ~np.roll(run, -1)                                                    # a corner at an edge's start, at its end
            pad = .10
            self.lo, hi = a.min(0) - pad, a.max(0) + pad
            self.g = max((hi - self.lo).max() / 160, .003)
            n = np.ceil((hi - self.lo) / self.g).astype(int) + 1
            G = self.lo + np.stack(np.meshgrid(np.arange(n[0]), np.arange(n[1]), indexing="ij"), 2).reshape(-1, 2) * self.g
            out, d = [], []
            for i in range(0, len(G), 3000):
                q = self._to(G[i:i + 3000], None)
                m = q.min(1, keepdims=True)
                low = (before | (q <= np.roll(q, 1, 1))) & (after | (q <= np.roll(q, -1, 1)))          # one edge for each stretch that comes near; from there one walks
                q = np.where(low & (np.sqrt(q) <= np.sqrt(m) + 1.6 * self.g), q, np.inf)
                k = np.argpartition(q, keep, 1)[:, :keep]
                k = np.take_along_axis(k, np.argsort(np.take_along_axis(q, k, 1), 1), 1)
                k = np.where(np.isfinite(np.take_along_axis(q, k, 1)), k, -1)
                out.append(k), d.append(m[:, 0])
            self.few, self.n = np.concatenate(out), n
            self.field = np.where(self._in(G), -1, 1) * np.sqrt(np.concatenate(d))

    def _to(self, P, k):
        a, d, q = (self.a[None], self.d[None], self.q[None]) if k is None else (self.a[k], self.d[k], self.q[k])
        x, y = P[:, :1] - a[..., 0], P[:, 1:] - a[..., 1]
        t = np.clip((x * d[..., 0] + y * d[..., 1]) / q, 0, 1)
        x, y = x - t * d[..., 0], y - t * d[..., 1]
        return x * x + y * y

    def _near(self, P, k):
        """Exactly: how far from the curve, and on which side (0 = at a true corner: not known here)."""
        if k.shape[1] > 1:                                                                             # the edge whose chord is nearest, or the one beside it
            i = k[:, 0].copy()
            two = np.flatnonzero(k[:, 1] >= 0)
            if len(two):
                best = self._to(P[two], i[two, None])[:, 0]
                for c in range(1, k.shape[1]):
                    q = k[two, c]
                    m = np.flatnonzero(q >= 0)
                    if not len(m):
                        break
                    d = self._to(P[two[m]], q[m, None])[:, 0]
                    w = d < best[m]
                    best[m[w]] = d[w]
                    i[two[m[w]]] = q[m[w]]
        else:
            i = k[:, 0]
        n = len(self.a)

        def on(P, i):
            x0, y0 = P[:, 0] - self.a[i, 0], P[:, 1] - self.a[i, 1]
            e, o, L, g0, g1 = self.e[i], self.out[i], self.L[i], self.g0[i], self.g1[i]
            x, w = x0 * e[:, 0] + y0 * e[:, 1], x0 * o[:, 0] + y0 * o[:, 1]
            return x, w, (x - w * g0) / np.maximum(L + w * (g1 - g0), .2 * L)
        go, was = np.arange(len(P)), np.zeros(len(P), int)
        for _turn in range(60):                                                                        # a small corner has many short edges: as far as it takes
            t = on(P[go], i[go])[2]
            m = ((t < 0) & self.run[i[go]]) * -1 + ((t > 1) & self.run[(i[go] + 1) % n]) * 1
            w = (m != 0) & (m != -was[go])                                                             # never there and back
            go, m = go[w], m[w]
            if not len(go):
                break
            was[go] = m
            i[go] = (i[go] + m) % n
        x, w, t = on(P, i)
        e, o, L, g0, g1 = self.e[i], self.out[i], self.L[i], self.g0[i], self.g1[i]
        t = np.clip(t, 0, 1)
        h = -L * (g0 * t * (1 - t) ** 2 - g1 * t * t * (1 - t))
        u, v = x - t * L, w - h
        m0, m1 = self.n0[i], self.n1[i]
        nx, ny = m0[:, 0] + (m1[:, 0] - m0[:, 0]) * t, m0[:, 1] + (m1[:, 1] - m0[:, 1]) * t
        side = u * (nx * e[:, 0] + ny * e[:, 1]) + v * (nx * o[:, 0] + ny * o[:, 1])
        corner = ((t <= 0) & ~self.run[i]) | ((t >= 1) & ~self.run[(i + 1) % n])
        return np.sqrt(u * u + v * v), np.where(corner, 0, np.where(side < 0, -1, 1))

    def _in(self, p):
        out = np.empty(len(p), bool)
        s = self.d[:, 0] / np.where(np.abs(self.d[:, 1]) < 1e-12, 1e-12, self.d[:, 1])
        for i in range(0, len(p), 20000):
            q = p[i:i + 20000]
            y = q[:, 1:2]
            up = (self.a[None, :, 1] > y) != (self.b[None, :, 1] > y)
            out[i:i + 20000] = (up & (q[:, :1] < s * (y - self.a[None, :, 1]) + self.a[None, :, 0])).sum(1) % 2 == 1
        return out

    def __call__(self, P):
        if self.few is None:
            r, s = self._near(P, self._to(P, None).argmin(1)[:, None])
            return r * np.where(s, s, np.where(self._in(P), -1, 1))
        n = self.n
        q = np.clip((P - self.lo) / self.g, 0, n - 1.001)
        beyond = np.linalg.norm(np.maximum(np.maximum(self.lo - P, P - self.lo - (n - 1) * self.g), 0), axis=1)
        c = q.astype(int)
        t = q - c
        i = c[:, 0] * n[1] + c[:, 1]
        F = self.field
        out = (F[i] * (1 - t[:, 1]) + F[i + 1] * t[:, 1]) * (1 - t[:, 0]) + (F[i + n[1]] * (1 - t[:, 1]) + F[i + n[1] + 1] * t[:, 1]) * t[:, 0]          # far from the line: read from the field
        out = np.hypot(np.maximum(out, 0), beyond) + np.minimum(out, 0)
        k = np.flatnonzero(np.abs(out) < 4 * self.g)
        if len(k):                                                                                    # near it: exactly
            p = P[k]
            m = np.minimum((q[k] + .5).astype(int), n - 1)
            r, s = self._near(p, self.few[m[:, 0] * n[1] + m[:, 1]])
            w = s == 0
            if w.any():
                s[w] = np.where(self._in(p[w]), -1, 1)
            out[k] = r * s
        return out


SOFT = 2.5                                                     # 2 = a fillet is a quarter circle (its bend starts at once: a line in the shine); more: it starts from nothing


def _round(a, b, r):
    """Inside both, the edge between them round with ``r``: a fillet whose bend begins and ends at nothing, as a poured or pressed one does."""
    if r <= 0:
        return np.maximum(a, b)
    u, v = np.maximum(a + r, 0), np.maximum(b + r, 0)
    m, both_ = np.maximum(u, v), (u > 0) & (v > 0)
    if both_.any():
        m[both_] *= (1 + (np.minimum(u, v)[both_] / m[both_]) ** SOFT) ** (1 / SOFT)
    return np.minimum(np.maximum(a, b), -r) + m


def ext(outline, frame, w0, w1, r=.006, draft=0.0):
    """An outline (u, v) pushed along the frame's third axis from w0 to w1; the edges at both ends round with ``r`` (a pair: at w0, at w1).
    ``draft`` = how much smaller it gets all round per metre towards w1, as a casting does."""
    o = _Outline(np.asarray(outline, float))
    F = np.asarray(frame, float)
    r0, r1 = r if not np.isscalar(r) else (r, r)
    k = [np.array([u, v, w]) for u in (o.a[:, 0].min(), o.a[:, 0].max()) for v in (o.a[:, 1].min(), o.a[:, 1].max()) for w in (w0, w1)]
    c = np.array(k) @ F.T

    def f(P):
        q = P @ F
        d = o(q[:, :2]) + (draft * (q[:, 2] - w0) if draft else 0)
        mid = q[:, 2] > (w0 + w1) / 2
        w = np.where(mid, q[:, 2] - w1, w0 - q[:, 2])
        if r0 == r1:
            return _round(d, w, r0)
        return np.where(mid, _round(d, w, r1), _round(d, w, r0))
    return Sd(f, c.min(0), c.max(0))


def ball_box(lo, hi, r=.01):
    """A box with round edges from corner to corner."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c, h = (lo + hi) / 2, (hi - lo) / 2 - r

    def f(P):
        q = np.abs(P - c) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return Sd(f, lo, hi)


def rod(a, b, r, edge=.003):
    """A round bar from a to b, its rims round with ``edge``."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    t = (b - a) / L

    def f(P):
        w = P - a
        s = w @ t
        return _round(np.linalg.norm(w - s[:, None] * t, axis=1) - r, np.abs(s - L / 2) - L / 2, edge)
    return Sd(f, np.minimum(a, b) - r, np.maximum(a, b) + r)


def meet(a, b, r=.004):
    """What lies in both, the new edge round with ``r``."""
    
    def f(P):
        v = a(P)
        k = v < FAR
        if k.all():
            return _round(v, b(P), r)
        v = v.copy()
        v[k] = _round(v[k], b.f(P[k]), r)
        return v
    return Sd(f, np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi))


def less(a, b, r=.004):
    """``a`` without ``b``."""
    return Sd(lambda P: _round(a(P), -b.by(P), r), a.lo, a.hi)


def join(a, b, r=.004):
    """Both, the hollow between them filled with ``r`` (a weld, a cast fillet)."""
    return Sd(lambda P: -_round(-a(P), -b.by(P), r), np.minimum(a.lo, b.lo) - r * .3, np.maximum(a.hi, b.hi) + r * .3)


def many(op, first, others, r=.004):
    for o in others:
        first = op(first, o, r)
    return first


def _ask(f, P, piece=24000):
    """``f`` at many points, in pieces that fit the processor's own memory, on up to four cores."""
    if len(P) <= piece:
        return f(P)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        return np.concatenate(list(pool.map(f, [P[i:i + piece] for i in range(0, len(P), piece)])))


def _grad(f, P, e=4e-4):
    k = np.concatenate([np.eye(3), -np.eye(3)])                                          # both ways along each axis: no cross talk where it bends
    v = _ask(f, (P[None] + k[:, None] * e).reshape(-1, 3)).reshape(6, -1)
    return ((v[:3] - v[3:]) / (2 * e)).T, v.mean(0)


def _way(f, P, e=4e-4):
    """The way out at points, and how far they really are from the surface: with four looks a point, not six (good to a degree: to work with, not to shine)."""
    k = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], float)
    v = _ask(f, (P[None] + k[:, None] * e).reshape(-1, 3)).reshape(4, -1)
    g, v = (v[:, :, None] * k[:, None]).sum(0) / (4 * e), v.mean(0)
    n = np.maximum(np.linalg.norm(g, axis=1), 1e-9)
    return g / n[:, None], v / np.maximum(n, .3)


def nets(f: Sd, h):
    """The body's surface as triangles with points on it exactly (surface nets on a grid of ``h``; only looked at where the surface is)."""
    lo = f.lo - 2.5 * h
    N = np.ceil((f.hi - f.lo) / h).astype(int) + 6
    if f.lo[1] < 0 < f.hi[1] and abs(f.lo[1] + f.hi[1]) < 1e-6:                          # the same on both sides: the grid too
        n = int(np.ceil(f.hi[1] / h)) + 3
        lo[1], N[1] = -(n - .5) * h, 2 * n
    B = 8
    cn = -(-N // B)
    I = np.stack(np.meshgrid(*[np.arange(q) for q in cn], indexing="ij"), 3).reshape(-1, 3)
    v = _ask(f, lo + (I * B + (B - 1) / 2) * h)
    F = np.repeat(np.repeat(np.repeat(v.reshape(cn).astype(np.float32), B, 0), B, 1), B, 2)
    near = np.abs(v) < .9 * B * h
    q = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing="ij"), 3).reshape(-1, 3)
    J = (I[near][:, None] * B + q[None]).reshape(-1, 3)
    F[J[:, 0], J[:, 1], J[:, 2]] = _ask(f, lo + J * h)
    S = F < 0
    c = np.stack([S[a:S.shape[0] - 1 + a, b:S.shape[1] - 1 + b, d:S.shape[2] - 1 + d] for a in (0, 1) for b in (0, 1) for d in (0, 1)])
    has = c.any(0) & ~c.all(0)
    del c
    C = np.argwhere(has)
    if not len(C):
        raise ValueError("nothing there: the body is empty")
    corner = np.array([(a, b, d) for a in (0, 1) for b in (0, 1) for d in (0, 1)])
    g = F[tuple((C[:, None] + corner[None]).reshape(-1, 3).T)].reshape(-1, 8).astype(float)
    V, n = np.zeros((len(C), 3)), np.zeros(len(C))
    for i, o in enumerate(corner):
        for ax in range(3):
            if o[ax]:
                continue
            j = i + (4, 2, 1)[ax]
            x = (g[:, i] < 0) != (g[:, j] < 0)
            t = np.where(x, g[:, i] / np.where(x, g[:, i] - g[:, j], 1), 0)
            p = np.repeat(o[None].astype(float), len(C), 0)
            p[:, ax] += t
            V += np.where(x[:, None], p, 0)
            n += x
    idx = np.full(has.shape, -1, np.int32)
    idx[has] = np.arange(len(C))
    P = lo + (C + V / n[:, None]) * h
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
        u, k = np.eye(3, dtype=int)[b], np.eye(3, dtype=int)[d]
        f4 = np.stack([idx[tuple((i - u - k).T)], idx[tuple((i - k).T)], idx[tuple(i.T)], idx[tuple((i - u).T)]], 1)
        Q.append(np.where(inside[:, None], f4, f4[:, ::-1]))
    for _ in range(2):
        gr, v = _grad(f, P)
        P = P - np.clip(v / np.maximum((gr * gr).sum(1), .2), -h, h)[:, None] * gr
    return P, tris(np.concatenate(Q))


def hit(f: Sd, at, way, far=3.0):
    """Where a line from ``at`` along ``way`` meets the body -> (place, the way out there)."""
    p, w = np.asarray(at, float).copy(), unit(*way)
    for _ in range(400):
        d = float(f(p[None])[0])
        if abs(d) < 1e-5 or np.linalg.norm(p - at) > far:
            break
        p += w * d * .8
    g, _v = _grad(f, p[None])
    return p, unit(*g[0])


def against(at, out_, up=(0, 0, 1)):
    """The plane that lies against a surface: u to the right of who looks at it, v up -> what ``laid`` and ``Sd.at`` want: (frame, at)."""
    n = unit(*out_)
    u = unit(*np.cross(up, n))
    return np.stack([u, np.cross(n, u), n], 1), np.asarray(at, float)


def stuck(ps, f, where, h=0.0):
    """Flat pieces (drawn in the plane z = 0) laid on a body's own, bent surface."""
    out = []
    for p in [ps] if isinstance(ps, Part) else ps:
        q = laid(p, where)
        n = where[0][:, 2]
        for _ in range(3):
            q.V = q.V - (f(q.V) - p.V[:, 2] - h)[:, None] * n
        out.append(q)
    return out


FINE = {"close": (1.0, .00045), "near": (1.3, .0011), "light": (3.0, .008)}              # the grid's size times, how far a point may be left out


def ease(x):
    """0 below 0, 1 above 1, and between them a step that begins and ends without a jump in its bend."""
    x = np.clip(x, 0, 1)
    return x ** 4 * (35 + x * (-84 + x * (70 - 20 * x)))


def _edges(T):
    """The edges of a closed mesh: (ends, which edge each side 01, 12, 20 of a triangle is)."""
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    n = int(T.max()) + 1
    code, of = np.unique(E[:, 0] * n + E[:, 1], return_inverse=True)
    return np.stack([code // n, code % n], 1), of.reshape(3, -1).T


EVEN = {"cut": .0005, "cut_long": .006, "half_long": .008, "lie_long": .012}               # metres: what is shorter is not divided any more


def _split(f, V, T, N, off, k=1.0):
    """Points added where the light would run in streaks: on edges whose normals say something else half way than the body does, or than the edge itself."""
    E, of = _edges(T)
    a, b = V[E[:, 0]], V[E[:, 1]]
    L = np.linalg.norm(b - a, axis=1)
    g, v = _way(f, (a + b) / 2)
    n = N[E[:, 0]] + N[E[:, 1]]
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    lie = np.abs(np.einsum("ij,ij->i", n, b - a)) / np.maximum(L, 1e-9)
    cut_ = (np.abs(v) > k * EVEN["cut"]) & (L > k * EVEN["cut_long"])                                                   # it cuts a rounding off: an edge like a saw
    half = np.einsum("ij,ij->i", n, g)
    bad = cut_ | (L > k * EVEN["half_long"]) & (half < math.cos(math.radians(1.5 * off))) | (L > k * EVEN["lie_long"]) & ((half < math.cos(math.radians(off))) & (L > k * .014) | (lie > math.sin(math.radians(1.5 * off))))
    bad &= np.abs(v) < .003 * k
    bad &= np.einsum("ij,ij->i", N[E[:, 0]], N[E[:, 1]]) > -.2
    if not bad.any():
        return V, T, N, 0
    da, db = 1 - np.einsum("ij,ij->i", N[E[:, 0]], g), 1 - np.einsum("ij,ij->i", N[E[:, 1]], g)
    s = np.clip(.012 / np.maximum(L, 1e-9), .04, .5)
    s = np.where(cut_, .5, np.where(da > 3 * db, s, np.where(db > 3 * da, 1 - s, .5)))[bad]                       # near the end where it bends
    P = a[bad] + (b[bad] - a[bad]) * s[:, None]
    for _i in range(2):
        g, v = _way(f, P)
        P = P - g * np.clip(v, -.003, .003)[:, None]
    new = np.full(len(E), -1)
    new[bad] = len(V) + np.arange(bad.sum())
    V, N = np.concatenate([V, P]), np.concatenate([N, g])
    m = new[of]                                                                       # per triangle the new point on its edges 01, 12, 20
    k = (m >= 0).sum(1)
    out = [T[k == 0]]
    for turn in range(3):                                                             # one edge, two edges: turned until the edge is the first
        t, q = np.roll(T, -turn, 1), np.roll(m, -turn, 1)
        i = (k == 1) & (q[:, 0] >= 0)
        out += [np.stack([t[i, 0], q[i, 0], t[i, 2]], 1), np.stack([q[i, 0], t[i, 1], t[i, 2]], 1)]
        i = (k == 2) & (q[:, 2] < 0)
        out += [np.stack([q[i, 0], t[i, 1], q[i, 1]], 1), np.stack([t[i, 0], q[i, 0], q[i, 1]], 1), np.stack([t[i, 0], q[i, 1], t[i, 2]], 1)]
    i = k == 3
    out += [np.stack([T[i, 0], m[i, 0], m[i, 2]], 1), np.stack([m[i, 0], T[i, 1], m[i, 1]], 1), np.stack([m[i, 2], m[i, 1], T[i, 2]], 1), m[i]]
    T = np.concatenate(out)
    return V, T, N, int(bad.sum())


def _flip(f, V, T, N, rounds=4):
    """Edges turned in their two triangles where that gives better shaped ones, and lies no worse on the body."""
    for _ in range(rounds):
        E, of = _edges(T)
        q = of.T.reshape(-1)                                                              # sides: all 01, all 12, all 20
        order = np.argsort(q, kind="stable")
        n = len(T)
        if len(order) != 2 * len(E):
            return T                                                                      # not closed: left as it is
        i, j = order[0::2], order[1::2]
        t0, k0, t1, k1 = i % n, i // n, j % n, j // n
        a, b, c, d = T[t0, k0], T[t0, (k0 + 1) % 3], T[t0, (k0 + 2) % 3], T[t1, (k1 + 2) % 3]
        A, B, C, D = V[a], V[b], V[c], V[d]

        def angle(p, u, w):
            u, w = u - p, w - p
            return np.arccos(np.clip(np.einsum("ij,ij->i", u, w) / np.maximum(np.linalg.norm(u, axis=1) * np.linalg.norm(w, axis=1), 1e-15), -1, 1))
        gain = angle(C, A, B) + angle(D, A, B) - math.pi
        m = N[a] + N[b] + N[c] + N[d]
        m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        calm = gain > .05
        for q_ in (a, b, c, d):
            calm &= np.einsum("ij,ij->i", N[q_], m) > .94
        cuts = np.zeros(len(a), bool)                                                                  # an edge that cuts through a ridge or a rounding: a tooth
        w = np.flatnonzero((np.einsum("ij,ij->i", N[a], N[b]) < .95) & (np.linalg.norm(B - A, axis=1) > .003))
        if len(w):
            v0, v1 = np.abs(_ask(f, (A[w] + B[w]) / 2)), np.abs(_ask(f, (C[w] + D[w]) / 2))
            i = (v0 > .00025) & (v1 < .5 * v0)
            cuts[w[i]] = True
            gain[w[i]] = 10 + 1000 * v0[i]
        ok = (calm | cuts) & (c != d)
        n1, n2 = np.cross(D - C, B - C), np.cross(A - C, D - C)                           # the two new ones: c d b, c a d
        ok &= (np.einsum("ij,ij->i", n1, m) > 1e-9) & (np.einsum("ij,ij->i", n2, m) > 1e-9)
        w = np.flatnonzero(ok)
        if not len(w):
            break
        lie = lambda p, q_: np.abs(np.einsum("ij,ij->i", N[p] + N[q_], V[q_] - V[p])) / np.maximum(2 * np.linalg.norm(V[q_] - V[p], axis=1), 1e-12)          # noqa: E731
        far = np.abs(_ask(f, (C[w] + D[w]) / 2))
        was = np.abs(_ask(f, (A[w] + B[w]) / 2))
        top = int(T.max()) + 1
        code = np.minimum(c, d)[w] * top + np.maximum(c, d)[w]
        w = w[(far < np.maximum(was * 1.2, 1.5e-4)) & (lie(c[w], d[w]) < np.maximum(lie(a[w], b[w]), np.where(cuts[w], .06, .012))) & ~np.isin(code, E[:, 0] * top + E[:, 1])]
        if not len(w):
            break
        best = np.full(n, -1.0)                                                           # a triangle takes part in one turn at a time
        np.maximum.at(best, t0[w], gain[w]), np.maximum.at(best, t1[w], gain[w])
        w = w[(best[t0[w]] == gain[w]) & (best[t1[w]] == gain[w])]
        code = np.minimum(c, d)[w] * top + np.maximum(c, d)[w]
        w = w[np.unique(code, return_index=True)[1]]
        u, k = np.unique(np.concatenate([t0[w], t1[w]]), return_counts=True)
        w = w[~np.isin(t0[w], u[k > 1]) & ~np.isin(t1[w], u[k > 1])]
        T = T.copy()
        T[t0[w]], T[t1[w]] = np.stack([c[w], d[w], b[w]], 1), np.stack([c[w], a[w], d[w]], 1)
    return T


def _relax(f, V, T, N, rounds=2):
    """Points of a gently bent stretch moved along it to the middle of their neighbours; an edge or a rounding keeps its own."""
    E, _of = _edges(T)
    n = len(V)
    close_ = np.einsum("ij,ij->i", N[E[:, 0]], N[E[:, 1]]) > math.cos(math.radians(9))
    calm = np.ones(n, bool)
    calm[E[~close_].ravel()] = False
    count = np.bincount(E.ravel(), minlength=n)
    for _ in range(rounds):
        M = np.zeros((n, 3))
        for k in range(3):
            M[:, k] = np.bincount(E[:, 0], V[E[:, 1], k], n) + np.bincount(E[:, 1], V[E[:, 0], k], n)
        d = (M / np.maximum(count, 1)[:, None] - V) * .6
        d -= np.einsum("ij,ij->i", d, N)[:, None] * N
        d[~calm] = 0
        W = V + d
        g, v = _way(f, W[calm])
        W[calm] -= g * np.clip(v, -.002, .002)[:, None]
        way = N.copy()
        way[calm] = g
        for _i in range(4):                                                               # nothing may turn over
            c = np.cross(W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]])
            o = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
            bad = np.einsum("ij,ij->i", c, o) < .3 * np.einsum("ij,ij->i", o, o)
            if not bad.any():
                break
            W[T[bad].ravel()] = V[T[bad].ravel()]
            way[T[bad].ravel()] = N[T[bad].ravel()]
        V, N = W, way
    return V, N


def evened(f: Sd, V, T, off=2.0, rounds=4, k=1.0):
    """The same body in triangles that carry the light: small where it bends, well shaped where it is calm. Only then do long lights run evenly over it."""
    N = _way(f, V)[0]
    for i in range(rounds):
        V, T, N, n = _split(f, V, T, N, off, k)
        T = _flip(f, V, T, N)
        V, N = _relax(f, V, T, N)
        T = _flip(f, V, T, N, 2)
        if not n and i:
            break
    return V, T


def loft(name, mat, rings, node="body", angle=38):
    """A skin over closed outlines of the same number of points, one after the other, with both ends closed: ``rings`` (k, n, 3)."""
    Q = np.asarray(rings, float)
    k, n = Q.shape[:2]
    V = Q.reshape(-1, 3)
    i = np.arange(n)
    j = (i + 1) % n
    T = [q for a in range(k - 1) for q in (np.stack([a * n + i, a * n + j, a * n + n + j], 1), np.stack([a * n + i, a * n + n + j, a * n + n + i], 1))]
    for a, turn in ((0, True), (k - 1, False)):                                           # the ends, as drawn in their own plane
        R = Q[a] - Q[a].mean(0)
        _u, _s, W = np.linalg.svd(R, full_matrices=False)
        P = R @ W[:2].T
        ccw = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) > 0
        t = np.asarray(m3.triangulate([P if ccw else P[::-1]]), int).reshape(-1, 3)
        t = t if ccw else (n - 1 - t)[:, ::-1]
        T.append((t[:, ::-1] if turn else t) + a * n)
    T = np.concatenate(T)
    if np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), np.cross(V[T[:, 1]] - V.mean(0), V[T[:, 2]] - V.mean(0))).sum() < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, angle, node)


def cast(name, mat, f: Sd, h=.009, node="body", tol=1.0, even=None):
    """The body as a piece. ``h`` = the grid: about the smallest radius in it. ``even`` = 1 where its triangles must carry long lights (painted
    pieces), 2 … for black and grey ones, 0 not at all."""
    even = 0 if light() or not close() and mat != "body" and even != 1 else 3 if not close() else (1 if mat == "body" else 0 if mat == "castiron" else 2) if even is None else even
    k, t = FINE[DETAIL[0]]
    h = max(h * k, .02) if light() else h * k
    V, T = nets(f, h)
    M = m3.Manifold(m3.Mesh64(V, T.astype(np.uint64)))
    if M.status() == m3.Error.NoError:
        me = M.simplify(t * tol * (2 if even == 1 else 1 if mat == "body" else 1.7)).to_mesh64()
        V, T = np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int)
    if even:
        V, T = evened(f, V, T, min(2.0 if even == 1 else 1.5 + 1.25 * even, 4.0), 4 if even == 1 else 3, float(even))
    p = part(name, mat, V, T, 40, node)
    if not light():
        g, _v = _grad(f, p.V)
        n = np.linalg.norm(g, axis=1, keepdims=True)
        g = g / np.maximum(n, 1e-9)
        ok = (n[:, 0] > .7) & (np.einsum("ij,ij->i", g, p.N) > .60)
        p.N[ok] = g[ok]
    return p


# --------------------------------------------------------------------------------------------- plates
def _ring(P, d):
    """A closed outline moved ``d`` inwards, point by point."""
    a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
    a, b = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12), b / np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-12)
    na, nb = np.stack([-a[:, 1], a[:, 0]], 1), np.stack([-b[:, 1], b[:, 0]], 1)
    m = na + nb
    k = 1 + (na * nb).sum(1)
    return P + m / np.maximum(k, .35)[:, None] * d


def _ccw(o):
    P = np.asarray(o, float)[:, :2]
    P = P[np.linalg.norm(P - np.roll(P, 1, 0), axis=1) > 1e-6]
    return P[::-1] if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0 else P


def _fills(loops, r) -> bool:
    """Whether the triangles over the outlines moved ``r`` inwards cover no more than the outlines enclose."""
    Q = [_ring(P, r) if r else P for P in loops]
    area = lambda P: float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])) / 2                        # noqa: E731
    t = np.asarray(m3.triangulate(Q), int).reshape(-1, 3)
    P = np.concatenate(Q)
    u, v = P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]
    drawn = np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]).sum() / 2
    return drawn <= abs(sum(area(P) for P in loops)) * 1.03 + 1e-4 and drawn <= abs(sum(area(P) for P in Q)) * 1.08 + 1e-4


def slab(name, mat, outline, frame, w0, w1, r=.003, node="body", holes=(), seg=None, both=True, angle=42):
    """A plate cut to an outline (with holes), every edge round with ``r``; ``both`` False: only at w1."""
    if light():
        c = cross(outline).simplify(.006)
        return solid(name, mat, prism(c, frame, w0, w1), 40, node)
    seg = seg or (3 if close() else 1)
    r = min(r, (w1 - w0) * (.49 if both else .98))
    loops = [_ccw(outline)] + [_ccw(h)[::-1] for h in holes]
    if r > 0:                                                                          # a thin bent outline folds over itself where its edge is rounded: a smaller round, or none
        r = next((q for q in (r, r / 2, r / 4) if _fills(loops, q)), 0)
    if r <= 0 and not _fills(loops, 0):                                                # drawn over itself: only what it encloses
        q = cross(outline)
        for h in holes:
            q = q - cross(h)
        loops = [np.asarray(o, float) for o in q.simplify(.0002).to_polygons()] or loops
    if r <= 0:
        steps = [(0, w0), (0, w1)]
    else:
        a = np.linspace(0, math.pi / 2, seg + 1)
        top = [(r * (1 - math.cos(t)), w1 - r + r * math.sin(t)) for t in a]
        steps = ([(d, w0 + w1 - z) for d, z in top[::-1]] if both else [(0, w0)]) + top
    V, T, n, first, last = [], [], 0, [], []
    for P in loops:
        k = len(P)
        for q, (d, z) in enumerate(steps):
            R = _ring(P, d) if d else P
            V.append(np.concatenate([R, np.full((k, 1), z)], 1))
            if q:
                i = np.arange(k)
                j = (i + 1) % k
                a0, b0 = n + (q - 1) * k, n + q * k
                T += [np.stack([a0 + i, a0 + j, b0 + j], 1), np.stack([a0 + i, b0 + j, b0 + i], 1)]
        first.append((V[-len(steps)][:, :2], n)), last.append((V[-1][:, :2], n + (len(steps) - 1) * k))
        n += k * len(steps)
    for rings, turn in ((first, True), (last, False)):
        t = np.asarray(m3.triangulate([q for q, _s in rings]), int).reshape(-1, 3)
        at = np.concatenate([s + np.arange(len(q)) for q, s in rings])
        T.append(at[t][:, ::-1] if turn else at[t])
    V = np.concatenate(V) @ np.asarray(frame, float).T
    T = np.concatenate(T)
    if np.linalg.det(frame) < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, angle, node)


def sheet(name, mat, flat, frame, w0, w1, r=.003, node="body", seg=None):
    """``slab`` for an outline put together by cutting (``cross(a) - cross(b)``): its holes come along."""
    q = sorted(flat.simplify(.0003).to_polygons(), key=lambda a: -abs(cross(a).area()))
    big = [np.asarray(a) for a in q]
    return slab(name, mat, big[0], frame, w0, w1, r, node, holes=big[1:], seg=seg)


def plane(at, u, v):
    """A drawing plane anywhere: ``at`` = its zero, ``u`` / ``v`` = its axes -> (frame, at) for ``laid``."""
    u = unit(*u)
    w = unit(*np.cross(u, v))
    return np.stack([u, np.cross(w, u), w], 1), np.asarray(at, float)


def laid(p, where):
    """A piece drawn in the plane z = 0 of its own, laid into ``plane``."""
    return p.moved(where[0], where[1])


FLAT = np.eye(3)


# --------------------------------------------------------------------------------------------- outlines
def sym(right):
    """A closed outline from its right half (from the bottom to the top), mirrored."""
    r = [tuple(p) for p in right]
    return np.array(r + [(-y, z) for y, z in r[::-1] if y > 1e-6])


def grown(o, d):
    """An outline ``d`` larger (− smaller), its corners round; its largest piece."""
    c = cross(o).offset(d, m3.JoinType.Round, 2.0, 32).simplify(.0003).to_polygons()
    return np.asarray(max(c, key=lambda p: abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))))


def through(pts, step=.02, closed=False):
    """A smooth line through drawn points."""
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


def soft(pts, r, step=5.0):
    """A closed outline with corners that bend as a casting's do: from nothing, evenly up, evenly down again. ``r`` one number or one per corner, about the
    smallest radius. For ``ext``; a plate cut from sheet (``slab``) keeps ``rounded``."""
    pts = [np.asarray(p[:2], float) for p in pts]
    n, out = len(pts), []
    rs = [r] * n if np.isscalar(r) else list(r)
    u = np.linspace(0, 1, 201)
    for i, p in enumerate(pts):
        a, b = p - pts[i - 1], pts[(i + 1) % n] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        turn = math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)
        if rs[i] <= 0 or abs(turn) < 1e-3:
            out.append(p)
            continue
        q = turn * (3 * u * u - 2 * u ** 3)                                              # the way it goes, along the corner
        c = np.stack([np.cos(q), np.sin(q)], 1)
        c = np.concatenate([[[0, 0]], np.cumsum((c[1:] + c[:-1]) / 2, 0) / 200])
        leg = c[-1, 0] - c[-1, 1] / math.tan(turn)                                       # from its start to the drawn corner
        d = min(1.25 * rs[i] * math.tan(abs(turn) / 2), .499 * la, .499 * lb)
        k = max(4, int(math.ceil(math.degrees(abs(turn)) * 1.5 / step)))
        c = c[np.linspace(0, 200, k + 1).round().astype(int)] * d / leg
        out += list(p - a * d + c[:, :1] * a + c[:, 1:] * np.array([-a[1], a[0]]))
    return np.array(out)


def faired(pts, off=.003, step=.012, closed=False, bow=False):
    """The line through drawn points whose bend changes as evenly as can be; it may pass a point by up to ``off``. For every long line of a casting or a
    pressed skin (``through`` goes through each point exactly, and shows it). ``bow`` = it bends one way only: never a hollow before a corner."""
    P = np.asarray(pts, float)
    side = 0.0
    if bow:
        c = np.concatenate([P, P[:1]])
        side = 1.0 if np.sum(c[:-1, 0] * c[1:, 1] - c[1:, 0] * c[:-1, 1]) > 0 else -1.0
    if closed:
        P = np.concatenate([P, P[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = min(max(int(s[-1] / step), 24), 130)                                             # more only makes the sums slow: between two points it is a curve anyway
    h = s[-1] / n
    if closed:
        P, s, m = P[:-1], s[:-1], n
    else:
        m = n + 1
    A = np.zeros((len(P), m))
    i = np.minimum((s / h).astype(int), n - 1)
    t = s / h - i
    A[np.arange(len(P)), i] = 1 - t
    A[np.arange(len(P)), (i + 1) % m] += t
    if closed:
        D, B = np.eye(m), np.eye(m)
        for _ in range(3):
            D = np.roll(D, -1, 1) - D
        for _ in range(2):
            B = np.roll(B, -1, 1) - B
        w = np.ones(len(P))
    else:
        D, B = np.diff(np.eye(m), 3, axis=0), np.diff(np.eye(m), 2, axis=0)
        w = np.ones(len(P))
        w[[0, -1]] = 1e3                                                                 # its ends stay
    AA, AP, DD, O = (A * w[:, None] ** 2).T @ A, (A * w[:, None] ** 2).T @ P, D.T @ D, np.zeros((m, m))

    def solve(k):
        X = np.linalg.solve(AA + k * DD, AP)
        held = np.zeros(len(B), bool)
        for _ in range(12 if bow else 0):                                                # where it bends the other way it is held straight
            d = B @ X
            c = np.roll(X, -1, 0)[:len(B)] - X[:len(B)]
            c /= np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-12)
            q = np.stack([-c[:, 1], c[:, 0]], 1) * side
            more = np.einsum("ij,ij->i", d, q) < -1e-7
            if not (more & ~held).any():
                break
            held |= more
            G = [B[held] * q[held][:, c_:c_ + 1] for c_ in (0, 1)]
            M = np.block([[AA + k * DD, O], [O, AA + k * DD]])
            G = np.concatenate(G, 1)
            X = np.linalg.solve(M + 1e4 * k * G.T @ G, np.concatenate([AP[:, 0], AP[:, 1]])).reshape(2, -1).T
        return X
    lo, hi, best = -4.0, 8.0, None
    for _ in range(12):                                                                  # as stiff as the points allow
        mid = (lo + hi) / 2
        X = solve(10 ** mid)
        e = np.linalg.norm(A @ X - P, axis=1).max()
        lo, hi, best = (mid, hi, X) if e < off else (lo, mid, best if best is not None else X)
    return best


def arc(x, z, r, a0, a1, n=20):
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([x + r * np.cos(a), z + r * np.sin(a)], 1)


# --------------------------------------------------------------------------------------------- small things
def few(p):
    """Only at Close-up."""
    return ([p] if isinstance(p, Part) else list(p)) if close() else []


def seen(p):
    """Not at Traffic."""
    return [] if light() else [p] if isinstance(p, Part) else list(p)


def _turn(to):
    """The turn that puts z on ``to``."""
    w = unit(*to)
    u = unit(*np.cross([0, 1.0, 0] if abs(w[1]) < .9 else [1.0, 0, 0], w))
    return np.stack([u, np.cross(w, u), w], 1)


def bolt(at, to, d=.012, mat="zinc", washer=True, node="body"):
    """A hexagon head on its washer; ``d`` = the thread, ``to`` = the way it looks. Close-up and (large ones) Normal."""
    if light() or not close() and d < .015:
        return []
    a = np.radians(np.arange(0, 360, 60) + 13)
    hexa = np.stack([d * .96 * np.cos(a), d * .96 * np.sin(a)], 1)
    k = d * .68
    out = [slab("BOLT", mat, hexa, FLAT, d * .18 if washer else 0, d * .18 + k, d * .08, node, seg=1, both=False)]
    if washer and close():
        out.append(slab("BOLT", mat, circle(0, 0, d * 1.25, 14), FLAT, 0, d * .2, 0, node))
    return [p.moved(_turn(to), at) for p in out]


def pin(a, b, r, mat="worn", cap=1.35, node="body"):
    """A pin through its eyes with a greased head and a nipple at each end."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = unit(*(b - a))
    n = 24 if close() else 14
    out = [tube("PIN", mat, [a, b], r, n, node)]
    if not light():
        for p, s in ((a, -1), (b, 1)):
            e = revolve("PIN HEAD", "zinc", [(0, r * .30), (r * cap * .86, r * .30), (r * cap, r * .16), (r * cap, 0)], n, "z").moved(_turn(t * s), p, node=node)
            out.append(e)
            out += few(revolve("GREASE NIPPLE", "brass", [(0, .016), (.003, .015), (.0042, .010), (.0032, .007), (.005, .005), (.005, 0)], 8, "z").moved(_turn(t * s), p + t * s * r * .30, node=node))
    return out


def ram(name, a, b, r, stroke, node="body", rod_node=None, rod=.56, mat="blackpaint", eye=1.25, width=2.0, ports=(.10, .92), way=(0, 0, 1), across=(0, 1, 0)):
    """A hydraulic cylinder between the middles of its two pins, as long as they stand apart. ``stroke`` = its whole travel: the barrel is that long
    plus its ends, what is left over shows as bright rod. ``way`` = the side its hose ports are on, ``across`` = along its pins."""
    a, b, y = np.asarray(a, float), np.asarray(b, float), unit(*across)
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    R = np.stack([t, y, np.cross(t, y)], 1)
    rod_node = rod_node or node
    B = min(stroke + r * 2.6, L - r * 1.4)
    n = 28 if close() else 16
    X = lambda x: a + t * x                                                                                 # noqa: E731
    out = [tube(name, mat, [X(r * .9), X(B)], r, n, node), tube(name + " ROD", "chrome", [X(B - .01), X(L - r * .7)], r * rod, n, rod_node)]
    if light():
        return out
    out.append(revolve(name + " GLAND", mat, [(r * rod + .002, r * .24), (r * 1.02, r * .24), (r * 1.10, r * .16), (r * 1.10, -r * .55), (r, -r * .62)], n, "x", 35).moved(R @ np.diag([1, 1, 1.0]), X(B), node=node))
    out += few(revolve(name + " WIPER", "rubber", [(r * rod, r * .34), (r * rod + .006, r * .33), (r * rod + .009, r * .22)], n, "x").moved(R, X(B), node=node))
    for x, nd, q in ((0, node, 1), (L, rod_node, .9)):
        e = r * eye * q
        ear = np.concatenate([arc(0, 0, e, 60, 300, 24) if x == 0 else arc(0, 0, e, -120, 120, 24)])
        ear = np.concatenate([ear, [(r * 1.0, -r * .72), (r * 1.0, r * .72)] if x == 0 else [(-r * 1.0, r * rod), (-r * 1.0, -r * rod)]])
        w = r * width / 2
        out.append(slab(name + " EYE", mat, ear, np.stack([[1, 0, 0], [0, 0, 1], [0, 1, 0]], 1).astype(float), -w, w, .004, nd).moved(R, X(x), node=nd))
    side = unit(*(np.asarray(way, float) - (np.asarray(way, float) @ t) * t))
    for s in ports:
        p = X(r * 1.2 + (B - r * 2.0) * s)
        out += few([tube(name + " PORT", "zinc", [p + side * r * .9, p + side * (r + .022)], .013, 8, node), tube(name + " PORT", "zinc", [p + side * (r + .020), p + side * (r + .036)], .010, 6, node)])
    return out


def port(a, b, r, stroke, s, way=(0, 0, 1)):
    """Where a hose meets the port ``s`` of the ``ram`` with the same numbers."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    t = (b - a) / L
    B = min(stroke + r * 2.6, L - r * 1.4)
    way = np.asarray(way, float)
    side = unit(*(way - (way @ t) * t))
    return a + t * (r * 1.2 + (B - r * 2.0) * s) + side * (r + .034)


def hose(pts, r=.010, node="body", mat="hose", ends=True, spline=None):
    """A rubber hose through points, with its pressed ends."""
    P = [np.asarray(p, float) for p in pts]
    out = [tube("HOSE", mat, P, r, 10 if close() else 6, node, spline=spline or (6 if close() else 3))]
    if ends and close():
        for p, q in ((P[0], P[1]), (P[-1], P[-2])):
            t = unit(*(q - p))
            out += [tube("HOSE END", "zinc", [p - t * .004, p + t * .034], r * 1.28, 10, node), tube("HOSE END", "zinc", [p - t * .018, p - t * .002], r * 1.5, 6, node)]
    return out


def clip(at, to, along, n=2, r=.010, node="body"):
    """A clamp that holds ``n`` hoses side by side."""
    if not close():
        return []
    R = np.stack([unit(*along), unit(*np.cross(to, along)), unit(*to)], 1)
    w = n * r * 2.4 + .012
    return [rbox("HOSE CLIP", "plastic", (.024, w, r * 2.6), (0, 0, r), .003, 1).moved(R, at, node=node), rbox("HOSE CLIP", "zinc", (.018, .012, r * .7), (0, 0, r * 2.5), .002, 1).moved(R, at, node=node)]


def hinge(at, along, out_, long=.07, r=.008, leaf=.035, mat="blackpaint", node="body"):
    """A cover's or door's hinge: its pin along ``along``, a leaf to each side with two screws."""
    R = np.stack([unit(*np.cross(along, out_)), unit(*along), unit(*out_)], 1)
    ps = [tube("HINGE", mat, [(0, -long / 2, r * .8), (0, long / 2, r * .8)], r, 10)]
    if not light():
        ps += [rbox("HINGE", mat, (leaf, long * .92, .005), (s * (leaf / 2 + r * .4), 0, .0025), .0015, 1) for s in (1, -1)]
        for s in (1, -1):
            for q in (1, -1):
                ps += bolt((s * (leaf * .62 + r * .4), q * long * .28, .005), (0, 0, 1), .007, washer=False)
    return [p.moved(R, at, node=node) for p in ps]


_STROKES = {"J": [[(.58, 1), (.58, .2), (.4, 0), (.18, 0), (0, .18)]], "Q": [[(0, .2), (0, .8), (.2, 1), (.4, 1), (.6, .8), (.6, .2), (.4, 0), (.2, 0), (0, .2)], [(.36, .24), (.64, -.02)]], "Z": [[(0, 1), (.6, 1), (0, 0), (.6, 0)]],
            "0": [[(0, .2), (0, .8), (.2, 1), (.4, 1), (.6, .8), (.6, .2), (.4, 0), (.2, 0), (0, .2)]], "1": [[(.1, .75), (.35, 1), (.35, 0)]],
            "2": [[(0, .8), (.2, 1), (.4, 1), (.6, .8), (.6, .62), (0, 0), (.6, 0)]], "3": [[(0, 1), (.6, 1), (.28, .6), (.42, .6), (.6, .42), (.6, .18), (.42, 0), (.18, 0), (0, .16)]],
            "4": [[(.45, 0), (.45, 1), (0, .3), (.62, .3)]], "5": [[(.58, 1), (.06, 1), (.03, .56), (.4, .58), (.6, .4), (.6, .18), (.42, 0), (.18, 0), (0, .16)]],
            "6": [[(.5, 1), (.12, .6), (0, .3), (.1, .06), (.3, 0), (.5, .06), (.6, .3), (.5, .52), (.3, .58), (.1, .5)]], "7": [[(0, 1), (.6, 1), (.2, 0)]],
            "8": [[(.3, .55), (.08, .7), (.1, .92), (.3, 1), (.5, .92), (.52, .7), (.3, .55), (.04, .38), (.02, .12), (.2, 0), (.4, 0), (.58, .12), (.56, .38), (.3, .55)]],
            "F": [[(0, 0), (0, 1), (.55, 1)], [(0, .54), (.46, .54)]], "D": [[(0, 0), (0, 1), (.32, 1), (.6, .75), (.6, .25), (.32, 0), (0, 0)]], "T": [[(0, 1), (.64, 1)], [(.32, 1), (.32, 0)]],
            "H": [[(0, 0), (0, 1)], [(.6, 0), (.6, 1)], [(0, .52), (.6, .52)]], "R": [[(0, 0), (0, 1), (.4, 1), (.6, .84), (.6, .66), (.4, .5), (0, .5)], [(.34, .5), (.62, 0)]],
            "S": [[(.6, .84), (.4, 1), (.18, 1), (0, .84), (0, .68), (.6, .32), (.6, .16), (.42, 0), (.18, 0), (0, .16)]], "E": [[(.58, 1), (0, 1), (0, 0), (.58, 0)], [(0, .52), (.48, .52)]],
            "I": [[(.1, 0), (.1, 1)]], "N": [[(0, 0), (0, 1), (.6, 0), (.6, 1)]], "G": [[(.6, .84), (.4, 1), (.2, 1), (0, .8), (0, .2), (.2, 0), (.42, 0), (.6, .18), (.6, .46), (.34, .46)]],
            "A": [[(0, 0), (.32, 1), (.64, 0)], [(.1, .32), (.54, .32)]], "C": [[(.6, .84), (.4, 1), (.2, 1), (0, .8), (0, .2), (.2, 0), (.42, 0), (.6, .16)]], "L": [[(0, 1), (0, 0), (.54, 0)]],
            "X": [[(0, 0), (.6, 1)], [(0, 1), (.6, 0)]], "V": [[(0, 1), (.31, 0), (.62, 1)]], ".": [[(.08, 0), (.08, .02)]], "-": [[(.05, .45), (.42, .45)]], "/": [[(0, 0), (.45, 1)]], " ": [],
            "K": [[(0, 0), (0, 1)], [(.58, 1), (0, .42)], [(.2, .6), (.62, 0)]], "O": [[(0, .2), (0, .8), (.2, 1), (.4, 1), (.6, .8), (.6, .2), (.4, 0), (.2, 0), (0, .2)]], "U": [[(0, 1), (0, .2), (.2, 0), (.4, 0), (.6, .2), (.6, 1)]],
            "P": [[(0, 0), (0, 1), (.4, 1), (.6, .84), (.6, .64), (.4, .48), (0, .48)]], "M": [[(0, 0), (0, 1), (.36, .4), (.72, 1), (.72, 0)]], "B": [[(0, 0), (0, 1), (.4, 1), (.56, .86), (.56, .66), (.4, .53), (0, .53)], [(.4, .53), (.6, .38), (.6, .16), (.42, 0), (0, 0)]],
            "W": [[(0, 1), (.2, 0), (.4, .6), (.6, 0), (.8, 1)]], "Y": [[(0, 1), (.31, .5), (.62, 1)], [(.31, .5), (.31, 0)]], "9": [[(.1, 0), (.48, .4), (.6, .7), (.5, .94), (.3, 1), (.1, .94), (0, .7), (.1, .48), (.3, .42), (.5, .5)]]}


def _smooth(line, turn=72, n=4):
    """A drawn letter's line with its small turns made into curves; the sharp ones (F, 1) stay. -> (points, which of them are inside a curve)."""
    P = [np.array(q, float) for q in line]
    loop = np.allclose(P[0], P[-1]) and len(P) > 3
    k = len(P) - 1 if loop else len(P)
    out, soft = [], []
    for i in range(k):
        if not loop and i in (0, k - 1):
            out.append(P[i]), soft.append(False)
            continue
        a, b, c = P[(i - 1) % k], P[i], P[(i + 1) % k]
        u, v = unit(*(b - a)), unit(*(c - b))
        if math.degrees(math.acos(np.clip(u @ v, -1, 1))) > turn:
            out.append(b), soft.append(False)
            continue
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * (a + b) / 2 + 2 * t * (1 - t) * b + t ** 2 * (b + c) / 2), soft.append(True)
    if loop:
        out.append(out[0]), soft.append(soft[0])
    keep = [0] + [i for i in range(1, len(out)) if np.linalg.norm(out[i] - out[i - 1]) > 1e-6]
    return [out[i] for i in keep], [soft[i] for i in keep]


def letters(text, high, mat="white", weight=.16, out=.0012, slant=0.0, name="LETTERS"):
    """Letters and digits as thin pieces in the plane (u right, v up), standing ``out`` proud, the first one's corner at 0."""
    x, ps = 0.0, []
    if light():
        return []
    for ch in text.upper():
        cs = None
        for line in _STROKES.get(ch, []):
            P, soft = _smooth(line, n=2 if mat == "rubber" or not close() else 4)
            for i in range(len(P) - 1):
                a, b = P[i], P[i + 1]
                d = unit(*(b - a)) * weight / 2
                e, f = d * (0 if soft[i] else 1), d * (0 if soft[i + 1] else 1)
                q = m3.CrossSection([np.array([a - e + [d[1], -d[0]], b + f + [d[1], -d[0]], b + f - [d[1], -d[0]], a - e - [d[1], -d[0]]])])
                if soft[i]:
                    q = q + m3.CrossSection([a + circle(0, 0, weight / 2, 12)])
                cs = q if cs is None else cs + q
        if cs is not None and not cs.is_empty():
            M = cs.simplify(.012).scale((high, high)).extrude(out)
            me = M.to_mesh64()
            V = np.asarray(me.vert_properties)[:, :3].copy()
            V[:, 0] += V[:, 1] * slant + x
            T = np.asarray(me.tri_verts, int)
            up = V[T].mean(1)[:, 2] > out * .2
            V, T = weld(V, T[up], 1e-7)
            ps.append(part(name, mat, V, T, 30))
        x += high * ({"1": .52, "I": .32, ".": .28, " ": .5, "-": .6}.get(ch, .74) + weight)
    return [joined(ps)] if ps else []


def wide(text, high, weight=.16):
    return sum(high * ({"1": .52, "I": .32, ".": .28, " ": .5, "-": .6}.get(c, .74) + weight) for c in text) - high * .2


def sticker(kind, size, at=(0, 0)):
    """A sign as real machines carry them, in the plane (u, v): "warn" (triangle), "round" (no …), "load" (a capacity plate), "hook", "arrow"."""
    if light():
        return []
    x, y = at
    s = size
    t = lambda o, mat, a, b: slab("STICKER", mat, np.asarray(o) * s + [x, y], FLAT, a, b, 0)                      # noqa: E731
    if kind == "warn":
        return [t(rounded([(-.5, -.42), (.5, -.42), (0, .46)], .07, 3), "ink", 0, .0006), t(rounded([(-.39, -.355), (.39, -.355), (0, .33)], .04, 3), "signal", .0006, .0009),
                *few([t([(-.035, -.08), (.035, -.08), (.05, .16), (-.05, .16)], "ink", .0009, .0012), t(circle(0, -.17, .045, 10), "ink", .0009, .0012)])]
    if kind == "round":
        return [t(circle(0, 0, .5, 28), "lens_red", 0, .0006), t(circle(0, 0, .40, 28), "white", .0006, .0009), *few([t(circle(-.02, .14, .07, 10), "ink", .0009, .0012), t([(-.10, -.22), (.06, -.22), (.10, .06), (-.12, .06)], "ink", .0009, .0012)]),
                t(np.array([(-.40, -.045), (.40, -.045), (.40, .045), (-.40, .045)]) @ np.array([[.707, -.707], [.707, .707]]), "lens_red", .0012, .0015)]
    if kind == "load":
        out = [t(rounded([(-.5, -.36), (.5, -.36), (.5, .36), (-.5, .36)], .04, 3), "alu", 0, .0008), *few([t([(-.44, .20), (.44, .20), (.44, .30), (-.44, .30)], "ink", .0008, .0011)])]
        for k in range(4):
            out += few([t([(-.44, -.30 + .115 * k), (.05 + .09 * (k % 3), -.30 + .115 * k), (.05 + .09 * (k % 3), -.265 + .115 * k), (-.44, -.265 + .115 * k)], "ink", .0008, .0011)])
        return out
    if kind == "hook":
        return [t(rounded([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], .06, 3), "signal", 0, .0006), *few([t(arc(0, -.05, .26, -200, 60, 16).tolist() + arc(0, -.05, .16, 60, -200, 16).tolist(), "ink", .0006, .0009), t([(-.05, .15), (.05, .15), (.05, .40), (-.05, .40)], "ink", .0006, .0009)])]
    return [t([(-.5, -.12), (.1, -.12), (.1, -.3), (.5, 0), (.1, .3), (.1, .12), (-.5, .12)], "ink", 0, .0006)]


# --------------------------------------------------------------------------------------------- glass in rubber
def pane_in(name, outline, where=None, thick=.006, band=.022, rubber=.013, deep=.022, node="body", glass="pane", mat="seal", curve=None, out=1.0, fine=False):
    """A pane in its rubber, drawn in the plane (u, v), the outside at + ``out``: the rubber's profile stands round the opening's edge ``outline``, holds the
    glass ``band`` inside it. ``curve(u, v)`` = how far the pane is bent back there (metres); ``fine`` = the outline's own points, for tight corners."""
    o = _ccw(outline if fine else grown(outline, 0))
    ps = []
    inner = grown(o, -rubber * .5)
    c = cross(inner)
    if curve is None:
        q = c.to_polygons()
        T = np.asarray(m3.triangulate(q), int)
        V2 = np.concatenate(q)
        V = np.concatenate([V2, np.zeros((len(V2), 1))], 1)
    else:                                                                                        # an even net of points, so the bend is even
        k = 18 if close() else 8 if not light() else 3
        lo, hi = inner.min(0), inner.max(0)
        xs, zs = np.linspace(lo[0], hi[0], k + 1), np.linspace(lo[1], hi[1], k + 1)
        Vs, Ts, n = [], [], 0
        for a, b in zip(xs[:-1], xs[1:]):
            col = c ^ m3.CrossSection([[(a, lo[1] - 1), (b, lo[1] - 1), (b, hi[1] + 1), (a, hi[1] + 1)]])
            for d, e in zip(zs[:-1], zs[1:]):
                q = (col ^ m3.CrossSection([[(a - 1, d), (b + 1, d), (b + 1, e), (a - 1, e)]])).to_polygons()
                if q:
                    Ts.append(np.asarray(m3.triangulate(q), int) + n), Vs.append(np.concatenate(q))
                    n += len(Vs[-1])
        V = np.concatenate(Vs)
        V, T = weld(np.concatenate([V, np.zeros((len(V), 1))], 1), np.concatenate(Ts), 1e-6)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])[:, 2].sum()
    if n * out < 0:
        T = T[:, ::-1]
    ps.append(part(name + " GLASS", glass, V, T, 60, node))
    if not light():
        print_ = slab(name + " PRINT", "frit", inner, FLAT, -.0004, -.0002, 0, node, holes=[grown(o, -band - rubber * .6)])
        ps.append(print_)
    s = np.array([(rubber * .30, -deep * .5), (rubber * .30, deep * .18), (rubber * .12, deep * .30), (-rubber * .45, deep * .28), (-rubber, deep * .10), (-rubber, .001), (-rubber * .7, -.001), (-rubber * .7, -deep * .5)])
    s = s if close() else s[[0, 1, 3, 4, 7]]                                                    # its groove is seen only from close by
    ring = np.concatenate([o, np.zeros((len(o), 1))], 1)
    nrm = np.concatenate([_ring(o, -1.0) - o, np.zeros((len(o), 1))], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    if not light():
        ps.append(_rim(name + " SEAL", mat, ring, nrm, s * [1, out], node))
    if curve is not None:
        for p in ps:
            d = curve(p.V[:, 0], p.V[:, 1])
            e = 1e-3
            gu, gv = (curve(p.V[:, 0] + e, p.V[:, 1]) - curve(p.V[:, 0] - e, p.V[:, 1])) / (2 * e), (curve(p.V[:, 0], p.V[:, 1] + e) - curve(p.V[:, 0], p.V[:, 1] - e)) / (2 * e)
            p.V = p.V - np.stack([0 * d, 0 * d, d * out], 1)
            N = p.N + np.stack([gu * out * p.N[:, 2], gv * out * p.N[:, 2], 0 * d], 1)
            p.N = N / np.linalg.norm(N, axis=1, keepdims=True)
    return [laid(p, where) if where is not None else p for p in ps]


def _rim(name, mat, P, out_, section, node="body", angle=38):
    """A section [(out, up)] carried round a closed flat ring; ``out_`` = outwards at each point, up = z."""
    k, n = len(P), len(section)
    V = (P[:, None] + section[None, :, :1] * out_[:, None] + section[None, :, 1:] * np.array([0, 0, 1.0])).reshape(-1, 3)
    i, T = np.arange(n), []
    j = (i + 1) % n
    for q in range(k):
        a, b = q * n, ((q + 1) % k) * n
        T += [np.stack([a + i, b + i, b + j], 1), np.stack([a + i, b + j, a + j], 1)]
    T = np.concatenate(T)
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if np.einsum("ij,ij->i", V[T[:, 0]], c).sum() < 0:
        T = T[:, ::-1]
    return part(name, mat, V, T, angle, node)


def seal(name, outline, where, w=.010, up=.008, mat="seal", node="body"):
    """A strip of rubber round an outline (a door's edge)."""
    if light():
        return []
    o = _ccw(outline)
    ring = np.concatenate([o, np.zeros((len(o), 1))], 1)
    nrm = np.concatenate([_ring(o, -1.0) - o, np.zeros((len(o), 1))], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    s = np.array([(0, 0), (w, 0), (w, up * .6), (w * .5, up), (0, up * .6)])
    return [laid(_rim(name, mat, ring, nrm, s, node), where)]


# --------------------------------------------------------------------------------------------- tyres
def _wrapped(p, R, crown):
    """A piece drawn flat (u = along the tread, v = across, w = up) laid round a tyre; ``crown(v)`` = how far the tread falls there."""
    e = 1e-3
    a, r = p.V[:, 0] / R, R - crown(p.V[:, 1]) + p.V[:, 2]
    c, s = np.cos(a), np.sin(a)
    V = np.stack([r * c, p.V[:, 1], r * s], 1)
    g = (crown(p.V[:, 1] + e) - crown(p.V[:, 1] - e)) / (2 * e)
    n = p.N
    ny, nr = n[:, 1] + 0 * g, n[:, 2]
    ny = ny + g * nr
    N = np.stack([nr * c - n[:, 0] * s, ny, nr * s + n[:, 0] * c], 1)
    return Part(p.name, p.mat, V, p.T[:, ::-1], N / np.linalg.norm(N, axis=1, keepdims=True), p.node)                      # (u, v, w) -> (round, across, out) turns the other way


def tyre(R, w, rim, blocks, count, deep=.014, sidewall=1.0, crown=.05, text="", n=None, mat="solid_rubber", bulge=.0):
    """A tyre: a carcass with round side walls and bead, ``count`` times the outlines ``blocks`` [(points (0 … 1 round the tread, −1 … 1 across), base widening)] on it."""
    H, b = R - rim, w / 2
    n = n or {"close": 60, "near": 40, "light": 12}[DETAIL[0]]
    fall = lambda v: crown * b * (np.abs(v) / b) ** 2.6                                                             # noqa: E731
    r0 = R - deep
    side = [(rim - .006, b * .70), (rim + .004, b * .80), (rim + .016, b * .85), (rim + .030, b * .865), (rim + .038, b * .90), (rim + .28 * H, b * (.965 + bulge)), (rim + .46 * H, b * (1.0 + bulge)),
            (rim + .62 * H, b * (.99 + bulge)), (rim + .635 * H, b * (1.0 + bulge)), (rim + .665 * H, b * (1.0 + bulge)), (rim + .68 * H, b * (.985 + bulge)), (rim + .82 * H, b * .955)]
    tread = [(r0 - fall(v) - (.010 if v == .93 * b else 0), v) for v in (np.array([.93, .84, .6, .3, 0]) * b)]
    half_ = [(r, y) for r, y in side if r < tread[0][0]] + [(float(r), float(v)) for r, v in tread]
    back = [half_[0], (rim + .030, b * .87), (rim + .46 * H, b), half_[-6], half_[-5], half_[-3]]                       # nobody looks at its inner side
    prof = [(r, -y) for r, y in back] + half_[::-1]
    if light():
        half_ = [(rim, b * .8), (rim + .45 * H, b), (R - .02, b * .92), (R - .004, b * .6)]
        prof = [(r, -y) for r, y in half_] + half_[::-1]
    t = _revolved("TYRE", mat, prof, n, 50)
    if light():
        return [t]
    P = 2 * math.pi * R / count
    ps = []
    for o, _k in blocks:
        q = rounded([(u * P, v * b) for u, v in o], .004, 2)
        if len(o) > 6:                                                                                             # a long lug needs points to bend round
            q = np.asarray(o, float) * [P, b]
        s = slab("TYRE BLOCK", mat, q, FLAT, -.012, deep, .003, seg=1, both=False, angle=35)
        ps.append(_wrapped(s, R - deep, fall))
    one = joined(ps)
    out = [t, _around(one, count)]
    if text and close():
        for ph in (0,):
            for p in letters(text, H * .15, "rubber", .2, .0015, name="TYRE LETTERS"):
                rr = rim + .52 * H
                a, r = ph + math.pi / 2 + (p.V[:, 0] - wide(text, H * .15) / 2) / rr, rr + p.V[:, 1]
                V = np.stack([r * np.cos(a), b * (1 + bulge) * 1.0 + p.V[:, 2] - .001, r * np.sin(a)], 1)
                out.append(part("TYRE LETTERS", mat, V, p.T, 30))
                if np.einsum("ij,ij->", out[-1].N, [[0, 1, 0]] * len(out[-1].N)) < 0:
                    out[-1].T, out[-1].N = out[-1].T[:, ::-1], -out[-1].N
    return out


def _revolved(name, mat, prof, n, angle=40):
    """``revolve`` with as many sides as asked, facing out."""
    P = np.asarray(prof, float)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = np.stack([np.outer(P[:, 0], np.cos(a)), np.repeat(P[:, 1:2], n, 1), np.outer(P[:, 0], np.sin(a))], 2).reshape(-1, 3)
    i = np.arange(n)
    j = (i + 1) % n
    T = np.concatenate([q for k in range(len(P) - 1) for q in (np.stack([k * n + i, k * n + n + i, k * n + n + j], 1), np.stack([k * n + i, k * n + n + j, k * n + j], 1))])
    V, T = weld(V, T, 1e-7)
    p = part(name, mat, V, T, angle)
    c = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
    if np.einsum("ij,ij->i", p.V[p.T[:, 0]], c).sum() < 0:
        p.T, p.N = p.T[:, ::-1], -p.N
    return p


def turned(name, mat, prof, n=48, angle=32):
    """A turned part about y, facing out, as round as asked: [(radius, y)] closed by itself."""
    n = n if close() else max(16, n // 2) if not light() else min(n, 10)
    return _revolved(name, mat, list(prof) + [prof[0]], n, angle)


def _around(p, count, phase=0.0):
    a = phase + 2 * math.pi * np.arange(count) / count
    return joined([p.moved([[c, 0, -s], [0, 1, 0], [s, 0, c]]) for c, s in zip(np.cos(a), np.sin(a))])


def around(ps, count, phase=0.0):
    """Small parts set round a wheel's axle (y)."""
    return [_around(p, count, phase) for p in ps]


# --------------------------------------------------------------------------------------------- chains
def leaf_chain(name, path, pitch=.0191, wide_=.034, high=.018, node="body", up=(1, 0, 0), mat="chain"):
    """A forklift's leaf chain along points: plates side by side as four bands, their pins across them. ``up`` = across its thin side."""
    P = np.asarray(path, float)
    U = np.broadcast_to(np.asarray(up, float), P.shape)
    h, w = high / 2, wide_ / 2
    band = lambda a, b, Q=P, O=U: bar(name, mat, Q, [(-h, a), (h, a), (h, b), (-h, b)], O, node)                                        # noqa: E731
    if not close():
        return [band(-w, w) if not light() or len(P) < 4 else band(-w, w, P[[0, -1]], U[[0, -1]])]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    s = np.linspace(0, L[-1], max(2, int(round(L[-1] / pitch / 2))) + 1)[1:-1]
    at = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1)
    out = [band(w * (q / 2 - 1) + .001, w * (q / 2 - .5) - .001) for q in range(4)]
    t = np.gradient(P, axis=0)
    y = np.cross(t, U)
    y = np.stack([np.interp(s, L, y[:, i] / np.linalg.norm(y, axis=1)) for i in range(3)], 1)
    y /= np.linalg.norm(y, axis=1, keepdims=True)
    return out + [tube(name + " PIN", "zinc", [a - q * w * 1.08, a + q * w * 1.08], h * .50, 4, node) for a, q in zip(at, y)]


def work_lamp(m, name, at, to, size=(.13, .105, .055), kind="work", function="", bow=True, base=(0, 0, -1), lens="led", node="body"):
    """A square work lamp of today: a ribbed cast housing, a bezel, a deep reflector with its rows of LEDs, a glass; on a steel bow."""
    w, h, d = size
    to = unit(*to)
    R = np.stack([to, unit(*np.cross([0, 0, 1.0], to)), np.zeros(3)], 1)
    R[:, 2] = np.cross(R[:, 0], R[:, 1])
    o = rect(-w / 2, -h / 2, w / 2, h / 2, .018, 4)
    i_ = rect(-w / 2 + .010, -h / 2 + .010, w / 2 - .010, h / 2 - .010, .010, 3)
    ps = []
    if light():
        ps.append(rbox("WORK LAMP", "blackpaint", (d, w, h), (-d / 2, 0, 0), 0, 0))
        ps.append(tagged(rbox("WORK LAMP", "lens_white", (.004, w * .86, h * .84), (.001, 0, 0), 0, 0), name, "face"))
    else:
        ps.append(slab("WORK LAMP", "blackpaint", o, FRONT, -.018, 0, .004, holes=[i_]))
        ps.append(slab("WORK LAMP", "blackpaint", grown(o, -.004), FRONT, -d, -.017, .008))
        ps += few([slab("WORK LAMP RIB", "blackpaint", rect(-w / 2 + .012, z - .002, w / 2 - .012, z + .002, 0, 1), FRONT, -d - .010, -d + .004, .001, seg=1, both=False) for z in np.linspace(-h * .36, h * .36, 5)])
        ps.append(slab("WORK LAMP", "reflector", grown(i_, .001), FRONT, -.016, -.0155, 0))
        nx, nz = (3 if w < .128 else 4, 2) if w > h * 1.15 else (3, 3)
        for y in np.linspace(-1, 1, nx) * (w / 2 - .028):
            for z in np.linspace(-1, 1, nz) * (h / 2 - .028):
                r = .0135
                ps.append(revolve("WORK LAMP CUP", "chrome", [(.004, -.0148), (r * .62, -.0115), (r * .86, -.007), (r, -.002), (r + .0015, -.0025), (r + .001, -.0152)], 8 if close() else 6, "x", 60).moved(t=(0, y, z)))
                ps.append(tagged(slab("WORK LAMP", "led", circle(y, z, .0042, 6), FRONT, -.0150, -.0135, 0), name, "source"))
        ps.append(tagged(slab("WORK LAMP GLASS", "clear", i_, FRONT, -.002, -.001, 0), name, "lens"))
        if bow:
            hw = w / 2 + .006
            lo = -h / 2 - .022
            b = [(-d * .45, -hw, 0), (-d * .45, -hw, lo), (-d * .45, hw, lo), (-d * .45, hw, 0)]
            ps.append(tube("WORK LAMP BOW", "blackpaint", bent(b, .014, 4), .0045, 8))
            ps += bolt((-d * .45, -hw - .003, 0), (0, -1, 0), .009) + bolt((-d * .45, hw + .003, 0), (0, 1, 0), .009)
    m.parts += [p.moved(R, at, node=node) for p in ps]
    m.lamps.append(Lamp(name, kind, tuple(np.asarray(at, float).tolist()), tuple(to.tolist()), w * .85, h * .85, function=function))


# --------------------------------------------------------------------------------------------- the machine
@dataclass
class MachineModel:
    """A machine at one level and one pose. What ``core/vehicles`` asks of every vehicle's shape (``kit.Model``), and the plain sizes of its hinges."""
    parts: list
    lamps: list = field(default_factory=list)
    axles: list = field(default_factory=list)
    doors: dict = field(default_factory=dict)
    boxes: list = field(default_factory=list)
    logo: list = field(default_factory=list)
    steer: tuple = ()
    skin: object = None
    warp: object = None
    pivots: dict = field(default_factory=dict)             # part that moves -> (place, axis, lowest, highest, unit)


@dataclass(frozen=True)
class MachineType:
    """One look: ``make(m, pose)`` fills the machine; ``pose`` = {"lift": 0 … 1, …}, ``poses`` = what a new one stands at."""
    id: str
    title: str
    make: object
    size: object                                            # size(pose) -> spec.Size
    colour: str = "RAL 3020"
    poses: tuple = ()


def looks() -> dict:
    """Every look there is, by its id: the files of ``machine_looks`` with a line ``LOOK =``."""
    out = {}
    for q in pkgutil.iter_modules(_looks.__path__):
        got = getattr(importlib.import_module(f"{_looks.__name__}.{q.name}"), "LOOK", None)
        if got is not None:
            out[got.id] = got
    return out


BEHIND = ("STICKER", "BOLT", "LETTERS", "HOSE CLIP", "GREASE NIPPLE", "TYRE LETTERS")


def machine(id_: str, level: str = "close", **pose) -> MachineModel:
    """The machine ``id_`` at a level ("close", "near", "light") and a pose."""
    look = looks()[id_]
    was, DETAIL[0] = DETAIL[0], level
    try:
        with at_level("light" if level == "light" else "near"), flats_keep():
            m = MachineModel([])
            look.make(m, {**dict(look.poses), **pose})
            m.parts = [p for p in m.parts if p is not None and len(p.T)]
            m.parts = fewer(m.parts, {"close": CLOSE, "near": NEAR, "light": LIGHT}[level])
            return m
    finally:
        DETAIL[0] = was


KEEP = ("CHAIN", "GLASS", "PRINT", "SEAL", "LETTERS", "STICKER", "BOLT", "RAIL")
SKIN = ("COUNTERWEIGHT", "COVER", "GUARD", "DOOR", "FENDER", "HOOD", "SEAT", "MIRROR", "TYRE", "RIM", "BODY", "CAB", "BOOM", "FORK")           # what one looks at: thinned last


FIRST = ("COUNTERWEIGHT", "COVER", "GUARD", "HOOD", "SILL", "FENDER", "SEAT", "BOOM")                                             # large and near the eye: thinned only when nothing else is left


def fewer(parts, limit, floor=0, *, keep=()):
    """Thin what has the most triangles until the whole is within the limit: small and hidden things first, then doors and wheels, the large skins last.
    What has less than ``floor`` triangles stays as it is (0 = by the limit of a whole machine; a single piece of one says it).
    Parts named in ``keep`` retain their full shape even when larger than the floor."""
    n = triangles(parts)
    floor = floor or (160 if limit > 90000 else 60 if limit > 9000 else 40)
    rank = lambda p: 2 if p.mat == "body" or any(w in p.name for w in FIRST) else 1 if any(w in p.name for w in SKIN) else 0          # noqa: E731
    for most, least in ((0, .60), (0, .60), (1, .60), (1, .60), (1, .60), (2, .60), (2, .60), (2, .60), (2, .30), (2, .30)):
        if n <= limit:
            break
        can = [p for p in parts if len(p.T) >= floor and p.name not in keep and not any(w in p.name for w in KEEP) and rank(p) <= most]
        c = triangles(can)
        f = max(least, 1 - (n - limit) * 1.06 / max(c, 1))
        ids = {id(p) for p in can}
        parts = [thinned(p, f) if id(p) in ids else p for p in parts]
        n = triangles(parts)
    return parts


def both(ps, node=None):
    """Pieces of the left side and their mirror images."""
    ps = [ps] if isinstance(ps, Part) else list(ps)
    return ps + [p.mirrored(node=node) for p in ps]


def turned_about(ps, at, axis, deg, node=None):
    """Pieces turned about a line (Rodrigues)."""
    k, a = unit(*axis), math.radians(deg)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    at = np.asarray(at, float)
    return [p.moved(R, at - R @ at, node=node) for p in ps]
