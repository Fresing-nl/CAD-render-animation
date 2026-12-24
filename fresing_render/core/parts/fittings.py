"""What goes on a pipe (task 0859e): tee, reducer, cap, flange, two flanges with their bolts, gasket, clamp, support.
Frames: a flange's sealing face, a fitting's first weld or the floor is z = 0, z runs along the pipe (a support: up).

**Sizes** (mm), read 24 Dec 2026:
- tees, reducers, caps: EN 10253-4:2025, tables A.12 and A.9, as in ``xhwang070-lang/stainless-flange-fitting-standards-cad``
  (CC BY 4.0, commit 1e38285, ``en_10253_4_2025_fittings_dimensions.csv``); the equal tees and the reducers' lengths are the
  same in ``EdgarJRobles/quetzal`` (LGPL: numbers only), ``Tee_SCH-STD.csv`` and ``Reduct_SCH-STD.csv``.
- blind flange (type 05), loose plate flange (type 02) and its collar's Ø: EN 1092-1:2018, table 13, the same repository. The
  loose flange's bore and the collar's thickness are not in it: ours.
- gasket EN 1514-1 form IBC: four rows seen in a web search (DN 50: 61 / 107, 100: 115 / 162, 200: 220 / 273, 300: 324 / 384);
  they are the pipe's Ø and bolt circle less hole, so every size is worked out like that. 2 mm thick.
- clamp DIN 3567 form A: ten rows of Muepro's product pages, seen in a web search (the pages themselves could not be opened).
- U-bolt DIN 3570: ``oddtopus/dodo``, ``Clamp_DIN-UBolt.csv``. DN 15, 450 and 600 are worked out.
The thicker shoulder of a tee, a reducer's straight ends, a cap's curve and a support's post, foot and saddle follow no table: ours.
"""
from __future__ import annotations

import math

import numpy as np

from . import Arrow, Field, Look, Typed, between, nearest, num, say
from .fasteners import HEX, LENGTHS, WASHER, for_hole, hexes, stud, washer
from .pipes import DN, PN16, DnKind, End, FACE, Row, flange, flange_bolts, weld
from .shapes import EYE, Bend, Copies, Plate, R, T, Turn, _Faces, _grid, along, arc, circle, line, poly, ring, sides_for

TEE = {15: 25, 20: 29, 25: 38, 32: 48, 40: 57, 50: 64, 65: 76, 80: 86, 100: 105, 125: 124, 150: 143, 200: 178, 250: 216, 300: 254,
       350: 279, 400: 305, 450: 343, 500: 381, 600: 432}                 # middle to each end; the branch of an equal tee too
BRANCH = {20: {15: 29}, 25: {15: 38, 20: 38}, 32: {15: 48, 20: 48, 25: 48}, 40: {15: 57, 20: 57, 25: 57, 32: 57},
          50: {20: 44, 25: 51, 32: 57, 40: 60}, 65: {25: 57, 32: 64, 40: 67, 50: 70}, 80: {32: 70, 40: 73, 50: 76, 65: 83},
          100: {40: 86, 50: 89, 65: 95, 80: 98}, 125: {50: 105, 65: 108, 80: 111, 100: 117}, 150: {65: 121, 80: 124, 100: 130, 125: 137},
          200: {80: 152, 100: 156, 125: 162, 150: 168}, 250: {100: 184, 125: 191, 150: 194, 200: 203},
          300: {125: 216, 150: 219, 200: 229, 250: 241}, 350: {150: 238, 200: 248, 250: 257, 300: 270},
          400: {150: 264, 200: 273, 250: 283, 300: 295, 350: 305}, 450: {200: 298, 250: 308, 300: 321, 350: 330, 400: 330},
          500: {200: 324, 250: 333, 300: 346, 350: 356, 400: 356, 450: 368},
          600: {250: 384, 300: 397, 350: 406, 400: 406, 450: 419, 500: 432}}         # middle to the branch's end
REDUCER = {20: 38, 25: 51, 32: 51, 40: 64, 50: 76, 65: 89, 80: 89, 100: 102, 125: 127, 150: 140, 200: 152, 250: 178, 300: 203,
           350: 330, 400: 356, 450: 381, 500: 508, 600: 508}
SMALLER = {20: (15,), 25: (15, 20), 32: (15, 20, 25), 40: (15, 20, 25, 32), 50: (20, 25, 32, 40), 65: (25, 32, 40, 50),
           80: (32, 40, 50, 65), 100: (40, 50, 65, 80), 125: (50, 65, 80, 100), 150: (65, 80, 100, 125), 200: (80, 100, 125, 150),
           250: (100, 125, 150, 200), 300: (125, 150, 200, 250), 350: (150, 200, 250, 300), 400: (200, 250, 300, 350),
           450: (250, 300, 350, 400), 500: (300, 350, 400, 450), 600: (400, 450, 500)}
CAP = {15: 25, 20: 25, 25: 38, 32: 38, 40: 38, 50: 38, 65: 38, 80: 51, 100: 64, 125: 76, 150: 89, 200: 102, 250: 127, 300: 152,
       350: 165, 400: 178, 450: 203, 500: 229, 600: 267}
LOOSE = {15: 14, 20: 16, 25: 16, 32: 18, 40: 18, 50: 20, 65: 20, 80: 20, 100: 22, 125: 22, 150: 24, 200: 26, 250: 29, 300: 32, 350: 35,
         400: 38, 450: 42, 500: 46, 600: 55}                             # thickness
