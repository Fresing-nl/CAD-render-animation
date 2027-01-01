"""What covers the main deck between house and bow (task 0890a): nothing, hatches, cells for containers, pipes, gas tanks, a box for cars."""
import math

import numpy as np

from .. import fit as F, ship_kit as K
from ...vehicles.kit import rbox, revolve, tube
from ..model import Model, Move
from ..ship_frame import Deck, Field, Number, Option

G = "Deck"


def _open(v):
    l, w = v.bed / 2, v.wide / 2
    parts = [K.slab("DECK COVER", "deck", -l, l, -w, w, .0, .06, 0)]
    many = []
    if not K.light():
        nx, ny = max(1, int(v.bed / 6)), max(1, int(v.wide / 6))
        many.append(("lash", {}, [(x, y, .06, 0.0) for x in (np.arange(nx) + .5) / nx * v.bed - l for y in (np.arange(ny) + .5) / ny * v.wide - w]))
        parts += [K.slab("DECK LINE", "yellow", -l, l, s * w - .1, s * w + .1, .06, .07, 0) for s in (-1, 1)]
    if v.kind == "rails":
        n = max(2, int(v.wide / 5))
        parts += [K.slab("SKID RAIL", "gear", -l, l, y - .35, y + .35, .05, .35, .03) for y in np.linspace(-w * .8, w * .8, n)]
    return Model(parts, many=many)


OPEN = Deck("open", "Open deck", _open, asks=("bed", "wide"), fields=(Field("kind", "Surface", (Option("plain", "Plain"), Option("rails", "With skid rails", .3)), True, G),), least=4, centred=False,
            size=lambda v: (v.bed, v.wide, .35 if v.kind == "rails" else .06), floor=lambda v: (-v.bed / 2, v.bed / 2, v.wide / 2, .35 if v.kind == "rails" else .06), mass=lambda v: .02 * v.bed * v.wide,
            posts=lambda v: tuple((k + .5) / n * v.bed - v.bed / 2 for n in (max(1, int(v.bed / 25)),) for k in range(n)))


# ------------------------------------------------------------------------------------------------- hatches
def _holds(v):
    """[(from, to)] of the hatches: a longer ship has more of them."""
    n = int(v.holds)
    a = v.bed / n
    gap = min(.28 * a, v.gap)
    return [(-v.bed / 2 + k * a + gap / 2, -v.bed / 2 + (k + 1) * a - gap / 2) for k in range(n)]


def _posts(v):
    H = _holds(v)
    return tuple((b[0] + a[1]) / 2 for a, b in zip(H, H[1:]) if b[0] - a[1] > 1.5)


OPENS = 86.0                                                           # degrees a folding cover stands up


def _covers(v, k, x0, x1, parts, moves) -> None:
    """The covers of hatch ``k`` as parts that move (task 0890f): ``hatch_<k>_…``. Two roll to the sides as far as her deck is wide; panels fold up in
    pairs at both ends of the hatch, each pair back to back."""
    w, h = v.across / 2, v.high
    if v.cover == "side":
        for s, side in ((-1, "s"), (1, "p")):
            n = f"hatch_{k + 1}_{side}"
            a, b = sorted((s * .04, s * (w + .15)))
            parts.append(K.slab("HATCH COVER", "gear", x0 - .12, x1 + .12, a, b, h, h + .9, .05).moved(node=n))
            moves[n] = Move((x0, s * w, h), (0, s, 0), "slide", 0, round(max(min(w - .1, v.wide / 2 - w - .3), .3), 2), title=f"Hatch {k + 1}: {'port' if s > 0 else 'starboard'} cover")
        return
    n = max(1, round((x1 - x0) / 7.0))
    t = np.linspace(x0 - .1, x1 + .1, n + 1)
    first = 2 * math.ceil(n / 4) if n > 1 else 1
    for end, run in (("a", range(first)), ("f", range(n - 1, first - 1, -1))):
        on, way = "body", 1 if end == "a" else -1
        for i, q in enumerate(run):
            a, b = t[q], t[q + 1]
            node = f"hatch_{k + 1}_{end}{i + 1}"
            mine = [K.slab("HATCH COVER", "gear", a + .03, b - .03, -w - .12, w + .12, h, h + .55, .04)]
            if not K.light():
                mine += [K.slab("COVER RIB", "gear", a + .25, b - .25, y - .05, y + .05, h + .55, h + .62, 0) for y in np.linspace(-w * .8, w * .8, 4)]
            parts += [m.moved(node=node) for m in mine]
            up = i % 2 == 0                                            # up from the frame, then back down behind it; the hinge on the side that closes
            moves[node] = Move((a if way > 0 else b, 0, h if i == 0 or not up else h + .62), (0, -way if up else way, 0), "turn", 0, OPENS if i == 0 else 2 * OPENS, on=on, title=f"Hatch {k + 1}: panel {q + 1}")
            on = node


