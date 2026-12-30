"""What she carries on deck (task 0890a): containers, project cargo, a big block, wind turbine parts, cars. More deck = more of them."""
import math

import numpy as np

from .. import fit as F, ship_kit as K
from ...vehicles.kit import rbox, revolve, tube
from ..model import Model
from ..ship_frame import Load, Number

G = "Load"
TONES = ("box", "red", "orange", "white", "band", "gear")


def _pick(*k) -> float:
    """0 … 1, the same for the same numbers on every machine."""
    x = 2166136261
    for i in k:
        x = ((x ^ (int(i) + 7919)) * 16777619) & 0xffffffff
    x ^= x >> 15
    return ((x * 2246822519) & 0xffffffff) / 4294967296


def _ceiling(v, x):
    """How high cargo may stand at x so that the bridge sees the water (SOLAS V/22)."""
    if not v.eye or x <= v.eye[0]:
        return 1e9
    ex, ez, bow = v.eye
    far = bow + min(500.0, 2 * v.length)
    return ez - (ez + v.tall) * (x - ex) / max(1e-6, far - ex)


def _stacks(v):
    """[(x, rows, tiers)] of the bays."""
    n, rows = int((v.bed + .8) / 14.4), int((v.wide + .005) / 2.5)
    if n < 1:
        n = 1 if v.bed >= 12.2 else 0
    out = []
    for k in range(n):
        x = (k + .5) * 14.4 - n * 14.4 / 2 if n > 1 or v.bed >= 14.4 else 0.0
        t = min(int(v.tiers), int(min(_ceiling(v, x + 6.1), v.up) / 2.62))
        if t > 0:
            out.append((x, rows, t))
    return out


def _heap(v):
    got = {}
    for b, (x, rows, t) in enumerate(_stacks(v)):
        for r in range(rows):
            m = t - (1 if _pick(b, r, 3) < .22 and t > 1 else 0) - (1 if _pick(b, r, 5) < .06 and t > 2 else 0)
            for q in range(m):
                if K.light() and 0 < r < rows - 1 and q < m - 1 and 0 < b < len(_stacks(v)) - 1:
                    continue                                           # hidden inside the stack
                got.setdefault(TONES[int(_pick(b, r, q) * len(TONES))], []).append((x, (r - (rows - 1) / 2) * 2.5, 2.62 * q, 0.0))
    return got


def _containers(v):
    return Model([], many=[("container", {"long": 12.19, "tone": t}, P) for t, P in sorted(_heap(v).items())])


def _box_size(v):
    S = _stacks(v)
    if not S:
        return 0.0, 0.0, 0.0
    e = max(abs(x) for x, *_ in S) + 6.1
    return 2 * e, S[0][1] * 2.5, max(t for *_, t in S) * 2.62


CONTAINERS = Load("containers", "Containers", _containers, asks=("bed", "wide", "eye", "tall", "length", "up"), size=_box_size, mass=lambda v: 11.0 * sum(r * t for _x, r, t in _stacks(v)), high=lambda v: .45 * _box_size(v)[2], far="band", ships=(50, 500),
                  rooms=lambda v: tuple((x - 6.1, x + 6.1, -r * 1.25, r * 1.25, 0, t * 2.62) for x, r, t in _stacks(v)),
                  fields=(Number("tiers", "Containers on top of each other", 1, 11, 1, "", True, G),), auto={"tiers": lambda f: float(np.clip(round(f["beam"] / 6.2), 1, 9))})


# ------------------------------------------------------------------------------------------------- project cargo
def _crates(v):
    """[(x, y, length, breadth, height, kind)]: rows of heavy pieces on their beams."""
    out, x, k = [], -v.bed / 2 + .5, 0
    while x < v.bed / 2 - 5 and k < 40:
        l = 4.5 + 7 * _pick(k, 1)
        l = min(l, v.bed / 2 - .5 - x)
        if l < 4:
            break
        n = max(1, int(v.wide / 6.5))
        a = v.wide / n
        for q in range(n):
            if _pick(k, q, 9) < v.fill:
                h = min(v.up - .3, 1.8 + 2.6 * _pick(k, q, 2))
                out.append((x + l / 2, (q + .5) * a - v.wide / 2, l, min(a - 1.2, 2.4 + 2.2 * _pick(k, q, 4)), h, int(_pick(k, q, 7) * 3)))
        x += l + 1.2
        k += 1
    return out


