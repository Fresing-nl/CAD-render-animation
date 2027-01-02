"""Boats built from pieces (task 0892b; no Blender): what makes a boat look real from 10 metres. ``tasks/0892/BOAT-WAY.md`` says how to use it.

Everything here is a separate piece with a thickness of its own, in front of or behind its neighbour: walls with round corners and weld beads
(``House``), panes in frames with rubber, wipers, doors on strap hinges in their coaming, rubbing strips in lengths between flat bars, the bow
fender from its blocks, gratings of real bars, stairs, stays behind a bulwark, a folding crane whose rams fit in every pose (``Crane``),
rafts, hoses, ropes, boxes, lashing pads, a mast that carries something, a wheelhouse with chairs and screens.

Three levels: ``close()`` (≤ 200,000 triangles a boat), Normal ("near", ≤ 80,000: the same pieces, small things left out), ``light()``
(≤ 8,000). Metres; x forward, y to port, z up from the water.
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field

import manifold3d as m3
import numpy as np

from ..vehicles.kit import LEVEL, Part, at_level, auto_smooth, bar, join, part, rbox, revolve, rounded, tube, weld
from . import fit as F
from .cabin import Cabin, Ring, Wall, _together, ccw
from .hull import arrays, curve, inset, side_prism, solid
from .model import Move

E = np.array


def close() -> bool:
    return LEVEL[0] == "close"


def light() -> bool:
    return LEVEL[0] in ("light", "far")


def by(a, b, c):
    """A number per level: close-up, normal, light."""
    return a if close() else c if light() else b


def cyl(name, mat, a, b, r, n=None, node="body", r2=None, bevel=0.0):
    return F.cyl(name, mat, a, b, r, n or by(18, 9 if r > .05 else 7, 6), node, r2, bevel if close() or (bevel > .015 and not light()) else 0.0)


def box(name, mat, size, at=(0, 0, 0), r=.01, node="body", seg=None):
    """A box; its edges cut (44 triangles), really round on a big soft one close by, sharp where nobody sees the edge."""
    if seg is None:
        big = max(size)
        seg = by(2 if r >= .04 and big > .6 else 1, 1 if big > .45 and r > .004 or r >= .03 else 0, 0)
    if seg != 1 or light():
        return rbox(name, mat, size, at, r, seg, node)
    h = E(size, float) / 2
    r = min(r, *(h * .98))
    S = E([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    V = np.concatenate([S * (h - r * (1 - np.eye(3)[a])) for a in range(3)])                         # 8 corners, each cut into three points
    i = lambda a, x, y, z: a * 8 + (x > 0) * 4 + (y > 0) * 2 + (z > 0)                               # noqa: E731
    Q, T = [], []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for u in (-1, 1):
            def at_(k, ub, uc, a=a, b=b, c=c, u=u):
                q = [0, 0, 0]
                q[a], q[b], q[c] = u, ub, uc
                return i(k, *q)
            Q.append([at_(a, -1, -1), at_(a, 1, -1), at_(a, 1, 1), at_(a, -1, 1)][::u])
            for w in (-1, 1):                                                                         # the edge between the faces a and b, along c
                Q.append([at_(a, w, -1), at_(b, w, -1), at_(b, w, 1), at_(a, w, 1)][::u * w])
    T = [t for q in Q for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]
    for x, y, z in S.astype(int):
        T.append((i(0, x, y, z), i(1, x, y, z), i(2, x, y, z))[::x * y * z])
    return part(name, mat, V + E(at, float), E(T), 30, node)


def boxed(parts):
    """The same pieces with one part per name, material and node."""
    return _together(parts)


def bead(path, r=.007, mat="house", node="body"):
    """A weld along a line of points (only close by)."""
    return [tube("WELD", mat, path, r, 4, node)] if close() else []


# --------------------------------------------------------------------------------------------- walls, windows, doors
@dataclass
class House(Cabin):
    """``cabin.Cabin`` with real windows and doors. ``bands``: {storey: material} – the wheelhouse's glass stands in a dark band, not in a
    white wall with holes. Openings are given in the wall's own metres: ``pane(k, i, a0, b0, a1, b1)``."""
    bands: dict = field(default_factory=dict)
    drop: float = .05                                                      # how much higher its floor inside lies than its foot
    plates: list = field(default_factory=list)                             # walls put in where ``minus`` opened it, with the openings that lie in them

    def wall(self, k, i=None):
        return k if isinstance(k, Wall) else super().wall(k, i)

    def _solid(self, off=0.0, drop=0.0):
        if not off:
            return super()._solid()
        q = Cabin([Ring(g.z + (drop if n == 0 else -drop if n == len(self.rings) - 1 else 0), tuple(ring_out(g.outline, -off)), max((self.r if g.r is None else g.r) - off, .01)) for n, g in enumerate(self.rings)])
        return q._solid()

    def quad(self, k, i, a0, b0, a1, b1, lean=True):
        """Four corners of an opening ``a`` metres from the wall's left edge and ``b`` up; ``lean``: its sides follow the wall's own edges."""
        w = self.wall(k, i)
        s = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        if not lean:
            return w, E(s, float)
        low = w.w
        out = []
        for a, b in s:
            out.append(w.flat(w.at(a / low, b / w.h)))
        return w, E(out)

    def pane(self, k, i, a0, b0, a1, b1, r=.09, rim=.055, stand=.014, glass="glass", mat="frame", bolts=False, lean=True, shape=None):
        """A window: its frame stands ``stand`` proud of the wall, a rubber lies in it, the glass 14 mm behind that. ``shape``: its own four corners in the wall's metres instead."""
        w, P = (self.wall(k, i), E(shape, float)) if shape is not None else self.quad(k, i, a0, b0, a1, b1, lean)
        P = ccw(P)
        n = by(4, 3, 1)
        hole = ccw(rounded(P, r, n))
        if light():
            self.bits.append(Part("PANE", glass, w.space(hole, .006), np.asarray(m3.triangulate([hole]), int), np.repeat(w.n[None], len(hole), 0)))
            return w, P
        self.opening(w, hole)
        grow = lambda d: m3.CrossSection([ccw(rounded(inset(P, -d), r + d, n))])                    # noqa: E731
        less = lambda d: m3.CrossSection([ccw(rounded(inset(P, d), max(r - d, .012), n))])          # noqa: E731
        put = lambda cs, d0, d1: arrays(cs.extrude(d1 - d0).transform(np.stack([w.u, w.v, w.n, w.o + w.n * d0], 1)))     # noqa: E731
        ring = grow(rim) - less(.004)
        self.bits.append(part("WINDOW FRAME", mat, *put(ring, -.02, stand * .6), 30))
        if close():
            self.bits.append(part("WINDOW FRAME", mat, *put(grow(rim - .010) - less(.004), stand * .5, stand), 30))
        if close():
            self.bits.append(part("WINDOW RUBBER", "rubber", *put(less(-.002) - less(.017), -.022, stand * .35), 30))
        g = ccw(less(.010).to_polygons()[0])
        tt = np.asarray(m3.triangulate([g]), int)
        self.bits.append(Part("PANE", glass, w.space(g, -.010), tt, np.repeat(w.n[None], len(g), 0)))
        if bolts and close():
            c = P.mean(0)
            for a, b in zip(P, np.roll(P, -1, 0)):
                m = max(2, int(np.linalg.norm(b - a) / .22))
                for s in (np.arange(m) + .5) / m:
                    q = a + (b - a) * s
                    d = q - c
                    q = q + E([np.sign(d[0]) if abs(b[0] - a[0]) < abs(b[1] - a[1]) else 0, np.sign(d[1]) if abs(b[0] - a[0]) >= abs(b[1] - a[1]) else 0]) * rim * .5
                    self.bits.append(cyl("WINDOW BOLT", "steel", w.space(q, stand), w.space(q, stand + .006), .009, 4))
        return w, P

    def panes(self, k, i, n, b0, b1, side=.06, gap=.09, post=0.0, **kw):
        """``n`` equal windows across a wall, ``side`` metres from its edges, ``gap`` metres between them; ``post`` moves the posts between them."""
        w = self.wall(k, i)
        s = (w.w - 2 * side - (n - 1) * gap) / n
        return [self.pane(k, i, side + q * (s + gap) + (post if q else 0), b0, side + q * (s + gap) + s + (post if q < n - 1 else 0), b1, **kw) for q in range(n)]

    def leaf(self, k, i, a, z, w=.70, h=1.75, node="", window=(.56, .88), left=True, title="Door", low=False):
        """A weathertight door: coaming, seal, a leaf with round corners that stands proud, strap hinges, lever and handles, a sill to step on.
        ``a``: its middle, ``z``: the sill, in the wall's metres. ``window``: its pane from … to as shares of the height; ``low``: a second one."""
        wall = self.wall(k, i)
        P = E([(a - w / 2, z), (a + w / 2, z), (a + w / 2, z + h), (a - w / 2, z + h)])
        n = by(7, 2, 1)
        node = node or f"door_{len(self.moves) + 1}"
        put = lambda cs, d0, d1: arrays(cs.extrude(d1 - d0).transform(np.stack([wall.u, wall.v, wall.n, wall.o + wall.n * d0], 1)))     # noqa: E731
        rr = lambda d, r: m3.CrossSection([ccw(rounded(inset(P, d) if d else P, r, n))])            # noqa: E731
        detailed = getattr(self, "detailed", False)
        offset = .056 if detailed else .03
        hinge = wall.space(E([a - w / 2 - offset if left else a + w / 2 + offset, z]), .05)
        self.moves[node] = Move(tuple(hinge), tuple(wall.v), "turn", *((-110.0, 0.0) if left else (0.0, 110.0)), title=title)
        if light():
            self.bits.append(part("DOOR LEAF", self.mat, *put(rr(0, .12), 0, .03), 30, node))
            g = ccw(E([(a - w * .28, z + h * window[0]), (a + w * .28, z + h * window[0]), (a + w * .28, z + h * window[1]), (a - w * .28, z + h * window[1])])) if window else None
            if g is not None:
                self.bits.append(Part("DOOR PANE", "glass", wall.space(g, .034), np.asarray(m3.triangulate([g]), int), np.repeat(wall.n[None], 4, 0), node))
            return wall, P
        self.opening(wall, rounded(P, .13, n))
        self.bits.append(part("DOOR COAMING", self.mat, *put(rr(-.055, .185) - rr(0, .13), -.02, .038), 30))
        if close():
            self.bits.append(part("DOOR SEAL", "rubber", *put(rr(-.004, .134) - rr(.022, .108), -.01, .030), 30))
        slab = rr(-.028, .158)
        for lo, hi in ([window] if window else []) + ([(.18, .44)] if low else []):
            g = [(a - w * .27, z + h * lo), (a + w * .27, z + h * lo), (a + w * .27, z + h * hi), (a - w * .27, z + h * hi)]
            G = lambda d: m3.CrossSection([ccw(rounded(inset(g, d) if d else g, max(.075 - d, .02), n))])      # noqa: E731
            slab = slab - G(0)
            q = ccw(G(.004).to_polygons()[0])
            self.bits.append(Part("DOOR PANE", "glass", wall.space(q, .046), np.asarray(m3.triangulate([q]), int), np.repeat(wall.n[None], len(q), 0), node))
            self.bits.append(part("DOOR PANE FRAME", "frame", *put(G(-.035) - G(.012), .040, .078), 30, node))
        self.bits.append(part("DOOR LEAF", self.mat, *put(slab, .040, .066), 30, node))
        s = 1 if left else -1
        for t in (.16, .84):                                                       # a strap and its knuckle
            q = wall.space(E([a - s * (w / 2 + offset), z + h * t]), .05)
            self.bits += [box("DOOR HINGE", self.mat, (.05, .05, .05), (0, 0, 0), .008).moved(np.stack([wall.u, wall.v, wall.n], 1), q - wall.u * s * .035 - wall.n * .02),
                          cyl("DOOR HINGE", self.mat, q - wall.v * .065, q + wall.v * .065, .021, by(12, 8, 6), node),
                          box("DOOR HINGE", self.mat, (.17, .07, .016), (0, 0, 0), .004, node).moved(np.stack([wall.u, wall.v, wall.n], 1), q + wall.u * s * .095 + wall.n * .026)]
        at = lambda u_, v_, d: wall.space(E([a + s * u_, z + h * v_]), d)                          # noqa: E731
        self.bits += [tube("DOOR HANDLE", "steel", F._soft([at(w * .10, .50, .066), at(w * .10, .50, .125), at(w * .36, .50, .125), at(w * .36, .50, .066)], .03), .011, by(8, 5, 4), node),
                      cyl("DOOR LEVER", "steel", at(w * .40, .46, .060), at(w * .40, .46, .105), .022, None, node),
                      tube("DOOR LEVER", "steel", [at(w * .40, .46, .10), at(w * .26, .455, .112)], .011, by(8, 5, 4), node)]
        if close():
            for v_ in (.20, .80):                                                    # dogs
                self.bits += [cyl("DOOR DOG", "steel", at(w * .47, v_, .05), at(w * .47, v_, .092), .016, 10, node if detailed else "body"), box("DOOR DOG", "steel", (.09, .022, .014), (0, 0, 0), .004, node if detailed else "body").moved(
                    np.stack([wall.u, wall.v, wall.n], 1), at(w * .43, v_, .088))]
        q = wall.space(E([a, z - .16]), .13)
        self.bits += [box("DOOR STEP", "alu", (w * .95, .26, .035), (0, 0, 0), .006).moved(np.stack([wall.u, np.cross(wall.v, wall.u), wall.v], 1), q)]
        return wall, P

    def corner_beads(self, k, skip=()):
        """Welds down the corners of a storey."""
        a, b = self.rings[k], self.rings[k + 1]
        for i, (p, q) in enumerate(zip(a.outline, b.outline)):
            if i not in skip:
                self.bits += bead([(*p, a.z + .02), (*q, b.z - .02)], .009, self.mat)

    def parts(self, floor=None) -> list:
        M = self._solid()
        for e in self.extra:
            M = M + e
        inside = None
        if not light():
            big, lo, hi = 1e3, self.rings[0].z + self.drop, self.rings[-1].z - min(self.drop, .05)
            inner = (self._solid(self.thick) ^ m3.Manifold.cube([2 * big, 2 * big, hi - lo]).translate([-big, -big, lo])).as_original()
            inside = inner.original_id()
            M = M - inner
            for h in self.holes:
                M = M - h
        for c in self.minus:
            M = M - c
        for q in self.plates:
            for h in self.holes if not light() else ():
                q = q - h
            M = M + q
        me = M.to_mesh64()
        T, V = np.asarray(me.tri_verts, int), np.asarray(me.vert_properties)[:, :3]
        ri, ro = np.asarray(me.run_index), np.asarray(me.run_original_id)
        own = np.zeros(len(T), bool)
        for a, b, o in zip(ri[:-1], ri[1:], ro):
            own[a // 3:b // 3] = o == inside
        roof = (V[T][:, :, 2] > self.rings[-1].z - 1e-3).all(1) & ~own
        z = V[T].mean(1)[:, 2]
        key = np.where(own, "lining", np.where(roof, self.roof, self.mat)).astype(object)
        for k, mat in self.bands.items():
            key[(z > self.rings[k].z) & (z < self.rings[k + 1].z) & ~own & ~roof] = mat
        out = [Part("HOUSE" if m != "lining" else "HOUSE INSIDE", m, *auto_smooth(*weld(V, T[key == m], 1e-5), 24)) for m in dict.fromkeys(key.tolist())]
        return out + _together(self.bits)


def ring_out(outline, d):
    """An outline with every corner moved out by ``d`` (in: negative), the corners in the same order."""
    P = ccw(outline)
    out = []
    for i in range(len(P)):
        a, b = P[i] - P[i - 1], P[(i + 1) % len(P)] - P[i]
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        na, nb = E([a[1], -a[0]]), E([b[1], -b[0]])
        m = na + nb
        out.append(P[i] + m * d / max(1 + na @ nb, .3))
    return [tuple(p) for p in out]


def mirrored(half):
    """[(x, y)] of the port side from bow to stern -> the whole outline, starboard aft first: counter-clockwise."""
    return list(half) + [(x, -y) for x, y in half][::-1]


def wiper(wall, foot, a, b, arm=None, detailed=False):
    """A wiper on a wall: motor at ``foot``, its blade from ``a`` to ``b`` (metres on the wall), two arms to its middle."""
    if light():
        return []
    s = lambda q, d: wall.space(E(q, float), d)                                                    # noqa: E731
    m = (E(a, float) + E(b, float)) / 2
    f = E(foot, float)
    out = [box("WIPER MOTOR", "black", (.11, .07, .05), (0, 0, 0), .012).moved(np.stack([wall.u, wall.v, wall.n], 1), s(f, .035)),
           tube("WIPER ARM", "black", [s(f, .06), s(f * .5 + m * .5, .055), s(m, .034)], .008, by(6, 4, 4)), tube("WIPER BLADE", "black", [s(a, .022), s(m, .022), s(b, .022)], .010, by(6, 4, 4))]
    if close():
        d = E([.045, .0])
        out += [tube("WIPER ARM", "black", [s(f + d, .06), s((f + m) / 2 + d, .055), s(m + d * .5, .036)], .005, 5), tube("WIPER HOSE", "black", [s(f, .05), s(f - [.02, .04], .0) if detailed else s(f - [.02, .14], .02)], .005, 5)]
    return out


# --------------------------------------------------------------------------------------------- fenders
def dee(w, h, n):
    a = np.linspace(-math.pi / 2, math.pi / 2, n)
    return [(-.03, -h / 2), *[(w * .42 + w * .58 * math.cos(t), h / 2 * math.sin(t)) for t in a], (-.03, h / 2)]


def strip(path, w=.11, h=.15, piece=3.2, mat="fender", flats="hull", out=None):
    """A rubbing strip along the side: D-rubber in lengths with a gap between, cut off slanting at the ends, held between two flat bars."""
    P = E(path, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = 1 if light() else max(1, int(round(L[-1] / piece)))
    if out is None:
        t = np.gradient(P, axis=0)
        s = np.sign(P[:, 1].mean() or 1)
        out = np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], 1)
        out *= np.where(out[:, 1:2] * s >= 0, 1, -1)
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    O = np.broadcast_to(E(out, float), P.shape)
    at = lambda s, A: np.stack([np.interp(s, L, A[:, k]) for k in range(3)], 1)                     # noqa: E731
    S, parts = E(dee(w, h, by(8, 4, 3))), []
    for k in range(n):
        a, b = L[-1] * k / n + (.006 if k else 0), L[-1] * (k + 1) / n - (.006 if k < n - 1 else 0)
        s = np.unique(np.r_[a, L[(L > a + .02) & (L < b - .02)], b])
        if not k:
            s = np.unique(np.r_[s, a + w * .7])
        if k == n - 1:
            s = np.unique(np.r_[s, b - w * .7])
        q = F.outward(bar("FENDER", mat, at(s, P), S, at(s, O), angle=40))
        if not light():                                                              # the ends are cut slanting
            for end, there in ((P[0], not k), (P[-1], k == n - 1)):
                if there:
                    o = at(E([0 if end is P[0] else L[-1]]), O)[0]
                    near = np.linalg.norm(q.V - end - o * np.clip((q.V - end) @ o, 0, None)[:, None], axis=1) < h
                    d = np.clip((q.V - end) @ o, 0, None)
                    q.V = np.where((near & (np.abs((q.V - end) @ _way(P, end)) < .01))[:, None], q.V - o * (d * .72)[:, None], q.V)
            q = part(q.name, q.mat, *weld(q.V, q.T, 1e-5), 40)                    # (shaded again: its ends lie another way now)
        parts.append(q)
    if flats and close():
        for s in (-1, 1):
            up = E([0, 0, s * (h / 2 + .008)])
            parts.append(F.outward(bar("FENDER FLAT", flats, P + up, [(-.03, -.006), (w * .45, -.006), (w * .45, .006), (-.03, .006)], O, angle=30)))
    return boxed(parts)


