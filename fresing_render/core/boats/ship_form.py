"""A ship's hull from numbers (task 0890a; no Blender): length, beam, depth, draught, fullness, straight middle, bow, stern, sheer, raised ends.

The side is one formula: ``One.half(x, h)`` = half her breadth at x, h metres above the bottom. Every waterline runs from ``back(h)`` to
``front(h)``: a run, a straight middle, an entrance. The mesh, the light on it (its normals come from the formula, not from the triangles),
her water, weight and stability are all read from that one formula, so they always belong together. The ends are worked out until the
hull has the fullness asked for; what cannot be is said in a sentence (``why``).

Other hulls answer the same questions (``Form``): ``ship_forms.py`` has two hulls under one deck, pontoons with columns, and a boat drawn by its long lines.

Metres and tonnes; x forward (0 = the middle of her length), y to port, z up from the water she floats in. h = z + draught.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import manifold3d as m3
import numpy as np

from ..vehicles.kit import Part, auto_smooth, weld
from . import hull as H

RHO = 1.025
BOWS = (("bulb", "Bulb, leaning forward"), ("straight", "Upright, no bulb"), ("axe", "Axe: upright and very sharp"), ("back", "Turned back"), ("spoon", "Spoon: round and leaning"), ("flat", "Flat, like a barge"))
STERNS = (("transom", "Cut off square, one skeg"), ("cruiser", "Round"), ("slope", "Flat bottom rising in a slope"), ("pods", "Rising bottom for pods"))


# --------------------------------------------------------------------------------------------- what every hull answers
@dataclass(frozen=True)
class Water:
    """How she floats: ``weight`` t of sea water pushed away, ``lcb`` where its middle lies, ``kb`` and ``bm`` metres above the bottom."""
    weight: float
    lwl: float
    bwl: float
    kb: float
    bm: float
    lcb: float
    block: float
    demi: float = 0.0


@dataclass(frozen=True)
class Area:
    """A deck to stand on: from ``x0`` to ``x1`` at height ``z``; ``half`` = the least half breadth on it."""
    id: str
    x0: float
    x1: float
    z: float
    half: float

    @property
    def length(self) -> float:
        return self.x1 - self.x0


class Form:
    """The questions every hull answers. ``why`` = [(sentence, names of the numbers)] when her numbers do not go together."""
    why: tuple = ()
    stern = bow = beam = draught = 0.0      # her ends (x), her breadth, how deep her body goes
    family = "one"
    ballast = .42                           # how high her tanks lie, as a share of her depth

    def areas(self) -> tuple:
        """Her decks, the main one first; "fore" and "aft" = raised ends."""
        raise NotImplementedError

    def deck(self, x: float) -> float:
        """The deck's height at x."""
        raise NotImplementedError

    def edge(self, x: float) -> float:
        """Half the deck's breadth at x."""
        raise NotImplementedError

    def side(self, x: float, z: float) -> float:
        """Half her breadth at (x, z)."""
        raise NotImplementedError

    def under(self, x: float, y: float) -> float:
        """The height of her underside at (x, y): what a propeller has above it."""
        raise NotImplementedError

    def water(self, draught: float | None = None) -> Water:
        raise NotImplementedError

    def solid(self, fine: tuple) -> m3.Manifold:
        """One closed body; ``fine`` = (levels, columns)."""
        raise NotImplementedError

    def skin(self, M, angle=28.0) -> list:
        """``M`` (her solid, cut or not) as painted parts: hull, deck, house (the walls of raised ends)."""
        raise NotImplementedError

    def spots(self, what: str, n: int) -> tuple:
        """Where her propellers go: ``n`` times (x, y, z of the hub, radius, the hull's height over it), as deep as her keel and clear of the plates.
        ``what``: "prop" (behind the hull, a rudder behind it), "pod" (hangs under it), "azimuth" (the same on a short leg, where a sloping stern leaves just room), "jet" (in the transom), "outboard"."""
        T, b = self.draught, self.beam / 2
        ys = (0.0,) if n == 1 else tuple(np.linspace(-1, 1, n) * (.52 if n == 2 else .62) * b)
        if self.family == "two":
            ys = (-self.y0, self.y0)
        if what in ("jet", "outboard"):
            r = min(.28 * T, .09 * self.beam, 1.1)
            return tuple((self.stern, float(y), -.09 * T, r, self.areas()[0].z) for y in ys)
        if what == "azimuth":
            r = min((.30 if n < 3 else .25) * T, 2.3, .36 * self.beam / max(n, 2))
            out = []
            for y in ys:
                X = np.linspace(self.stern + 1.7 * r, self.stern + 1.7 * r + .26 * (self.bow - self.stern), 60)
                top = np.array([min(self.under(x - r, y), self.under(x + r, y)) for x in X])
                room = np.nonzero(top + T >= 2.35 * r)[0]
                k = int(room[-1]) if len(room) else int(np.argmax(top))
                q = min(r, (top[k] + T) / 2.3)
                out.append((float(X[k]), float(y), -T + 1.06 * q, float(q), float(top[k])))
            return tuple(out)
        r = {1: .31, 2: .25, 3: .23}.get(n, .20) * T * (1.0 if what == "prop" else .85)
        back = (1.35 * r + 1.9 * r) if what == "prop" else 1.6 * r
        out = []
        for y in ys:
            best = (0.0, 0.0, 0.0)
            for x in np.linspace(self.stern + back, self.stern + back + .22 * (self.bow - self.stern), 24):
                top = min(self.under(x - (0 if what == "prop" else r), y), self.under(x + .1 * r, y))
                q = min(r, (top + T) / (2.25 if what == "prop" else 2.7))
                if what == "pod" and top > .05 * T and best[0] > 0:    # (not on a long leg under a stern high over the water)
                    continue
                if q > best[0] * 1.02:
                    best = (q, float(x), float(top))
                if q >= r * .999:
                    break
                if what == "pod" and best[2] > .05 * T >= top:
                    best = (q, float(x), float(top))
            q, x, top = best
            out.append((x, float(y), -T + 1.06 * q, q, top))
        return tuple(out)

    def blocks(self) -> list:
        """What of her stands above the main deck, as boxes (x0, x1, y0, y1, z0, z1): nothing else may be there."""
        return []

    def body(self) -> float:
        """Tonnes of her steel (or aluminium), without houses and gear."""
        return steel(self.bow - self.stern, self.beam, self.areas()[0].z + self.draught)


