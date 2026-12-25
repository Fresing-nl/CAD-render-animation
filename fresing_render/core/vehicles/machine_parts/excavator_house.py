"""What turns on an excavator's ring (task 0908b): the frame with the boom's two plates and the D-shaped skirts, the tank with the steps and the tool box right in
front, the doors with their gaps, hinges and grilles, the deck with its grip plates and rails; the engine's hood with the exhaust; the counterweight in one piece.

Places are read off a maker's side, rear and top views of a 22 t, in its own coordinates (``Frame.x`` / ``.z`` bring them to any size class).
"""
from __future__ import annotations

import math

import numpy as np

from .. import excavator_kit as X
from ..excavator_kit import BOTH, drawn, few, pick
from ..kit import FRONT, SIDE, TOP, Model, rbox, rounded, solid, tube
from ._kit import Body, Drive, Weight

K = X.K
FACE = np.array([[0, 0, -1.0], [-1, 0, 0], [0, 1.0, 0]])            # a plane that looks to the rear: u = to the right of who stands behind it, v = up


class Frame:
    """The places of the drawing in this size class; x = 0 the front idler, the ring's middle at -1.83, the boom's middle at y = -.10."""
    def __init__(self, v):
        self.cx, _y, self.z0 = v.ring
        n = dict(v.n)
        self.k = n.get("boom", 5.7) / 5.7
        self.mid = -n.get("mid", .10)
        self.half = v.n and n.get("upper", v.width) / 2
        self.boom = n.get("boom_wide", .39 * self.k) / 2
        self.ram = n.get("ram_side", .2775 * self.k)

    def x(self, q):
        return self.cx + (q + 1.83) * self.k

    def z(self, q):
        return self.z0 + (q - 1.05) * self.k

    def P(self, pts):
        return [(self.x(a), self.z(b)) for a, b in pts]


# --------------------------------------------------------------------------------------------- sheet metal
def door(name, o, y, out_, mat="body", thick=.028, r=.010, grille=(), hinge=(), handle=None) -> list:
    """A door or cover on a side: its outline ``o`` in x – z, its outside at ``y`` looking ``out_`` (+1 / -1). ``grille`` = openings (x0, z0, x1, z1) with
    louvres in them; ``hinge`` = places (x, z) of its hinges; ``handle`` = where its latch is."""
    w = sorted((y - out_ * thick, y))
    holes = [rounded([(a, b), (c, b), (c, d), (a, d)], .03, pick(5, 2, 1)) for a, b, c, d in grille]
    out = [X.slab(name, mat, o, SIDE, *w, r if X.near() else 0, holes=holes if X.near() else ())]
    if not X.near():
        return out + [X.slab("GRILLE", "dark", [(a, b), (c, b), (c, d), (a, d)], SIDE, *sorted((y, y + out_ * .004)), 0) for a, b, c, d in grille]
    for a, b, c, d in grille:
        out += louvres("GRILLE", (a, b, c, d), y - out_ * .010, out_)
    for x, z in hinge:
        out += few(K.hinge((x, y + out_ * .0005, z), (0, 0, 1), (0, out_, 0), .080, .008, .030, mat="blackpaint"))
    if handle:
        out += latch((handle[0], y, handle[1]), (0, out_, 0), (0, 0, 1))
    return out


def louvres(name, box_, y, out_, pitch=.034, mat="blackpaint") -> list:
    """Slanting slats in an opening, their upper edge inside, over a dark back; behind them it goes on 60 mm."""
    a, b, c, d = box_
    out = [X.slab(name, "dark", [(a - .01, b - .01), (c + .01, b - .01), (c + .01, d + .01), (a - .01, d + .01)], SIDE, *sorted((y - out_ * .060, y - out_ * .058)), 0)]
    n = max(2, int(round((d - b) / (pitch if X.K.close() else 2 * pitch))))
    h = (d - b) / n
    for i in range(n):
        z = b + (i + .5) * h
        s = [(-.026 * out_, .42 * h), (-.022 * out_, .50 * h), (.004 * out_, -.36 * h), (.004 * out_, -.50 * h), (-.002 * out_, -.50 * h)] if X.K.close() else [(-.024 * out_, .45 * h), (.004 * out_, -.45 * h), (-.004 * out_, -.45 * h)]
        out.append(X.slab(name, mat, [(q, z + w) for q, w in s], FRONT, a - .004, c + .004, 0).moved(t=(0, y, 0)))
    for q in np.linspace(a, c, max(2, int((c - a) / .33) + 2))[1:-1]:
        out += few(rbox(name, mat, (.010, .012, d - b), (q, y - out_ * .004, (b + d) / 2), 0, 0))
    return out


