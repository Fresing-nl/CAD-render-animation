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

import importlib
import math
import pkgutil
from dataclasses import dataclass, field, replace

import numpy as np

from . import cabs as _cabs
from .kit import (FRONT, LEVEL, SIDE, TOP, Door, Part, Skin, auto_smooth, bar, both, box_cage, circle, cross, cutter, loops, m3, part, plate, prism, rbox, rect, rect_sd,
                  revolve, rounded, smoothstep, solid, tris, tube, vertex_normals, weld)
from .parts import (Lamp, both_sides, bowl, dress, fr_badge, front_line, inset_loop, lamp_box, lamp_over, light_bar, linings, number_plate, on_line, opened, resample, round_lamp,
                    seat, side_line, split_doors, steering, tagged)

__all__ = ["Body", "Cab", "CabModel", "CabType", "Shell", "arc", "cab", "cabs", "less", "sym"]


# --------------------------------------------------------------------------------------------- curves and outlines
def curve(table):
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
def _round(p, q, r):
    """Both conditions with the edge between them rounded to ``r``."""
    return np.maximum(np.maximum(p, q), np.hypot(np.maximum(p + r, 0), np.maximum(q + r, 0)) - r)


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
        a, b = np.full(y.size, self.nose - 1.2), np.full(y.size, self.nose + .1)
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
        lo = self.low + .10
        fixed = np.unique(np.round(np.concatenate([np.arange(lo, 2.62, step), [2.62], self.rows]), 4))
        for r in self.rows:                                                     # nothing of the even rows close to one asked for
            fixed = fixed[(np.abs(fixed - r) > .35 * step) | np.isin(fixed, np.round(self.rows, 4))]
        up = np.linspace(0, 1, max(3, int((self.top - .3 - 2.62) / step) + 2))[1:]
        nz = len(fixed) + len(up)
        ys = np.linspace(-1, 1, 23)
        depth = self.nose - self.rear
        xs = np.linspace(0, 1, max(9, int(depth / step / 1.1)))
        t = np.tan(np.linspace(0, math.pi / 4, fan + 1))[1:]

        def axis(n):                                                              # place inside the core, and how far outside it
            return np.concatenate([np.zeros(fan), np.arange(n), np.full(fan, n - 1)]).astype(int), np.concatenate([-t[::-1], np.zeros(n), t])
        (ix, ex), (iy, ey), (iz, ez) = axis(len(xs)), axis(len(ys)), axis(nz)
        G, F, _ = box_cage(len(ix), len(iy), len(iz), lambda i, j, k: (i, j, k))
        G = G.astype(int)
        i, j, k = G.T
        wz = np.concatenate([np.zeros(len(fixed)), up])[iz[k]]
        z = np.concatenate([fixed, np.full(len(up), 2.62)])[iz[k]]
        hw = self.wide * min(b for _a, b in self.tuck) - .30
        y = ys[iy[j]] * hw
        x = np.zeros(len(G))
        for _ in range(3):
            x1 = np.minimum(self._f(z), self._f(2.25)) - self.core
            x = (self.rear + .30) + (x1 - self.rear - .30) * xs[ix[i]]
            z = np.where(wz > 0, 2.62 + (np.minimum(self._r(x), self._r(x1)) - .30 - 2.62) * wz, z)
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


# --------------------------------------------------------------------------------------------- a skin and its words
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
        for d in (0, soft * .5, soft):
            o = np.concatenate([a - [0, d], [[a[-1, 0], a[-1, 1] - .8], [a[0, 0], a[0, 1] - .8]]])
            scores += [cutter(o, SIDE, p, q)(0) for p, q in ((.9, 1.5), (-1.5, -.9))]
    return height, scores


