"""The side of a passenger car (task 0905d1): one cross-section from the lower edge over the roof's edge to the middle of the roof, unrolled – every panel, pane and door is an outline
(x along the car, s up the section) cut out of the sheet and laid back on it, with the section's own shine. The heads use the same section (``cab_rail``), so nothing jumps where they meet.

s counts along the section and equals z at the widest place, so on the nearly upright side it is the height above the rail to a few millimetres."""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from ..kit import Part, cross, rounded, weld

ROUND = m3.JoinType.Round


class Section:
    """Half the outline of a car across: ``y(z)`` from its lower edge up, leaning in below and above its widest place, rolled over into the roof."""
    def __init__(self, wide, high, low, floor, lean=.055, foot=.035, edge=.42, crown=.09, waist=None, drop=.16):
        w = wide / 2
        self.w, self.high, self.low, self.edge = w, high, low, edge
        zw = floor + .55 if waist is None else waist
        self.gutter = high - crown - edge * .42                                 # where the side ends and the roof's edge begins
        n = 14
        top = [(w - edge * .9 - (w - edge * .9) * k / n, high - crown * (1 - (k / n)) ** 2) for k in range(n + 1)]
        pts = [(w - foot * min(1.0, max(0.0, (zw - low) / .9)), low), (w, zw), (w - lean, high - crown - drop), *top]
        r = [0, 9.0, edge * 1.05, *[4.0] * n, 0]
        P = rounded([*pts, (0, low)], [*r, 0], 700)[:-1]
        P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]]
        P[:, 0] *= w / P[:, 0].max()                                           # rounding its widest place took a centimetre
        d = np.linalg.norm(np.diff(P, axis=0), axis=1)
        s = np.r_[0, np.cumsum(d)]
        k = int(np.argmax(P[:, 0]))
        self.s = s - s[k] + P[k, 1]
        self.P = P
        t = np.diff(P, axis=0) / d[:, None]
        a = np.unwrap(np.arctan2(t[:, 1], t[:, 0]))
        m = (self.s[1:] + self.s[:-1]) / 2
        self.a = np.interp(self.s, m, a)                                       # the way it runs: pi/2 = upright, pi = level
        self.a[-1], self.end = math.pi, self.s[-1]
        self.first = self.s[0]

    def yz(self, s):
        s = np.asarray(s, float)
        y, z = np.interp(s, self.s, self.P[:, 0]), np.interp(s, self.s, self.P[:, 1])
        d = np.minimum(s - self.first, 0)                                      # below the lower edge it runs on
        return y + d * math.cos(self.a[0]), z + d * math.sin(self.a[0])

    def way(self, s):
        """The way out at s: (y, z)."""
        a = np.interp(s, self.s, self.a)
        return np.sin(a), -np.cos(a)

    def at_z(self, z):
        """s at a height (on the side and the roof's edge)."""
        return float(np.interp(z, self.P[:, 1], self.s)) if z >= self.P[0, 1] else float(self.first + (z - self.P[0, 1]))

    def half(self, z):
        return float(np.interp(z, self.P[:, 1], self.P[:, 0]))

    def lay(self, x, s, d=0.0):
        """Points on the left side, ``d`` out of the sheet -> (points, ways out)."""
        y, z = self.yz(s)
        ny, nz = self.way(s)
        return np.stack([x, y + d * ny, z + d * nz], -1), np.stack([0 * y, ny, nz], -1)

    def rows(self, off, degrees=90.0):
        """The s where a mesh needs a line: no strip lies further than ``off`` from the true section, nor turns more than so many degrees."""
        P, keep, todo = self.P, {0, len(self.P) - 1}, [(0, len(self.P) - 1)]
        while todo:
            i, j = todo.pop()
            if j - i < 2:
                continue
            e = P[j] - P[i]
            d = np.abs(e[0] * (P[i:j + 1, 1] - P[i, 1]) - e[1] * (P[i:j + 1, 0] - P[i, 0])) / np.linalg.norm(e)
            if d.max() > off or math.degrees(abs(self.a[j] - self.a[i])) > degrees:
                k = i + (int(np.argmax(d)) if d.max() > off else (j - i) // 2)
                keep.add(k)
                todo += [(i, k), (k, j)]
        return np.round(self.s[sorted(keep)], 4)


# --------------------------------------------------------------------------------------------- outlines
def box(x0, z0, x1, z1, r=0.0, n=4):
    x0, x1 = min(x0, x1), max(x0, x1)
    return cross(rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], min(r, .49 * (x1 - x0), .49 * abs(z1 - z0)), n))


