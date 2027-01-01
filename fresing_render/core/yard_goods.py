"""What lies and stands on a yard, a quay or a building site (task 0860h, round 2). No Blender.

``GOODS`` – about a hundred things in families: steel, cable and pipe, containers, building material, loads on pallets, plant and tools, waste, what a
yard is equipped with, what a quay has, a farm's. ``draw(id, seed)`` -> [``kit.Part``]: metres, the middle at x = y = 0, the floor at z = 0, its long side
along x. ``seed`` makes another one of the same: half empty, a reel with less on it, a lid open, a stack that is not straight.
``size(id)`` = (long, wide, high) – the room a plan keeps for it, without drawing it (``tests/test_yard_goods.py`` holds the table to the shapes).

One level of detail: every copy shares one mesh, so a picture holds it once. Materials are the keys of ``blender/yard_goods.py``; ``paint`` takes the
object's own colour (``COLOURS``), so the same mesh stands there in several.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable

import numpy as np

from .vehicles import goods as VG
from .vehicles.chassis._kit import Bench
from .vehicles.kit import SIDE, TOP, bar, part, plate, rbox, revolve, tris, tube


class _Level:
    """``goods.py`` asks its bench how finely to draw."""
    near, close = True, False

    @staticmethod
    def pick(_close, near, _light):
        return near


@dataclass(frozen=True)
class Good:
    id: str
    label: str
    family: str
    size: tuple
    draw: Callable = None
    stack: int = 1                          # as many may stand on each other
    seeds: int = 1                          # how many differ


class K:
    """The bench: boxes on their floor, bars, sheets – and its own dice."""

    def __init__(self, seed: int):
        self.out, self.r, self.seed = [], random.Random(seed * 7919 + 13), seed

    def add(self, *ps):
        self.out += ps

    def b(self, mat, L, W, H, x=0.0, y=0.0, z=0.0, r=0.0, turn=0.0, seg=1):
        p = rbox("G", mat, (L, W, H), (0, 0, H / 2), r, seg if r else 0)
        self.out.append(p.moved(_rz(turn), (x, y, z)) if turn else p.moved(t=(x, y, z)))

    def cyl(self, mat, r, h, x=0.0, y=0.0, z=0.0, axis="z", n=20, hole=0.0, chamfer=0.0):
        c = min(chamfer, h / 3)
        prof = [(hole, 0), (r - c, 0), (r, c), (r, h - c), (r - c, h), (hole, h)] if c else [(hole, 0), (r, 0), (r, h), (hole, h)]
        p = revolve("G", mat, prof, n, axis, 35, closed=hole > 0)
        q = p.V
        k = "xyz".index(axis)
        lo = q[:, k].min()
        t = [x, y, z]
        t[k] -= lo
        self.out.append(p.moved(t=t))

    def t(self, mat, pts, r=0.02, n=8, **kw):
        self.out.append(tube("G", mat, pts, r, n, **kw))

    def beam(self, mat, a, b, w, h):
        """A square bar from a to b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        up = (0, 0, 1) if abs((b - a)[2]) < 0.9 * np.linalg.norm(b - a) else (1, 0, 0)
        self.out.append(bar("G", mat, [a, b], [(-h / 2, -w / 2), (h / 2, -w / 2), (h / 2, w / 2), (-h / 2, w / 2)], [up, up]))

    def section(self, mat, outline, L, x=0.0, y=0.0, z=0.0):
        """An outline in y and z carried along x."""
        S = [(q[1], -q[0]) for q in outline]
        self.out.append(bar("G", mat, [(x - L / 2, y, z), (x + L / 2, y, z)], S, [(0, 0, 1)] * 2, angle=30))

    def flat(self, mat, outline, z0, z1):
        self.out.append(plate("G", mat, outline, TOP, z0, z1))

    def side(self, mat, outline, y0, y1, holes=()):
        self.out.append(plate("G", mat, outline, SIDE, y0, y1, holes=holes))

    def bearers(self, L, W, n=2, h=0.09, z=0.0, share=0.62):
        for k in range(n):
            x = 0 if n == 1 else -L * share / 2 + k * L * share / (n - 1)
            self.b("wood2", 0.09, W, h, x + self.r.uniform(-.03, .03), 0, z)
        return z + h

    def other(self, i, x=0.0, y=0.0, z=0.0, turn=0.0):
        """One of the vehicles' loads, its middle here."""
        for p in _load(i):
            self.out.append(p.moved(_rz(turn) if turn else None, (x, y, z)))

    def heap(self, mat, L, W, H, x=0.0, y=0.0, z=0.0, n=22, rough=0.10, sink=0.03, power=1.15):
        """A heap that was tipped there: steepest half way down, uneven."""
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        rings = np.array([1.0, .86, .7, .52, .34, .16])
        ph = [self.r.uniform(0, 6.28) for _ in range(6)]
        V = []
        for q in rings:
            wob = 1 + rough * (np.sin(2 * a + ph[0]) + .6 * np.sin(3 * a + ph[1]) + .4 * np.sin(5 * a + ph[2])) / 1.6
            zz = H * (1 - q ** power) * (1 + rough * .8 * np.sin(3 * a + ph[3] + q * 4)) - (sink if q == 1.0 else 0)
            V.append(np.stack([L / 2 * q * wob * np.cos(a), W / 2 * q * wob * np.sin(a), zz], 1))
        V.append(np.array([[0, 0, H]]))
        V = np.concatenate(V)
        T, i = [], np.arange(n)
        j = (i + 1) % n
        for k in range(len(rings) - 1):
            T += [np.stack([k * n + i, k * n + j, k * n + n + j], 1), np.stack([k * n + i, k * n + n + j, k * n + n + i], 1)]
        k = len(rings) - 1
        T.append(np.stack([k * n + i, k * n + j, np.full(n, len(V) - 1)], 1))
        self.out.append(part("G", mat, V + [x, y, z], np.concatenate(T), 60))

    def cover(self, mat, L, W, H, x=0.0, y=0.0, z=0.0, n=9, fold=0.05):
        """A tarpaulin over a stack: its edges round, folds at the corners, the hem uneven."""
        g = np.linspace(-1, 1, 2 * n + 1)
        X, Y = np.meshgrid(g, g, indexing="ij")
        ph = [self.r.uniform(0, 6.28) for _ in range(4)]
        k = 1.28
        ox, oy = np.maximum(np.abs(X) * k - 1, 0) / (k - 1), np.maximum(np.abs(Y) * k - 1, 0) / (k - 1)
        down = np.maximum(ox, oy)
        a = np.arctan2(Y, X)
        out = 1 + fold * down * (1 + .8 * np.sin(9 * a + ph[0]) + .5 * np.sin(17 * a + ph[1]))
        PX, PY = np.clip(X * k, -1, 1) * L / 2 * out, np.clip(Y * k, -1, 1) * W / 2 * out
        sag = .03 * np.sin(2.1 * X * 3 + ph[2]) * np.cos(2.7 * Y * 2 + ph[3])
        PZ = H * (1 - down * .93 * (1 + .05 * np.sin(11 * a + ph[3]))) + sag * (1 - down)
        V = np.stack([PX, PY, PZ], 2).reshape(-1, 3) + [x, y, z]
        m, F = 2 * n + 1, []
        for i in range(m - 1):
            for j in range(m - 1):
                F.append((i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1))
        self.out.append(part("G", mat, V, tris(np.array(F)), 50))


def _rz(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def _ry(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1.0, 0], [-math.sin(a), 0, math.cos(a)]])


