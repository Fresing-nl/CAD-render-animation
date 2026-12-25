"""Behind the windscreen (task 0883f; no Blender): curtains, a pelmet with a fringe, pennants, the driver's name plate, a table with little
things. The places are the glass's upper and lower edge ("pane", "dash"): +x to the front, ``v.bend`` = how far the glass falls back beside its
middle, ``v.leans`` = how many metres it falls back per metre up. Everything stays 3 cm and more behind the glass."""
from __future__ import annotations

import math

import numpy as np

from ..kit import FRONT, join, part, plate, rbox, rounded, tube
from ..truck_frame import Field, Option, Thing
from . import _kit as K
from ._kit import LONG, OLD, TOWN, WORK, Bench, S, back
from .roof import shell
from .signs import NAME, NAMES, sign

CLOTH = {"red": "lens_red", "blue": "mark_blue", "white": "plate_white", "green": "mark_green"}
TINT = Field("colour", "Colour", (Option("red", "Red", 3), Option("blue", "Blue", 3), Option("white", "White", 2), Option("green", "Green", 1)))


def _hang(v, y, down, off=.045):
    """x behind the glass at ``y``, ``down`` metres under its upper edge."""
    return back(v.bend, abs(y)) + v.leans * down - off


def pelmet(v):
    """A short cloth across the top of the windscreen, its lower edge in arches, with a fringe."""
    b = Bench(v)
    w, H = v.half * .97, .15
    m = CLOTH[v.colour]
    arch = lambda y: H - .055 * np.abs(np.sin(np.pi * 3 * y / w)) ** .8                          # noqa: E731

    def fn(u, q):
        y = (u * 2 - 1) * w
        d = arch(y) * q
        return np.interp(np.abs(y), *(np.asarray(v.bend, float).T if v.bend else ((0, 1), (0, 0)))) + v.leans * d - .045 + .008 * np.sin(y * 62) * (.4 + q), y, -d
    b.add(shell("PELMET", m, fn, v.pick(121, 37, 5), v.pick(5, 3, 2), .002, 60))
    ys = np.linspace(-w, w, 109)
    if v.near:
        T = [(float(_hang(v, y, arch(y))) + .006, float(y), float(-arch(y))) for y in ys[::v.pick(1, 3, 6)]]
        b.add(tube("PELMET BRAID", "tape", T, .0045, v.pick(6, 4, 3)))
        step = v.pick(1, 4, 9)
        b.add(join([tube("FRINGE", "tape", [(p[0], p[1], p[2]), (p[0] - .001, p[1], p[2] - .040)], (.0032, .0050), v.pick(5, 3, 3)) for p in [(float(_hang(v, y, arch(y))) + .004, float(y), float(-arch(y))) for y in ys[::step]]]))
    return b.done()


def curtains(v):
    """A curtain at each side of the windscreen, gathered by a tie."""
    b = Bench(v)
    w, H, m = v.half * .97, .60, CLOTH[v.colour]
    wide = .27

    def fn(u, q):
        d = .015 + H * q
        tie = np.exp(-((q - .62) / .20) ** 2)                          # drawn together at the tie
        k = 1 - .62 * tie
        y = w - .005 - wide * u * k
        x = np.interp(np.abs(y), *(np.asarray(v.bend, float).T if v.bend else ((0, 1), (0, 0)))) + v.leans * d - .070 + .016 * np.sin(u * 2 * np.pi * 5) * (1 - .3 * tie)
        return x, y, -d
    P = [shell("CURTAIN", m, fn, v.pick(56, 21, 4), v.pick(19, 7, 2), .002, 60)]
    if v.near:
        d = .015 + H * .62
        x = back(v.bend, w) + v.leans * d - .070
        P.append(tube("CURTAIN TIE", "tape", [(x + .022, w - .004, -d - .010), (x + .026, w - .055, -d), (x + .022, w - .112, -d + .010), (x - .020, w - .112, -d + .010), (x - .022, w - .02, -d)], .006, v.pick(8, 4, 3)))
        E = [tuple(float(a) for a in np.array(fn(np.array(u), np.array(1.0)))) for u in np.linspace(0, 1, v.pick(26, 8, 4))]
        P.append(join([tube("FRINGE", "tape", [e, (e[0], e[1], e[2] - .036)], (.003, .0048), v.pick(5, 3, 3)) for e in E]))
    b.pair(P)
    if v.close:                                                        # the rail they run on
        b.add(tube("CURTAIN RAIL", "alu", [(float(back(v.bend, abs(y))) - .070, float(y), -.008) for y in np.linspace(-w, w, 21)], .006, 6))
    return b.done()