def _way(P, end):
    d = P[1] - P[0] if np.allclose(end, P[0]) else P[-1] - P[-2]
    return d / np.linalg.norm(d)


def bow_blocks(x, half, z0, z1, deep=.60, nose=.18, n=7, back="hull"):
    """The fender a crew vessel pushes on with: separate rubber blocks bolted side by side on a steel back, clamped by flat bars over the top,
    the middle ones standing out."""
    if light():
        return [box("BOW FENDER", "fender", (deep + .045, 2 * half, z1 - z0), (x + (deep + .045) / 2, 0, (z0 + z1) / 2), .12, seg=1), box("BOW FENDER", "fender", (.4, 2 * half / n, z1 - z0), (x + deep + .045 + nose - .2, 0, (z0 + z1) / 2), .10, seg=1)]
    out = [box("FENDER BACK", back, (.05, 2 * half + .04, z1 - z0 + .06), (x + .02, 0, (z0 + z1) / 2), .006), box("FENDER SHELF", back, (.26, 2 * half, .018), (x + .12, 0, z0 - .025), .004)]
    w = 2 * half / n
    h = z1 - z0
    for k in range(n):
        y = -half + (k + .5) * w
        mid = abs(k - (n - 1) / 2) < .6
        d = deep + (nose if mid else 0)
        end = 1 if k == n - 1 else -1 if k == 0 else 0
        r = .17
        S = rounded([(0, 0), (d, 0), (d, h), (0, h)], [.02, r, r, .02], by(6, 4, 2))                    # seen from the side
        M = side_prism(S, y - w / 2 + .009, y + w / 2 - .009).translate([x + .045, 0, z0])
        if end:                                                                       # round shoulders at both ends
            a = rounded([(x - 1, -half * 1), (x + .045 + d, -half), (x + .045 + d, half), (x - 1, half)], [.01, .26, .26, .01], by(8, 5, 2))
            M = M ^ m3.CrossSection([ccw(a)]).extrude(4).translate([0, 0, z0 - 1])
        for t in (.30, .70):                                                             # grooves of the mould
            M = M - side_prism([(x + .045 + d - .030, z0 + h * t - .014), (x + 4, z0 + h * t - .014), (x + 4, z0 + h * t + .014), (x + .045 + d - .030, z0 + h * t + .014)], y - w, y + w)
        if close():
            for u in (-.28, .28):                                                          # bolt holes
                M = M - m3.Manifold.cylinder(.09, .038, .038, 12).rotate([0, 90, 0]).translate([x + .045 + d - .085, y + u * w, z0 + h * .5])
        out.append(part("BOW FENDER", "fender", *arrays(M), 32))
        for u in (-.28, .28):
            out += [box("FENDER CLAMP", "steel", (d * .62, .055, .012), (x + d * .31 - .02, y + u * w, z1 + .008), .003)]
            if close():
                out += [cyl("FENDER BOLT", "steel", (x + q, y + u * w, z1 + .012), (x + q, y + u * w, z1 + .03), .016, 6) for q in (.06, d * .5)]
    return boxed(out)


def bow_tubes(x, half, z0, z1, back="hull"):
    """Another bow fender: two big round rubbers one above the other, held by straps on a steel back."""
    r = (z1 - z0) / 4 + .02
    out = [box("FENDER BACK", back, (.05, 2 * half, z1 - z0 + .06), (x + .02, 0, (z0 + z1) / 2), .006)]
    n = max(3, int(round(2 * half / 2.2)))
    w = 2 * half / n
    for z in (z0 + r, z1 - r):
        out += [cyl("BOW FENDER", "fender", (x + .05 + r, -half + k * w + .012, z), (x + .05 + r, -half + (k + 1) * w - .012, z), r, by(26, 16, 8), bevel=.05) for k in range(n)]
        for k in range(2 * n):
            y, a = -half + (k + .5) * w / 2, np.linspace(-2.2, 2.2, by(12, 8, 4))
            out.append(tube("FENDER CLAMP", "steel", [(x + .05 + r + (r + .008) * math.cos(t), y, z + (r + .008) * math.sin(t)) for t in a], .016, 5, flat=1.8))
    return boxed(out)


# --------------------------------------------------------------------------------------------- decks
def grating(outline, z, cell=.040, t=.005, h=.028, mat="grating", edge=None):
    """A walked-on grating of real bars both ways inside an outline [(x, y)]."""
    P = ccw(E(outline, float))
    cs = m3.CrossSection([P])
    if light():
        return [part("GRATING", mat, *arrays(cs.extrude(h).translate([0, 0, z])), 30)]
    c = cell if close() else cell * 2
    (x0, y0), (x1, y1) = P.min(0), P.max(0)
    V, T, n = [], [], 0
    top = E([[0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6], [4, 5, 6], [4, 6, 7]])                       # both sides and the top of a bar

    def bars(lo, hi, flip):
        nonlocal n
        for q in np.arange(math.ceil(lo / c) * c, hi, c):
            line = m3.CrossSection([E([(x0 - 1, q - t / 2), (x1 + 1, q - t / 2), (x1 + 1, q + t / 2), (x0 - 1, q + t / 2)]) if not flip
                                    else E([(q - t / 2, y0 - 1), (q + t / 2, y0 - 1), (q + t / 2, y1 + 1), (q - t / 2, y1 + 1)])]) ^ cs
            for poly in line.to_polygons():
                a, b = poly.min(0), poly.max(0)
                A = E([(a[0], a[1], z), (b[0], a[1], z), (b[0], b[1], z), (a[0], b[1], z)])
                V.append(np.concatenate([A, A + [0, 0, h - (.002 if flip else 0)]]))
                T.append(top + n)
                n += 8
    bars(y0, y1, False)
    bars(x0, x1, True)
    out = [part("GRATING", mat, np.concatenate(V), np.concatenate(T), 30)]
    rim = cs - cs.offset(-.03, m3.JoinType.Miter)
    out.append(part("GRATING FRAME", edge or mat, *arrays(rim.extrude(h + .004).translate([0, 0, z - .002])), 30))
    return out