def grown(c, d, n=20):
    return c.offset(d, ROUND, 2.0, n)


def sharp(c, d):
    """``grown`` that keeps every corner as it is, with no point more."""
    return c.offset(d, m3.JoinType.Miter, 3.0, 4)


def union(cs):
    cs = list(cs)
    return m3.CrossSection.batch_boolean(cs, m3.OpType.Add) if cs else m3.CrossSection()


class Side:
    """What draws on a section: ``put`` takes the parts (left side; it mirrors them)."""
    def __init__(self, section, v, put):
        self.S, self.v, self.put, self.many = section, v, put, False            # many = at Normal its edges plain: a side full of windows
        self.lines = section.rows(v.pick(.0009, .0025, .02), v.pick(6.0, 11.0, 35.0))
        self.xs = None                                                         # lines across the length, for a sheet that is not quite even

    def sheet(self, name, mat, c, d=0.0, wave=0.0, both=True, back=False, zone=0, bend=None):
        """The outline ``c`` laid on the section, ``d`` out of it. ``wave`` = how uneven its shine is (an angle); ``bend(x, s)`` = how much the shine turns (along x, along s).
        ``d`` may be a function of them too: a blade that leans."""
        Vs, Ts, n = [], [], 0
        b = c.bounds()
        if c.is_empty():
            return None
        ys = [b[1] - 1, *[q for q in self.lines if b[1] + 1e-4 < q < b[3] - 1e-4], b[3] + 1]
        step = .42 if self.v.close else 1.3
        xs = [b[0] - 1, *(np.linspace(b[0], b[2], int((b[2] - b[0]) / step) + 1)[1:-1] if wave and self.v.near else ()), b[2] + 1]
        for y0, y1 in zip(ys[:-1], ys[1:]):
            row = c ^ m3.CrossSection([[(b[0] - 1, y0), (b[2] + 1, y0), (b[2] + 1, y1), (b[0] - 1, y1)]])
            for x0, x1 in zip(xs[:-1], xs[1:]):
                q = (row ^ m3.CrossSection([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]) if len(xs) > 2 else row).to_polygons()
                if q:
                    Ts.append(np.asarray(m3.triangulate(q), int) + n), Vs.append(np.concatenate(q))
                    n += len(Vs[-1])
        V2, T = np.concatenate(Vs), np.concatenate(Ts)
        V2, T = weld(np.concatenate([V2, np.zeros((len(V2), 1))], 1), T, 2e-5)
        x, s = V2[:, 0], V2[:, 1]
        V, N = self.S.lay(x, s, d(x, s) if callable(d) else d)
        if wave or bend is not None:
            gx = gs = 0
            if wave:
                gx, gs = wave * (np.sin(4.1 * x + 1.3 * s) + .7 * np.sin(7.3 * x - 2.1 * s + 1)) , wave * .8 * np.sin(2.3 * x + 3.7 * s)
                gs = gs * (N[:, 1] > .5)
            if bend is not None:
                ex, es = bend(x, s)
                gx, gs = gx + ex, gs + es
            up = np.stack([0 * x, -N[:, 2], N[:, 1]], 1)
            N = N + np.stack([gx, 0 * x, 0 * x], 1) + up * np.reshape(gs, (-1, 1) if np.ndim(gs) else (1, 1))
            N /= np.linalg.norm(N, axis=1, keepdims=True)
        T = T if back else T[:, ::-1]                                          # counted (x, s) looks inwards
        p = Part(name, mat, V, T, -N if back else N)
        p.even, p.zone = True, zone
        return self.lay_out(p, both)

    def lay_out(self, p, both=True):
        self.put(p)
        if both:
            q = p.mirrored()
            q.even = getattr(p, "even", False)
            self.put(q)
        return p

    def edge(self, name, mat, c, d=0.0, r=.004, deep=.02, both=True, out=True, steps=None, skip=None):
        """The rolled edge round every loop of an outline: from the sheet's plane over a radius ``r`` down to ``deep`` under it. The sheet is drawn ``r`` smaller
        by whoever calls. ``skip(x, s)`` = True where no edge is wanted (the car's ends)."""
        steps = self.v.pick(3, 0 if self.many else 1, 1) if steps is None else steps
        A, M, X, n = [], [], [], 0
        for P in c.to_polygons():
            P = self.fine(P)
            k = len(P)
            if k < 3:
                continue
            e = np.roll(P, -1, 0) - P
            e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
            o = np.stack([e[:, 1], -e[:, 0]], 1)
            m = o + np.roll(o, 1, 0)
            m /= np.maximum((m * m).sum(1, keepdims=True), .5) / 2                # out of the sheet, at its true width in the corners
            V0, N0 = self.S.lay(P[:, 0], P[:, 1], d)
            u = np.stack([np.ones(k), 0 * V0[:, 0], 0 * V0[:, 0]], 1) * m[:, :1] + np.stack([0 * V0[:, 0], -N0[:, 2], N0[:, 1]], 1) * m[:, 1:]
            uu = u / np.linalg.norm(u, axis=1, keepdims=True)
            rings = [(math.sin(t) * r, (1 - math.cos(t)) * r, t) for t in np.linspace(0, math.pi / 2, steps + 1)] + [(r, deep, math.pi / 2)]
            i, j = np.arange(k), (np.arange(k) + 1) % k
            keep = np.ones(k, bool)
            if skip is not None:
                keep = ~(skip(P[:, 0], P[:, 1]) & np.roll(skip(P[:, 0], P[:, 1]), -1))
            for a, (g, h, t) in enumerate(rings):
                A.append(V0 + u * g - N0 * h), M.append(N0 * math.cos(t) + uu * math.sin(t))
                if a:
                    p, q = n + (a - 1) * k, n + a * k
                    X += [np.stack([p + i, q + i, q + j], 1)[keep], np.stack([p + i, q + j, p + j], 1)[keep]]
            n += len(rings) * k
        if not X:
            return None
        V, N, T = np.concatenate(A), np.concatenate(M), np.concatenate(X)
        g = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        flip = np.einsum("ij,ij->i", g, N[T].sum(1)) < 0
        T[flip] = T[flip][:, ::-1]
        p = Part(name, mat, V, T, N)
        p.even = True
        return self.lay_out(p, both)

    def fine(self, P):
        """An outline with a point wherever it crosses a line of the mesh, so that a long upright edge follows the section."""
        P = np.asarray(P, float)
        out = []
        for a, b in zip(P, np.roll(P, -1, 0)):
            out.append(a)
            if abs(b[1] - a[1]) > 1e-4:
                t = [(q - a[1]) / (b[1] - a[1]) for q in self.lines]
                out += [a + (b - a) * q for q in sorted(t) if 1e-3 < q < 1 - 1e-3]
        return np.array(out)

    def panel(self, name, mat, c, d=0.0, r=.004, deep=.02, wave=0.0, both=True, skip=None, zone=0, bend=None):
        """A sheet with its rolled edge."""
        if not self.v.near or r <= 0:
            return self.sheet(name, mat, c, d, wave, both, zone=zone, bend=bend)
        by = (lambda c: grown(c, -r, 12)) if self.v.close else (lambda c: sharp(c, -r))
        q = by(c)
        if skip is not None:                                                   # the car's ends stay where they are
            b = c.bounds()
            q = by(union([c, *[box(x - .2, b[1], x + .2, b[3]) for x in (b[0], b[2])]])) ^ c
        p = self.sheet(name, mat, q, d, wave, both, zone=zone, bend=bend)
        self.edge(name + " EDGE", mat, q, d, r, deep, both, skip=skip)
        return p

    def ring(self, name, mat, c, section, d=0.0, both=True):
        """A profile [(out of the outline, out of the sheet), …] carried round every loop of an outline (a rubber, a frame)."""
        k = len(section)
        for P in c.to_polygons():
            P = self.fine(P)
            n = len(P)
            e = np.roll(P, -1, 0) - P
            e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
            o = np.stack([e[:, 1], -e[:, 0]], 1)
            m = o + np.roll(o, 1, 0)
            m /= np.maximum((m * m).sum(1, keepdims=True), .5) / 2
            V, T = [], []
            for g, h in section:
                Q = P + m * g
                V.append(self.S.lay(Q[:, 0], Q[:, 1], d + h)[0])
            i, j = np.arange(n), (np.arange(n) + 1) % n
            for a in range(k - 1):
                p, q = a * n, (a + 1) * n
                T += [np.stack([p + i, q + i, q + j], 1), np.stack([p + i, q + j, p + j], 1)]
            V, T = np.concatenate(V), np.concatenate(T)
            from ..kit import part
            p = part(name, mat, V, T, 50)
            mid = P.mean(0)
            c0 = self.S.lay(np.array([mid[0]]), np.array([mid[1]]), d - 1.0)[0][0]
            g = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
            if np.einsum("ij,ij->i", g, p.V[p.T].mean(1) - c0).sum() < 0:
                p.T, p.N = p.T[:, ::-1], -p.N
            p.even = True
            self.lay_out(p, both)
