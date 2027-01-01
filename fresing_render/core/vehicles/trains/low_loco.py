"""What hangs low on a locomotive (task 0905b): the snow plough of folded sheets, the boxes with the batteries and the converters between the bogies."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, rect, revolve, rounded, tube
from ..train_frame import Number, Thing
from ._look import LIMITS, Look, drawn

SEATED = ("rail_coach", "rail_metro", "rail_tram")


@drawn
def plough(v):
    return _plough(v)


def _sheet(pts, thick=.010):
    """A bent plate through four corners (…, going round): closed with its edges."""
    from ..kit import part
    P = np.array(pts, float)
    n = np.cross(P[1] - P[0], P[3] - P[0])
    n /= np.linalg.norm(n)
    k = len(P)
    V = np.concatenate([P, P - n * thick])
    T = [(0, i, i + 1) for i in range(1, k - 1)] + [(k, k + i + 1, k + i) for i in range(1, k - 1)]
    for i in range(k):
        j = (i + 1) % k
        T += [(i, k + i, k + j), (i, k + j, j)]
    return part("SNOW PLOUGH", "scuffed", V, np.array(T), 20)


def _plough(v):
    """Two sheets in a flat V, their upper edges folded forward, cut out over the rails; two stout brackets behind, side sheets that lead back."""
    s = Look(v, LIMITS["thing"])
    z0, z1, zf = .135, .400, .470
    nose, side, w = .200, -.130, 1.300
    x = lambda y: nose + (side - nose) * (abs(y) / w) ** 1.0                                                              # noqa: E731
    lean = .055
    def strip(a, b, h0, h1, d0, d1):                                # from y=a to y=b, between two heights, moved forward by d
        return _sheet([(x(a) + d0, a, h0), (x(b) + d0, b, h0), (x(b) + d1, b, h1), (x(a) + d1, a, h1)])
    if not v.near:
        s.both(strip(0, w, z0, zf, lean, 0))
        return s.ready()
    # three sheets a side, each its own: the middle one stands back and is shorter, the blade beside it comes down inside and outside the rail, the wing leads back
    back = .045
    s.put([p.moved(t=(-back, 0, 0)) for p in (strip(-.360, .360, z0 + .115, z1 + .02, lean * .55, 0), strip(-.360, .360, z1 + .02, zf + .01, 0, .050))])
    for a, b, h in ((.335, .650, z0), (.650, .870, z0 + .060), (.870, 1.120, z0)):
        s.both(strip(a, b, h, z1, lean * (1 - (h - z0) / .3), 0), strip(a, b, z1, zf, 0, .050))
    s.both(_sheet([(x(1.120) + lean, 1.120, z0), (x(w) - .02, w + .01, z0 + .05), (x(w) - .07, w + .01, zf - .06), (x(1.120), 1.120, z1)]),
           _sheet([(x(w) - .03, w + .012, z0 + .07), (x(w) - .34, w + .035, z0 + .13), (x(w) - .34, w + .035, zf - .06), (x(w) - .08, w + .012, zf - .06)]))
    for y in (.47, 1.00):
        s.both(M.slab("PLOUGH BRACKET", "chassis", rounded([(-.42, .56), (-.12, .56), (x(y) - .012, zf - .05), (x(y) + .020, z0 + .06), (x(y) - .05, z0 + .06), (-.34, .44)], [.02, .02, .01, 0, .02, .04], 3), SIDE, y - .010, y + .010, .003,
                      holes=[M.arc(-.20, .49, .022, 0, 360, 16)[:-1]] if v.close else []))
        for q in (-.055, .055):
            for h in (z0 + .11, z1 - .055):
                t = np.array([.60, .60 * .25, .12])
                s.close(M.bolt((x(y + q) + lean * (1 - (h - z0) / .265) + .001, y + q, h), tuple(t), .018), both=True)
    s.put(tube("PLOUGH BEAM", "chassis", [(-.30, -1.15, .50), (-.30, 1.15, .50)], .040, v.pick(14, 8, 5)))
    return s.ready()


@drawn
def blades(v):
    return _blades(v)


def _blades(v):
    """Two dark sheets, one before each wheel, hollow like a shovel, on an arm and a strut from the headstock; nothing between them."""
    s = Look(v, LIMITS["thing"])
    n = v.pick(12, 7, 3)
    z = np.linspace(.115, .560, n)
    x = -.10 + .15 * ((.560 - z) / .445) ** 2.2
    for a, b, d in ((.47, .76, .0), (.76, 1.06, -.045)):          # from the inside out, the outer half led back a little
        q = [(a_, h) for a_, h in zip(x, z)]
        p = M.slab("RAIL BLADE", "castiron", [*q, *[(a_ - .010, h) for a_, h in q[::-1]]], SIDE, a, b, 0, angle=40)
        p.V[:, 0] += np.where(p.V[:, 1] > (a + b) / 2, d, 0.0)
        s.both(p)
    s.both(M.slab("BLADE FOOT", "rubber", rect(.49, .075, 1.04, .150, .02, 2), FRONT, .012, .026, 0))
    if v.near:
        for y in (.60, .92):
            s.both(M.slab("BLADE ARM", "chassis", rounded([(-.34, .62), (-.09, .62), (-.075, .30), (-.02, .20), (-.10, .20), (-.20, .46), (-.34, .54)], .02, 2), SIDE, y - .010, y + .010, .003, seg=1))
            s.close(M.bolt((-.10, y, .50), (1, 0, 0), .018), M.bolt((-.085, y, .36), (1, 0, 0), .018), both=True)
        s.both(tube("BLADE STRUT", "chassis", [(-.30, .78, .60), (-.08, .78, .26)], .022, v.pick(12, 7, 4)))
        s.box("BLADE BEAM", "chassis", (-.36, -.28), (-1.05, 1.05), (.56, .64), .006, 1)
    else:
        s.box("BLADE ARM", "chassis", (-.34, -.07), (.66, .86), (.40, .66), 0, 0, both=True)
    return s.ready()


def boxes(name, wide=1.26, deep=.55, kinds=1.0, mat="greypaint"):
    @drawn
    def make(v):
        return _boxes(v, name, wide, deep, kinds, mat)
    return make


PATTERN = ((.0, .0, "signs"), (.0, .0, "pump"), (.10, .13, "louvre"), (.03, .02, "plates"))


def _boxes(v, name, wide, deep, each, mat):
    """Steel boxes in a frame under the floor: doors with hinges and locks, louvres, a warning sign, cables that leave through glands, a red socket to charge from outside."""
    s, L, top, w = Look(v, LIMITS["thing"]), v.long, v.floor - .2, wide
    z0 = top - deep
    if not v.near:
        s.box(name, mat, (-L, 0), (-w, w), (z0, top), 0, 0, far=True)
        return s.ready()
    s.boxes.append(((L, 2 * w, deep), (-L / 2, 0, (z0 + top) / 2)))
    k = max(1, round(L / (.82 * each)))
    e = np.linspace(-L + .02, -.02, k + 1)
    s.box(name + " MIDDLE", "dark", (-L + .05, -.05), (-w + .50, w - .50), (z0 + .06, top), 0, 0)
    for x in (-L * .5 - L * .36, -L * .5 + L * .36):              # two hangers across
        s.put(M.slab("BOX HANGER", "chassis", [(x - .035, top - .02), (x + .035, top - .02), (x + .035, top + .10), (x - .035, top + .10)], SIDE, -w + .08, w - .08, .004))
    for i, (a, b) in enumerate(zip(e[:-1], e[1:])):
        a, b = a + .012, b - .012
        back, up, sort = PATTERN[(i + (2 if each == 1 else 0)) % 4]                       # no two alike: how far it stands back, how much shorter it is, what it is
        w, h0 = wide - back, z0 + up
        if sort == "pump":
            pump(s, v, a, b, wide, z0, top, mat)
            continue
        b -= .10 * (i % 2)
        s.both(M.slab(name, mat, rounded([(a, h0), (b, h0), (b, top), (a, top)], .016, v.pick(4, 2, 1)), SIDE, w - .45, w - .022, .012))
        d = [(a + .030, h0 + .035), (b - .030, h0 + .035), (b - .030, top - .035), (a + .030, top - .035)]
        s.both(M.slab(name + " DOOR", mat, rounded(d, .022, v.pick(4, 2, 1)), SIDE, w - .024, w - .006, .005))
        if not v.close:
            continue
        for q in (a + .15, b - .15):                              # hinges above, two locks below
            s.both(M.hinge((q, w - .010, top - .034), (1, 0, 0), (0, 1, 0), .07, .008, .030, "chassis"))
            s.both(revolve("BOX LOCK", "zinc", [(0, .010), (.012, .010), (.020, .004), (.022, 0), (0, 0)], 14, "y").moved(t=(q, w - .006, h0 + .070)))
        put = lambda ps, x, h, w=w: [s.put([p.moved(np.stack([np.array([-g, 0, 0.]), np.array([0, 0, 1.]), np.array([0, g, 0.])], 1), (x, g * (w - .0055), h)) for p in ps]) for g in (1, -1)]                 # noqa: E731
        if sort == "signs":                                        # two warnings and the maker's plate
            put(M.sticker("warn", .085), a + (b - a) * .30, h0 + .30)
            put(M.sticker("warn", .085), a + (b - a) * .70, h0 + .30)
            put([M.slab("SIGN", "white", [(-.05, -.035), (.05, -.035), (.05, .035), (-.05, .035)], M.TOP, 0, .0010, 0)], (a + b) / 2, h0 + .30)
        elif sort == "louvre":
            for h in np.arange(h0 + .11, top - .10, .036):
                s.both(M.slab("BOX LOUVRE", mat, [(w - .008, h), (w + .008, h - .004), (w + .008, h + .002), (w - .008, h + .020)], FRONT, a + .10, b - .10, .001, seg=1))
        else:                                                      # white plates with print
            for q in (.32, .60):
                put([M.slab("SIGN", "white", [(-.055, -.075), (.055, -.075), (.055, .075), (-.055, .075)], M.TOP, 0, .0010, 0), *[M.slab("SIGN", "ink", [(-.040, g), (.040 - .02 * (n % 2), g), (.040 - .02 * (n % 2), g + .006), (-.040, g + .006)], M.TOP, .0010, .0014, 0) for n, g in enumerate((-.045, -.020, .005, .035))]], a + (b - a) * q, h0 + .20)
    w = wide
    if v.close and L > 1.0:
        x = -L + .02                                               # cables out of the end into the frame
        for y in (w - .16, w - .22, w - .28):
            s.both(tube("GLAND", "zinc", [(x + .004, y, z0 + .30), (x - .030, y, z0 + .30)], .017, 8), *M.hose([(x - .020, y, z0 + .30), (x - .075, y, z0 + .31), (x - .100, y, z0 + .40), (x - .095, y, top + .08)], .011, ends=False))
        c = (e[0] + .012 + e[1] - .012) / 2 if k == 1 else e[1]
        s.both(M.turned("SHORE SOCKET", "tap_red", [(0, 0), (.040, 0), (.048, .010), (.048, .080), (.040, .090), (0, .090)], 18).moved(np.array([[1, 0, 0], [0, .86, .5], [0, -.5, .86]]), (c, w - .03, top - .12)))
    return s.ready()


def pump(s, v, a, b, w, z0, top, mat):
    """An air pump lying along the vehicle: its motor with fins, a flange, the cylinder head, a filter, thick pipes that go up; under it cables hang in loops."""
    m, z, r = a + (b - a) * .46, top - .235, .165
    n = v.pick(28, 14, 6)
    along = np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])
    put = lambda name, mt, prof: s.both(M.turned(name, mt, prof, n).moved(along, (m, w - .24, z)))                   # noqa: E731
    H = b - a
    put("PUMP MOTOR", mat, [(0, -H * .40), (r * .72, -H * .40), (r * .80, -H * .36), (r * .80, H * .02), (0, H * .02)])
    put("PUMP FLANGE", "castiron", [(0, H * .02), (r * 1.08, H * .02), (r * 1.08, H * .055), (r * .70, H * .065), (r * .70, H * .13), (0, H * .13)])
    put("PUMP HEAD", "castiron", [(0, H * .13), (r * .95, H * .13), (r * .95, H * .30), (r * .80, H * .34), (0, H * .34)])
    if v.close:
        for q in np.linspace(-H * .33, -H * .03, 9):
            put("PUMP FIN", mat, [(r * .78, q), (r * .93, q), (r * .93, q + .006), (r * .78, q + .006)])
        for t in np.radians(np.arange(0, 360, 45)):
            s.both(M.bolt((m + H * .055, w - .24 + r * .92 * np.cos(t), z + r * .92 * np.sin(t)), (1, 0, 0), .016))
    s.both(M.slab("PUMP CRADLE", "chassis", [(m - H * .30, top), (m - H * .22, top), (m - H * .22, z - .05), (m - H * .30, z - .05)], SIDE, w - .42, w - .06, .004), M.slab("PUMP CRADLE", "chassis", [(m + H * .18, top), (m + H * .25, top), (m + H * .25, z - .05), (m + H * .18, z - .05)], SIDE, w - .42, w - .06, .004))
    s.both(tube("PUMP PIPE", "galv", [(m + H * .22, w - .10, z + .02), (m + H * .22, w - .035, z - .02), (m + H * .30, w - .030, z - .14), (m + H * .42, w - .035, z - .10), (m + H * .44, w - .05, top + .05)], .021, v.pick(12, 7, 4), spline=v.pick(4, 2, 0)),
           M.slab("PUMP TRAY", "chassis", [(m - H * .42, w - .46), (m + H * .36, w - .46), (m + H * .36, w - .05), (m - H * .42, w - .05)], M.TOP, z0 + .02, z0 + .03, .001, seg=1))
    s.both(revolve("AIR FILTER", "blackpaint", [(0, 0), (.055, 0), (.062, .01), (.062, .15), (.050, .17), (0, .17)], v.pick(22, 12, 6), "z").moved(t=(a + .06, w - .10, z0 + .10)))
    if v.close:
        for i, (q, d) in enumerate(((.10, .20), (.34, .13), (.58, .24))):
            x0, x1 = a + H * q, a + H * (q + .30)
            s.both(*M.hose([(x0, w - .012 - .01 * i, top + .04), (x0 + .02, w + .002, z0 + .30 - d * .3), ((x0 + x1) / 2, w + .004, z0 + .20 - d * .5), (x1 - .02, w + .002, z0 + .28), (x1, w - .015, top + .04)], .012, ends=False))


@drawn
def fuel_tank(v):
    return _tank(v)


def _tank(v):
    """The fuel tank of a diesel: a wide steel drum pressed flat, its ends domed and welded on, a filler and a glass on each side; it hangs in two saddles."""
    s, L, top = Look(v, LIMITS["thing"]), v.long, v.floor - .13
    w, z0 = 1.25, max(.36, top - v.deep)
    m, h = (top + z0) / 2, (top - z0) / 2
    ring = rounded([(-w, m - h * .45), (-w + .27, z0), (w - .27, z0), (w, m - h * .45), (w, top - .10), (w - .10, top), (-w + .10, top), (-w, top - .10)], [.16, .14, .14, .16, .08, .06, .06, .08], v.pick(6, 3, 1))
    if not v.near:
        s.put(M.slab("FUEL TANK", "chassis", ring, FRONT, -L, 0, 0))
        return s.ready()
    s.boxes.append(((L, 2 * w, top - z0), (-L / 2, 0, m)))
    s.put(M.slab("FUEL TANK", "chassis", ring, FRONT, -L + .03, -.03, .012, seg=v.pick(3, 1, 1)))
    for a, b in ((-L, -L + .035), (-.035, 0)):                     # the ends stand a little proud, a weld round them
        s.put(M.slab("TANK END", "chassis", M.grown(ring, .012), FRONT, a, b, .010, seg=v.pick(3, 1, 1)))
    for x in (-L * .28, -L * .72):
        s.put(M.slab("TANK STRAP", "chassis", M.grown(ring, .009), FRONT, x - .045, x + .045, .004, seg=1))
        s.both(M.slab("TANK SADDLE", "chassis", [(x - .09, top - .06), (x + .09, top - .06), (x + .07, top + .14), (x - .07, top + .14)], SIDE, w - .34, w - .10, .004))
    x = -L * .5
    q = np.array([[1, 0, 0], [0, .80, -.60], [0, .60, .80]])
    s.both(*[p.moved(q, (x, w - .02, top - .13)) for p in (M.turned("FUEL FILLER", "castiron", [(0, 0), (.075, 0), (.075, .03), (.060, .035), (.060, .085), (0, .085)], 24), M.turned("FUEL CAP", "tap_red", [(0, .085), (.066, .085), (.070, .092), (.066, .118), (.030, .126), (0, .126)], 24))])
    s.both(M.slab("FUEL GLASS", "chassis", rect(x + .40, m - .13, x + .47, m + .15, .02, 3), SIDE, w - .006, w + .010, .003), M.slab("FUEL GLASS", "pane", rect(x + .42, m - .10, x + .45, m + .12, .012, 3), SIDE, w + .008, w + .012, 0))
    if v.close:
        for g in (1, -1):
            R = np.stack([np.array([-g, 0, 0.]), np.array([0, 0, 1.]), np.array([0, g, 0.])], 1)
            s.put([p.moved(R, (x - g * .10 + g * .30, g * (w + .0005), m + .06)) for p in M.letters("DIESEL 6400 L", .040, "white", weight=.15)], [p.moved(R, (x - .42, g * (w + .0005), m + .08)) for p in M.sticker("warn", .100)])
        s.both(*M.hose([(x + .52, w - .10, top), (x + .56, w + .01, top - .02), (x + .60, w + .015, top + .10), (x + .62, w - .06, top + .22)], .015, ends=False))
        s.both(M.turned("TANK DRAIN", "brass", [(0, 0), (.022, 0), (.022, .03), (0, .03)], 12).moved(np.array([[1, 0, 0], [0, 0, 1.], [0, -1., 0]]), (x + .3, w - .40, z0 + .001)))
    return s.ready()


LONG = Number("long", "Length", .4, 8.0, .1)
MODULES = (
    Thing("rail_blades", "Blades before the wheels", blades, version=1, where="end", weight=1, kinds=("rail_loco", "rail_coach"), mass=.12),
    Thing("plough", "Snow plough", plough, version=2, where="end", weight=1, kinds=("rail_loco", "rail_coach"), mass=.2),
    Thing("battery", "Battery box", boxes("BATTERY BOX", 1.26, .5), version=2, where="below", asks=("floor",), weight=3, kinds=("rail_loco", *SEATED), room=lambda v: v.long, grow="long", likes=1.6, fields=(LONG,), high=lambda v: .5, most=4, mass=1.0),
    Thing("converter", "Converter boxes", boxes("CONVERTER BOX", 1.24, .55, 1.3), where="below", asks=("floor",), weight=3, kinds=("rail_loco", *SEATED), room=lambda v: v.long, grow="long", likes=2.4, fields=(LONG,), high=lambda v: .55, most=4,
          mass=1.6),
    Thing("fuel_tank", "Fuel tank", fuel_tank, version=2, where="below", asks=("floor",), weight=4, kinds=("rail_loco", "rail_coach"), room=lambda v: v.long, grow="long", likes=3.0, fields=(LONG, Number("deep", "Depth", .40, .90, .01)), usual={"deep": .55}, high=lambda v: v.deep, most=2, mass=1.2),
)