def latch(at, to, up) -> list:
    """A paddle latch in its round-cornered dish, with its key hole."""
    where = K.against(at, to, up)
    o = rounded([(-.062, -.036), (.062, -.036), (.062, .036), (-.062, .036)], .012, 4)
    return few(X.slab("LATCH", "blackpaint", o, K.FLAT, -.002, .004, .0015).moved(*where), X.slab("LATCH", "blackpaint", rounded([(-.034, -.024), (.054, -.024), (.054, .024), (-.034, .024)], .008, 3), K.FLAT, .004, .010, .003).moved(*where),
               K.turned("LATCH", "zinc", [(0, 0), (.0085, 0), (.0085, .0055), (0, .0055)], 16).moved(K._turn((0, 0, 1)) , (-.048, 0, .003)).moved(*where))


def rail(pts, r=.0168, bend=.09, mat="body", feet=()) -> list:
    """A handrail: a tube along corners; ``feet`` = its ends' plates (place, the way they look)."""
    from ..machines import bent
    if not X.near():
        return [tube("RAIL", mat, [tuple(p) for p in pts], r * 1.2, 3)]
    P = np.asarray(bent([tuple(p) for p in pts], bend, pick(7, 3, 1)), float)
    out = [tube("RAIL", mat, P, r, pick(14, 8, 3))]
    for at, to in feet:
        where = K.against(at, to, (0, 0, 1) if abs(to[2]) < .9 else (1, 0, 0))
        out += few(X.slab("RAIL FOOT", mat, rounded([(-.050, -.026), (.050, -.026), (.050, .026), (-.050, .026)], .012, 3), K.FLAT, 0, .008, .002).moved(*where),
                   *(p.moved(*where) for s in BOTH for p in K.bolt((s * .035, 0, .008), (0, 0, 1), .010, "zinc")))
    return out


def grip(o, z, mat="blackpaint", name="GRIP PLATE", pitch=.050, frame=TOP, cut=()) -> list:
    """A plate one can stand on: ``o`` in x – y (or another plane), raised rings with a hole punched in rows."""
    out = [X.slab(name, mat, o, frame, z, z + .005, .0015 if X.K.close() else 0)]
    if not X.K.close():
        return out
    P = np.asarray(o, float)
    c = X.cross(o).offset(-.028, X.m3.JoinType.Round)
    lo, hi = P.min(0), P.max(0)
    rows = []
    one = K.turned(name, mat, [(.0062, .004), (.0110, .004), (.0082, .0095), (.0062, .0095)], 8, 80).moved(np.array([[1, 0, 0], [0, 0, 1.0], [0, -1, 0]]) if False else K._turn((0, 0, 1)))
    for i, u in enumerate(np.arange(lo[0] + .03, hi[0] - .02, pitch * .87)):
        for w in np.arange(lo[1] + .03 + (pitch / 2 if i % 2 else 0), hi[1] - .02, pitch):
            if (c ^ X.cross([(u - .001, w - .001), (u + .001, w - .001), (u + .001, w + .001), (u - .001, w + .001)])).area() > 0:
                rows.append((u, w))
    F = np.asarray(frame, float)
    for u, w in rows:
        out.append(one.moved(F, F @ np.array([u, w, z])))
    for u, w in rows:
        out.append(X.slab(name, "dark", X.circle(u, w, .0060, 6), frame, z + .0048, z + .0053, 0))
    return out


# --------------------------------------------------------------------------------------------- the frame, tanks and doors
@drawn
def house(v):
    f = Frame(v)
    out = [*chassis(f), *right_front(f), *engine_room(f), *middle(f)]
    if X.near():
        out += rails(f)
    m = Model(out)
    x, z = f.x, f.z
    m.boxes = [((x(-2.27) - x(-4.1), 2 * f.half, z(2.2) - z(1.05)), ((x(-2.27) + x(-4.1)) / 2, 0, (z(2.2) + z(1.05)) / 2)),
               ((x(-.6) - x(-2.3), f.half - .5, z(1.95) - z(1.05)), ((x(-.6) + x(-2.3)) / 2, -(f.half + .5) / 2, (z(1.95) + z(1.05)) / 2))]
    return m