def stairs(foot, top, w=.8, n=5, mat="hull", rail="railing", nose="signal", rails=True):
    """Steps between two points (the lower and the upper edge's middles): stringers, treads of bars with a yellow nose, hand rails."""
    a, b = E(foot, float), E(top, float)
    d = b - a
    flat = E([d[0], d[1], 0])
    run = np.linalg.norm(flat)
    u = flat / run
    s = E([-u[1], u[0], 0])
    R = np.stack([u, s, [0, 0, 1.]], 1)
    out = []
    for k in (-1, 1):
        S = [(-.10, 0), (.14, 0), (run + .02, d[2] - .02), (run + .02, d[2] + .02), (run - .12, d[2] + .02), (-.10, .14)]
        V, T = arrays(side_prism(S, -.006, .006).translate([0, k * w / 2, 0]))
        out.append(part("STAIRS SIDE", mat, V @ R.T + a, T, 30))
    for k in range(1, n + 1):
        t = k / (n + 1)
        c = a + u * run * (t + .02) + E([0, 0, d[2] * k / (n + 1)])
        if light():
            out.append(box("STAIRS TREAD", mat, (.24, w, .03), (0, 0, 0), 0).moved(R, c))
            continue
        m = by(6, 4, 2)
        out += [box("STAIRS TREAD", mat, (.012, w - .02, .032), (-.10 + .22 * (q + .5) / m, 0, 0), .002, seg=0).moved(R, c) for q in range(m)]
        out += [box("STAIRS TREAD", mat, (.23, .012, .032), (0, k2 * (w / 2 - .02), 0), .002, seg=0).moved(R, c) for k2 in (-1, 1)]
        out.append(box("STAIRS NOSE", nose, (.045, w - .03, .038), (-.115, 0, .001), .006).moved(R, c))
    if rails:
        for k in (-1, 1):
            q = s * k * (w / 2 + .012)
            P = [a + q + u * .02, a + q + u * .02 + [0, 0, .92], b + q - u * .05 + [0, 0, .92], b + q - u * .05]
            out.append(tube("STAIRS RAIL", rail, F._soft(P, .10), .021, by(10, 7, 5)))
            if not light():
                out.append(tube("STAIRS RAIL", rail, [a + q + u * .02 + [0, 0, .48], b + q - u * .05 + [0, 0, .48]], .014, by(8, 5, 4)))
    return boxed(out)


def rail(path, h=1.0, rows=(.36, .68), step=1.2, r=.023, mat="railing", low=True, feet=True, lean=0.0):
    """A guard rail whose top bar bends down to the deck at both ends (``low``), posts on foot plates."""
    P = E(path, float)
    up = E([0, lean, h])
    n = by(9, 5, 3)
    line = np.concatenate([[P[0]], P + up, [P[-1]]]) if low else P + up
    out = [tube("RAIL TOP", mat, F._soft(line, .11), r, n)]
    if not light():
        out += [tube("RAIL ROW", mat, F._soft(P + up * k, .09), r * .66, by(7, 4, 3)) for k in rows]
    Q, _ = F.along(P, step * (1.7 if light() else 1))
    for q in Q[1:-1] if low else Q:
        out.append(tube("RAIL POST", mat, [q, q + up], r * .92, n))
    if feet and close():
        out += [cyl("RAIL FOOT", mat, q, q + E([0, 0, .012]), .052, by(8, 6, 6)) for q in Q]
    return boxed(out)


def pad(at, turn=0.0, k=1.0, mat="signal"):
    """A lashing point: a sloping yellow plate with a slot and its bar."""
    if light():
        return []
    a, b, h = .19 * k, .13 * k, .028
    M = m3.Manifold.hull_points(E([(x * a, y * b, 0) for x in (-1, 1) for y in (-1, 1)] + [(x * a * .72, y * b * .62, h) for x in (-1, 1) for y in (-1, 1)]))
    M = M - m3.CrossSection([ccw(rounded([(-.075 * k, -.026 * k), (.075 * k, -.026 * k), (.075 * k, .026 * k), (-.075 * k, .026 * k)], .025 * k, by(4, 1, 1)))]).extrude(.2).translate([0, 0, .004])
    out = [part("LASHING POINT", mat, *arrays(M), 25), F.cyl("LASHING BAR", "steel", (0, -.03 * k, h * .72), (0, .03 * k, h * .72), .009 * k, 6)]
    return F.turned(out, z=turn, t=at)


def manhole(at, r=.32, mat="red", turn=20.0):
    """A round flush hatch: ring, lid, lifting bar."""
    n = by(32, 16, 10)
    if light():
        return F.turned([F.cyl("MANHOLE", mat, (0, 0, 0), (0, 0, .02), r, 8)], z=turn, t=at)
    out = [cyl("MANHOLE RING", "deck", (0, 0, -.01), (0, 0, .014), r * 1.13, n, bevel=.008), cyl("MANHOLE", mat, (0, 0, 0), (0, 0, .022), r, n, bevel=.006)]
    if not light():
        out += [cyl("MANHOLE", mat, (0, 0, .02), (0, 0, .027), r * .62, n, bevel=.004), box("MANHOLE BAR", "steel", (r * .8, .022, .012), (0, 0, .032), .004)]
    if close():
        out += [F.cyl("MANHOLE CUP", "dark", (s * r * .22, s * .02, .026), (s * r * .22, s * .02, .0285), r * .17, 14) for s in (-1, 1)]
    return F.turned(out, z=turn, t=at)


def hatch(at, l=.9, w=.7, h=.16, turn=0.0, mat="hull", lid=None):
    """A hatch on a coaming, with hinges and dogs."""
    lid = lid or mat
    out = [box("HATCH COAMING", mat, (l, w, h), (0, 0, h / 2), .012), box("HATCH LID", lid, (l + .06, w + .06, .045), (0, 0, h + .03), .016)]
    if not light():
        out += [box("HATCH SEAL", "rubber", (l + .02, w + .02, .012), (0, 0, h + .004), .002, seg=0)]
        out += [cyl("HATCH HINGE", "steel", (-l / 2 - .035, y - .05, h + .03), (-l / 2 - .035, y + .05, h + .03), .016) for y in (-w * .3, w * .3)]
        out += [q for y in (-w * .28, w * .28) for q in (box("HATCH DOG", "steel", (.03, .035, .10), (l / 2 + .035, y, h - .02), .006), box("HATCH DOG", "steel", (.09, .028, .014), (l / 2 + .0, y, h + .06), .004))]
        out += [tube("HATCH GRIP", "steel", F._soft([(l * .30, -.08, h + .05), (l * .30, -.08, h + .10), (l * .30, .08, h + .10), (l * .30, .08, h + .05)], .02), .008, 6)]
    return F.turned(out, z=turn, t=at)


def bitts(at, turn=0.0, k=1.0, mat="black"):
    """Double bollards: posts with a lip, a cross bar, a foot plate with its weld."""
    n = by(20, 9, 5)
    out = [box("BITTS FOOT", mat, (.82 * k, .30 * k, .022), (0, 0, .011), .006)]
    for x in (-.24 * k, .24 * k):
        out.append(F.outward(revolve("BITTS", mat, [(0, 0), (.082 * k, 0), (.082 * k, .32 * k), (.104 * k, .335 * k), (.104 * k, .375 * k), (0, .38 * k)] if light() else [(0, 0), (.098 * k, 0), (.084 * k, .02), (.080 * k, .30 * k), (.104 * k, .335 * k), (.104 * k, .365 * k), (.092 * k, .38 * k), (0, .38 * k)], n, "z", 35)).moved(t=(x, 0, .018)))
    out.append(cyl("BITTS BAR", mat, (-.40 * k, 0, .20 * k), (.40 * k, 0, .20 * k), .024 * k))
    return F.turned(out, z=turn, t=at)


def fairlead(at, turn=0.0, k=1.0, mat="black"):
    """A panama fairlead in a bulwark or on the deck's edge."""
    if light():
        return []
    out = [F.outward(tube("FAIRLEAD", mat, [(.17 * k * math.cos(a), 0, .11 * k * math.sin(a) + .14 * k) for a in np.linspace(0, 2 * math.pi, by(20, 12, 8), endpoint=False)], .035 * k, by(8, 6, 5), closed=True)),
           box("FAIRLEAD FOOT", mat, (.42 * k, .12 * k, .05 * k), (0, 0, .022 * k), .01)]
    return F.turned(out, z=turn, t=at)


# --------------------------------------------------------------------------------------------- ropes, hoses, boxes, safety gear
def coil(at, r=.34, turns=5, d=.024, mat="rope", seed=1, tail=True):
    """A rope or hose laid down in rings, not quite neat, its end trailing off (``tail``)."""
    if light():
        return []
    rng = np.random.default_rng(seed)
    n = by(15, 11, 8)
    a = np.arange(turns * n + 1) * 2 * math.pi / n
    k = np.arange(len(a)) / n
    wob = np.interp(k, np.arange(turns + 2), rng.uniform(-.045, .045, turns + 2))
    x0, y0 = (np.interp(k, np.arange(turns + 2), rng.uniform(-.035, .035, turns + 2)) for _ in range(2))
    rr = r + wob
    z = d * .5 + np.floor(k) % 3 * d * .92 + d * .25 * np.sin(a * 1.7)
    P = np.stack([x0 + rr * np.cos(a), y0 + rr * np.sin(a) * .9, z], 1)
    e = P[-1]
    tail = [] if not tail else [e + E([.10, .22, 0]) * s + E([.12 * math.sin(s * 3), 0, d * .5 - e[2]]) * min(1, s) for s in (np.linspace(.12, 2.7, 16) if close() else (.5, 1, 1.6, 2.2, 2.7))]
    return [tube("ROPE" if mat == "rope" else "HOSE", mat, np.concatenate([P, tail]) if tail else P, d / 2, by(6, 4, 4)).moved(t=at)]


def hose(points, r=.02, mat="rubber", node="body"):
    """A hose through some points, smooth between them."""
    return [tube("HOSE", mat, points, r, by(5, 4, 4), node, spline=by(3, 1, 0))]


def crate(at, l=1.2, w=1.0, h=.76, mat="crate", lid="crate", turn=0.0):
    """A pallet box of plastic with ribs, feet and a lid."""
    if light():
        return F.turned([box("CRATE", mat, (l, w, h), (0, 0, h / 2), 0)], z=turn, t=at)
    out = [box("CRATE", mat, (l - .06, w - .06, h - .16), (0, 0, .13 + (h - .16) / 2), .03), box("CRATE LIP", mat, (l, w, .05), (0, 0, h - .05), .014), box("CRATE LID", lid, (l + .015, w + .015, .045), (0, 0, h), .016)]
    out += [box("CRATE RIB", mat, (.03, .035, h - .20), (x, s * (w / 2 - .022), .12 + (h - .2) / 2), .006, seg=by(1, 0, 0)) for s in (-1, 1) for x in np.linspace(-l / 2 + .09, l / 2 - .09, by(6, 5, 0))]
    out += [box("CRATE RIB", mat, (.035, .03, h - .20), (s * (l / 2 - .022), y, .12 + (h - .2) / 2), .006, seg=by(1, 0, 0)) for s in (-1, 1) for y in np.linspace(-w / 2 + .09, w / 2 - .09, by(5, 3, 0))]
    out += [box("CRATE FOOT", mat, (l - .02, .13, .12), (0, y, .06), .012, seg=by(1, 0, 0)) for y in (-w / 2 + .08, 0, w / 2 - .08)]
    out += [box("CRATE LID", lid, (l * .36, w * .74, .014), (s * l * .24, 0, h + .026), .006) for s in (-1, 1)]
    return F.turned(out, z=turn, t=at)


def raft(at, turn=0.0, l=1.32, r=.33, stand="black", h=.34):
    """A life raft: canister with its ribs, joint and straps, on a cradle of tubes."""
    n = by(24, 10, 6)
    rib = [] if light() else [q for x in (-.36, -.18, .18, .36) for q in ((x * l - .022, r), (x * l - .014, r * 1.035), (x * l + .014, r * 1.035), (x * l + .022, r))]
    prof = [(0, -l / 2), (r * .62, -l / 2), (r * .90, -l / 2 + .035), (r, -l / 2 + .11)]
    prof += [(q[1], q[0]) for q in rib if q[0] < 0] + ([] if light() else [(r, -.03), (r * 1.06, -.022), (r * 1.06, .022), (r, .03)]) + [(q[1], q[0]) for q in rib if q[0] > 0]
    prof += [(r, l / 2 - .11), (r * .90, l / 2 - .035), (r * .62, l / 2), (0, l / 2)]
    z = h + r
    out = [F.outward(revolve("RAFT", "white", prof, n, "x", 28)).moved(t=(0, 0, z))]
    if light():
        return F.turned([*out, box("RAFT CRADLE", stand, (l * .6, r * 1.6, h + .04), (0, 0, h / 2), 0)], z=turn, t=at)
    for x in (-l * .27, l * .27):
        a = np.radians(np.linspace(205, 335, by(12, 6, 4)))
        out += [tube("RAFT CRADLE", stand, [(x, (r + .03) * math.cos(t), z + (r + .03) * math.sin(t)) for t in a], .022, by(8, 5, 4)),
                *[tube("RAFT CRADLE", stand, [(x, s * r * .72, z - r * .80), (x, s * r * .85, 0)], .022, by(8, 5, 4)) for s in (-1, 1)]]
        if not light():
            a = np.linspace(-.35, math.pi + .35, by(16, 9, 5))
            out += [tube("RAFT STRAP", "black", [(x + .06, (r + .012) * math.cos(t), z + (r + .012) * math.sin(t)) for t in a], .011, by(5, 4, 3), flat=.5)]
    if not light():
        out += [tube("RAFT CRADLE", stand, [(-l * .27, s * r * .85, .05), (l * .27, s * r * .85, .05)], .016, 6) for s in (-1, 1)]
        out += [box("RAFT LABEL", "black", (.34, .004, .10), (0, r * 1.058, z + .0), .001, seg=0), cyl("RAFT RELEASE", "steel", (l * .27 + .06, r * .95, z - r * .5), (l * .27 + .06, r * 1.12, z - r * .5), .045)]
    return F.turned(out, z=turn, t=at)