def _hatches(v):
    w, h, parts, many, moves = v.across / 2, v.high, [], [], {}
    for k, (x0, x1) in enumerate(_holds(v)):
        parts += [K.slab("COAMING", "gear", x0, x1, *sorted((s * w, s * (w - .35))), 0, h, .03) for s in (-1, 1)]                          # a frame, with the dark of the hold in it
        parts += [K.slab("COAMING", "gear", *q, -w + .3, w - .3, 0, h, .03) for q in ((x0, x0 + .35), (x1 - .35, x1))]
        parts.append(K.slab("HOLD", "black", x0 + .3, x1 - .3, -w + .3, w - .3, .02, .07, 0))
        _covers(v, k, x0, x1, parts, moves)
        if not K.light():
            m = max(2, int((x1 - x0) / 2.4))
            many.append(("rib", {"high": round(h, 1), "tone": "gear"}, [(x, s * w, 0, s * math.pi / 2) for x in np.linspace(x0 + .3, x1 - .3, m) for s in (-1, 1)]))
            if v.cover == "side":
                parts += [K.slab("COVER RAIL", "gear", x, x + .18, *sorted((s * w, s * (w + min(1.6, .25 * w)))), h - .25, h - .05, 0) for x in (x0, x1 - .18) for s in (-1, 1)]
    if not K.light():
        P = [(x, s * (w - 1.2), 0, 0.0) for x in _posts(v) for s in (-1, 1)]
        if P:
            many.append(("fan", {"wide": 1.1, "high": 2.0}, P))
    return Model(parts, many=K.gather(many), moves=moves)


def _top(v):
    return v.high + (.9 if v.cover == "side" else .62)


def _hatch_rooms(v):
    w, out = v.across / 2, []
    for a, b in _holds(v):
        out.append((a - .15, b + .15, -w - .2, w + .2, 0, _top(v)))
        if v.cover == "side":                                          # the rails they roll out on
            out += [(x, x + .2, -w - min(1.6, .25 * w), w + min(1.6, .25 * w), _top(v) - 1.2, _top(v) - .9) for x in (a, b - .2)]
    return tuple(out)


HATCHES = Deck("hatches", "Hatches", _hatches, version=2, asks=("bed", "wide"), least=10, size=lambda v: (v.bed, min(v.wide, v.across + (.4 if v.cover == "lift" else min(3.2, .5 * v.across))), _top(v)), posts=_posts,
               rooms=_hatch_rooms,
               floor=lambda v: (_holds(v)[0][0], _holds(v)[-1][1], v.across / 2, _top(v)), mass=lambda v: .25 * v.bed * v.across * .8, fields=(
                   Number("holds", "Hatches", 1, 12, 1, "", True, G), Number("across", "Breadth", 3, 56, .1, "m", True, G), Number("high", "Height of the frames", .6, 5, .1, "m", True, G), Number("gap", "Between two", 1, 14, .1, "m", True, G),
                   Field("cover", "Covers", (Option("lift", "Panels"), Option("side", "Roll to the sides", .6)), True, G)),
               auto={"holds": lambda f: max(1, round(f["bed"] / 27)), "across": lambda f: .66 * f["wide"], "high": lambda f: float(np.clip(.012 * f["length"], .9, 2.6)), "gap": lambda f: float(np.clip(.03 * f["length"], 1.6, 8))})