def chassis(f) -> list:
    """The turning frame: a plate over the ring, the boom's two high plates that run through to the counterweight, a skirt along both sides."""
    x, z, k, mid = f.x, f.z, f.k, f.mid
    W = f.half
    y0 = f.boom + .026 * k                                            # beside the boom's boss
    if not X.near():
        return [X.slab("FRAME", "chassis", f.P([(-.5, 1.05), (-4.1, 1.05), (-4.1, 1.24), (-.5, 1.24)]), SIDE, -W, W, 0)] + \
               [X.slab("ARM FOOT", "body", f.P([(-1.32, 1.05), (-3, 1.05), (-1.83, 1.82), (-1.5, 1.82)]), SIDE, *sorted((mid + q * y0, mid + q * (y0 + .045 * k))), 0) for q in BOTH]
    out = []
    o = rounded([(x(-.95), -W + .16), (x(-.95), W - .16), (x(-4.10), W - .16), (x(-4.10), -W + .16)], .05, 3)
    out.append(X.slab("FRAME", "chassis", o, TOP, z(1.052), z(1.085), .004))
    for q in BOTH:                                                    # the plates the boom hangs in
        o = rounded(f.P([(-1.345, 1.085), (-1.40, 1.45), (-1.515, 1.70), (-1.515, 1.80), (-1.60, 1.862), (-1.735, 1.862), (-1.86, 1.80), (-2.30, 1.52), (-3.05, 1.27), (-4.08, 1.22), (-4.08, 1.085)]),
                    [0, .30 * k, .10 * k, .10 * k, .10 * k, .10 * k, .22 * k, .8 * k, .8 * k, .05, 0], pick(8, 3, 1))
        a, b = sorted((mid + q * y0, mid + q * (y0 + .036 * k)))
        out.append(X.slab("ARM FOOT", "body", o, SIDE, a, b, .005))
        c = (x(-1.667), 0, z(1.70))
        ring = [(0, y0 + .035 * k), (.150 * k, y0 + .035 * k), (.150 * k, y0 + .050 * k), (.143 * k, y0 + .056 * k), (0, y0 + .056 * k)]
        out.append(K.turned("ARM FOOT", "body", ring if q > 0 else [(r, -w) for r, w in ring[::-1]], pick(44, 20, 6)).moved(t=(c[0], mid, c[2])))
        flange = X.shifted(X.lean(np.array(o)[(np.array(o)[:, 0] < x(-1.90)) & (np.array(o)[:, 1] > z(1.20))]), 0)
        if len(flange) > 2:                                           # a flat strip welded on its falling edge
            flange = flange[np.argsort(-flange[:, 0])]
            t = X.shifted(flange, .014 * k)
            out.append(X.slab("ARM FOOT", "body", np.concatenate([flange, t[::-1]]), SIDE, *sorted((mid + q * (y0 - .035 * k), mid + q * (y0 + .070 * k))), .003))
        for t in (-1.62, -2.35):                                      # a rib down to the plate
            zt = 1.62 if t > -2 else 1.44
            out.append(X.slab("ARM FOOT", "body", rounded([(mid + q * (y0 + .034 * k), z(1.08)), (mid + q * (y0 + .20 * k), z(1.08)), (mid + q * (y0 + .20 * k), z(1.12)), (mid + q * (y0 + .06 * k), z(zt)), (mid + q * (y0 + .034 * k), z(zt))], [0, 0, .02, .06, 0], pick(4, 2, 1)), FRONT, x(t) - .008, x(t) + .008, .002))
    out += X.pin("ARM PIN", (x(-1.667), mid, z(1.70)), y0 + .076 * k, .060 * k, 1, 200)
    out += [p for q in BOTH for p in X.shim((x(-1.667), 0, z(1.70)), .062 * k, .115 * k, mid + sorted((q * (f.boom + .0225 * k), q * (y0 - .0005)))[0], mid + sorted((q * (f.boom + .0225 * k), q * (y0 - .0005)))[1])]
    # the skirts: a pressed D along both sides, closed in front by the cab's console and the steps
    sec = lambda q: rounded([(q * (W - .20), z(1.058)), (q * (W - .05), z(1.058)), (q * W, z(1.105)), (q * W, z(1.235)), (q * (W - .20), z(1.235))], [.008, .07, .05, .012, .008], pick(8, 3, 1))    # noqa: E731
    for q, a in ((1, -.50), (-1, -.66)):
        out.append(X.slab("SKIRT", "blackpaint", sec(q), FRONT, x(-4.095), x(a), .008))
    lo, hi = f.mid + f.ram + .11 * k, W - .02                         # under the cab: the console with its two rubber feet
    out.append(X.slab("SKIRT", "blackpaint", rounded(f.P([(-.95, 1.058), (-.55, 1.058), (-.465, 1.105), (-.465, 1.235), (-.95, 1.235)]), [0, .07, .05, .012, 0], pick(8, 3, 1)), SIDE, lo, hi, .012))
    out += few(X.slab("TOW EYE", "blackpaint", rounded([(x(-.47), W - .52), (x(-.405), W - .49), (x(-.405), W - .43), (x(-.47), W - .40)], .02, 4), TOP, z(1.125), z(1.143), .004, holes=[X.circle(x(-.437), W - .46, .017, 16)]))
    return out


def cover(name, lo, hi, r=.05, mat="body", top=None, h=.012) -> list:
    """A box of sheet metal with large round edges; ``top`` = what is cut off it."""
    if not X.near():
        a, b = np.array(lo), np.array(hi)
        return [rbox(name, mat, tuple(b - a), tuple((a + b) / 2), 0, 0)]
    b = K.ball_box(lo, hi, r)
    return [K.cast(name, mat, b if top is None else K.meet(b, top, r), h, tol=1.0)]