class Shell:
    """One body as a skin. ``near`` skins are cut from the fine surface, the light one from the cage itself."""
    def __init__(self, cab, body: Body, height=None, scores=(), keep=1.0, step=.085):
        near = cab.near
        V, F = body.cage(step if near else .16, 5 if near else 2)
        self.S = Skin(V, F, solid=1 if near else 0, master=2 if near else 1, tol=.0004 if cab.close else .0015 if near else .012, height=height if near else None, scores=scores if near else (),
                      keep=keep if cab.close else .62 if near else .5, lips=near)
        self.S.parts = cab.out
        self.cab, self.B, self.out, self.near = cab, body, cab.out, near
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

    def sunk(self, name, outline, look="front", depth=.08, wall="dark", floor="dark", way=None, deep=.85, shrink=1.0, tilt=0.0, cut=True, gap=.004, hole=True, r=.004):
        """A recess: the skin's piece set back, with walls. ``pair`` and ``side`` give both sides."""
        two = look in ("pair", "side")
        way = way or {"side": (0, -1, 0), "back": (1, 0, 0), "roof": (0, 0, -1)}.get(look, (-1, 0, 0))
        if cut:
            self.cut(name, self.by(look, outline, deep), "gloss", gap=gap, r=r, keep=False)
        V, Q, N, T = self.patch(outline, look, way, depth, deep, shrink=shrink, tilt=tilt)
        P = [Part(name, floor, Q, T, N)]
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
    def pane(self, name, outline, look="side", band=.045, side=0, mat="pane", rubber=.007):
        """A window: bent clear glass, a black printed edge on it, set a little deep in its rubber."""
        cut = lambda o: self.by(look, o, side=side)                                                                               # noqa: E731
        inner = _largest(cross(outline).offset(-band, m3.JoinType.Round, 2.0, 24))
        self.cut(name, cut(inner), mat, gap=0, lip=False, lift=-.004)
        self.cut(name + " EDGE", cut(outline), "frit", gap=rubber, r=.0015, depth=.010, lift=-.004)
        self.holes.append(cut(_largest(cross(outline).offset(-band * .6, m3.JoinType.Round, 2.0, 24)))())
        if self.near:                                                                                                            # the rubber lies in the joint
            self.seam(name + " RUBBER", outline, look, side=side, out=.0025, w=.0055, mat="rubber")

    def ring(self, outline, look="side", n=110, side=0):
        """An outline as points on the skin and their normals (the left side when there are two)."""
        o = resample(outline, n if self.near else 28)
        if look in ("front", "pair"):
            return front_line(self.S, o)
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
        return front_line(self.S, yz)

    def on_side(self, xz):
        return side_line(self.S, xz)

    def strip(self, name, mat, line, section, look="front", lift=0.0, two=False, angle=30):
        """A moulding along a line on the front (y, z) or the side (x, z); ``section`` = (out, across)."""
        line = [tuple(p) for p in line]
        P, N = (front_line if look == "front" else side_line)(self.S, line if self.near else line[::max(1, len(line) // 4)])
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
            zs = span(o, y)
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
        if not self.near:
            M = c.simplify(.01)
        else:
            (w, h), o = cell, np.asarray(outline, float)
            if not self.cab.close:                                                  # from further off: fewer, larger holes, the same share of dark
                w, h, web = 1.9 * w, 1.6 * h, 1.45 * web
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

    def radiator(self, outline, back=.11):
        """What stands behind a grille: a cooler with its fins, dark."""
        o = np.asarray(outline, float)
        y1, z0, z1 = np.abs(o[:, 0]).max() - .03, o[:, 1].min() + .01, o[:, 1].max() - .01
        x = float(self.B.nose_at(y1, (z0 + z1) / 2)) - back
        self.out.append(rbox("COOLER", "dark", (.03, 2 * y1, z1 - z0), (x - .02, 0, (z0 + z1) / 2), .004, 0))
        if self.near:
            self.out += [rbox("COOLER TUBE", "chassis", (.012, 2 * y1 - .02, .007), (x, 0, z), 0, 0) for z in np.arange(z0 + .02, z1 - .01, .026)]

    # -- lamps
    def headlamp(self, name, outline, way=(-1, -.25, 0), depth=.15, modules=(), lines=(), fins=(), deep=.85, bezel="bezel", shrink=.90, tilt=0.0, cover="clear"):
        """A lamp unit on both sides: a bent clear cover, its housing, and what stands in it.
        ``modules`` = (lamp, kind, y, z, radius, lens?, how far behind the cover); ``lines`` = (lamp, kind, [(y, z) …], radius, behind): rods of
        light; ``fins`` = (z or [(y, z) …], how deep, how thick): blades of the housing between them."""
        cab = self.cab
        self.cut(name + " COVER", self.f2(outline, deep), cover, gap=.006, r=.002, depth=.012)
        self.sunk(name, outline, "pair", depth, bezel, bezel, way, deep, shrink, tilt, cut=False)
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
        cab.pair(L, lamps)

    def marker(self, x, z, name="side_1.L", kind="side_marker", fn="", size=(.13, .04, .020), mat="reflex_amber"):
        P, N = side_line(self.S, [(x, z)])
        p = tagged(dress(self.S, "SIDE MARKER", mat, P[0] + N[0] * .008, N[0], size, .006), name, "face")
        self.cab.pair([p], [lamp_over(name, kind, [p], (0, 1, 0), function=fn)])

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

    def handle(self, x, z, w=.25, h=.105, mat="black", rise=.02):
        """A door handle in its recess: a dished pocket, the grip across it flush with the door."""
        o = rounded([(x - w / 2, z - h / 2), (x + w / 2, z - h / 2 + rise), (x + w / 2, z + h / 2 + rise), (x - w / 2, z + h / 2)], .03, 4)
        self.sunk("HANDLE POCKET", o, "side", .040, "body", "body", shrink=.72, gap=.003, r=.004, hole=False)
        ends = [(x - w * .53, z + .010), (x - w * .2, z + .012 + rise * .3), (x + w * .2, z + .012 + rise * .7), (x + w * .53, z + .010 + rise)]
        P, N = side_line(self.S, ends)
        self.cab.pair([bar("DOOR HANDLE", mat, P + N * np.array([.004, .014, .014, .004])[:, None], [(-.010, -.021), (.004, -.021), (.010, -.004), (.006, .021), (-.010, .021)], N)])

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
        self.sunk("STEP WELL", o, "side", deep, "black", "dark", gap=0, r=.006)
        side = []
        for z in treads:
            got = span(o, z + .012) or (o[:, 0].min(), o[:, 0].max())
            a, b = got[0] + .006, got[1] - .006
            P, _N = side_line(self.S, [((a + b) / 2, max(z + .02, o[:, 1].min() + .03))])
            y1 = float(P[0][1]) - .004
            holes = [rect(p - .018, q - .008, p + .018, q + .008, 0, 1) for p in np.arange(a + .05, b - .04, .068) for q in np.arange(y1 - deep + .07, y1 - .05, .052)] if self.cab.close else ()
            side += [plate("STEP", mat, rect(a, y1 - deep + .01, b, y1, .012, 3), TOP, z - .028, z, .003 if self.near else 0, holes=holes),
                     rbox("STEP GRIP", "alu", (b - a - .02, .016, .012), ((a + b) / 2, y1 - .006, z - .004), .003, 1)]
        if lamp and self.near:
            top = o[:, 1].max()
            a, b = span(o, top - .03) or (o[:, 0].min(), o[:, 0].max())
            side.append(rbox("STEP LIGHT", "lens_white", (.09, .03, .015), ((a + b) / 2, float(P[0][1]) - .09, top - .012), .004, 1))
        self.cab.pair(side)

    def arch(self, over, trim=.07, to=-.62, mat="black", lift=.014, keep_from=-9.0):
        """The wheel opening: everything under the line ``over`` [(x, z) from its front foot to the back wall] is gone; a flare of ``trim`` along it as
        far back as ``to``."""
        o = np.asarray(list(over) + [(over[-1][0], -1.0), (over[0][0], -1.0)], float)
        gone = cross(o)
        self.gone = cutter(o, SIDE, -1.7, 1.7)
        self.cut("ARCH", self.gone, "body", gap=0, keep=False, lip=False)
        self.holes.append(self.gone(.0))
        if trim:
            band = (gone.offset(trim, m3.JoinType.Round, 2.0, 32) - gone.offset(-.02, m3.JoinType.Miter, 2.0)) ^ cross(rect(to, self.B.low - .1, over[0][0] + trim + .1, 3, 0))
            self.cut("ARCH TRIM", both(_largest(band), SIDE, .55, 1.6), mat, gap=.004, r=.008, depth=.055, lift=lift)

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
    P = P if P.shape[-1] == 3 else np.moveaxis(P, 0, -1)
    V = P.reshape(-1, 3)
    F = np.array([(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)])
    N = vertex_normals(V, tris(F))
    n = len(V)
    edge = [i * nv for i in range(nu)] + [(nu - 1) * nv + j for j in range(1, nv)] + [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + [j for j in range(nv - 2, 0, -1)]
    a, b = np.array(edge), np.roll(edge, -1)
    T = np.concatenate([tris(F), tris(F)[:, ::-1] + n, np.stack([b, a, a + n], 1), np.stack([b, a + n, b + n], 1)])
    return part(name, mat, np.concatenate([V, V - N * thick]), T, angle)


def soft_box(name, mat, size, at=(0, 0, 0), hollow=.0, near=True, taper=.12, r=.03):
    """A housing with soft edges, narrower at its front (+x)."""
    L, _w, _h = size
    return rbox(name, mat, size, at, min(r, .45 * min(size)), 2 if near else 1, taper=lambda V: V * np.stack([np.ones(len(V)), *([1 - taper * (V[:, 0] / L + .5)] * 2)], 1))


# --------------------------------------------------------------------------------------------- the cab
@dataclass
class CabModel:
    """A finished cab. ``back`` = x of its back wall, ``under`` = z of its underside there, ``roof`` = z of its roof, ``high`` = its highest part,
    ``nose`` = its foremost x, ``width`` = over the bodywork, without mirrors. ``mounts`` = {name: (place, direction)} for what is put on it."""
    parts: list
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


CLOSE, NEAR, LIGHT = 120000, 25000, 2500                                             # the most triangles of a cab at each level (task 0885's table)


def cab(kind: str, size: str = "", level: str = "near", **choices) -> CabModel:
    """One cab at one level: ``close`` (1 – 5 m), ``near`` (5 – 25 m, the same drawing thinned), ``light`` (25 – 120 m); ``size`` = one of its
    ``sizes``, else its first."""
    from .kit import at_level
    if level not in ("close", "near", "light"):
        raise ValueError(f"no level '{level}': close, near or light")
    c = cabs()[kind]
    size = size or c.sizes[0].id
    if size not in [s.id for s in c.sizes]:
        raise ValueError(f"{c.title} has no size '{size}': one of {', '.join(s.id for s in c.sizes)}")
    with at_level("light" if level == "light" else "near"):                          # the kit's simple shapes know these two
        m = c.make(size, level, **choices)
    if level != "close":
        m.parts = fewer(m.parts, NEAR if level == "near" else LIGHT, level)
    return m


# what nobody sees from 5 metres, by the start of its name
SMALL = ("DOOR SEAL", "MIRROR RIM", "CAB SPRING", "CAB LOCK HOOK", "TUNNEL RIB", "COOLER TUBE", "STEP GRIP", "HEAD LAMP FIN", "HEAD LAMP RING", "INSTRUMENTS", "PILLOW", "STEERING COLUMN",
         "VISOR FOOT", "FAIRING STAY", "FAIRING SEAL", "INTAKE RIB", "INTAKE TRIM", "ANTENNA", "STEP LIGHT", "CURTAIN", "BUNK BASE", "ROOF SHELF", "CAB DAMPER ROD", "WIPER FOOT")
SHEET = ("CAB", "PANEL", "BUMPER", "ROOF", "DOOR", "PANE", "WINDOW", "GLASS", "WINDSCREEN", "HEADER", "COWL", "FAIRING", "VISOR", "FLAP", "HOUSING")     # paint and glass: thinned last


def fewer(parts, limit, level="near"):
    """The same cab with at most ``limit`` triangles: the small things left out, the rest thinned, paint and glass least. Outline, lamps and
    places stay. Rubber round a pane is wide enough to be seen as the black edge it lies on, so it goes too."""
    from .kit import thinned, triangles
    parts = [p for p in parts if not p.name.startswith(SMALL) and not p.name.endswith(" RUBBER") or p.lamp]
    sheet = [any(w in p.name for w in SHEET) for p in parts]
    n = triangles(parts)
    if n <= limit:
        return parts
    still = [p.name.endswith((" MESH", "PANE", "WINDSCREEN", "DOOR GLASS", "QUARTER WINDOW")) for p in parts]                  # these stay as they were drawn
    n0 = sum(len(p.T) for p, k in zip(parts, still) if k)
    limit = limit - n0
    a, b = (sum(len(p.T) for p, q, z in zip(parts, sheet, still) if q == k and not z) for k in (True, False))
    fs = min(1.0, max(.45 if level == "near" else .3, .60 * limit / max(a, 1)))
    fo = max(.10, (limit - fs * a) / max(b, 1))
    for _ in range(3):
        out = [thinned(p, fs if q else fo) if len(p.T) > 14 and (fs if q else fo) < .98 and not z else p for p, q, z in zip(parts, sheet, still)]
        n = triangles(out) - n0
        if n <= limit:
            break
        fo, fs = fo * .85 * limit / n, fs * min(1.0, limit / n)
    return out


class Cab:
    def __init__(self, level="close"):
        self.near, self.close = level != "light", level == "close"
        self.out, self.lamps, self.doors, self.with_ = [], [], {}, {}
        self.shells, self.mounts, self.steer, self.door_line = [], {}, (), None

    def shell(self, body, **kw) -> Shell:
        s = Shell(self, body, **kw)
        self.shells.append(s)
        return s

    def pair(self, parts, lamps=()):
        a, b = both_sides(list(parts), list(lamps))
        self.out += a
        self.lamps += b

    # ------------------------------------------------------------------ doors
    MOVES = ("CAB DOOR", "DOOR GLASS", "DOOR HANDLE", "HANDLE POCKET", "MIRROR", "DOOR LINING", "KERB WINDOW", "DOOR TRIM", "BELT STRIP", "DOOR RUBBER")

    def door(self, s: Shell, outline, hinge, degrees=70, mat="body"):
        """The door: its panel, a seal lying deep in the joint all round, and what goes with it when it opens."""
        self.door_line = o = np.asarray(outline)
        x0 = o[:, 0].min() - .02
        self.doors = {"door_fl": Door((*hinge, 0), "z", -degrees), "door_fr": Door((hinge[0], -hinge[1], 0), "z", degrees)}
        self.with_ = {"door_fl": (self.MOVES, 1, (x0, 3)), "door_fr": (self.MOVES, -1, (x0, 3))}
        s.cut("CAB DOOR", s.s2(o), mat, gap=.0075, r=.0035, depth=.030)
        if self.near:
            s.seam("DOOR SEAL", o, "side", out=-.010, w=.007, deep=.030, n=110)

    # ------------------------------------------------------------------ on arms
    def mirror_head(self, h, w, d, mat="black", glass=((-.46, .46),)):
        """A mirror head round its own middle, the glass looking back: a deep soft housing, the glass set in it with a rim. ``glass`` = its panes as
        shares of the height."""
        near = self.near
        out = [soft_box("MIRROR", mat, (d, w, h), (0, 0, 0), near=near, taper=.22, r=min(.05, .3 * d))]
        for a, b in glass:
            o = rounded([(-w * .44, a * h + .004), (w * .44, a * h + .004), (w * .44, b * h - .004), (-w * .44, b * h - .004)], .025, 4)
            out.append(plate("MIRROR GLASS", "mirror", o, FRONT, -d / 2 - .0035, -d / 2 + .002, 0))
            if near:
                e = cross(o).offset(.007, m3.JoinType.Round, 2.0, 24) - cross(o)
                out.append(solid("MIRROR RIM", "black", prism(e, FRONT, -d / 2 - .007, -d / 2 + .004), 40))
        return out

    def mirrors(self, heads, tubes=(), blocks=(), mat="black"):
        """``heads`` = (place, height, width, depth, turn in degrees, material, panes); ``tubes`` = (points, radius) smooth bars; ``blocks`` = (size, place) hinges."""
        L = []
        for at, h, w, d, turn, m, glass in heads:
            a = math.radians(turn)
            R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            L += [p.moved(R, at) for p in self.mirror_head(h, w, d, m, glass)]
        for pts, r in tubes:
            L.append(tube("MIRROR ARM", mat, pts, r, 10, spline=5 if len(pts) > 2 else 0))
        for size, at in blocks:
            L.append(soft_box("MIRROR FOOT", mat, size, at, near=self.near, r=.014))
        self.pair(L)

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
        self.out.append(sheet("SUN VISOR", mat, lambda u, v: fn(1 - u, 1 - v), 25, 7, .006, self.near))
        for y in [q * k for q in feet for k in (1, -1)]:
            P, _N = front_line(s.S, [(y, z)])
            self.out.append(rbox("VISOR FOOT", "black", (off + .05, .03, .03), P[0] + [off / 2, 0, .006], .008, 1))

    def hatch(self, s: Shell, x, y=0.0, size=(.62, .72)):
        """The roof hatch, a little higher than the roof."""
        P, _N = on_line(s.S, [(x, y, 9)], (0, 0, -1), 0)
        P2, _N = on_line(s.S, [(x + .2, y, 9)], (0, 0, -1), 0)
        a = math.atan2(P2[0][2] - P[0][2], .2)
        R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
        o = rect(-size[0] / 2, -size[1] / 2, size[0] / 2, size[1] / 2, .09, 5)
        self.out += [plate("ROOF HATCH FRAME", "black", inset_loop(o, -.03), TOP, -.05, .016, .006).moved(R, P[0]), plate("ROOF HATCH", "smoke", o, TOP, .012, .044, .012).moved(R, P[0])]

    def antenna(self, s: Shell, x, y, h=.42):
        P, _N = on_line(s.S, [(x, y, 9)], (0, 0, -1), 0)
        self.out.append(revolve("ANTENNA FOOT", "black", [(0, .05), (.012, .05), (.030, .012), (.034, 0)], 14, "z").moved(t=P[0] - [0, 0, .006]))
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
    def deflectors(self, s: Shell, z0, z1, long=.46, mat="body", edge=.10, slant=.12, curl=.05, gap=.010, drop=.10):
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
        self.pair([sheet("SIDE FAIRING", mat, rev(fn(0, share)), 9, 20, .022, self.near), sheet("FAIRING EDGE", "rubber", rev(fn(share + .012, 1, -.003)), 4, 20, .016, self.near),
                   sheet("FAIRING SEAL", "rubber", rev(fn(-.16, .04, -.030)), 4, 14, .008, self.near)])                     # the soft strip that shuts the gap to the cab
        if self.near:
            for z in np.linspace(z0 + .25, z1 - .25, 3):
                x0 = float(B.back_at(z))
                self.pair([tube("FAIRING STAY", "chassis", [(x0 + .01, .80, z), (x0 - long * .55, float(B.side_at(x0, z)) - .05, z)], .012, 6)])

    def back_wall(self, s: Shell, window=None, tunnel=(.46, .46), zf=1.02, lock=.36, damper=.52, intake=None):
        """What one sees from behind: the window or none, the engine's tunnel, two dampers and the lock of the tilting cab, the air intake."""
        B, out = s.B, self.out
        under = s.under
        xb = float(B.back_at(under + .1))
        if tunnel:
            w, h = tunnel
            out += [rbox("ENGINE TUNNEL REAR", "black", (.10, 2 * w, h), (xb + .02, 0, under + h / 2 - .02), .05, 2)]
            if self.near:
                out += [rbox("TUNNEL RIB", "black", (.012, .03, h - .12), (xb - .035, y, under + h / 2 - .02), .005, 1) for y in np.linspace(-w + .10, w - .10, 5)]
        out.append(rbox("CAB REAR BEAM", "chassis", (.09, 1.56, .09), (xb - .03, 0, under - .06), .012, 1))
        for k in (1, -1):
            y = k * damper
            out += [tube("CAB DAMPER", "chassis", [(xb - .04, y, under - .05), (xb - .04, y, (under + zf) / 2)], .032, 12), tube("CAB DAMPER ROD", "steel", [(xb - .04, y, (under + zf) / 2), (xb - .04, y, zf - .04)], .014, 8)]
            if self.near:
                a = np.linspace(0, 10 * math.pi, 70)
                z = np.linspace(under - .08, zf + .02, 70)
                out.append(tube("CAB SPRING", "chassis", np.stack([xb - .04 + .055 * np.cos(a), y + .055 * np.sin(a), z], 1), .007, 5))
            out += [rbox("CAB LOCK", "castiron", (.10, .07, .12), (xb - .03, k * lock, under - .12), .015, 1), tube("CAB LOCK HOOK", "steel", [(xb - .03, k * lock, under - .18), (xb - .03, k * lock, zf - .02)], .016, 8)]
        if intake:
            y, z0, z1, d, w = intake
            x0 = float(B.back_at((z0 + z1) / 2))
            out += [soft_box("AIR INTAKE", "black", (d, w, z1 - z0), (x0 - d / 2 - .015, y, (z0 + z1) / 2), near=self.near, taper=.0, r=.04)]
            if self.near:
                out += [rbox("INTAKE RIB", "chassis", (d * .8, .010, .012), (x0 - d / 2 - .015, y + math.copysign(w / 2 + .001, y), z), .002, 1) for z in np.linspace(z1 - .42, z1 - .06, 9)]

    # ------------------------------------------------------------------ inside
    def inside(self, s: Shell, floor, sill, dash=.92, seats=(.22, .62), wheel=.66, bunk=False, curtain=False, low=None, split_z=None, seat_z=None, upper=False, shelf=None):
        """What one sees through the windows by day: light above the belt line, a dark two-level dashboard, seats, wheel, bunk, curtains, a shelf."""
        S, out, B, near = s.S, self.out, s.B, self.near
        C = S.coarse(.010 if near else .02)
        M = C.solid
        for w in s.holes:
            M = M - w
        out_ = M                                                                    # the outside of it, black: what shows in the joints
        V, T = C.surface(out_)
        N = S.normals(V)
        if near:
            out.append(Part("JOINT BACK", "dark", V - N * .024, T, N))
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
                out.append(Part("INNER SHELL", mat if near else "dark", V - N * (.040 if near else .075), T[:, ::-1], -N))
        if not near:                                                                # traffic: a dark room behind the panes, nothing in it
            self.steer = ((wheel, seats[1], sill + .05), (-.58, 0, .81))
            return
        h, rear = B.wide - .10, float(B.back_at(1.6)) + .06
        sy, seat_z = seats[1], seat_z or sill - .60
        out += [rbox("FLOOR", "interior", (dash - rear + .05, 2 * h - .14, .04), ((dash + rear) / 2 + .03, 0, floor), .005, 1),
                rbox("ENGINE TUNNEL", "interior", (dash - rear, .74, .22), ((dash + rear) / 2, 0, floor + .10), .04, 1)]
        ys = np.linspace(-(h - .10), h - .10, 15 if near else 5)
        front = float(B.nose_at(0, sill + .05)) - .10
        path = np.stack([np.minimum(dash - .10 * (ys / h) ** 2, B.nose_at(ys, sill) - .3), ys, np.full(len(ys), sill)], 1)
        deep = front - dash
        sec = [(-deep, -.02), (-.03, -.055), (.06, -.060), (.14, -.045), (.18, .02), (.20, .11), (.13, .27), (.10, .50), (-.24, .50)]
        out.append(self.kept(S, bar("DASHBOARD", "interior", path, sec, [-1.0, 0, 0], angle=30)))
        a = -.95
        c, d = math.cos(a), math.sin(a)
        out += [soft_box("INSTRUMENTS", "dark", (.20, .54, .13), (dash - .10, sy, sill + .10), near=near, r=.05), rbox("INSTRUMENTS", "gloss", (.015, .40, .10), (dash - .205, sy, sill + .09), .008, 1),
                rbox("INSTRUMENTS", "gloss", (.02, .30, .17), (dash - .215, .12, sill - .01), .008, 1)]
        for y in (sy, -sy):
            out += [p.moved(t=(seats[0], y, seat_z)) for p in seat(w=.52, near=near)]
        out += [p.moved([[c, 0, d], [0, 1, 0], [-d, 0, c]], (wheel, sy, sill + .05)) for p in steering(.225)]
        out.append(tube("STEERING COLUMN", "dark", [(wheel + .01, sy, sill + .01), (dash - .06, sy, sill - .25)], .045, 8))
        self.steer = ((wheel, sy, sill + .05), (-c, 0, -d))
        if bunk:
            z = seat_z + .52
            out += [rbox("BUNK", "seat", (.66, 2 * h - .16, .15), (rear + .36, 0, z), .05, 2), rbox("BUNK BASE", "trim", (.66, 2 * h - .16, z - .08 - floor), (rear + .36, 0, (z - .08 + floor) / 2), .02, 1),
                    rbox("PILLOW", "headliner", (.42, .56, .13), (rear + .34, h - .42, z + .13), .06, 2)]
            if upper:
                out += [rbox("BUNK", "seat", (.60, 2 * h - .20, .11), (rear + .34, 0, z + .98), .04, 2), rbox("BUNK BASE", "trim", (.64, 2 * h - .16, .04), (rear + .34, 0, z + .91), .015, 1)]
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

    def done(self, s: Shell, under, open_doors=(), logo=()) -> CabModel:
        out = self.out
        if self.swing or open_doors:
            out[:] = split_doors(out, self.with_)
            out[:] = opened(out, self.doors, {k: 1.0 for k in open_doors})
        V = np.concatenate([p.V for p in out if not any(w in p.name for w in ("MIRROR", "ANTENNA"))])
        B = s.B
        return CabModel(out, self.lamps, self.doors, self.steer, s.S, B.rear, under, B.top, float(V[:, 2].max()), float(V[:, 0].max()), float(2 * np.abs(V[:, 1]).max()), self.mounts, list(logo))


def shield(low, high, z0, z1, depth, nose, soft=.030):
    """The middle of the front pressed in between two leaning edges (|y| at z0 and at z1) -> (bump, scores)."""
    def bump(P):
        q = np.clip((P[:, 2] - z0) / (z1 - z0), 0, 1)
        d = low + (high - low) * q - np.abs(P[:, 1])
        return -depth * smoothstep(d / soft + .5) * np.clip((P[:, 0] - nose + .55) / .05, 0, 1) * smoothstep((P[:, 2] - z0) / .05) * smoothstep((z1 - P[:, 2]) / .05)
    scores = []
    for k in (-.5, 0, .5):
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
