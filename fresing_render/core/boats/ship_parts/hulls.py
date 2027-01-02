"""Hulls of bigger ships (task 0890a): one hull, two hulls, pontoons with columns. They draw in the ship's coordinates."""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, ship_kit as K
from ...vehicles.kit import rbox, tube
from ..hull import arrays
from ..model import Model
from ..ship_form import BOWS, STERNS, Numbers, One
from ..ship_forms import Floats, Pair, Pontoons
from ..ship_frame import Field, Hull, Number, Option, form

G = "Hull"


def _box(x0, x1, y0, y1, z0, z1):
    return m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def _edge_path(f, a, inset=.25):
    """Along the edge of a deck area, port side, from aft: [(x, y, z)]."""
    n = max(3, int(a.length / 6) + 2)
    xs = np.unique(np.concatenate([np.linspace(a.x0 + .1, a.x1 - .1, n), np.linspace(max(a.x0, a.x1 - .12 * a.length) + .1, a.x1 - .1, 6)]))
    return [(float(x), max(0.0, f.edge(x) - inset), f.deck(x)) for x in xs]


def _free(P, busy, by=.12):
    """The pieces of a line on deck that stand in nothing: ``busy`` = the rooms of what stands there."""
    P, Q = [np.array(p, float) for p in P], []
    for a, b in zip(P, P[1:]):
        n = max(1, int(np.linalg.norm(b - a) / .4))
        Q += [(a + (b - a) * k / n, k == 0) for k in range(n)]
    Q.append((P[-1], True))
    out, run = [], []
    for p, corner in Q:
        if any(b[0] - by < p[0] < b[1] + by and b[2] - by < p[1] < b[3] + by and b[4] < p[2] + 1.1 and b[5] > p[2] + .05 for b in busy):
            out.append(run)
            run = []
        else:
            run.append((p, corner))
    out.append(run)
    return [[tuple(p) for k, (p, corner) in enumerate(r) if corner or k in (0, len(r) - 1)] for r in out if len(r) > 1 and np.linalg.norm(r[-1][0] - r[0][0]) > 1.0]


def _guards(f, v):
    many = []
    main = f.areas()[0]

    def guard(P):
        return [q for run in _free(P, v.busy) for q in K.guard(run)]
    for x0, x1, s in v.rails:
        n = max(2, int((x1 - x0) / 10) + 2)
        many += guard([(x, s * (f.edge(x) - .25), f.deck(x)) for x in np.linspace(x0, x1, n)])
    for a in f.areas()[1:]:
        P = _edge_path(f, a)
        for s in (1, -1):
            many += guard([(x, s * y, z) for x, y, z in P])
        x = a.x1 - .15 if a.id == "aft" else a.x0 + .15
        y = f.edge(x) - .3
        many += guard([(x, -y, a.z), (x, y, a.z)])
        if a.id == "aft":
            x = a.x0 + .3
            many += guard([(x, -f.edge(x) + .3, a.z), (x, f.edge(x) - .3, a.z)])
    return many, main


def _bitts(f, v, many, fore=28):
    """Bollards along both sides: more on a longer ship; ``fore`` = metres of raised bow for each pair."""
    if K.light():
        return
    h = float(np.clip(.0035 * v.length + .25, .4, .9))
    P = []
    for a in f.areas():
        n = max(1, round(a.length / (fore if a.id == "fore" else 28)))
        for x in a.x0 + (np.arange(n) + .5) / n * a.length:
            for s in (-1, 1):
                for d in (0, 2, -2, 4, -4, 6, -6, 9, -9):              # as near as something else leaves room
                    q = x + d * h
                    y = f.edge(q) - .75 - h if a.x0 + 2 * h < q < a.x1 - 2 * h else 0
                    if y > 1.0 and not any(b[0] - 1.3 * h < q < b[1] + 1.3 * h and b[2] - .6 * h < s * y < b[3] + .6 * h and b[4] < a.z + h and b[5] > a.z + .05 for b in v.busy):
                        P.append((q, s * y, f.deck(q), 0.0))
                        break
    many.append(("bitts", {"high": round(h, 1)}, P))