def buoy(at, normal, r=.30, bracket="steel"):
    """A lifebuoy on its bracket, with its grab line and reflecting bands."""
    n = by(30, 15, 9)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c = lambda t, q, x=0.0: (x, q * math.cos(t), q * math.sin(t))                                  # noqa: E731
    out = [tube("LIFEBUOY", "orange", [c(t, r) for t in a], .058, by(12, 7, 5), closed=True)]
    if not light():
        for k in range(4):
            m = k * math.pi / 2 + math.pi / 4
            out.append(tube("LIFEBUOY BAND", "white", [c(m + s, r) for s in np.linspace(-.14, .14, by(4, 3, 2))], .061, by(12, 7, 5), caps=False))
        w = np.linspace(0, 2 * math.pi, by(40, 16, 8), endpoint=False)
        out.append(tube("LIFEBUOY LINE", "white", [c(t, r + .062 + .035 * abs(math.sin(2 * (t - math.pi / 4)))) for t in w], .006, by(5, 3, 3), closed=True))
        out += [box("LIFEBUOY BRACKET", bracket, (.10, .05, .02), (-.03, y, -r - .055), .004) for y in (-.12, .12)] + [box("LIFEBUOY BRACKET", bracket, (.02, .34, .05), (-.07, 0, -r - .03), .004)]
    return F.turned(out, z=math.degrees(math.atan2(normal[1], normal[0])), t=E(at, float) + E(normal, float) * .085)


