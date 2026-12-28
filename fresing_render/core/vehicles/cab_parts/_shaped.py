"""What the parts of task 0883c are drawn with: plates with round edges that follow a slot's surface round its corners, bars cut to an outline, nets, rims (no Blender).

``Face`` = one part while it is made, for a slot that looks forward: everything is said as (across, up, metres out of the surface)."""
from __future__ import annotations

import manifold3d as m3
import numpy as np

from .. import kit as K
from ..chassis._kit import Bench
from ..kit import cross, rect, rounded          # noqa: F401
from ..parts import bowl, lamp_over, number_plate, round_lamp, tagged
from ..slots import box, on_surface, out_at


def thinner(line, tol):
    """The points of a line [(q, out)] that keep it within ``tol``."""
    L = np.asarray(sorted(line), float)
    if len(L) < 3:
        return L[:, 0].tolist() if len(L) else []
    keep = [0, len(L) - 1]
    while True:
        i = np.array(sorted(keep))
        d = np.abs(np.interp(L[:, 0], L[i, 0], L[i, 1]) - L[:, 1])
        if d.max() <= tol:
            return L[i, 0].tolist()
        keep.append(int(d.argmax()))


def _inset(P, d):
    """A closed line moved to its left by ``d``, point by point."""
    e = np.roll(P, -1, 0) - P
    n = np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1), 1e-12)[:, None]
    m = n + np.roll(n, 1, 0)
    m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
    return P + m * (d / np.clip(np.einsum("ij,ij->i", m, n), .5, 1))[:, None]


def _filled(rings):
    """The triangles between an outline and its holes. Left to itself Manifold now and then fills a hole that lies near the edge: the area tells."""
    P, want = np.concatenate(rings), sum(_area(q) for q in rings)
    for near in (1e-6, 1e-4, 1e-9):
        t = np.asarray(m3.triangulate(rings, near), int).reshape(-1, 3)
        a, b, c = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]
        if abs(np.abs((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]).sum() / 2 - want) < 1e-5:
            return t
    raise ValueError("this outline cannot be filled")


def _area(q) -> float:
    """What a ring goes round, less than nothing for a hole."""
    x, y = q[:, 0], q[:, 1]
    return float((x * np.roll(y, -1) - y * np.roll(x, -1)).sum() / 2)


def _solid(cs, lo, hi, r, steps):
    """An outline with thickness, its outer edge round."""
    if r > 0:
        V, T, k = [], [], 0
        loops = [np.asarray(c, float) for c in cs.to_polygons() if len(c) > 2]
        a = np.linspace(0, np.pi / 2, steps + 1)
        rings = [(0.0, lo)] + [(r * (1 - np.cos(q)), hi - r + r * np.sin(q)) for q in a]
        for ring, (d, h) in enumerate(rings):
            for c in loops:
                V.append(np.column_stack([_inset(c, d), np.full(len(c), h)]))
        n = [len(c) for c in loops]
        start, per = np.concatenate([[0], np.cumsum(n)[:-1]]), sum(n)
        for q in range(len(rings) - 1):
            for s, m in zip(start, n):
                i, j = s + np.arange(m), s + (np.arange(m) + 1) % m
                A, B = q * per, (q + 1) * per
                T += [np.stack([A + i, A + j, B + j], 1), np.stack([A + i, B + j, B + i], 1)]
        try:
            for q, flip in ((0, True), (len(rings) - 1, False)):
                t = _filled([V[q * len(loops) + k][:, :2] for k in range(len(loops))]) + q * per
                T.append(t[:, ::-1] if flip else t)
            M = m3.Manifold(m3.Mesh(np.concatenate(V).astype(np.float32), np.concatenate(T).astype(np.uint32)))
            if M.status() == m3.Error.NoError and M.volume() > 0:
                return M
        except (RuntimeError, ValueError):
            pass
    return K.prism(cs, K.TOP, lo, hi)