def steel(L, B, D) -> float:
    """2 t on every square metre of length x beam: 14,434 t for 159 x 45.5 x 9 m (an owner's sheet), 42,600 t for a 333 x 60 m tanker, 11,000 for
    a tanker of 183 x 32 m (``tasks/0890/REF-ships.md``); a short or a shallow hull has thinner plates."""
    return 2.0 * L * B * min(1.0, L / 150.0) * min(1.0, (D / 9.0) ** .7)


def clip(a, lo, hi):
    """np.clip, four times as quick for a single number."""
    return np.minimum(np.maximum(a, lo), hi)


def ease(t):
    t = clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def fall(t, area, blunt=1.0):
    """1 at t = 0, 0 at t = 1, flat where it begins: a waterline from the straight middle to its end. ``area`` = the mean height, .5 (hollow) … .92
    (full); ``blunt`` 1 = ends in a point, 2 = ends round."""
    t = clip(t, 0.0, 1.0)
    a = clip(area, .5, .93)
    k = clip((2 / 3 - a) * 12, 0, 2)
    p = np.where(a > 2 / 3, a / (1 - np.minimum(a, .93)), 2.0)
    f = np.where(a > 2 / 3, 1 - np.power(t, p), 1 - t * t * (1 + k * (1 - t)))
    return np.power(np.maximum(f, 0.0), 1.0 / blunt)


