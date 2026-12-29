"""The other hulls (task 0890a; no Blender): ``Pair`` = two hulls under one deck, ``Pontoons`` = two pontoons, columns, braces and a deck box,
``Lined`` = a boat drawn by its long lines (``hull.Line``), in any size. What each answers: ``ship_form.Form``."""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cached_property, lru_cache
from typing import Callable

import manifold3d as m3
import numpy as np

from ..vehicles.kit import rounded
from . import hull as H
from .ship_form import RHO, Area, Form, Numbers, One, Water, closed, painted, steel


def weigh(M: m3.Manifold, draught: float, z=0.0, demi=0.0) -> Water:
    """How a closed body floats with the water at ``z``; ``draught`` = how deep its bottom lies then."""
    W = M.trim_by_plane((0, 0, -1), -z)
    V = W.volume()
    if V <= 0:
        return Water(0, 1e-6, 1e-6, 0, 0, 0, 0)
    P, T = H.arrays(W)
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    v = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    mid = ((a + b + c) / 4 * v[:, None]).sum(0) / v.sum()
    area = inertia = 0.0
    lo, hi = np.full(2, 1e9), np.full(2, -1e9)
    for q in M.slice(z - 1e-4).to_polygons():
        x, y = q[:, 0], q[:, 1]
        x1, y1 = np.roll(x, -1), np.roll(y, -1)
        k = x * y1 - x1 * y
        area += k.sum() / 2
        inertia += (k * (y * y + y * y1 + y1 * y1)).sum() / 12
        lo, hi = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0))
    lwl, bwl = (hi - lo) if area > 0 else np.ptp(P, 0)[:2]
    wide = 2 * demi if demi else bwl
    return Water(V * RHO, float(lwl), float(bwl), float(mid[2] - z + draught), abs(inertia) / V, float(mid[0]), V / max(lwl * wide * draught, 1e-9), demi)


# --------------------------------------------------------------------------------------------- two hulls
class Pair(Form):
    """Two slim hulls (``ship_form.One``) under one deck. ``one`` = one of them, its beam its own; ``beam`` = over both."""
    family = "two"

    def __init__(self, n: Numbers, demi: float):
        self.n, self.demi = n, demi
        self.one = One(replace(n, beam=demi, fore=0.0, aft=0.0))
        self.beam, self.draught, self.depth = n.beam, n.draught, n.depth
        self.y0 = (n.beam - demi) / 2
        self.stern, self.bow, self.why = self.one.stern, self.one.bow, self.one.why
        self.low = n.draught + .55 * (n.depth - n.draught)            # the deck's underside above the bottom
        self.front = self.bow - .07 * n.length

    def deck(self, x) -> float:
        return self.one.deck(x)

    def edge(self, x) -> float:
        return self.y0 + self.one.edge(x) if x < self.bow else 0.0

    def side(self, x, z) -> float:
        y = self.one.side(x, z)
        return self.y0 + y if y > 0 else 0.0

    def under(self, x, y) -> float:
        return self.one.under(x, abs(y) - self.y0) if abs(abs(y) - self.y0) < self.demi / 2 else self.low - self.draught

    def areas(self) -> tuple:
        x1 = self.front
        return (Area("main", self.stern, x1, max(self.deck(self.stern), self.deck(x1)), min(self.edge(self.stern + .01), self.edge(x1))),)

    def water(self, draught=None) -> Water:
        w = self.one.water(draught)
        area_y = w.bm * w.weight                                      # I x RHO of one hull about its own middle
        plane = self._plane(self.draught if draught is None else draught)
        bm = (2 * area_y + 2 * plane * self.y0 ** 2 * RHO) / (2 * w.weight)
        return Water(2 * w.weight, w.lwl, 2 * self.y0 + w.bwl, w.kb, bm, w.lcb, w.block, w.bwl)

    def _plane(self, T) -> float:
        return float(self.one._volume(T, 60, 70)[4])

    def solid(self, fine):
        G = self.one.grid(fine)
        M = closed(G, -self.draught, self.y0) + closed(G, -self.draught, -self.y0)
        b, z = self.y0, self.low - self.draught
        cross = H.side_prism([(self.stern, z), (self.front - .12 * self.n.length, z), (self.front, z + .55 * (self.depth - self.low)), (self.front, 99), (self.stern, 99)], -b, b)
        return (M + cross) ^ H.side_prism(self.one._profile(fine[1]), -self.beam, self.beam)

    def skin(self, M, angle=28.0) -> list:
        return painted(self, M, angle)

    def normals(self, V):
        s = np.where(V[:, 1] < 0, -1.0, 1.0)
        q = V.copy()
        q[:, 1] = s * V[:, 1] - self.y0
        N, off = self.one.normals(q)
        N[:, 1] *= s
        return N, off

    def body(self) -> float:
        return .45 * steel(self.bow - self.stern, self.beam, self.depth)