BLIND = {**{k: v[3] for k, v in PN16.items()}, 450: 40, 500: 44, 600: 54}
GASKET = 2.0
# pipe Ø of the clamp: (hole to hole, width, hole to the bar's end, hole, thickness)
BAND = {34: (72, 30, 15, 11.5, 5), 57: (104, 40, 18, 14, 6), 89: (136, 40, 18, 14, 6), 108: (172, 50, 24, 18, 8), 194: (258, 50, 24, 18, 8),
        216: (280, 50, 24, 18, 8), 273: (348, 60, 30, 23, 8), 318: (392, 60, 30, 23, 8), 407: (498, 70, 36, 27, 10), 521: (614, 70, 36, 27, 10)}
# DN: (leg to leg, height of the whole, thread)
UBOLT = {20: (40, 70, 10), 25: (48, 76, 10), 32: (56, 86, 10), 40: (62, 92, 10), 50: (76, 109, 10), 65: (94, 125, 12), 80: (106, 138, 12),
         100: (135, 171, 16), 125: (164, 191, 16), 150: (192, 217, 16), 200: (248, 283, 20), 250: (303, 334, 20), 300: (352, 385, 20),
         350: (402, 435, 24), 400: (452, 487, 24), 500: (554, 589, 24)}


def tube(r0, r1, z0, z1, m=EYE, **k):
    return Turn(poly((r0, z0), (r1, z0), (r1, z1), (r0, z1)), m=m, **k)


def bolt_length(d, grip) -> float:
    """A bolt's length for ``grip`` mm between head and nut with a washer under each: the nut stands two pitches from the
    end, and the next length there is is taken."""
    P, _s, _k, m = between(HEX, d)
    need = grip + 2 * between(WASHER, d)[2] + m + 2 * P
    return next((v for v in LENGTHS if v >= need - 1e-6), 10 * math.ceil(need / 10))


def through_bolt(d, z0, z1) -> list:
    """Head and washer under ``z0``, washer and nut on ``z1``, along z."""
    w, (_P, _s, k, m) = between(WASHER, d)[2], between(HEX, d)
    top = z0 - w
    return [hexes(d, top - k, top), washer(d, z0 - w), washer(d, z1), hexes(d, z1 + w, z1 + w + m),
            stud(d, top - 0.4 * k, top + bolt_length(d, z1 - z0))]


# ---- tee --------------------------------------------------------------------------------------------------------------

def branched(ri, ro, rb_i, rb_o, half, reach) -> list:
    """A pipe (along z, its middle at the origin, ``half`` to each side) with a branch towards +x that ends at ``reach``, both
    bores open into each other. The shapes have no hole in a round wall, so near the branch the pipe is laid in slices (for a STEP file; ``Branched`` has the exact mesh), each
    open as far as the branch is wide there, and the branch in strips, each as long as the pipe's side is far away: every
    step between them lies inside the other's wall. Neighbours differ by a hundredth of a mm: OpenCascade cannot tidy up faces
    that lie on one round face and end in steps ("Courbes non jointives", and the STEP file is lost)."""
    mid, wall = (rb_i + rb_o) / 2, min(rb_o - rb_i, ro - ri)
    n = min(28, max(5, math.ceil(1.7 * mid / wall)))
    out = []
    zs = [mid * math.sin(math.pi / 2 * k / n) for k in range(n)] + [mid]
    rm = (ri + ro) / 2
    wide = rb_i ** 2 + 0.2 * (rb_o ** 2 - rb_i ** 2)                     # (no slice's corner stands in the branch's bore)
    for k, (a, b) in enumerate(zip(zs, zs[1:])):
        d = 0.01 * (k % 3 + 1)
        open_ = math.degrees(math.asin(min(1.0, math.sqrt(max(0.0, wide - a * a)) / rm)))
        for lo, hi in ((a, b), (-b, -a)):
            out.append(Turn(poly((ri - d, lo), (ro + d, lo), (ro + d, hi), (ri - d, hi)), open_, 360 - open_))
    out += [tube(ri, ro, mid, half), tube(ri, ro, -half, -mid)]
    to_x, step = along((0, 0, 0), (1, 0, 0), (0, 0, 1)), 90 / n         # (its own x = the pipe's z)
    low = lambda y: math.sqrt(max(0.0, (0.75 * ri + 0.25 * ro) ** 2 - y * y))
    for k in range(n):
        x0 = low(mid * math.sin(math.radians(step * (k + 0.2))))
        for i, a in enumerate((k * step, 180 - (k + 1) * step, 180 + k * step, 360 - (k + 1) * step)):
            d = 0.01 * (1 + (k + 2 * (i % 2)) % 4)                       # (the strips that meet at 0° and 90° differ too)
            out.append(Turn(poly((rb_i - d, x0), (rb_o + d, x0), (rb_o + d, reach), (rb_i - d, reach)), a, a + step, m=to_x))
    return out