def pennants(v):
    """A row of small pointed flags on a cord along the top of the glass."""
    b = Bench(v)
    w, n = v.half * .92, 11
    cord = [(float(_hang(v, y, .03)), float(y), -.020 - .030 * (1 - abs(((y + w) / (2 * w) * 4) % 1 * 2 - 1))) for y in np.linspace(-w, w, v.pick(41, 17, 5))]
    b.add(tube("PENNANT CORD", "tape", cord, .0025, v.pick(6, 3, 3)))
    mats = ("lens_red", "plate_white", "mark_blue", "tape", "mark_green")
    for k, y in enumerate(np.linspace(-w * .94, w * .94, n)):
        y = float(y)
        z = -.022 - .030 * (1 - abs(((y + w) / (2 * w) * 4) % 1 * 2 - 1))
        o = [(-.042, 0), (0, -.125), (.042, 0)]
        R = K.ry(-math.degrees(math.atan(v.leans)))
        b.add(plate("PENNANT", mats[k % len(mats)], o, FRONT, -.0008, .0008).moved(R, (float(_hang(v, y, -z)), y, z)))
        if v.close:
            b.add(plate("PENNANT EDGE", "plate_white" if k % len(mats) != 1 else "lens_red", [(-.034, -.006), (0, -.108), (.034, -.006)], FRONT, .0008, .0012, holes=[[(-.028, -.011), (0, -.094), (.028, -.011)]]).moved(R, (float(_hang(v, y, -z)), y, z)))
    return b.done()


def name_plate(v):
    """The driver's name on the dashboard behind the glass: a lit box, or a bright plate."""
    b = Bench(v)
    W, H = .72, .125
    lit = v.light == "lit"
    x, z, y = -.10, .085, .36
    P = sign(b, W, H, (NAMES[v.text],), "lens_white" if lit else "dark", "lens_red" if lit else "chrome", x, z, "NAME PLATE", lit="name_plate" if lit else "", depth=.045 if lit else .006)
    if v.near:
        P += [rbox("NAME PLATE FOOT", "black", (.07, .020, .030), (x - .02, q, .015), .003, v.pick(1, 0, 0)) for q in (-.26, .26)]
    x += back(v.bend, y)
    b.add(*[p.moved(t=(back(v.bend, y), y, 0)) for p in P])
    if lit:
        b.lamps.append(K.Lamp("name_plate", "cab", (x + .002, y, z), (1.0, 0, 0), W - .03, H - .03, round=False, power=.4))
    return b.done()