# ------------------------------------------------------------------------------------------------- cells
BAY = 14.4                                                             # m from bay to bay: a container of 40 feet and the bridge to lash it from


def _bays(v):
    n = max(1, int((v.bed + .8) / BAY))
    return [(k + .5) * BAY - n * BAY / 2 for k in range(n)]


def _cells(v):
    w, parts, many = v.wide / 2, [], []
    for x in _bays(v):
        parts.append(K.slab("COAMING", "gear", x - 6.25, x + 6.25, -w + .6, w - .6, 0, v.high, .03))
        k = max(1, round(v.wide / 13))
        y = np.linspace(-w + .5, w - .5, k + 1)
        parts += [K.slab("HATCH COVER", "gear", x - 6.3, x + 6.3, a + .03, b - .03, v.high, v.high + .6, .04) for a, b in zip(y, y[1:])]
    top = v.high + .6 + 2.6 * v.bridges
    if v.bridges:
        for x in [q + BAY / 2 for q in _bays(v)[:-1]]:                 # the bridges between them
            n = max(3, int(v.wide / 7.5) + 1)
            for y in np.linspace(-w + .15, w - .15, n):
                parts += [K.slab("LASHING BRIDGE", "house", x + a - .12, x + a + .12, y - .15, y + .15, 0, top, 0) for a in (-.42, .42)]
            for q in range(int(v.bridges) + 1):
                z = v.high + .6 + 2.6 * q
                parts.append(K.slab("LASHING BRIDGE", "house", x - .55, x + .55, -w, w, z - .15, z, 0))
                many += K.guard([(x - .5, -w, z), (x - .5, w, z)]) + K.guard([(x + .5, -w, z), (x + .5, w, z)]) if q else []
    return Model(parts, many=K.gather(many))


CELLS = Deck("cells", "Cells for containers", _cells, asks=("bed", "wide"), weight=.4, least=BAY, ships=(100, 500), size=lambda v: (v.bed, v.wide, v.high + .6 + 2.6 * v.bridges),
             rooms=lambda v: ((-v.bed / 2, v.bed / 2, -v.wide / 2, v.wide / 2, 0, v.high + .6), *((x + BAY / 2 - .7, x + BAY / 2 + .7, -v.wide / 2, v.wide / 2, 0, v.high + .6 + 2.6 * v.bridges) for x in _bays(v)[:-1] if v.bridges)), floor=lambda v: (-v.bed / 2, v.bed / 2, v.wide / 2, v.high + .6), mass=lambda v: .3 * v.bed * v.wide,
             posts=lambda v: () if v.bridges else tuple(x + BAY / 2 for x in _bays(v)[:-1]),
             fields=(Number("bridges", "Lashing bridges, floors", 0, 4, 1, "", True, G), Number("high", "Height of the frames", .8, 5, .1, "m", True, G)),
             auto={"bridges": lambda f: min(4, max(0, round(f["length"] / 120 - .8))), "high": lambda f: float(np.clip(.007 * f["length"], 1.2, 2.4))})