def _cargo(v):
    parts = []
    for x, y, l, w, h, kind in _crates(v):
        parts += [K.slab("CARGO BEAM", "gear", x + s * l * .32 - .15, x + s * l * .32 + .15, y - w / 2, y + w / 2, 0, .3, 0) for s in (-1, 1)]
        if kind == 0:
            parts.append(K.slab("CARGO", "canvas", x - l / 2, x + l / 2, y - w / 2, y + w / 2, .3, .3 + h, .15, seg=2))
        elif kind == 1:                                                # a vessel lying on saddles
            r = min(w, h) / 2
            parts.append(F.outward(revolve("CARGO TANK", "white", [(0, -l / 2), (.6 * r, -l / 2 + .15 * r), (r, -l / 2 + .5 * r), (r, l / 2 - .5 * r), (.6 * r, l / 2 - .15 * r), (0, l / 2)], 10 if K.light() else 26, "x", 40)).moved(t=(x, y, .3 + r)))
            parts += [K.slab("SADDLE", "gear", x + s * l * .32 - .12, x + s * l * .32 + .12, y - .7 * r, y + .7 * r, .3, .3 + .34 * r, 0) for s in (-1, 1)]
        else:
            parts += [K.slab("CARGO", "box", x - l / 2, x + l / 2, y - w / 2, y + w / 2, .3, .3 + .72 * h, .05), K.slab("CARGO", "gear", x - l * .3, x + l * .3, y - w * .3, y + w * .3, .3 + .72 * h, .3 + h, .05)]
        if not K.light():
            parts += [tube("LASHING", "steel", [(x + s * l / 2, y + t * w / 2, .25 * h + .3), (x + s * (l / 2 + .4), y + t * (w / 2 + .35), .02)], .02, 4) for s in (-1, 1) for t in (-1, 1)]
    return Model(parts)


CARGO = Load("cargo", "Heavy pieces", _cargo, asks=("bed", "wide", "up"), size=lambda v: (v.bed, v.wide, min(4.8, v.up)), mass=lambda v: .55 * sum(l * w * h for _x, _y, l, w, h, _k in _crates(v)), high=lambda v: 1.5, far="band", ships=(20, 400),
             fields=(Number("fill", "How full", .1, 1, .05, "", True, G),), auto={"fill": lambda f: .7})


# ------------------------------------------------------------------------------------------------- one big block
def _block_size(v):
    return min(v.long, v.bed), min(v.across, 1.4 * v.wide), v.high