def right_front(f) -> list:
    """Tool box with the steps, then the fuel tank, then the oil tank."""
    x, z, W = f.x, f.z, f.half
    yi, yo = f.mid - f.ram - .125 * f.k, -W + .004
    if not X.near():
        return [X.slab("TOOL BOX", "body", f.P([(-.66, 1.24), (-2.62, 1.24), (-2.62, 2.16), (-1.30, 2.10), (-1.25, 1.62), (-.72, 1.62)]), SIDE, yo, yi, 0)]
    out = []
    side = rounded(f.P([(-.665, 1.245), (-.70, 1.52), (-.80, 1.615), (-1.262, 1.615), (-1.262, 1.245)]), [.03, .12, .10, .02, .02], pick(8, 4, 1))
    out.append(K.cast("TOOL BOX", "body", K.ext(side, SIDE, yo, yi, .035), .011))
    out += grip(rounded([(x(-.815), yo + .05), (x(-1.245), yo + .05), (x(-1.245), yi - .05), (x(-.815), yi - .05)], .03, 4), z(1.613))
    c = (yo + yi) / 2
    for q in BOTH:                                                    # its two rubber latches in front
        P, n = K.hit(K.ext(side, SIDE, yo, yi, .035), (x(-.3), c + q * .20, z(1.42)), (-1, 0, 0))
        w = K.against(P, n)
        out += few(X.slab("LATCH", "plastic", rounded([(-.020, -.055), (.020, -.055), (.020, .055), (-.020, .055)], .008, 3), K.FLAT, -.004, .008, .003).moved(*w), tube("LATCH", "zinc", [(-.016, -.030, .013), (-.016, .035, .017), (.016, .035, .017), (.016, -.030, .013)], .0035, 6).moved(*w),
                   X.slab("LATCH", "blackpaint", rounded([(-.026, .052), (.026, .052), (.026, .078), (-.026, .078)], .005, 3), K.FLAT, -.004, .016, .003).moved(*w))
    if X.K.close():                                                   # its lid's gap: a dark line round it
        P = np.array([K.hit(K.ext(side, SIDE, yo, yi, .035), (x(-.3), y, z(1.50)), (-1, 0, 0))[0] for y in np.linspace(yo + .04, yi - .04, 12)])
        out.append(tube("LID GAP", "dark", P + [-.0012, 0, 0], .0035, 5))
    # the step hung under the box
    for zz in (1.115,):
        o = [(x(-.66), yo + .02), (x(-.66), yi - .10), (x(-.565), yi - .10), (x(-.565), yo + .02)]
        out += grip(rounded(o, [.0, .0, .03, .03], 4), z(zz))
        out += [rbox("STEP", "blackpaint", (.10, .010, .05), (x(-.61), y, z(zz) - .010), .002, 1) for y in (yo + .022, yi - .102)]
    # tanks: two tall boxes with a gap between them
    out += cover("TANK", (x(-2.005), yo, z(1.245)), (x(-1.275), yi, z(2.105)), .045)
    out += cover("OIL TANK", (x(-2.60), yo, z(1.245)), (x(-2.015), yi, z(2.165)), .045)
    out += grip(rounded([(x(-1.33), yo + .06), (x(-1.95), yo + .06), (x(-1.95), yi - .06), (x(-1.33), yi - .06)], .03, 4), z(2.103))
    out.append(K.turned("FILLER CAP", "blackpaint", [(0, 0), (.062, 0), (.062, .030), (.055, .040), (0, .040)], pick(28, 12, 5)).moved(K._turn((0, 0, 1)) @ np.array([[1, 0, 0], [0, 0, -1.0], [0, 1, 0]]), (x(-1.46), yo + .13, z(2.105))))
    for a, r in ((-2.18, .085), (-2.42, .060)):
        out.append(X.revolve("OIL TANK LID", "body", [(0, .018), (r * .8, .018), (r * .86, .012), (r, .012), (r, 0), (0, 0)], pick(36, 14, 5), "z").moved(t=(x(a), c, z(2.163))))
        for t in range(6):
            out += few(K.bolt((x(a) + r * .92 * math.cos(t * math.pi / 3), c + r * .92 * math.sin(t * math.pi / 3), z(2.175)), (0, 0, 1), .009, "zinc", washer=False))
    # the oil's level glass, its drain door
    out += few(X.slab("LEVEL GLASS", "blackpaint", rounded([(x(-2.13), z(1.66)), (x(-2.085), z(1.66)), (x(-2.085), z(1.83)), (x(-2.13), z(1.83))], .012, 4), SIDE, yo - .008, yo + .002, .002), X.slab("LEVEL GLASS", "pane", rounded([(x(-2.121), z(1.68)), (x(-2.094), z(1.68)), (x(-2.094), z(1.81)), (x(-2.121), z(1.81))], .008, 4), SIDE, yo - .0095, yo - .0075, 0))
    return out


