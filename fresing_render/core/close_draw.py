"""What Close-up forms are drawn with (task 0860d, the rule: ``tasks/0918-close-up-for-what-stands-beside.md``). Pure
Python and numpy, no Blender; ``blender/close_mesh.py`` makes the mesh and the looks.

A ``Form`` collects pieces. Every piece is a body of its own with a thickness and rounded edges, and brings along what a look
needs from close by:

=========  =================================================================================================================
normals    exact ones for boxes and turned pieces, so a flat sheet stays flat right up to its rounded edge
``edge``   1 at an edge, 0 a few mm inside: where paint chips and dirt stays
``place``  the piece's own coordinates (m), x along its length, another corner of the pattern for every piece: no two boards
           have the same grain, and grain and brush marks run along the piece
``piece``  a number 0 … 1 of its own
=========  =================================================================================================================

Metres. ``with form.at(matrix):`` draws in a frame of its own; ``front(x, y, z)`` is the frame of a thing on a front that
looks to −y: x to the right, y up, z out to the person.
"""

from __future__ import annotations

import contextlib
import functools
import math
import random

import numpy as np

UP = (0.0, 0.0, 1.0)


# ------------------------------------------------------------------------------------------------------------ frames

def move(x=0.0, y=0.0, z=0.0, rot=0.0) -> np.ndarray:
    """Moved, and turned ``rot`` (radians) round z."""
    c, s = math.cos(rot), math.sin(rot)
    return np.array(((c, -s, 0, x), (s, c, 0, y), (0, 0, 1, z), (0, 0, 0, 1)), float)


def turn(axis: str, a: float) -> np.ndarray:
    c, s, m = math.cos(a), math.sin(a), np.eye(4)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return m


def front(x=0.0, y=0.0, z=0.0) -> np.ndarray:
    return np.array(((1, 0, 0, x), (0, 0, -1, y), (0, 1, 0, z), (0, 0, 0, 1)), float)


def back(x=0.0, y=0.0, z=0.0) -> np.ndarray:
    """The frame of a thing on a face that looks to +y."""
    return np.array(((-1, 0, 0, x), (0, 0, 1, y), (0, 1, 0, z), (0, 0, 0, 1)), float)


def right(x=0.0, y=0.0, z=0.0) -> np.ndarray:
    """The frame of a thing on a face that looks to +x."""
    return np.array(((0, 0, 1, x), (1, 0, 0, y), (0, 1, 0, z), (0, 0, 0, 1)), float)