def _anchor(f, v, k):
    """An anchor in its pocket on each bow: shank up into the pipe, crown and flukes against the plates."""
    z = min(f.high - f.draught - 1.2 * k, .75 * (f.high - f.draught))
    x = float(f.front(z + f.draught)) - .035 * f.length - 1.2
    y0, y1, y2 = f.side(x, z), f.side(x - 1, z), f.side(x, z + 1)
    if y0 < .5:
        return []
    n = np.array([y1 - y0, 1.0, y0 - y2])
    n = np.array([(y1 - y0), 1.0, -(y2 - y0)])
    n /= np.linalg.norm(n)
    up = np.array([0, 0, 1.0]) - n * n[2]
    up /= np.linalg.norm(up)
    R = np.stack([np.cross(up, n), n, up], 1)
    P = [F.cyl("ANCHOR PIPE", "gear", (0, -.05, .55 * k), (0, .10 * k, .55 * k), .34 * k, F.light() and 8 or 18), rbox("ANCHOR SHANK", "gear", (.16 * k, .16 * k, 1.1 * k), (0, .16 * k, 0), .02, 1),
         rbox("ANCHOR CROWN", "gear", (.95 * k, .26 * k, .30 * k), (0, .16 * k, -.55 * k), .06 * k, 1)]
    P += [rbox("ANCHOR FLUKE", "gear", (.20 * k, .12 * k, .85 * k), (s * .38 * k, .14 * k, -.05 * k), .04 * k, 1) for s in (-1, 1)]
    return F.both([p.moved(R, (x, y0, z)) for p in P])


def tunnel_places(f, v, first=None):
    """Her bow thrusters: (radius, height, [x])."""
    r, n = min(.17 * f.draught, 1.5), int(v.tunnels)
    z = -.62 * f.draught
    x, got = float(f.front(.38 * f.draught)) - 1.0 if first is None else first, []
    while len(got) < n and x > .1 * f.length:
        if f.side(x + r, z) > 1.2 * r and f.under(x, 0) < z - 1.25 * r and f.side(x, z) < .46 * f.beam:
            got.append(x)
            x -= 3.2 * r
        else:
            x -= .5 * r
    return r, z, got


def _tunnels(f, v, M, first=None):
    """Bow thrusters: tubes right through her."""
    parts = []
    r, z, got = tunnel_places(f, v, first)
    k = 10 if K.light() else 28
    for x in got:
        M = M - m3.Manifold.cylinder(f.beam * 1.2, r, r, k).rotate([90, 0, 0]).translate([x, f.beam * .6, z])
        if not K.light():
            y = .6 * min(f.side(x - r, z), f.side(x + r, z))
            parts += F.both([tube("TUNNEL GRID", "gear", [(x + a * r, y, z - r * math.sqrt(1 - a * a)), (x + a * r, y, z + r * math.sqrt(1 - a * a))], .04, 5) for a in (-.6, -.2, .2, .6)])
            parts += [F.cyl("TUNNEL HUB", "bronze", (x, -.4 * r, z), (x, .4 * r, z), .28 * r, 14)]
    return M, parts


def _one(v):
    f = form(v)
    fine = (v.pick(80, 40, 12), v.pick(200, 90, 30))
    M = f.solid(fine)
    whole = arrays(M)
    M, parts = _tunnels(f, v, M) if v.near or True else (M, [])
    for b in v.holes:
        M = M - _box(*b)
    parts += f.skin(M)
    many, main = _guards(f, v)
    _bitts(f, v, many)
    k = float(np.clip(f.length / 70, .8, 3.0))
    parts += _anchor(f, v, k)
    T = f.draught
    # bilge keels: a flat bar along the turn of the bilge, over the straight middle
    x0, x1 = -.5 * max(.25, f.mid) * f.length, .5 * max(.25, f.mid) * f.length
    if not K.light() and v.bow != "flat":
        q = .75 * f.r
        pts = [(x, f.side(x, -T + q) * 1.0, -T + q) for x in np.linspace(x0, x1, 12)]
        w = min(.35, .02 * f.beam)
        parts += F.both([K.part("BILGE KEEL", "hull", *_strip([(x, y - .05, z + .03) for x, y, z in pts], [(x, y + w * .75, z - w * .66) for x, y, z in pts]), 30)])
        tree = F.tree_of(*whole)
        h = float(np.clip(f.length / 110, .45, 2.2))
        low = f.areas()[0].z
        z = .55 * (f.areas()[0].z) if not any(a.id == "fore" for a in f.areas()) else .62 * f.areas()[0].z + .3 * (f.high - T - f.areas()[0].z)
        x = float(f.front(z + T)) - .10 * f.length - 2 * h
        for s in (1, -1):
            parts += _painted(v.name, [(h * k, F.on_side(tree, x, q, s)) for k in (1, .75, .5) for q in (z, .85 * z, .55 * low, .4 * low)])
            for x in (.42 * f.length, -.42 * f.length):
                if f.side(x, -.5 * T) > 0:
                    parts += F.draught_marks(tree, x, -T, min(1.2, .7 * f.areas()[0].z), s, h=min(.25, .3 * h))
        for k, q in ((k, q) for k in (.7, .5, .35) for q in (.62 * low, .8 * low, .45 * low)):
            got = [F.letters(v.name, h * k, F.on_stern(tree, 0, q), name="NAME"), F.letters(v.port, h * k * .57, F.on_stern(tree, 0, q - h * k * 1.14), name="NAME")]
            if all(got):
                parts += got[0] + got[1]
                break
    lamps = [F.nav(parts, "stern", "stern", (f.stern - .1, 0, max(1.0, .85 * f.areas()[-1 if f.areas()[-1].id == "aft" else 0].z)), (-1, 0, 0), d=.2, h=.25)]
    return Model(parts, whole, lamps, {}, [((-.05 * f.length, s * f.side(-.05 * f.length, .55 * main.z), .55 * main.z), (0, s, 0), .16 * f.length, .5 * main.z) for s in (1, -1)], (), K.gather(many))