class Branched(Copies):
    """``branched``'s shape. The mesh is exact – the two pipes really meet in their curve, inside and outside; the slices are
    for the STEP file only."""

    def __init__(self, ri, ro, rb_i, rb_o, half, reach, m=EYE):
        self.run, self.arm, self.half, self.reach = (ri, ro), (rb_i, rb_o), half, reach
        super().__init__(branched(ri, ro, rb_i, rb_o, half, reach), [m])

    def geo(self):
        b, (ri, ro), (qi, qo), half = _Faces(), self.run, self.arm, self.half
        sin_ = lambda q, r: min(1.0, q / r)
        side = min(max(math.asin(sin_(qi, ri)), math.asin(sin_(qo, ro))) + math.radians(25), math.radians(150))
        step = 2 * math.pi / max(48, sides_for(ro))
        top, up, deep = 2 * math.ceil(side / step), 16, max(4, math.ceil(math.radians(35) / step))
        # round the branch: w = the angle there, (a, z) = the point on the edge of the pipe's piece it belongs to
        lin = lambda p, q, n: np.linspace(p, q, n, endpoint=False)
        q = math.pi / 4
        w = np.concatenate((lin(-q, q, up), lin(q, 3 * q, top), lin(3 * q, 5 * q, up), lin(5 * q, 7 * q, top)))
        a = np.concatenate((np.full(up, side), lin(side, -side, top), np.full(up, -side), lin(-side, side, top)))
        z = np.concatenate((lin(-half, half, up), np.full(top, half), lin(half, -half, up), np.full(top, -half)))
        w, a, z = (np.append(v, v[0]) for v in (w, a, z))
        w[-1] += 2 * math.pi
        n, cols = len(w), max(4, math.ceil((2 * math.pi - 2 * side) / step))

        add = lambda v, nor, rows, axis=None: b.add(v, nor, _grid(rows, len(v) // rows), axis)
        for r, q, out in ((ro, qo, 1.0), (ri, qi, -1.0)):
            on = lambda ang, h, r=r: np.stack((r * np.cos(ang), r * np.sin(ang), h), -1).reshape(-1, 3)
            flat_ = lambda v: out * v * (1, 1, 0) / r
            hole = np.arcsin(np.clip(q * np.cos(w) / r, -1, 1)), q * np.sin(w)
            f = np.linspace(0, 1, deep + 1)[:, None]
            v = on(hole[0] * (1 - f) + a * f, hole[1] * (1 - f) + z * f)
            add(v, flat_(v), deep + 1, (np.zeros(3), np.array((0.0, 0, 1)), r))
            v = on(*np.meshgrid(np.linspace(side, 2 * math.pi - side, cols + 1), np.linspace(-half, half, up + 1)))
            add(v, flat_(v), up + 1, (np.zeros(3), np.array((0.0, 0, 1)), r))
            y, h = q * np.cos(w), q * np.sin(w)
            x = r * np.cos(hole[0])
            v = np.concatenate((np.stack((x, y, h), 1), np.stack((np.full(n, self.reach), y, h), 1)))
            add(v, out * v * (0, 1, 1) / q, 2, (np.zeros(3), np.array((1.0, 0, 0)), q))
        y, h = np.cos(w), np.sin(w)
        add(np.concatenate([np.stack((np.full(n, self.reach), q * y, q * h), 1) for q in (qi, qo)]), np.tile((1.0, 0, 0), (2 * n, 1)), 2)
        ang = np.concatenate((np.linspace(-side, side, top + 1), np.linspace(side, 2 * math.pi - side, cols + 1)[1:]))
        for s in (1.0, -1.0):
            add(np.concatenate([np.stack((r * np.cos(ang), r * np.sin(ang), np.full(len(ang), s * half)), 1) for r in (ri, ro)]),
                np.tile((0, 0, s), (2 * len(ang), 1)), 2)
        return b.geo().copies(self.mats)


class Tee(DnKind):
    """The first end is z = 0, the pipe runs up +z, the branch goes towards +x."""
    id, label = "pipe_tee", "Tee"
    words = ("T-piece", "branch", "reducing tee", "butt weld", "T-stuk", "aftakking", "T-Stück", "Abzweig", "EN 10253")
    start = {"dn": 200, "dn2": 100}
    fields = (DN, Field("dn2", "Branch DN", 15, 600, "", whole=True, tip="As big as the pipe: an equal tee"))
    tries = ("DN 200 x 100", "DN 150 x 150", "8 in x 4 in", "DN 110")

    def table(self, key, s):
        if key == "dn2":
            dn = s["dn"] if s["dn"] in TEE else nearest(s["dn"], TEE)
            return (*BRANCH.get(dn, ()), dn)
        return super().table(key, s)

    def fix(self, s):
        if s["dn2"] <= s["dn"]:
            return Typed(s)
        return Typed({**s, "dn2": s["dn"]}, "Its branch is never bigger than the pipe")

    def sizes(self, s):
        """(middle to each end, middle to the branch's end)"""
        dn, d2 = s["dn"], s["dn2"]
        c = between({k: (v,) for k, v in TEE.items()}, dn)[0]
        if d2 == dn:
            return c, c
        m = BRANCH.get(dn, {}).get(d2)
        big, small = Row(dn), Row(d2)
        return c, m or max(c - 0.25 * (big.od - small.od), big.ro + big.wall + 0.15 * small.od)

    def rim(self, s):
        return lambda dn: Row(dn).od

    def arrows(self, s):
        p, (c, m) = Row(s["dn"]), self.sizes(s)
        return [Arrow("dn", (-p.ro, 0, c), (-1, 0, 0), p.od, 2.0, "Size"), Arrow("dn2", (m, Row(s["dn2"]).ro, c), (0, 1, 0), Row(s["dn2"]).od, 2.0, "Branch")]

    def pull(self, s, key, value):
        if key == "dn2" and math.isfinite(value):
            value = min(self.table("dn2", s), key=lambda k: abs(PN16[k][0] - value))
        return super().pull(s, key, value)

    def ends(self, s):
        c, m = self.sizes(s)
        return [End("first", (0, 0, 0), (0, 0, -1), s["dn"], False), End("last", (0, 0, 2 * c), (0, 0, 1), s["dn"], False),
                End("branch", (m, 0, c), (1, 0, 0), s["dn2"], False)]

    def parts(self, s):
        p, q, (c, m) = Row(s["dn"]), Row(s["dn2"]), self.sizes(s)
        up = T(0, 0, c)                                                  # thick where the two meet, thin at the welds
        fat, fat2 = 1.0 * p.wall, 0.8 * q.wall + 0.2 * p.wall
        half = min(c - 0.5 * p.wall, (q.ro + fat2) * 0.6 + 0.4 * c)
        half = max(half, min(c - 0.05 * p.wall, (q.ri + q.ro + fat2) / 2 + 0.5))
        reach = 0.45 * m + 0.55 * (p.ro + fat)
        ends = Turn(poly((p.ri, half), (p.ro + fat, half), (p.ro, c), (p.ri, c)))
        neck = Turn(poly((q.ri, reach), (q.ro + fat2, reach), (q.ro, m), (q.ri, m)), m=along((0, 0, 0), (1, 0, 0), (0, 0, 1)))
        return {"": {"Tee": ("pipe", [Copies([Branched(p.ri, p.ro + fat, q.ri, q.ro + fat2, half, reach), ends,
                                              Copies([ends], [R("x", 180)]), neck], [up])])}}


# ---- reducer ----------------------------------------------------------------------------------------------------------

class Slant(Copies):
    """A round wall between two circles that lie side by side: ``a`` and ``b`` = (x of its middle, z, inside radius, outside
    radius). The mesh is exact and smooth; the STEP writer knows no such face, so there it is ``n`` thin cones, each a step
    further to the side (flat strips were tried: OpenCascade loses them where they meet the round ends)."""

    def __init__(self, a, b, n=32, m=EYE):
        self.a, self.b = np.asarray(a, float), np.asarray(b, float)
        at = lambda k: self.a + (self.b - self.a) * k / n
        ring_ = lambda p, q: Turn(poly((p[2], p[1]), (p[3], p[1]), (q[3], q[1]), (q[2], q[1])), m=T((p[0] + q[0]) / 2, 0, 0))
        super().__init__([ring_(at(k), at(k + 1)) for k in range(n)], [m])

    def geo(self):
        b, n = _Faces(), sides_for(max(self.a[3], self.b[3]))
        w = np.linspace(0, 2 * math.pi, n + 1)
        c, s, up = np.cos(w), np.sin(w), self.b[1] - self.a[1]
        ring_ = lambda e, r: np.stack((e[0] + r * c, r * s, np.full(n + 1, e[1])), 1)
        for i, sign in ((3, 1.0), (2, -1.0)):
            nor = np.stack((up * c, up * s, -((self.b[i] - self.a[i]) + (self.b[0] - self.a[0]) * c)), 1)
            nor *= sign / np.linalg.norm(nor, axis=1)[:, None]
            b.add(np.concatenate((ring_(self.a, self.a[i]), ring_(self.b, self.b[i]))), np.concatenate((nor, nor)), _grid(2, n + 1))
        for e, sign in ((self.a, -1.0), (self.b, 1.0)):
            b.add(np.concatenate((ring_(e, e[2]), ring_(e, e[3]))), np.tile((0, 0, sign), (2 * n + 2, 1)), _grid(2, n + 1))
        return b.geo().copies(self.mats)


class Reducer(DnKind):
    """The big end is z = 0, the small one up +z; flat on one side: that side is −x."""
    id, label = "pipe_reducer", "Reducer"
    words = ("concentric", "eccentric", "verloopstuk", "verloop", "reductie", "Reduzierstück", "Reduzierung", "exzentrisch", "EN 10253")
    start = {"dn": 200, "dn2": 100, "form": "even"}
    fields = (Field("dn", "Size DN", 20, 600, "", whole=True, table=tuple(REDUCER)),
              Field("dn2", "Small end DN", 15, 500, "", whole=True),
              Field("form", "Form", unit="", choices=(("even", "Even all round"), ("flat", "Flat on one side"))))
    tries = ("DN 200 x 100", "DN 100 x 50 flat", "DN 150 x 125 eccentric")

    def table(self, key, s):
        if key == "dn2":
            return SMALLER[s["dn"] if s["dn"] in SMALLER else nearest(s["dn"], SMALLER)]
        return super().table(key, s)

    def fix(self, s):
        if s["dn2"] <= 0.93 * s["dn"]:
            return Typed(s)
        n = max(k for k in (15, *REDUCER) if k <= 0.93 * s["dn"])
        return Typed({**s, "dn2": n}, f"Its small end is smaller than the big one: DN {n}")

    def read(self, text, s):
        low, o = str(text).lower(), dict(s)
        if any(w in low for w in ("flat", "ecc", "exz")):
            o["form"] = "flat"
        elif any(w in low for w in ("even", "conc", "konz")):
            o["form"] = "even"
        t = super().read(text, o)
        return t._replace(note="") if t.note == self.hint() and o != s else t

    def text(self, s):
        return super().text(s) + (" flat" if s["form"] == "flat" else " even")

    def rim(self, s):
        return lambda dn: Row(dn).od

    def long(self, s):
        return between({k: (v,) for k, v in REDUCER.items()}, s["dn"])[0]

    def arrows(self, s):
        p, q = Row(s["dn"]), Row(s["dn2"])
        return [Arrow("dn", (0, p.ro, 0), (0, 1, 0), p.od, 2.0, "Size"),
                Arrow("dn2", (self._aside(s), q.ro, self.long(s)), (0, 1, 0), q.od, 2.0, "Small end")]

    def pull(self, s, key, value):
        if key == "dn2" and math.isfinite(value):
            value = min(self.table("dn2", s), key=lambda k: abs(PN16[k][0] - value))
        return super().pull(s, key, value)

    def _aside(self, s):
        return Row(s["dn2"]).ro - Row(s["dn"]).ro if s["form"] == "flat" else 0.0

    def ends(self, s):
        return [End("first", (0, 0, 0), (0, 0, -1), s["dn"], False), End("last", (self._aside(s), 0, self.long(s)), (0, 0, 1), s["dn2"], False)]

    def parts(self, s):
        p, q, h, x = Row(s["dn"]), Row(s["dn2"]), self.long(s), self._aside(s)
        e = 0.14 * h
        if s["form"] == "even":
            f = 0.5 * (h - 2 * e)
            out = [Turn(poly((p.ri, 0), (p.ro, 0), (p.ro, e, f), (q.ro, h - e, f), (q.ro, h), (q.ri, h), (q.ri, h - e, f), (p.ri, e, f)))]
        else:
            out = [tube(p.ri, p.ro, 0, e), Slant((0.0, e, p.ri, p.ro), (x, h - e, q.ri, q.ro)), tube(q.ri, q.ro, h - e, h, T(x, 0, 0))]
        return {"": {"Reducer": ("pipe", out)}}


# ---- cap --------------------------------------------------------------------------------------------------------------

class Cap(DnKind):
    """Its open end (the weld) is z = 0, it closes up +z."""
    id, label = "pipe_cap", "Pipe cap"
    words = ("end cap", "dished end", "kap", "eindkap", "bodem", "Kappe", "Klöpperboden", "Deckel", "EN 10253")
    start = {"dn": 200}
    fields = (DN,)
    tries = ("DN 200", '4"', "DN 210")

    def rim(self, s):
        return lambda dn: Row(dn).od

    def arrows(self, s):
        p = Row(s["dn"])
        return [Arrow("dn", (0, p.ro, 0), (0, 1, 0), p.od, 2.0, "Size")]

    def ends(self, s):
        return [End("first", (0, 0, 0), (0, 0, -1), s["dn"], False)]

    def parts(self, s):
        p, h = Row(s["dn"]), between({k: (v,) for k, v in CAP.items()}, s["dn"])[0]
        w, dish = p.wall, min(0.5 * p.ro, 0.7 * h)                       # half an ellipse on a straight rim
        z, n = h - dish, 24
        a = np.linspace(0, math.pi / 2, n)
        out = [(p.ro * math.cos(t), z + dish * math.sin(t)) for t in a[:-1]] + [(0.0, h)]
        inn = [(p.ri * math.cos(t), z + (dish - w) * math.sin(t)) for t in a[:-1]] + [(0.0, h - w)]
        from .shapes import curve
        return {"": {"Cap": ("pipe", [Turn([line((p.ri, 0), (p.ro, 0)), line((p.ro, 0), (p.ro, z)), curve(out), line((0, h), (0, h - w)),
                                            curve(inn[::-1]), line((p.ri, z), (p.ri, 0))])])}}


# ---- flanges ----------------------------------------------------------------------------------------------------------

FORMS = (("neck", "Welding neck"), ("loose", "Loose, on a collar"), ("blind", "Blind"))
FORM_WORDS = {"neck": ("neck", "type 11", "vorschweiß", "voorlas"), "loose": ("loose", "lapped", "type 02", "los"),
              "blind": ("blind", "type 05", "blank"), "there": ("there",)}


def _collar(p: Row) -> float:
    """The thickness of a loose flange's collar."""
    return round(1.6 * p.wall, 1)


def thick(dn, form) -> float:
    """What a bolt goes through of a flange (mm)."""
    p = Row(dn)
    if form == "loose":
        return _collar(p) + between({k: (v,) for k, v in LOOSE.items()}, dn)[0]
    return between({k: (v,) for k, v in BLIND.items()}, dn)[0] if form == "blind" else p.thick


def high(dn, form) -> float:
    p = Row(dn)
    return p.height if form == "neck" else thick(dn, form) + (0.35 * p.height if form == "loose" else 0.0)


def flange_parts(dn, form, m=EYE) -> dict:
    """{"Flange": pieces, "Collar": pieces}: the sealing face on z = 0, its pipe up +z."""
    p, t = Row(dn), thick(dn, form)
    holes = [(p.circle / 2 * math.cos(a), p.circle / 2 * math.sin(a), p.hole / 2) for a in (2 * math.pi * (k + 0.5) / p.holes for k in range(p.holes))]
    if form == "neck":
        return {"Flange": [Copies(flange(p), [m])]}
    if form == "blind":
        return {"Flange": [Copies([Plate(circle(p.flange / 2), FACE, t, holes=holes), Turn(poly((0, 0), (p.face / 2, 0), (p.face / 2, FACE + 0.1),
                                                                                                (0, FACE + 0.1)))], [m])]}
    c, h = _collar(p), high(dn, form)
    bore = min(p.ro + 0.012 * p.od + 1.5, p.face / 2 - 1)
    return {"Flange": [Plate(circle(p.flange / 2), c, t, inner=[circle(bore)], holes=holes, m=m)],
            "Collar": [Turn(poly((p.ri, 0), (p.face / 2, 0), (p.face / 2, c), (p.ro, c), (p.ro, h), (p.ri, h)), m=m)]}


def gasket(dn, z=0.0, h=GASKET):
    p = Row(dn)
    return tube(math.ceil(p.od) / 2, (p.circle - p.hole) / 2, z, z + h)


def _form(text, field, s, count=1) -> dict:
    """{field: form} for the forms named in a text, in their order."""
    low = str(text).lower()
    at = sorted((low.find(w), k) for k, ws in FORM_WORDS.items() for w in ws if w in low)
    seen = list(dict.fromkeys(k for _i, k in at))
    return dict(zip(field, seen * count if len(seen) == 1 else seen))


class Flange(DnKind):
    """The sealing face is z = 0, the pipe goes on up +z."""
    id, label = "flange", "Flange"
    words = ("weld neck", "loose flange", "blind flange", "blank", "flens", "blindflens", "losse flens", "voorlasflens", "Flansch",
             "Blindflansch", "Losflansch", "Vorschweißflansch", "PN 16", "EN 1092")
    start = {"dn": 200, "form": "neck"}
    fields = (DN, Field("form", "Form", unit="", choices=FORMS))
    tries = ("DN 200", "DN 100 blind", "DN 150 loose", "219.1")

    def read(self, text, s):
        o = {**s, **{k: v for k, v in _form(text, ("form",), s).items() if v != "there"}}
        t = super().read(text, o)
        return t._replace(note="") if t.note == self.hint() and o != s else t

    def text(self, s):
        return f"DN {s['dn']} {s['form']}"

    def arrows(self, s):
        p = Row(s["dn"])
        return [Arrow("dn", (0, p.flange / 2, 0), (0, 1, 0), p.flange, 2.0, "Size")]

    def ends(self, s):
        out = [End("face", (0, 0, 0), (0, 0, -1), s["dn"], True)]
        return out if s["form"] == "blind" else [*out, End("weld", (0, 0, high(s["dn"], s["form"])), (0, 0, 1), s["dn"], False)]

    def parts(self, s):
        look = {"Flange": "pipe", "Collar": "pipe"}
        return {"": {k: (look[k], v) for k, v in flange_parts(s["dn"], s["form"]).items()}}


class FlangeJoint(DnKind):
    """Two flanges face to face: the first one's sealing face is z = 0 (its pipe goes down −z), then the gasket and the second
    one up +z. "Is there already": gasket, bolts and the second flange for a welding-neck flange that stands there."""
    id, label = "flange_joint", "Flanged joint"
    words = ("flange pair", "gasket", "bolts", "flensverbinding", "pakking", "Flanschverbindung", "Dichtung", "PN 16")
    start = {"dn": 200, "first": "neck", "second": "neck"}
    fields = (DN, Field("first", "First flange", unit="", choices=(*FORMS, ("there", "Is there already"))),
              Field("second", "Second flange", unit="", choices=FORMS))
    tries = ("DN 200", "DN 100 neck blind", "DN 150 loose", "DN 80 there blind")

    def read(self, text, s):
        o = {**s, **_form(text, ("first", "second"), s, 2)}
        if o["second"] == "there":
            o["second"] = s["second"]
        t = super().read(text, o)
        return t._replace(note="") if t.note == self.hint() and o != s else t

    def text(self, s):
        return f"DN {s['dn']} {s['first']} {s['second']}"

    def grip(self, s):
        """(from, to) along z: what the bolts hold together."""
        return -thick(s["dn"], "neck" if s["first"] == "there" else s["first"]), GASKET + thick(s["dn"], s["second"])

    def bolts(self, s):
        """(how many, thread, length)"""
        p, (a, b) = Row(s["dn"]), self.grip(s)
        d = for_hole(p.hole)
        return p.holes, d, bolt_length(d, b - a)

    def notes(self, s):
        n, d, ln = self.bolts(s)
        return say(super().notes(s), f"{n} bolts M{d} x {num(ln)}, clamping {num(round(sum(map(abs, self.grip(s))), 1))} mm")

    def arrows(self, s):
        p = Row(s["dn"])
        return [Arrow("dn", (0, p.flange / 2, 0), (0, 1, 0), p.flange, 2.0, "Size")]

    def ends(self, s):
        out = [End("first", (0, 0, 0), (0, 0, -1), s["dn"], True)] if s["first"] == "there" else [
            End("first", (0, 0, -high(s["dn"], s["first"])), (0, 0, -1), s["dn"], False)] if s["first"] != "blind" else []
        return out if s["second"] == "blind" else [*out, End("last", (0, 0, GASKET + high(s["dn"], s["second"])), (0, 0, 1), s["dn"], False)]

    def parts(self, s):
        dn, p, out = s["dn"], Row(s["dn"]), {}
        for i, form, m in ((1, s["first"], R("x", 180)), (2, s["second"], T(0, 0, GASKET))):
            for k, v in flange_parts(dn, form, m).items() if form != "there" else ():
                out[f"{k} {i}"] = ("pipe", v)
        out["Gasket"] = ("rubber", [gasket(dn)])
        out["Bolts"] = ("bolts", [Copies(through_bolt(for_hole(p.hole), *self.grip(s)), ring(p.holes, p.circle / 2, 0, 180.0 / p.holes))])
        return {"": out}


class Gasket(DnKind):
    """Flat ring, z = 0 … its thickness."""
    id, label = "gasket", "Flat gasket"
    words = ("seal", "ring", "pakking", "dichting", "Dichtung", "Flachdichtung", "EN 1514", "IBC")
    start = {"dn": 200, "h": 2}
    fields = (DN, Field("h", "Thickness", 0.5, 10, step=0.5, table=(1, 1.5, 2, 3)))
    tries = ("DN 200", "DN 100 x 3")

    def rim(self, s):
        return lambda dn: Row(dn).circle - Row(dn).hole

    def arrows(self, s):
        d = Row(s["dn"]).circle - Row(s["dn"]).hole
        return [Arrow("dn", (0, d / 2, 0), (0, 1, 0), d, 2.0, "Size")]

    def parts(self, s):
        return {"": {"Gasket": ("rubber", [gasket(s["dn"], 0, s["h"])])}}


# ---- clamps and supports ----------------------------------------------------------------------------------------------

def band(dn, m=EYE) -> tuple:
    """(the two halves of a DIN 3567 clamp round a pipe along z, its bolts): the bolts lie along x at both sides (±y)."""
    p = Row(dn)
    span, wide, edge, hole, t = between(BAND, p.od)
    d, g, r = for_hole(hole), t / 2, p.ro
    y = max(span / 2, r + t + 0.6 * between(WASHER, d)[1])
    a = math.degrees(math.asin((g + 0.5 * t) / (r + 0.5 * t)))
    ear = lambda s: Plate(poly((r + 0.2 * t, -wide / 2), (y + edge, -wide / 2, 0.15 * wide), (y + edge, wide / 2, 0.15 * wide), (r + 0.2 * t, wide / 2)),
                          g, g + t, holes=[(y, 0, hole / 2)], m=along((0, 0, 0), (1, 0, 0), (0, s, 0)))
    half = [Turn(poly((r, -wide / 2), (r + t, -wide / 2), (r + t, wide / 2), (r, wide / 2)), a - 90, 90 - a), ear(1), ear(-1)]
    bolts = Copies(through_bolt(d, -g - t, g + t), [along((0, y * s, 0), (1, 0, 0), (0, 0, 1)) for s in (1, -1)])
    return [Copies(half, [np.asarray(m) @ f for f in (EYE, R("z", 180))])], [Copies([bolts], [m])], d


class Clamp(DnKind):
    """Round a pipe: its axis is z through the origin. Two halves: the bolts at ±y. A U-bolt: the bow towards +x, its legs −x."""
    id, label = "pipe_clamp", "Pipe clamp"
    words = ("bracket", "U-bolt", "beugel", "pijpbeugel", "leidingbeugel", "klem", "Rohrschelle", "Bügel", "Rundstahlbügel", "DIN 3567", "DIN 3570")
    start = {"dn": 100, "form": "band"}
    fields = (DN, Field("form", "Form", unit="", choices=(("band", "Two halves"), ("u", "U-bolt"))))
    places = ("round", "face")
    tries = ("DN 100", "DN 200 U-bolt", "DN 65 halves", "219.1")

    def read(self, text, s):
        low, o = str(text).lower(), dict(s)
        o["form"] = "u" if "u-bolt" in low or "u bolt" in low or "3570" in low else "band" if "hal" in low or "3567" in low else s["form"]
        t = super().read(text, o)
        return t._replace(note="") if t.note == self.hint() and o != s else t

    def text(self, s):
        return f"DN {s['dn']} " + ("U-bolt" if s["form"] == "u" else "halves")

    def rim(self, s):
        return lambda dn: Row(dn).od

    def arrows(self, s):
        p = Row(s["dn"])
        return [Arrow("dn", (p.ro, 0, 0), (1, 0, 0), p.od, 2.0, "Size")]

    def parts(self, s):
        if s["form"] == "band":
            steel, bolts, _d = band(s["dn"])
            return {"": {"Clamp": ("galvanised", steel), "Bolts": ("bolts", bolts)}}
        p = Row(s["dn"])
        c, h, d = between(UBOLT, s["dn"])
        d = nearest(d, HEX)
        c = max(c, p.od + d + 1)
        r, flat = d / 2, -p.ro                                           # the plate the pipe lies on: its top
        t = nearest(0.6 * d, (6, 8, 10, 12, 15))
        w, nut = between(WASHER, d)[2], between(HEX, d)[3]
        low = min(c / 2 + r - h, flat - t - w - nut - 2 * between(HEX, d)[0])
        bow = [Bend(r, c / 2, 180, m=along((0, -c / 2, 0), (1, 0, 0), (0, 1, 0)))]
        legs = [Turn(poly((0, low), (r, low), (r, 0), (0, 0)), m=along((0, y, 0), (1, 0, 0), (0, 0, 1))) for y in (-c / 2, c / 2)]
        half = 1.25 * d
        plate = Plate(poly((-c / 2 - 2 * d, -half), (c / 2 + 2 * d, -half), (c / 2 + 2 * d, half), (-c / 2 - 2 * d, half)), flat - t, flat,
                      holes=[(y, 0, 0.56 * d) for y in (-c / 2, c / 2)], m=along((0, 0, 0), (1, 0, 0), (0, 1, 0)))
        under = [washer(d, 0), hexes(d, w, w + nut)]
        return {"": {"Clamp": ("galvanised", [*bow, *legs, plate]),
                     "Bolts": ("bolts", [Copies(under, [along((flat - t, y, 0), (-1, 0, 0), (0, 0, 1)) for y in (-c / 2, c / 2)])])}}


class Support(DnKind):
    """Its foot stands on z = 0, the pipe lies along x at ``height`` above it, held by a clamp."""
    id, label = "pipe_support", "Pipe support"
    words = ("pipe shoe", "stand", "post", "saddle", "ondersteuning", "leidingsteun", "pijpschoen", "Rohrhalterung", "Rohrlager", "Rohrstütze")
    start = {"dn": 200, "height": 800}
    fields = (DN, Field("height", "Pipe height", 20, 6000, step=10, tip="From the floor to the middle of the pipe"))
    places = ("face",)
    tries = ("DN 200 x 800", "DN 100 x 1.2 m", "DN 65 x 150")

    def base(self, s) -> tuple:
        """(half width of the saddle, thickness of its plates, under side of the clamp, length along the pipe)"""
        p = Row(s["dn"])
        _span, wide, _edge, _hole, t = between(BAND, p.od)
        return 0.72 * (p.ro + t), max(5.0, min(15.0, 1.2 * t)), s["height"] - p.ro - t, max(1.8 * wide, 0.5 * p.od)

    def fix(self, s):
        p = Row(s["dn"])
        t = between(BAND, p.od)[4]
        # (its bolts' ends hang below the clamp's middle; the foot's plate and a web of 15 mm)
        least = math.ceil(p.ro + t + 12 * 1.25 + 15)
        if s["height"] >= least:
            return Typed(s)
        return Typed({**s, "height": least}, f"Pipe height: held at {least} mm, the least with its clamp")

    def rim(self, s):
        return lambda dn: Row(dn).od

    def arrows(self, s):
        p = Row(s["dn"])
        return [Arrow("height", (0, 0, s["height"] + p.ro), (0, 0, 1), s["height"], label="Pipe height"),
                Arrow("dn", (0, p.ro, s["height"]), (0, 1, 0), p.od, 2.0, "Size")]

    def parts(self, s):
        p, (half, t, top, ln) = Row(s["dn"]), self.base(s)
        band_t = between(BAND, p.od)[4]
        r = p.ro + 0.5 * band_t                                          # the webs reach half-way into the clamp
        a = math.degrees(math.asin(half / r))
        steel, bolts, _d = band(s["dn"], along((0, 0, s["height"]), (1, 0, 0), (0, 0, 1)))
        post = top - t > max(1.1 * p.od, 160)
        foot = 1.25 * half if not post else max(1.3 * half, 90)
        low = t if not post else top - max(0.35 * p.od, 40)              # what the saddle's webs stand on
        side = max(foot, 0.62 * ln)
        dowel = nearest(0.06 * side * 2, (8, 10, 12, 16, 20, 24))
        ex, ey = (side + 2.2 * dowel, foot + 2.2 * dowel)
        hx, hy = ex - 1.6 * dowel, ey - 1.6 * dowel
        box = lambda x, y, z0, z1, rad=0.0, holes=(): Plate(poly((-x, -y, rad), (x, -y, rad), (x, y, rad), (-x, y, rad)), z0, z1, holes=holes)
        out = [box(ex, ey, 0, t, dowel, [(x, y, 0.6 * dowel) for x in (-hx, hx) for y in (-hy, hy)])]
        # the saddle across the pipe (its top cut out round it) and a web along it, under the pipe only
        zc = s["height"]
        sunk = low - 0.4 * t                                             # (into the plate it stands on)
        across = [line((-half, sunk), (half, sunk)), line((half, sunk), (half, zc - r * math.cos(math.radians(a)))),
                  arc((0, zc), r, a - 90, -a - 90), line((-half, zc - r * math.cos(math.radians(a))), (-half, sunk))]
        stand = along((0, 0, 0), (1, 0, 0), (0, 1, 0))                   # (x of the outline = y, y = z)
        wide = between(BAND, p.od)[1]
        out += [Plate(across, x - t / 2, x + t / 2, m=stand) for x in (-0.3 * wide, 0.3 * wide)]
        if post:
            pr = max(0.3 * p.od, 24.0)
            pr = min(pr, 0.85 * half) if half > 28 else pr
            hh = max(half, pr + 0.5 * t)
            out += [box(max(0.5 * wide, pr) + t, hh + 0.5 * t, low - t, low, 0.5 * t), tube(pr - max(3.0, 0.07 * pr), pr, 0.9 * t, low - 0.9 * t)]
            rib = [Plate(poly((pr - 2, 0.9 * t), (min(ey, ex) - 0.8 * dowel, 0.9 * t), (min(ey, ex) - 0.8 * dowel, 1.9 * t), (pr - 2, 0.9 * t + 1.6 * pr)), -0.35 * t, 0.35 * t,
                         m=R("z", q) @ along((0, 0, 0), (0, -1, 0), (1, 0, 0))) for q in (0, 90, 180, 270)]
            out += rib if low - t > 2 * t + 1.7 * pr and min(ey, ex) - 0.8 * dowel > pr + 5 else []
        return {"": {"Support": ("galvanised", out), "Clamp": ("galvanised", steel), "Bolts": ("bolts", bolts)}}


KINDS = (Tee(), Reducer(), Cap(), Flange(), FlangeJoint(), Gasket(), Clamp(), Support())