# ------------------------------------------------------------------------------------------------- pipes and tanks
def _tanks(v):
    l, w, parts, many = v.bed / 2, v.wide / 2, [], []
    n = int(v.lines)
    for k in range(n):
        y, r = (k - (n - 1) / 2) * 1.1, .32 if k % 3 else .22
        parts.append(tube("CARGO PIPE", "steel" if k % 2 else "gear", [(-l, y, 1.0), (l, y, 1.0)], r, 6 if K.light() else 14))
    if not K.light():
        for x in np.arange(-l + 2, l - 1, 6.0):
            parts.append(K.slab("PIPE SUPPORT", "gear", x - .06, x + .06, -n * .6, n * .6, 0, .68, 0))
    # the manifold amidships: pipes to both sides, drip trays, a hose crane
    for k in range(4):
        x = (k - 1.5) * 1.8
        parts.append(tube("MANIFOLD", "steel", [(x, -w + 1.6, 1.5), (x, w - 1.6, 1.5)], .26, 6 if K.light() else 14))
        parts += [F.cyl("MANIFOLD FLANGE", "gear", (x, s * (w - 1.7), 1.5), (x, s * (w - 1.45), 1.5), .42, 8 if K.light() else 20) for s in (-1, 1)]
    for s in (-1, 1):
        parts.append(K.slab("DRIP TRAY", "gear", -4.5, 4.5, *sorted((s * (w - 3.4), s * (w - .8))), .1, .45, .03))
    # the walk over the pipes
    parts.append(K.slab("WALK", "deck", -l, l, n * .55 + .4, n * .55 + 1.5, 2.2, 2.3, 0))
    y0 = n * .55 + .4
    many += K.guard([(-l, y0, 2.3), (l, y0, 2.3)]) + K.guard([(-l, y0 + 1.1, 2.3), (l, y0 + 1.1, 2.3)])
    if not K.light():
        parts += [K.slab("WALK POST", "gear", x - .08, x + .08, y0 + .4, y0 + .7, 0, 2.2, 0) for x in np.arange(-l + 3, l, 9.0)]
        many.append(("fan", {"wide": .6, "high": 1.6}, [(x, s * w * .62, 0, 0.0) for x in np.arange(-l + 8, l - 4, 16.0) if abs(x) > 7 for s in (-1, 1)]))
    return Model(parts, many=K.gather(many))


TANKS = Deck("tanks", "Tanker: pipes and manifolds", _tanks, asks=("bed", "wide"), weight=.4, least=20, ships=(60, 500), size=lambda v: (v.bed, v.wide, 3.4), floor=lambda v: None, mass=lambda v: .06 * v.bed * v.wide, posts=lambda v: (-8.0,) if v.bed > 40 else (),
             rooms=lambda v: ((-v.bed / 2, v.bed / 2, -v.lines * .6 - .2, v.lines * .55 + 1.6, 0, 3.4), (-4.6, 4.6, -v.wide / 2 + .5, v.wide / 2 - .5, 0, 2.0)),
             fields=(Number("lines", "Pipes", 2, 14, 1, "", True, G),), auto={"lines": lambda f: float(np.clip(round(f["beam"] / 6), 3, 12))})