def table(v):
    """A table over the dashboard with what gathers there: a mug, tissues, a small truck, a dog that nods."""
    b, c = Bench(v), v.close
    n = v.pick(22, 9, 5)
    y0 = -.42
    x, z = -.21, .050
    o = rounded([(-.15, -.36), (.13, -.36), (.13, .36), (-.15, .36)], .04, v.pick(5, 1, 1))
    b.add(plate("CAB TABLE", "wood", [(x + p, y0 + q) for p, q in o], K.TOP, z - .016, z, .003 if c else 0))
    if v.near:
        b.add(plate("CAB TABLE EDGE", "chrome", [(x + p * 1.03, y0 + q * 1.01) for p, q in o], K.TOP, z - .012, z + .006, .001 if c else 0, holes=[[(x + p, y0 + q) for p, q in o]]))
        # a mug
        m = (x + .06, y0 - .27, z)
        b.add(S.turned("MUG", "plate_white", [(0, 0), (.036, 0), (.039, .004), (.040, .092), (.037, .092), (.036, .070), (0, .070)], m, (m[0], m[1], 9), n), K.bent("MUG", "plate_white", [(m[0], m[1] + .038, z + .078), (m[0], m[1] + .068, z + .074), (m[0], m[1] + .068, z + .026), (m[0], m[1] + .038, z + .020)], .005, .018, v.pick(8, 4, 3), v.pick(4, 1, 1)))
        # tissues
        t = (x + .02, y0 - .09, z + .035)
        b.add(rbox("TISSUES", "mark_blue", (.12, .22, .070), t, .004, v.pick(2, 0, 0)), shell("TISSUE", "plate_white", lambda u, q: (t[0] - .02 + .05 * u + .02 * np.sin(6 * q), t[1] - .05 + .10 * q, t[2] + .034 + .055 * np.sin(np.pi * q) * (.5 + .5 * np.sin(np.pi * u))), v.pick(9, 4, 2), v.pick(11, 5, 3), .0008))
        # a toy truck: cab, box, six wheels
        k = (x + .05, y0 + .13, z)
        b.add(rbox("TOY TRUCK", "lens_red", (.040, .036, .052), (k[0], k[1] - .052, z + .040), .006, v.pick(3, 1, 0)), rbox("TOY TRUCK", "plate_white", (.042, .105, .052), (k[0], k[1] + .026, z + .044), .003, v.pick(1, 0, 0)), rbox("TOY TRUCK", "black", (.030, .150, .008), (k[0], k[1] + .005, z + .014), 0, 0), rbox("TOY TRUCK", "dark", (.041, .020, .018), (k[0], k[1] - .062, z + .050), .002, 0),
              *[tube("TOY TRUCK", "rubber", [(k[0] + s * .012, k[1] + q, z + .010), (k[0] + s * .022, k[1] + q, z + .010)], .010, v.pick(12, 5, 3)) for s in (1, -1) for q in (-.050, .034, .060)])
        # the nodding dog looks out
        d = (x + .06, y0 + .29, z)
        b.add(_ball("DOG", "wood", (d[0] - .025, d[1], z + .034), (.050, .026, .024), n), _ball("DOG", "wood", (d[0] + .018, d[1], z + .064), (.024, .021, .020), n), _ball("DOG", "wood", (d[0] + .040, d[1], z + .058), (.014, .011, .010), n), _ball("DOG", "black", (d[0] + .053, d[1], z + .061), (.004, .005, .004), max(5, n // 2)),
              *[_ball("DOG", "dark", (d[0] + .012, d[1] + s * .020, z + .060), (.010, .005, .016), max(5, n // 2)) for s in (1, -1)], *[tube("DOG", "wood", [(d[0] - .025 + q, d[1] + s * .014, z), (d[0] - .025 + q, d[1] + s * .014, z + .024)], .007, v.pick(8, 4, 3)) for q in (-.030, .032) for s in (1, -1)])
        if c:
            b.add(*[_ball("DOG", "black", (d[0] + .036, d[1] + s * .010, z + .069), (.003, .003, .003), 6) for s in (1, -1)])
    return b.done()


def _ball(name, mat, at, r, n):
    a = np.linspace(0, math.pi, max(4, n // 2))
    q = S.turned(name, mat, [(float(math.sin(t)), float(-math.cos(t))) if 0 < i < len(a) - 1 else (0.0, float(-math.cos(t))) for i, t in enumerate(a)], (0, 0, 0), (0, 0, 1), n, 80)
    V = q.V * np.asarray(r) + np.asarray(at)
    return part(name, mat, V, q.T, 80)


HIGH = lambda v: ((-v.half * .98, v.half * .98, -.24, 0),)                                       # noqa: E731
MODULES = (
    Thing("pelmet", "Short curtain with a fringe", pelmet, weight=2, where="inside", mount="pane", asks=("half", "bend", "leans"), fields=(TINT,), area=HIGH, types=(*LONG, *OLD), uses=("curtain", "cold", "animals", "furniture")),
    Thing("curtains", "Curtains", curtains, weight=2, where="inside", mount="pane", asks=("half", "bend", "leans"), fields=(TINT,), layer=1, area=HIGH, types=(*LONG, *OLD), uses=("curtain", "cold", "animals")),
    Thing("pennants", "Pennants", pennants, weight=1, where="inside", mount="pane", asks=("half", "bend", "leans"), area=HIGH, types=(*LONG, *OLD, *WORK), uses=("curtain", "animals", "sand", "builder")),
    Thing("name_plate", "Name plate on the dashboard", name_plate, weight=2, where="inside", mount="dash", asks=("bend",), fields=(NAME, Field("light", "Plate", (Option("lit", "Lit", 3), Option("plain", "Plain", 3)))), area=lambda v: ((0.0, .72, 0, .16),), types=(*LONG, *OLD, *WORK, *TOWN), uses=()),
    Thing("table", "Table with little things", table, weight=1.5, where="inside", mount="dash", area=lambda v: ((-.79, -.05, 0, .16),), types=(*LONG, *OLD), uses=("curtain", "cold", "container")),
)