def middle(f) -> list:
    """What lies between cab and tanks behind the boom's foot: the valve block under its cover, the plate where the boom's hoses begin."""
    x, z, k = f.x, f.z, f.k
    yl, yr = f.mid + f.ram + .06 * k, f.mid - f.ram - .10 * k
    if not X.near():
        return []
    side = rounded(f.P([(-2.005, 1.09), (-2.005, 1.56), (-2.10, 1.76), (-2.30, 1.90), (-2.62, 1.90), (-2.62, 1.09)]), [0, .05, .10, .10, 0, 0], pick(6, 3, 1))
    y0 = f.boom - .010 * k
    out = [K.cast("VALVE COVER", "blackpaint", K.ext(side, SIDE, f.mid - y0, f.mid + y0, .025), .012)]
    out += [X.slab("BULKHEAD", "blackpaint", rounded([(f.mid - y0 + .01, z(1.44)), (f.mid + y0 - .01, z(1.44)), (f.mid + y0 - .01, z(1.60)), (f.mid - y0 + .01, z(1.60))], .02, 3), FRONT, x(-2.008), x(-1.997), .003)]
    for y in (.15, .10, -.10, -.15):
        out += few(rbox("HOSE BLOCK", "blackpaint", (.036, .036, .040), (x(-1.667) - .27 * k if abs(y) < .12 else x(-1.667) - .32 * k, f.mid + y * k, z(1.70) - .185 * k), .004, 1))
    # slew motor on the plate, seen between the feet
    out.append(X.revolve("SLEW MOTOR", "blackpaint", [(0, 0), (.15, 0), (.15, .03), (.115, .05), (.115, .22), (.10, .25), (.08, .27), (.08, .36), (0, .36)], pick(28, 14, 6), "z", 35).moved(t=(x(-1.18), f.mid, z(1.085))))
    for i in range(8):
        a = i * math.pi / 4
        out += few(K.bolt((x(-1.18) + .133 * math.cos(a), f.mid + .133 * math.sin(a), z(1.085) + .03), (0, 0, 1), .014, "zinc", washer=False))
    del yl, yr
    return out


def engine_room(f) -> list:
    """The room behind the cab and the tanks up to the counterweight: a dark body, the doors standing out from it, its deck on top."""
    x, z, W = f.x, f.z, f.half
    if not X.near():
        return [X.slab("ENGINE ROOM", "body", f.P([(-2.27, 1.24), (-4.1, 1.24), (-4.1, 2.2), (-2.27, 2.2)]), SIDE, .30, W, 0), X.slab("ENGINE ROOM", "body", f.P([(-2.62, 1.24), (-4.1, 1.24), (-4.1, 2.2), (-2.62, 2.2)]), SIDE, -W, .30, 0),
                *door("DOOR", f.P([(-3.29, 1.26), (-4.08, 1.26), (-4.08, 2.17), (-3.29, 2.17)]), W + .001, 1, thick=.01, grille=[(x(-3.97), z(1.36), x(-3.38), z(2.07))])]
    g, out = .006, []
    # the frame behind the gaps
    inner = [(x(-2.275), .32), (x(-2.275), W - .030), (x(-4.095), W - .030), (x(-4.095), -W + .030), (x(-2.625), -W + .030), (x(-2.625), .32)]
    out.append(X.slab("ENGINE ROOM", "dark", inner, TOP, z(1.24), z(2.17), 0))
    # left: the cooler's door with its grille, before it a door over the filters; the split between them leans like the cab's rear pillar
    c = lambda P, r: rounded(f.P(P), r, pick(5, 2, 1))                 # noqa: E731
    lo, hi = 1.246, 2.158
    out += door("DOOR", c([(-2.285, lo), (-3.075, lo), (-3.255, hi), (-2.285, hi)], .014), W, 1, handle=(x(-2.98), z(1.75)), hinge=[(x(-2.291), z(1.42)), (x(-2.291), z(1.98))])
    out += door("DOOR", c([(-3.087, lo), (-4.088, lo), (-4.088, hi), (-3.267, hi)], .014), W, 1, "blackpaint", handle=(x(-3.24), z(1.62)), hinge=[(x(-4.094), z(1.42)), (x(-4.094), z(1.98))],
                grille=[(x(-3.97), z(1.36), x(-3.36), z(1.78)), (x(-3.97), z(1.86), x(-3.36), z(2.08))])
    # right: the pump's door and the engine's
    out += door("DOOR", c([(-2.615, lo), (-3.335, lo), (-3.335, hi), (-2.615, hi)], .014), -W, -1, handle=(x(-3.24), z(1.75)), hinge=[(x(-2.621), z(1.42)), (x(-2.621), z(1.98))])
    out += door("DOOR", c([(-3.347, lo), (-4.088, lo), (-4.088, hi), (-3.347, hi)], .014), -W, -1, "blackpaint", handle=(x(-3.44), z(1.62)), hinge=[(x(-4.094), z(1.42)), (x(-4.094), z(1.98))],
                grille=[(x(-3.97), z(1.36), x(-3.56), z(1.78)), (x(-3.97), z(1.86), x(-3.56), z(2.08))])
    # the deck: a sheet with its edges bent down all round
    o = rounded([(x(-2.272), .315), (x(-2.272), W + .004), (x(-4.098), W + .004), (x(-4.098), -W - .004), (x(-2.612), -W - .004), (x(-2.612), .315)], [.03, .06, .01, .01, .06, .02], pick(8, 4, 1))
    out.append(K.cast("DECK", "body", K.ext(o, TOP, z(2.150) + g, z(2.205), (.004, .022)), .010))
    # front wall over the valve cover
    out.append(X.slab("ENGINE ROOM", "body", [(-.46 + f.mid + .10, z(1.09)), (.312, z(1.09)), (.312, z(2.16)), (-.46 + f.mid + .10, z(2.16))], FRONT, x(-2.625), x(-2.612), .002))
    out.append(X.slab("ENGINE ROOM", "body", [(x(-2.272), z(1.24)), (x(-2.625), z(1.24)), (x(-2.625), z(2.16)), (x(-2.272), z(2.16))], SIDE, .305, .318, .002))
    # where one walks: beside the hood
    out += grip(rounded([(x(-2.36), W - .60), (x(-2.36), W - .10), (x(-3.02), W - .10), (x(-3.02), W - .60)], .03, 4), z(2.203))
    out += grip(rounded([(x(-2.70), -W + .10), (x(-2.70), -W + .60), (x(-3.02), -W + .60), (x(-3.02), -W + .10)], .03, 4), z(2.203))
    return out