def _domes(v):
    parts, many = [], []
    n, r = int(v.tanks), v.across / 2
    a = v.bed / n
    k = 14 if K.light() else 40
    for q in range(n):
        x = (q + .5) * a - v.bed / 2
        if v.kind == "balls":                                          # the upper half of a ball tank under its cover
            t = np.linspace(0, math.pi / 2, 4 if K.light() else 12)
            parts.append(F.outward(revolve("TANK", "white", [(0, 0), (r, 0), (r, .35 * r), *[(r * math.cos(b), .35 * r + r * math.sin(b)) for b in t[1:-1]], (0, 1.35 * r)], k, "z", 35)).moved(t=(x, 0, 0)))
            parts += [F.cyl("TANK HEAD", "gear", (x, 0, 1.35 * r - .2), (x, 0, 1.35 * r + 1.6), .09 * r + .5, k // 2)]
        else:                                                          # a trunk with sloping shoulders
            h, l = .28 * r, a / 2 - .7
            parts.append(K.side("TANK", "deck", [(x - l, 0), (x + l, 0), (x + l, h), (x - l, h)], -r * .72, r * .72))
            parts += [K.part("TANK SHOULDER", "deck", *_wedge(x - l, x + l, s * r * .72, s * r, h), 25) for s in (-1, 1)]
            parts += [F.cyl("TANK HEAD", "white", (x + d, 0, h), (x + d, 0, h + 2.2), .9, k // 2) for d in (-l * .3, l * .3)]
    y, z = 1.6, _tank(v) + .8
    parts.append(K.slab("WALK", "gear", -v.bed / 2, v.bed / 2, y, y + 1.4, z, z + .12, 0))
    many += K.guard([(-v.bed / 2, y, z + .12), (v.bed / 2, y, z + .12)]) + K.guard([(-v.bed / 2, y + 1.4, z + .12), (v.bed / 2, y + 1.4, z + .12)])
    parts += [tube("GAS PIPE", "steel", [(-v.bed / 2, y - .5 - .55 * q, z + .3), (v.bed / 2, y - .5 - .55 * q, z + .3)], .2, 6 if K.light() else 12) for q in range(3)]
    for x in np.linspace(-v.bed / 2 + .4, v.bed / 2 - .4, n + 1):
        parts += [tube("WALK LEG", "gear", [(x, s * 3.2, 0), (x, 1.2 + s * .8, z)], .16, 5 if K.light() else 8) for s in (-1, 1)]
    return Model(parts, many=K.gather(many))


def _wedge(x0, x1, y0, y1, h):
    V = np.array([(x, y, z) for x in (x0, x1) for y, z in ((y0, 0), (y1, 0), (y0, h))], float)
    T = np.array([(0, 1, 2), (3, 5, 4), (0, 3, 4), (0, 4, 1), (1, 4, 5), (1, 5, 2), (2, 5, 3), (2, 3, 0)])
    vol = np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum()
    return V, T if vol > 0 else T[:, ::-1]


def _tank(v):
    r = v.across / 2
    return 1.35 * r + 1.6 if v.kind == "balls" else .28 * r + 2.2


DOMES = Deck("domes", "Gas tanks", _domes, asks=("bed",), weight=.3, least=30, ships=(80, 400), size=lambda v: (v.bed, v.across, _tank(v) + 2.1), floor=lambda v: None, mass=lambda v: .25 * v.bed * v.across, high=lambda v: .25 * _tank(v),
             fields=(Field("kind", "Tanks", (Option("trunk", "Under a trunk"), Option("balls", "Ball tanks", .6)), True, G), Number("tanks", "How many", 2, 6, 1, "", True, G), Number("across", "Breadth", 6, 50, .1, "m", True, G)),
             auto={"tanks": lambda f: float(np.clip(round(f["bed"] / (.95 * f["wide"])), 2, 6)), "across": lambda f: min(f["wide"], .97 * f["bed"] / float(np.clip(round(f["bed"] / (.95 * f["wide"])), 2, 6)))})


# ------------------------------------------------------------------------------------------------- the box for cars
def _cars(v):
    l, w, h = v.bed / 2, v.wide / 2, v.high
    e = min(.22 * h, .2 * v.bed)
    parts = [K.side("CAR BOX", "house", [(-l, 0), (l, 0), (l, h - e), (l - e, h), (-l, h)], -w, w)]
    parts.append(K.slab("CAR BOX ROOF", "deck", -l + .2, l - e - .2, -w + .3, w - .3, h, h + .04, 0))
    many = []
    if not K.light():
        n = int(v.bed / 7)
        many.append(("fan", {"wide": 1.6, "high": 2.2}, [(x, s * (w - 1.6), h, 0.0) for x in np.linspace(-l + 3, l - e - 3, max(2, n)) for s in (-1, 1)]))
        for z in np.arange(3.2, h - e, 3.2):
            parts += F.both([K.slab("BOX LINE", "house", -l, l, w, w + .05, z, z + .12, 0)])
        many += K.guard([(-l, s * (w - .2), h) for s in (-1, 1)])
        for s in (-1, 1):
            many += K.guard([(-l, s * (w - .2), h), (l - e, s * (w - .2), h)])
    return Model(parts, logo=[((0, s * (w + .06), .55 * h), (0, s, 0), .5 * v.bed, .35 * h) for s in (1, -1)], many=K.gather(many))


CARS = Deck("cars", "Box for cars", _cars, asks=("bed", "wide"), weight=.2, least=30, whole=True, ships=(70, 300), size=lambda v: (v.bed, v.wide, v.high + 2.35), floor=lambda v: None, mass=lambda v: .045 * v.bed * v.wide * v.high, high=lambda v: .45 * v.high,
            fields=(Number("high", "Height", 3, 24, .1, "m", True, G),), auto={"high": lambda f: float(np.clip(.055 * f["length"], 5, 14))})
MODULES = (OPEN, HATCHES, CELLS, TANKS, DOMES, CARS)