def _painted(text, ways):
    """Her name the first way that has plating under every letter: ``ways`` = [(height, place)]."""
    return next((got for h, at in ways if (got := F.letters(text, h, at, name="NAME"))), [])


def _strip(A, B, t=.012):
    """A thin closed strip between two lines."""
    A, B = np.array(A, float), np.array(B, float)
    n = np.cross(A[-1] - A[0], B[0] - A[0])
    n = n / np.linalg.norm(n) * t
    k = len(A)
    V = np.concatenate([A + n, B + n, B - n, A - n])
    i = np.arange(k - 1)
    T = []
    for r in range(4):
        a, b = r * k, (r + 1) % 4 * k
        T += [np.stack([a + i, a + i + 1, b + i + 1], 1), np.stack([a + i, b + i + 1, b + i], 1)]
    T += [[(0, k, 2 * k), (0, 2 * k, 3 * k)], [(k - 1, 3 * k - 1, 2 * k - 1), (k - 1, 4 * k - 1, 3 * k - 1)]]
    T = np.concatenate(T)
    vol = np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum()
    return V, (T if vol > 0 else T[:, ::-1])


def _two(v):
    f = form(v)
    M = f.solid((v.pick(60, 30, 10), v.pick(150, 70, 24)))
    whole = arrays(M)
    for b in v.holes:
        M = M - _box(*b)
    parts = f.skin(M)
    many, main = _guards(f, v)
    y = f.edge(main.x1 - .1) - .3
    many += [q for run in _free([(main.x1 - .15, -y, main.z), (main.x1 - .15, y, main.z)], v.busy) for q in K.guard(run)]
    _bitts(f, v, many)
    if not K.light():
        tree = F.tree_of(*whole)
        h = float(np.clip(f.n.length / 70, .4, 1.4))
        for s in (1, -1):
            parts += _painted(v.name, [(h * k, F.on_side(tree, .28 * f.n.length, q * main.z, s)) for k in (1, .7, .5) for q in (.55, .4)])
    lamps = [F.nav(parts, "stern", "stern", (f.stern - .1, 0, .8 * main.z), (-1, 0, 0), d=.16, h=.2)]
    return Model(parts, whole, lamps, {}, [((0, s * f.side(0, .5 * main.z), .5 * main.z), (0, s, 0), .15 * f.n.length, .5 * main.z) for s in (1, -1)], (), K.gather(many))