def _block(v):
    """A piece of a plant: floors between columns, tanks and boxes in it."""
    l, w, h = _block_size(v)
    n, parts = max(2, round(h / 7)), []
    X, Y = np.linspace(-l / 2 + .6, l / 2 - .6, max(2, round(l / 9) + 1)), np.linspace(-w / 2 + .6, w / 2 - .6, max(2, round(w / 9) + 1))
    b = min(w / 2, v.wide / 2)
    parts += [K.slab("GRILLAGE", "gear", x - .5, x + .5, -b, b, 0, 1.2, .03) for x in X]
    z = np.linspace(1.6, h, n)
    for q in z:
        parts.append(K.slab("FLOOR", "deck", -l / 2, l / 2, -w / 2, w / 2, q - .5, q, 0))
    for x in X:
        for y in Y:
            if abs(x) > l / 2 - 1 or abs(y) > w / 2 - 1:
                parts.append(K.slab("COLUMN", "yellow", x - .4, x + .4, y - .4, y + .4, 1.2, h - .25, 0))
    if not K.light():
        for a, c in zip(z, z[1:]):
            for y in (Y[0], Y[-1]):
                parts += [tube("BRACE", "yellow", [(p, y, a), (q, y, c - .5)] if k % 2 else [(p, y, c - .5), (q, y, a)], .22, 7) for k, (p, q) in enumerate(zip(X, X[1:]))]
    for k, a in enumerate(z[:-1]):
        d = z[k + 1] - a - 1.0
        for j in range(max(1, int(l / 11))):
            x = -l / 2 + 5 + j * 10.5
            if x > l / 2 - 3:
                continue
            q = _pick(k, j)
            if q < .4:
                r = min(.4 * d, .2 * w)
                parts.append(F.outward(revolve("TANK", "white", [(0, -4), (r * .7, -3.8), (r, -3), (r, 3), (r * .7, 3.8), (0, 4)], 10 if K.light() else 26, "x", 40)).moved(t=(x, (q - .2) * w * .9, a + r)))
                parts += [K.slab("SADDLE", "gear", x + s * .55 * r * 1.5 - .2, x + s * .55 * r * 1.5 + .2, (q - .2) * w * .9 - .7 * r, (q - .2) * w * .9 + .7 * r, a, a + .34 * r, 0) for s in (-1, 1)]
            else:
                parts.append(K.slab("PLANT", "house" if q < .7 else "box", x - 3.2, x + 3.2, -w * .3, w * .3 * q, a, a + .8 * d, .05))
    many = [] if K.light() else [g for q in z[1:] for s in (-1, 1) for g in K.guard([(-l / 2, s * (w / 2 - .1), q), (l / 2, s * (w / 2 - .1), q)])]
    return Model(parts, many=K.gather(many))


BLOCK = Load("block", "Part of a plant, in one piece", _block, asks=("bed", "wide"), weight=.5, ships=(110, 400), size=lambda v: (_block_size(v)[0], min(_block_size(v)[1], v.wide), v.high + 1.2), far="yellow", mass=lambda v: .10 * v.long * v.across * v.high,
             rooms=lambda v: ((-_block_size(v)[0] / 2, _block_size(v)[0] / 2, -min(_block_size(v)[1], v.wide) / 2, min(_block_size(v)[1], v.wide) / 2, 0, 1.2), (-_block_size(v)[0] / 2 - .1, _block_size(v)[0] / 2 + .1, -_block_size(v)[1] / 2 - .1, _block_size(v)[1] / 2 + .1, 1.05, v.high + 1.15)),
             high=lambda v: .45 * v.high, fields=(Number("long", "Length", 10, 150, .5, "m", True, G), Number("across", "Breadth", 8, 80, .5, "m", True, G), Number("high", "Height", 6, 60, .5, "m", True, G)),
             auto={"long": lambda f: .62 * f["bed"], "across": lambda f: .95 * f["wide"], "high": lambda f: float(np.clip(.55 * f["beam"], 10, 32))})