def rails(f) -> list:
    x, z, W = f.x, f.z, f.half
    yo = -W + .035
    out = []
    # right in front, from the tool box up beside the tank
    out += rail([(x(-.69), yo, z(1.30)), (x(-.62), yo, z(1.45)), (x(-.62), yo, z(2.02)), (x(-1.18), yo, z(2.90)), (x(-1.42), yo, z(2.90)), (x(-1.42), yo, z(2.105))], bend=.12, feet=[((x(-1.42), yo, z(2.105)), (0, 0, 1))])
    out += rail([(x(-1.05), yo, z(2.70)), (x(-1.42), yo, z(2.52))][:0] or [(x(-.955), yo, z(2.50)), (x(-1.42), yo, z(2.50))], r=.0130)
    # on the deck, both sides
    for q, a, b in ((1, -2.33, -3.00), (-1, -2.67, -3.00)):
        y = q * (W - .055)
        out += rail([(x(a), y, z(2.205)), (x(a), y, z(3.045)), (x(b), y, z(3.045)), (x(b), y, z(2.205))], bend=.11, feet=[((x(a), y, z(2.205)), (0, 0, 1)), ((x(b), y, z(2.205)), (0, 0, 1))])
        out += rail([(x(a), y, z(2.63)), (x(b), y, z(2.63))], r=.0130)
    # a mirror right in front
    at = np.array([x(-.62), yo, z(1.92)])
    w = K.against(at + [.055, -.05, .06], (.30, .34, 0))
    out.append(tube("MIRROR ARM", "blackpaint", [at, at + [.05, -.045, .02]], .010, 8))
    out += few(X.slab("MIRROR", "plastic", rounded([(-.085, -.15), (.085, -.15), (.085, .15), (-.085, .15)], .035, 6), K.FLAT, -.045, 0, .018).moved(w[0] @ np.diag([-1, 1, -1.0]), w[1]))
    return out