def _pontoons(v):
    f = form(v)
    n = f.n
    M = f.solid((v.pick(64, 30, 12), v.pick(150, 60, 30)))
    whole = arrays(M)
    for b in v.holes:
        M = M - _box(*b)
    parts = f.skin(M)
    many, main = _guards(f, v)
    many += [q for x in (main.x0 + .2, main.x1 - .2) for run in _free([(x, -main.half + .3, main.z), (x, main.half - .3, main.z)], v.busy) for q in K.guard(run)]
    T, z0 = f.draught, n.high - f.draught
    yc = min(n.beam / 2 - n.across / 2 - .02 * n.beam, f.y0 + n.wide / 2 - n.across / 2)
    h = f.low - n.high
    ladders = []
    for x in f.xs:
        for s in (-1, 1):
            if not K.light():
                k = int(h / 3)
                ladders += [(x, s * (yc + n.across / 2 + .02), z0 + 3 * i, s * math.pi / 2) for i in range(k)]
                parts += [K.slab("COLUMN MARK", "yellow", x - n.across * .5 - .015, x + n.across * .5 + .015, s * yc - n.across * .22, s * yc + n.across * .22, .5, 1.1, 0)]
    if ladders:
        many.append(("hoop", {}, ladders))
    if not K.light():
        tree = F.tree_of(*whole)
        for s in (1, -1):
            parts += _painted(v.name, [(k * n.thick, F.on_side(tree, 0, (f.low + n.depth) / 2 - T, s)) for k in (.4, .3, .2)])
    lamps = [F.nav(parts, "stern", "stern", (main.x0 - .1, 0, main.z - .5), (-1, 0, 0), d=.2, h=.25)]
    return Model(parts, whole, lamps, {}, [((0, s * n.beam / 2, (f.low + n.depth) / 2 - T), (0, s, 0), .3 * n.box, .6 * n.thick) for s in (1, -1)], (), K.gather(many))


def _numbers(v):
    return Numbers(v.length, v.beam, v.depth, v.draught, v.full, v.middle, v.bow, v.stern, v.sheer, v.fore, v.fore_high, v.aft, v.aft_high)


def _kinds(id, label, options):
    return Field(id, label, tuple(Option(i, t) for i, t in options), True, G)


ONE = Hull("one", "One hull", _one, fields=(
    _kinds("bow", "Bow", BOWS), _kinds("stern", "Stern", STERNS),
    Number("full", "Fullness", .38, .97, .01, "", True, G), Number("middle", "Straight middle, share of her length", 0, .85, .01, "", True, G), Number("sheer", "Sheer", 0, 4, .1, "m", True, G),
    Number("fore", "Raised bow, length", 0, 160, .5, "m", True, G), Number("fore_high", "Raised bow, height", 0, 20, .1, "m", True, G),
    Number("aft", "Raised stern, length", 0, 160, .5, "m", True, G), Number("aft_high", "Raised stern, height", 0, 20, .1, "m", True, G), Number("tunnels", "Bow thrusters", 0, 4, 1, "", True, G)),
    form=lambda v: One(_numbers(v)), ships=(20, 500), size=lambda v: (v.length, v.beam, v.depth),
    auto={"full": lambda f: .72, "middle": lambda f: float(np.clip(1.5 * (.72 - .55), .03, .6)), "tunnels": lambda f: 2 if f["length"] > 60 else 1, "sheer": lambda f: 0})
TWO = Hull("two", "Two hulls", _two, weight=.3, family="two", fields=(
    _kinds("bow", "Bows", [b for b in BOWS if b[0] in ("axe", "straight", "back")]), Number("full", "Fullness", .4, .8, .01, "", True, G), Number("demi", "Breadth of one hull", 1, 30, .1, "m", True, G)),
    form=lambda v: Pair(Numbers(v.length, v.beam, v.depth, v.draught, v.full, None, v.bow, "transom"), v.demi), ships=(24, 160), size=lambda v: (v.length, v.beam, v.depth),
    auto={"full": lambda f: .56, "demi": lambda f: .24 * f["beam"]})
PONTOONS = Hull("pontoons", "Pontoons and columns", _pontoons, weight=.0, family="pontoons", fields=(
    Field("columns", "Columns", tuple(Option(str(n), f"{n} columns") for n in (6, 4, 8)), True, G), Number("across", "Breadth of a column", 4, 30, .1, "m", True, G),
    Number("wide", "Pontoons, breadth", 5, 40, .1, "m", True, G), Number("high", "Pontoons, height", 4, 20, .1, "m", True, G),
    Number("box", "Deck box, length", 30, 200, .5, "m", True, G), Number("thick", "Deck box, height", 3, 20, .1, "m", True, G),
    Field("braces", "Braces", (Option("tubes", "At every pair of columns"), Option("ends", "At the ends only"), Option("none", "None")), True, G)),
    form=lambda v: Pontoons(Floats(v.length, v.beam, v.depth, v.draught, v.wide, v.high, int(v.columns), v.across, v.box, v.thick, v.braces)), ships=(60, 230), size=lambda v: (v.length, v.beam, v.depth),
    auto={"across": lambda f: .15 * f["beam"], "wide": lambda f: .22 * f["beam"], "high": lambda f: .25 * f["depth"], "box": lambda f: .80 * f["length"], "thick": lambda f: .20 * f["depth"]})
MODULES = (ONE, TWO, PONTOONS)