# ------------------------------------------------------------------------------------------------- wind turbine parts
def _wind(v):
    n, a = _rows(v)
    parts = []
    k = 12 if K.light() else 32
    r, h = 3.0, _tower(v)
    for i in range(n):
        x = v.bed / 2 - 4.2 - 8.0 * i
        parts += [F.cyl("TOWER", "white", (x, 0, .5), (x, 0, h), r, k, r2=r * .72), F.cyl("TOWER FOOT", "gear", (x, 0, 0), (x, 0, .5), r * 1.15, k), F.cyl("TOWER HEAD", "gear", (x, 0, h), (x, 0, h + .3), r * .78, k)]
    L = _blade(v, n)
    if L > 15:                                                         # blades lying one over the other in their racks
        x0 = -v.bed / 2 + .8
        t = np.linspace(0, 1, 7 if K.light() else 22)
        for q in range(3):
            z = 1.6 + 2.5 * q
            c = np.interp(t, [0, .05, .22, 1], [1.5, 1.5, 2.4, .35]) / 2
            d = np.interp(t, [0, .05, .22, 1], [1.5, 1.4, .8, .12]) / 2
            m = 8 if K.light() else 18
            g = np.arange(m) / m * 2 * math.pi
            V = np.concatenate([np.column_stack([np.full(m, x0 + L * s), .9 * b * np.cos(g), z + e * np.sin(g)]) for s, b, e in zip(t, c, d)])
            I, J = np.arange(m), (np.arange(m) + 1) % m
            T = [np.stack([a0 + I, a0 + J, a0 + m + J], 1) for a0 in range(0, (len(t) - 1) * m, m)] + [np.stack([a0 + I, a0 + m + J, a0 + m + I], 1) for a0 in range(0, (len(t) - 1) * m, m)]
            e = (len(t) - 1) * m
            T += [np.stack([np.zeros(m - 2, int), J[1:-1], I[1:-1]], 1), np.stack([np.full(m - 2, e), e + I[1:-1], e + J[1:-1]], 1)]
            parts.append(F.outward(K.part("BLADE", "white", V, np.concatenate(T), 40)))
        for x in (x0 + .12 * L, x0 + .7 * L):
            low = float(np.interp((x - x0) / L, [0, .05, .22, 1], [1.5, 1.4, .8, .12])) / 2      # each blade lies on its bar
            parts += [K.slab("RACK", "yellow", x - .2, x + .2, *sorted((s * 1.5, s * 1.8)), 0, 8.4, 0) for s in (-1, 1)] + [K.slab("RACK", "yellow", x - .2, x + .2, -1.8, 1.8, z - .25, z, 0) for z in (1.62 - low, 4.12 - low, 6.62 - low, 8.15)]
    return Model(parts)


def _rows(v):
    return int(min(v.towers, max(1, (v.bed - 1) // 8))), 0


def _tower(v):
    return min(v.high, v.up - 1.0)


def _blade(v, n):
    return min(110.0, v.bed - 8.0 * n - 2.5)


WIND = Load("wind", "Wind turbine parts", _wind, asks=("bed", "wide", "up"), weight=.4, ships=(70, 300), size=lambda v: (v.bed if _tower(v) > 8 else 0.0, 7.0, max(_tower(v) + .3, 8.4)), far="white", mass=lambda v: 260 * _rows(v)[0] + 60,
            high=lambda v: .4 * _tower(v), rooms=lambda v: ((v.bed / 2 - 8.0 * _rows(v)[0], v.bed / 2, -3.5, 3.5, 0, _tower(v) + .3), (-v.bed / 2, v.bed / 2 - 8.0 * _rows(v)[0] - .5, -1.85, 1.85, 0, 8.4)),
            fields=(Number("towers", "Towers", 1, 8, 1, "", True, G), Number("high", "Height of a tower", 15, 120, 1, "m", True, G)), auto={"towers": lambda f: float(np.clip(int(f["bed"] / 26), 1, 5)), "high": lambda f: float(np.clip(.45 * f["length"], 20, 80))})


# ------------------------------------------------------------------------------------------------- cars
def _cars(v):
    nx, ny = int(v.bed / 5.0), int(v.wide / 2.3)
    got = {}
    for i in range(nx):
        for j in range(ny):
            if _pick(i, j, 1) < v.fill:
                got.setdefault(("white", "black", "box", "red", "band", "gear")[int(_pick(i, j) * 6)], []).append(((i + .5) * 5 - nx * 2.5, (j + .5) * 2.3 - ny * 1.15, 0, 0.0))
    return Model([], many=[("car", {"tone": t if t in TONES else "house"}, P) for t, P in sorted(got.items())])


CARS = Load("cars", "Cars in rows", _cars, asks=("bed", "wide"), weight=.2, ships=(30, 300), size=lambda v: (int(v.bed / 5) * 5.0, int(v.wide / 2.3) * 2.3, 1.5), mass=lambda v: 1.6 * int(v.bed / 5) * int(v.wide / 2.3) * v.fill, far="band",
            fields=(Number("fill", "How full", .1, 1, .05, "", True, G),), auto={"fill": lambda f: .8})
MODULES = (CONTAINERS, CARGO, BLOCK, WIND, CARS)
