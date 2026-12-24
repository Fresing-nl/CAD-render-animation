"""Houses (task 0837c1; no Blender): walls between outlines, one above the other, with windows and doors cut through them.

    c = Cabin([Ring(1.0, outline), Ring(3.2, smaller)], r=.12)        # outlines [(x, y)] with the same number of corners, port side first or not
    c.row(0, i, 3)                                                       # three windows across wall i of the first storey
    c.door(0, j, 0.0)                                                    # a door in the middle of wall j
    parts = c.parts()                                                    # house, glass, frames, doors, floor and ceiling

A wall ``i`` stands between corner i and i + 1; seen from outside it runs from left (0) to right (1). ``wall(level, i)`` gives its frame, so
handles, lamps and rails can sit on it.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import manifold3d as m3
import numpy as np

from ..vehicles.kit import Part, auto_smooth, bar, join, part, rbox, rounded, tube, weld, LEVEL
from .hull import arrays, inset, solid
from .model import Move


@dataclass(frozen=True)
class Ring:
    z: float
    outline: tuple                       # [(x, y)] corners
    r: float | None = None               # its corners' radius; None: the cabin's


@dataclass
class Wall:
    o: np.ndarray                        # lower left corner seen from outside
    u: np.ndarray                        # to the right
    v: np.ndarray                        # up along the wall
    n: np.ndarray                        # outwards
    quad: np.ndarray                     # its four corners (lower left, lower right, upper right, upper left)
    w: float
    h: float

    def at(self, s, t, d=0.0):
        """A point by shares of the wall: s 0 … 1 to the right, t 0 … 1 up; ``d`` metres out."""
        a, b, c, e = self.quad
        return (a * (1 - s) + b * s) * (1 - t) + (e * (1 - s) + c * s) * t + self.n * d

    def flat(self, p):
        p = np.asarray(p, float) - self.o
        return np.array([p @ self.u, p @ self.v])

    def space(self, q, d=0.0):
        q = np.asarray(q, float)
        return self.o + q[..., 0:1] * self.u + q[..., 1:2] * self.v + self.n * d


def ccw(P):
    P = np.asarray(P, float)
    return P if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) > 0 else P[::-1]


def plate(name, mat, wall, outline, d0, d1, node="body", bevel=0.0):
    """A flat piece on a wall: its outline (in the wall's metres) from d0 to d1 out of it."""
    M = m3.CrossSection([ccw(outline)]).extrude(d1 - d0)
    A = np.stack([wall.u, wall.v, wall.n, wall.o + wall.n * d0], 1)
    V, T = arrays(M.transform(A))
    return part(name, mat, V, T, 30, node)


@dataclass
class Cabin:
    rings: list
    r: float = .10
    thick: float = .06
    mat: str = "house"
    roof: str = "house"
    open_to: float = -1e9                # storeys whose floor lies below this height are not hollow (no windows to look through)
    extra: list = field(default_factory=list)      # manifolds joined to the walls before windows are cut
    minus: list = field(default_factory=list)

    def __post_init__(self):
        self.rings = [Ring(q.z, tuple(map(tuple, ccw(q.outline))), q.r) for q in self.rings]
        self.holes, self.bits, self.moves = [], [], {}

    # -- frames
    def wall(self, k, i) -> Wall:
        a, b = self.rings[k], self.rings[k + 1]
        n = len(a.outline)
        q = np.array([(*a.outline[i], a.z), (*a.outline[(i + 1) % n], a.z), (*b.outline[(i + 1) % n], b.z), (*b.outline[i], b.z)], float)
        u = q[1] - q[0]
        w = np.linalg.norm(u)
        u /= w
        up = (q[2] + q[3]) / 2 - (q[0] + q[1]) / 2
        nrm = np.cross(u, up)
        nrm /= np.linalg.norm(nrm)
        v = np.cross(nrm, u)
        return Wall(q[0], u, v, nrm, q, w, float(up @ v))

    def _solid(self, off=0.0, drop=0.0) -> m3.Manifold:
        seg, rows = 2 if LEVEL[0] == "light" else 5, []
        for q in self.rings:
            P = inset(q.outline, off) if off else ccw(q.outline)
            if off:                                                  # (the same corner first)
                P = np.roll(P, -int(np.argmin(np.linalg.norm(P - np.asarray(q.outline[0]), axis=1))), 0)
            r = self.r if q.r is None else q.r
            rows.append(np.concatenate([_corner(P, i, max(r - off, .01), seg) for i in range(len(P))]))
        z = [q.z for q in self.rings]
        z[0], z[-1] = z[0] + drop, z[-1] - drop
        c = len(rows[0])
        V = np.concatenate([np.column_stack([p, np.full(c, h)]) for p, h in zip(rows, z)])
        T, i = [], np.arange(c)
        j = (i + 1) % c
        for k in range(len(rows) - 1):
            a, b = k * c, (k + 1) * c
            T += [np.stack([a + i, a + j, b + j], 1), np.stack([a + i, b + j, b + i], 1)]
        tt = np.asarray(m3.triangulate([rows[0]]), int)
        T.append(tt[:, ::-1])
        T.append(np.asarray(m3.triangulate([rows[-1]]), int) + (len(rows) - 1) * c)
        return solid(V, np.concatenate(T))

    # -- openings
    def opening(self, w: Wall, outline, lo=-.35, hi=.35):
        A = np.stack([w.u, w.v, w.n, w.o + w.n * lo], 1)
        self.holes.append(m3.CrossSection([ccw(outline)]).extrude(hi - lo).transform(A))

    def window(self, k, i, s0, t0, s1, t1, r=.07, frit=.045, glass="glass", mat="frit"):
        """A bonded pane between shares of the wall."""
        w = self.wall(k, i)
        P = ccw(np.array([w.flat(w.at(s, t)) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]))
        out = rounded(P, r, 2 if LEVEL[0] == "light" else 5)
        self.opening(w, out)
        ring = m3.CrossSection([ccw(rounded(inset(P, -frit), r + frit, 2 if LEVEL[0] == "light" else 5))]) - m3.CrossSection([ccw(rounded(inset(P, .012), max(r - .012, .01), 2 if LEVEL[0] == "light" else 5))])
        A = np.stack([w.u, w.v, w.n, w.o - w.n * .012], 1)
        V, T = arrays(ring.extrude(.020).transform(A))
        self.bits.append(part("WINDOW RIM", mat, V, T, 30))
        tt = np.asarray(m3.triangulate([ccw(out)]), int)
        V = w.space(ccw(out), -.004)
        self.bits.append(Part("PANE", glass, V, tt, np.repeat(w.n[None], len(V), 0)))
        return w, P

    def row(self, k, i, n, t0=.3, t1=.88, side=.04, gap=.03, **kw):
        """``n`` equal windows across a wall; ``side`` / ``gap`` = shares of its breadth at the ends and between."""
        s = (1 - 2 * side - (n - 1) * gap) / n
        return [self.window(k, i, side + q * (s + gap), t0, side + q * (s + gap) + s, t1, **kw) for q in range(n)]

    def door(self, k, i, s, w=.72, h=1.85, z=.06, node="", window=True, left=True, title="Door"):
        """A door with its frame at ``s`` (share of the wall); it turns about its hinge, outwards."""
        wall = self.wall(k, i)
        c = wall.w * s
        P = np.array([(c - w / 2, z), (c + w / 2, z), (c + w / 2, z + h), (c - w / 2, z + h)])
        self.opening(wall, rounded(P, .09, 4))
        node = node or f"door_{len(self.moves) + 1}"
        fr = m3.CrossSection([ccw(rounded(inset(P, -.05), .13, 4))]) - m3.CrossSection([ccw(rounded(P, .09, 4))])
        V, T = arrays(fr.extrude(.05).transform(np.stack([wall.u, wall.v, wall.n, wall.o - wall.n * .02], 1)))
        self.bits.append(part("DOOR FRAME", self.mat, V, T, 30))
        leaf = m3.CrossSection([ccw(rounded(inset(P, .008), .085, 4))])
        if window:
            g = rounded([(c - w * .28, z + h * .58), (c + w * .28, z + h * .58), (c + w * .28, z + h * .88), (c - w * .28, z + h * .88)], .06, 4)
            leaf = leaf - m3.CrossSection([ccw(g)])
            V = wall.space(ccw(g), .0)
            self.bits.append(Part("DOOR PANE", "glass", V, np.asarray(m3.triangulate([ccw(g)]), int), np.repeat(wall.n[None], len(V), 0), node))
            ring = m3.CrossSection([ccw(rounded(inset(g, -.03), .08, 3))]) - m3.CrossSection([ccw(g)])
            V, T = arrays(ring.extrude(.02).transform(np.stack([wall.u, wall.v, wall.n, wall.o + wall.n * .005], 1)))
            self.bits.append(part("DOOR RIM", "frit", V, T, 30, node))
        V, T = arrays(leaf.extrude(.045).transform(np.stack([wall.u, wall.v, wall.n, wall.o - wall.n * .03], 1)))
        self.bits.append(part("DOOR LEAF", self.mat, V, T, 30, node))
        hs = c + (w * .38 if left else -w * .38)
        a, b = wall.space(np.array([hs, z + h * .40]), .06), wall.space(np.array([hs, z + h * .54]), .06)
        self.bits.append(tube("DOOR HANDLE", "steel", [a - wall.n * .05, a, b, b - wall.n * .05], .012, 6, node))
        hinge = wall.space(np.array([c - w / 2 if left else c + w / 2, z]), .01)
        for t in (.12, .5, .88):
            q = hinge + wall.v * h * t
            self.bits.append(tube("DOOR HINGE", "steel", [q - wall.v * .05, q + wall.v * .05], .016, 8))
        self.moves[node] = Move(tuple(hinge), tuple(wall.v), "turn", *((-110.0, 0.0) if left else (0.0, 110.0)), title=title)
        return wall, P

    # -- the parts
    def parts(self, floor=None) -> list:
        """``floor``: heights of floors inside (else the rings' own bottom)."""
        M = self._solid()
        for e in self.extra:
            M = M + e
        inner = self._solid(self.thick, .05).as_original()
        k = next((q for q, ring in enumerate(self.rings) if ring.z >= self.open_to), 0)
        if k:
            inner = inner - m3.Manifold.cube([200, 200, 100], True).translate([0, 0, self.rings[k].z - 50 + .04])
            inner = inner.as_original()
        inside = inner.original_id()
        if self.holes:
            M = M - inner
            for h in self.holes:
                M = M - h
        for c in self.minus:
            M = M - c
        me = M.to_mesh64()
        T, V = np.asarray(me.tri_verts, int), np.asarray(me.vert_properties)[:, :3]
        ri, ro = np.asarray(me.run_index), np.asarray(me.run_original_id)
        own = np.zeros(len(T), bool)
        for a, b, o in zip(ri[:-1], ri[1:], ro):
            own[a // 3:b // 3] = o == inside
        out = []
        top = self.rings[-1].z - 1e-3
        roof = (V[T][:, :, 2] > top).all(1) & ~own
        for mat, keep in ((self.mat, ~own & ~roof), (self.roof, roof), ("interior", own)):
            if keep.any():
                out.append(Part("HOUSE" if mat != "interior" else "HOUSE INSIDE", mat, *auto_smooth(*weld(V, T[keep], 1e-5), 32)))
        return out + _together(self.bits)


def _together(parts):
    """Pieces of one material on one node as one part."""
    out = {}
    for p in parts:
        out.setdefault((p.name, p.mat, p.node, p.lamp), []).append(p)
    return [join(ps) for ps in out.values()]


def _corner(P, i, r, seg):
    p, a, b = P[i], P[i - 1] - P[i], P[(i + 1) % len(P)] - P[i]
    la, lb = np.linalg.norm(a), np.linalg.norm(b)
    a, b = a / la, b / lb
    ang = np.arccos(np.clip(a @ b, -1, 1))
    turn = a[0] * b[1] - a[1] * b[0]
    if ang > np.pi - .02:                                                  # nearly straight on: no arc, the same number of points
        return p + np.linspace(-1, 1, seg + 1)[:, None] * b * min(.01, .2 * lb)
    d = min(r / np.tan(ang / 2), .42 * la, .42 * lb)
    rr = d * np.tan(ang / 2)
    c = p + (a + b) / np.linalg.norm(a + b) * rr / np.sin(ang / 2)
    p0, p1 = p + a * d - c, p + b * d - c
    t0, t1 = np.arctan2(p0[1], p0[0]), np.arctan2(p1[1], p1[0])
    dt = (t1 - t0 + np.pi) % (2 * np.pi) - np.pi
    del turn
    t = t0 + dt * np.linspace(0, 1, seg + 1)
    return c + rr * np.stack([np.cos(t), np.sin(t)], 1)