# --------------------------------------------------------------------------------------------- the engine's hood
@drawn
def diesel(v):
    """The raised hood over the engine with its louvres, the exhaust in it, the round air cleaner beside it."""
    f = Frame(v)
    x, z = f.x, f.z
    y0, y1 = -.45 - (1.27 - f.half), -1.14 + (1.27 - f.half)
    zt = z(2.200)
    if not X.near():
        return Model([X.slab("HOOD", "blackpaint", f.P([(-3.08, 2.2), (-4.08, 2.2), (-3.98, 2.55), (-3.24, 2.55)]), SIDE, y1, y0, 0), tube("EXHAUST", "blackpaint", [(x(-3.45), (y0 + y1) / 2, z(2.5)), (x(-3.5), (y0 + y1) / 2, z(2.88))], .055, 5)])
    side = rounded(f.P([(-3.09, 2.10), (-3.09, 2.23), (-3.30, 2.565), (-3.96, 2.565), (-4.075, 2.23), (-4.075, 2.10)]), [0, .10, .13, .12, .10, 0], pick(12, 5, 1))
    c, h = (y0 + y1) / 2, (y0 - y1) / 2
    front = rounded([(c - h, z(2.10)), (c - h, z(2.23)), (c - h + .10, z(2.575)), (c + h - .10, z(2.575)), (c + h, z(2.23)), (c + h, z(2.10))], [0, .10, .13, .13, .10, 0], pick(12, 5, 1))
    H = K.meet(K.ext(side, SIDE, y1 - .3, y0 + .3, 0), K.ext(front, FRONT, x(-4.5), x(-2.7), 0), .10)
    keep = K.Sd(lambda P: zt - .02 - P[:, 2], H.lo, H.hi)
    H = K.meet(H, keep, .002)
    out = [K.cast("HOOD", "blackpaint", H, .012, tol=.8)]
    # its rim where it stands on the deck
    # louvres pressed into its left and right side
    for q in BOTH:
        for i in range(7):
            P, n = K.hit(H, (x(-3.40) - i * .062 * f.k, c + q * .9, z(2.40)), (0, -q, 0))
            w = K.against(P, n, (0, 0, 1))
            out += few(X.slab("VENT", "dark", rounded([(-.010, -.075), (.010, -.075), (.010, .075), (-.010, .075)], .0095, 4), K.FLAT, -.003, .0012, 0).moved(*w))
    # the lid's gap and its two latches
    # the exhaust: an oval pipe cut off slantwise, in its collar
    ex, ey = x(-3.44), c
    r = .060 * f.k
    out.append(X.revolve("EXHAUST", "blackpaint", [(0, 0), (r + .045, 0), (r + .045, .010), (r + .020, .030), (r + .010, .034), (0, .034)], pick(36, 16, 6), "z").moved(t=(ex, ey, z(2.562))))
    pipe = [(ex, ey, z(2.55)), (ex, ey, z(2.72)), (ex - .02, ey, z(2.80)), (ex - .10, ey, z(2.885))]
    pipe = K.through(pipe, .025 if X.K.close() else .08)
    out += [tube("EXHAUST", "zinc" if False else "chassis", pipe, r, pick(28, 12, 5)), tube("EXHAUST", "dark", [pipe[-1] - (pipe[-1] - pipe[-2]) * .2, pipe[-1] + (pipe[-1] - pipe[-2]) * .03], r * .88, pick(28, 12, 5))]
    # the air cleaner's pot on the deck
    ax, ay = x(-2.80), .02
    out.append(X.revolve("AIR CLEANER", "blackpaint", [(0, 0), (.055, 0), (.055, .13), (.110, .16), (.118, .18), (.118, .30), (.108, .335), (.06, .355), (0, .36)], pick(36, 16, 6), "z", 35).moved(t=(ax, ay, zt)))
    for i in range(20):
        a = i * math.pi / 10
        out += few(rbox("AIR CLEANER", "dark", (.004, .012, .070), (.1175, 0, 0), 0, 0).moved(np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]]), (ax, ay, zt + .24)))
    # a second flat cover over the coolers, left
    o = rounded([(x(-3.10), .05), (x(-3.10), f.half - .10), (x(-4.04), f.half - .10), (x(-4.04), .05)], .06, 6)
    out.append(X.slab("COOLER COVER", "blackpaint", o, TOP, zt, zt + .030, .010))
    for i in range(9):
        out += few(X.slab("VENT", "dark", rounded([(x(-3.30) - i * .072 * f.k - .012, .22), (x(-3.30) - i * .072 * f.k + .012, .22), (x(-3.30) - i * .072 * f.k + .012, f.half - .27), (x(-3.30) - i * .072 * f.k - .012, f.half - .27)], .0115, 4), TOP, zt + .029, zt + .0305, 0))
    for y in (.22, f.half - .28):
        out += few(K.hinge((x(-3.098), y, zt + .010), (0, 1, 0), (0, 0, 1), .09, .008, .030))
    return Model(out)


# --------------------------------------------------------------------------------------------- the counterweight
def weight_body(f, back=0.0) -> "K.Sd":
    """One casting: its rear turned about the ring's middle (so it swings through an even gap), its flanks flat, every edge round."""
    z, R = f.z, 2.85 * f.k + back
    lo, hi = z(1.022), z(2.212)
    prof = rounded([(1.0, lo), (R - .30, lo), (R - .02, z(1.24)), (R, z(1.60)), (R - .045, z(2.02)), (R - .20, hi), (1.0, hi)], [0, .22, .30, .9, .16, .13, 0], 24)
    o = K._Outline(prof)
    W = f.half + .001
    flank = K._Outline(rounded([(-W + .06, lo), (W - .06, lo), (W, z(1.12)), (W, z(2.13)), (W - .05, hi), (-W + .05, hi), (-W, z(2.13)), (-W, z(1.12))], [.05, .05, .12, .12, .05, .05, .12, .12], 12))
    xf = f.x(-4.108)

    def far(P):
        r = np.hypot(P[:, 0] - f.cx, P[:, 1])
        a = K._round(o(np.stack([r, P[:, 2]], 1)), flank(P[:, 1:]), .17)
        return K._round(a, P[:, 0] - xf, .012)
    return K.Sd(far, [f.cx - R, -W, lo], [xf, W, hi])