def along(p0, p1, up=UP) -> np.ndarray:
    """A frame at ``p0`` whose z runs to ``p1``, its y as far up as it can."""
    p0, d = np.asarray(p0, float), np.asarray(p1, float) - np.asarray(p0, float)
    d = d / max(1e-12, np.linalg.norm(d))
    u = np.asarray(up, float)
    if abs(d @ u) > 0.95:
        u = np.array((1.0, 0.0, 0.0)) if abs(d[0]) < 0.9 else np.array((0.0, 1.0, 0.0))
    x = np.cross(u, d)
    x /= np.linalg.norm(x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(d, x), d, p0
    return m


def circle(r: float, n: int, start: float = 0.0, ry: float | None = None) -> np.ndarray:
    a = start + np.arange(n) * 2 * math.pi / n
    return np.stack([r * np.cos(a), (r if ry is None else ry) * np.sin(a)], 1)


def arc(cx, cy, r, a0, a1, n) -> list:
    """Points on an arc, degrees."""
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


def oblong(w: float, h: float, r: float, n: int = 4) -> np.ndarray:
    """A rounded rectangle round 0, counter-clockwise."""
    r = min(r, w / 2 - 1e-6, h / 2 - 1e-6)
    out = []
    for sx, sy, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        out += arc(sx * (w / 2 - r), sy * (h / 2 - r), r, a, a + 90, max(2, n))
    return np.array(out)


def noise1(rng, n: int, amp: float, rough: int = 4) -> np.ndarray:
    """A soft random line of ``n`` points, about −amp … amp."""
    x, out = np.linspace(0, 1, n), np.zeros(n)
    for k in range(1, rough + 1):
        out += np.sin(x * 2 * math.pi * k * rng.uniform(0.7, 1.3) + rng.uniform(0, 6.3)) / k
    return out * amp / 1.6


# -------------------------------------------------------------------------------------------------------------- boxes

@functools.lru_cache(maxsize=None)
def _box_faces(m: int) -> tuple:
    """The six faces of a box as grids of ``m`` x ``m`` points: (faces, for the three axes the point's place in the list of stops)."""
    i, j = np.meshgrid(np.arange(m), np.arange(m), indexing="ij")
    i, j, lo, hi = i.ravel(), j.ravel(), np.zeros(m * m, int), np.full(m * m, m - 1)
    idx, faces = [], []
    a = (np.arange(m - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    q = np.stack([a, a + m, a + m + 1, a + 1], 1)                          # turns i -> j: outwards when i x j is the way out
    for k, (x, y, z, flip) in enumerate(((hi, i, j, 0), (lo, i, j, 1), (i, hi, j, 1), (i, lo, j, 0), (i, j, hi, 0), (i, j, lo, 1))):
        idx.append(np.stack([x, y, z], 1))
        faces.append((q[:, ::-1] if flip else q) + k * m * m)
    return np.concatenate(faces), np.concatenate(idx)


def _stops(h: float, r: float, n: int, w: float) -> tuple:
    """Along half a side: from the corner inwards – ``n`` steps round the edge, its end, and ``w`` further in."""
    a = [h - r + r * math.tan(math.pi / 4 * (1 - k / n)) for k in range(n)] + [h - r]
    e = [1.0] * (n + 1)
    if w > 0:
        a.append(max(h - r - w, (h - r) * 0.55))
        e.append(0.0)
    return np.array([-v for v in a] + a[::-1]), np.array(e + e[::-1])


class Form:
    def __init__(self, seed: int = 0):
        self.rng = random.Random(seed)
        self.v, self.n, self.e, self.c, self.p, self.f, self.m, self.mats = [], [], [], [], [], [], [], []
        self.count, self.M = 0, np.eye(4)

    # ---------------------------------------------------------------------------------------------------- the frame
    @contextlib.contextmanager
    def at(self, m):
        old = self.M
        self.M = old @ m
        try:
            yield self
        finally:
            self.M = old

    # --------------------------------------------------------------------------------------------------- raw pieces
    def add(self, mat: str, V, N, faces, edge=None, place=None):
        """Points with their normals; ``faces``: arrays (k, corners) or a list of point lists."""
        V, N = np.asarray(V, float), np.asarray(N, float)
        if mat not in self.mats:
            self.mats.append(mat)
        k, off = self.mats.index(mat), np.array([self.rng.uniform(-40, 40) for _ in range(3)])
        P = V if place is None else np.asarray(place, float)
        R = self.M[:3, :3]
        self.v.append(V @ R.T + self.M[:3, 3])
        self.n.append(N @ np.linalg.inv(R))
        self.e.append(np.zeros(len(V)) if edge is None else np.asarray(edge, float))
        self.c.append(P + off)
        self.p.append(np.full(len(V), self.rng.random()))
        mirror = np.linalg.det(R) < 0
        for q in faces if isinstance(faces, (list, tuple)) else [faces]:
            q = np.asarray(q, np.int64)
            q = q.reshape(1, -1) if q.ndim == 1 else q
            if len(q):
                self.f.append((q[:, ::-1] if mirror else q) + self.count)
                self.m.append(np.full(len(q), k, np.int32))
        self.count += len(V)

    def mesh(self, mat, V, faces, sharp=40.0, edge=None, place=None):
        """Any mesh: its normals are worked out, faces that meet at more than ``sharp`` degrees keep their edge."""
        V = np.asarray(V, float)
        quads = [np.asarray(q, np.int64).reshape(-1, len(q[0]) if np.ndim(q) > 1 else len(q)) for q in (faces if isinstance(faces, list) else [faces])]
        fn, owner, corner = [], [], []
        base = 0
        for q in quads:
            p = V[q]
            nx = np.zeros((len(q), 3))
            for i in range(1, q.shape[1] - 1):
                nx += np.cross(p[:, i] - p[:, 0], p[:, i + 1] - p[:, 0])
            fn.append(nx / 2)
            owner.append(np.repeat(np.arange(base, base + len(q)), q.shape[1]))
            corner.append(q.ravel())
            base += len(q)
        fn, owner, corner = np.concatenate(fn), np.concatenate(owner), np.concatenate(corner)
        size = np.maximum(np.linalg.norm(fn, axis=1), 1e-20)
        unit = fn / size[:, None]
        # every corner: the sum over the faces round its point that lie within ``sharp`` of its own
        order = np.argsort(corner, kind="stable")
        c, o = corner[order], owner[order]
        start = np.r_[0, np.flatnonzero(np.diff(c)) + 1, len(c)]
        cn, lim = np.zeros((len(corner), 3)), math.cos(math.radians(sharp))
        run = np.diff(start)
        for d in np.unique(run):
            s = start[:-1][run == d]
            ix = s[:, None] + np.arange(d)[None]
            u, w = unit[o[ix]], fn[o[ix]]
            near = np.einsum("aik,ajk->aij", u, u) >= lim
            cn[order[ix]] = np.einsum("aij,ajk->aik", near, w)
        cn /= np.maximum(np.linalg.norm(cn, axis=1), 1e-20)[:, None]
        out, at = [], 0
        for q in quads:
            out.append(np.arange(at, at + q.size).reshape(q.shape))
            at += q.size
        self.add(mat, V[corner], cn, out, None if edge is None else np.asarray(edge, float)[corner],
                 None if place is None else np.asarray(place, float)[corner])

    # ------------------------------------------------------------------------------------------------------- bodies
    def box(self, mat, x, y, z, sx, sy, sz, r=0.0015, n=2, rot=0.0, wear=0.006, mid=False):
        """A box standing on z (``mid``: its middle there), centred on x, y; edges with a real radius."""
        h = np.array((sx, sy, sz), float) / 2
        if h.min() <= 0:
            return
        r = float(min(r, h.min() * 0.98))
        if h.min() * 2 < 0.004:
            n, wear = 1, 0.0
        st = [_stops(a, r, n, wear) for a in h]
        faces, idx = _box_faces(len(st[0][0]))
        P = np.stack([st[k][0][idx[:, k]] for k in range(3)], 1)
        inner = np.clip(P, -(h - r), h - r)
        d = P - inner
        N = d / np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]
        V = inner + r * N
        E = np.sort(np.stack([st[k][1][idx[:, k]] for k in range(3)], 1), 1)[:, 1]     # (the face's own axis is always 1)
        if wear <= 0:                                                    # (no line further in: it would be all edge)
            E = E * 0.2
        long = np.argsort(-h, kind="stable")
        with self.at(move(x, y, z if mid else z + h[2], rot)):
            self.add(mat, V, N, faces, E, V[:, long])

    def bar(self, mat, p0, p1, w, h, r=0.0015, n=2, up=UP, wear=0.006, tw=0.0):
        """A square bar from p0 to p1: ``w`` sideways, ``h`` upwards."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ln = float(np.linalg.norm(p1 - p0))
        if ln < 1e-6:
            return
        with self.at(along(p0, p1, up) @ turn("z", tw)):
            self.box(mat, 0, 0, 0, w, h, ln, r, n, 0.0, wear)

    def lathe(self, mat, prof, seg=24, p0=(0, 0, 0), p1=(0, 0, 1), sharp=32.0, flute=None, a0=0.0, a1=360.0, edge=True):
        """A turned piece: ``prof`` = [(radius, height)] from p0 upwards, the outside on the right when it goes up.
        ``flute`` = f(angles, height) -> factors on the radius."""
        prof = np.asarray(prof, float)
        seg = max(3, int(seg))
        whole = abs(a1 - a0) >= 359.99
        ang = np.radians(a0 + (a1 - a0) * np.arange(seg if whole else seg + 1) / seg)
        d = np.diff(prof, axis=0)
        keep = np.linalg.norm(d, axis=1) > 1e-9
        prof, d = prof[np.r_[True, keep]], d[keep]
        if not len(d):
            return
        nn = np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
        ln = np.linalg.norm(d, axis=1)
        rows, cn, ed, strips = [], [], [], []
        lim = math.cos(math.radians(sharp))
        for i in range(len(d)):                                          # each strip its two rings; soft ends share the normal
            a = nn[i - 1] * ln[i - 1] + nn[i] * ln[i] if i and nn[i - 1] @ nn[i] > lim else nn[i]
            b = nn[i + 1] * ln[i + 1] + nn[i] * ln[i] if i + 1 < len(d) and nn[i + 1] @ nn[i] > lim else nn[i]
            rows += [prof[i], prof[i + 1]]
            cn += [a / np.linalg.norm(a), b / np.linalg.norm(b)]
            q = 1.0 if edge and ln[i] < 0.004 else 0.0
            ed += [q, q]
            strips.append(2 * i)
        rows, cn, m = np.array(rows), np.array(cn), len(ang)
        c, s = np.cos(ang), np.sin(ang)
        rad = np.repeat(rows[:, :1], m, 1)
        if flute is not None:
            rad = rad * np.stack([np.broadcast_to(flute(ang, z), ang.shape) for z in rows[:, 1]])
        V = np.stack([rad * c, rad * s, np.repeat(rows[:, 1:], m, 1)], 2).reshape(-1, 3)
        N = np.stack([cn[:, :1] * c, cn[:, :1] * s, np.repeat(cn[:, 1:], m, 1)], 2).reshape(-1, 3)
        k = np.arange(m if whole else m - 1)
        nx = (k + 1) % m
        F = np.concatenate([np.stack([t * m + k, t * m + nx, (t + 1) * m + nx, (t + 1) * m + k], 1) for t in strips])
        C = np.stack([np.repeat(rows[:, 1:], m, 1).ravel(), (np.repeat(ang[None], len(rows), 0) * max(prof[:, 0])).ravel(), rad.ravel()], 1)
        flat = np.repeat(np.repeat(np.abs(nn[:, 1]) > 0.9, 2), m)         # a lid: seen from above, not wound round its middle
        C[flat] = V[flat]
        with self.at(along(p0, p1)):
            if flute is not None:
                self.mesh(mat, V, F, 50.0, np.repeat(ed, m), C)
            else:
                self.add(mat, V, N, F, np.repeat(ed, m), C)

    def rod(self, mat, p0, p1, r, seg=20, ch=None, ri=0.0, inside=None):
        """A round bar with broken edges; ``ri``: a tube."""
        ln = float(np.linalg.norm(np.asarray(p1, float) - np.asarray(p0, float)))
        ch = min(r * 0.12, 0.0015, ln * 0.2) if ch is None else ch
        if ri <= 0:
            self.lathe(mat, [(0, 0), (r - ch, 0), (r, ch), (r, ln - ch), (r - ch, ln), (0, ln)], seg, p0, p1)
            return
        t = min(ch, (r - ri) * 0.4)
        self.lathe(mat, [(ri, 0), (r - t, 0), (r, t), (r, ln - t), (r - t, ln), (ri, ln)], seg, p0, p1)
        self.lathe(inside or mat, [(ri, ln), (ri, 0)], seg, p0, p1, edge=False)

    def ball(self, mat, c, r, seg=16, squash=1.0):
        a = np.linspace(-90, 90, max(5, seg // 2 + 1))
        c = np.asarray(c, float)
        self.lathe(mat, [(r * math.cos(math.radians(q)), r * squash * math.sin(math.radians(q))) for q in a], seg, c, c + UP, 60, edge=False)

    def sweep(self, mat, path, sec, up=UP, closed=False, caps=True, sharp=40.0, scale=None):
        """A section (points x sideways, y upwards, counter-clockwise; a number: round) along a path."""
        P = np.asarray(path, float)
        if np.isscalar(sec):
            sec = circle(float(sec), 10)
        sec, m, n = np.asarray(sec, float), len(P), len(sec)
        T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1), 1e-12)[:, None]
        u = np.asarray(up, float)
        if abs(T[0] @ u) > 0.95:
            u = np.array((1.0, 0, 0)) if abs(T[0][0]) < 0.8 else np.array((0, 1.0, 0))
        X = np.zeros_like(P)
        for i in range(m):                                               # carried along: it never twists by itself
            u = u - T[i] * (u @ T[i])
            u = u / max(1e-12, np.linalg.norm(u))
            X[i] = u
        S = np.cross(X, T)                                               # sideways: x of the section, X its y
        k = np.ones(m) if scale is None else np.asarray(scale, float)
        V = P[:, None] + (S[:, None] * sec[None, :, :1] + X[:, None] * sec[None, :, 1:]) * k[:, None, None]
        i, j = np.meshgrid(np.arange(m if closed else m - 1), np.arange(n), indexing="ij")
        i, j = i.ravel(), j.ravel()
        a, b, i2 = i * n + j, i * n + (j + 1) % n, (i + 1) % m
        F = [np.stack([a, b, i2 * n + (j + 1) % n, i2 * n + j], 1)]
        if caps and not closed:
            F += [np.arange(n)[::-1].reshape(1, -1), (np.arange(n) + (m - 1) * n).reshape(1, -1)]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))]
        C = np.stack([np.repeat(s, n), np.tile(q, m), np.zeros(m * n)], 1)
        self.mesh(mat, V.reshape(-1, 3), F, sharp, None, C)

    def plate(self, mat, outline, t, b=0.0008, z=0.0, sharp=40.0, hole=None):
        """A flat piece ``outline`` (counter-clockwise, x y) from z to z + t, its edges broken by ``b``; ``hole``: one opening."""
        o = np.asarray(outline, float)
        loops = [o] + ([np.asarray(hole, float)[::-1]] if hole is not None else [])
        V, F, E, at, tops, bottoms = [], [], [], 0, [], []
        b = min(b, t * 0.45)
        for q in loops:
            n = len(q)
            d0, d1 = q - np.roll(q, 1, 0), np.roll(q, -1, 0) - q
            n0, n1 = (np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None] for d in (d0, d1))
            w = n0 + n1
            w = w / np.maximum(np.einsum("ij,ij->i", w, n0), 0.35)[:, None]
            inn = q - w * b
            for ring, zz in ((inn, z), (q, z + b), (q, z + t - b), (inn, z + t)):
                V.append(np.c_[ring, np.full(n, zz)])
                E.append(np.ones(n))
            k = np.arange(n)
            for r in range(3):
                a = at + r * n
                F.append(np.stack([a + k, a + (k + 1) % n, a + n + (k + 1) % n, a + n + k], 1))
            bottoms.append(at + k)
            tops.append(at + 3 * n + k)
            at += 4 * n
        if hole is not None:                                             # one cut from the opening to the outline
            a, h = V[3][:, :2], V[7][:, :2]
            i, j = np.unravel_index(np.argmin(((a[:, None] - h[None]) ** 2).sum(2)), (len(a), len(h)))
            tops = [np.r_[np.roll(tops[0], -i), tops[0][i], np.roll(tops[1], -j), tops[1][j]]]
            bottoms = [np.r_[np.roll(bottoms[0], -i), bottoms[0][i], np.roll(bottoms[1], -j), bottoms[1][j]]]
        F += [tops[0].reshape(1, -1), bottoms[0][::-1].reshape(1, -1)]
        self.mesh(mat, np.concatenate(V), F, sharp, np.concatenate(E) * (0.4 if t > 0.012 else 1.0))

    def profile(self, mat, outline, p0, p1, up=UP, b=0.0005):
        """A section (x sideways, y upwards) drawn out from p0 to p1: angles, channels, beams."""
        ln = float(np.linalg.norm(np.asarray(p1, float) - np.asarray(p0, float)))
        with self.at(along(p0, p1, up)):
            self.plate(mat, outline, ln, b, 0.0, 35.0)

    def sheet(self, mat, P, t=0.0, sharp=70.0, wrap=False):
        """A skin through a grid of points (rows, columns, 3); ``t``: its thickness, to the back."""
        P = np.asarray(P, float)
        m, n = P.shape[:2]
        i, j = np.meshgrid(np.arange(m - 1), np.arange(n if wrap else n - 1), indexing="ij")
        i, j = i.ravel(), j.ravel()
        F = np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], 1)
        u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P.mean(1), axis=0), axis=1))]
        w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[m // 2], axis=0), axis=1))]
        C = np.stack([np.tile(w, m), np.repeat(u, n), np.zeros(m * n)], 1)
        V = P.reshape(-1, 3)
        if t <= 0:
            return self.mesh(mat, V, F, sharp, None, C)
        du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
        N = np.cross(dv, du)
        N /= np.maximum(np.linalg.norm(N, axis=2), 1e-12)[..., None]
        B = (P - N * t).reshape(-1, 3)
        k, rim = m * n, []
        rows = [np.arange(n), (m - 1) * n + np.arange(n)[::-1]]
        if not wrap:
            rows += [np.arange(m)[::-1] * n, np.arange(m) * n + n - 1]
        for q in rows:
            a, b = (q, np.roll(q, -1)) if wrap else (q[:-1], q[1:])
            rim.append(np.stack([b, a, a + k, b + k], 1))
        self.mesh(mat, np.concatenate([V, B]), [np.concatenate([F, F[:, ::-1] + k] + rim)], sharp, None, np.concatenate([C, C]))

    def holed(self, mat, w, h, cells, hole, t, skip=None):
        """A flat sheet w x h round 0 (x y), its face at z = 0, with a row or field of real openings: ``cells`` = [xs, ys] the
        openings' middles (evenly spaced), ``hole`` = the outline of one (counter-clockwise), ``t`` thick."""
        xs, ys, hole = np.asarray(cells[0], float), np.asarray(cells[1], float), np.asarray(hole, float)

        def edges(c, size):
            m = (c[1:] + c[:-1]) / 2
            return np.r_[-size / 2, m, size / 2]
        ex, ey, k = edges(xs, w), edges(ys, h), len(hole)
        a = np.arctan2(hole[:, 1], hole[:, 0])
        d = np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a)))
        q = np.stack([np.cos(a), np.sin(a)], 1) / d[:, None]             # the same ways out, on the unit square
        cor = np.array(((1, 1), (-1, 1), (-1, -1), (1, -1)), float)
        for c in cor:                                                    # a point in each corner, or the cells would not meet
            q[np.argmin(((q - c) ** 2).sum(1))] = c
        X, Y = np.meshgrid(np.arange(len(xs)), np.arange(len(ys)), indexing="ij")
        X, Y = X.ravel(), Y.ravel()
        lo = np.stack([ex[X], ey[Y]], 1)[:, None]
        hi = np.stack([ex[X + 1], ey[Y + 1]], 1)[:, None]
        out = lo + (q[None] + 1) / 2 * (hi - lo)
        inn = np.stack([xs[X], ys[Y]], 1)[:, None] + hole[None]
        z = np.zeros((*out.shape[:2], 1))
        V = np.concatenate([np.concatenate([out, z], 2), np.concatenate([inn, z], 2), np.concatenate([inn, z - t], 2),
                            np.concatenate([out, z - t], 2)], 1).reshape(-1, 3)
        i, base = np.arange(k), (np.arange(len(X)) * 4 * k)[:, None]
        F = []
        for r in range(3):
            f = np.stack([r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k, (r + 1) * k + i], 1)
            F.append((f[None] + base[..., None]).reshape(-1, 4))
        E = np.tile(np.r_[np.zeros(k), np.ones(2 * k), np.zeros(k)], len(X))
        self.mesh(mat, V, [np.concatenate(F)], 40.0, E)

    # ------------------------------------------------------------------------------------------------- small hardware
    def hexagon(self, mat, d, h, z=0.0, top=True, seg=24):
        """A hexagon ``d`` across its flats with the round chamfer of a real nut, standing on z."""
        n, R = 24, d / math.sqrt(3)
        a = np.arange(n) * 2 * math.pi / n
        r = d / 2 / np.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)
        cut = np.maximum(0.0, (r - d / 2 * 0.99)) * 0.58
        r2 = np.minimum(r, d / 2 * 0.97)
        c, s = np.cos(a), np.sin(a)

        def ring(q, zz):
            return np.stack([q * c, q * s, np.broadcast_to(zz, q.shape)], 1)
        V = np.concatenate([ring(r, z + 0.0), ring(r, z + h - cut), ring(r2, z + h + 0.0 * r), [(0, 0, z + h)]])
        k, j = np.arange(n), (np.arange(n) + 1) % n
        F = [np.concatenate([np.stack([q * n + k, q * n + j, (q + 1) * n + j, (q + 1) * n + k], 1) for q in (0, 1)]),
             np.stack([2 * n + k, 2 * n + j, np.full(n, 3 * n)], 1)]
        E = np.r_[np.zeros(n), np.ones(2 * n), 0]
        self.mesh(mat, V, F, 25.0, E)
        _ = R, top, seg

    def bolt(self, p, way, d=0.008, mat="zinc", nut=False, washer=True, stub=0.0):
        """A bolt head (or a nut with the end of its thread) with its washer, on a face at ``p`` that looks ``way``."""
        p = np.asarray(p, float)
        with self.at(along(p, p + np.asarray(way, float)) @ turn("z", self.rng.uniform(0, 6.3))):
            z = 0.0
            if washer:
                self.lathe(mat, [(d * 0.55, 0), (d * 1.0, 0), (d * 1.05, d * 0.04), (d * 1.05, d * 0.16), (d * 1.0, d * 0.2), (d * 0.55, d * 0.2)], 24)
                z = d * 0.2
            self.hexagon(mat, d * 1.65, d * (0.8 if nut else 0.65), z)
            if nut:
                self.thread(mat, d / 2, d * 0.16, z + d * 0.7, z + d * 0.8 + max(stub, d * 0.35), 16)

    def thread(self, mat, r, pitch, z0, z1, seg=20, deep=0.6):
        """A real thread along z: the ridge runs round."""
        k = max(2, int((z1 - z0) / pitch * 4))
        z = np.linspace(z0, z1, k + 1)
        a = np.arange(seg) * 2 * math.pi / seg
        ph = (z[:, None] / pitch + a[None] / (2 * math.pi)) % 1.0
        rr = r - deep * pitch * np.clip(np.abs(ph - 0.5) * 3 - 0.35, 0, 1)
        rr[[0, -1]] = r - deep * pitch
        V = np.stack([rr * np.cos(a), rr * np.sin(a), np.repeat(z[:, None], seg, 1)], 2)
        V = np.concatenate([V.reshape(-1, 3), [(0, 0, z1)]])
        i, j = np.meshgrid(np.arange(k), np.arange(seg), indexing="ij")
        i, j = i.ravel(), j.ravel()
        F = [np.stack([i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j], 1),
             np.stack([k * seg + np.arange(seg), k * seg + (np.arange(seg) + 1) % seg, np.full(seg, (k + 1) * seg)], 1)]
        self.mesh(mat, V, F, 80.0)

    def screw(self, p, way, d=0.008, mat="zinc", cross=True):
        """A round-headed screw, ``d`` its head."""
        p = np.asarray(p, float)
        with self.at(along(p, p + np.asarray(way, float)) @ turn("z", self.rng.uniform(0, 6.3))):
            self.lathe(mat, [(d * 0.5, 0), (d * 0.49, d * 0.12), (d * 0.38, d * 0.26), (d * 0.2, d * 0.32), (0, d * 0.33)], 16, sharp=50)
            if cross:
                for a in (0, math.pi / 2):
                    self.box("steel_black", 0, 0, d * 0.2, d * 0.5, d * 0.09, d * 0.137, 0.0001, 1, a, 0.0)

    def rivet(self, p, way, d=0.006, mat="zinc"):
        p = np.asarray(p, float)
        self.lathe(mat, [(d * 0.5, 0), (d * 0.46, d * 0.14), (d * 0.3, d * 0.26), (d * 0.12, d * 0.3), (d * 0.1, d * 0.2), (0, d * 0.2)], 14, p,
                   p + np.asarray(way, float), 50)

    def weld(self, path, leg=0.004, mat="weld", step=0.45):
        """A bead along a corner, its ripples lying over each other like scales."""
        P = np.asarray(path, float)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        n = int(min(900, max(6, s[-1] / (leg * step))))
        t = np.linspace(0, s[-1], n)
        Q = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)
        k = np.where(np.arange(n) % 2 == 0, 1.0, 0.84) * (1 + noise1(self.rng, n, 0.07, 7))
        k[0] = k[-1] = 0.5
        self.sweep(mat, Q, circle(leg * 0.8, 8), scale=k, sharp=65.0)

    def wire(self, mat, path, r, seg=8, k=6, closed=False):
        """A bent wire, tube, hose or cable through ``path``, its corners rounded by a soft curve (``k`` steps each)."""
        self.sweep(mat, curve(path, k, closed), circle(r, seg), closed=closed, sharp=80.0)

    # --------------------------------------------------------------------------------------------- writing and labels
    def text(self, mat, words, h, x=0.0, y=0.0, z=0.0, t=0.00015, bold=0.15, left=False, most=None):
        """Letters in the x-y plane, standing ``t`` out to +z, their middle at (x, y)."""
        from .gear_hardware import _STROKES
        u, at, bars = h / 6.0, 0.0, []
        for ch in str(words):
            for st in _STROKES.get(ch, _STROKES.get(ch.upper(), ())):
                q = np.array([[float(v) for v in a.split(",")] for a in st.split()]) + [at, -3.0]
                bars += list(zip(q[:-1], q[1:]))
            at += 2.6 if ch in " .,:" else 5.6
        if not bars:
            return
        wide, half = (at - 1.6) * u, h * bold / 2
        k = min(1.0, most / wide) if most else 1.0
        shift = 0.0 if left else -wide * k / 2
        V, F = [], []
        for i, (a, b) in enumerate(bars):
            a, b = a * u, b * u
            d = (b - a) / max(1e-12, np.linalg.norm(b - a)) * half
            q = np.array([-d[1], d[0]])
            zz = z + t * (1 + 0.04 * (i % 5))
            V += [(x + shift + p[0] * k, y + p[1], zz) for p in (a - d - q, b + d - q, b + d + q, a - d + q)]
            F.append((4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3))
        self.mesh(mat, V, np.array(F))

    def label(self, w, h, lines=(), code=True, mat="paper", ink="ink", bend=0.0):
        """A printed label in the x-y plane, looking to +z: a head line, small print, a bar code."""
        n = 9
        X, Y = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(-h / 2, h / 2, 5))
        lift = bend * (np.abs(X / (w / 2)) ** 4) * (np.abs(Y / (h / 2)) ** 4)
        self.sheet(mat, np.stack([X, Y, lift + 0.0004], 2))
        rng, z, y = self.rng, 0.0004, h * 0.36
        for i, tx in enumerate(lines):
            th = h * (0.17 if i == 0 else 0.11)
            self.text(ink, tx, th, -w * 0.44, y, z, left=True, most=w * 0.86)
            y -= th * 1.6
        if code and h > 0.02:
            b, x = [], -w * 0.44
            while x < w * 0.25:
                q = rng.choice((1, 1, 2, 3)) * w * 0.006
                b.append((x, q))
                x += q + rng.choice((1, 1, 2)) * w * 0.006
            y1 = min(y + h * 0.04, -h * 0.08)
            V = [p for x, q in b for p in ((x, -h * 0.42, z + 2e-4), (x + q, -h * 0.42, z + 2e-4), (x + q, y1, z + 2e-4), (x, y1, z + 2e-4))]
            self.mesh(ink, V, np.arange(len(V)).reshape(-1, 4))

    # -------------------------------------------------------------------------------------------------------- the end
    def arrays(self) -> dict:
        """What the mesh is made from: points, their normals, ``edge``, ``place``, ``piece``, the faces by size, their materials."""
        z3 = np.zeros((0, 3))
        return {"points": np.concatenate(self.v) if self.v else z3, "normals": np.concatenate(self.n) if self.n else z3,
                "edge": np.concatenate(self.e) if self.e else np.zeros(0), "place": np.concatenate(self.c) if self.c else z3,
                "piece": np.concatenate(self.p) if self.p else np.zeros(0), "faces": self.f, "mats": self.m, "names": list(self.mats)}

    def triangles(self) -> int:
        return int(sum(len(q) * (q.shape[1] - 2) for q in self.f))


def curve(path, k: int = 6, closed: bool = False) -> np.ndarray:
    """A soft line through all points of ``path`` (Catmull-Rom), ``k`` steps from one to the next."""
    P = np.asarray(path, float)
    if len(P) < 3:
        return P
    Q = np.vstack([P[-1:], P, P[:2]]) if closed else np.vstack([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]])
    t = np.linspace(0, 1, k, endpoint=False)[:, None]
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(P[-1:])
    return np.concatenate(out)
