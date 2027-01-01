"""Pallets, big bags, crates (task 0884k). Every load looks how much bed there is and how much it may weigh, and puts down whole pieces.

Sizes: the Euro pallet 1200 x 800 x 144 mm and the 1200 x 1000 one (EN 13698); an IBC of 1000 litres 1200 x 1000 x 1160 mm; a steel drum of 200 litres
Ø 585 x 880 mm; a big bag about 0.95 x 0.95 x 1.10 m with one tonne (tasks/0884/REF-trailers.md).
"""
from __future__ import annotations

import math

from ..kit import rbox, revolve, tube
from ..loads import box
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Load
from ._goods import ASKS, FILL, GAP, NEEDS, Field, Option, centres, fit, how_many, room

PALLET = .144
# along, across, height with its pallet, tonnes
GOODS = {"cartons": (1.2, .8, 1.62, .45), "sacks": (1.2, .8, 1.16, 1.0), "paving": (1.2, .8, .96, 1.35), "drums": (1.2, 1.2, 1.03, .92), "tanks": (1.2, 1.0, 1.16, 1.07)}


def _rows(v):
    """(rows, side by side, along, across, height, tonnes of one)."""
    a, b, h, t = GOODS[v.goods]
    L, W, _H, _T = room(v)
    best = max(((a, b), (b, a)), key=lambda q: (min(fit(L, q[0]), 1) * fit(W, q[1]) / q[0], q[0]))
    side = max(1, fit(W, best[1]))
    rows = how_many(v, max(1, fit(L, best[0])), t * side)
    if t * side > room(v)[3]:
        side = max(1, min(side, math.floor(room(v)[3] / t)))
    return rows, side, *best, h, t


def pallet(s, d, y, along, across):
    """A wooden pallet, its middle at (d, y): boards on three runners."""
    long, wide = (along, across) if along >= across else (across, along)
    B = (lambda n, a, b, z, r=0: s.box(n, "pallet", (d + a[0], d + a[1]), (y + b[0], y + b[1]), z, r, 0)) if along >= across else (lambda n, a, b, z, r=0: s.box(n, "pallet", (d + b[0], d + b[1]), (y + a[0], y + a[1]), z, r, 0))
    if not s.near:
        return B("PALLET", (-long / 2, long / 2), (-wide / 2, wide / 2), (.02, PALLET))
    for q in (-1, 0, 1):
        m = q * (wide / 2 - .055)
        B("PALLET RUNNER", (-long / 2, long / 2), (m - .05, m + .05), (0, .022))
        for p in (-1, 0, 1):
            c = p * (long / 2 - .0725)
            B("PALLET BLOCK", (c - .0725, c + .0725), (m - .05, m + .05), (.022, .10))
    if s.v.close:
        for p in (-1, 0, 1):
            c = p * (long / 2 - .0725)
            B("PALLET BOARD", (c - .0725, c + .0725), (-wide / 2, wide / 2), (.10, .122))
        n = 5 if wide < .9 else 7
        for k in range(n):
            m = -wide / 2 + .0725 + (wide - .145) * k / (n - 1)
            B("PALLET BOARD", (-long / 2, long / 2), (m - (.0725 if k % 2 == 0 else .05), m + (.0725 if k % 2 == 0 else .05)), (.122, PALLET))
    else:
        B("PALLET TOP", (-long / 2, long / 2), (-wide / 2, wide / 2), (.10, PALLET))


def _stack(s, d, y, a, b, z0, z1, layers, na, nb, mat, r, gap=.004):
    """Layers of blocks with a joint between them; from further away whole layers."""
    h = (z1 - z0) / layers
    if not s.near:
        return s.box("GOODS", mat, (d - a / 2, d + a / 2), (y - b / 2, y + b / 2), (z0, z1), 0, 0)
    for k in range(layers):
        if not s.v.close:
            q = .004 * (k % 2)
            s.box("GOODS", mat, (d - a / 2 + q, d + a / 2 - q), (y - b / 2 + q, y + b / 2 - q), (z0 + k * h, z0 + (k + 1) * h - gap), r, 1)
            continue
        ka, kb = (na, nb) if k % 2 == 0 else (max(1, na - 1), nb)     # (laid in bond)
        for i in range(ka):
            for j in range(kb):
                if 0 < i < ka - 1 and 0 < j < kb - 1 and k < layers - 1:
                    continue                                          # (nobody sees the ones inside)
                s.box("GOODS", mat, (d - a / 2 + a * i / ka + gap / 2, d - a / 2 + a * (i + 1) / ka - gap / 2), (y - b / 2 + b * j / kb + gap / 2, y - b / 2 + b * (j + 1) / kb - gap / 2),
                      (z0 + k * h, z0 + (k + 1) * h - gap), r, 1)