class Face(Bench):
    def __init__(self, v):
        super().__init__(v)
        self.box = box(v)
        self.holes = [o for _i, o in v.holes] if "holes" in v._got else []
        tol = v.pick(.0015, .007, .070)
        self.across, self.up = thinner(v.bow, tol), thinner(v.lean, tol)

    def at(self, a, b, out=0.0):
        return on_surface(self.v, "front", a, b, out)

    def plate(self, name, mat, outline=None, holes=(), out=0.0, thick=.03, r=.007, open=True, bend=None):
        """A plate over ``outline`` (the slot's own when None) but for ``holes`` and, ``open``, the slot's."""
        cs = outline if isinstance(outline, m3.CrossSection) else cross(self.v.outline if outline is None else outline)
        for h in [*holes, *(self.holes if open else ())]:
            cs = cs - (h if isinstance(h, m3.CrossSection) else cross(h))
        if not self.near:
            rough = cs.simplify(.035)
            cs, r = rough if rough.area() >= 1e-5 or "LENS" not in name else cs.simplify(.008), 0      # (a lens never goes: from far away it is what lights)
        elif not self.v.close:
            cs = cs.simplify(.003)
        if cs.area() < 1e-5:
            return None
        M = _solid(cs, out - thick, out, min(r, thick * .8), self.v.pick(3, 1, 1))
        (x0, y0, _z0), (x1, y1, _z1) = np.reshape(M.bounding_box(), (2, 3))
        A = [x0 - .01, *(q for q in self.across if x0 + .002 < q < x1 - .002), x1 + .01]
        B = [y0 - .01, *(q for q in self.up if y0 + .002 < q < y1 - .002), y1 + .01]
        Vs, Ts, k = [], [], 0
        for a, b in zip(A, A[1:]):
            row = M ^ m3.Manifold.cube([b - a, 9, 2]).translate([a, -4, -1])
            for c, d in zip(B, B[1:]):
                q = row ^ m3.Manifold.cube([b - a, d - c, 2]).translate([a, c, -1])
                if q.is_empty():
                    continue
                me = q.to_mesh()
                P, T = np.array(me.vert_properties, float)[:, :3], np.array(me.tri_verts, int)
                on = np.stack([np.abs(P[:, 0] - a) < 2e-6, np.abs(P[:, 0] - b) < 2e-6, np.abs(P[:, 1] - c) < 2e-6, np.abs(P[:, 1] - d) < 2e-6], 1)
                T = T[~on[T].all(1).any(1)]                              # (where two pieces meet there is no wall)
                Vs.append(P), Ts.append(T + k)
                k += len(P)
        P, T = np.concatenate(Vs), np.concatenate(Ts)
        _u, first, inv = np.unique(np.round(P / 2e-5), axis=0, return_index=True, return_inverse=True)
        P, T = P[first], inv.reshape(-1)[T]
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        if not self.v.close:                                              # nobody sees its back
            T = T[(P[T][:, :, 2] > out - thick + 1e-6).any(1)]
        used, T = np.unique(T, return_inverse=True)
        P, T = P[used], T.reshape(-1, 3)
        d = P[:, 2] + (bend(P[:, 0], P[:, 1]) if bend else 0)
        p = K.part(name, mat, self.at(P[:, 0], P[:, 1], d), T, 40)
        self.out.append(p)
        return p

    # ---- lines and bars
    def _points(self, line, step=None):
        """A line (across, up), with points where the surface bends."""
        L = np.asarray(line, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
        t = set(np.round(s, 5).tolist())
        for k, cuts in ((0, self.across), (1, self.up)):
            for i in range(len(L) - 1):
                a, b = L[i, k], L[i + 1, k]
                t |= {round(float(s[i] + (q - a) / (b - a) * (s[i + 1] - s[i])), 5) for q in cuts if min(a, b) + .004 < q < max(a, b) - .004}
        t = np.array(sorted(t))
        t = t[np.concatenate([[True], np.diff(t) > .003])]
        return np.stack([np.interp(t, s, L[:, k]) for k in (0, 1)], 1)

    def strip(self, name, mat, line, section, out=0.0, angle=35):
        """A section [(out, up)] carried along a line (across, up). It looks forward all the way: round a tight corner it stays as deep."""
        q = self._points(line)
        P = self.at(q[:, 0], q[:, 1], out)
        self.out.append(K.bar(name, mat, P, section, [1.0, 0, 0], angle=angle))

    def spans(self, outline, q, along=0):
        """Where the line (up = q, or across = q) lies inside an outline: [(from, to)]."""
        A = np.asarray(outline, float)
        B, o = np.roll(A, -1, 0), 1 - along
        hit = [a[along] + (q - a[o]) / (b[o] - a[o]) * (b[along] - a[along]) for a, b in zip(A, B) if (a[o] > q) != (b[o] > q)]
        hit.sort()
        return list(zip(hit[::2], hit[1::2]))

    def bars(self, name, mat, outline, zs, section, out=0.0, short=.004, bend=0.0):
        """Bars from side to side of an opening; ``bend`` = how much higher the middle is."""
        for z in zs:
            for a, b in self.spans(outline, z):
                a, b = a + short, b - short
                if b - a < .03:
                    continue
                n = self.v.pick(9, 5, 3) if bend else 2
                y = np.linspace(a, b, n)
                w = max(abs(a), abs(b))
                self.strip(name, mat, np.stack([y, z + bend * (1 - (y / w) ** 2)], 1), section, out)

    def uprights(self, name, mat, outline, ys, section, out=0.0, short=.004):
        for y in ys:
            for a, b in self.spans(outline, y, 1):
                if b - a > .03:
                    q = self._points([(y, a + short), (y, b - short)])
                    self.out.append(K.bar(name, mat, self.at(q[:, 0], q[:, 1], out), section, [1.0, 0, 0], angle=35))

    def rim(self, name, mat, outline, section, out=0.0):
        """A moulding all round an opening."""
        L = np.asarray(outline, float)
        L = np.concatenate([L, L[:1]])
        q = self._points(L)[:-1]
        P = self.at(q[:, 0], q[:, 1], out)
        self.out.append(K.bar(name, mat, P, section, [1.0, 0, 0], closed=True, angle=40))

    def well(self, name, outline, depth, floor="dark", wall="black", thick=.010, shrink=.0):
        """The room behind an opening: its floor, and the wall all round it."""
        self.plate(name, floor, outline, out=-depth, thick=thick, r=0, open=False)
        if self.near:
            L = np.asarray(outline, float)
            c = L.mean(0)
            q = self._points(np.concatenate([L, L[:1]]))[:-1]
            a, b = self.at(q[:, 0], q[:, 1], -.004), self.at(*(c + (q - c) * (1 - shrink)).T, -depth)
            n, i = len(q), np.arange(len(q))
            j = (i + 1) % n
            T = np.concatenate([np.stack([i, j, j + n], 1), np.stack([i, j + n, i + n], 1)])
            V = np.concatenate([a, b])
            N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
            mid = V[T].mean(1)
            if (N[:, 1:] * (self.at(*c) - mid)[:, 1:]).sum() < 0:         # it looks inwards
                T = T[:, ::-1]
            self.out.append(K.part(name, wall, V, T, 40))

    def net(self, name, mat, outline, cell, web, out, slant=0.0, thick=.006, kind="square"):
        """A sheet with holes: slots, squares or a honeycomb."""
        (a0, a1), (b0, b1) = box(np.asarray(outline))
        w, h = cell
        holes, cs = [], cross(outline)
        nx, nz = int((a1 - a0) / w) + 3, int((b1 - b0) / h) + 3
        for j in range(nz):
            for i in range(-(nx // 2) - 1, nx // 2 + 2):
                x, z = (i + (.5 if j % 2 and kind != "square" else 0)) * w + (a0 + a1) / 2, b0 + (j + .3) * h
                if kind == "comb":
                    r = w / 2 / np.cos(np.pi / 6) - web * .58
                    t = np.radians(np.arange(30, 390, 60))
                    holes.append(np.stack([x + r * np.cos(t), z + r * np.sin(t)], 1))
                else:
                    q = np.array(rect(x - w / 2 + web / 2, z - h / 2 + web / 2, x + w / 2 - web / 2, z + h / 2 - web / 2, 0))
                    q[:, 0] += slant * (q[:, 1] - z)
                    holes.append(q)
        cs = cs - m3.CrossSection([q for q in holes], m3.FillRule.NonZero)
        self.plate(name, mat, cs, out=out, thick=thick, r=0, open=False)

    # ---- lamps
    def round(self, name, lamp, kind, a, b, r, behind, lens=True):
        c = self.at(a, b, -behind).reshape(3)
        self.out += bowl(name, lamp, c, r, .75 * r, 1, lens)
        self.lamps.append(round_lamp(lamp, kind, c, r, function="left" if kind == "indicator" else ""))

    def rod(self, lamp, kind, line, r, behind, mat="white_lamp", name="DAY LIGHT"):
        """A rod of light along a line."""
        q = self._points(line)
        p = tagged(K.tube(name, mat, self.at(q[:, 0], q[:, 1], -behind), r if self.near else max(r, .010), self.v.pick(8, 6, 4)), lamp, "source" if self.near else "face")
        self.out.append(p)
        self.lamps.append(lamp_over(lamp, kind, [p], function="left" if kind == "indicator" else ""))

    def number(self, up, out=.010):
        """The number plate in the middle: every bumper brings it."""
        P = self.at(0.0, up, out).reshape(3)
        if not self.near:
            self.out.append(K.rbox("NUMBER PLATE", "plate_white", (.010, .52, .11), tuple(P + [.006, 0, 0]), 0))
            return
        got = number_plate(P, np.array([1.0, 0, 0]))
        self.out += got if self.v.close else [got[-1], K.rbox("NUMBER PLATE HOLDER", "black", (.012, .536, .126), tuple(P + [.006, 0, 0]), 0)]

    def free(self, a, high, low=None, top=None, wide=.29):
        """The lowest middle where something ``high`` finds room between the openings at |across| < ``wide``; None = nowhere."""
        (_a, (b0, b1)) = self.box
        lo, hi = (b0 if low is None else low) + .012, (b1 if top is None else top) - .012
        busy = sorted((min(q[1] for q in o), max(q[1] for q in o)) for o in self.holes if min(q[0] for q in o) < a + wide and max(q[0] for q in o) > a - wide)
        for z0, z1 in [*busy, (hi, hi)]:
            if z0 - lo >= high:
                return lo + high / 2
            lo = max(lo, z1 + .008)
        return None


def lamp_box_of(outline, inset=.0):
    (a0, a1), (b0, b1) = box(np.asarray(outline))
    return a0 + inset, b0 + inset, a1 - inset, b1 - inset


__all__ = ["Face", "box", "cross", "out_at", "rect", "rounded", "thinner"]