# --------------------------------------------------------------------------------------------- pontoons
@dataclass(frozen=True)
class Floats:
    """A platform: two pontoons ``length`` long, ``wide`` and ``high``; ``columns`` (4, 6 or 8) of ``across`` metres; the deck box ``box`` metres long and
    ``thick``, its top ``depth`` above the pontoons' bottom."""
    length: float
    beam: float
    depth: float
    draught: float
    wide: float
    high: float
    columns: int = 6
    across: float = 12.0
    box: float = 80.0
    thick: float = 8.0
    braces: str = "tubes"


class Pontoons(Form):
    family = "pontoons"
    ballast = .12

    def __init__(self, n: Floats):
        self.n, self.beam, self.draught, self.depth = n, n.beam, n.draught, n.depth
        self.length = n.length
        self.stern, self.bow = -n.length / 2, n.length / 2
        self.y0 = (n.beam - n.wide) / 2
        self.low = n.depth - n.thick
        self.why = tuple(self._why())
        k = n.columns // 2
        reach = min(n.box, n.length - 2 * .5 * n.wide) / 2 - n.across / 2
        self.xs = tuple(np.linspace(-reach, reach, k))
        self.water = lru_cache(8)(self._water)                         # (each form is kept by who made it)

    def _why(self):
        n, k = self.n, self.n.columns // 2
        if self.low - n.high < 4:
            yield f"Between the pontoons and the deck box {max(0, self.low - n.high):.1f} m are left; columns need 4 m", ("depth", "high", "thick")
        if 2 * n.wide > .8 * n.beam:
            yield f"Two pontoons of {n.wide:.1f} m do not go under {n.beam:.1f} m", ("wide", "beam")
        if n.across > n.wide:
            yield f"Columns of {n.across:.1f} m do not stand on pontoons of {n.wide:.1f} m", ("across", "wide")
        if k * n.across > .8 * n.box:
            yield f"{k} columns of {n.across:.1f} m on a side do not go under a deck of {n.box:.1f} m", ("columns", "across", "box")
        if n.box > n.length - .3 * n.wide:
            yield f"The deck box ({n.box:.1f} m) is longer than the pontoons carry ({n.length - .3 * n.wide:.1f} m)", ("box", "length")
        if n.draught > self.low - 1.5:
            yield f"At {n.draught:.1f} m the water stands {max(0, self.low - n.draught):.1f} m under the deck box; it needs 1.5 m", ("draught", "depth", "thick")

    def deck(self, x) -> float:
        return self.n.depth - self.draught

    def edge(self, x) -> float:
        return self.beam / 2 if abs(x) <= self.n.box / 2 + 1e-6 else 0.0

    def side(self, x, z) -> float:
        return self.beam / 2 if z + self.draught < self.n.high or z + self.draught > self.low and abs(x) < self.n.box / 2 else 0.0

    def under(self, x, y) -> float:
        return -self.draught if abs(abs(y) - self.y0) < self.n.wide / 2 and abs(x) < self.n.length / 2 else self.low - self.draught

    def areas(self) -> tuple:
        b = self.n.box / 2
        return (Area("main", -b, b, self.deck(0), self.beam / 2),)

    def spots(self, what, n) -> tuple:
        r = min(1.9, .16 * self.n.wide)
        k = max(1, (n + 1) // 2)
        xs = np.linspace(-1, 1, k) * (self.n.length / 2 - .9 * self.n.wide) if k > 1 else (self.stern + .9 * self.n.wide,)
        return tuple((float(x), s * self.y0, -self.draught - 1.25 * r, r, -self.draught) for x in xs for s in (-1, 1))[:max(2, n)]

    def _pontoon(self, fine):
        n = self.n
        r, e = .16 * n.high, .5 * n.wide
        q = np.linspace(0, np.pi / 2, max(2, fine[0] // 8) + 1)
        h = np.concatenate([r * (1 - np.cos(q)), n.high - r * (1 - np.cos(q[::-1]))])
        k = np.linspace(0, np.pi / 2, max(3, fine[1] // 9) + 1)
        x = np.concatenate([-n.length / 2 + e * (1 - np.cos(k)), n.length / 2 - e * (1 - np.cos(k[::-1]))])
        end = np.concatenate([np.sin(k), np.sin(k[::-1])])
        rim = np.concatenate([r * (1 - np.sin(q)), r * (1 - np.sin(q[::-1]))])
        Y = np.maximum(0, (n.wide / 2 - rim)[:, None] * end[None])
        Y[:, 0] = Y[:, -1] = 0
        X = np.broadcast_to(x, Y.shape) * (1 - (rim / (n.length / 2))[:, None])
        return np.stack([X, Y, np.broadcast_to(h[:, None], Y.shape)], 2)

    def solid(self, fine):
        n, T = self.n, self.draught
        G = self._pontoon(fine)
        M = closed(G, -T, self.y0) + closed(G, -T, -self.y0)
        a, seg = n.across / 2, max(2, fine[0] // 7)
        col = m3.CrossSection([rounded([(-a, -a), (a, -a), (a, a), (-a, a)], .28 * n.across, seg)]).extrude(self.low - n.high + 1.2)
        yc = n.beam / 2 - a - .02 * n.beam
        yc = min(yc, self.y0 + n.wide / 2 - a)
        for x in self.xs:
            for s in (-1, 1):
                M = M + col.translate([x, s * yc, n.high - .6 - T])
        if n.braces != "none":
            rr = max(.55, .09 * n.across)
            c = m3.Manifold.cylinder(2 * yc, rr, rr, max(6, fine[0] // 2)).rotate([90, 0, 0]).translate([0, yc, 0])
            for x in (self.xs if n.braces == "tubes" else self.xs[:: max(1, len(self.xs) - 1)]):
                M = M + c.translate([x, 0, n.high + 1.6 * rr - T])
        b, w, k = n.box / 2, n.beam / 2, min(1.5, .3 * n.thick)
        hull = np.array([[x, y, z] for x, y, z in ((s * (b - (k if low else 0)), t * (w - (k if low else 0)), (self.low if low else self.low + k)) for s in (-1, 1) for t in (-1, 1) for low in (1, 0))]
                        + [[s * b, t * w, n.depth] for s in (-1, 1) for t in (-1, 1)])
        return M + m3.Manifold.hull_points((hull - [0, 0, T]).tolist())

    def _water(self, draught=None) -> Water:
        T = self.draught if draught is None else draught
        w = weigh(self.solid((16, 40)), T, T - self.draught)
        return replace(w, block=w.weight / RHO / (w.lwl * w.bwl * T))

    def skin(self, M, angle=28.0) -> list:
        def sort(c, n, k):
            k[(c[:, 2] > self.low - self.draught - .05) & (k == "hull")] = "house"
        return painted(self, M, 34.0, sort)

    def body(self) -> float:
        n = self.n
        return .22 * (2 * n.length * n.wide * n.high) + .20 * n.columns * n.across ** 2 * (self.low - n.high) + .20 * n.box * n.beam * n.thick


# --------------------------------------------------------------------------------------------- drawn by its long lines
@dataclass(frozen=True)
class Plan:
    """A boat as she was drawn: her lines from the transom forward, in metres, afloat at z = 0. Two hulls: ``y0`` their middles, ``inner`` the breadth
    of their inner sides, ``cross`` the deck between them from the side. ``cut(form, M)`` -> her body with wells and steps cut out."""
    lines: tuple
    deck: float                                                        # the main deck's height
    y0: float = 0.0
    inner: float = 1.0
    cross: tuple = ()
    cut: Callable = lambda form, M: M
    fine: tuple = (26, 56)                                             # strips along her: light, near
    spots: dict = None                                                 # {"jet": ((x, y, z, radius, top), …)} as she was drawn
    main: tuple = ()                                                   # the main deck's ends (else stern to bow)
    floor: float | None = None                                         # the height of a well one stands in, when it is not the deck
    bare: Callable | None = None                                       # (form, middles, normals, keys): faces with a paint of their own

    @cached_property
    def size(self) -> tuple:
        """Length, beam, depth and draught as drawn."""
        P = np.concatenate([np.array(q.pts, float) for q in self.lines])
        T = -P[:, 2].min()
        return P[:, 0].max() - P[:, 0].min(), 2 * (self.y0 + P[:, 1].max()), self.deck + T, T

    @cached_property
    def ends(self) -> tuple:
        return min(q.pts[0][0] for q in self.lines), max(q.pts[-1][0] for q in self.lines)

    def moved(self, x: float, length: float) -> float:
        """Where x of the boat as she was drawn is on one of this length: her middle fifth takes what she is longer."""
        a, b = self.ends
        return x + (length - self.size[0]) / 2 * max(-1.0, min(1.0, (x - (a + b) / 2) / (.10 * (b - a))))


class Lined(Form):
    """A ``Plan`` in another size: longer = a longer middle, her ends stay as they are; wider = all across alike; deeper = below and above the water each for itself."""

    def __init__(self, plan: Plan, length=None, beam=None, depth=None, draught=None):
        L0, B0, D0, T0 = plan.size
        self.plan, self.length, self.beam, self.depth, self.draught = plan, length or L0, beam or B0, depth or D0, draught or T0
        P = np.array(plan.lines[-1].pts, float)
        ends = self.x0, self.x1 = plan.ends
        self.kz, self.ku = self.draught / T0, (self.depth - self.draught) / (D0 - T0)
        self.kb = self.beam / B0
        half = B0 / 2 - plan.y0
        self.ky = self.kb if not plan.y0 else self.kb ** .5
        self.y0 = self.beam / 2 - half * self.ky if plan.y0 else 0.0
        self.family = "two" if plan.y0 else "one"
        self.edge0 = lambda x: plan.y0 + float(H.curve(P[:, 0], P[:, 1], [x])[0])
        self.top0 = lambda x: float(H.curve(P[:, 0], P[:, 2], [x])[0])
        self.stern, self.bow = self.X(ends[0]), self.X(ends[1])
        self.lines = tuple(H.Line(tuple((self.X(x), y * self.ky, self.Z(z)) for x, y, z in q.pts), q.bulge, q.rows) for q in plan.lines)
        self.cross = tuple((self.X(x), self.Z(z)) for x, z in plan.cross)
        # her lines read at 3,001 places once: what stands on her asks for them hundreds of times
        self._x = np.linspace(self.stern - .5, self.bow + .5, 3001)
        self._yz = np.array([[H.curve([p[0] for p in q.pts], [p[k] for p in q.pts], np.minimum(self._x, q.pts[-1][0])) for k in (1, 2)] for q in self.lines])
        self.why = ()
        self._w = {}

    # ---- a point of the boat as she was drawn -> where it is on this one
    def X(self, x) -> float:
        return self.plan.moved(x, self.length)

    def Z(self, z) -> float:
        return z * (self.kz if z < 0 else self.ku)

    def at(self, x, y, z) -> tuple:
        """Something that stands on her deck, or on her side: it keeps its distance from the deck's edge when it stands near it."""
        q = self.X(x)
        e0, e1 = self.edge0(x), self.edge(q)
        y2 = y + np.sign(y) * (e1 - e0) if abs(y) > .45 * e0 else y
        up = self.top0(x)
        return q, float(y2), z + (self.top(q) - up) if z >= .5 * up else self.Z(z)

    def across(self, x, half, z0, z1) -> tuple:
        """The same for something that reaches across her: (x, half its breadth, from, to)."""
        q = self.X(x)
        up = self.top(q) - self.top0(x)
        return q, half * self.kb, z0 + up, z1 + up

    def path(self, pts) -> list:
        """The same for a line of points."""
        return [self.at(*p) for p in pts]

    def deck(self, x) -> float:
        return self.Z(self.plan.deck if self.plan.floor is None else self.plan.floor)

    def areas(self) -> tuple:
        a, b = self.plan.main or (self.x0, self.x1)
        a, b = self.X(a), self.X(b)
        return (Area("main", a, b, self.deck(0), min(self.edge(x) for x in np.linspace(a + .01, b - .01, 7))),)

    def edge(self, x) -> float:
        return self.y0 + float(np.interp(x, self._x, self._yz[-1, 0]))

    def top(self, x) -> float:
        return float(np.interp(x, self._x, self._yz[-1, 1]))

    def _cut_at(self, x):
        """(half breadths, heights) of her lines at x."""
        k = min(2999, max(0, int((x - self._x[0]) / (self._x[1] - self._x[0]))))
        t = (x - self._x[k]) / (self._x[1] - self._x[0])
        P = self._yz[:, :, k] * (1 - t) + self._yz[:, :, k + 1] * t
        return P[:, 0], P[:, 1]

    def side(self, x, z) -> float:
        y, h = self._cut_at(x)
        return self.y0 + float(np.interp(z, h, y))

    def under(self, x, y) -> float:
        b, h = self._cut_at(x)
        return float(np.interp(abs(abs(y) - self.y0), b, h))

    def spots(self, what, n) -> tuple:
        got = (self.plan.spots or {}).get(what)
        if not got:
            return super().spots(what, n)
        if what == "engine":                                           # side by side on the transom
            x, _y, z, r, top = got[0]
            return tuple((self.X(x), .68 * (k - (n - 1) / 2) * -1, self.Z(z), r, self.Z(top)) for k in range(n))
        s = min(self.kz, 1.4)
        return tuple((self.X(x), float(np.sign(y)) * self.y0 if self.y0 else y, self.Z(z), r * s, self.Z(top)) for x, y, z, r, top in got)

    def solid(self, fine) -> m3.Manifold:
        n = self.plan.fine[0 if fine[1] < 60 else 1] if fine[1] >= 20 else 10
        if not self.plan.y0:
            M = H.solid(*H.loft(self.lines, 0, 1, n))
        else:
            M = H.solid(*H.loft(self.lines, self.y0, self.plan.inner, n)) + H.solid(*H.loft(self.lines, -self.y0, self.plan.inner, n)) + H.side_prism(self.cross, -self.y0, self.y0)
        return self.plan.cut(self, M)

    def water(self, draught=None) -> Water:
        T = round(self.draught if draught is None else draught, 4)
        got = self._w.get(T)
        if got is None:
            demi = 2 * self.side(0, 0) - 2 * self.y0 if self.y0 else 0.0
            demi = demi * (1 + self.plan.inner) / 2
            got = self._w[T] = weigh(self.solid((16, 40)), T, T - self.draught, demi)
        return got

    def skin(self, M, angle=28.0) -> list:
        low = self.deck(0) - .06

        def sort(c, n):
            k = np.where((n[:, 2] > .85) & (c[:, 2] > low), "deck", "hull").astype(object)
            if self.plan.bare is not None:
                self.plan.bare(self, c, n, k)
            return k
        return H.faces(M, "HULL", sort, angle)

    def body(self) -> float:
        return .55 * steel(self.length, self.beam, self.depth)