def drum(s, d, y, z, r=.2925, h=.88, mat="drum"):
    prof = [(0, .012), (r - .012, .012), (r - .010, 0), (r, 0), (r, .018), (r - .008, .022)]
    if s.near:
        for q in (.33, .66):
            prof += [(r - .008, h * q - .02), (r, h * q), (r - .008, h * q + .02)]
    prof += [(r - .008, h - .022), (r, h - .018), (r, h), (r - .010, h), (r - .012, h - .012), (0, h - .012)]
    s.add(revolve("DRUM", mat, prof if s.near else [(0, 0), (r, 0), (r, h), (0, h)], s.v.pick(20, 10, 6), "z", 40).moved(t=(s.x(d), y, z)))
    if s.v.close:
        s.add(revolve("DRUM BUNG", "galv", [(0, 0), (.032, 0), (.028, .014), (0, .014)], 10, "z", 40).moved(t=(s.x(d) + r * .7, y, z + h - .013)))


def _ibc(s, d, y, a, b, z0, z1):
    """A tank of a cubic metre in its cage."""
    s.box("IBC TANK", "bag", (d - a / 2 + .03, d + a / 2 - .03), (y - b / 2 + .03, y + b / 2 - .03), (z0 + .01, z1 - .05), .09, 3 if s.v.close else 1)
    if not s.near:
        return
    s.add(revolve("IBC LID", "drum", [(0, 0), (.11, 0), (.11, .035), (0, .035)], s.v.pick(16, 8, 6), "z", 40).moved(t=(s.x(d), y, z1 - .05)))
    r = .009
    rows, posts = (5, 6) if s.v.close else (3, 3)
    x, w = a / 2 - r, b / 2 - r
    for k in range(rows):
        z = z0 + r + (z1 - z0 - .02) * k / (rows - 1) - (.01 if k else 0)
        s.tube("IBC CAGE", "galv", [(d - x, y - w, z), (d + x, y - w, z), (d + x, y + w, z), (d - x, y + w, z)], r, 4, closed=True)
    for k in range(posts):
        q = -1 + 2 * (k + .5) / posts
        for side in (-1, 1):
            s.tube("IBC CAGE", "galv", [(d + q * x, y + side * w, z0), (d + q * x, y + side * w, z1 - .02)], r, 4)
            s.tube("IBC CAGE", "galv", [(d + side * x, y + q * w, z0), (d + side * x, y + q * w, z1 - .02)], r, 4)


def pallets(v):
    s = Bench(v)
    rows, side, a, b, h, _t = _rows(v)
    for k in range(rows):
        d = a / 2 + k * (a + GAP)
        for j, y in enumerate(centres(side, b)):
            pallet(s, d, y, a, b)
            if v.goods == "drums":
                for p in (-1, 1):
                    for q in (-1, 1):
                        drum(s, d + p * .295, y + q * .295, PALLET + .002, mat="drum" if (k * 3 + j) % 4 else "machine")
                continue
            la, lb = a - .02, b - .02
            if v.goods == "tanks":
                _ibc(s, d, y, la, lb, PALLET + .001, h)
            elif v.goods == "sacks":
                _stack(s, d, y, la, lb, PALLET + .001, h, 7, *((3, 2) if a > b else (2, 3)), "bag", .028, .001)
            elif v.goods == "paving":
                _stack(s, d, y, la - .04, lb - .04, PALLET + .001, h, 8, *((5, 3) if a > b else (3, 5)), "trim", 0, .004)
            elif (k * 2 + j) % 5 == 0:                                # (one of five is wrapped in film)
                s.box("FILM", "film", (d - la / 2, d + la / 2), (y - lb / 2, y + lb / 2), (PALLET + .001, h), .03, 2)
            else:
                _stack(s, d, y, la, lb, PALLET + .001, h, 5, *((3, 2) if a > b else (2, 3)), "carton", 0, .003)
    n, w, _h = _size_p(v)
    return s.ready([(0, n, w / 2, 0, h)])