def hydrant(at, turn=0.0):
    """A fire hydrant with its hand wheel and coupling."""
    if light():
        return []
    out = [cyl("HYDRANT", "red", (0, 0, 0), (0, 0, .62), .035), cyl("HYDRANT", "red", (0, 0, 0), (0, 0, .015), .085), cyl("HYDRANT", "red", (0, 0, .52), (.17, 0, .46), .038), cyl("HYDRANT CAP", "bronze", (.16, 0, .464), (.22, 0, .443), .046, 8),
           cyl("HYDRANT STEM", "steel", (0, 0, .62), (0, 0, .70), .010), tube("HYDRANT WHEEL", "red", [(.065 * math.cos(t), .065 * math.sin(t), .70) for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .009, 5, closed=True),
           box("HYDRANT WHEEL", "red", (.12, .012, .010), (0, 0, .70), .002, seg=0), box("HYDRANT WHEEL", "red", (.012, .12, .010), (0, 0, .70), .002, seg=0)]
    return F.turned(out, z=turn, t=at)


def cabinet(at, normal, w=.55, h=.65, d=.22, mat="red", sign="white"):
    """A box on a wall or a rail: hose, fire extinguisher, switches."""
    out = [box("CABINET", mat, (d, w, h), (d / 2, 0, 0), .018)]
    if not light():
        out += [box("CABINET DOOR", mat, (.018, w - .035, h - .035), (d + .006, 0, 0), .006), box("CABINET LATCH", "steel", (.02, .03, .07), (d + .02, w * .40, 0), .005)]
        if sign:
            out += [box("CABINET SIGN", sign, (.003, w * .42, w * .42), (d + .017, -w * .05, h * .10), .0005, seg=0)]
    return F.turned(out, z=math.degrees(math.atan2(normal[1], normal[0])), t=at)


def louvre(wall, a, b, w, h, mat="louvre", n=None):
    """An air grille let into a wall: frame, slanting blades, dark behind them. ``a``, ``b``: its lower left corner in the wall's metres."""
    R = np.stack([wall.n, wall.u, wall.v], 1)
    o = wall.space(E([a + w / 2, b + h / 2], float), 0)
    out = [box("GRILLE", "dark", (.01, w - .02, h - .02), (.004, 0, 0), .001, seg=0)]
    if light():
        return [box("GRILLE", mat, (.03, w, h), (.012, 0, 0), 0).moved(R, o)]
    out += [box("GRILLE FRAME", mat, (.055, .045, h), (.022, s * (w / 2 - .02), 0), .006) for s in (-1, 1)] + [box("GRILLE FRAME", mat, (.055, w, .045), (.022, 0, s * (h / 2 - .02)), .006) for s in (-1, 1)]
    n = n or max(3, int(h / by(.055, .085, .2)))
    one = F.turned([box("GRILLE BLADE", mat, (.055, w - .07, .006), (0, 0, 0), .001, seg=0)], y=38)
    out += [q.moved(t=(.024, 0, -h / 2 + .05 + (h - .10) * (k + .5) / n)) for k in range(n) for q in one]
    return [p.moved(R, o) for p in out]


def cooler(at, turn=0.0, w=.95, h=.72, d=.36):
    """The outside part of an air conditioner: box, round grille, fan, feet."""
    out = [box("AIR UNIT", "white", (d, w, h), (0, 0, h / 2 + .08), .03)]
    if not light():
        c = E([d / 2 + .004, -w * .14, h / 2 + .08])
        out += [cyl("AIR UNIT FAN", "dark", c - E([.01, 0, 0]), c + E([.002, 0, 0]), h * .39, by(28, 16, 8))]
        out += [tube("AIR UNIT GRILLE", "white", [c + E([.014, q * math.cos(t), q * math.sin(t)]) for t in np.linspace(0, 2 * math.pi, by(18, 12, 8), endpoint=False)], .006, by(3, 3, 3), closed=True) for q in np.linspace(h * .10, h * .40, by(6, 2, 1))]
        out += [box("AIR UNIT GRILLE", "white", (.012, .012, h * .8), c + E([.012, 0, 0]), .002, seg=0), box("AIR UNIT GRILLE", "white", (.012, h * .8, .012), c + E([.012, 0, 0]), .002, seg=0)]
        out += [box("AIR UNIT FOOT", "steel", (d + .06, .05, .08), (0, s * w * .36, .04), .004) for s in (-1, 1)]
    return F.turned(out, z=turn, t=at)


def pipe(path, r=.03, mat="house", clips=.9):
    """A pipe or cable tray along a wall with its clips."""
    out = [tube("PIPE", mat, F._soft(path, r * 3), r, by(10, 7, 4))]
    if close():
        Q, _ = F.along(path, clips)
        out += [cyl("PIPE CLIP", "steel", q - E([0, 0, .012]), q + E([0, 0, .012]), r * 1.25, 10) for q in Q[1:-1]]
    return out


def mats():
    """A few heavy rubber mats thrown down, the top one folded over."""
    if light():
        return []
    out = [m for k, (t, x, y) in enumerate(((8, 0, 0), (-5, .06, .05), (14, -.05, .10))) for m in F.turned([box("MAT", "rubber", (1.55, .95, .022), (0, 0, .012 + .024 * k), .005)], z=t, t=(x, y, 0))]
    a = np.linspace(-math.pi / 2, math.pi / 2, by(12, 7, 4))
    P = [(-.6, 0, .085), (.35, 0, .085), *[(.55 + .10 * math.cos(q), 0, .185 + .10 * math.sin(q)) for q in a], (.2, 0, .30), (-.05, 0, .24)]
    S = [(-.011, -.45), (.011, -.45), (.011, .45), (-.011, .45)]
    t = np.gradient(E(P), axis=0)
    up = np.stack([-t[:, 2], 0 * t[:, 0], t[:, 0]], 1)
    return out + F.turned([F.outward(bar("MAT", "rubber", P, S, up, angle=30))], z=22, t=(.05, .15, 0))


# --------------------------------------------------------------------------------------------- what hangs on a wall (a, b: metres on the wall, to the right and up)
def _onto(parts, wall, a, b, d=0.0):
    """Parts made with x out of the wall, y to the right, z up."""
    return [q.moved(np.stack([wall.n, wall.u, wall.v], 1), wall.space(E([a, b], float), d)) for q in parts]


def wall_lamp(wall, a, b, r=.10):
    """A round bulkhead lamp behind its guard."""
    if light():
        return []
    out = [cyl("WALL LAMP", "steel", (0, 0, 0), (.035, 0, 0), r), cyl("WALL LAMP GLASS", "white", (.03, 0, 0), (.075, 0, 0), r * .82, r2=r * .62, bevel=.01)]
    out += [tube("WALL LAMP", "steel", [(.035, s * r * .93, z * r) for z in (0,)] + [(.085, s * r * .45, 0), (.085, 0, 0)], .006, 5) for s in (-1, 1)]
    return _onto(out, wall, a, b)


def wall_box(wall, a, b, w, h, d=.12, mat="louvre", label=None, pipe_to=None):
    """A switch box on spacers, with its lid, a label and a cable up or down (``pipe_to``: metres along the wall's height)."""
    if light():
        return []
    out = [box("WALL BOX", mat, (d, w, h), (d / 2 + .012, 0, 0), .012), box("WALL BOX", mat, (.012, w - .03, h - .03), (d + .016, 0, 0), .004)]
    out += [F.cyl("WALL BOX", "steel", (d + .02, y * (w / 2 - .035), z * (h / 2 - .035)), (d + .027, y * (w / 2 - .035), z * (h / 2 - .035)), .008, 6) for y in (-1, 1) for z in (-1, 1)] if close() else []
    if label:
        out.append(box("WALL SIGN", label, (.002, w * .5, h * .22), (d + .024, 0, h * .14), .0005, seg=0))
    if pipe_to is not None:
        z = pipe_to - b
        out += [cyl("WALL CABLE", "black", (d * .5, w * .2, math.copysign(h / 2, z)), (d * .5, w * .2, math.copysign(h / 2 + .04, z)), .018), tube("WALL CABLE", "black", [(d * .5, w * .2, math.copysign(h / 2, z)), (.02, w * .2, math.copysign(h / 2 + .12, z)), (.02, w * .2, z)], .010, 6)]
    return _onto(out, wall, a, b)


def sign(wall, a, b, w, h, mat="white", mark=None):
    """A plate with a sign; ``mark``: the colour of the picture on it."""
    if light():
        return []
    out = [box("WALL SIGN", mat, (.004, w, h), (.004, 0, 0), .001, seg=0)]
    if mark:
        out.append(box("WALL SIGN", mark, (.002, w * .55, h * .55), (.0072, 0, 0), .0005, seg=0))
    return _onto(out, wall, a, b)


def extinguisher(wall, a, b):
    """A fire extinguisher in its bracket."""
    if light():
        return []
    n = by(16, 8, 6)
    out = [F.outward(revolve("EXTINGUISHER", "red", [(0, 0), (.075, 0), (.08, .02), (.08, .44), (.055, .50), (.025, .52), (0, .52)], n, "z", 35)).moved(t=(.10, 0, 0)), cyl("EXTINGUISHER", "black", (.10, 0, .52), (.10, 0, .56), .022),
           box("EXTINGUISHER", "black", (.12, .02, .02), (.13, 0, .575), .004), tube("EXTINGUISHER", "rubber", [(.11, .02, .55), (.12, .09, .50), (.12, .10, .25), (.12, .095, .08)], .010, 6), box("EXTINGUISHER", "steel", (.03, .19, .03), (.015, 0, .34), .004), box("WALL SIGN", "white", (.001, .07, .13), (.1805, 0, .27), .0003, seg=0)]
    return _onto(out, wall, a, b)


def drip(wall, a0, a1, b, d=.045, mat="house"):
    """The little gutter over a window or door: an angle, its ends turned down."""
    if light():
        return []
    w = a1 - a0
    out = [box("DRIP EDGE", mat, (d, w, .006), (d / 2, 0, 0), .002, seg=0), box("DRIP EDGE", mat, (.006, w, .022), (d, 0, .008), .002, seg=0)]
    out += [box("DRIP EDGE", mat, (d, .006, .07), (d / 2, s * w / 2, -.03), .002, seg=0) for s in (-1, 1)]
    return _onto(out, wall, (a0 + a1) / 2, b)


def grab(wall, a0, a1, b, mat="railing", r=.015, step=1.1):
    """A hand rail along a wall, on its feet."""
    if light():
        return []
    n = max(1, int(round((a1 - a0) / step)))
    out = [tube("GRAB RAIL", mat, [(.075, a0, 0), (.075, a1, 0)], r, by(9, 6, 4))]
    out += [q for y in np.linspace(a0 + .04, a1 - .04, n + 1) for q in (tube("GRAB RAIL", mat, [(0, y, -.05), (.05, y, -.03), (.075, y, 0)], r * .7, by(6, 4, 4)), *([cyl("GRAB RAIL", mat, (0, y, -.05), (.008, y, -.05), .032)] if close() else []))]
    return _onto(out, wall, 0, b)


def moulding(path, r=.020, mat="house", closed=False):
    """A half-round bar welded along a line."""
    return [tube("HOUSE MOULDING", mat, path, r, by(8, 5, 4), closed=closed)]


def hose_reel(wall, a, b, r=.26, detailed=False):
    """A red wash-down hose on its reel."""
    if light():
        return []
    n = by(30, 18, 8)
    out = [cyl("HOSE REEL", "red", (x, 0, 0), (x + .012, 0, 0), r, n) for x in (.06, .24)] + [cyl("HOSE REEL", "steel", (0, 0, 0), (.29, 0, 0), .035)]
    if detailed:
        # One continuous helix with room between turns, on a drum between flanges.
        t = np.linspace(0, 8*math.pi, 137)
        path = np.column_stack((np.linspace(.09, .22, len(t)), (r-.07)*np.cos(t), (r-.07)*np.sin(t)))
        out += [cyl("REEL DRUM", "red", (.07, 0, 0), (.24, 0, 0), r-.083, n), tube("HOSE", "rubber", path, .014, 10)]
        return _onto(out, wall, a, b)
    out += [tube("HOSE", "rubber", [(.09 + .13 * (k % by(16, 6, 3)) / by(15, 8, 2), (r - .07 + .012 * (k // by(16, 6, 3) % 2)) * math.cos(t), (r - .07) * math.sin(t)) for k, t in enumerate(np.arange(by(16, 6, 3) * 6) * 2 * math.pi / 14)], .014, 5)]
    return _onto(out, wall, a, b)


def strap(points, w=.05, mat="crate_blue"):
    """A lashing strap pulled over cargo."""
    P = E(points, float)
    t = np.gradient(P, axis=0)
    side = E([0, 1., 0]) if abs(t[:, 1]).max() < .5 * abs(t).max() else E([1., 0, 0])
    up = np.cross(t, side)
    up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-9)
    return [] if light() else [F.outward(bar("STRAP", mat, P, [(-.0015, -w / 2), (.0015, -w / 2), (.0015, w / 2), (-.0015, w / 2)], up, angle=30))]


# --------------------------------------------------------------------------------------------- what is painted or stuck on a surface
def patch(place, outline, mat, off=.004, name="MARKING", cell=.30):
    """A flat shape [(s, t)] laid on a curved surface: ``place(s, t)`` -> (point, normal)."""
    return _laid(place, m3.CrossSection([ccw(E(outline, float))]), mat, off, name, cell)


def _laid(place, cs, mat, off, name, cell, whole=False):
    """What of the flat shape finds a place: where ``place`` gives none (beside the hull, over its edge) or jumps to a surface behind it, nothing is
    drawn. ``whole``: None as soon as a bit of it has no place."""
    M = cs.extrude(.01)
    M = M.refine_to_length(cell) if not light() else M
    me = M.to_mesh64()
    V, T = np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts, int)
    T = T[(V[T][:, :, 2] > .009).all(1)]
    u, inv = np.unique(T, return_inverse=True)
    flat = V[u][:, :2]
    got = [place(*q) for q in flat]
    there = np.array([g is not None for g in got])
    P, N = E([g[0] if g else (0, 0, 0) for g in got], float), E([g[1] if g else (0, 0, 1) for g in got], float)
    T = inv.reshape(-1, 3)
    long = lambda A: np.linalg.norm(A[T] - A[T[:, (1, 2, 0)]], axis=2)                             # noqa: E731
    keep = there[T].all(1) & (long(P) < 4 * long(flat) + .10).all(1)
    if not keep.all():
        if whole or not keep.any():
            return None if whole else []
        T = T[keep]
        u, inv = np.unique(T, return_inverse=True)
        P, N, T = P[u], N[u], inv.reshape(-1, 3)
    f = np.einsum("ij,ij->i", np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), N[T[:, 0]]) < 0
    T[f] = T[f][:, ::-1]
    return [Part(name, mat, P + N * off, T, N)]


def letters(text, h, place, mat="mark", name="NAME", bold=.15, off=.004, cell=.30):
    """A painted text of whole letters with round joints (``fit.letters`` lays loose strokes over one another: seen at 0.4 m high). A text that does
    not fit where it is meant (a long name on a short bow) is moved along a little, then made smaller; a letter that finds no place even then is
    left out and the log says so. Never an error."""
    if light():
        return []
    for k in (1.0, .85, .7, .55, .4):
        for along in (0.0, .8, -.8, 1.6, -1.6, 2.4, -2.4):
            got = _text(text, h * k, (lambda s, t, d=along * h: place(s + d, t)) if along else place, mat, name, bold, off, True, cell)
            if got is not None:
                return got
    logging.getLogger("fresing.boats").warning("%s: not every letter of '%s' has a place here; the others are painted without them", name.capitalize(), text)
    return _text(text, h * .4, place, mat, name, bold, off, False, cell)


def _text(text, h, place, mat, name, bold, off, whole, cell):
    from ..ship_hull import _STROKES
    out, x = [], 0.0
    n = by(12, 8, 6)
    c = h * bold / 2
    for ch in text:
        cs, k = m3.CrossSection(), 1.38 if ch in "MW" else 1.0
        for q in _STROKES.get(ch, "").split(","):
            P = E([(int(a[0]) / 10 * h * k, int(a[1]) / 9 * h) for a in q.split()], float).reshape(-1, 2)
            for a, b in zip(P, P[1:]):
                d = (b - a) / max(np.linalg.norm(b - a), 1e-9)
                v = E([-d[1], d[0]]) * c
                cs = cs + m3.CrossSection([ccw([a + v, a - v, b - v, b + v])])
            for a in P:
                cs = cs + m3.CrossSection.circle(c, n).translate(tuple(a))
        if cs.is_empty():
            x += h * .42
            continue
        x0, _y0, x1, _y1 = cs.bounds()
        out.append((cs, x - x0))
        x += x1 - x0 + h * .13
    half = (x - h * .13) / 2
    parts = []
    for cs, dx in out:
        got = _laid(place, cs.translate((dx - half, 0)), mat, off, name, cell, True)
        if got is None:
            if whole:
                return None
            continue
        parts += got
    return parts


def hazard(place, w, h, stripe=.14, a="signal", b="black"):
    """A field of slanting yellow and black stripes."""
    out = patch(place, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], a, .003)
    if not light():
        cs = m3.CrossSection([E([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])])
        for s in np.arange(-w / 2 - h, w / 2, stripe * 2):
            for q in (m3.CrossSection([E([(s, -h / 2), (s + stripe, -h / 2), (s + stripe + h, h / 2), (s + h, h / 2)])]) ^ cs).to_polygons():
                out += patch(place, q, b, .0055)
    return boxed(out)


def flat(o, u, v):
    """``place`` for a flat surface."""
    o, u, v = E(o, float), E(u, float), E(v, float)
    n = np.cross(u, v)
    return lambda s, t: (o + u * s + v * t, n)


# --------------------------------------------------------------------------------------------- the folding crane
class Crane:
    """A folding deck crane, the kind that lies down beside itself: foot, slewing housing with its two rack cylinders, a head of plate that leans
    back, a deep boom, a jib folded alongside it with two telescopes, winch, sheave and hook. The lifting ram stands in the head, the folding ram
    lies on the boom and turns a lever on the jib's shaft. Made in any pose (degrees over level: ``boom``, ``jib``; ``out`` metres of
    telescope; ``slew`` from the bow to port); ``to(boom, jib, out, slew)`` gives every moving part's value for another pose, rams and rods
    included. ``REST`` = folded on its cradle, ``fold`` = the side the jib lies on (+1 port)."""
    REST, WORK = (-57.0, 123.0, 0.0), (46.0, 9.0, 1.1)

    def __init__(self, at, k=1.0, slew=0.0, boom=None, jib=None, out=0.0, mat="lift", node="crane", fold=-1, detailed=False):
        boom, jib = (self.REST[0] if boom is None else boom), (self.REST[1] if jib is None else jib)
        self.at, self.k, self.pose, self.mat, self.node, self.fold = E(at, float), k, (boom, jib, out, slew), mat, node, fold
        self.detailed = detailed
        self.L1, self.L2 = 2.50 * k, 2.05 * k
        self.A = E([-.36, 2.72]) * k                                                                 # the boom's pin (x forward, z up)
        self.B, self.C = E([.12, .92]) * k, E([.55, -.27]) * k                                       # the lifting ram: in the head, under the boom
        self.D, self.G = E([.86, .27]) * k, E([.27, -.04]) * k                                       # the folding ram: on the boom, on the jib's lever
        self.dy = .285 * k * fold

    @staticmethod
    def _rot(d):
        a = math.radians(d)
        return E([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])

    def points(self, boom, jib):
        R1, R2 = self._rot(boom), self._rot(jib)
        el = self.A + R1 @ E([self.L1, 0])
        return dict(A=self.A, B=self.B, C=self.A + R1 @ self.C, D=self.A + R1 @ self.D, elbow=el, G=el + R2 @ self.G, R1=R1, R2=R2)

    def to(self, boom, jib, out=0.0, slew=None):
        """{node: value} from the pose it was made in to this one."""
        b0, j0, o0, s0 = self.pose
        p, q, n = self.points(b0, j0), self.points(boom, jib), self.node
        ang = lambda v: math.degrees(math.atan2(v[1], v[0]))                                         # noqa: E731
        wrap = lambda a: (a + 180) % 360 - 180                                                       # noqa: E731
        r1 = [ang(x["C"] - x["B"]) for x in (p, q)]
        r2 = [ang(x["R1"].T @ (x["G"] - x["D"])) for x in (p, q)]
        return {n + "_slew": (slew if slew is not None else s0) - s0, n + "_boom": boom - b0, n + "_jib": wrap((jib - boom) - (j0 - b0)), n + "_out1": (out - o0) / 2, n + "_out2": (out - o0) / 2,
                n + "_hook": wrap(-(jib - j0)), n + "_ram1": wrap(r1[1] - r1[0]), n + "_rod1": np.linalg.norm(q["C"] - q["B"]) - np.linalg.norm(p["C"] - p["B"]),
                n + "_ram2": wrap(r2[1] - r2[0]), n + "_rod2": np.linalg.norm(q["G"] - q["D"]) - np.linalg.norm(p["G"] - p["D"])}

    def _slab(self, name, S, y, t, r=.035, mat=None):
        """A plate of the crane: its outline from the side, ``y`` its middle, ``t`` its thickness (all before ``k``)."""
        k = self.k
        return part(name, mat or self.mat, *arrays(side_prism(E(rounded(S, r, by(5, 2, 1))) * k, (y - t / 2) * k, (y + t / 2) * k)), 28)

    def build(self):
        """-> (parts, moves)"""
        k, m, n, sd = self.k, self.mat, self.node, self.fold
        boom, jib, out, slew = self.pose
        p = self.points(boom, jib)
        flat3 = lambda q, y=0.0: E([q[0], y, q[1]])                                                   # noqa: E731
        ring = by(14, 10, 0)
        fixed = [box("CRANE FOOT", "steel", (.92 * k, .92 * k, .03), (0, 0, .015), .004), box("CRANE FOOT", m, (.80 * k, .80 * k, .05), (0, 0, .055), .008), m_cone("CRANE HOUSING", m, .31 * k, .25 * k, .08, .60 * k)]
        for a in np.arange(ring) * 2 * math.pi / max(ring, 1):
            fixed.append(F.cyl("CRANE BOLT", "steel", (.36 * k * math.cos(a), .36 * k * math.sin(a), .08), (.36 * k * math.cos(a), .36 * k * math.sin(a), .125), .02 * k, 6))
        fixed.append(box("CRANE HOUSING", m, (.50 * k, .56 * k, .26 * k), (0, 0, .44 * k), .03))
        for x in (-.19, .19):                                                                      # the rack cylinders that turn it
            fixed += [cyl("CRANE RACK", "red", (x * k, -.66 * k, .44 * k), (x * k, .66 * k, .44 * k), .082 * k, by(20, 12, 6), bevel=.012)]
            fixed += [cyl("CRANE RACK CAP", "black", (x * k, s * .66 * k, .44 * k), (x * k, s * .70 * k, .44 * k), .062 * k) for s in (-1, 1)]
        post = [cyl("CRANE RING", "steel", (0, 0, .59 * k), (0, 0, .65 * k), .235 * k, by(30, 18, 8)), m_cone("CRANE POST", m, .205 * k, .19 * k, .65 * k, 1.10 * k)]
        S = [(-.25, .96), (.24, .84), (.27, 1.04), (.16, 1.24), (-.02, 1.75), (-.13, 2.62), (-.20, 2.88), (-.46, 2.92), (-.57, 2.70), (-.52, 1.95), (-.38, 1.35)]
        head = side_prism(E(rounded(S, .05, by(5, 3, 1))) * k, -.205 * k, .205 * k) - side_prism(E([(x + .055, z) for x, z in S]) * k, -.180 * k, .180 * k)
        post.append(part("CRANE HEAD", m, *arrays(head), 28))
        if not light():                                                                                  # doublers round the pins and a web low down
            post += [self._slab("CRANE HEAD", [(-.52, 2.56), (-.18, 2.50), (-.20, 2.86), (-.45, 2.90)], s * .211, .016, .09) for s in (-1, 1)]
            post += [self._slab("CRANE HEAD", [(-.02, .84), (.23, .82), (.24, 1.0), (.06, 1.12), (-.03, 1.02)], s * .211, .016, .05) for s in (-1, 1)]
            for q in range(by(5, 2, 0)):                                                               # hoses up its back, each hanging its own way, over the pin into the boom
                y, o = (-.064 + .032 * q) * k, (.0, .035, .012, .045, .02)[q]
                P = [(-.30, .86), (-.42 - o, 1.15), (-.415, 1.40), (-.53 - o, 1.72), (-.60 - o, 2.15), (-.605, 2.52), (-.60 - o, 2.80), (-.44, 3.00 + o), (-.24, 2.985 + o), (-.10, 2.86)]
                if self.detailed:
                    # Terminate on the fixed port of the rotary union behind the lifting pin.
                    P[6:] = [(-.68-o, 2.70), (-.65, 2.84)]
                post.append(tube("CRANE HOSE", "rubber", [(u * k, y + (.012 * k if i % 3 == 1 else 0) * (-1) ** q, v * k) for i, (u, v) in enumerate(P)], .0105 if q % 2 else .013, by(5, 4, 4), spline=by(2, 1, 0)))
            if self.detailed:
                post.append(box("LIFT MANIFOLD", "steel", (.10*k, .20*k, .12*k), (-.65*k, 0, 2.86*k), .013))
                for s in (-1, 1):
                    post.append(box("MANIFOLD FOOT", "steel", (.24*k, .022*k, .065*k), (-.54*k, s*.187*k, 2.85*k), .006))
                post.append(cyl("MANIFOLD BEARER", "steel", (-.65*k, -.19*k, 2.85*k), (-.65*k, .19*k, 2.85*k), .022*k))
            post += [box("CRANE CLAMP", "steel", (.045 * k, .19 * k, .03 * k), (x * k, 0, z * k), .006) for x, z in ((-.41, 1.40), (-.60, 2.52))]
        post += self._pin(self.A, .235, .055) + self._pin(self.B, .235, .040)
        # the boom, along x from its pin
        S = [(-.15, .10), (-.05, .15), (.55, .205), (1.5, .185), (2.20, .15), (2.60, .125), (2.64, 0), (2.58, -.115), (2.20, -.15), (.95, -.235), (.66, -.345), (.46, -.355), (.30, -.24), (-.10, -.13)]
        M = side_prism(E(rounded(S, .05, by(5, 3, 1))) * k, -.135 * k, .135 * k)
        M = M - side_prism(E([(2.12, .5), (2.12, -.04), (2.9, -.04), (2.9, .5)]) * k, -.055 * k, .055 * k)      # where the lever swings
        M = M - side_prism(E([(.36, -.5), (.36, -.15), (.74, -.15), (.74, -.5)]) * k, -.085 * k, .085 * k)     # where the lifting ram pushes
        if self.detailed:
            # The folding cylinder lies between the cheeks. Leave the lower web below it.
            aperture = E([(.74, .55), (.74, .12), (1.97, -.09), (2.12, -.46), (2.8, -.46), (2.8, .55)]) * k
            M -= side_prism(aperture, -.092*k, .092*k)
            # Space between the two ears for the lift cylinder at rest.
            M -= side_prism(E([(.32, -.50), (.32, -.145), (.68, -.145), (1.20, -.215), (1.20, -.5)]) * k, -.102*k, .102*k)
        b = [part("CRANE BOOM", m, *arrays(M), 28)]
        if not light():
            for s in (-1, 1):
                b += [self._slab("CRANE BOOM", [(-.12, -.10), (.34, -.20), (.42, .165), (-.06, .13)], s * .141, .014, .06), self._slab("CRANE BOOM", [(2.18, -.125), (2.60, -.10), (2.61, .10), (2.10, .135)], s * .141, .014, .06),
                      self._slab("CRANE BOOM", [(.40, -.335), (.70, -.325), (.76, -.13), (.46, -.13)], s * .141, .014, .04), self._slab("CRANE LUG", [(.74, .17), (.98, .17), (.93, .33), (.80, .33)], s * .075, .02, .04)]
        b += self._pin(E([.55, -.27]) * k, .165, .040) + self._pin(self.D, .11, .034)
        if close():
            for s in (-1, 1):
                b += bead([(.45 * k, s * .137 * k, .185 * k), (2.05 * k, s * .137 * k, .14 * k)], .006, m)
        if not light():                                                                                  # hoses along the boom, held by clamps
            for q in range(by(6, 2, 0)):
                y = (-.055 + .022 * q) * k
                b.append(tube("CRANE HOSE", "rubber", [(-.20 * k, y, -.10 * k), (-.19 * k, y, .06 * k), (-.07 * k, y, .19 * k), (.35 * k, y, .235 * k), (.62 * k, y, .245 * k)], .012, by(5, 4, 4), spline=by(3, 1, 0)))
            b.append(box("CRANE JUNCTION", "black", (.10 * k, .17 * k, .055 * k), (.66 * k, 0, .232 * k), .008))      # the hoses go into a block and out of its side
            for q in range(by(4, 1, 0)):
                y = -sd * (.150 + .024 * (q % 2)) * k
                b.append(tube("CRANE HOSE", "rubber", [(.66 * k, -sd * .07 * k, .235 * k), (.72 * k, -sd * .11 * k, .225 * k), (.80 * k, y, .13 * k), (1.10 * k, y, (.05 + .026 * (q // 2)) * k), (2.0 * k, y, (.03 + .026 * (q // 2)) * k), (2.45 * k, y, .02 * k), (2.70 * k, y * .6, .10 * k)], .010, by(5, 4, 4), spline=by(3, 1, 0)))
            b += [box("CRANE CLAMP", "black", (.04 * k, .05 * k, .09 * k), (x * k, -sd * .165 * k, .045 * k), .006) for x in (1.20, 1.65, 2.05)]
            b += [box("CRANE SIGN", "white", (.34 * k, .004, .10 * k), (1.35 * k, -sd * .1375 * k, -.09 * k), .001, seg=0)]
            b += [] if not close() else [q for s in (-1, 1) for q in letters("SWL 990 KG  6 M" if s < 0 else "CLEAR OF THE LOAD", .075 * k, lambda u, v, s=s: (E([1.45 * k - s * u, s * .139 * k, .035 * k - .03 * u * -s + v]), E([0., s, 0])), "black", "CRANE SIGN", off=.001)]
        # the jib, along x from the elbow, beside the boom; its lever between the boom's cheeks
        dy = self.dy
        j = [beam("CRANE JIB", m, (.02 * k, 0), (self.L2, 0), .185 * k, .27 * k, .175 * k, .235 * k), self._slab("CRANE LEVER", [(-.09, -.09), (.05, -.10), (.34, -.10), (.36, .02), (.05, .10), (-.08, .08)], 0, .07, .05)]
        for q in j[:1]:
            q.V = q.V + [0, dy, 0]
        S = [(-.17, -.12), (.10, -.18), (.62, -.155), (.70, .12), (.12, .17), (-.14, .13)]
        j += [self._slab("CRANE JIB", S, (dy / k) + s * .100, .018, .07) for s in (-1, 1)]
        j += [q.moved(t=(0, dy * .5, 0)) for q in self._pin(E([0, 0]), .275, .052)] + self._pin(self.G, .09, .030)
        side = dy + sd * .0925 * k
        if not light():
            j += [box("CRANE COLLAR", m, (.09 * k, .215 * k, .275 * k), (self.L2 - .02 * k, dy, 0), .012)]
            u = dy
            j += [cyl("CRANE TELESCOPE RAM", m, (.22 * k, u, -.200 * k), (1.62 * k, u, -.185 * k), .058 * k, by(20, 12, 6), bevel=.008), cyl("CRANE TELESCOPE RAM", m, (1.52 * k, u, -.186 * k), (1.62 * k, u, -.185 * k), .070 * k, by(20, 12, 6), bevel=.008),
                  cyl("CRANE ROD", "chrome", (1.62 * k, u, -.185 * k), (2.02 * k, u, -.182 * k), .032 * k)]
            j += [cyl("CRANE REEL", "white", (1.02 * k, side, .02 * k), (1.02 * k, side + sd * .085 * k, .02 * k), .15 * k, by(30, 18, 8), bevel=.014), cyl("CRANE REEL", "black", (1.02 * k, side + sd * .08 * k, .02 * k), (1.02 * k, side + sd * .095 * k, .02 * k), .055 * k)]
            j += [cyl("CRANE WINCH", "black", (.58 * k, side, .10 * k), (.58 * k, side + sd * .20 * k, .10 * k), .125 * k, by(28, 16, 8), bevel=.02), cyl("CRANE WINCH", "steel", (.58 * k, side + sd * .20 * k, .10 * k), (.58 * k, side + sd * .23 * k, .10 * k), .06 * k)]
            j += [tube("CRANE HOSE", "rubber", [(-.12 * k, dy if self.detailed else dy * .4, .10 * k), (.02 * k, dy + (y - .02) * k, .215 * k), (.30 * k, dy + y * k, .165 * k), (.95 * k, dy + y * k, .155 * k), (1.75 * k, dy + y * k, .150 * k)], .010, by(5, 4, 4), spline=by(3, 1, 0)) for y in np.linspace(-.04, .04, by(4, 2, 0))]
            j += [tube("CRANE PIPE", "steel", [(1.20 * k, side + sd * .012, (z + .02) * k), (1.90 * k, side + sd * .012, z * k)], .008, 6) for z in (-.02, -.05, .06)[:by(3, 2, 0)]]
            j += [box("CRANE LAMP", "black", (.09 * k, .10 * k, .08 * k), (self.L2 - .16 * k, side + sd * .06 * k, .06 * k), .012)]
            j += [] if not close() else letters("NO 2", .09 * k, lambda u, v: (E([1.72 * k - sd * u, side + sd * .002, .01 * k + v]), E([0., sd, 0])), "black", "CRANE SIGN", off=.001)
        L = self.L2
        o = out / 2
        t1 = [beam("CRANE TELESCOPE", m, (L * .30 + o, 0), (L + .15 * k + o, 0), .140 * k, .185 * k, .140 * k, .185 * k), box("CRANE COLLAR", m, (.05 * k, .165 * k, .21 * k), (L + .14 * k + o, 0, 0), .008)]
        t2 = [beam("CRANE TELESCOPE", m, (L * .34 + 2 * o, 0), (L + .30 * k + 2 * o, 0), .105 * k, .140 * k, .105 * k, .140 * k)]
        t2 += [part("CRANE TIP", m, *arrays(side_prism((E(rounded([(-.10, -.07), (.10, -.13), (.24, -.10), (.27, .02), (.16, .10), (-.10, .07)], .04, by(4, 2, 1))) * k + [L + .30 * k + 2 * o, 0]), (s * .068 - .009) * k, (s * .068 + .009) * k)), 28) for s in (-1, 1)]
        tip = E([L + .46 * k + 2 * o, -.02 * k])
        t2 += [cyl("CRANE SHEAVE", "steel", (tip[0], -.025 * k, tip[1]), (tip[0], .025 * k, tip[1]), .085 * k, by(24, 14, 8))] + self._pin(tip, .085, .024)
        t1, t2 = [q.moved(t=(0, dy, 0)) for q in t1], [q.moved(t=(0, dy, 0)) for q in t2]
        parts = list(fixed)

        def put(got, node, R, at):
            Q = E([[R[0, 0], 0, R[0, 1]], [0, 1, 0], [R[1, 0], 0, R[1, 1]]])
            parts.extend(x.moved(Q, flat3(at), node=node) for x in got)
        I = np.eye(2)
        put(post, n + "_slew", I, E([0, 0]))
        put(b, n + "_boom", p["R1"], p["A"])
        put(j, n + "_jib", p["R2"], p["elbow"])
        put(t1, n + "_out1", p["R2"], p["elbow"])
        put(t2, n + "_out2", p["R2"], p["elbow"])
        hang = p["elbow"] + p["R2"] @ tip
        turn = by(14, 9, 5)
        drop = .30 if abs(boom - self.REST[0]) < 1 else 1.5                                             # (hook block under the sheave: rope, ball, hook)
        hook = [cyl("CRANE ROPE", "black", (0, 0, -.07 * k), (0, 0, -drop * k), .007, 6), cyl("CRANE BALL", "red", (0, 0, -(drop - .02) * k), (0, 0, -(drop + .17) * k), .062 * k, bevel=.025), cyl("CRANE SWIVEL", "steel", (0, 0, -(drop + .16) * k), (0, 0, -(drop + .24) * k), .022 * k),
                tube("CRANE HOOK", "signal", [(0, 0, -(drop + .22) * k), (0, 0, -(drop + .28) * k), *[(.062 * k * math.sin(a), 0, -(drop + .342) * k + .062 * k * math.cos(a)) for a in np.linspace(.2, 4.3, turn)]], np.r_[.020 * k, .020 * k, np.linspace(.024, .010, turn) * k], by(8, 5, 4))]
        # Lead over an outboard sheave so the hook clears both sliding sections while unfolding.
        lead = sd*.25*k if self.detailed else 0
        if self.detailed:
            put([cyl("SHEAVE PIN", "steel", (tip[0], dy, tip[1]), (tip[0], dy+lead+sd*.04*k, tip[1]), .024*k),
                 cyl("LEAD SHEAVE", "steel", (tip[0], dy+lead-.026*k, tip[1]), (tip[0], dy+lead+.026*k, tip[1]), .085*k)],
                n + "_out2", p["R2"], p["elbow"])
        put([q.moved(t=(0, dy+lead, 0)) for q in hook], n + "_hook", I, hang)
        axes = []
        for i, (a, c, r, share) in enumerate(((p["B"], p["C"], .078, 1.02), (p["D"], p["G"], .060, 1.12)), 1):          # the two rams
            d = c - a
            ln = np.linalg.norm(d)
            R = E([[d[0], -d[1]], [d[1], d[0]]]) / ln
            deep = min(share * k, ln - .10 * k)
            stroke = deep * .92
            if self.detailed and i == 1:
                # The pin spacing runs from 1.25 to 2.26 m. Keep the piston inside at both stops.
                deep, stroke = 1.165*k, 1.155*k
            put([cyl("CRANE RAM", m, (0, 0, 0), (deep, 0, 0), r * k, by(22, 14, 6), bevel=.01), cyl("CRANE RAM", m, (deep - .08 * k, 0, 0), (deep, 0, 0), r * 1.2 * k, by(22, 14, 6), bevel=.008), cyl("CRANE EYE", m, (0, -.060 * k, 0), (0, .060 * k, 0), r * 1.1 * k)]
                + ([] if light() else [tube("CRANE HOSE", "rubber", [(deep * .1, r * .4 * k, r * k), (deep * .2, r * .4 * k, r * 1.35 * k), (deep * .85, r * .4 * k, r * 1.3 * k), (deep * .93, r * .4 * k, r * k)], .009, 5)]), n + f"_ram{i}", R, a)
            put([cyl("CRANE ROD", "chrome", (ln - stroke, 0, 0), (ln, 0, 0), r * .60 * k), cyl("CRANE EYE", m, (ln, -.045 * k, 0), (ln, .045 * k, 0), r * .98 * k)], n + f"_rod{i}", R, a)
            axes.append(d / ln)
        a = math.radians(slew)
        Z = E([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        parts = [q.moved(Z, self.at, node=q.node) for q in parts]
        P3 = lambda q: tuple(self.at + Z @ flat3(q))                                                 # noqa: E731
        y = tuple(Z @ E([0, -1., 0]))                                                                  # turning up about this axis is +
        al = lambda v: tuple(Z @ flat3(v))                                                           # noqa: E731
        d2 = p["R2"] @ E([1., 0])
        moves = {n + "_slew": Move(tuple(self.at), (0, 0, 1), "turn", -200, 200, title="Crane: slew"),
                 n + "_boom": Move(P3(p["A"]), y, "turn", -57 - boom, 74 - boom, n + "_slew", title="Crane: boom"),
                 n + "_jib": Move(P3(p["elbow"]), y, "turn", -45 - (jib - boom), 180 - (jib - boom), n + "_boom", title="Crane: jib"),
                 n + "_out1": Move(P3(p["elbow"]), al(d2), "slide", -o, .80 * k - o, n + "_jib", title="Crane: first telescope"),
                 n + "_out2": Move(P3(p["elbow"]), al(d2), "slide", -o, .80 * k - o, n + "_out1", title="Crane: second telescope"),
                 n + "_hook": Move(tuple(self.at + Z @ flat3(hang, dy)), y, "turn", -360, 360, n + "_out2", title="Crane: hook (hangs)"),
                 n + "_ram1": Move(P3(p["B"]), y, "turn", -90, 90, n + "_slew", title="Crane: lifting ram"), n + "_rod1": Move(P3(p["B"]), al(axes[0]), "slide", -1.2 * k, 1.2 * k, n + "_ram1", title="Crane: lifting rod"),
                 n + "_ram2": Move(P3(p["D"]), y, "turn", -90, 90, n + "_boom", title="Crane: folding ram"), n + "_rod2": Move(P3(p["D"]), al(axes[1]), "slide", -.8 * k, .8 * k, n + "_ram2", title="Crane: folding rod")}
        return parts, moves

    def cradle(self):
        """What the folded crane rests on, and its stand with the levers, on the deck."""
        k, sd = self.k, self.fold
        q = self.points(*self.REST[:2])["elbow"]
        x, z = q[0], q[1]
        out = [box("CRANE CRADLE", self.mat, (.34 * k, .74 * k, .025), (x, .10 * k * sd, .013), .004), box("CRANE CRADLE", self.mat, (.16 * k, .10 * k, max(z - .16 * k, .1)), (x, .10 * k * sd, (z - .16 * k) / 2), .012)]
        # Short cheeks support the folded elbow without catching its pins on lift-off.
        cheek = .14 if self.detailed else .24
        out += [box("CRANE CRADLE", self.mat, (.24 * k, .55 * k, .06), (x, .10 * k * sd, z - .19 * k), .012),
                *[box("CRANE CRADLE", self.mat, (.24 * k, .03, cheek * k),
                      (x, .10 * k * sd + s * .27 * k, z + (cheek/2 - .20) * k), .01) for s in (-1, 1)]]
        c = E([-.78, 0, 0]) * k
        out += [box("CRANE STAND", self.mat, (.10, .10, 1.0), c + [0, 0, .5], .012), box("CRANE STAND", self.mat, (.26, .26, .02), c + [0, 0, .01], .004), box("CRANE VALVES", "black", (.22, .56, .20), c + [0, 0, 1.06], .03), box("CRANE VALVES", "red", (.30, .62, .035), c + [-.02, 0, 1.36], .012)]
        if not light():
            out += [box("CRANE VALVES", "red", (.29, .012, .24), c + [-.02, s * .305, 1.25], .006) for s in (-1, 1)] + [box("CRANE VALVES", "steel", (.06, .50, .06), c + [-.12, 0, 1.12], .01)]
            out += [part_ for y in np.linspace(-.22, .22, by(7, 4, 0)) for part_ in (tube("CRANE LEVER", "steel", [c + [-.13, y, 1.12], c + [-.20, y, 1.27]], .006, 5), F.cyl("CRANE LEVER", "black", c + [-.20, y, 1.27], c + [-.215, y, 1.30], .014, 8))]
            # Feed the rotary union below the swivel. No fixed line crosses the slewing head.
            port_z = .39 if self.detailed else .95
            if self.detailed:
                out.append(box("SWIVEL PORTS", "steel", (.10*k, .22*k, .12*k), (-.27*k, 0, port_z*k), .012))
            for i in range(by(7, 3, 0)):
                bend = (-.34*k, (-.08+.025*i)*k, .265*k) if self.detailed else (-.26*k, (-.05+.02*i)*k, .24+.03*i)
                out += hose([c + [.08, -.18 + .06 * i, .98], c + [.24, -.16 + .055 * i, .60],
                             c + [.38, -.10 + .05 * i, .16 + .02 * i], bend,
                             (-.28 * k, (-.08 + .025 * i) * k, port_z * k)], .013)
            out += coil((.10 * k, sd * .70 * k, 0), .26 * k, 4, .026, "rubber", 8, tail=False)
        return [q_.moved(t=self.at) for q_ in out]

    def _pin(self, at, half, r):
        k = self.k
        out = [cyl("CRANE PIN", "steel", (at[0], -half * k, at[1]), (at[0], half * k, at[1]), r * k, by(16, 8, 6))]
        if close():
            out += [cyl("CRANE PIN", self.mat, (at[0], s * (half - .024) * k, at[1]), (at[0], s * (half - .004) * k, at[1]), r * 1.6 * k, by(16, 9, 6)) for s in (-1, 1)]
        return out


def m_cone(name, mat, r0, r1, z0, z1):
    return F.outward(revolve(name, mat, [(0, z0), (r0, z0), (r1, z1), (0, z1)], by(26, 16, 8), "z", 30))


def beam(name, mat, a, b, w0, h0, w1, h1):
    """A pressed box beam along x from a to b [(x, z)]: six-sided, its lower edges turned in, closed at both ends."""
    def sec(x, z, w, h):
        S = E([(-w / 2, h / 2), (-w / 2, -h * .22), (-w * .30, -h / 2), (w * .30, -h / 2), (w / 2, -h * .22), (w / 2, h / 2)])
        S = ccw(rounded(S, min(w, h) * .09, by(3, 2, 1))) if not light() else ccw(S)
        return np.column_stack([np.full(len(S), x), S[:, 0], S[:, 1] + z]), S
    (V0, S0), (V1, _) = sec(a[0], a[1], w0, h0), sec(b[0], b[1], w1, h1)
    n = len(V0)
    i = np.arange(n)
    j = (i + 1) % n
    cap = np.asarray(m3.triangulate([S0]), int)
    return F.outward(part(name, mat, np.concatenate([V0, V1]), np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1), cap[:, ::-1], cap + n]), 28))


# --------------------------------------------------------------------------------------------- mast, aerials
def pylon(at, h=1.9, l0=.95, l1=.42, w0=.34, w1=.22, rake=-.30, mat="house"):
    """A mast's foot of plate: wide below, narrow above, leaning aft; with a door to its cables."""
    x, y, z = at
    pts = [(x + sx * l0 / 2, y + sy * w0 / 2, z) for sx in (-1, 1) for sy in (-1, 1)] + [(x + rake + sx * l1 / 2, y + sy * w1 / 2, z + h) for sx in (-1, 1) for sy in (-1, 1)]
    out = [part("MAST", mat, *arrays(m3.Manifold.hull_points(E(pts))), 25)]
    if not light():
        out += [box("MAST FOOT", mat, (l0 + .16, w0 + .16, .02), (x, y, z + .01), .004), box("MAST DOOR", mat, (.32, .012, .42), (x - .02, y + w0 / 2 - .012, z + .42), .008)]
    return out


def shelf(at, l, w, mat="house", brace=True):
    """A small platform on a mast with its brackets."""
    out = [box("MAST SHELF", mat, (l, w, .022), at, .006)]
    if brace and not light():
        x, y, z = at
        out += [part("MAST BRACKET", mat, *arrays(side_prism([(x - l * .45, z - .01), (x + l * .45, z - .01), (x - l * .45, z - l * .42)], y + s * w * .22 - .005, y + s * w * .22 + .005)), 30) for s in (-1, 1)]
    return out


def radar(at, l=1.25, node="radar", turn=0.0):
    """An open radar: foot, gear box, scanner with its bevelled face."""
    at = E(at, float)
    out = [cyl("RADAR FOOT", "white", at, at + E([0, 0, .05]), .13), m_cone("RADAR BOX", "white", .135, .115, .05, .24).moved(t=at), box("RADAR BOX", "white", (.30, .25, .13), at + E([-.03, 0, .16]), .035)]
    S = rounded([(-.055, -.05), (.045, -.062), (.060, .0), (.045, .062), (-.055, .05)], .015, by(3, 2, 1))
    a = part("RADAR SCANNER", "white", *arrays(side_prism(S, -l / 2, l / 2)), 28, node)
    got = [a, cyl("RADAR AXLE", "black", (0, 0, -.09), (0, 0, -.05), .035, None, node)]
    if not light():
        got += [box("RADAR STRIPE", "mark", (.004, l * .5, .03), (.0605, 0, 0), .001, node, 0)]
    return out + F.turned(got, z=turn, t=at + E([0, 0, .33]), node=node), {node: Move(tuple(at), (0, 0, 1), free=True, title="Radar")}


def dome(at, r=.26, h=.60, foot=.10):
    """A satellite dome: a cylinder with a round top on its foot."""
    a = np.linspace(0, math.pi / 2, by(9, 4, 3))
    n = by(28, 9, 8)
    return [cyl("DOME FOOT", "white", at, E(at, float) + E([0, 0, foot]), r * .5),
            F.outward(revolve("DOME", "white", [(0, foot), (r * .80, foot), (r * .92, foot + .05), (r, foot + .07), (r, foot + h - r * .85), *[(r * math.cos(t), foot + h - r * .85 + r * .85 * math.sin(t)) for t in a[1:]]], n, "z", 40)).moved(t=at)]


def flood(parts, name, at, aim, w=.24, h=.17):
    """A deck floodlight; its cooling ribs and glass only close by."""
    if close():
        return F.flood(parts, name, at, aim, w, h)
    with at_level("light"):
        return F.flood(parts, name, at, aim, w, h)


def whip(at, h=5.0, lean=(-.35, 0), r=.016):
    """A long aerial on its spring foot, bending a little under its own weight."""
    a = E(at, float)
    t = np.linspace(0, 1, by(7, 5, 2))
    P = np.stack([a[0] + lean[0] * t ** 1.6, a[1] + lean[1] * t ** 1.6, a[2] + .16 + (h - .16) * t], 1)
    return [cyl("AERIAL FOOT", "black", a, a + E([0, 0, .16]), .026), cyl("AERIAL FOOT", "steel", a + E([0, 0, .14]), a + E([0, 0, .24]), .020), tube("AERIAL", "white", P, np.linspace(r, r * .35, len(P)), by(7, 5, 3))]


def mushroom(at, r=.05, h=.16, mat="white"):
    return [cyl("GPS", mat, at, E(at, float) + E([0, 0, h]), r * .34), cyl("GPS", mat, E(at, float) + E([0, 0, h]), E(at, float) + E([0, 0, h + r * .8]), r, by(16, 8, 6), r2=r * .55)]


def wind_vane(at):
    if light():
        return []
    x, y, z = at
    out = [cyl("WIND", "black", (x, y, z), (x, y, z + .28), .012), cyl("WIND", "black", (x, y, z + .28), (x, y, z + .33), .03), tube("WIND", "black", [(x - .16, y, z + .30), (x + .16, y, z + .30)], .006, 5), box("WIND", "black", (.10, .004, .09), (x - .16, y, z + .32), .001, seg=0)]
    return out


def camera(at, turn=0.0):
    """A dome camera under a bracket."""
    if light():
        return []
    return F.turned([box("CAMERA", "white", (.16, .06, .03), (.05, 0, 0), .008), cyl("CAMERA", "white", (.11, 0, -.06), (.11, 0, -.01), .05), F.dome((.11, 0, -.15), .045, .05)[1]], z=turn, t=at)


# --------------------------------------------------------------------------------------------- inside
def chair(at, turn=0.0, k=1.0, arms=True, base=True, mat="seat"):
    """A sprung bridge or passenger chair: bellows on a foot, a shaped seat and back, head rest, arms."""
    if light():
        return []
    out = []
    if not (close() and base):                                              # behind glass: seat, back, head rest
        return F.turned([box("CHAIR SEAT", mat, (.50 * k, .52 * k, .15), (0, 0, .43), 0, seg=0), *F.turned([box("CHAIR BACK", mat, (.12, .47 * k, .66), (0, 0, .36), 0, seg=0), box("CHAIR HEAD", mat, (.10, .27, .20), (.01, 0, .80), 0, seg=0)], y=-10, t=(-.24 * k, 0, .44)),
                         *([box("CHAIR FOOT", "rubber", (.28, .28, .36), (0, 0, .18), 0, seg=0)] if base else [])], z=turn, t=at)
    if base:
        out += [box("CHAIR FOOT", "black", (.46, .40, .03), (0, 0, .015), .01), cyl("CHAIR BELLOWS", "rubber", (0, 0, .03), (0, 0, .34), .15)]
        if close():
            out += [cyl("CHAIR BELLOWS", "rubber", (0, 0, z), (0, 0, z + .03), .175) for z in (.07, .14, .21, .28)]
    out += [box("CHAIR SEAT", mat, (.50 * k, .50 * k, .13), (0, 0, .43), .05), box("CHAIR SEAT", mat, (.44 * k, .08, .16), (0, .22 * k, .455), .035), box("CHAIR SEAT", mat, (.44 * k, .08, .16), (0, -.22 * k, .455), .035)]
    out += F.turned([box("CHAIR BACK", mat, (.10, .44 * k, .66), (0, 0, .36), .045), box("CHAIR BACK", mat, (.13, .09, .52), (.02, .19 * k, .32), .04), box("CHAIR BACK", mat, (.13, .09, .52), (.02, -.19 * k, .32), .04), box("CHAIR HEAD", mat, (.10, .27, .20), (.01, 0, .80), .045)], y=-10, t=(-.24 * k, 0, .44))
    if arms and (base or close()):
        out += [box("CHAIR ARM", "black", (.36, .07, .05), (-.02, s * .31 * k, .69), .02) for s in (-1, 1)] + [box("CHAIR ARM", "black", (.05, .05, .22), (-.16, s * .31 * k, .58), .01) for s in (-1, 1)]
    return F.turned(out, z=turn, t=at)


def console(x, y, z, w, d=.62, screens=5, h=.96):
    """A bridge console along the front windows: sloping desk, screens in their frames, keys, a small wheel."""
    if light():
        return []
    S = [(x, z), (x - d + .12, z), (x - d + .12, z + .10), (x - d + .02, z + h * .74), (x - d, z + h * .78), (x - d * .42, z + h * .90), (x - d * .30, z + h * 1.22), (x, z + h * 1.22)]
    out = [part("CONSOLE", "console", *arrays(side_prism(S, y - w / 2, y + w / 2)), 25)]
    a = math.degrees(math.atan2(h * .32, d * .12))
    c = E([x - d * .36, 0, z + h * 1.06])
    for k in range(screens):
        q = c + E([0, y - w / 2 + (k + .5) * w / screens, 0])
        b = min(w / screens * .84, .52)
        out += [t.moved(t=q) for t in F.turned([box("SCREEN FRAME", "black", (.025, b, .30), (0, 0, 0), .008), box("SCREEN", "screen", (.004, b - .05, .25), (-.0145, 0, 0), .001, seg=0)], y=90 - a)]
    if close():
        rng = np.random.default_rng(5)
        top = lambda u, v: E([x - d * (.96 - .50 * u), v, z + h * (.785 + .115 * u) + .008])           # noqa: E731
        out += [box("CONSOLE KEY", ("steel", "red", "signal", "white")[int(rng.integers(0, 4)) if rng.random() < .3 else 0], (.022, .030, .014), top(.3 + .45 * rng.random(), y - w / 2 + .1 + (w - .2) * rng.random()), .003, seg=0) for _ in range(46)]
    out += [cyl("THROTTLE", "black", (x - d * .8, y + .34, z + h * .80), (x - d * .8, y + .34, z + h * .98), .014), box("THROTTLE", "black", (.05, .12, .04), (x - d * .8, y + .34, z + h * .99), .015)]
    out += F.wheel((x - d - .02, y - .32, z + h * .80), .15, 50)
    return boxed(out)


def face(o, u, v, w, h):
    """A flat wall of one's own for ``pane`` / ``leaf`` / ``louvre``: lower left corner, to the right (seen from outside), up."""
    o, u, v = E(o, float), E(u, float), E(v, float)
    return Wall(o, u, v, np.cross(u, v), E([o, o + u * w, o + u * w + v * h, o + v * h]), w, h)


# --------------------------------------------------------------------------------------------- the hull from its long lines, all the way round
def shell(lines, n=None, power=1.0):
    """A closed body from lines that run aft to forward, given round one half of a section: from the deck's middle over the side, the keel and
    the tunnel to the middle again. A line = [(x, y, z) …]; the first and the last lie at y = 0. -> a solid"""
    n = n or by(64, 30, 9)
    u = 1 - (1 - np.linspace(0, 1, n + 1)) ** power
    rows = []
    for L in lines:
        L = E(L, float)
        t = (L[:, 0] - L[0, 0]) / (L[-1, 0] - L[0, 0])
        rows.append(np.stack([curve(t, L[:, k], u) if len(L) > 2 else np.interp(u, t, L[:, k]) for k in range(3)], 1))
    A = E(rows)                                                                   # lines, stations, 3
    r = len(A)
    B = np.concatenate([A, A[-2:0:-1] * [1, -1, 1]])                                 # port, then starboard back to the start
    m = len(B)
    V = B.reshape(-1, 3)
    T, i = [], np.arange(n)
    for a in range(m):
        b = (a + 1) % m
        T += [np.stack([a * (n + 1) + i, a * (n + 1) + i + 1, b * (n + 1) + i + 1], 1), np.stack([a * (n + 1) + i, b * (n + 1) + i + 1, b * (n + 1) + i], 1)]
    for e in (0, n):                                                               # the ends: strips between port and starboard, a line at a time
        P = [a * (n + 1) + e for a in range(m)]
        half = P[:r]
        q = B[:r, e, 1:]
        tt = _fan(q)
        for f, w in ((half, 1), ([P[0], *P[:r - 1:-1], P[r - 1]], -1)):
            t = E(f)[tt]
            T.append(t if (w > 0) == (e == 0) else t[:, ::-1])
    M = solid(V, np.concatenate(T))
    return M


def _fan(q):
    """A section's polygon as triangles, also where some of its points lie on one another."""
    q = E(q, float)
    keep = [0] + [k for k in range(1, len(q)) if np.linalg.norm(q[k] - q[k - 1]) > 1e-6]
    P = q[keep]
    area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    t = np.asarray(m3.triangulate([P if area > 0 else P[::-1]]), int)
    t = t if area > 0 else (len(P) - 1 - t)[:, ::-1]
    out = E(keep)[t]
    if area > 0:
        out = out[:, ::-1]
    # points left out lie on their neighbour: a triangle without area closes the edge
    extra = [(k - 1, k, _next(keep, k, len(q))) for k in range(1, len(q)) if k not in keep]
    return np.concatenate([out, E(extra)]) if extra else out


def _next(keep, k, n):
    return next((v for v in range(k + 1, n) if v in keep), 0)


def sheet(name, mat, low, high, t, inward, node="body"):
    """A plate ``t`` thick between two lines of points; ``inward`` = the way its thickness goes (one vector, or one per point)."""
    A, B = E(low, float), E(high, float)
    d = np.broadcast_to(E(inward, float), A.shape) * t
    n = len(A)
    V = np.concatenate([A, B, B + d, A + d])
    i = np.arange(n - 1)
    T = []
    for a in range(4):
        b = (a + 1) % 4
        T += [np.stack([a * n + i, a * n + i + 1, b * n + i + 1], 1), np.stack([a * n + i, b * n + i + 1, b * n + i], 1)]
    e = n - 1
    T += [E([[0, n, 2 * n], [0, 2 * n, 3 * n], [e, e + 2 * n, e + n], [e, e + 3 * n, e + 2 * n]])]
    return F.outward(part(name, mat, V, np.concatenate(T), 25, node))


def stay(foot, h, deep, inward, lean=0.0, t=.010, mat="hull", flange=.05):
    """A bracket that holds a bulwark up: a web, wide at the deck and narrow at the top, with a flat bar on its free edge."""
    f, w = E(foot, float), E(inward, float) / np.linalg.norm(inward)
    s = E([-w[1], w[0], 0])
    R = np.stack([w, -s, [0, 0, 1.]], 1)
    S = [(0, 0), (deep, 0), (deep, .05), (.055 - lean, h), (-lean, h)]
    V, T = arrays(side_prism(S, -t / 2, t / 2))
    out = [part("STAY", mat, V @ R.T + f, T, 25)]
    if not light():
        a, b = E([deep, .05]), E([.055 - lean, h])
        n = E([b[1] - a[1], a[0] - b[0]]) / np.linalg.norm(b - a) * .008
        V, T = arrays(side_prism([a, a + n, b + n, b], -flange / 2, flange / 2))
        out.append(part("STAY", mat, V @ R.T + f, T, 25))
    return out


# --------------------------------------------------------------------------------------------- people
SITTING = {"l_thigh": (84, 7, 0), "r_thigh": (84, 7, 0), "l_shin": 84, "r_shin": 84, "l_arm": (34, 8, 0), "r_arm": (34, 8, 0), "l_forearm": 48, "r_forearm": 48, "l_twist": 60, "r_twist": 60,
           "l_fingers": .4, "r_fingers": .4, "spine": (-4, 0, 0), "head": (2, 0, 0)}
_CLOTH = (("skin", "skin"), ("hair", "hair"), ("lips", "skin"), ("eye", "black"), ("boots", "black"), ("sole", "black"), ("helmet", "helmet"), ("reflective", "reflex"), ("hivis_yellow", "hivis"), ("hivis", "coverall"),
          ("orange", "coverall"), ("glove", "dark"), ("belt", "black"))


def person(at, turn=0.0, pose="STANDING", outfit="OFFSHORE", height=1.78, look=0, helmet=True, jacket=None):
    """Someone on board (``boat_crew.py``): ``at`` = the soles (sitting: the floor), ``turn`` = which way they look (degrees from the bow to port),
    ``jacket`` = a life jacket (not given: everyone in working clothes has one)."""
    if light():
        return []
    from . import boat_crew
    cloth, keep = boat_crew.figure(pose, outfit, height, look, helmet, close(), outfit != "OFFICE" if jacket is None else jacket, look + int(height * 100))
    out = {}
    wear = {"cloth": "cloth" if outfit == "OFFICE" else "coverall", "jacket": "jacket", "belt": "black", "tape": "reflex"}
    for what, V, T, N in cloth:
        out.setdefault(wear[what], []).append(Part("PERSON", wear[what], V, T, N))
    for sh in keep:
        mat = next((m for w, m in _CLOTH if sh.mat.startswith(w)), "cloth")
        if not hasattr(sh, "rings"):                                                       # (a chin strap)
            out.setdefault(mat, []).append(cyl("PERSON", mat, sh.p0, sh.p1, sh.r, 6))
            continue
        R = [E(r, float) for r in sh.rings]
        if len(R[0]) >= by(10, 8, 8):                                                       # (every second point round is enough on a deck)
            R = [q[::2] for q in R]
        if len(R) > by(8, 5, 5):
            R = [*R[:-1:2], R[-1]]
        n, k = len(R[0]), len(R)
        V = np.concatenate(R)
        i, j = np.arange(n), (np.arange(n) + 1) % n
        T = [t for q in range(k - 1) for t in (np.stack([q * n + i, q * n + j, (q + 1) * n + j], 1), np.stack([q * n + i, (q + 1) * n + j, (q + 1) * n + i], 1))]
        if sh.caps:
            V = np.concatenate([V, [R[0].mean(0), R[-1].mean(0)]])
            T += [np.stack([np.full(n, k * n), j, i], 1), np.stack([np.full(n, k * n + 1), (k - 1) * n + i, (k - 1) * n + j], 1)]
        out.setdefault(mat, []).append(F.outward(part("PERSON", mat, V, np.concatenate(T), 60)))
    return F.turned([join(v) for v in out.values()], z=turn + 90, t=at)                 # (the figure faces −y)


# --------------------------------------------------------------------------------------------- the last touch
def blocky(parts, *names):
    """Below Close-up the parts of these names become plain blocks of their own size (small castings and posts that stand along the axes)."""
    if close():
        return parts
    out = []
    for p in parts:
        if p.name in names and len(p.T) > 12:
            a, b = p.V.min(0), p.V.max(0)
            p = box(p.name, p.mat, b - a, (a + b) / 2, 0, seg=0)
        out.append(p)
    return out


DRESS = {"hull": "plating", "house": "walls", "deck": "floor"}


#: colours of a boat's own under names the big ships have for theirs (``looks.FLAT``)
OWN = {"lining": "boat_lining", "skin": "boat_skin", "cloth": "boat_cloth"}


def dressed(parts):
    """The large painted surfaces in the paints that show their plates (``blender/boats.py``)."""
    for p in parts:
        p.mat = OWN.get(p.mat, p.mat)
        if p.name.startswith(("HULL", "HOUSE", "BULWARK", "PLATFORM", "ROOF")):
            p.mat = DRESS.get(p.mat, p.mat)
    return parts


#: left out of the light level, by the beginning of a part's name
FINE = ("LADDER", "BITTS BAR", "VENT", "SHAFT BEARING", "SHAFT CLAMP", "AERIAL FOOT", "BULWARK EDGE", "LAMP BRACKET", "LAMP SHELF", "CRANE PIN", "CRANE RACK", "CRANE EYE", "MANHOLE", "STAIRS", "RUDDER STOCK", "MAST YARD", "DOOR LEAF", "STAY", "STRUT",
        "LAMP ROUND", "CRANE HOOK", "FENDER BOLT", "GRATING", "CRANE LEVER", "CRANE RING", "CRANE SHEAVE", "CRANE CRADLE", "CRANE RAM", "BITTS FOOT", "PROPELLER HUB", "RADAR BOX", "SEARCH FORK", "CRANE PEDESTAL", "RADAR SCANNER", "DOOR PANE", "CRANE ROD", "CRANE VALVES", "CRANE COLLAR", "RADAR AXLE")

#: too small to be seen from 5 m on: left out at Normal too
SMALL = ("DOOR HINGE", "RAFT STRAP", "WALL CABLE", "CRANE BOLT", "LIFEBUOY LINE", "DOOR STEP", "HATCH GRIP", "CRANE RACK CAP", "CRANE CLAMP", "WHEEL")


def seen(parts):
    """What one can see of them at this level: from a few hundred metres nobody sees a ladder, from 5 m on nobody a hinge."""
    out = FINE if light() else () if close() else SMALL
    return [p for p in parts if not p.name.startswith(out)] if out else list(parts)