@drawn
def weight(v):
    f = Frame(v)
    x, z = f.x, f.z
    if not X.near():
        a = X.arc(f.cx, 0, 2.83 * f.k, 180 - 26, 180 + 26, 6)
        return Model([X.slab("COUNTERWEIGHT", "body", [(x(-4.11), f.half), *a, (x(-4.11), -f.half)], TOP, z(1.04), z(2.2), 0)])
    w = weight_body(f)
    R = 2.85 * f.k
    # a shallow panel sunk into its rear for lamps and camera; two pockets on top round the lifting eyes; a hollow below for the tow pin
    def sunk(P):
        t = np.arctan2(P[:, 1], -(P[:, 0] - f.cx)) * R
        return np.stack([t, P[:, 2]], 1)
    pan = K._Outline(rounded([(-.98, z(1.80)), (.98, z(1.80)), (.93, z(1.99)), (-.93, z(1.99))], .045, 10))
    deep = lambda P: R - .064 * f.k - np.hypot(P[:, 0] - f.cx, P[:, 1])    # noqa: E731
    cut = K.Sd(lambda P: K._round(pan(sunk(P)), deep(P), .010), [f.cx - R - .1, -1.0, z(1.79)], [f.cx - R * .8, 1.0, z(2.0)])
    body = K.less(w, cut, .008)
    for q in BOTH:
        body = K.less(body, K.ball_box((x(-4.50), q * .62 - .13, z(2.165)), (x(-4.30), q * .62 + .13, z(2.40)), .025), .010)
    out = [K.cast("COUNTERWEIGHT", "body", body, .0085, tol=.55)]
    for q in BOTH:                                                    # an eye of thick bar in each pocket
        P = K.through([(x(-4.40), q * .62 - .075, z(2.15)), (x(-4.40), q * .62 - .070, z(2.215)), (x(-4.40), q * .62, z(2.262)), (x(-4.40), q * .62 + .070, z(2.215)), (x(-4.40), q * .62 + .075, z(2.15))], .012 if X.K.close() else .04)
        out.append(tube("LIFTING EYE", "chassis", P, .015, pick(14, 7, 4)))
    # lamps in the sunk panel, the camera in the middle
    for q in BOTH:
        for y, mat, n in ((.80, "lens_red", 1), (.66, "lens_amber", 1)):
            P, to = K.hit(K.Sd(lambda P: -deep(P), w.lo - .2, w.hi + .2), (f.cx - R - .3, q * y, z(1.895)), (1, 0, 0))
            wh = K.against(P, to)
            out.append(X.slab("TAIL LAMP", "plastic", rounded([(-.066, -.052), (.066, -.052), (.066, .052), (-.066, .052)], .020, 5), K.FLAT, -.004, .016, .004).moved(*wh))
            out.append(X.slab("TAIL LAMP", mat, rounded([(-.056, -.043), (.056, -.043), (.056, .043), (-.056, .043)], .016, 5), K.FLAT, .012, .024, .006).moved(*wh))
    P, to = np.array([f.cx - (R - .064 * f.k), 0, z(1.895)]), (-1, 0, -.18)
    wh = K.against(P, to)
    out += [X.slab("CAMERA", "blackpaint", rounded([(-.045, -.036), (.045, -.036), (.045, .036), (-.045, .036)], .012, 4), K.FLAT, -.01, .050, .008).moved(*wh), K.turned("CAMERA", "lens_clear" if "lens_clear" in K.looks() else "pane", [(0, 0), (.020, 0), (.018, .006), (0, .009)], pick(24, 10, 5)).moved(K._turn((0, 0, 1)), (0, 0, .050)).moved(*wh)]
    # its name and signs lie on the bent surface
    let = K.letters("FR 22", .150, "ink", .17)
    if let:
        wd = K.wide("FR 22", .150, .17)
        at = K.hit(w, (f.cx - R - .3, 0, z(1.52)), (1, 0, 0))
        wh = K.against(*at)
        out += wrapped([p.moved(t=(-wd / 2, -.075, 0)) for p in let], f, R, w, z(1.52))
        out += wrapped([p.moved(t=(.92, -.02, 0)) for p in K.sticker("warn", .12)], f, R, w, z(1.52))
    # what is worn off its lowest edge by the ground: named, meant (rule "Smooth surfaces")
    m = Model(out)
    m.boxes = [((.5 * f.k, 2 * f.half, z(2.2) - z(1.05)), (x(-4.35), 0, (z(2.2) + z(1.05)) / 2))]
    return m


def wrapped(ps, f, R, w, zc) -> list:
    """Flat thin pieces (u right, v up) laid on the counterweight's rear, u measured along its round."""
    out = []
    for p in ps:
        q = p.moved(t=(0, 0, 0))
        a = q.V[:, 0] / R
        zz = zc + q.V[:, 1]
        dirs = np.stack([-np.cos(a), -np.sin(a) * 1.0, 0 * a], 1)
        P = np.stack([f.cx + dirs[:, 0] * R, dirs[:, 1] * R, zz], 1)
        for _ in range(4):
            P = P - w(P)[:, None] * dirs
        q.V = P + dirs * (p.V[:, 2] + .0004)[:, None]
        n = p.N
        q.N = np.stack([n[:, 2] * dirs[:, 0] + n[:, 0] * -np.sin(a) * -1, n[:, 2] * dirs[:, 1] - n[:, 0] * np.cos(a), n[:, 1]], 1)
        out.append(q)
    return out


ASKS = ("ring", "width", "n")
MODULES = (Body("excavator_house", "Upper part of a real one", house, weight=5, asks=ASKS, base="excavator_base"), Drive("excavator_diesel", "Diesel under its hood", diesel, weight=5, asks=ASKS),
           Weight("excavator_cast", "Cast in one piece", weight, weight=5, asks=ASKS))