def _size_p(v):
    rows, side, a, b, h, _t = _rows(v)
    return round(rows * (a + GAP) - GAP, 4), round(side * (b + GAP) - GAP, 4), h


def _rows_blocks(v):
    rows, side, a, b, h, _t = _rows(v)
    w = _size_p(v)[1] / 2
    return tuple(box(k * (a + GAP), k * (a + GAP) + a, w, h) for k in range(rows))


# ---- big bags
BAG = (.95, 1.10, 1.0)


def _bags(v):
    a, h, t = BAG
    L, W, _H, T = room(v)
    side = max(1, min(fit(W, a, .04), math.floor(T / t) or 1))
    return how_many(v, max(1, fit(L, a, .04)), t * side), side


def big_bags(v):
    s, (rows, side), (a, h, _t) = Bench(v), _bags(v), BAG

    def belly(V):
        z = (V[:, 2:3] + h / 2) / h
        k = 1 - .10 * abs(2 * z - .9) ** 2.2
        V = V.copy()
        V[:, :2] *= k
        return V
    for k in range(rows):
        for y in centres(side, a, .04):
            d = a / 2 + k * (a + .04)
            s.add(rbox("BIG BAG", "bag", (a, a, h - .12), (s.x(d), y, (h - .12) / 2), .13, s.v.pick(3, 2, 1), taper=belly))
            if s.near:
                s.add(revolve("BAG NECK", "bag", [(.16, -.02), (.10, .05), (.13, .10), (0, .09)], s.v.pick(12, 7, 5), "z", 50).moved(t=(s.x(d), y, h - .13)))
            if s.v.close:
                for p in (-1, 1):
                    for q in (-1, 1):
                        c = .30
                        s.add(tube("BAG LOOP", "drum", [(s.x(d) + p * c, y + q * (c - .09), h - .16), (s.x(d) + p * c, y + q * (c - .05), h - .01), (s.x(d) + p * c, y + q * (c + .03), h - .01), (s.x(d) + p * c, y + q * (c + .07), h - .16)], .012, 5, flat=.35))
    n, w, _ = _size_b(v)
    return s.ready([(0, n, w / 2, 0, h - .1)])


def _size_b(v):
    rows, side = _bags(v)
    return round(rows * (BAG[0] + .04) - .04, 4), round(side * (BAG[0] + .04) - .04, 4), BAG[1]


def _bag_blocks(v):
    rows, side = _bags(v)
    w = _size_b(v)[1] / 2
    top = BAG[1] - .13
    return tuple(_bag_block(k * (BAG[0] + .04), w, top) for k in range(rows))


def _bag_block(d, w, top):
    from ..loads import Block
    return Block(d, d + BAG[0], ((-w, .45), (w, .45), (w, .60), (w - .04, top - .04), (w - .16, top + .10), (.16 - w, top + .10), (.04 - w, top - .04), (-w, .60)))


# ---- crates
CRATES = ((2.4, 2.2, 1.9, 1), (1.5, 1.08, 1.25, 2), (1.2, 2.0, 1.5, 1), (3.0, 1.6, 1.1, 1), (1.0, .75, .9, 3))
CRATE_T = .28                           # tonnes in a cubic metre


def _crates(v) -> list:
    """[(from d, long, wide, high, how many side by side)]"""
    L, W, H, T = room(v)
    out, d, t, k = [], 0.0, 0.0, 0
    L, T = L * {"full": 1, "half": .5, "few": .25}[v.fill], T * {"full": 1, "half": .6, "few": .3}[v.fill]
    while len(out) < 20:
        a, b, h, n = CRATES[k % len(CRATES)]
        k += 1
        n = min(n, fit(W, b, .04))
        if n == 0:
            b, n = min(b, W - .10), 1
        h = min(h, H)
        m = a * b * h * n * CRATE_T
        if d + a > L or t + m > T:
            if out or k > len(CRATES):
                if k > len(CRATES) + len(out) or out:
                    break
            continue
        out.append((round(d, 4), a, b, h, n))
        d, t = d + a + .08, t + m
    return out or [(0.0, .8, min(.8, W - .1), .7, 1)]