# --------------------------------------------------------------------------------------------- one hull
@dataclass(frozen=True)
class Numbers:
    """What a hull is made from. ``full`` = her water as a share of the box round it; ``middle`` = the straight part as a share of her length (None:
    follows the fullness); ``fore`` / ``aft`` = how long the raised ends are and how high they stand above the main deck."""
    length: float
    beam: float
    depth: float
    draught: float
    full: float = .75
    middle: float | None = None
    bow: str = "bulb"
    stern: str = "transom"
    sheer: float = 0.0
    fore: float = 0.0
    fore_high: float = 0.0
    aft: float = 0.0
    aft_high: float = 0.0
    bilge: float | None = None


class One(Form):
    def __init__(self, n: Numbers):
        self.n = n
        self.length, self.beam, self.depth, self.draught = n.length, n.beam, n.depth, n.draught
        self.stern, self.bow = -n.length / 2, n.length / 2
        self.high = n.depth + max(n.fore_high if n.fore else 0, n.aft_high if n.aft else 0) + n.sheer
        self.mid = n.middle if n.middle is not None else float(clip(1.5 * (n.full - .55), .03, .60))
        self.r = min(.6 * n.draught, n.bilge if n.bilge is not None else n.beam * float(clip(.11 - .25 * (n.full - .55), .03, .11)))
        self.why = ()
        self._water = {}                                              # what was worked out before
        self.s = self._solve()

    # ---- the waterlines' ends
    def front(self, h):
        """Where the stem stands at height h, without the bulb."""
        n, L, T = self.n, self.length, self.draught
        h = np.asarray(h, float)
        up = clip((h - T) / max(self.high - T, 1e-6), 0, 1)
        dn = clip(1 - h / T, 0, 1)
        if n.bow == "flat":
            hs = min(.78 * n.depth, 1.25 * T)
            return self.bow - self.rake_f * clip(1 - h / hs, 0, 1)
        lean = {"bulb": .030, "straight": .004, "axe": .002, "back": .0, "spoon": .060}[n.bow] * L
        lean = min(lean, .75 * (self.high - T))
        if n.bow == "back":                                           # farthest forward a little over the water, then back
            top = min(.055 * L, .45 * (self.high - T))
            return self.bow - top * ease(up) ** 1.2 - .012 * L * dn ** 2
        foot = {"bulb": .010, "straight": .008, "axe": .0, "spoon": .085}[n.bow] * L
        k = 1.6 if n.bow == "spoon" else 1.0
        on = lean * k / max(self.high - T, 1e-6) * T                  # the stem goes on below the water the way it comes down to it
        return self.bow - lean * (1 - up) ** k - on * (dn - dn * dn / 2) - foot * dn ** 2

    def _bulb(self):
        """(its middle x, height, how far it stands out, half its height, half its width)"""
        n, L, T = self.n, self.length, self.draught
        xw = float(self.front(T))
        out = min(.026 * L, self.bow - xw - .1)
        return xw - .004 * L, .50 * T, max(out, .3) + .004 * L, .47 * T, min(.085 * n.beam, .30 * T)

    def nose(self, h):
        """Where the waterline really ends: the stem or the bulb."""
        x = self.front(h)
        if self.n.bow != "bulb":
            return x
        xc, hc, a, rh, _w = self._bulb()
        q = 1 - ((np.asarray(h, float) - hc) / rh) ** 2
        return np.where(q > 0, np.maximum(x, xc + a * np.sqrt(np.maximum(q, 0))), x)

    def back(self, h):
        n, L, T = self.n, self.length, self.draught
        h = np.asarray(h, float)
        if n.stern in ("slope", "pods"):
            hs = self.lift
            return self.stern + self.rake_a * clip(1 - h / hs, 0, 1) ** (1.0 if n.stern == "slope" else 1.35)
        h1, h2 = self.tuck
        c = clip((h - h1) / (h2 - h1), 0, 1)
        post = self.post
        return post - (post - self.stern) * np.power(c, .62)

    @property
    def tuck(self) -> tuple:
        """Between which two heights the hull comes out to its full overhang at a "transom" or "cruiser" stern."""
        return .74 * self.draught, 1.06 * self.draught

    @property
    def corner(self) -> float:
        """How round the two corners of a square stern are, seen from above; 0: sharp."""
        return 0.0

    @property
    def post(self):
        """Where the hull ends below the overhang of a "transom" or "cruiser" stern: one propeller turns behind it."""
        return self.stern + min(max(.046 * self.length, .95 * self.draught), .10 * self.length)

    @property
    def lift(self):
        """How high the bottom has risen at the stern of a "slope" or "pods" hull."""
        return min((1.0 if self.n.stern == "slope" else 1.03) * self.draught, .85 * self.depth)

    def spots(self, what, n) -> tuple:
        if what == "prop" and n == 1 and self.n.stern in ("transom", "cruiser"):
            T = self.draught
            x = self.post - .13 * T
            top = min(self.under(x, 0.0), self.under(x - .2 * T, 0.0))
            q = min(.31 * T, (top + T) / 2.25)
            return ((x, 0.0, -T + 1.06 * q, q, top),)
        return super().spots(what, n)

    def _ends(self, h):
        """For heights h: (x of the run's end, half breadth there, length of the run, its area, bluntness; the same of the entrance)."""
        n, L, T, s = self.n, self.length, self.draught, self.s
        h = np.asarray(h, float)
        up, dn = clip((h - T) / max(self.high - T, 1e-6), 0, 1), clip(1 - h / T, 0, 1)
        rest = (1 - self.mid) * L
        # the entrance
        xf = self.front(h)
        le = .46 * rest * (1 - {"bulb": .50, "straight": .35, "axe": .12, "back": .22, "spoon": .45, "flat": 0}[n.bow] * ease(up))
        le = le + (xf - float(self.front(T)))                         # the straight middle ends at the same place whatever the stem does
        le = le * (1 + .10 * dn ** 1.5)
        ye = np.zeros_like(h)
        af = clip(.50 + .42 * s - .10 * dn ** 1.5 + {"bulb": .16, "straight": .10, "axe": .02, "back": .05, "spoon": .10, "flat": 0}[n.bow] * ease(up), .5, .92)
        bf = 1 + clip((n.full - .68) / .14, 0, 1) * np.ones_like(h) + (.55 * ease(up * 1.5) if n.bow in ("bulb", "spoon", "straight") else 0)
        if n.bow == "flat":
            le, ye, af, bf = np.full_like(h, .035 * L) , np.full_like(h, .94), np.full_like(h, .75), np.ones_like(h)
        # the run
        xa = self.back(h)
        if n.stern in ("slope", "pods"):
            w = .95 if n.stern == "slope" else .84
            lr, yr = np.full_like(h, .10 * L if n.stern == "slope" else .20 * L), np.full_like(h, w)
            aa, ba = np.full_like(h, .72), np.ones_like(h)
        else:
            c = clip((h - self.tuck[0]) / (self.tuck[1] - self.tuck[0]), 0, 1)
            wide = .84 if n.stern == "transom" else .0
            yr = .014 + (wide - .014) * ease(c) ** .8 + (.08 * ease(up) if wide else 0) if wide else .014 * (1 - c)
            lr = .54 * rest * (1 - .45 * ease(up)) - (xa - float(self.back(T)))
            aa = clip(.50 + .42 * s - .16 * dn ** 1.5 + .06 * ease(c), .5, .92)
            ba = np.ones_like(h) if wide else 1 + .9 * ease(c)
        lr = np.maximum(lr, .02 * L)
        return xa, yr, lr, aa, ba, xf, ye, le, af, bf

    def bilge(self, h):
        """1, less where the bilge rounds into the bottom."""
        r, b = self.r, self.beam / 2
        q = clip(1 - np.asarray(h, float) / r, 0, 1)
        return 1 - r / b * (1 - np.sqrt(np.maximum(1 - q * q, 0)))

    def half(self, x, h):
        """Half her breadth at x, h above the bottom (arrays that fit each other)."""
        x, h = np.broadcast_arrays(np.asarray(x, float), np.asarray(h, float))
        return self._half(x, h, self._ends(h))

    def _half(self, x, h, ends):
        xa, yr, lr, aa, ba, xf, ye, le, af, bf = ends
        y = np.ones_like(x)
        ta, tf = (xa + lr - x) / lr, (x - (xf - le)) / np.maximum(le, 1e-6)
        y = np.where(ta > 0, yr + (1 - yr) * fall(ta, aa, ba), y)
        y = np.minimum(y, np.where(tf > 0, ye + (1 - ye) * fall(tf, af, bf), 1.0))
        y = np.where((x < xa - 1e-6) | (x > xf + 1e-6), 0.0, y) * self.bilge(h) * self.beam / 2
        r = self.corner
        if r > 0:
            h1, h2 = self.tuck
            share = clip(r / np.maximum(yr * self.beam / 2, 1e-6), 0, .5) * clip((h - h1) / (h2 - h1), 0, 1)
            y = y * (1 - share * (1 - np.sqrt(1 - clip(1 - (x - xa) / r, 0, 1) ** 2)))
        if self.n.bow == "bulb":
            xc, hc, a, rh, w = self._bulb()
            q = 1 - ((h - hc) / rh) ** 2 - (np.maximum(0, x - xc) / a) ** 2
            b = w * np.sqrt(np.maximum(q, 0)) * ease((x - (xc - .06 * self.length)) / (.05 * self.length))
            y = np.minimum(np.sqrt(y * y + b * b), self.beam / 2)
        return y

    # ---- the fullness
    def _solve(self) -> float:
        n = self.n

        def at(s):
            self.s = s
            self.rake_a = (.34 - .24 * s) * self.length if n.stern == "slope" else (.42 - .26 * s) * self.length
            self.rake_f = (.22 - .16 * s) * self.length
            return self._volume(n.draught, 18, 26)[0]
        lo, hi = at(0.0), at(1.0)
        if not lo - .004 <= n.full <= hi + .004:
            self.why = ((f"With these ends and a straight middle of {100 * self.mid:.0f} % her fullness is from {math.ceil(lo * 100 - 1e-6) / 100:.2f} to {math.floor(hi * 100 + 1e-6) / 100:.2f}, not {n.full:.3g}", ("full", "middle", "bow", "stern")),)
        a, b = 0.0, 1.0
        fa, fb, c = lo - n.full, hi - n.full, 0.0
        for _ in range(40):                                            # a chord with a bisection now and then: the same answer in a third of the steps
            c = (a * fb - b * fa) / (fb - fa) if _ % 3 < 2 and fa < 0 < fb else (a + b) / 2
            fc = at(c) - n.full
            if abs(fc) < 1e-7 or b - a < 1e-7:
                break
            a, b, fa, fb = (c, b, fc, fb) if fc < 0 else (a, c, fa, fc)
        return c

    def _volume(self, T, levels, cols):
        """(block, volume, middle x, middle h, area, inertia, lwl, bwl) of the water up to T."""
        q = np.linspace(0, 1, levels) ** 1.5
        h = np.maximum(q * T, 1e-4)
        ends = self._ends(h)
        xa, _yr, lr, *_a, xf, _ye, le, _af, _bf = ends
        x1, x2, x3 = xa + lr, xf - le, self.nose(h)
        u = np.linspace(0, 1, cols)
        v = 1 - (1 - u) ** 2                                          # closer together towards the ends
        X = np.concatenate([xa[:, None] + (x1 - xa)[:, None] * (u ** 1.5), x1[:, None] + (x2 - x1)[:, None] * u[1:], x2[:, None] + (x3 - x2)[:, None] * v[1:]], 1)
        X = np.maximum.accumulate(X, 1)
        Hh = np.broadcast_to(h[:, None], X.shape)
        Y = self._half(X, Hh, tuple(e[:, None] if np.ndim(e) else e for e in ends))
        dx = np.diff(X, axis=1)
        m = (Y[:, 1:] + Y[:, :-1])
        A = (m * dx).sum(1)
        Mx = (m * dx * (X[:, 1:] + X[:, :-1]) / 2).sum(1)
        dh = np.diff(h)
        V = ((A[1:] + A[:-1]) / 2 * dh).sum() + A[0] * h[0]
        Vx = ((Mx[1:] + Mx[:-1]) / 2 * dh).sum()
        Vh = ((A[1:] * h[1:] + A[:-1] * h[:-1]) / 2 * dh).sum()
        inertia = 2 / 3 * (((Y[-1, 1:] ** 3 + Y[-1, :-1] ** 3) / 2) * dx[-1]).sum()
        lwl, bwl = float(x3[-1] - xa[-1]), float(2 * Y[-1].max())
        return V / max(lwl * self.beam * T, 1e-9), V, Vx / V, Vh / V, A[-1], inertia, lwl, bwl

    def water(self, draught=None) -> Water:
        T = self.draught if draught is None else draught
        got = self._water.get(round(T, 5))
        if got is None:
            block, V, x, h, _A, inertia, lwl, bwl = self._volume(T, 60, 70)
            got = self._water[round(T, 5)] = Water(V * RHO, lwl, bwl, h, inertia / V, x, block)
        return got

    # ---- her decks
    def _steps(self):
        n = self.n
        return (self.stern + n.aft if n.aft and n.aft_high else self.stern, self.bow - n.fore if n.fore and n.fore_high else self.bow)

    def deck(self, x) -> float:
        n = self.n
        a, f = self._steps()
        up = n.aft_high if x < a else n.fore_high if x > f else 0.0
        return n.depth - n.draught + up + self.sheer(x)

    def sheer(self, x) -> float:
        t = x / (self.length / 2)
        return self.n.sheer * max(0.0, (t - .35) / .65) ** 2 + .4 * self.n.sheer * max(0.0, (-t - .45) / .55) ** 2

    def edge(self, x) -> float:
        """Read from a table made once (asked hundreds of times for one ship)."""
        got = self._water.get("edge")
        if got is None:
            a, f = self._steps()
            cut = sorted({self.stern, a, f, self.bow})
            xs = np.concatenate([np.linspace(p + 1e-6, q - 1e-6, max(9, int(400 * (q - p) / self.length))) for p, q in zip(cut, cut[1:])])
            if self.corner > 0:
                xs = np.unique(np.concatenate([xs, self.stern + 1e-6 + self.corner * np.linspace(0, 1, 13) ** 2]))
            got = self._water["edge"] = xs, self.half(xs, np.array([self.deck(x) for x in xs]) + self.draught)
        return float(np.interp(x, *got))

    def side(self, x, z) -> float:
        return float(self.half(x, z + self.draught))

    def areas(self) -> tuple:
        if "areas" not in self._water:
            self._water["areas"] = self._areas()
        return self._water["areas"]

    def _areas(self) -> tuple:
        a, f = self._steps()

        def area(i, x0, x1):
            xs = np.linspace(x0 + 1e-3, x1 - 1e-3, 9)
            zs = [self.deck(x) for x in xs]
            return Area(i, x0, x1, max(zs), float(min(self.half(xs, np.array(zs) + self.draught))))
        out = [area("main", a, f)]
        if a > self.stern:
            out.append(area("aft", self.stern, a))
        if f < self.bow:
            out.append(area("fore", f, self.bow))
        return tuple(out)

    def under(self, x, y) -> float:
        h = np.linspace(1e-3, self.high, 240)
        ok = self.half(np.full(240, float(x)), h) >= abs(y) + 1e-6
        return float(h[int(np.argmax(ok))] if ok.any() else self.high) - self.draught

    def blocks(self) -> list:
        a, f = self._steps()
        z0, b, out = self.n.depth - self.draught, self.beam / 2, []
        if a > self.stern:
            out.append((self.stern, a, -b, b, z0, z0 + self.n.aft_high))
        if f < self.bow:
            out.append((f, self.bow, -b, b, z0, z0 + self.n.fore_high))
        return out

    # ---- her shape
    def _levels(self, n):
        """Heights that lie closer together where her lines change."""
        h = np.linspace(1e-4, self.high, 900)
        e = self._ends(h)
        L, b = self.length, self.beam / 2
        F = np.stack([h / self.high * 1.2, e[0] / L * 6, self.nose(h) / L * 6, e[1] * 2.0, e[2] / L * 2, e[7] / L * 2, e[3], e[8], self.bilge(h) * b / self.r * 1.1,
                      self.half(np.full(900, self.stern + .06 * L), h) / b, self.half(np.full(900, self.bow - .06 * L), h) / b], 1)
        c = np.concatenate([[0], np.cumsum(np.abs(np.diff(F, axis=0)).sum(1))])
        return np.interp(np.linspace(0, c[-1], n), c, h)

    def grid(self, fine):
        """Points of her port side, (levels, columns, 3), h instead of z."""
        nl, nc = fine
        h = self._levels(nl)
        ends = self._ends(h)
        xa, _yr, lr, *_r, xf, _ye, le, _af, _bf = ends
        x1, x2, x3 = xa + lr, xf - le, self.nose(h)
        x1, x2 = np.minimum(x1, (x1 + x2) / 2), np.maximum(x2, (x1 + x2) / 2)
        ne, nm = int(.40 * nc), max(2, int(.12 * nc))
        u = np.linspace(0, 1, ne + 1)
        rows = [xa[:, None] + (x1 - xa)[:, None] * (.35 * u + .65 * u ** 2), x1[:, None] + (x2 - x1)[:, None] * np.linspace(0, 1, nm + 1)[1:],
                x2[:, None] + (xf - x2)[:, None] * (1 - (1 - u[1:]) ** 1.9)]
        if self.n.bow == "bulb":
            w = np.linspace(0, 1, max(3, int(.10 * nc)) + 1)[1:]
            rows.append(xf[:, None] + (x3 - xf)[:, None] * np.sin(w * math.pi / 2))
        X = np.maximum.accumulate(np.concatenate(rows, 1), 1)
        Hh = np.broadcast_to(h[:, None], X.shape)
        Y = self._half(X, Hh, tuple(e[:, None] for e in ends))
        if self.n.bow == "bulb":
            Y[:, -1] = np.where(x3 > xf + 1e-6, 0.0, Y[:, -1])
        if self.n.bow != "flat":
            Y[:, -1] = 0.0
        return np.stack([X, Y, Hh], 2)

    def solid(self, fine) -> m3.Manifold:
        M = closed(self.grid(fine), -self.draught)
        return M ^ H.side_prism(self._profile(fine[1]), -self.beam, self.beam)

    def _profile(self, nc):
        """Her outline from the side up to the decks [(x, z)], a little larger where it is not to cut."""
        a, f = self._steps()
        far = 5.0
        xs = {self.stern - far, self.bow + far}
        if self.n.sheer:
            xs |= set(np.linspace(self.stern, self.bow, max(10, nc // 2)))
        pts = []
        for x in sorted(xs | {a, f}):
            for step in ((x - 1e-7, x + 1e-7) if x in (a, f) and self.stern < x < self.bow else (x,)):
                pts.append((x, self.deck(min(max(step, self.stern), self.bow))))
        return [(self.stern - far, -self.draught - far), (self.bow + far, -self.draught - far), *reversed(pts)]

    def skin(self, M, angle=28.0) -> list:
        return painted(self, M, angle)

    def normals(self, V):
        """The way her side looks at points on it, from the formula."""
        x, y, h = V[:, 0], np.abs(V[:, 1]), V[:, 2] + self.draught
        d = max(.004, 2e-4 * self.length)
        lo, hi = self.back(h), self.nose(h)
        x0, x1 = clip(x - d, lo, hi), clip(x + d, lo, hi)
        dx = np.maximum(x1 - x0, 1e-9)
        gx = (self.half(x1, h) - self.half(x0, h)) / dx
        h0, h1 = clip(h - d, 1e-4, self.high), clip(h + d, 1e-4, self.high)
        gh = (self.half(x, h1) - self.half(x, h0)) / np.maximum(h1 - h0, 1e-9)
        N = np.stack([-gx, np.ones_like(gx), -gh], 1)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        N[:, 1] *= np.where(V[:, 1] < 0, -1, 1)
        return N, np.abs(self.half(x, h) - y)


def closed(G, z0, y0=0.0, inner=1.0) -> m3.Manifold:
    """A closed body from the grid of its port side (levels, columns, (x, half breadth, h)), mirrored about ``y0``; ``inner`` = the breadth of
    its other side as a share."""
    r, c = G.shape[:2]
    P, S = G.copy(), G.copy()
    P[..., 1], S[..., 1] = y0 + G[..., 1], y0 - G[..., 1] * inner
    P[..., 2] += z0
    S[..., 2] += z0
    V = np.concatenate([P.reshape(-1, 3), S.reshape(-1, 3)])
    I = np.arange(r * c).reshape(r, c)
    o = r * c

    def quads(a, b, d, e):
        a, b, d, e = (np.asarray(q).ravel() for q in (a, b, d, e))
        return [np.stack([a, b, d], 1), np.stack([a, d, e], 1)]
    T = quads(I[:-1, 1:], I[:-1, :-1], I[1:, :-1], I[1:, 1:])                                  # port
    T += quads(o + I[:-1, :-1], o + I[:-1, 1:], o + I[1:, 1:], o + I[1:, :-1])                 # starboard
    T += quads(I[:-1, 0], o + I[:-1, 0], o + I[1:, 0], I[1:, 0])                               # the stern's end
    T += quads(o + I[:-1, -1], I[:-1, -1], I[1:, -1], o + I[1:, -1])                           # the bow's
    T += quads(o + I[0, :-1], I[0, :-1], I[0, 1:], o + I[0, 1:])                               # the bottom
    T += quads(I[-1, :-1], o + I[-1, :-1], o + I[-1, 1:], I[-1, 1:])                           # the top
    return solid(V, np.concatenate(T))


def solid(V, T) -> m3.Manifold:
    V, T = weld(np.asarray(V, float), np.asarray(T, int), 1e-5)
    M = m3.Manifold(m3.Mesh64(V, T.astype(np.uint64)))
    if M.status() != m3.Error.NoError:
        raise ValueError(f"not a closed body: {M.status()}")
    return M if M.volume() > 0 else m3.Manifold(m3.Mesh64(V, T[:, ::-1].astype(np.uint64)))


def painted(form, M, angle=28.0, extra=None) -> list:
    """The faces of ``M`` by what they are: ``deck`` looks up, ``house`` = an upright wall above the main deck, ``hull`` = the rest; the light on
    the side is the formula's (``form.normals``). ``extra(middles, normals, keys)`` may change the keys."""
    V, T = H.arrays(M)
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-15)
    c = V[T].mean(1)
    main = form.areas()[0].z
    keys = np.full(len(T), "hull", object)
    keys[(np.abs(fn[:, 0]) > .98) & (c[:, 2] > main) & (c[:, 0] > form.stern + .5) & (c[:, 0] < form.bow - .5) & (np.abs(fn[:, 2]) < .02)] = "house"
    keys[(fn[:, 2] > .85) & (c[:, 2] > -.5 * form.draught)] = "deck"
    if extra is not None:
        extra(c, fn, keys)
    out = []
    for k in dict.fromkeys(keys.tolist()):
        p = Part(f"HULL {k}".upper(), k, *auto_smooth(V, T[keys == k], angle))
        if k == "hull" and hasattr(form, "normals"):
            N, off = form.normals(p.V)
            same = (off < .02) & (np.einsum("ij,ij->i", N, p.N) > .75)
            p.N[same] = N[same]
        out.append(p)
    return out