def _rx(deg):
    a = math.radians(deg)
    return np.array([[1.0, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


_LOADS: dict = {}
_MATS = {"mark_green": "green", "red_hose": "red", "container": "paint", "chassis": "dark", "castiron": "rust", "headliner": "wood", "bag": "white", "plate_white": "poly",
         "concrete": "concrete", "wood": "wood", "black": "rubber"}


def _load(i: str) -> list:
    """A load of ``vehicles/goods.py`` with its middle at 0, in this library's materials."""
    if i not in _LOADS:
        b = Bench(_Level)
        VG.GOODS[i].draw(b)
        lo = np.min([p.V.min(0) for p in b.out], 0)
        hi = np.max([p.V.max(0) for p in b.out], 0)
        t = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
        rows = []
        for p in b.out:
            q = p.moved(t=t)
            q.mat = _MATS.get(q.mat, q.mat)
            if p.name == "CABLE":
                q.mat = "cable"
            rows.append(q)
        _LOADS[i] = rows
    return _LOADS[i]


def _own(i, turn=0.0):
    return lambda k: k.other(i, turn=turn)


GOODS: dict = {}


def good(i, label, family, size, stack=1, seeds=1):
    def put(fn):
        GOODS[i] = Good(i, label, family, size, fn, stack, seeds)
        return fn
    return put


for _i, _l, _f, _s, _n, _t in (
        ("pallet", "Empty pallet", "pallets", (1.21, .81, .15), 1, 0),
        ("bags", "Bags on a pallet", "building", (1.21, .81, .89), 1, 0), ("bricks", "Bricks on a pallet", "building", (1.01, 1.21, 1.11), 2, 0),
        ("blocks", "Concrete blocks on a pallet", "building", (1.01, 1.21, 1.15), 2, 0),
        ("timber", "Pack of timber", "building", (4.01, 1.12, .81), 3, 90), ("pipes", "Steel pipes", "pipe", (5.89, .89, .6), 1, 90),
        ("logs", "Logs", "farm", (4.09, 1.2, .82), 1, 90), ("big_bag", "Big bag", "building", (1.0, 1.0, 1.27), 1, 0),
        ("coil", "Steel coil", "steel", (1.12, 1.25, 1.25), 1, 0), ("bale_round", "Round bale", "farm", (1.31, 1.21, 1.3), 1, 0),
        ("bale_square", "Square bale", "farm", (1.22, 1.21, .92), 3, 0), ("c20", "Container, 20 ft", "containers", (6.11, 2.45, 2.6), 3, 90),
        ("c40", "Container, 40 ft", "containers", (12.25, 2.45, 2.6), 3, 90)):
    GOODS[_i] = Good(_i, _l, _f, _s, _own(_i, _t), _n)


# ============================================================================================================= steel
def _i(h, b, t, w):
    return [(-b / 2, 0), (b / 2, 0), (b / 2, t), (w / 2, t), (w / 2, h - t), (b / 2, h - t), (b / 2, h), (-b / 2, h), (-b / 2, h - t), (-w / 2, h - t), (-w / 2, t), (-b / 2, t)]


@good("beams_i", "Steel beams", "steel", (7.95, 1.26, .81), 1, 3)
def _(k):
    z = k.bearers(7.6, 1.25, 3)
    h, b = k.r.choice(((.30, .15), (.24, .24), (.33, .16)))
    n = int(1.2 / (b + .012))
    for lay in range(2 if h > .3 or k.r.random() < .6 else 1):
        m = n if not lay else k.r.randint(max(2, n - 4), n)
        for i in range(m):
            k.section("rust" if k.r.random() < .75 else "primer", _i(h, b, .013, .009), 7.6 + k.r.uniform(-.35, .3), k.r.uniform(-.08, .08), -.62 + b / 2 + i * (b + .012), z)
        z += h
        if not lay:
            z = k.bearers(7.2, 1.2, 3, .05, z)


@good("beams_u", "Channels", "steel", (6.18, .91, .53), 1, 2)
def _(k):
    z = k.bearers(6, .9, 3)
    for lay in range(3):
        for i in range(5 - (lay == 2) * k.r.randint(0, 3)):
            y = -.36 + i * .175
            k.section("rust", [(y - .08, 0), (y + .08, 0), (y + .08, .14), (y + .07, .14), (y + .07, .01), (y - .07, .01), (y - .07, .14), (y - .08, .14)], 6 + k.r.uniform(-.1, .1), k.r.uniform(-.04, .04), 0, z)
        z += .145


@good("tubes_square", "Square tubes", "steel", (6.08, .71, .42), 2, 3)
def _(k):
    z = k.bearers(6, .7, 3)
    a = k.r.choice((.10, .12, .08))
    n, m, t = int(.64 / a), k.r.randint(3, 5), .006
    for i in range(n):
        for j in range(m):
            y, zz = -n * a / 2 + (i + .5) * a, z + j * a
            if 0 < i < n - 1 and j < m - 1:
                if (i + j) % 2:
                    continue
            k.section("primer" if k.r.random() < .1 else "steel", [(y - a / 2 + .001, zz), (y + a / 2 - .001, zz), (y + a / 2 - .001, zz + a - .002), (y - a / 2 + .001, zz + a - .002)], 6 + k.r.uniform(-.06, .06))
            for s in (-1, 1):
                k.b("dark", .003, a - 2 * t - .004, a - 2 * t - .004, s * 3.034, y, zz + t)
    for x in (-2, 0, 2):
        k.b("galv", .02, n * a + .008, m * a + .004, x, 0, z)


@good("plates", "Steel plates", "steel", (3.08, 1.58, .25), 1, 3)
def _(k):
    z = k.bearers(3, 1.5, 3, .1)
    for i in range(k.r.randint(4, 12)):
        t = k.r.choice((.008, .01, .015, .02))
        k.b(k.r.choice(("rust", "steel", "rust", "primer")), 3 - k.r.choice((0, 0, .4, .02)), 1.5 - k.r.uniform(0, .05), t, k.r.uniform(-.04, .04), k.r.uniform(-.04, .04), z)
        z += t + .001


@good("plate_rack", "Plates standing in a rack", "steel", (3.2, 1.81, 1.83), 1, 2)
def _(k):
    for x in (-1.4, 0, 1.4):
        k.b("yellow", .1, 1.8, .12, x)
        for i in range(6):
            k.b("yellow", .08, .06, 1.3, x, -.82 + i * .33, .12)
    for i in range(5):
        for j in range(k.r.randint(0, 3)):
            p = rbox("G", k.r.choice(("rust", "steel", "primer")), (k.r.choice((2.2, 2.6, 3.0)), .012, k.r.choice((1.2, 1.5, 1.7))), (0, 0, 0), 0, 0)
            H = np.ptp(p.V[:, 2])
            p = p.moved(t=(k.r.uniform(-.1, .1), 0, H / 2)).moved(_rx(5 if i % 2 else 4), (0, -.70 + i * .33 + j * .03, .125))
            k.add(p)


@good("rebar", "Reinforcing bars", "steel", (6.25, .86, .31), 1, 2)
def _(k):
    z = k.bearers(6, .85, 3)
    for b in range(3):
        for i in range(k.r.randint(9, 14)):
            a = i * 2.4
            r = .03 * math.sqrt(i)
            y, zz = -.27 + b * .27 + r * math.cos(a), z + .1 + r * math.sin(a) * .8
            k.t("rust", [(-3 + k.r.uniform(-.12, .1), y, zz), (0, y, zz - .01), (3 + k.r.uniform(-.1, .12), y, zz)], .012, 5)
        for x in (-2, .5, 2.2):
            k.b("steel", .012, .25, .012, x, -.27 + b * .27, z + .2)


@good("mesh_mats", "Reinforcing mesh", "steel", (5.09, 2.27, .23), 1, 2)
def _(k):
    z = k.bearers(5, 2.1, 3)
    for lay in range(k.r.randint(3, 5)):
        dx, dy = k.r.uniform(-.04, .04), k.r.uniform(-.05, .05)
        for i in range(11):
            k.b("rust", 5, .009, .009, dx, dy - 1.075 + i * .215, z)
        for i in range(20):
            k.b("rust", .009, 2.15, .009, dx - 2.4 + i * .2526, dy, z + .009)
        z += .03


@good("grating", "Gratings", "steel", (2.05, 1.04, .42), 1, 2)
def _(k):
    z = k.bearers(1.9, 1, 2)
    for i in range(k.r.randint(4, 9)):
        dx, dy, tn = k.r.uniform(-.02, .02), k.r.uniform(-.02, .02), k.r.uniform(-1, 1)
        for s in (-1, 1):
            k.b("galv", 2, .005, .03, dx, dy + s * .497, z)
            k.b("galv", .005, 1, .03, dx + s * .997, dy, z)
        for j in range(19):
            k.b("galv", 1.99, .003, .028, dx, dy - .45 + j * .05, z)
        z += .042


@good("girder", "Welded girder with stiffeners", "steel", (9.03, .51, 1.08), 1, 2)
def _(k):
    z = k.bearers(8, .5, 2, .12)
    m = k.r.choice(("primer", "grey"))
    k.section(m, _i(.95, .4, .025, .014), 9, 0, 0, z)
    for i in range(6):
        for s in (-1, 1):
            k.b(m, .012, .19, .9, -4.1 + i * 1.64, s * .1, z + .025)
    for s in (-1, 1):
        k.b(m, .025, .42, .95, s * 4.5, 0, z)


@good("offcuts", "Bin with offcuts", "steel", (1.63, 1.24, 1.05), 1, 3)
def _(k):
    _bin(k, "paint", 1.6, 1.2, .8)
    for i in range(12):
        L = k.r.uniform(.3, .9)
        p = rbox("G", k.r.choice(("rust", "steel", "primer")), (L, k.r.uniform(.05, .2), k.r.choice((.01, .02, .08))), (0, 0, 0), 0, 0)
        k.add(p.moved(_rz(k.r.uniform(0, 180)) @ _ry(k.r.uniform(-25, 25)), (k.r.uniform(-.3, .3), k.r.uniform(-.2, .2), .72 + .015 * i)))


def _bin(k, mat, L, W, H, z=.12, t=.03):
    """An open steel bin on two skids."""
    for y in (-W / 2 + .12, W / 2 - .12):
        k.b(mat, L * .92, .1, z, 0, y)
    k.b(mat, L, W, t, 0, 0, z)
    for s in (-1, 1):
        k.b(mat, L, t, H, 0, s * (W / 2 - t / 2), z)
        k.b(mat, t, W, H, s * (L / 2 - t / 2), 0, z)
        k.b(mat, L + .02, .05, .05, 0, s * (W / 2 - .015), z + H - .05)
        k.b(mat, .05, W, .05, s * (L / 2 - .015), 0, z + H - .05)
        for x in np.linspace(-L / 2 + .25, L / 2 - .25, max(2, int(L / .6))):
            k.b(mat, .05, .03, H - .08, x, s * (W / 2 + .004), z + .02)


# ============================================================================================================= cable and pipe
def _reel(k, R, W, core, full, mat="cable"):
    t = max(.05, R * .06)
    for s in (-1, 1):
        k.add(revolve("G", "wood", [(.04, -t / 2), (R, -t / 2), (R, t / 2), (.04, t / 2)], 40, "y", closed=True).moved(t=(0, s * (W / 2 - t / 2), R)))
        k.add(revolve("G", "steel", [(R - .004, -t / 2 - .003), (R + .006, -t / 2 - .003), (R + .006, t / 2 + .003), (R - .004, t / 2 + .003)], 40, "y", closed=True).moved(t=(0, s * (W / 2 - t / 2), R)))
        for i in range(6):
            a = i * math.pi / 3 + .3
            k.cyl("steel", .02 + .01 * R, .02, .75 * core * math.cos(a), s * W / 2 - (.02 if s < 0 else 0), R + .75 * core * math.sin(a), "y", 6)
        k.cyl("dark", .05 + .04 * R, .012, 0, s * (W / 2 + .001) - (.012 if s < 0 else 0), R, "y", 12)
    w = W - 2 * t - .01
    rf = core + (R * .92 - core) * full
    if full > 0:
        m = max(6, int(w / max(.05, R * .07)))
        d, p = w / m, [(core, -w / 2)]
        for i in range(m):
            p += [(rf - d * .25, -w / 2 + i * d + .001), (rf, -w / 2 + (i + .3) * d), (rf, -w / 2 + (i + .7) * d), (rf - d * .25, -w / 2 + (i + 1) * d - .001)]
        k.add(revolve("G", mat, [*p, (core, w / 2)], 32, "y", 35, closed=True).moved(t=(0, 0, R)))
    else:
        k.add(revolve("G", "wood2", [(core - .03, -w / 2), (core, -w / 2), (core, w / 2), (core - .03, w / 2)], 28, "y", 35, closed=True).moved(t=(0, 0, R)))
    for s in (-1, 1):                                        # chocked
        k.side("wood2", [(s * .62 * R, 0), (s * (.62 * R + .28), 0), (s * (.62 * R + .28), .1)][::s], -W / 2, W / 2)


@good("reel_s", "Small cable reel", "cable", (1.43, .75, 1.41), 1, 4)
def _(k):
    _reel(k, .7, .7, .3, k.r.choice((1, .7, .35, 0)), k.r.choice(("cable", "cable", "orange", "blue")))


@good("reel_m", "Cable reel", "cable", (2.22, 1.15, 2.21), 1, 4)
def _(k):
    _reel(k, 1.1, 1.1, .5, k.r.choice((1, 1, .6, .2)), k.r.choice(("cable", "cable", "red")))


@good("reel_l", "Big cable reel", "cable", (3.02, 1.65, 3.01), 1, 3)
def _(k):
    _reel(k, 1.5, 1.6, .75, k.r.choice((1, .8, .4)), "cable")


@good("reel_flat", "Reel lying on its side", "cable", (1.42, 1.42, .76), 1, 2)
def _(k):
    q = K(k.r.randint(0, 99))
    _reel(q, .7, .7, .3, k.r.choice((0, .5)))
    k.add(*(p.moved(_rx(90), (0, .7, .38)) for p in q.out[:-2]))
    k.bearers(1.2, 1.2, 2, .03)


@good("duct_coil", "Coil of duct", "cable", (2.29, 2.29, .62), 2, 3)
def _(k):
    m = k.r.choice(("orange", "black", "red", "blue"))
    z = k.bearers(1.8, 1.8, 2, .06)
    for lay in range(5):
        for i in range(4 if lay < 4 else k.r.randint(1, 4)):
            r = 1.09 - i * .11
            k.add(tube("G", m, [(r * math.cos(a), r * math.sin(a), z + .055 + lay * .108) for a in np.linspace(0, 2 * math.pi, 29)[:-1]], .054, 6, closed=True))
    for i in range(4):
        a = i * math.pi / 2 + .4
        c, s = math.cos(a), math.sin(a)
        k.add(bar("G", "white", [(.68 * c, .68 * s, z), (1.155 * c, 1.155 * s, z), (1.155 * c, 1.155 * s, z + .55), (.68 * c, .68 * s, z + .55)], [(-.002, -.03), (.002, -.03), (.002, .03), (-.002, .03)], [(-c, -s, -.3), (c, s, -1), (c, s, 1), (-c, -s, .3)]))


@good("pipes_big", "Big pipes", "pipe", (8.07, 2.61, 1.62), 1, 3)
def _(k):
    z = k.bearers(8, 2.6, 2, .12)
    R = k.r.choice((.3, .4, .45))
    m = k.r.choice(("rust", "pipe_green", "steel"))
    n = int(2.5 / (2 * R))
    for lay in range(2):
        for i in range(n - lay - (k.r.randint(0, 1) if lay else 0)):
            y, zz = -(n - 1 - lay) * R + i * 2 * R, z + R + lay * R * 1.732
            k.add(revolve("G", m, [(R - .012, -4), (R, -4), (R, 4), (R - .012, 4)], 28, "x", closed=True).moved(t=(k.r.uniform(-.03, .03), y, zz)))
    for s in (-1, 1):
        for x in (-2.48, 2.48):
            k.side("wood2", [(x - .05, z), (x + .05, z), (x + .05, z + .16), (x - .05, z + .16)], s * (n * R - .05) - .07, s * (n * R - .05) + .07)


@good("pipes_plastic", "Plastic pipes in a frame", "pipe", (6.61, 1.15, 1.14), 2, 2)
def _(k):
    m, r = k.r.choice((("brown", .055), ("grey", .08), ("brown", .08))), 0
    m, r = m
    n = int(1.04 / (2 * r))
    rows = int(.95 / (r * 1.732)) - k.r.randint(0, 3)
    for lay in range(rows):
        for i in range(n - lay % 2):
            y, z = -(n - 1) * r + i * 2 * r + (lay % 2) * r, .09 + r + lay * r * 1.732
            if 0 < i < n - 1 - lay % 2 and lay < rows - 1:
                for s in (-1, 1):
                    k.add(revolve("G", m, [(r - .005, 0), (r, 0), (r, .3), (r - .005, .3)], 12, "x", closed=True).moved(t=(s * 2.85 + .15 * s * s, y, z)))
            else:
                k.add(revolve("G", m, [(r - .005, -3), (r, -3), (r, 3), (r - .005, 3)], 12, "x", closed=True).moved(t=(0, y, z)))
    for x in (-2, 0, 2):
        k.b("wood", .06, 1.13, .08, x, 0, 0)
        k.b("wood", .06, 1.13, .05, x, 0, 1.08)
        for s in (-1, 1):
            k.b("wood", .06, .04, 1.08, x, s * .55, 0)


@good("pipes_concrete", "Concrete pipes", "pipe", (2.55, 3.81, 2.32), 1, 2)
def _(k):
    R = .62
    for lay in range(2):
        for i in range(3 - lay - (lay * k.r.randint(0, 1))):
            y, z = (i - (2 - lay) / 2) * 2 * R + (0 if lay else 0), R + lay * R * 1.732
            k.add(revolve("G", "concrete", [(.5, -1.25), (R - .06, -1.25), (R - .06, -1.12), (R, -1.1), (R, 1.0), (R + .0, 1.25), (.55, 1.25), (.5, 1.1)], 32, "x", closed=True).moved(t=(k.r.uniform(-.02, .02), y, z)))
    for s in (-1, 1):
        k.side("wood2", [(-.8, 0), (-.68, 0), (-.68, .16), (-.8, .16)], s * 1.78 - .12, s * 1.78 + .12)
        k.side("wood2", [(.68, 0), (.8, 0), (.8, .16), (.68, .16)], s * 1.78 - .12, s * 1.78 + .12)


@good("manhole", "Manhole rings", "pipe", (1.24, 1.24, 1.49), 1, 3)
def _(k):
    z = 0
    for i in range(k.r.randint(2, 4)):
        h = .5 if i < 3 else .2
        k.add(revolve("G", "concrete", [(.5, 0), (.61, 0), (.61, h - .02), (.5, h - .02)], 36, "z", closed=True).moved(_rz(k.r.uniform(0, 90)), (k.r.uniform(-.008, .008), k.r.uniform(-.008, .008), z)))
        z += h


@good("spools_pallet", "Small spools on a pallet", "cable", (1.21, .81, .8), 1, 2)
def _(k):
    k.other("pallet")
    for i in range(3):
        for j in range(2):
            for q in range(2 if k.r.random() < .75 else 1):
                m = k.r.choice(("cable", "orange", "blue", "green", "red"))
                x, y, z = -.4 + i * .4, -.2 + j * .4, .145 + q * .33
                k.cyl("wood", .185, .02, x, y, z)
                k.cyl(m, .15, .28, x, y, z + .02)
                k.cyl("wood", .185, .02, x, y, z + .3)


@good("rope_coil", "Coil of rope", "quay", (.97, .98, .34), 1, 3)
def _(k):
    m = k.r.choice(("rope", "rope", "blue", "green"))
    for lay in range(4):
        for i in range(3):
            r, w = .42 - i * .085 + k.r.uniform(-.01, .01), k.r.uniform(0, 6)
            k.add(tube("G", m, [((r + .015 * math.sin(3 * a + w)) * math.cos(a), (r + .015 * math.sin(3 * a + w)) * math.sin(a), .045 + lay * .08 + .012 * math.sin(2 * a + w)) for a in np.linspace(0, 2 * math.pi, 25)[:-1]], .043, 6, closed=True))


# ============================================================================================================= containers and cabins
@good("reefer", "Refrigerated container", "containers", (6.16, 2.45, 2.6), 2, 1)
def _(k):
    k.other("c20", turn=90)
    x = -3.03 + .02
    k.b("white", .05, 2.1, 2.2, x, 0, .2)
    for y in (-.5, .5):
        k.cyl("dark", .33, .03, x - .055, y, 1.75, "x", 24)
        for r in (.12, .22, .3):
            k.add(tube("G", "steel", [(x - .06, y + r * math.cos(a), 1.75 + r * math.sin(a)) for a in np.linspace(0, 6.283, 17)[:-1]], .006, 4, closed=True))
    k.b("dark", .03, 1.2, .7, x - .03, -.3, .35)
    k.b("grey", .06, .5, .55, x - .03, .7, .5)


@good("tank20", "Tank container", "containers", (6.06, 2.44, 2.6), 2, 1)
def _(k):
    L, W, H = 6.058, 2.438, 2.591
    for s in (-1, 1):
        for y in (-1, 1):
            k.b("paint", .12, .12, H, s * (L / 2 - .06), y * (W / 2 - .06))
            k.beam("paint", (s * (L / 2 - .06), y * (W / 2 - .1), .2), (s * (L / 2 - 1.1), y * (W / 2 - .06), .1), .08, .08)
            k.beam("paint", (s * (L / 2 - .06), y * (W / 2 - .1), 1.1), (s * (L / 2 - .3), y * .4, 1.95), .06, .06)
            for z in (0, H - .118):
                k.b("dark", .178, .162, .118, s * (L / 2 - .089), y * (W / 2 - .081), z)
        for z in (.05, H - .13):
            k.b("paint", .1, W - .2, .1, s * (L / 2 - .06), 0, z)
    for y in (-1, 1):
        k.b("paint", L - .2, .1, .14, 0, y * (W / 2 - .06), .02)
        k.b("paint", L - .2, .07, .07, 0, y * (W / 2 - .06), H - .09)
    prof = [(0, -2.85), (.55, -2.8), (.9, -2.68), (1.06, -2.45), (1.07, 2.45), (.9, 2.68), (.55, 2.8), (0, 2.85)]
    k.add(revolve("G", "tank", prof, 40, "x", 30).moved(t=(0, 0, 1.33)))
    for x in (-1.6, 0, 1.6):
        k.add(revolve("G", "galv", [(1.07, x - .04), (1.085, x - .04), (1.085, x + .04), (1.07, x + .04)], 40, "x", closed=True).moved(t=(0, 0, 1.33)))
    k.b("galv", 3.4, .45, .03, 0, .3, H - .1)
    k.cyl("galv", .28, .14, .4, 0, 2.38, n=24)
    k.b("orange", .4, .01, .3, 1.8, -1.12, 1.2)


@good("cabin", "Site office", "containers", (6.08, 2.47, 3.11), 2, 3)
def _(k):
    _cabin(k, 6.05, 2.44, k.r.choice(("blue", "white", "grey")), k.r.randint(0, 2))


def _cabin(k, L, W, trim, kind=0, H=2.7):
    k.b("wall", L - .1, W - .1, H - .2, 0, 0, .1, .01)
    for s in (-1, 1):
        for y in (-1, 1):
            k.b(trim, .14, .14, H, s * (L / 2 - .07), y * (W / 2 - .07))
        k.b(trim, .14, W - .1, .16, s * (L / 2 - .07), 0, 0)
        k.b(trim, .14, W - .1, .16, s * (L / 2 - .07), 0, H - .16)
        k.b(trim, L - .1, .14, .16, 0, s * (W / 2 - .07), 0)
        k.b(trim, L - .1, .14, .16, 0, s * (W / 2 - .07), H - .16)
    y = -W / 2 + .045
    xd = -L / 2 + .75
    k.b("grey", .92, .03, 2.02, xd, y, .17)
    k.b("steel", .12, .05, .03, xd + .34, y - .03, 1.15)
    for x in ((.2, 1.9) if L > 5 and kind != 1 else (.8,)):
        if x > L / 2 - .6:
            x = L / 2 - .75
        w = 1.05
        k.b("white", w + .1, .03, 1.15, x, y - .005, .98)
        k.b("glass", w, .03, 1.05, x, y - .012, 1.03)
        k.b("white", .05, .035, 1.05, x, y - .014, 1.03)
        if kind == 2:
            k.b("grey", w + .1, .05, .5, x, y - .03, 1.62)
    k.b("galv", 1.0, .5, .17, xd, -W / 2 - .0 + .26 - .5 + .5, 0)
    k.b("grey", .5, .32, .4, L / 2 - .9, 0, H)
    k.cyl("galv", .03, H, L / 2 - .02, W / 2 - .02, 0, n=8)


@good("cabin_double", "Site offices, two high, with stairs", "containers", (6.08, 3.67, 5.83), 1, 1)
def _(k):
    for z in (0, 2.72):
        q = K(4 + int(z))
        _cabin(q, 6.05, 2.44, "blue", 0 if z else 2)
        k.add(*(p.moved(t=(0, .6, z)) for p in q.out))
    k.b("galv", 6, 1.15, .05, 0, -1.25, 2.72)
    for x in (-2.9, -1, 1, 2.9):
        k.b("galv", .05, .05, 1.1, x, -1.8, 2.75)
    for z in (3.25, 3.8):
        k.b("galv", 5.85, .04, .04, 0, -1.8, z)
    for x in (-2.9, 2.9):
        k.b("galv", .07, .07, 2.72, x, -1.78)
    for s in (-1.75, -.95):                                   # the flight runs along the front
        k.beam("galv", (2.6, s, .1), (-.9, s, 2.7), .04, .18)
    for i in range(12):
        k.b("galv", .25, .78, .03, 2.5 - i * .29, -1.35, .16 + i * .216)
    k.beam("galv", (2.6, -1.75, 1.05), (-.9, -1.75, 3.7), .035, .035)


@good("wc", "Toilet cabin", "site", (1.13, 1.18, 2.33), 1, 3)
def _(k):
    m = k.r.choice(("blue", "green", "grey"))
    k.b("dark", 1.1, 1.15, .14)
    k.b(m, 1.06, 1.1, 1.95, 0, 0, .14, .03)
    k.add(rbox("G", "white", (1.12, 1.16, .22), (0, 0, 2.2), .1, 2))
    k.b("white", .72, .02, 1.75, 0, -.56, .2)
    k.b("dark", .06, .03, .1, .28, -.57, 1.05)
    for x in (-.3, 0, .3):
        k.b("dark", .16, .012, .05, x, -.57, 1.85)
    k.cyl("dark", .05, .22, .4, .4, 2.1, n=10)


@good("lodge", "Gate lodge", "site", (4.28, 2.98, 3.41), 1, 3)
def _(k):
    """The porter's: windows all round, a flat roof that stands out, a bench of steps."""
    L, W, H = 3.7, 2.4, 2.75
    m = k.r.choice(("wall", "brick", "grey"))
    k.b("concrete", L + .3, W + .3, .12)
    k.b(m, L, W, .95, 0, 0, .12)
    k.b(m, L, W, .5, 0, 0, H - .5)
    for s in (-1, 1):
        for y in (-1, 1):
            k.b(m, .22, .22, H - .2, s * (L / 2 - .11), y * (W / 2 - .11), .12)
        k.b("dark", .05, W - .4, .06, s * (L / 2 - .05), 0, 1.07)
    k.b("glass", L - .1, W - .1, 1.2, 0, 0, 1.06)
    for x in (-.65, .55):
        for y in (-1, 1):
            k.b("dark", .06, .06, 1.2, x, y * (W / 2 - .05), 1.06)
    k.b("dark", L + .55, W + .55, .2, 0, 0, H)
    k.b("white", L + .57, W + .57, .07, 0, 0, H + .12)
    k.b("grey", .95, .05, 2.05, L / 2 - .75, -W / 2 - .005, .14)
    k.b("glass", .6, .06, .8, L / 2 - .75, -W / 2 - .008, 1.2)
    k.cyl("dark", .03, .5, -L / 2 + .3, W / 2 - .3, H + .15, n=8)
    k.b("white", .5, .12, .5, -L / 2 + .8, -W / 2 - .06, 2.0)


@good("store_open", "Container used as a store, open", "containers", (8.28, 3.72, 2.6), 1, 2)
def _(k):
    L, W, H, t = 6.06, 2.44, 2.59, .06
    k.b("paint", L, W, .15)
    k.b("paint", L, W, t, 0, 0, H - t)
    k.b("paint", t, W, H, L / 2 - t / 2)
    for s in (-1, 1):
        k.section("paint", [(s * W / 2 + (0 if i % 4 < 2 else -s * .035) * 1, 0) for i in range(0)] or [(s * (W / 2 - t), .15), (s * W / 2, .15), (s * W / 2, H - t), (s * (W / 2 - t), H - t)][::s], L)
        for i in range(20):
            k.b("paint", .12, .035, H - .4, -L / 2 + .28 + i * .29, s * (W / 2 + .004), .2)
        k.b("paint", .1, .12, H, -L / 2 + .05, s * (W / 2 - .06))
    a = k.r.uniform(95, 165)
    for s in (-1, 1):
        q = rbox("G", "paint", (1.18, .05, H - .25), (-.59, 0, H / 2), 0, 0)
        k.add(q.moved(_rz(-s * (a - 90) if s > 0 else (a - 90)), (-L / 2, s * (W / 2 - .03), 0)))
    for i in range(3):
        k.b("wood", 4.5, .4, .04, .5, W / 2 - .35, .7 + i * .6)
    for i in range(8):
        k.b(k.r.choice(("carton", "blue", "red", "carton", "grey")), k.r.uniform(.25, .45), .32, k.r.uniform(.2, .42), -1.4 + i * .5, W / 2 - .33, .74 + (i % 3) * .6)
    for i in range(3):
        k.cyl(k.r.choice(("blue", "green", "red")), .29, .88, -1 + i * .7, -.7, .15, chamfer=.01)


# ============================================================================================================= building material
@good("kerbs", "Kerb stones", "building", (1.03, 1.01, .82), 2, 2)
def _(k):
    z = k.bearers(1, 1, 2, .08)
    for lay in range(k.r.randint(2, 3)):
        for i in range(6):
            k.b("concrete", 1.0, .15, .24, k.r.uniform(-.012, .012), -.42 + i * .168, z, .012)
        z += .245


@good("pavers", "Paving slabs", "building", (1.21, .97, .63), 2, 2)
def _(k):
    k.other("pallet")
    m = k.r.choice(("concrete", "brick"))
    for i in range(k.r.randint(4, 9)):
        for x in (-.3, .3):
            for y in (-.24, .24):
                k.b(m, .592, .472, .078, x + k.r.uniform(-.006, .006), y + k.r.uniform(-.006, .006), .146 + i * .08, .004)


@good("plywood", "Shuttering boards", "building", (2.54, 1.28, .56), 2, 3)
def _(k):
    z = k.bearers(2.4, 1.2, 3)
    m = k.r.choice(("brown", "wood", "yellow"))
    for i in range(k.r.randint(8, 24)):
        k.b(m if i % 5 else "wood", 2.5, 1.25, .0195, k.r.uniform(-.015, .015), k.r.uniform(-.012, .012), z)
        z += .021


@good("scaffold", "Scaffolding in its frames", "building", (3.11, 1.27, 1.21), 1, 3)
def _(k):
    for x in (-1, 1):
        for y in (-.6, .6):
            k.b("galv", .06, .06, 1.2, x, y)
        k.b("galv", .06, 1.2, .06, x, 0, .1)
    n = k.r.randint(4, 7)
    for i in range(n):
        for j in range(9):
            k.t("galv", [(-1.5 + k.r.uniform(-.05, .05), -.5 + j * .125, .19 + i * .115), (1.5, -.5 + j * .125, .19 + i * .115)], .024, 7)


@good("scaffold_deck", "Scaffold decks", "building", (3.06, 1.26, .53), 1, 2)
def _(k):
    z = k.bearers(2.8, 1.25, 2)
    for i in range(k.r.randint(3, 8)):
        for y in (-.32, .32):
            k.b("wood", 2.95, .56, .012, 0, y, z + .045)
            for s in (-1, 1):
                k.b("galv", 3.05, .035, .06, 0, y + s * .285, z)
                k.b("galv", .04, .6, .05, s * 1.5, y, z)
        z += .062


@good("props_steel", "Steel props in a stillage", "building", (2.61, .91, .96), 1, 2)
def _(k):
    for x in (-.8, .8):
        k.b("blue", .08, .9, .1, x)
        for y in (-.42, .42):
            k.b("blue", .06, .06, .95, x, y)
    for i in range(k.r.randint(3, 5)):
        for j in range(7):
            m = k.r.choice(("galv", "red", "galv"))
            y, z = -.34 + j * .113, .16 + i * .12
            k.t(m, [(-1.3 + (j % 2) * .1, y, z), (.2, y, z)], .03, 7)
            k.t("galv", [(.2, y, z), (1.2 + (j % 2) * .1, y, z)], .024, 7)
            k.b("galv", .008, .11, .11, -1.3 + (j % 2) * .1, y, z - .055)


@good("formwork", "Shuttering panels", "building", (2.69, 1.31, .82), 1, 2)
def _(k):
    z = k.bearers(2.5, 1.3, 2)
    for i in range(k.r.randint(4, 7)):
        k.b("brown", 2.6, 1.3, .018, 0, 0, z)
        for y in (-.63, 0, .63):
            k.b("yellow", 2.68, .04, .1, 0, y, z + .018)
        for x in (-1.32, -.66, 0, .66, 1.32):
            k.b("yellow", .035, 1.26, .09, x, 0, z + .02)
        z += .122


@good("insulation", "Insulation in foil", "building", (2.41, 1.21, 1.31), 2, 2)
def _(k):
    z = k.bearers(2.2, 1.1, 2)
    for i in range(k.r.randint(3, 4)):
        for x in (-.61, .61):
            k.b(k.r.choice(("white", "blue_film")), 1.18, 1.2, .3, x, 0, z, .05, seg=2)
        z += .305


@good("roof_sheets", "Profiled sheets", "building", (5.05, 1.13, .4), 1, 2)
def _(k):
    z = k.bearers(5, 1.1, 4)
    m = k.r.choice(("paint", "red", "grey"))
    for i in range(k.r.randint(5, 11)):
        for j in range(6):
            y = -.5 + j * .175
            k.section(m, [(y, 0), (y + .06, 0), (y + .085, .035), (y + .15, .035), (y + .175, 0), (y + .175, .003), (y + .152, .038), (y + .083, .038), (y + .058, .003), (y, .003)], 5, k.r.uniform(-.02, .02), 0, z + i * .02)
    for x in (-1.8, 1.8):
        k.b("white", .03, 1.12, .004, x, 0, z + .3)


def _bay(k, L, W, H, mat):
    """A bay of stacked concrete blocks, open at -y."""
    n = int(round(H / .6))
    for i in range(n):
        off = .3 * (i % 2)
        for x in np.arange(-L / 2 + .6 + off, L / 2 - .3, 1.2):
            k.b("concrete", min(1.19, L / 2 - x + .6) if x + .6 > L / 2 else 1.19, .59, .595, x, W / 2 - .3, i * .6, .015)
        for s in (-1, 1):
            for y in np.arange(-W / 2 + .6 + off, W / 2 - .7, 1.2):
                k.b("concrete", .59, 1.19, .595, s * (L / 2 - .3), y, i * .6, .015)


@good("bay_sand", "Bay with sand", "bulk", (5.11, 5.0, 1.8), 1, 2)
def _(k):
    _bay(k, 5, 5, 1.8, "")
    k.heap("sand", 3.75, 4.2, 1.5, 0, .1, n=30, rough=.05)


@good("bay_gravel", "Bay with gravel", "bulk", (5.11, 5.0, 1.8), 1, 2)
def _(k):
    _bay(k, 5, 5, 1.8, "")
    k.heap("gravel", 3.75, 4.0, 1.25, 0, .3, n=30, rough=.06)


@good("bay_empty", "Bay, nearly empty", "bulk", (5.11, 5.0, 1.2), 1, 1)
def _(k):
    _bay(k, 5, 5, 1.2, "")
    k.heap("soil", 3.0, 2.0, .5, -.2, .8, rough=.16)


@good("heap_soil", "Heap of soil", "bulk", (6.65, 4.4, 1.91), 1, 3)
def _(k):
    k.heap("soil", 6, 4.3, 1.9, n=34, rough=.13)


@good("heap_gravel", "Heap of gravel", "bulk", (4.91, 4.16, 1.61), 1, 3)
def _(k):
    k.heap("gravel", 4.6, 4.1, 1.6, n=30, rough=.09)


@good("heap_rubble", "Heap of rubble", "bulk", (3.79, 2.92, 1.03), 1, 2)
def _(k):
    k.heap("gravel", 3.2, 2.5, 1.0, n=20, rough=.16)
    for i in range(34):
        a, q = k.r.uniform(0, 6.28), math.sqrt(k.r.random())
        s = k.r.uniform(.12, .4)
        p = rbox("G", k.r.choice(("concrete", "concrete", "brick")), (s, s * k.r.uniform(.5, 1), s * k.r.uniform(.3, .7)), (0, 0, 0), 0, 0)
        k.add(p.moved(_rz(k.r.uniform(0, 180)) @ _ry(k.r.uniform(-40, 40)), (1.75 * q * math.cos(a), 1.35 * q * math.sin(a), max(.05, 1.0 * (1 - q ** 1.15)) + .02)))


@good("mixer", "Concrete mixer", "plant", (1.31, .94, 1.4), 1, 2)
def _(k):
    q = K(1)
    q.add(revolve("G", "paint", [(.22, .42), (.24, .42), (.42, .12), (.42, -.12), (.2, -.36), (0, -.36), (0, -.34), (.18, -.34), (.4, -.11), (.4, .11)], 28, "z", closed=True))
    q.add(revolve("G", "steel", [(.421, -.04), (.45, -.04), (.45, .04), (.421, .04)], 28, "z", closed=True))
    k.add(*(p.moved(_ry(-52), (.1, 0, .95)) for p in q.out))
    for s in (-1, 1):
        k.beam("dark", (.1, s * .48 * .9, .95), (.45, s * .4, .02), .05, .05)
        k.beam("dark", (.1, s * .48 * .9, .95), (-.4, s * .35, .2), .05, .05)
        k.cyl("rubber", .2, .09, -.42, s * .42 - .045, .2 - .0, "y", 18)
        k.add(tube("G", "dark", [(.1, s * .45, .95), (.1, s * .3, .95)], .03, 6))
    k.t("dark", [(-.42, -.4, .2), (-.42, .4, .2)], .02, 6)
    k.b("paint", .4, .3, .42, -.45, 0, .6, .03)


@good("barrow", "Wheelbarrow", "tools", (1.65, .65, .75), 1, 2)
def _(k):
    n, z0 = 4, .3
    V = np.array([(-.3, -.2, z0), (.35, -.16, z0), (.35, .16, z0), (-.3, .2, z0), (-.45, -.32, .62), (.62, -.28, .66), (.62, .28, .66), (-.45, .32, .62)], float)
    q = [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    F = tris(np.array(q))
    I = V + np.array([0, 0, .02]) - np.array([0, 0, 0])
    I[:, :2] *= .97
    k.add(part("G", "green", np.concatenate([V, I]), np.concatenate([F, F[:, ::-1] + 2 * n]), 20))
    for s in (-1, 1):
        k.t("dark", [(-.78, s * .29, .56), (-.4, s * .28, .34), (.3, s * .14, .27), (.62, s * .07, .2)], .017, 7)
        k.t("dark", [(-.25, s * .26, .3), (-.3, s * .27, .01), (-.12, s * .25, .02), (-.05, s * .22, .29)], .014, 6)
    k.cyl("rubber", .2, .08, .62, -.04, .2, "y", 20)
    if k.r.random() < .6:
        k.heap(k.r.choice(("sand", "concrete")), .8, .48, .2, .08, 0, .54, n=14, sink=0)


# ============================================================================================================= loads
@good("pallets_high", "Stack of empty pallets", "pallets", (1.28, .89, 1.61), 1, 4)
def _(k):
    for i in range(k.r.randint(4, 11)):
        k.other("pallet", k.r.uniform(-.03, .03), k.r.uniform(-.03, .03), i * .146, k.r.uniform(-1.6, 1.6))


@good("pallets_fallen", "Pallets, two slid off", "pallets", (3.07, 1.71, 1.09), 1, 2)
def _(k):
    for i in range(k.r.randint(3, 5)):
        k.other("pallet", -.4 + k.r.uniform(-.03, .03), k.r.uniform(-.03, .03), i * .146, k.r.uniform(-3, 3))
    for p in _load("pallet"):
        k.add(p.moved(_ry(52), (.55, .0, .52)))
    for p in _load("pallet"):
        k.add(p.moved(_rz(24), (.2, -.0, 0)).moved(t=(.62, -.24, .0)))


@good("pallets_leaning", "Pallets on edge", "pallets", (1.21, .84, .81), 1, 2)
def _(k):
    for i in range(k.r.randint(2, 4)):
        for p in _load("pallet"):
            k.add(p.moved(_rx(76), (0, -.18 + i * .16, .40)))


@good("cartons", "Boxes on a pallet", "pallets", (1.21, .81, 1.2), 1, 6)
def _(k):
    if k.seed == 1:
        return k.other("cartons")
    k.other("pallet")
    nx, ny, h = k.r.choice(((3, 2, .3), (2, 2, .35), (2, 1, .5), (4, 2, .25), (3, 1, .42)))
    rows = k.r.randint(2, int(1.05 / h))
    for q in range(rows):
        for i in range(nx):
            for j in range(ny):
                if q == rows - 1 and k.r.random() < .3:
                    continue
                L, W = 1.17 / nx, .77 / ny
                x, y, z = -.585 + (i + .5) * L, -.385 + (j + .5) * W, .146 + q * h
                k.b("carton", L - .012, W - .012, h - .004, x, y, z, .006, k.r.uniform(-1.4, 1.4) if q else 0)
                k.b("tape", L - .02, .05, .002, x, y, z + h - .003)
    if k.r.random() < .5:
        for x in (-.3, .3):
            k.b("dark", .016, .8, .002, x, 0, .146 + rows * h)


@good("drums", "Four drums on a pallet", "pallets", (1.21, 1.21, 1.03), 2, 6)
def _(k):
    if k.seed == 1:
        return k.other("drums")
    m = k.r.choice((("blue",), ("blue", "blue", "white"), ("rust", "green"), ("dark", "red"), ("white",), ("orange", "dark"), ("grey", "blue", "rust")))
    q = K(0)
    q.other("drum")
    for x in (-.4, .4):
        k.b("wood", .12, 1.2, .115, x)
    k.b("wood", .12, 1.2, .115)
    for i in range(7):
        k.b("wood", 1.2, .11, .022, 0, -.54 + i * .18, .115)
    for i in range(4):
        c, a = k.r.choice(m), k.r.uniform(0, 360)
        for p in q.out:
            p2 = p.moved(_rz(a), (-.3 + (i % 2) * .6, -.3 + (i // 2) * .6, .137))
            p2.mat = c if p.mat == "green" else p.mat
            k.add(p2)


@good("ibc", "Liquid tank of 1,000 l", "pallets", (1.21, 1.01, 1.15), 2, 5)
def _(k):
    if k.seed == 1:
        return k.other("ibc")
    deck = k.r.choice(("wood", "dark", "steel"))
    for y in (-.42, 0, .42):
        k.b(deck, 1.19, .1, .1, 0, y)
    k.b(deck, 1.19, 1.0, .03, 0, 0, .1)
    k.b(k.r.choice(("poly", "white", "blue", "dark")), 1.1, .9, .93, 0, 0, .13, .07, seg=3)
    k.cyl(k.r.choice(("red", "blue", "dark")), .09, .05, 0, 0, 1.085, "z", 16)
    k.cyl("red", .05, .08, .53, 0, .2, "x", 12)
    for z in (.3, .5, .7, .9, 1.1):
        for y in (-.485, .485):
            k.b("galv", 1.18, .018, .018, 0, y, z)
        for x in (-.585, .585):
            k.b("galv", .018, .97, .018, x, 0, z)
    for x in np.linspace(-.585, .585, 7):
        for y in (-.485, .485):
            k.b("galv", .016, .016, 1.0, x, y, .13)
    for y in np.linspace(-.35, .35, 5):
        for x in (-.585, .585):
            k.b("galv", .016, .016, 1.0, x, y, .13)
    k.b(k.r.choice(("white", "yellow")), .3, .01, .22, k.r.uniform(-.3, .3), -.5, .55)


@good("crate", "Wooden crate", "pallets", (1.41, 1.21, 1.11), 2, 6)
def _(k):
    if k.seed == 1:
        return k.other("crate")
    L, W = k.r.choice(((1.38, 1.16), (1.2, 1.1), (1.36, .95)))
    skin, bat = k.r.choice((("wood", "wood2"), ("wood2", "wood"), ("wood2", "wood2")))
    way = k.r.choice(("cross", "planks", "frame", "slats"))
    for x in (-L / 2 + .1, 0, L / 2 - .1):
        k.b("wood2", .1, W, .1, x)
    H = 1.09
    if way == "slats":
        k.b("film", L - .16, W - .16, H - .22, 0, 0, .12, .05, seg=2)
        for z in np.arange(.12, H - .1, .17):
            for y in (-1, 1):
                k.b(skin, L, .022, .11, 0, y * (W / 2 - .02), z)
            for x in (-1, 1):
                k.b(skin, .022, W - .06, .11, x * (L / 2 - .02), 0, z)
        for i in range(7):
            k.b(skin, L / 7 - .03, W, .022, -L / 2 + (i + .5) * L / 7, 0, H - .022)
    else:
        k.b(skin, L - .05, W - .05, H - .11, 0, 0, .1)
        k.b(bat if way != "planks" else skin, L, W, .02, 0, 0, H - .02)
    for x in (-1, 1):
        for y in (-1, 1):
            k.b(bat, .09, .024, H - .12, x * (L / 2 - .05), y * (W / 2 - .012), .1)
            k.b(bat, .024, .09, H - .12, x * (L / 2 - .012), y * (W / 2 - .06), .1)
    for y in (-1, 1):
        if way != "slats":
            for z in (.1, H - .11):
                k.b(bat, L - .1, .022, .09, 0, y * (W / 2 - .012), z)
        if way == "cross":
            k.beam(bat, (-L / 2 + .1, y * (W / 2 - .014), .2), (L / 2 - .1, y * (W / 2 - .014), H - .13), .016, .08)
            k.beam(bat, (-L / 2 + .1, y * (W / 2 - .014), H - .13), (L / 2 - .1, y * (W / 2 - .014), .2), .014, .08)
        elif way == "planks":
            for x in np.linspace(-L / 2 + .1, L / 2 - .1, 6)[1:-1]:
                k.b("dark", .008, .004, H - .24, x, y * (W / 2 - .024), .16)
        elif way == "frame":
            k.b(bat, .09, .022, H - .12, 0, y * (W / 2 - .012), .1)
    if k.r.random() < .7:
        k.b(k.r.choice(("white", "yellow")), .24, .004, .17, k.r.uniform(-.25, .25), -W / 2 - .001, .6)
    if k.r.random() < .5:
        for x in (-L / 4, L / 4):
            k.b("dark", .02, W + .008, H - .1, x, 0, .102)


@good("crates_two", "Two small crates", "pallets", (1.31, .91, 1.33), 1, 4)
def _(k):
    k.other("pallet")
    z = .146
    for L, W, H in ((1.18, .78, .62), (k.r.uniform(.6, .95), k.r.uniform(.45, .7), k.r.uniform(.35, .52))):
        a = 0 if L == 1.18 else k.r.uniform(-14, 14)
        x = 0 if L == 1.18 else k.r.uniform(-.1, .1)
        k.b("wood" if k.r.random() < .5 else "wood2", L, W, H, x, 0, z, .004, a)
        k.b("wood", L + .02, W + .02, .02, x, 0, z + H - .012, 0, a)
        k.b("dark", .02, W + .024, H + .01, x, 0, z, 0, a)
        z += H + .01


@good("crate_flat", "Flat crate", "pallets", (2.45, 1.25, .46), 3, 3)
def _(k):
    for x in (-1.1, 0, 1.1):
        k.b("wood2", .1, 1.2, .1, x)
    k.b(k.r.choice(("wood", "wood2")), 2.38, 1.18, .33, 0, 0, .1)
    n = k.r.randint(3, 6)
    for i in range(n):
        x = -1.15 + i * 2.3 / (n - 1)
        k.b("wood2", .09, 1.23, .02, x, 0, .43)
        for y in (-1, 1):
            k.b("wood2", .09, .02, .34, x, y * .6, .1)
    k.b("white", .3, .004, .18, k.r.uniform(-.6, .6), -.6, .18)


@good("cartons_half", "Boxes, half taken", "pallets", (1.21, .81, .76), 1, 4)
def _(k):
    k.other("pallet")
    for i in range(3):
        for j in range(2):
            for q in range(k.r.choice((0, 1, 1, 2))):
                k.b("carton", .39, .39, .3, -.4 + i * .4 + k.r.uniform(-.006, .006), -.2 + j * .4, .146 + q * .305, .006)
                k.b("tape", .385, .05, .002, -.4 + i * .4, -.2 + j * .4, .446 + q * .305)


@good("wrapped", "Pallet in stretch film", "pallets", (1.21, .81, 1.7), 1, 7)
def _(k):
    k.other("pallet")
    h = k.r.choice((.8, 1.2, 1.55))
    n = int(h / .3)
    for i in range(n):
        k.b(k.r.choice(("carton", "white", "blue")), 1.16, .76, h / n - .004, 0, 0, .146 + i * h / n, .02)
    k.b("film", 1.2, .8, h - .02, 0, 0, .14, .03, seg=2)


@good("drum", "Drum", "pallets", (.6, .6, .89), 1, 3)
def _(k):
    k.other("drum")


@good("drums_loose", "Drums, one lying", "pallets", (2.52, 1.25, .89), 1, 3)
def _(k):
    m = [k.r.choice(("blue", "green", "rust", "red")) for _ in range(5)]
    for i in range(k.r.randint(3, 4)):
        q = K(0)
        q.other("drum")
        for p in q.out:
            p2 = p.moved(t=(-.75 + (i % 2) * .62, -.32 + (i // 2) * .62, 0))
            p2.mat = m[i] if p.mat == "green" else p.mat
            k.add(p2)
    q = K(0)
    q.other("drum")
    for p in q.out:
        p2 = p.moved(_rz(20) @ _rx(90), (.68, .3, .3))
        p2.mat = m[4] if p.mat == "green" else p.mat
        k.add(p2)


@good("mesh_box", "Mesh box with parts", "pallets", (1.25, .85, .98), 3, 4)
def _(k):
    L, W, H = 1.24, .84, .97
    for x in (-1, 1):
        for y in (-1, 1):
            k.b("steel", .05, .05, H, x * (L / 2 - .025), y * (W / 2 - .025))
    k.b("wood", L - .04, W - .04, .03, 0, 0, .13)
    for y in (-1, 1):
        k.b("steel", L, .04, .08, 0, y * (W / 2 - .02), .09)
        for z in np.arange(.2, H, .1):
            k.b("steel", L - .06, .005, .005, 0, y * (W / 2 - .02), z)
        for x in np.arange(-L / 2 + .1, L / 2, .1):
            k.b("steel", .005, .005, H - .2, x, y * (W / 2 - .02), .17)
    for x in (-1, 1):
        k.b("steel", .04, W, .08, x * (L / 2 - .02), 0, .09)
        for z in np.arange(.2, H, .1):
            k.b("steel", .005, W - .06, .005, x * (L / 2 - .02), 0, z)
        for y in np.arange(-W / 2 + .1, W / 2, .1):
            k.b("steel", .005, .005, H - .2, x * (L / 2 - .02), y, .17)
    full = k.r.choice((.25, .5, .7))
    what = k.r.choice(("castings", "bolts", "tubes"))
    for i in range(int(46 * full)):
        x, y, z = k.r.uniform(-.48, .48), k.r.uniform(-.3, .3), .2 + full * .65 * i / (46 * full)
        if what == "tubes":
            k.t("steel", [(x * .3 - .35, y, z), (x * .3 + .35, y + k.r.uniform(-.1, .1), z + .02)], .035, 8)
        elif what == "castings":
            k.cyl("rust", k.r.uniform(.06, .12), k.r.uniform(.05, .12), x, y, z, k.r.choice("xyz"), 12)
        else:
            k.b(k.r.choice(("galv", "steel")), .2, .12, .07, x, y, z, turn=k.r.uniform(0, 180))


@good("crate_long", "Long wooden crate", "pallets", (4.01, 1.09, 1.02), 2, 5)
def _(k):
    L, W, H = 4, 1.05, 1.0
    for x in (-1.6, -.5, .5, 1.6):
        k.b("wood2", .1, W, .1, x)
    n, way, skin = k.r.choice(((5, 1, "wood"), (4, 0, "wood"), (7, 0, "wood2"), (5, 2, "wood2"))) if k.seed > 1 else (5, 1, "wood")
    k.b(skin, L - .04, W - .04, H - .12, 0, 0, .1)
    for y in (-1, 1):
        for z in (.12, H - .12):
            k.b("wood2", L, .025, .1, 0, y * (W / 2), z)
        for x in np.linspace(-L / 2 + .06, L / 2 - .06, n):
            k.b("wood2", .1, .03, H - .12, x, y * (W / 2 + .002), .1)
        step = (L - .12) / (n - 1)
        for i in range(n - 1 if way else 0):
            a, up = -L / 2 + .06 + i * step, way == 1 or i % 2
            k.beam("wood2", (a, y * (W / 2), .2 if up else H - .1), (a + step, y * (W / 2), H - .1 if up else .2), .02, .08)
        if k.seed > 1:
            k.b("white", .34, .004, .22, k.r.uniform(-1.4, 1.4), y * (W / 2 + .018), .45)
    k.b("wood2", L, W + .03, .02, 0, 0, H - .01)


@good("crate_open", "Crate with its lid off", "pallets", (2.43, 1.41, 1.1), 1, 2)
def _(k):
    q = K(1)
    for x in (-.5, .5):
        q.b("wood2", .1, 1.2, .1, x)
    q.b("wood", 1.4, 1.2, .03, 0, 0, .1)
    for s in (-1, 1):
        q.b("wood", 1.4, .025, .85, 0, s * .59, .1)
        q.b("wood", .025, 1.2, .85, s * .69, 0, .1)
        q.b("wood2", 1.42, .02, .09, 0, s * .61, .85)
    q.b("film", 1.2, 1.0, .45, 0, 0, .13, .06, seg=2)
    q.b("primer", .8, .6, .5, 0, 0, .13, .05)
    q.cyl("primer", .2, .25, 0, 0, .6)
    k.add(*(p.moved(t=(-.5, 0, 0)) for p in q.out))
    lid = rbox("G", "wood", (1.2, 1.4, .025), (0, 0, 0), 0, 0)
    k.add(lid.moved(_ry(64), (.5, 0, .55)))


@good("tarp_heap", "Stack under a tarpaulin", "pallets", (2.57, 1.86, 1.33), 1, 5)
def _(k):
    k.bearers(2.3, 1.5, 3, .1)
    k.cover(k.r.choice(("tarp_blue", "tarp_green", "tarp_grey")), 2.3, 1.55, k.r.uniform(.85, 1.25), 0, 0, .05)
    for x in (-.6, .6):
        k.t("rope", [(x, -.92, .15), (x, -.79, .7), (x, 0, 1.28), (x, .79, .7), (x, .92, .15)], .008, 5, spline=3)


@good("tarp_long", "Long goods under a tarpaulin", "pallets", (6.49, 1.41, .8), 1, 3)
def _(k):
    k.bearers(5.8, 1.3, 4, .1)
    k.cover(k.r.choice(("tarp_blue", "tarp_grey", "tarp_green")), 6.0, 1.3, k.r.uniform(.6, .85), 0, 0, .05, n=12, fold=.035)


@good("tyres", "Stack of tyres", "waste", (1.07, 1.07, 1.63), 1, 3)
def _(k):
    z = 0
    for i in range(k.r.randint(3, 6)):
        _tyre(k, .5, .27, k.r.uniform(-.03, .03), k.r.uniform(-.03, .03), z + .135)
        z += .27


def _tyre(k, R, w, x, y, z, M=None):
    h = w / 2
    p = [(R * .56, -h * .8), (R * .8, -h), (R * .95, -h * .8), (R, -h * .55), (R, h * .55), (R * .95, h * .8), (R * .8, h), (R * .56, h * .8), (R * .6, h * .4), (R * .75, 0), (R * .6, -h * .4)]
    k.add(revolve("G", "rubber", p, 28, "z", 40, closed=True).moved(M, (x, y, z)))


@good("tyres_heap", "Tyres thrown on a heap", "waste", (2.52, 2.11, .98), 1, 2)
def _(k):
    for i, (x, y, z, a, b) in enumerate(((-.6, -.4, .14, 0, 0), (.5, -.45, .14, 0, 0), (0, .55, .14, 0, 0), (-.15, -.1, .42, 8, 5), (.55, .35, .40, 14, -10), (-.75, .45, .5, 62, 10), (.1, .0, .72, -12, 16))[:k.r.randint(5, 7)]):
        _tyre(k, .5, .27, x, y, z, _rx(a) @ _ry(b))


@good("gearbox", "Gear unit on a pallet", "machine", (1.31, 1.21, .99), 1, 2)
def _(k):
    k.b("wood2", .1, 1.2, .1, -.45)
    k.b("wood2", .1, 1.2, .1, .45)
    k.b("wood", 1.3, 1.2, .04, 0, 0, .1)
    m = k.r.choice(("blue", "grey", "green"))
    k.b(m, .85, .55, .7, 0, 0, .18, .05, seg=2)
    k.b(m, 1.0, .7, .05, 0, 0, .14)
    for s in (-1, 1):
        k.cyl(m, .2, .1, .1, s * .32 - .05, .55, "y", 24)
        k.cyl(m, .13, .1, -.27, s * .32 - .05, .5, "y", 20)
    k.cyl("steel", .055, .3, .1, .3, .55, "y", 16)
    k.cyl("steel", .035, .25, -.27, -.58, .5, "y", 14)
    for x in (-.38, .38):
        k.add(tube("G", "steel", [(x + .05 * math.cos(a), 0, .92 + .05 * math.sin(a)) for a in np.linspace(0, 6.283, 13)[:-1]], .013, 6, closed=True))
    for i in range(7):
        k.b(m, .02, .5, .06, -.3 + i * .1, 0, .87)


@good("motor", "Electric motor on a skid", "machine", (1.61, .77, 1.09), 1, 2)
def _(k):
    for y in (-.32, .32):
        k.b("wood2", 1.6, .1, .12, 0, y)
    for x in (-.4, .3):
        k.b("steel", .12, .75, .06, x, 0, .12)
    m = k.r.choice(("blue", "green", "grey"))
    k.cyl(m, .34, .95, -.55, 0, .56, "x", 32, chamfer=.03)
    for i in range(26):
        a = i * 2 * math.pi / 26
        p = rbox("G", m, (.8, .012, .05), (0, 0, 0), 0, 0)
        k.add(p.moved(_rx(math.degrees(a)), (-.08, -.36 * math.sin(a), .56 + .36 * math.cos(a))))
    k.cyl("dark", .33, .12, -.68, 0, .56, "x", 28)
    k.cyl("steel", .045, .22, .4, 0, .56, "x", 14)
    k.b(m, .3, .3, .2, -.1, 0, .88, .02)


@good("valve", "Big valve on a pallet", "machine", (1.21, .91, 1.84), 1, 1)
def _(k):
    k.other("pallet")
    k.cyl("blue", .3, 1.0, -.5, 0, .5, "x", 28)
    for x in (-.52, .44):
        k.cyl("blue", .45, .06, x, 0, .5 + .1, "x", 32)
        for i in range(12):
            a = i * math.pi / 6
            k.cyl("steel", .022, .1, x - .02, .38 * math.cos(a), .6 + .38 * math.sin(a), "x", 6)
    k.cyl("blue", .24, .55, 0, 0, .75, "z", 24)
    k.cyl("blue", .32, .05, 0, 0, 1.28, "z", 24)
    k.cyl("steel", .03, .5, 0, 0, 1.33, "z", 10)
    k.add(tube("G", "red", [(.25 * math.cos(a), .25 * math.sin(a), 1.8) for a in np.linspace(0, 6.283, 25)[:-1]], .018, 7, closed=True))
    for i in range(4):
        a = i * math.pi / 2
        k.t("red", [(0, 0, 1.8), (.25 * math.cos(a), .25 * math.sin(a), 1.8)], .013, 6)


@good("cylinder", "Hydraulic cylinder on saddles", "machine", (3.87, .61, .7), 1, 2)
def _(k):
    for x in (-1, 1.0):
        k.side("wood2", [(x - .08, 0), (x + .08, 0), (x + .08, .3), (x - .08, .3)], -.3, .3)
    k.cyl("paint", .17, 2.6, -1.6, 0, .45, "x", 28)
    k.cyl("paint", .2, .16, .9, 0, .45, "x", 28)
    k.cyl("chrome", .1, .65, 1.05, 0, .45, "x", 24)
    k.cyl("paint", .19, .14, -.17, -.07 + .0, .45, "x", 20)
    for x in (-1.75, 1.75):
        k.cyl("paint", .18, .16, x, -.08, .45, "y", 24, hole=.08)
    k.t("steel", [(-1.4, .1, .62), (-1.3, .1, .68), (.8, .1, .68), (.9, .1, .62)], .018, 7)


@good("vessel", "Pressure vessel on saddles", "heavy", (8.81, 2.51, 3.21), 1, 2)
def _(k):
    R = 1.2
    m = k.r.choice(("primer", "white", "grey"))
    prof = [(0, -4.4), (.5, -4.33), (.95, -4.1), (1.15, -3.85), (R, -3.6), (R, 3.6), (1.15, 3.85), (.95, 4.1), (.5, 4.33), (0, 4.4)]
    k.add(revolve("G", m, prof, 40, "x", 30).moved(t=(0, 0, 1.75)))
    for x in (-2.4, 2.4):
        k.side(m, [(x - .2, .12), (x + .2, .12), (x + .14, .9), (x - .14, .9)], -1.0, 1.0)
        k.b("steel", .5, 2.2, .04, x, 0, .1)
        k.b("wood2", .7, 2.5, .1, x)
        k.add(revolve("G", m, [(R, x - .12), (R + .02, x - .12), (R + .02, x + .12), (R, x + .12)], 40, "x", closed=True).moved(t=(0, 0, 1.75)))
    for x, r in ((-3, .2), (-1.2, .3), (1, .15), (2.8, .2)):
        k.cyl(m, r, .28, x, 0, 2.88, n=20)
        k.cyl(m, r + .08, .05, x, 0, 3.14, n=24)
        k.cyl("yellow", r + .06, .015, x, 0, 3.19, n=24)


@good("transformer", "Transformer", "heavy", (4.01, 2.61, 3.06), 1, 1)
def _(k):
    m = "grey"
    for y in (-.7, .7):
        k.b("steel", 4.0, .2, .25, 0, y)
    k.b(m, 3.0, 1.3, 1.9, 0, 0, .25, .03)
    k.b(m, 3.15, 1.45, .06, 0, 0, 2.15)
    for s in (-1, 1):
        for i in range(12):
            k.b(m, .035, .5, 1.5, -1.3 + i * .236, s * .93, .5)
    for i, x in enumerate((-.9, 0, .9)):
        k.cyl("brown", .09, .7, x, .2, 2.2, n=16)
        for z in range(5):
            k.cyl("brown", .15, .03, x, .2, 2.3 + z * .12, n=20)
        k.cyl("steel", .03, .15, x, .2, 2.9, n=8)
    k.cyl(m, .28, 1.6, -.8, -.45, 2.72, "x", 24)
    k.b("wood", .12, 2.6, .12, -1.9, 0, 0)
    k.b("wood", .12, 2.6, .12, 1.9, 0, 0)
    k.b(m, .35, .8, 1.0, 1.72, 0, .7, .01)


@good("skid", "Pump skid", "machine", (2.61, 1.27, 1.43), 1, 2)
def _(k):
    m = k.r.choice(("yellow", "blue", "orange"))
    for y in (-1, 1):
        k.b(m, 2.6, .1, .16, 0, y * .58)
    for x in (-1.25, 0, 1.25):
        k.b(m, .1, 1.2, .16, x)
    k.b("steel", 2.5, 1.1, .01, 0, 0, .16)
    k.cyl("blue", .22, .65, -1.0, 0, .5, "x", 24)
    k.cyl("grey", .26, .3, -.1, 0, .5, "x", 24)
    k.cyl("steel", .1, .4, .2, 0, .5, "x", 16)
    k.b("grey", .45, .35, .7, .95, .3, .17, .02)
    k.t("steel", [(.35, 0, .5), (.7, 0, .5), (.7, 0, 1.25), (-.3, 0, 1.25), (-.3, 0, .72)], .06, 12)
    for x in (-1.25, 1.25):
        for y in (-.55, .55):
            k.b(m, .07, .07, 1.25, x, y, .16)
    for y in (-.55, .55):
        k.b(m, 2.5, .07, .07, 0, y, 1.35)
    for x in (-1.25, 1.25):
        k.b(m, .07, 1.1, .07, x, 0, 1.35)


# ============================================================================================================= plant and tools
@good("generator", "Generator", "plant", (2.86, 1.1, 1.76), 1, 2)
def _(k):
    k.b("dark", 2.85, 1.0, .25, 0, 0, 0, .02)
    k.b("paint", 2.7, 1.05, 1.3, 0, 0, .25, .06, seg=2)
    for x in (-.85, -.1):
        for s in (-1, 1):
            k.b("dark", .55, .01, .7, x, s * .527, .55)
            for i in range(9):
                k.b("paint", .53, .02, .03, x, s * .528, .58 + i * .075)
    k.b("dark", .5, .01, .5, .85, -.527, .8)
    k.b("steel", .1, .03, .04, .55, -.53, .9)
    k.cyl("steel", .05, .2, -1.1, .25, 1.55, n=12)
    for x in (-.7, .7):
        k.t("dark", [(x, -.2, 1.55), (x, -.2, 1.68), (x, .2, 1.68), (x, .2, 1.55)], .015, 6)


@good("compressor", "Compressor on wheels", "plant", (3.22, 1.56, 1.36), 1, 2)
def _(k):
    k.b("paint", 2.0, 1.25, .85, .3, 0, .5, .1, seg=2)
    k.b("dark", 2.1, 1.2, .15, .3, 0, .38)
    for s in (-1, 1):
        k.cyl("rubber", .3, .18, .35, s * .68 - .09, .3, "y", 24)
        k.cyl("grey", .17, .19, .35, s * .68 - .095, .3, "y", 16)
        k.b("dark", .8, .22, .04, .35, s * .66, .64)
        k.t("dark", [(-.7, s * .4, .42), (-1.45, 0, .42)], .035, 7)
    k.t("steel", [(-1.35, 0, .42), (-1.6, 0, .45)], .04, 8)
    k.t("steel", [(-1.35, .08, 0.02), (-1.35, .08, .75)], .03, 8)
    for i in range(6):
        k.b("dark", .01, .8, .04, 1.302, 0, .65 + i * .09)


@good("light_tower", "Light tower", "plant", (2.21, 1.62, 6.27), 1, 2)
def _(k):
    k.b("paint", 1.3, .9, .8, 0, 0, .45, .05)
    k.b("dark", 1.4, .8, .1, 0, 0, .35)
    for s in (-1, 1):
        k.cyl("rubber", .28, .15, 0, s * .55 - .075, .28, "y", 20)
        k.b("galv", .06, 1.6, .06, s * .6, 0, .3)
        for y in (-1, 1):
            k.cyl("galv", .025, .35, s * .6, y * .78, 0, n=8)
    z = .5
    for i, w in enumerate((.12, .1, .08, .06)):
        k.b("galv", w, w, 1.5, .45, 0, z)
        z += 1.42
    k.b("dark", .06, 1.5, .06, .45, 0, z - .05)
    for y in (-.55, -.2, .2, .55):
        k.add(rbox("G", "lamp", (.12, .3, .26), (.52, y, z - .16), .02, 1))
    k.t("dark", [(-.7, 0, .4), (-1.1, 0, .4)], .04, 7)


@good("welder", "Welding set with its cables", "tools", (1.44, 1.01, 1.35), 1, 2)
def _(k):
    k.b("red", .75, .4, .55, 0, .1, .3, .03)
    k.b("dark", .8, .45, .05, 0, .1, .22)
    for s in (-1, 1):
        k.cyl("rubber", .11, .05, -.25, .1 + s * .25 - .025, .11, "y", 16)
        k.cyl("rubber", .05, .04, .3, .1 + s * .2 - .02, .05, "y", 12)
    k.cyl("grey", .1, 1.15, -.5, .1, .1, n=18)
    k.cyl("green", .1, .1, -.5, .1, 1.24, n=18, chamfer=.05)
    k.t("dark", [(.3, .1, .8), (.35, .1, 1.05), (.35, .3, 1.05)], .015, 6)
    pts = [(.38, .05, .45), (.55, -.05, .1)] + [(.35 + .27 * math.cos(a) * (1 + .05 * a), -.25 + .24 * math.sin(a), .02 + .004 * a) for a in np.linspace(.6, 11, 22)]
    k.t("rubber", pts, .012, 5, spline=2)


@good("hose_coil", "Coiled hose", "tools", (1.51, 1.0, .07), 1, 3)
def _(k):
    m = k.r.choice(("yellow", "red", "blue", "rubber"))
    a = np.linspace(0, 6 * 2 * math.pi, 90)
    w = k.r.uniform(0, 6)
    k.t(m, [((.27 + .017 * q + .02 * math.sin(5.3 * q + w)) * .8 * math.cos(q), (.27 + .017 * q) * .55 * math.sin(q) , .018 + .02 * abs(math.sin(q * 2.6 + w)) + .012 * (i % 7 == 0)) for i, q in enumerate(a)], .014, 5)
    k.t(m, [(.34, 0, .02), (.42, -.3, .02), (.2, -.42, .02), (-.2, -.40, .02)], .014, 5, spline=4)


@good("ladder", "Ladder lying", "tools", (4.01, .41, .09), 1, 1)
def _(k):
    for s in (-1, 1):
        k.b("alu", 4, .025, .08, 0, s * .19)
    for i in range(14):
        k.t("alu", [(-1.85 + i * .285, -.19, .04), (-1.85 + i * .285, .19, .04)], .015, 6)


@good("ladder_leaning", "Ladder against a wall", "tools", (.41, 1.2, 3.89), 1, 1)
def _(k):
    q = K(0)
    GOODS["ladder"].draw(q)
    k.add(*(p.moved(_rz(90)).moved(_rx(75), (0, 0, 1.96)) for p in q.out))


@good("step_ladder", "Step ladder", "tools", (1.1, .55, 1.83), 1, 1)
def _(k):
    for s in (-1, 1):
        k.beam("alu", (-.5, s * .26, 0), (0, s * .2, 1.8), .025, .07)
        k.beam("alu", (.52, s * .26, 0), (.02, s * .2, 1.8), .025, .05)
    for i in range(6):
        k.b("alu", .09, .42, .025, -.42 + i * .075, 0, .27 + i * .27)
    k.b("alu", .3, .42, .03, 0, 0, 1.79)
    k.b("orange", .28, .4, .008, 0, 0, 1.82)


@good("trestles", "Trestles with a girder on them", "tools", (3.21, .91, 1.03), 1, 2)
def _(k):
    for x in (-1, 1):
        for y in (-1, 1):
            for s in (-1, 1):
                k.beam("yellow", (x + s * .2, y * .42, 0), (x, y * .32, .75), .05, .05)
        k.b("yellow", .1, .9, .08, x, 0, .74)
    k.section("primer", _i(.2, .2, .015, .01), 3.2, 0, 0, .82)


@good("bench", "Work bench with a vice", "tools", (2.01, 1.11, 1.09), 1, 2)
def _(k):
    for x in (-.9, .9):
        for y in (-.32, .32):
            k.b("blue", .06, .06, .82, x, y)
    k.b("wood", 2.0, .78, .06, 0, 0, .82)
    k.b("blue", .5, .65, .5, .55, 0, .3)
    for i in range(3):
        k.b("steel", .2, .02, .02, .55, -.335, .4 + i * .15)
    k.b("dark", .2, .13, .14, -.7, -.3, .88)
    k.t("steel", [(-.7, -.36, .97), (-.7, -.55, .97)], .015, 7)
    k.b("red", .4, .2, .2, .1, .1, .88, .02)
    k.cyl("steel", .06, .16, -.2, .15, .88, n=14)


@good("tool_chest", "Tool chest", "tools", (1.24, .68, .78), 1, 2)
def _(k):
    k.b("paint", 1.2, .62, .55, 0, 0, .1, .01)
    k.b("paint", 1.23, .65, .12, 0, 0, .65, .02)
    for x in (-.45, .45):
        k.b("dark", .15, .5, .1, x)
        k.b("steel", .06, .02, .1, x, -.325, .6)


@good("gas_cage", "Gas bottles in a cage", "tools", (1.51, .81, 1.95), 1, 3)
def _(k):
    L, W = 1.5, .8
    k.b("galv", L, W, .06, 0, 0, .06)
    for x in (-1, 1):
        for y in (-1, 1):
            k.b("galv", .04, .04, 1.9, x * (L / 2 - .02), y * (W / 2 - .02))
        for z in np.arange(.3, 1.9, .2):
            k.b("galv", .006, W, .006, x * (L / 2 - .02), 0, z)
    for i in range(16):
        k.b("galv", .006, .006, 1.8, -L / 2 + .05 + i * .095, W / 2 - .02, .08)
    k.b("galv", L, W, .02, 0, 0, 1.92)
    for i in range(5):
        for j in range(3):
            if k.r.random() < .2:
                continue
            x, y, h = -.58 + i * .29, -.24 + j * .24, k.r.choice((1.3, 1.3, .9))
            k.cyl("grey", .105, h, x, y, .12, n=14)
            k.cyl(k.r.choice(("red", "blue", "green", "white", "black")), .1, .16, x, y, .12 + h - .02, n=14, chamfer=.05)
            k.cyl("dark", .035, .12, x, y, .24 + h, n=8)


@good("tank_diesel", "Diesel tank with its pump", "equipment", (2.96, 1.71, 2.11), 1, 2)
def _(k):
    k.b("concrete", 2.95, 1.7, .12)
    k.b("paint", 2.4, 1.3, 1.65, .15, 0, .15, .05)
    for x in (-.6, .15, .9):
        k.b("paint", .05, 1.34, 1.6, x, 0, .17)
    k.b("white", .5, .7, 1.2, -1.2, 0, .15, .03)
    k.b("dark", .01, .4, .25, -1.455, 0, 1.0)
    k.t("rubber", [(-1.3, -.36, 1.1), (-1.35, -.5, .8), (-1.3, -.52, .3), (-1.2, -.5, .6), (-1.15, -.4, .95)], .018, 7, spline=5)
    k.cyl("dark", .03, .3, .9, .4, 1.8, n=8)
    k.b("orange", .4, .01, .3, .5, -.668, 1.1)
    k.b("red", .01, .12, .35, -1.46, .28, .5)


@good("tank_standing", "Standing tank", "equipment", (2.34, 2.25, 4.01), 1, 2)
def _(k):
    k.b("concrete", 2.2, 2.2, .15)
    k.cyl(k.r.choice(("tank", "green", "white")), 1.0, 3.6, 0, 0, .15, n=36, chamfer=.12)
    for z in (1.1, 2.2, 3.2):
        k.add(tube("G", "galv", [(1.01 * math.cos(a), 1.01 * math.sin(a), z) for a in np.linspace(0, 6.283, 33)[:-1]], .015, 5, closed=True))
    k.cyl("dark", .25, .1, 0, 0, 3.74, n=18)
    for s in (-1, 1):
        k.b("galv", .04, .04, 3.8, s * .2, -1.1, .2)
    for i in range(12):
        k.b("galv", .4, .025, .025, 0, -1.1, .45 + i * .3)
    k.t("steel", [(.9, 0, .45), (1.12, 0, .45), (1.12, 0, .15)], .05, 10)


@good("charger", "Charging post", "equipment", (.46, .36, 1.54), 1, 2)
def _(k):
    k.b("concrete", .45, .35, .08)
    k.b("white", .32, .2, 1.45, 0, 0, .08, .04, seg=2)
    k.b("dark", .22, .01, .18, 0, -.102, 1.15)
    k.b("green", .325, .205, .05, 0, 0, 1.32)
    k.t("rubber", [(.14, -.1, .95), (.2, -.13, .6), (.12, -.14, .35), (0, -.13, .55), (-.05, -.11, .9)], .014, 6, spline=5)


@good("cabinet", "Electric cabinet", "equipment", (1.13, .41, 1.47), 1, 2)
def _(k):
    k.b("concrete", 1.1, .4, .15)
    k.b("grey", 1.05, .34, 1.25, 0, 0, .15, .01)
    k.b("grey", 1.12, .4, .06, 0, 0, 1.4, .01)
    k.b("dark", .008, .01, 1.15, 0, -.171, .2)
    k.b("yellow", .13, .005, .12, -.25, -.172, .95)
    k.b("dark", .03, .02, .12, .06, -.178, .75)


@good("cone", "Traffic cone", "site", (.41, .41, .76), 1, 1)
def _(k):
    k.b("dark", .4, .4, .04, r=.01)
    k.add(revolve("G", "orange", [(0, .04), (.14, .04), (.115, .22)], 20, "z", 30), revolve("G", "reflex", [(.115, .22), (.085, .42)], 20, "z", 30),
          revolve("G", "orange", [(.085, .42), (.073, .5)], 20, "z", 30), revolve("G", "reflex", [(.073, .5), (.055, .62)], 20, "z", 30), revolve("G", "orange", [(.055, .62), (.034, .75), (0, .75)], 20, "z", 30))


@good("jersey", "Concrete barrier", "site", (3.01, .61, .81), 1, 1)
def _(k):
    k.section("concrete", [(-.3, 0), (.3, 0), (.3, .08), (.13, .28), (.08, .8), (-.08, .8), (-.13, .28), (-.3, .08)], 3)


@good("barrier_plastic", "Plastic barrier", "site", (2.01, .51, .99), 1, 2)
def _(k):
    m = k.r.choice(("red", "white"))
    for x in (-.75, .75):
        k.b("dark", .22, .5, .08, x)
    for z in (.12, .5, .88):
        k.b(m, 2.0, .06, .1, 0, 0, z, .02)
    for i in range(9):
        k.b(m, .05, .04, .8, -.97 + i * .2425, 0, .12)
    k.b("reflex", 1.8, .065, .06, 0, 0, .9)


@good("fence_panel", "Site fence panel", "site", (3.49, .61, 2.04), 1, 1)
def _(k):
    for s in (-1, 1):
        k.b("concrete", .22, .6, .13, s * 1.55)
        k.t("galv", [(s * 1.72, 0, .06), (s * 1.72, 0, 2.02)], .02, 7)
    for z in (.2, 2.02):
        k.t("galv", [(-1.72, 0, z), (1.72, 0, z)], .016, 6)
    for i in range(22):
        k.b("galv", .004, .004, 1.8, -1.65 + i * .157, 0, .21)
    for i in range(8):
        k.b("galv", 3.42, .004, .004, 0, 0, .4 + i * .22)


@good("fence_stack", "Fence panels in a stack", "site", (3.48, 1.16, 2.13), 1, 1)
def _(k):
    for x in (-1.2, 1.2):
        k.b("yellow", .1, 1.15, .1, x)
        for y in (-.5, .5):
            k.b("yellow", .08, .08, 1.2, x, y)
    for i in range(7):
        y = -.34 + i * .11
        for z in (.12, 2.1):
            k.t("galv", [(-1.72, y, z), (1.72, y, z)], .018, 6)
        for s in (-1, 1):
            k.t("galv", [(s * 1.72, y, .1), (s * 1.72, y, 2.12)], .018, 6)
        if i in (0, 6):
            for j in range(20):
                k.b("galv", .004, .004, 1.95, -1.6 + j * .168, y, .13)


@good("arm_barrier", "Barrier at the gate", "site", (6.31, .51, 1.09), 1, 2)
def _(k):
    """The arm lies across the way: its post at the left end."""
    k.b("concrete", .5, .5, .1, -2.9)
    k.b("yellow", .36, .3, .98, -2.9, 0, .1, .02)
    k.b("dark", .3, .02, .3, -2.9, -.155, .6)
    n = 10
    for i in range(n):
        k.b("red" if i % 2 else "white", 5.6 / n, .05, .1, -2.45 + (i + .5) * 5.6 / n, -.0, .93)
    k.cyl("dark", .07, .06, -2.9, -.23, .98, "y", 16)
    k.b("galv", .07, .07, .9, 3.0)
    k.b("galv", .1, .16, .06, 3.0, 0, .87)


@good("arm_barrier_up", "Barrier at the gate, open", "site", (1.11, .51, 6.56), 1, 1)
def _(k):
    k.b("concrete", .5, .5, .1, -.3)
    k.b("yellow", .36, .3, .98, -.3, 0, .1, .02)
    k.b("dark", .3, .02, .3, -.3, -.155, .6)
    for i in range(10):
        p = rbox("G", "red" if i % 2 else "white", (.55, .05, .1), (.4 + i * .55, 0, 0), 0, 0)
        k.add(p.moved(_ry(-82), (-.3, 0, .98)))


@good("signs", "Signs on a post", "site", (.67, .12, 2.31), 1, 4)
def _(k):
    k.cyl("galv", .03, 2.3, 0, .03, 0, n=10)
    kind = k.r.choice(("speed", "helmet", "way", "stop"))
    if kind == "speed":
        k.cyl("red", .3, .012, 0, -.01, 1.95, "y", 32)
        k.cyl("white", .23, .004, 0, -.014, 1.95, "y", 32)
        for x in (-.07, .07):
            k.b("dark", .025 if x < 0 else .09, .004, .2, x, -.017, 1.85)
    elif kind == "helmet":
        for z in (1.35, 1.8):
            k.b("white", .44, .01, .42, 0, 0, z)
            k.cyl("blue", .17, .004, 0, -.009, z + .21, "y", 28)
            k.cyl("white", .08, .004, 0, -.012, z + .2, "y", 18)
    elif kind == "way":
        for z in (1.4, 1.72, 2.04):
            k.b(("blue", "green", "grey")[int(z * 3) % 3], .7, .01, .26, 0, 0, z)
            k.b("white", .4, .003, .05, -.08, -.007, z + .11)
    else:
        k.cyl("red", .33, .012, 0, -.01, 1.95, "y", 8)
        k.b("white", .4, .004, .11, 0, -.014, 1.9)


@good("board", "Site plan on a board", "site", (2.26, .14, 2.43), 1, 2)
def _(k):
    for x in (-.95, .95):
        k.b("galv", .07, .07, 2.4, x, .03)
    k.b("white", 2.25, .04, 1.4, 0, 0, 1.0)
    k.b("green", 2.25, .045, .22, 0, 0, 2.2)
    for i in range(7):
        k.b(k.r.choice(("grey", "blue", "yellow", "red")), k.r.uniform(.2, .6), .003, k.r.uniform(.12, .3), -.65 + (i % 4) * .43, -.021, 1.15 + (i // 4) * .5)


@good("post", "Guard post", "site", (.18, .18, 1.05), 1, 1)
def _(k):
    for i in range(5):
        k.cyl("yellow" if i % 2 == 0 else "dark", .085, .2, 0, 0, i * .2, n=16)
    k.cyl("yellow", .085, .04, 0, 0, 1.0, n=16, chamfer=.013)


@good("post_steel", "Guard rail", "site", (3.01, .19, .57), 1, 1)
def _(k):
    for x in (-1.3, 0, 1.3):
        k.b("steel", .1, .1, .5, x, .04)
    k.section("yellow", [(-.02, .28), (-.09, .34), (-.02, .40), (-.02, .44), (-.09, .5), (-.02, .56), (-.01, .56), (-.075, .5), (-.01, .44), (-.01, .4), (-.075, .34), (-.01, .28)], 3)


@good("extinguisher", "Fire point", "equipment", (.66, .37, 1.61), 1, 1)
def _(k):
    k.b("red", .65, .06, 1.6, 0, .15, .05)
    for x in (-.16, .16):
        k.cyl("red", .085, .5, x, 0, .5, n=16, chamfer=.04)
        k.cyl("dark", .03, .1, x, 0, 1.0, n=8)
    k.b("white", .3, .005, .25, 0, .115, 1.3)


@good("hydrant", "Hydrant", "equipment", (.41, .3, .93), 1, 1)
def _(k):
    k.cyl("red", .13, .8, 0, 0, 0, n=18)
    k.cyl("red", .15, .12, 0, 0, .8, n=18, chamfer=.06)
    for s in (-1, 1):
        k.cyl("alu", .05, .1, s * .15 - .05, 0, .6, "x", 12)


@good("shelter", "Smoking shelter", "equipment", (3.01, 1.61, 2.44), 1, 2)
def _(k):
    for x in (-1.45, 0, 1.45):
        k.b("galv", .06, .06, 2.25, x, .7)
        k.beam("galv", (x, .7, 2.3), (x, -.75, 2.4), .05, .07)
    k.b("glass_clear", 2.8, .012, 1.7, 0, .72, .3)
    for s in (-1, 1):
        k.b("glass_clear", .012, 1.2, 1.7, s * 1.45, .1, .3)
    k.side("glass_dark", [(-1.5, 2.36), (1.5, 2.36), (1.5, 2.375), (-1.5, 2.375)], -.8, .8)
    k.b("wood", 2.2, .32, .05, -.2, .42, .45)
    for x in (-1, .6):
        k.b("galv", .05, .3, .45, x, .42)
    k.cyl("steel", .1, .75, 1.2, -.45, 0, n=16)
    k.cyl("dark", .11, .06, 1.2, -.45, .75, n=16)


@good("picnic", "Bench and table", "equipment", (1.81, 1.59, .77), 1, 1)
def _(k):
    k.b("wood", 1.8, .75, .045, 0, 0, .72)
    for s in (-1, 1):
        k.b("wood", 1.8, .26, .045, 0, s * .66, .42)
        k.beam("wood2", (s * .65, -.75, .0), (s * .65, -.2, .74), .045, .09)
        k.beam("wood2", (s * .65, .75, .0), (s * .65, .2, .74), .045, .09)
        k.b("wood2", .05, 1.5, .09, s * .65, 0, .33)


def _bike(k, x, y, turn, lean, m):
    q = K(1)
    for a in (-.52, .52):
        q.add(tube("G", "rubber", [(a + .33 * math.cos(t), 0, .34 + .33 * math.sin(t)) for t in np.linspace(0, 6.283, 25)[:-1]], .017, 5, closed=True))
        for i in range(8):
            t = i * math.pi / 8
            q.t("galv", [(a + .32 * math.cos(t), 0, .34 + .32 * math.sin(t)), (a - .32 * math.cos(t), 0, .34 - .32 * math.sin(t))], .0025, 3)
        q.cyl("galv", .025, .08, a, -.04, .34, "y", 8)
    for a, b in (((-.52, 0, .34), (-.05, 0, .29)), ((-.05, 0, .29), (-.18, 0, .82)), ((-.18, 0, .78), (-.52, 0, .34)), ((-.05, 0, .29), (.36, 0, .72)), ((-.17, 0, .76), (.34, 0, .8)), ((.33, 0, .85), (.52, 0, .34))):
        q.t(m, [a, b], .016, 6)
    q.t("galv", [(.33, 0, .82), (.31, 0, .98)], .013, 6)
    q.t("dark", [(.2, -.27, 1.0), (.33, -.1, 1.0), (.33, .1, 1.0), (.2, .27, 1.0)], .012, 6)
    q.t("galv", [(-.17, 0, .78), (-.2, 0, .92)], .012, 6)
    q.b("dark", .26, .13, .05, -.2, 0, .92, .02)
    q.cyl("steel", .09, .01, -.05, -.05, .29, "y", 16)
    q.b("dark", .55, .012, .06, -.28, -.05, .31)
    if k.r.random() < .4:
        q.b("dark", .3, .35, .3, -.55, 0, .7, .03)
    k.add(*(p.moved(_rz(turn) @ _rx(lean), (x, y, 0)) for p in q.out))


@good("bikes", "Bicycles in their shelter", "equipment", (4.21, 2.21, 2.34), 1, 3)
def _(k):
    for x in (-2, 0, 2):
        k.b("galv", .06, .06, 2.1, x, .9)
        k.beam("galv", (x, .9, 2.15), (x, -1, 2.3), .05, .07)
    k.side("glass_dark", [(-2.1, 2.26), (2.1, 2.26), (2.1, 2.275), (-2.1, 2.275)], -1.1, 1.1)
    k.t("galv", [(-1.95, .3, .45), (1.95, .3, .45)], .02, 7)
    for i in range(8):
        x = -1.75 + i * .5
        k.t("galv", [(x, .55, 0), (x, .55, .45), (x, .1, .45), (x, .1, 0)], .012, 6)
        if k.r.random() < .72:
            _bike(k, x + .1, -.05, 90 + k.r.uniform(-4, 4), k.r.uniform(-7, 7), k.r.choice(("dark", "blue", "red", "green", "steel", "white")))


@good("bike", "Bicycle on its stand", "equipment", (1.74, .83, 1.05), 1, 3)
def _(k):
    _bike(k, 0, 0, 0, -8, k.r.choice(("blue", "red", "dark", "green")))


# ============================================================================================================= waste
def _skip(k, L, W, H, mat):
    f = .55
    k.side(mat, [(-L / 2 + f, 0), (L / 2 - f, 0), (L / 2, H), (-L / 2, H)], -W / 2, -W / 2 + .03)
    k.side(mat, [(-L / 2 + f, 0), (L / 2 - f, 0), (L / 2, H), (-L / 2, H)], W / 2 - .03, W / 2)
    k.b(mat, L - 2 * f, W - .06, .03)
    for s in (-1, 1):
        k.add(bar("G", mat, [(s * (L / 2 - f), 0, 0), (s * L / 2, 0, H)], [(-.02, -W / 2), (.02, -W / 2), (.02, W / 2), (-.02, W / 2)], [(s, 0, 0)] * 2))
        k.b(mat, L + .06, .06, .07, 0, s * (W / 2), H - .07)
        k.b(mat, .06, W, .07, s * L / 2, 0, H - .07)
        for x in (-L / 4, L / 4):
            k.b(mat, .07, .05, H - .1, x, s * (W / 2 + .01), .04)
            k.cyl(mat, .05, .16, x, s * (W / 2 + .06) - .08, H * .62, "y", 12)


@good("skip", "Skip", "waste", (3.67, 1.99, 1.52), 1, 4)
def _(k):
    _skip(k, 3.6, 1.7, 1.25, "paint")
    what = k.r.choice(("wood", "scrap", "rubble", "empty"))
    if what != "empty":
        k.heap({"wood": "soil", "scrap": "rust", "rubble": "gravel"}[what], 3.0, 1.5, .4, 0, 0, .9, n=18, sink=0)
        for i in range(26):
            a, q = k.r.uniform(0, 6.28), math.sqrt(k.r.random())
            L = k.r.uniform(.3, 1.3) if what != "rubble" else k.r.uniform(.15, .4)
            m = {"wood": ("wood", "wood2", "brown"), "scrap": ("rust", "steel", "primer", "galv"), "rubble": ("concrete", "brick")}[what]
            p = rbox("G", k.r.choice(m), (L, k.r.uniform(.05, .22), k.r.uniform(.02, .1) if what != "rubble" else .15), (0, 0, 0), 0, 0)
            k.add(p.moved(_rz(k.r.uniform(0, 180)) @ _ry(k.r.uniform(-22, 22)), ((1.75 - L / 2) * q * math.cos(a), (.7 - min(L / 2, .5)) * q * math.sin(a), 1.18 + .25 * (1 - q))))


@good("skip_lid", "Skip with lids", "waste", (3.67, 1.99, 1.44), 1, 2)
def _(k):
    _skip(k, 3.6, 1.7, 1.25, "paint")
    for x in (-.88, .88):
        a = k.r.choice((8, 8, 50))
        for s in (-1, 1):
            p = rbox("G", "paint", (1.7, .86, .03), (0, s * -.43, 0), 0, 0)
            k.add(p.moved(_rx(-s * (10 if s > 0 else min(a, 12))), (x, s * .87, 1.27)))


@good("rolloff", "Roll-off container", "waste", (6.11, 2.49, 2.21), 1, 3)
def _(k):
    L, W, H = 6.0, 2.4, 2.0
    for y in (-.53, .53):
        k.b("dark", L, .1, .18, 0, y)
    k.b("paint", L, W, .06, 0, 0, .18)
    for s in (-1, 1):
        k.b("paint", L, .05, H, 0, s * (W / 2 - .025), .18)
        k.b("paint", .05, W, H, s * (L / 2 - .025), 0, .18)
        for i in range(9):
            k.b("paint", .09, .06, H, -L / 2 + .35 + i * .66, s * (W / 2 + .01), .18)
        k.b("paint", L + .02, .1, .1, 0, s * (W / 2 - .01), H + .1)
    for y in (-.6, .6):
        k.b("paint", .06, .08, H, L / 2 + .02, y, .18)
        k.cyl("dark", .1, .1, -L / 2 + .3, y - .05, .1, "y", 14)
    full = k.r.choice((.35, .8))
    k.heap(k.r.choice(("rust", "soil", "gravel")), 5.4, 2.2, .5, 0, 0, .3 + full * H * .8, n=24, sink=0)
    for i in range(22):
        p = rbox("G", k.r.choice(("rust", "steel", "wood", "primer")), (k.r.uniform(.4, 1.4), k.r.uniform(.04, .3), .04), (0, 0, 0), 0, 0)
        k.add(p.moved(_rz(k.r.uniform(-50, 50)) @ _ry(k.r.uniform(-15, 15)), (k.r.uniform(-1.9, 1.9), k.r.uniform(-.55, .55), .62 + full * H * .8)))


@good("bins", "Wheeled bins", "waste", (4.32, 1.12, 1.33), 1, 3)
def _(k):
    for i, x in enumerate((-1.45, 0, 1.45)):
        m = ("green", "blue", "grey", "yellow")[(i + k.r.randint(0, 3)) % 4]
        t = k.r.uniform(-3, 3)
        k.b(m, 1.3, .95, 1.05, x, 0, .18, .05, t, 2)
        k.b("dark" if m != "grey" else "blue", 1.36, 1.05, .08, x, 0, 1.24, .03, t)
        for a in (-.52, .52):
            for y in (-.38, .38):
                k.cyl("rubber", .09, .05, x + a, y - .025, .09, "y", 12)
        k.b(m, 1.38, .06, .06, x, -.5, 1.1)


@good("bins_small", "Small bins", "waste", (1.87, .73, 1.04), 1, 3)
def _(k):
    for i in range(3):
        m, x = k.r.choice(("green", "blue", "dark", "brown")), -.64 + i * .64
        k.b(m, .54, .58, .88, x, 0, .08, .04, k.r.uniform(-5, 5), 2)
        k.b(m, .57, .66, .06, x, 0, .97, .02)
        for a in (-.22, .22):
            k.cyl("rubber", .1, .04, x + a, .26, .1, "x", 12)


@good("scrap", "Heap of scrap", "waste", (3.68, 2.95, .97), 1, 3)
def _(k):
    k.heap("rust", 3.0, 2.2, .75, n=22, rough=.16)
    for i in range(46):
        a, q = k.r.uniform(0, 6.28), math.sqrt(k.r.random())
        x, y, z = 1.35 * q * math.cos(a), .95 * q * math.sin(a), max(.06, .75 * (1 - q ** 1.15)) + .04
        M = _rz(k.r.uniform(0, 180)) @ _ry(k.r.uniform(-35, 35))
        s = k.r.random()
        if s < .4:
            p = rbox("G", k.r.choice(("rust", "steel", "primer", "galv", "blue")), (k.r.uniform(.3, 1.2), k.r.uniform(.1, .6), .012), (0, 0, 0), 0, 0)
        elif s < .75:
            L = k.r.uniform(.4, 1.5)
            p = tube("G", k.r.choice(("rust", "steel", "yellow")), [(-L / 2, 0, 0), (L / 2, 0, 0)], k.r.uniform(.02, .06), 7)
        else:
            p = rbox("G", k.r.choice(("rust", "primer")), (k.r.uniform(.3, .9), .12, .12), (0, 0, 0), 0, 0)
        k.add(p.moved(M, (x, y, z)))


@good("wood_scrap", "Heap of old wood", "waste", (3.17, 2.45, 1.05), 1, 2)
def _(k):
    for i in range(60):
        a, q = k.r.uniform(0, 6.28), math.sqrt(k.r.random())
        L = k.r.uniform(.5, 1.7)
        p = rbox("G", k.r.choice(("wood", "wood2", "wood", "brown")), (L, k.r.choice((.08, .1, .14)), k.r.choice((.022, .05))), (0, 0, 0), 0, 0)
        k.add(p.moved(_rz(k.r.uniform(0, 180)) @ _ry(k.r.uniform(-16, 16)), (.95 * q * math.cos(a), .6 * q * math.sin(a), .08 + .75 * (1 - q) * k.r.random() + .1 * (1 - q))))
    for p in _load("pallet"):
        k.add(p.moved(_ry(30) @ _rx(12), (.5, -.3, .55)))


@good("paper_bales", "Bales of cardboard", "waste", (2.42, 1.16, 1.66), 1, 3)
def _(k):
    for i in range(k.r.randint(2, 4)):
        x, z = (-.61, .61, -.55, .58)[i], (0, 0, .82, .84)[i]
        k.b("carton", 1.15, 1.1, .82, x, 0, z, .05, k.r.uniform(-3, 3), 2)
        for y in (-.35, 0, .35):
            k.b("dark", 1.17, .008, .83, x, y, z)


# ============================================================================================================= machine shop's yard
@good("counterweights", "Test weights", "heavy", (2.91, 1.21, 1.16), 1, 2)
def _(k):
    for x in (-1, 1):
        for i in range(k.r.randint(1, 2)):
            k.b("paint", 1.2, 1.2, .5, x * .85, 0, .06 + i * .52, .03)
            for y in (-.35, .35):
                k.t("dark", [(x * .85 - .15, y, .55 + i * .52), (x * .85 - .15, y, .62 + i * .52), (x * .85 + .15, y, .62 + i * .52), (x * .85 + .15, y, .55 + i * .52)], .02, 6)
        k.b("wood2", .1, 1.2, .06, x * .85 - .4)
        k.b("wood2", .1, 1.2, .06, x * .85 + .4)


@good("bucket", "Digger buckets", "machine", (2.97, 1.43, 1.1), 1, 2)
def _(k):
    for x, w, t in ((-.7, 1.3, 8), (.75, .8, -14)):
        q = K(1)
        o = [(0, .0), (.55, -.02), (.85, .25), (.88, .6), (.6, .95), (.3, .98), (.05, .85)]
        for s in (-1, 1):
            q.side("yellow", o, s * w / 2 - .015, s * w / 2 + .015)
        ring = [(a, 0, b) for a, b in o]
        q.add(bar("G", "yellow", ring[:6], [(-.012, -w / 2), (.012, -w / 2), (.012, w / 2), (-.012, w / 2)], [(.0, 0, -1), (.4, 0, -1), (1, 0, -.4), (1, 0, .4), (.5, 0, 1), (0, 0, 1)]))
        for i in range(5):
            q.b("steel", .2, .06, .04, -.08, -w / 2 + .08 + i * (w - .16) / 4, 0)
        for s in (-.12, .12):
            q.side("yellow", [(.3, .92), (.72, .8), (.6, 1.04), (.4, 1.06)], s - .02, s + .02)
        k.add(*(p.moved(_rz(90 + t), (x + (.0), -.45, .03)) for p in q.out))


@good("wheels", "Machine wheels", "machine", (3.15, 1.21, 1.25), 1, 2)
def _(k):
    for i in range(3):
        M = _rx(90) if i < 2 else np.eye(3)
        x = (-.95, .2, 1.1)[i]
        if i < 2:
            q = K(1)
            _wheel(q, .62, .4)
            k.add(*(p.moved(_rx(90) @ _rz(20 * i), (x - .0, 0.2, .62)) for p in q.out))
        else:
            q = K(1)
            _wheel(q, .5, .36)
            k.add(*(p.moved(M, (x - .12, -.1, .18)) for p in q.out))


def _wheel(k, R, w):
    _tyre(k, R, w, 0, 0, 0)
    k.add(revolve("G", "yellow", [(R * .56, -w * .4), (R * .56, w * .4), (R * .5, w * .4), (R * .46, -.02), (.1, -.05), (.1, .0), (R * .4, .03), (R * .46, w * .3)][::-1], 24, "z", closed=True))


@good("frame", "Machine frame, primed", "machine", (4.51, 2.11, 1.33), 1, 2)
def _(k):
    for x in (-1.6, 1.6):
        k.b("wood2", .15, 2.1, .15, x)
    m = k.r.choice(("primer", "grey", "yellow"))
    for y in (-.85, .85):
        k.b(m, 4.5, .2, .3, 0, y, .15)
        for x in (-1.9, 0, 1.9):
            k.b(m, .15, .15, .75, x, y, .45)
        k.b(m, 4.3, .15, .12, 0, y, 1.2)
        k.beam(m, (-1.9, y, .5), (0, y, 1.2), .08, .08)
        k.beam(m, (1.9, y, .5), (0, y, 1.2), .08, .08)
    for x in (-2.1, -.7, .7, 2.1):
        k.b(m, .18, 1.6, .22, x, 0, .19)
    for x in (-1.9, 1.9):
        k.b(m, .12, 1.7, .12, x, 0, 1.2)


# ============================================================================================================= quay
@good("shore_power", "Shore power", "quay", (1.71, .87, 1.86), 1, 1)
def _(k):
    k.b("concrete", 1.7, .75, .15)
    k.b("blue", 1.1, .55, 1.7, -.2, 0, .15, .02)
    k.b("white", .9, .01, .5, -.2, -.281, 1.2)
    for x in (-.5, -.2, .1):
        k.cyl("dark", .07, .12, x, -.38, .75, "y", 14)
    k.t("rubber", [(-.5, -.36, .75), (-.5, -.4, .3), (.3, -.35, .2), (.62, -.2, .22), (.75, .1, .22), (.62, .25, .3), (.5, .1, .34), (.6, -.1, .38), (.75, 0, .4)], .035, 7, spline=4)


@good("lifebuoy", "Lifebuoy on its post", "quay", (.75, .23, 1.71), 1, 1)
def _(k):
    k.b("galv", .06, .06, 1.7, 0, .08)
    k.b("red", .74, .02, .74, 0, .04, .95)
    for i in range(4):
        a = np.linspace(i * math.pi / 2 + .22, (i + 1) * math.pi / 2 - .22, 7)
        k.add(tube("G", "orange", [(.27 * math.cos(q), -.03, 1.32 + .27 * math.sin(q)) for q in a], .055, 8))
        a = np.linspace(i * math.pi / 2 - .22, i * math.pi / 2 + .22, 4)
        k.add(tube("G", "reflex", [(.27 * math.cos(q), -.03, 1.32 + .27 * math.sin(q)) for q in a], .057, 8))


@good("gangway", "Gangway", "quay", (8.01, .96, 1.23), 1, 1)
def _(k):
    for s in (-1, 1):
        k.b("alu", 8, .05, .16, 0, s * .45, .08)
        k.t("alu", [(-3.95, s * .45, 1.2), (3.95, s * .45, 1.2)], .022, 7)
        k.t("alu", [(-3.95, s * .45, .7), (3.95, s * .45, .7)], .014, 6)
        for x in np.linspace(-3.95, 3.95, 7):
            k.b("alu", .035, .035, 1.0, x, s * .45, .2)
        k.cyl("rubber", .1, .08, 3.6, s * .4 - .04, .1, "y", 14)
    k.b("steel", 8, .85, .02, 0, 0, .16)
    for i in range(26):
        k.b("steel", .02, .85, .012, -3.8 + i * .305, 0, .18)


@good("spare_fenders", "Spare fenders", "quay", (2.47, 1.71, .81), 1, 2)
def _(k):
    for i, (y, z) in enumerate(((-.45, .4), (.4, .4))):
        k.add(revolve("G", "rubber", [(0, -1.15), (.12, -1.15), (.25, -1.0), (.38, -.75), (.4, -.5), (.4, .5), (.38, .75), (.25, 1.0), (.12, 1.15), (0, 1.15)], 24, "x", 40).moved(t=(0, y, z)))
        for s in (-1, 1):
            k.cyl("galv", .08, .06, s * 1.2 - .03, y, z, "x", 12)
    for x in (-.7, .7):
        k.b("wood2", .1, 1.5, .03, x)


@good("grab", "Grab", "quay", (2.64, 1.55, 2.3), 1, 1)
def _(k):
    o = [(0, .02), (.7, .1), (1.25, .55), (1.3, 1.1), (.1, 1.2), (0, 1.0)]
    for d in (-1, 1):
        for s in (-1, 1):
            pts = [(d * a, b) for a, b in o]
            k.side("yellow", pts if d > 0 else pts[::-1], s * .75 - .02, s * .75 + .02)
        ring = [(d * a, 0, b) for a, b in o[:4]]
        k.add(bar("G", "yellow", ring, [(-.015, -.75), (.015, -.75), (.015, .75), (-.015, .75)], [(0, 0, -1), (d * .4, 0, -1), (d, 0, -.3), (d, 0, 0)]))
        for s in (-1, 1):
            k.beam("dark", (d * 1.15, s * .5, 1.1), (d * .15, s * .5, 2.1), .09, .12)
    k.b("dark", .6, 1.3, .25, 0, 0, 2.05, .03)
    k.b("dark", .35, 1.4, .25, 0, 0, 1.05, .03)
    for y in (-.3, .3):
        k.cyl("steel", .25, .08, 0, y - .04, 1.9, "y", 20)


@good("spreader", "Container spreader", "quay", (6.08, 2.65, 1.15), 1, 1)
def _(k):
    for s in (-1, 1):
        k.b("yellow", .3, 2.44, .28, s * 2.88, 0, .12)
        k.b("yellow", 5.6, .28, .4, 0, s * .4, .3)
        for y in (-1, 1):
            k.b("dark", .16, .16, .12, s * 2.94, y * 1.13)
            k.beam("red", (s * 2.95, y * 1.2, .3), (s * 3.02, y * 1.24, .02), .16, .03)
            k.cyl("steel", .2, .1, s * .6, y * .4 - .05, .95, "y", 18)
    k.b("yellow", 1.8, 1.2, .3, 0, 0, .7, .02)
    k.b("grey", .7, .5, .3, -1.7, 0, .7)


@good("hopper", "Hopper", "quay", (5.01, 5.01, 7.06), 1, 1)
def _(k):
    for x in (-1, 1):
        for y in (-1, 1):
            k.b("green", .25, .25, 4.6, x * 2.2, y * 2.2)
            k.b("concrete", .6, .6, .1, x * 2.2, y * 2.2)
    for z in (2.6, 4.4):
        for s in (-1, 1):
            k.b("green", 4.6, .2, .22, 0, s * 2.2, z)
            k.b("green", .2, 4.6, .22, s * 2.2, 0, z)
    for s in (-1, 1):
        k.beam("green", (-2.2, s * 2.2, .3), (2.2, s * 2.2, 2.6), .12, .12)
        k.beam("green", (s * 2.2, -2.2, 2.6), (s * 2.2, 2.2, 4.4), .12, .12)
    V = np.array([(x * w, y * w, z) for w, z in ((2.4, 6.9), (2.4, 5.6), (.45, 3.2), (.45, 2.9)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float)
    F = [(4 * i + j, 4 * i + 4 + j, 4 * i + 4 + (j + 1) % 4, 4 * i + (j + 1) % 4) for i in range(3) for j in range(4)]
    T = tris(np.array(F))
    k.add(part("G", "green", V, T, 20), part("G", "steel", V * [.985, .985, 1], T[:, ::-1], 20))
    for i in range(7):
        k.b("steel", .06, 4.7, .1, -2.0 + i * .667, 0, 6.6)
    k.b("yellow", 4.9, .05, .1, 0, -2.43, 6.95)


@good("log_stack", "Stack of logs", "quay", (6.2, 6.67, 1.88), 1, 2)
def _(k):
    for lay, n in enumerate((13, 12, 10, 7)):
        for i in range(n):
            r = k.r.uniform(.2, .27)
            y, z = (i - (n - 1) / 2) * .51 + k.r.uniform(-.02, .02), .26 + lay * .45
            L = k.r.uniform(5.6, 6.1)
            k.add(revolve("G", "bark", [(0, -L / 2), (r, -L / 2), (r * .94, L / 2), (0, L / 2)], 12, "x", 40).moved(t=(k.r.uniform(-.05, .05), y, z)))
            for s in (-1, 1):
                k.cyl("wood", r * .9, .012, s * (L / 2 + .004) - .006, y, z, "x", 12)


@good("heap_bulk", "Heap of bulk goods", "bulk", (12.25, 8.15, 3.01), 1, 3)
def _(k):
    k.heap(k.r.choice(("coal", "gravel", "sand", "rust")), 11.5, 7.4, 3.0, n=46, rough=.09)


@good("portal_crane", "Harbour crane on rails", "crane", (11.24, 10.6, 30.08), 1, 2)
def _(k):
    """A slewing crane on a portal: the rails run along x, 10 m apart; the jib looks over +y."""
    y1, m = 5.0, "paint"
    for s in (-1, 1):
        for x in (-1, 1):
            k.b("dark", 2.6, .5, .55, x * 3.6, s * y1, .25)
            for d in (-.85, -.28, .28, .85):
                k.cyl("steel", .28, .14, x * 3.6 + d, s * y1 - .07, .30, "y", 18)
            k.beam(m, (x * 3.6, s * y1, .8), (x * 1.7, s * 1.9, 9.2), .7, .75)
        k.b(m, 9.0, .6, .75, 0, s * y1, .8)
        k.b(m, 5.0, .5, .5, 0, s * 3.0, 6.0)
    for x in (-1, 1):
        k.b(m, .5, 6.4, .5, x * 2.45, 0, 6.0)
    k.b(m, 4.6, 5.0, .7, 0, 0, 9.0, .04)
    k.cyl("dark", 1.75, .45, 0, 0, 9.7, n=36)
    a = k.r.uniform(-30, 30)
    q = K(1)
    q.b(m, 3.2, 7.5, 2.7, 0, -1.8, 10.15, .06)                    # the machine house, its weight behind
    q.b("dark", 3.0, 1.4, 2.2, 0, -5.6, 10.1, .03)
    for i in range(4):
        q.b("dark", .02, .9, .7, 1.61, -3.8 + i * 1.2, 11.3)
    q.b("white", 1.5, 1.6, 2.0, 2.1, 2.3, 11.2, .05)              # the driver's cab
    q.b("glass", 1.4, .5, 1.3, 2.1, 2.9, 11.7)
    q.b("glass", 1.52, 1.1, 1.0, 2.1, 2.3, 11.9)
    top = (0, -.4, 20.5)
    for s in (-1, 1):
        q.beam(m, (s * 1.2, 1.4, 12.8), (s * .5, -.4, 20.3), .4, .5)
        q.beam(m, (s * 1.2, -4.4, 12.8), (s * .5, -.6, 20.3), .3, .35)
    q.b(m, 1.6, .7, .5, 0, -.45, 20.2)
    foot, tip = np.array([0, 1.8, 12.4]), np.array([0, 18.5, 29.5])
    u = (tip - foot) / np.linalg.norm(tip - foot)
    up = np.cross((1, 0, 0), u)
    N = 13
    ch = [[], [], [], []]
    for i in range(N + 1):
        f = i / N
        c = foot + (tip - foot) * f
        w, h = 1.15 - .75 * f, .25 + .7 * math.sin(math.pi * min(1, f * 1.0 + .06)) ** .7 * (1 - .4 * f)
        for j, (sx, sh) in enumerate(((-1, -.5), (1, -.5), (1, .5), (-1, .5))):
            ch[j].append(c + np.array([sx * w, 0, 0]) + up * h * sh * 1.6)
    for j in range(4):
        q.t(m, ch[j], .11, 8)
    for i in range(N):
        for j in range(4):
            j2 = (j + 1) % 4
            q.t(m, [ch[j][i], ch[j2][i + 1]] if i % 2 else [ch[j2][i], ch[j][i + 1]], .05, 5)
            q.t(m, [ch[j][i], ch[j2][i]], .045, 5)
    for x in (-.35, .35):
        q.cyl("dark", .4, .1, x - .05, tip[1], tip[2] + .2, "x", 20)
        q.t("cable", [(x, -.4, 20.6), (x, tip[1], tip[2] + .5)], .022, 5)
        q.t("cable", [(x, tip[1] + .35, tip[2] + .2), (x * .5, tip[1] + .35, 13.5)], .02, 5)
        q.t("cable", [(x * 2.2, -.5, 20.4), (x * 1.6, 13.2, 24.3)], .03, 5)
    q.b("yellow", .7, .35, .9, 0, tip[1] + .35, 12.6, .05)
    q.add(tube("G", "steel", [(0, tip[1] + .35, 12.6), (0, tip[1] + .35, 12.3), (.22, tip[1] + .35, 12.05), (.05, tip[1] + .35, 11.8), (-.2, tip[1] + .35, 11.95)], .08, 8, spline=4))
    k.add(*(p.moved(_rz(a)) for p in q.out))
    for i in range(20):                                            # the way up
        k.b("galv", .7, .25, .04, 2.9, -3.2 + i * .16, 2.0 + i * .33)
    k.beam("galv", (2.55, -3.3, 2.0), (2.55, 0, 8.6), .05, .2)
    k.beam("galv", (3.25, -3.3, 2.0), (3.25, 0, 8.6), .05, .2)


@good("gantry", "Gantry crane over the store", "crane", (3.21, 14.61, 8.2), 1, 2)
def _(k):
    """It runs along x on two rails 14 m apart."""
    m = "yellow"
    for s in (-1, 1):
        k.b(m, 3.2, .35, .4, 0, s * 7, .22)
        for x in (-1.2, 1.2):
            k.cyl("steel", .2, .12, x, s * 7 - .06, .2, "y", 16)
            k.beam(m, (x, s * 7, .6), (x * .45, s * 6.6, 6.6), .28, .28)
        k.b(m, 1.5, .3, .3, 0, s * 6.75, 4.2)
    for x in (-.55, .55):
        k.b(m, .35, 14.6, .9, x, 0, 6.6)
        k.b("steel", .06, 14.4, .06, x, 0, 7.5)
    y = k.r.uniform(-4, 4)
    k.b("grey", 1.5, 1.5, .35, 0, y, 7.55)
    k.cyl("blue", .22, .9, -.5, y, 7.98, "x", 18)
    for d in (-.12, .12):
        k.t("cable", [(d, y, 7.6), (d, y, 3.6)], .012, 5)
    k.b("yellow", .35, .22, .5, 0, y, 3.15, .04)
    k.add(tube("G", "steel", [(0, y, 3.15), (0, y, 2.98), (.12, y, 2.86), (.02, y, 2.72), (-.12, y, 2.82)], .04, 7, spline=3))


# ============================================================================================================= farm and field
@good("bales_wrapped", "Wrapped bales", "farm", (4.08, 1.31, 1.3), 1, 2)
def _(k):
    for i, x in enumerate((-1.35, 0, 1.35)):
        k.add(revolve("G", "film_green" if k.r.random() < .5 else "white", [(0, -.6), (.5, -.61), (.6, -.56), (.65, -.45), (.65, .45), (.6, .56), (.5, .61), (0, .6)], 24, "y", 45).moved(_rz(k.r.uniform(-6, 6)), (x, 0, .64)))


@good("bales_stack", "Stack of straw", "farm", (3.72, 2.43, 2.72), 1, 2)
def _(k):
    for lay in range(3):
        for i in range(3):
            for j in range(2):
                if lay == 2 and k.r.random() < .45:
                    continue
                k.other("bale_square", (i - 1) * 1.23 + k.r.uniform(-.02, .02), (j - .5) * 1.22, lay * .9)


@good("trough", "Water trough", "farm", (2.01, .72, .62), 1, 1)
def _(k):
    for s in (-1, 1):
        k.b("galv", 2, .02, .5, 0, s * .34, .1)
        k.b("galv", .02, .7, .5, s * .99, 0, .1)
        k.b("galv", .08, .65, .1, s * .7)
        k.t("galv", [(-1, s * .34, .6), (1, s * .34, .6)], .018, 6)
    k.b("water", 1.96, .66, .4, 0, 0, .1)


@good("water_tank", "Water tank on wheels", "farm", (3.45, 1.66, 1.91), 1, 1)
def _(k):
    k.cyl("galv", .62, 2.3, -.75, 0, 1.2, "x", 28, chamfer=.08)
    k.cyl("galv", .2, .1, .4, 0, 1.8, n=16)
    for s in (-1, 1):
        k.b("red", 2.6, .08, .12, .25, s * .42, .5)
        k.cyl("rubber", .36, .2, .5, s * .72 - .1, .36, "y", 24)
        k.cyl("red", .2, .21, .5, s * .72 - .105, .36, "y", 16)
        k.t("red", [(-1.0, s * .42, .56), (-1.7, 0, .5)], .04, 7)
        k.b("red", .1, .1, .3, -.5, s * .42, .58)
        k.b("red", .1, .1, .3, 1.2, s * .42, .58)
    k.t("steel", [(-1.45, .1, .02), (-1.45, .1, .9)], .03, 7)


@good("harrow", "Harrow", "farm", (3.08, 1.52, 1.17), 1, 1)
def _(k):
    for y in (-.6, 0, .6):
        k.b("green", 3, .08, .08, 0, y, .55)
        for i in range(9):
            x = -1.4 + i * .35 + (y + .6) * .1
            k.t("rust", [(x, y, .57), (x, y - .14, .3), (x, y + .04, .02)], .015, 5)
    for x in (-1, 0, 1):
        k.b("green", .08, 1.3, .08, x, 0, .63)
    for s in (-1, 1):
        k.beam("green", (s * .4, -.6, .7), (0, -.55, 1.15), .05, .08)
        k.beam("green", (0, -.55, 1.12), (s * .4, .5, .7), .04, .06)


@good("wood_pile", "Fire wood", "farm", (2.49, .87, 1.36), 1, 2)
def _(k):
    for s in (-1, 1):
        k.b("wood2", .08, .8, 1.35, s * 1.2)
    k.b("wood2", 2.4, .1, .08, 0, -.25)
    k.b("wood2", 2.4, .1, .08, 0, .25)
    for lay in range(9):
        for i in range(17):
            r = k.r.uniform(.05, .072)
            k.cyl(k.r.choice(("wood", "bark", "wood")), r, .78 + k.r.uniform(-.08, .05), -1.08 + i * .135 + (lay % 2) * .03, -.4, .15 + lay * .128, "y", 6)


@good("hurdles", "Field gates", "farm", (3.71, .56, 1.07), 1, 2)
def _(k):
    for j in range(k.r.randint(2, 4)):
        q = K(1)
        for z in (.12, .35, .58, .81, 1.05):
            q.t("galv", [(-1.8, 0, z), (1.8, 0, z)], .02, 6)
        for x in (-1.8, 0, 1.8):
            q.t("galv", [(x, 0, .05), (x, 0, 1.12)], .02, 6)
        k.add(*(p.moved(_rx(-9), (k.r.uniform(-.05, .05), -.1 + j * .09, 0)) for p in q.out))


@good("road_plates", "Steel road plates", "site", (3.09, 2.09, .15), 1, 2)
def _(k):
    for i in range(k.r.randint(3, 6)):
        k.b("rust", 3.0, 2.0, .02, k.r.uniform(-.04, .04), k.r.uniform(-.04, .04), i * .024)


@good("timber_mats", "Timber mats", "site", (5.04, 1.05, .6), 1, 2)
def _(k):
    for i in range(k.r.randint(2, 4)):
        for j in range(5):
            k.b("wood2", 5 + k.r.uniform(-.05, .03), .205, .19, 0, -.42 + j * .21, i * .2, .01)


@good("trench_box", "Trench shield", "site", (3.51, 1.57, 2.36), 1, 1)
def _(k):
    for s in (-1, 1):
        k.b("orange", 3.5, .1, 2.3, 0, s * .7, .05)
        for x in (-1.5, -.5, .5, 1.5):
            k.b("orange", .1, .06, 2.3, x, s * .75, .05)
        k.b("dark", 3.5, .12, .1, 0, s * .7)
    for x in (-1.3, 1.3):
        for z in (.7, 1.8):
            k.cyl("galv", .06, 1.3, x, -.65, z, "y", 12)


@good("survey", "Surveyor's tripod", "site", (1.05, .9, 1.64), 1, 1)
def _(k):
    for i in range(3):
        a = i * 2.094
        k.beam("yellow", (.5 * math.cos(a), .5 * math.sin(a), 0), (.06 * math.cos(a), .06 * math.sin(a), 1.38), .03, .05)
    k.cyl("dark", .08, .03, 0, 0, 1.38, n=14)
    k.b("yellow", .16, .14, .2, 0, 0, 1.43, .02)
    k.cyl("dark", .035, .22, -.0, -.11, 1.54, "y", 12)


# ============================================================================================================= flat in the ground
@good("gully", "Gully grating", "ground", (.56, .56, .02), 1, 1)
def _(k):
    k.b("dark", .55, .55, .008)
    for i in range(9):
        k.b("rust", .5, .028, .014, 0, -.22 + i * .055)
    for s in (-1, 1):
        k.b("rust", .55, .025, .015, 0, s * .26)
        k.b("rust", .025, .55, .015, s * .26, 0)


@good("cover", "Manhole cover", "ground", (.76, .76, .02), 1, 1)
def _(k):
    k.cyl("rust", .37, .012, n=32)
    k.cyl("steel", .30, .015, n=32)
    for i in range(6):
        k.b("rust", .4 if i in (0, 5) else .55, .02, .018, 0, -.2 + i * .08)


@good("weeds", "Weeds", "ground", (.75, .75, .5), 1, 4)
def _(k):
    n = 26
    for _j in range(n):
        a, q = k.r.uniform(0, 6.28), .22 * math.sqrt(k.r.random())
        x, y, h, w = q * math.cos(a), q * math.sin(a), k.r.uniform(.08, .42), k.r.uniform(.006, .016)
        b, lean = a + k.r.uniform(-.8, .8), k.r.uniform(.05, .3) * h
        c, s = math.cos(b), math.sin(b)
        V = np.array([(x - s * w, y + c * w, 0), (x + s * w, y - c * w, 0), (x + c * lean * .4 + s * w * .8, y + s * lean * .4 - c * w * .8, h * .6),
                      (x + c * lean * .4 - s * w * .8, y + s * lean * .4 + c * w * .8, h * .6), (x + c * lean, y + s * lean, h)], float)
        k.add(part("G", "leaf" if k.r.random() < .75 else "straw", V, np.array([(0, 1, 2), (0, 2, 3), (3, 2, 4)]), 180))


# ---------------------------------------------------------------------------------------------------- work on a plot (1037f)
@good("tower", "Tower section on transport stools", "heavy", (14.2, 4.3, 4.7))
def _tower(k):
    z = 2.45
    k.add(revolve("G", "wall", [(2.05, -7), (1.84, 7), (1.80, 7), (2.01, -7)], 64, "x", closed=True).moved(t=(0, 0, z)))
    for s, r in ((-1, 2.05), (1, 1.84)):
        k.cyl("galv", r, .12, s * 6.98 - .06, 0, z, "x", 64, r - .2, .01)
        for a in np.arange(48) * math.pi / 24:
            k.cyl("dark", .035, .012, s * 7.04 - .006, (r - .1) * math.cos(a), z + (r - .1) * math.sin(a), "x", 8)
        x = s * 5.2
        k.b("yellow", .7, 4.2, .28, x, r=.035)
        # A tapered shell needs a higher saddle at its narrow end. Match the
        # bearing faces to the shell's 64-sided section at each support.
        radius = 1.945 - .015 * x
        for j in (-1, 1):
            face = [(j * radius * math.sin(a), z - radius * math.cos(a)) for a in np.arange(2, 10) * math.pi / 32]
            seat = [(face[0][0], .28), (face[-1][0], .28), *reversed(face)]
            k.section("yellow", seat if j > 0 else seat[::-1], .58, x)
    for x in (-4, -1, 2, 5):
        k.cyl("white", 1.95 - .015 * x, .03, x, 0, z, "x", 64, 1.92 - .015 * x)


@good("silo", "Cement silo", "plant", (4.1, 4, 12.8))
def _silo(k):
    for s in (-1, 1):
        for j in (-1, 1):
            k.b("concrete", .68, .68, .25, 1.1 * s, 1.1 * j)
            k.b("blue", .19, .19, 4.4, 1.1 * s, 1.1 * j, .25)
        for a, b in (((-1.1, s * 1.1), (1.1, s * 1.1)), ((s * 1.1, -1.1), (s * 1.1, 1.1))):
            k.beam("galv", (*a, 1.9), (*b, 4.5), .1, .1)
    k.add(revolve("G", "wall", [(0, 2.3), (.25, 2.3), (1.6, 4.6), (1.6, 11.6), (.42, 11.95), (0, 11.95)], 48, "z"))
    for z in (4.6, 6.9, 9.2, 11.6):
        k.cyl("blue", 1.63, .09, z=z, hole=1.58, n=48)
    k.cyl("galv", .36, .72, z=11.95)
    k.t("galv", [(1.8, 0, .6), (1.8, 0, 11.9), (1.65, 0, 12.12), (.7, 0, 12.12), (.7, 0, 11.8)], .075)
    for x in (-.26, .26):
        k.cyl("galv", .035, 11.7, x, -1.68, .5)
    for z in np.arange(.6, 12.2, .32):
        k.t("galv", [(-.26, -1.68, z), (.26, -1.68, z)], .02)


@good("bund", "Storage tank and containment wall", "equipment", (9, 9, 8.6))
def _bund(k, radius=3.15):
    k.b("concrete", 9, 9, .18)
    for s in (-1, 1):
        k.b("concrete", 9, .18, .8, 0, 4.4 * s, .18)
        k.b("concrete", .18, 8.6, .8, 4.4 * s, 0, .18)
    k.add(revolve("G", "wall", [(0, .18), (radius, .18), (radius, 7), (.38, 7.62), (0, 7.62)], 64, "z"))
    for z in (.2, 1.9, 3.6, 5.3, 7, 7.5, 8):
        k.cyl("galv", radius + .03, .04, z=z, hole=radius - .03, n=64)
    for a in np.arange(16) * math.pi / 8:
        k.cyl("galv", .025, 1, radius * math.cos(a), radius * math.sin(a), 7)
    k.cyl("steel", .22, .58, z=7.61)
    for x in (-.8, .8):
        k.t("steel", [(x, .24 - radius, .7), (x, -3.55, .7), (x, -3.6, 1.3), (x, -4.46, 1.3)], .12)
        k.cyl("red", .25, .05, x, -3.6, 1.45, hole=.21)
        k.cyl("galv", .04, .2, x, -3.6, 1.3)


@good("bank", "Three tanks on a common header", "equipment", (32, 13, 8.6), seeds=3)
def _bank(k):
    for x in (-11, 0, 11):
        first = len(k.out)
        _bund(k, (3.15, 2.45, 2.8)[k.seed - 1])
        k.out[first:] = [p.moved(t=(x, 1.65, 0)) for p in k.out[first:]]
        for s in (-1, 1):
            y = -3.4 if s < 0 else -4.1
            k.t("steel", [(x + s * .8, -2.8, 1.3), (x + s * .8, y, 1.3), (x + s * .8, y, .83)], .125, 12)
    for y in (-3.4, -4.1):
        k.t("galv", [(-12, y, .83), (12, y, .83)], .15, 16)
        k.t("steel", [(13, y, 1.8), (13, y, .83), (12, y, .83)], .15, 16)
        k.cyl("red", .24, .12, 13, y, 1.74, hole=.1)
    for x in range(-12, 14, 3):
        k.b("concrete", .4, 1.3, .7, x, -3.75)
    for x in (-1.6, 1.6):
        k.cyl("yellow", .14, 1.4, x, -5.8)
    k.b("concrete", 3.8, 1.7, .18, 0, -5.3)
    k.t("galv", [(0, -4.1, .83), (0, -5.25, .83), (0, -5.25, 2.2), (0, -6.1, 2.2)], .16, 16)
    k.cyl("red", .27, .14, 0, -6.2, 2.2, "y", hole=.095)


@good("arm", "Marine loading arm", "quay", (5.8, 2.2, 8.6))
def _arm(k):
    k.b("concrete", 5.7, 2.1, .2)
    k.b("steel", 5.3, 1.7, .07, z=.2)
    k.cyl("galv", .4, 3.6, -.4, 0, .27)
    for z in (.27, 3.45):
        k.cyl("yellow", .57, .15, -.4, 0, z)
    joints = [(-1.9, 1.65), (-.4, 3.85), (1.9, 7.95), (2.45, 2.1)]
    for x, z in joints:
        k.cyl("dark", .35, .76, x, -.38, z, "y")
    for a, b in zip(joints, joints[1:]):
        k.t("yellow", [(a[0], 0, a[1]), (b[0], 0, b[1])], .22, 16)
        k.t("galv", [(a[0], -.33, a[1]), (b[0], -.33, b[1])], .045)
    k.b("blue", 1.25, 1.36, 1.3, -1.95, 0, 1.1, .08)
    k.cyl("galv", .34, .15, 2.45, 0, 1.77, hole=.15)


@good("panels", "Solar table", "equipment", (10.4, 2.25, 2.4))
def _panels(k):
    for x in (-4, 0, 4):
        for s in (-1, 1):
            k.b("galv", .11, .11, 1.33 + s * .32, x, s * .64)
        k.beam("galv", (x, -1, .83), (x, 1, 1.83), .09, .09)
    for s in (-1, 1):
        k.b("alu", 10.28, .065, .08, 0, s * .72, 1.36 + s * .36)
    for i in range(10):
        x = (i - 4.5) * 1.03
        for mat, w, h, z in (("alu", 1.01, 2.3, 1.52), ("glass", .974, 2.25, 1.56)):
            k.add(rbox("G", mat, (w, h, .046), (0, 0, 0), .008, 1).moved(_rx(26.565), (x, 0, z)))
        for y in (-.66, -.33, 0, .33, .66):
            k.b("steel", .97, .01, .01, x, y, 1.585 + y / 2)


@good("tunnel", "Growing tunnel", "farm", (10.2, 4.3, 2.95))
def _tunnel(k):
    profile = [(-2, 0), *((-2 * math.cos(a), .8 + 2 * math.sin(a)) for a in np.linspace(0, math.pi, 25)), (2, 0)]
    for x in range(-5, 6, 2):
        k.t("galv", [(x, y, z) for y, z in profile], .045)
    k.t("galv", [(-5, 0, 2.78), (5, 0, 2.78)], .045)
    for y in (-1.88, 1.88):
        k.b("wood", 10, .12, .21, 0, y)
    k.section("film", profile + [(y * .988, z * .99) for y, z in reversed(profile)], 9.98)


@good("goal", "Training goal", "equipment", (1.8, 5.25, 2.2))
def _goal(k):
    k.t("white", [(.7, -2.5, 0), (.7, -2.5, 2), (.7, 2.5, 2), (.7, 2.5, 0)], .055, 12)
    for y in (-2.5, 2.5):
        k.t("white", [(.7, y, 0), (-.8, y, .04), (-.26, y, 2), (.7, y, 2)], .033)
    for z in np.linspace(.05, 2, 14):
        x = -.8 + z * .27
        k.t("poly", [(.7, -2.5, z), (x, -2.5, z), (x, 2.5, z), (.7, 2.5, z)], .009, 4)
    for y in np.linspace(-2.5, 2.5, 32):
        k.t("poly", [(-.8, y, .04), (-.26, y, 2), (.7, y, 2)], .009, 4)


@good("camp_tent", "Family tent", "equipment", (5.4, 4.4, 2.45), seeds=4)
def _camp_tent(k):
    # Three sprung poles, a zip door in the end panel and pegged guy lines.
    cloth = ("tarp_green", "tarp_blue", "orange", "film_green")[k.seed % 4]
    arch = [(1.52*math.cos(a), .1+2.18*math.sin(a)) for a in np.linspace(0, math.pi, 17)]
    k.section(cloth, arch, 3.8)
    k.b("dark", 3.05, 2.95, .11)
    for x in (-1.88, 0, 1.88):
        k.t("alu", [(x, y, z) for y, z in arch], .031)
    for sign in (-1, 1):
        for end in (-1, 1):
            peg = (2.59*end, 2.07*sign, .04)
            k.t("rope", [(1.88*end, 1.07*sign, 1.64), peg], .016)
            k.t("galv", [peg, (peg[0], peg[1], .23)], .025)
    door = [(.94*math.cos(a), .105+1.76*math.sin(a)) for a in np.linspace(0, math.pi, 13)]
    k.section("dark", door, .02, x=1.91)
    k.t("bag", [(1.935, y, z) for y, z in door], .034)


@good("grain_bin", "Grain bin", "farm", (9.5, 9.5, 14.8))
def _grain_bin(k):
    k.cyl("concrete", 4.64, .29, n=48)
    k.cyl("galv", 4.28, 11.6, z=.29, n=48)
    k.add(revolve("G", "alu", [(0, 11.89), (4.48, 11.89), (.6, 14.25), (0, 14.25)], 48, "z"))
    k.cyl("galv", .68, .39, z=14.25)
    for h in np.arange(.5, 11.89, .78):
        k.cyl("steel", 4.31, .06, z=h, n=48, hole=4.26)
    for a in np.linspace(0, math.tau, 24, endpoint=False):
        x, y = math.cos(a), math.sin(a)
        k.t("wall", [(4.28*x, 4.28*y, .27), (4.28*x, 4.28*y, 11.89)], .056)
        k.t("galv", [(4.48*x, 4.48*y, 11.89), (.61*x, .61*y, 14.25)], .036)
    for x in (-.32, .32):
        k.t("galv", [(x, -4.54, .31), (x, -4.54, 12.44)], .042)
    for z in np.arange(.5, 12.1, .32):
        k.t("steel", [(-.32, -4.54, z), (.32, -4.54, z)], .024)


@good("tent", "Festival canopy", "equipment", (4.4, 4.4, 3.8))
def _tent(k):
    for x in (-1.95, 1.95):
        for y in (-1.95, 1.95):
            k.b("concrete", .34, .34, .17, x, y, r=.02)
            k.b("alu", .07, .07, 2.32, x, y)
            k.t("alu", [(x, y, 2.32), (0, 0, 3.65)], .037)
    for s in (-1, 1):
        k.b("paint", 4.12, .03, .23, 0, s * 2.04, 2.1)
        k.b("paint", .03, 4.12, .23, s * 2.04, 0, 2.1)
    base = [(-2.06, -2.06, 2.33), (2.06, -2.06, 2.33), (2.06, 2.06, 2.33), (-2.06, 2.06, 2.33)]
    k.add(part("G", "white", np.array(base + [(0, 0, 3.72)]), np.array([(j, (j + 1) % 4, 4) for j in range(4)])))
    k.b("wood", 3.6, .6, .08, 0, -1.3, .92)
    for x in (-1.6, 1.6):
        k.b("wood2", .1, .5, .92, x, -1.3)


@good("pots", "Stack of fishing pots", "quay", (2.5, 1.1, 1.5))
def _pots(k):
    for x, h in ((-.62, 0), (.62, 0), (0, .69)):
        for y in (-.44, 0, .44):
            k.t("green", [(x + .55 * math.cos(a), y, h + .04 + .65 * math.sin(a)) for a in np.linspace(0, math.pi, 13)], .034)
        for a in np.linspace(0, math.pi, 17):
            k.t("rope", [(x + .55 * math.cos(a), y, h + .04 + .65 * math.sin(a)) for y in (-.45, .45)], .018)
        k.cyl("rope", .19, .28, x, -.46, h + .33, "y", hole=.15)
        k.b("dark", 1.16, .94, .055, x, 0, h)


@good("fish_boxes", "Stacked fish tubs", "quay", (1.25, .85, 1.4), seeds=3)
def _fish(k):
    for n in range(k.seed + 1):
        z = n * .34
        k.b("blue", 1.15, .76, .07, z=z, r=.015)
        for s in (-1, 1):
            k.b("blue", 1.2, .04, .33, 0, s * .37, z, .01)
            k.b("blue", .04, .78, .33, s * .58, 0, z, .01)
            k.b("white", 1.2, .06, .04, 0, s * .37, z + .3)
            k.b("dark", .05, .26, .06, s * .585, 0, z + .19)


@good("hull", "Open boat on stands", "machine", (7.4, 3.3, 3))
def _hull(k):
    stations = [(-3.5, .84, .1), (-2.7, 1, 0), (-1, 1.04, 0), (1, 1, .05), (2.4, .75, .2), (3.2, .38, .45), (3.6, .035, .9)]
    for mat, scale in (("paint", 1), ("wall", .955)):
        v = [(x, w * scale * y, .76 + h + z + (1 - scale)) for x, w, h in stations
             for y, z in ((-1.23, 1.26), (-1, .45), (0, 0), (1, .45), (1.23, 1.26))]
        faces = [(a, a + 1, a + 6, a + 5) for a in range(len(v) - 5) if a % 5 != 4]
        k.add(part("G", mat, np.array(v), tris(np.array(faces))))
    for s in (-1, 1):
        k.t("white", [(x, s * w * 1.21, 2.04 + h) for x, w, h in stations], .06)
    for x in (-2, 0, 1.8):
        k.b("wood2", .46, .52, .76 + max(0, x * .066), x)
        for s in (-1, 1):
            for d in (-.42, .42):
                k.t("blue", [(x + d, 1.47 * s, .03), (x, .88 * s, 1.14)], .047)
            k.b("wood", .4, .24, .12, x, .88 * s, 1.1)
        k.t("steel", [(x, -1.47, .08), (x, 1.47, .08)], .02)


@good("car", "Car for sale or waiting", "machine", (4.65, 1.94, 1.72), seeds=3)
def _car(k):
    back = (-1.95, -1.72, -1.36)[k.seed - 1]
    k.b("dark", 4.45, 1.76, .27, z=.21, r=.12, seg=3)
    k.b("paint", 4.6, 1.8, .68, z=.36, r=.19, seg=4)
    k.side("glass_dark", [(-2, .95), (1.4, .95), (.55, 1.56), (back + .24, 1.56)], -.81, .81)
    k.b("paint", .55 - back, 1.65, .11, back / 2 + .275, 0, 1.5, .049, seg=3)
    k.b("dark", .09, 1.65, .58, -.37, 0, .98)
    for s in (-1, 1):
        for x in (-1.42, 1.42):
            k.cyl("rubber", .34, .235, x, s * .825 - .118, .34, "y", 24, chamfer=.04)
            k.cyl("alu", .21, .03, x, s * .94 - .015, .34, "y", 18, chamfer=.01)
        k.b("lamp", .12, .43, .14, 2.24, s * .54, .72, .04)
        k.b("red", .12, .35, .19, -2.24, s * .55, .68, .04)
        k.b("white", .046, .55, .13, 2.29 * s, 0, .52)
    k.b("dark", .06, .85, .26, 2.286, 0, .59, .025)


# ============================================================================================================= asked by plans and by Blender
FAMILIES = ("steel", "cable", "pipe", "containers", "building", "bulk", "pallets", "machine", "heavy", "plant", "tools", "equipment", "site", "waste", "quay", "crane", "farm", "ground")
COLOURS = {"blue": (.05, .14, .30), "red": (.36, .045, .035), "green": (.04, .17, .08), "grey": (.33, .35, .36), "white": (.68, .68, .65), "orange": (.62, .17, .03),
           "yellow": (.72, .44, .03), "brown": (.17, .07, .035), "teal": (.03, .20, .22), "black": (.03, .03, .035)}


def size(i: str) -> tuple:
    return GOODS[i].size


def draw(i: str, seed: int = 0) -> list:
    """The parts of one; ``seed`` counts round ``Good.seeds``."""
    g = GOODS[i]
    k = K(seed % g.seeds + 1)
    g.draw(k)
    low = min(float(p.V[:, 2].min()) for p in k.out)
    return [p.moved(t=(0, 0, -low)) for p in k.out] if low > 0.003 else k.out


def measured(i: str, seed: int = 0) -> tuple:
    """((x0, y0, z0), (x1, y1, z1)) of the shape itself."""
    ps = draw(i, seed)
    return tuple(np.min([p.V.min(0) for p in ps], 0)), tuple(np.max([p.V.max(0) for p in ps], 0))


# what a thing stands on when one can walk or drive under it: (x, y, long, wide) in its own frame
FEET = {"portal_crane": ((0, -5.0, 9.8, .7), (0, 5.0, 9.8, .7)), "gantry": ((0, -7.0, 3.4, .5), (0, 7.0, 3.4, .5))}


# how high each shape of a thing that is stacked really is, where it is lower than ``size`` says (a test measures them)
TALL = {"tubes_square": (0.414, 0.394, 0.334),
        "kerbs": (0.565, 0.81),
        "pavers": (0.464, 0.624),
        "plywood": (0.551, 0.341, 0.32),
        "insulation": (1.0, 1.305),
        "crate": (1.1, 1.092, 1.092, 1.09, 1.092, 1.09)}


def tall(i: str, seed: int = 0) -> float:
    """Where the next one on top of it stands."""
    h = TALL.get(i)
    return h[seed % len(h)] if h else GOODS[i].size[2]


def feet(i: str) -> tuple:
    return FEET.get(i) or ((0.0, 0.0, GOODS[i].size[0], GOODS[i].size[1]),)