def crate(s, d, y, a, b, h):
    s.box("CRATE", "wood", (d, d + a), (y - b / 2, y + b / 2), (.10, h), 0, 0)
    for q in ((.12, a / 2, a - .12) if s.near else (.12, a - .12)):
        s.box("CRATE SKID", "pallet", (d + q - .05, d + q + .05), (y - b / 2, y + b / 2), (0, .10), 0, 0)
    if not s.near:
        return
    t, n = .018, max(1, round(a / 1.1))
    for k in range(n + 1):
        c = d + .05 + (a - .10) * k / n
        for q in (-1, 1):
            s.box("CRATE BATTEN", "pallet", (c - .045, c + .045), (y + q * b / 2, y + q * (b / 2 + t)), (.10, h), 0, 0)
        s.box("CRATE BATTEN", "pallet", (c - .045, c + .045), (y - b / 2, y + b / 2), (h, h + t), 0, 0)
    for z in (.145, h - .045):
        for q in (-1, 1):
            s.box("CRATE BATTEN", "pallet", (d, d + a), (y + q * (b / 2 + t), y + q * (b / 2 + 2 * t)), (z - .045, z + .045), 0, 0)
        for e, w in ((d, -1), (d + a, 1)):
            s.box("CRATE BATTEN", "pallet", (e, e + w * t), (y - b / 2, y + b / 2), (z - .045, z + .045), 0, 0)
    if s.v.close:
        m = max(2, round((h - .1) / .14))
        for k in range(1, m):
            z = .10 + (h - .10) * k / m
            for q in (-1, 1):
                s.box("CRATE JOINT", "dark", (d, d + a), (y + q * b / 2, y + q * (b / 2 + .0008)), (z - .002, z + .002), 0, 0)
            for e, w in ((d, -1), (d + a, 1)):
                s.box("CRATE JOINT", "dark", (e, e + w * .0008), (y - b / 2, y + b / 2), (z - .002, z + .002), 0, 0)


def crates(v):
    s = Bench(v)
    for d, a, b, h, n in _crates(v):
        for y in centres(n, b, .04):
            crate(s, d, y, a, b - .072, h - .018)
    return s.ready([(d, d + a, (n * (b + .04) - .04) / 2, 0, h) for d, a, b, h, n in _crates(v)])


def _size_c(v):
    c = _crates(v)
    return round(c[-1][0] + c[-1][1], 4), round(max(n * (b + .04) - .04 for _d, _a, b, _h, n in c), 4), max(h for *_q, h, _n in c)


MODULES = (
    Load("pallets", "Pallets", pallets, weight=3, asks=ASKS, fields=(Field("goods", "On the pallets", (Option("cartons", "Cartons", 4), Option("sacks", "Sacks", 2), Option("paving", "Paving blocks", 2), Option("drums", "Drums", 2), Option("tanks", "Tanks of 1000 l", 2))), FILL),
         size=_size_p, needs=NEEDS, mass=lambda v: _rows(v)[0] * _rows(v)[1] * _rows(v)[5], blocks=_rows_blocks),
    Load("big_bags", "Big bags", big_bags, weight=1.5, asks=ASKS, fields=(FILL,), size=_size_b, needs=NEEDS, mass=lambda v: _bags(v)[0] * _bags(v)[1] * BAG[2], blocks=_bag_blocks),
    Load("crates", "Crates", crates, weight=2, asks=ASKS, fields=(FILL,), size=_size_c, needs=NEEDS, mass=lambda v: sum(a * b * h * n * CRATE_T for _d, a, b, h, n in _crates(v)),
         blocks=lambda v: tuple(box(d, d + a, (n * (b + .04) - .04) / 2, h) for d, a, b, h, n in _crates(v))),
)
