"""What turns on an excavator's ring (task 0908b): the frame with the boom's two plates and the D-shaped skirts, the tank with the steps and the tool box right in
front, the doors with their gaps, hinges and grilles, the deck with its grip plates and rails; the engine's hood with the exhaust; the counterweight in one piece.

Places are read off a maker's side, rear and top views of a 22 t, in its own coordinates (``Frame.x`` / ``.z`` bring them to any size class).
"""
from __future__ import annotations

import math

import numpy as np

from .. import excavator_kit as X
from ..excavator_kit import BOTH, drawn, few, pick, tube
from ..kit import FRONT, SIDE, TOP, Model, part, rbox, rounded, solid
from ._kit import Body, Drive, Field, Option, Weight

K = X.K
GAP = .0035                                                         # half the gap between two doors or covers: they lie in one skin
LOW, HIGH, DECK, UP = 1.242, 2.148, 2.205, 2.156                   # one line below and one on top, all round: the doors, then the deck's sheet over them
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
def door(name, o, y, out_, mat="body", thick=.028, r=.007, grille=(), hinge=(), handle=None) -> list:
    """A door or cover on a side: its outline ``o`` in x – z, its outside at ``y`` looking ``out_`` (+1 / -1). ``grille`` = openings (x0, z0, x1, z1) with
    louvres in them; ``hinge`` = places (x, z) of its hinges; ``handle`` = where its latch is."""
    w = sorted((y - out_ * thick, y))
    holes = [rounded([(a, b), (c, b), (c, d), (a, d)], .03, pick(5, 2, 1)) for a, b, c, d in grille]
    out = [X.slab(name, mat, o, SIDE, *w, r if X.near() else 0, holes=holes if X.near() else ())]
    if not X.near():
        return out + [X.slab("GRILLE", "dark", [(a, b), (c, b), (c, d), (a, d)], SIDE, *sorted((y, y + out_ * .004)), 0) for a, b, c, d in grille]
    for a, b, c, d in grille:
        out += louvres("GRILLE", (a, b, c, d), y - out_ * .010, out_)
    if X.K.close():                                                   # the rubber it closes on, deep in the gap round it
        out.append(X.slab("DOOR SEAL", "rubber", K.grown(np.asarray(o), .0055), SIDE, *sorted((y - out_ * .034, y - out_ * .011)), 0))
    for x, z in hinge:
        out += few(X.hinge((x, y + out_ * .0005, z), (0, 0, 1), (0, out_, 0), .080))
    if handle:
        out += latch((handle[0], y, handle[1]), (0, out_, 0), (0, 0, 1))
    return out


def louvres(name, box_, y, out_, pitch=.034, mat="blackpaint") -> list:
    """Slanting slats in an opening, their upper edge inside, over a dark back; behind them it goes on 60 mm."""
    a, b, c, d = box_
    out = [X.slab(name, "dark", [(a - .01, b - .01), (c + .01, b - .01), (c + .01, d + .01), (a - .01, d + .01)], SIDE, *sorted((y - out_ * .060, y - out_ * .058)), 0)]
    if X.K.close():                                                   # the cooler behind it: flat tubes with bright fins between, its frame
        m = max(3, int((d - b) / .030))
        for i in range(m):
            zz = b + (i + .5) * (d - b) / m
            out.append(X.slab("COOLER", "alu" if i % 2 else "castiron", [(a - .004, zz - .010), (c + .004, zz - .010), (c + .004, zz + .010), (a - .004, zz + .010)], SIDE, *sorted((y - out_ * .057, y - out_ * (.048 if i % 2 else .044))), 0))
        out += [rbox("COOLER", "blackpaint", (.022, .012, d - b), (q, y - out_ * .046, (b + d) / 2), 0, 0) for q in np.linspace(a + .04, c - .04, 3)]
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
    o = rounded([(-.062, -.036), (.062, -.036), (.062, .036), (-.062, .036)], .012, 3)
    return few(X.slab("LATCH", "blackpaint", o, K.FLAT, -.002, .004, 0).moved(*where), X.slab("LATCH", "blackpaint", rounded([(-.034, -.024), (.054, -.024), (.054, .024), (-.034, .024)], .008, 2), K.FLAT, .004, .010, .002, seg=1).moved(*where),
               X.turned("LATCH", "zinc", [(0, 0), (.0085, 0), (.0085, .0055), (0, .0055)], 10).moved(K._turn((0, 0, 1)) , (-.048, 0, .003)).moved(*where))


def rail(pts, r=.0168, bend=.09, mat="body", feet=()) -> list:
    """A handrail: a tube along corners; ``feet`` = its ends' plates (place, the way they look)."""
    from ..machines import bent
    if not X.near():
        return [tube("RAIL", mat, [tuple(p) for p in pts], r * 1.2, 3)]
    P = np.asarray(bent([tuple(p) for p in pts], bend, pick(6, 2, 1)), float)
    out = [tube("RAIL", mat, P, r, pick(12, 6, 3))]
    for at, to, *up in feet:
        where = K.against(at, to, up[0] if up else (0, 0, 1) if abs(to[2]) < .9 else (1, 0, 0))
        out += few(X.slab("RAIL FOOT", mat, rounded([(-.050, -.026), (.050, -.026), (.050, .026), (-.050, .026)], .012, 2), K.FLAT, 0, .008, 0).moved(*where),
                   *(p.moved(*where) for s in BOTH for p in X.screw((s * .035, 0, .008), (0, 0, 1), .010, "zinc")))
    return out


def cones(P, high, r0, r1, frame, z, n=6) -> tuple:
    """Raised rings on a plate, without what nobody sees: (points, triangles) for all of ``P`` at once."""
    a = np.arange(n) * 2 * math.pi / n
    one = np.concatenate([np.stack([r0 * np.cos(a), r0 * np.sin(a), 0 * a], 1), np.stack([r1 * np.cos(a), r1 * np.sin(a), 0 * a + high], 1)])
    i = np.arange(n)
    j = (i + 1) % n
    t = np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1), [(n, n + q, n + q + 1) for q in range(1, n - 1)]])
    V = (np.asarray(P, float)[:, None] * [1, 1] + one[None, :, :2])
    V = np.concatenate([V, np.broadcast_to(one[None, :, 2:] + z, (*V.shape[:2], 1))], 2).reshape(-1, 3) @ np.asarray(frame, float).T
    T = (t[None] + (np.arange(len(P)) * 2 * n)[:, None, None]).reshape(-1, 3)
    return V, T if np.linalg.det(frame) > 0 else T[:, ::-1]


def spots(P, r, frame, z, n=6) -> tuple:
    """Flat six-sided spots: the holes in a grip plate's rings."""
    a = np.arange(n) * 2 * math.pi / n
    one = np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], 1)
    V = (np.concatenate([np.asarray(P, float), np.zeros((len(P), 1))], 1)[:, None] + one[None]).reshape(-1, 3) @ np.asarray(frame, float).T
    t = np.array([(0, q, q + 1) for q in range(1, n - 1)])
    T = (t[None] + (np.arange(len(P)) * n)[:, None, None]).reshape(-1, 3)
    return V, T if np.linalg.det(frame) > 0 else T[:, ::-1]


def grip(o, z, mat="blackpaint", name="GRIP PLATE", pitch=.092, frame=TOP) -> list:
    """A plate one can stand on: ``o`` in x – y (or another plane), raised rings with a hole punched in rows."""
    out = [X.slab(name, mat, o, frame, z, z + .005, .0015 if X.K.close() else 0)]
    if not X.K.close():
        return out
    P = np.asarray(o, float)
    c = X.cross(o).offset(-.028, X.m3.JoinType.Round)
    lo, hi = P.min(0), P.max(0)
    rows = []
    for i, u in enumerate(np.arange(lo[0] + .03, hi[0] - .02, pitch * .87)):
        for w in np.arange(lo[1] + .03 + (pitch / 2 if i % 2 else 0), hi[1] - .02, pitch):
            if (c ^ X.cross([(u - .001, w - .001), (u + .001, w - .001), (u + .001, w + .001), (u - .001, w + .001)])).area() > 0:
                rows.append((u, w))
    return out + [part(name, mat, *cones(rows, .0050, .0125, .0085, frame, z + .0048), 60), part(name, "dark", *spots(rows, .0060, frame, z + .0102), 60)]


# --------------------------------------------------------------------------------------------- the frame, tanks and doors
@drawn
def house(v):
    f = Frame(v)
    out = [*chassis(f), *right_front(f), *engine_room(f), *middle(f)]
    if X.near():
        out += rails(f, v.handrails)
    m = Model(out)
    x, z = f.x, f.z
    if X.K.close():
        m.parts += furnished(f)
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
        out.append(X.slab("ARM FOOT", "body", o, SIDE, a, b, .005, seg=1))
        c = (x(-1.667), 0, z(1.70))
        ring = [(0, y0 + .035 * k), (.150 * k, y0 + .035 * k), (.150 * k, y0 + .050 * k), (.143 * k, y0 + .056 * k), (0, y0 + .056 * k)]
        out.append(X.turned("ARM FOOT", "body", ring if q > 0 else [(r, -w) for r, w in ring[::-1]], pick(32, 14, 6)).moved(t=(c[0], mid, c[2])))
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
    sec = lambda q: rounded([(q * (W - .20), z(1.058)), (q * (W - .05), z(1.058)), (q * W, z(1.105)), (q * W, z(1.235)), (q * (W - .20), z(1.235))], [.008, .07, .05, .012, .008], pick(16, 3, 1))    # noqa: E731
    for q, a in ((1, -.50), (-1, -.66)):
        out.append(X.slab("SKIRT", "blackpaint", sec(q), FRONT, x(-4.095), x(a), .008))
    lo, hi = f.mid + f.ram + .11 * k, W - .02                         # under the cab: the console with its two rubber feet
    out.append(X.slab("SKIRT", "blackpaint", rounded(f.P([(-1.02, 1.058), (-.55, 1.058), (-.465, 1.105), (-.465, 1.235), (-1.02, 1.235)]), [0, .07, .05, .012, 0], pick(16, 3, 1)), SIDE, lo, hi, .012))
    out += few(X.slab("TOW EYE", "blackpaint", rounded([(x(-.47), W - .52), (x(-.405), W - .49), (x(-.405), W - .43), (x(-.47), W - .40)], .02, 4), TOP, z(1.125), z(1.143), .003, seg=1, holes=[X.circle(x(-.437), W - .46, .017, 10)]))
    return out


def furnished(f) -> list:
    """What makes it a used tool and not a box: the fire extinguisher, caps, cameras, the battery switch, plates and signs, the covers below."""
    x, z, W, k, out = f.x, f.z, f.half, f.k, []
    yi, yo = f.mid - f.ram - .125 * k, -W
    # the fire extinguisher in its holder on the deck
    c = np.array([x(-2.70), -.40, z(2.206)])
    out += [X.revolve("FIRE EXTINGUISHER", "gasred", [(0, .012), (.045, .012), (.056, .020), (.058, .030), (.058, .315), (.055, .335), (.044, .352), (.026, .362), (.020, .368), (0, .368)], 24, "z", 40).moved(t=c),
            X.revolve("FIRE EXTINGUISHER", "zinc", [(0, .365), (.016, .365), (.016, .392), (0, .392)], 10, "z").moved(t=c), rbox("FIRE EXTINGUISHER", "blackpaint", (.085, .016, .010), c + [.025, 0, .418], .003, 1), rbox("FIRE EXTINGUISHER", "blackpaint", (.075, .016, .010), c + [.030, 0, .398], .003, 1),
            tube("FIRE EXTINGUISHER", "rubber", K.through(np.array([c + [-.014, 0, .382], c + [-.075, 0, .36], c + [-.084, .012, .22], c + [-.076, .020, .10]]), .03), .0085, 7), tube("FIRE EXTINGUISHER", "blackpaint", [c + [-.076, .020, .12], c + [-.074, .021, .05]], [.010, .016], 8),
            X.slab("EXTINGUISHER HOLDER", "blackpaint", X.circle(c[0], c[1], .066, 20), TOP, c[2] - .002, c[2] + .012, .002, seg=1), rbox("EXTINGUISHER HOLDER", "blackpaint", (.006, .060, .34), c + [-.064, 0, .17], 0, 0)]
    for h in (.10, .27):
        out += [X.revolve("EXTINGUISHER HOLDER", "zinc", [(.0578, h - .009), (.0600, h - .009), (.0600, h + .009), (.0578, h + .009)], 20, "z", 60).moved(t=c), rbox("EXTINGUISHER HOLDER", "zinc", (.012, .022, .014), c + [.064, 0, h], .002, 1)]
    out += X.put([X.slab("STICKER", "white", rounded([(-.030, -.045), (.030, -.045), (.030, .045), (-.030, .045)], .004, 2), K.FLAT, 0, .0006, 0), *[p.moved(t=(-.024, .012, .0006)) for p in K.letters("FIRE", .015, "lens_red", out=.0004)], *[X.slab("STICKER", "ink", [(-.022, y_), (.022, y_), (.022, y_ + .003), (-.022, y_ + .003)], K.FLAT, .0006, .0009, 0) for y_ in (-.004, -.014, -.024)]],
                 c + [.0585, 0, .185], (1, 0, 0))
    # the tank's cap with its lock on a welded neck, DIESEL beside it; the oil tank's breather; the drain behind its plate
    p = np.array([x(-1.85), yi - .13, z(DECK) - .001])
    out += [X.revolve("FILLER NECK", "body", [(0, 0), (.092, 0), (.080, .010), (.076, .018), (.076, .030), (0, .030)], 28, "z", 35).moved(t=p), X.revolve("FILLER CAP", "blackpaint", [(0, 0), (.082, 0), (.084, .004), (.084, .030), (.078, .040), (0, .042)], 28, "z", 35).moved(t=p + [0, 0, .028]),
            *(rbox("FILLER CAP", "blackpaint", (.012, .012, .026), p + [.083 * math.cos(t), .083 * math.sin(t), .046], .003, 1) for t in np.arange(10) * math.pi / 5),
            rbox("FILLER CAP", "blackpaint", (.110, .024, .016), p + [0, 0, .076], .005, 1), X.revolve("FILLER CAP", "zinc", [(0, 0), (.008, 0), (.008, .004), (0, .004)], 10, "z").moved(t=p + [0, 0, .084])]
    out += X.put(X.cover_plate(.20, .11, .005, .02, "body", (2, 2), .012), (x(-1.62), yo, z(1.33)), (0, -1, 0))
    out += X.put(K.letters("DIESEL", .036, "ink", out=.0008), (x(-1.95), yo - .0004, z(2.06)), (0, -1, 0))
    b = np.array([x(-2.31), yi - .12, z(DECK)])
    out.append(X.revolve("BREATHER", "blackpaint", [(0, 0), (.012, 0), (.012, .020), (.028, .024), (.030, .030), (.030, .052), (.024, .060), (0, .062)], 16, "z", 40).moved(t=b))
    # cameras: one looks right over the tank's edge (the other sits in the counterweight)
    c = np.array([x(-1.945), yo + .040, z(DECK) - .001])
    out += [rbox("CAMERA", "blackpaint", (.056, .010, .040), c + [0, .012, .018], .002, 1), rbox("CAMERA", "blackpaint", (.044, .044, .040), c + [0, -.014, .040], .008, 2), X.turned("CAMERA", "pane", [(0, -.004), (.013, 0), (.013, .002), (0, .002)], 14).moved(t=c + [0, -.038, .040]),
            tube("CAMERA CABLE", "rubber", K.through(np.array([c + [0, .008, .040], c + [0, .05, .036], c + [-.03, .09, .004], c + [-.06, .16, .004]]), .03), .003, 5)]
    # left, low in the front door: the battery switch with its red key in a dish, the plate of the machine; signs
    y = W
    dish = rounded([(-.060, -.050), (.060, -.050), (.060, .050), (-.060, .050)], .016, 5)
    out += X.put([X.slab("BATTERY SWITCH", "blackpaint", dish, K.FLAT, 0, .004, .0015, seg=1), X.slab("BATTERY SWITCH", "dark", K.grown(dish, -.009), K.FLAT, .003, .0045, 0), X.slab("BATTERY SWITCH", "plastic", X.circle(0, 0, .024, 18), K.FLAT, .004, .014, .002, seg=1),
                  X.slab("BATTERY SWITCH", "gasred", rounded([(-.007, -.030), (.007, -.030), (.012, .026), (-.012, .026)], .005, 3), K.FLAT, .014, .026, .003, seg=1), *[p_.moved(t=(-.052, -.078, 0)) for p_ in K.letters("0", .016, "ink")], *[p_.moved(t=(.040, -.078, 0)) for p_ in K.letters("1", .016, "ink")]],
                 (x(-2.47), y, z(1.40)), (0, 1, 0))
    out += X.put(X.plate_sign(["FRESING", "FR 22", "NO. 0001  2026"], .150, .100, rows=3), (x(-2.72), y, z(1.40)), (0, 1, 0))
    out += X.put(K.sticker("warn", .10) + [p_.moved(t=(-.050, -.075, 0)) for p_ in K.letters("HOT", .024, "ink", out=.0006)], (x(-3.72), y, z(1.315)), (0, 1, 0))[:0]
    out += X.put(K.sticker("warn", .11), (x(-2.42), y, z(2.03)), (0, 1, 0)) + X.put(K.sticker("round", .10), (x(-2.56), y, z(2.03)), (0, 1, 0))
    out += X.put(K.sticker("warn", .11), (x(-2.74), -y, z(2.03)), (0, -1, 0)) + X.put(K.sticker("load", .13), (x(-2.95), -y, z(2.03)), (0, -1, 0))
    out += X.put(K.sticker("arrow", .10), (x(-3.0), -y, z(1.32)), (0, -1, 0))
    # the welds of the boom's feet and of the ring on them; the covers bolted under the frame, the skirt's bolts
    y0 = f.boom + .026 * k
    for q in BOTH:
        out += X.ring_weld((x(-1.667), 0, z(1.70)), .150 * k, f.mid + q * (y0 + .036 * k), q, .012 * k)
        P = [(x(a), f.mid + q * (y0 + .036 * k), z(1.0855)) for a in np.linspace(-1.36, -2.24, 14)]
        out += X.fillet(P, (0, q, 0), (0, 0, 1), .014 * k) + X.fillet([p_ - np.array([0, q * .036 * k, 0]) for p_ in map(np.array, P)], (0, -q, 0), (0, 0, 1), .012 * k)
        for a in (-1.0, -1.5, -2.0, -2.6, -3.2, -3.8):
            if not (q > 0 and a > -1.2):
                out += X.screw((x(a), q * (W + .0005), z(1.17)), (0, q, 0), .012, "zinc")
    down = lambda ps, a, y_: X.put(ps, (x(a), y_, z(1.0515)), (0, 0, -1), (1, 0, 0))      # noqa: E731
    for a, w, h in ((-2.95, .50, .74), (-3.62, .50, .74)):
        for q in BOTH:
            out += down(X.cover_plate(h, w, .005, .03, "blackpaint", (4, 3), .014, gap=False), a, q * .62)
    return out


def plate_box(name, pts, y0, y1, r=.007, round_=.010, mat="body") -> object:
    """A tank or box welded of plate: its outline in x – z, small bent edges."""
    return X.slab(name, mat, rounded(pts, round_, pick(10, 2, 1)), SIDE, *sorted((y0, y1)), r, seg=pick(9, 1, 1))


def right_front(f) -> list:
    """Before the engine's doors, in one skin with them: the oil tank, the fuel tank whose side falls to the front beside its steps, the tool box, and in front
    of it a step that is open to the side."""
    x, z, W = f.x, f.z, f.half
    yi, yo = f.mid - f.ram - .125 * f.k, -W
    if not X.near():
        return [X.slab("TOOL BOX", "body", f.P([(-.885, 1.24), (-2.62, 1.24), (-2.62, DECK), (-1.66, DECK), (-1.2675, 1.68), (-.90, 1.665)]), SIDE, yo, yi, 0), X.slab("STEP", "blackpaint", f.P([(-.645, 1.24), (-.885, 1.24), (-.885, 1.306), (-.645, 1.306)]), SIDE, yo, yi, 0)]
    e, t, c = GAP / f.k, .012, (yo + yi) / 2
    a0, a1, a2, a3 = -2.607, -2.000, -1.264, -.885                    # where one ends and the next begins
    out = [plate_box("OIL TANK", f.P([(a0 + e, LOW), (a1 - e, LOW), (a1 - e, HIGH), (a0 + e, HIGH)]), yo, yi),
           plate_box("OIL TANK COVER", f.P([(a0 + e, UP), (a1 - e, UP), (a1 - e, DECK), (a0 + e, DECK)]), yo, yi, round_=[.004, .004, .008, .008]),
           plate_box("TANK", f.P([(a1 + e, LOW), (a2 - e, LOW), (a2 - e, 1.69), (-1.66, DECK), (a1 + e, DECK)]), yo, yo + t, .004, [.010, .010, .03, .05, .008]),
           plate_box("TANK", f.P([(a1 + e, LOW), (a2 - e, LOW), (a2 - e, 1.665), (-1.475, 1.665), (-1.475, 1.935), (-1.70, 1.935), (-1.70, DECK), (a1 + e, DECK)]), yo + t, yi, round_=[.010, .010, .012, .010, .02, .010, .02, .008]),
           plate_box("TOOL BOX", f.P([(a2 + e, LOW), (a3, LOW), (a3 - .015, 1.665), (a2 + e, 1.665)]), yo, yi, round_=[.010, .012, .045, .008])]
    if X.K.close():                                                   # rubber deep in the gaps: no light falls through
        for a, top in ((a0, HIGH), (a1, DECK - .01), (a2, 1.65)):
            out.append(X.slab("DOOR SEAL", "rubber", f.P([(a - e, LOW + .01), (a + e, LOW + .01), (a + e, top), (a - e, top)]), SIDE, yo + .016, yo + .050, 0))
        out.append(X.slab("DOOR SEAL", "rubber", f.P([(a0 + .02, HIGH), (a1 - .02, HIGH), (a1 - .02, UP), (a0 + .02, UP)]), SIDE, yo + .016, yi - .016, 0))
        out += X.fillet([(x(a), yo + t, z(b)) for a, b in ((-1.70, 2.17), (-1.70, 2.05), (-1.70, 1.94))], (1, 0, 0), (0, 1, 0), .008) + X.fillet([(x(a), yo + t, z(b)) for a, b in ((-1.475, 1.90), (-1.475, 1.78), (-1.475, 1.67))], (1, 0, 0), (0, 1, 0), .008)
    # where one treads: the tool box's top and the two steps of the tank
    for a, b, h, y0, y1 in ((-.935, -1.455, 1.665, .03, .03), (-1.492, -1.683, 1.935, .03, .03), (-1.718, -1.985, DECK, .110, .25)):
        out += grip(rounded([(x(a), yo + y0), (x(b), yo + y0), (x(b), yi - y1), (x(a), yi - y1)], .02, 4), z(h) - .002)
    # the tool box opens to the front: its lid's gap, two rubber latches
    side = rounded(f.P([(a2 + e, LOW), (a3, LOW), (a3 - .015, 1.665), (a2 + e, 1.665)]), [.010, .012, .045, .008], 12)
    M = K.ext(side, SIDE, yo, yi, .007)
    for q in BOTH:
        P, n = K.hit(M, (x(-.3), c + q * .20, z(1.53)), (-1, 0, 0))
        w = K.against(P, n)
        out += few(X.slab("LATCH", "plastic", rounded([(-.020, -.055), (.020, -.055), (.020, .055), (-.020, .055)], .008, 3), K.FLAT, -.004, .008, .003).moved(*w), tube("LATCH", "zinc", [(-.016, -.030, .013), (-.016, .035, .017), (.016, .035, .017), (.016, -.030, .013)], .0035, 6).moved(*w),
                   X.slab("LATCH", "blackpaint", rounded([(-.026, .052), (.026, .052), (.026, .078), (-.026, .078)], .005, 3), K.FLAT, -.004, .016, .003).moved(*w))
    if X.K.close():
        lid = [(yo + .035, 1.345), (yi - .035, 1.345), (yi - .035, 1.605), (yo + .035, 1.605)]
        P = [K.hit(M, (x(-.3), y, z(h)), (-1, 0, 0))[0] + [.0008, 0, 0] for y, h in rounded(lid, .02, 4)]
        out.append(tube("LID GAP", "dark", P, .0030, 5, closed=True))
    # the open step: a grip plate on three brackets, its edges bent down, nothing beside it
    h, d = 1.300, -.645
    o = [(x(a3) - .004, yo), (x(d), yo), (x(d), yi - .02), (x(a3) - .004, yi - .02)]
    o = rounded(o, [0, .03, .03, 0], 4)
    out.append(X.slab("STEP", "blackpaint", o, TOP, z(h), z(h) + .006, .0015))
    out += grip(rounded([(x(a3) + .012, yo + .03), (x(-.738), yo + .03), (x(-.738), yo + .125), (x(d) - .012, yo + .125), (x(d) - .012, yi - .035), (x(a3) + .012, yi - .035)], .010, 3), z(h) + .0045)
    out += [X.slab("STEP", "blackpaint", [(x(d) - .006, z(h) - .030), (x(d), z(h) - .030), (x(d), z(h) + .002), (x(d) - .006, z(h) + .002)], SIDE, yo + .03, yi - .05, 0)]
    for y in (yo + .020, c, yi - .040):                               # (the outermost stands on the skirt)
        out.append(X.slab("STEP BRACKET", "blackpaint", rounded(f.P([(a3 - .004, 1.236), (-.80, 1.236), (d - .012, h - .028), (d - .012, h + .001), (a3 - .004, h + .001)]), 0, 1), SIDE, y - .004, y + .004, 0))
    # the lower step hung under it, before the skirt
    zz = 1.115
    o = [(x(-.66), yo + .02), (x(-.66), yi - .10), (x(-.565), yi - .10), (x(-.565), yo + .02)]
    out += grip(rounded(o, [.0, .0, .03, .03], 4), z(zz))
    out += [X.slab("STEP BRACKET", "blackpaint", f.P([(-.565 - .012, zz - .02), (-.565 - .012, zz + .002), (-.652, zz + .002), (-.652, h + .001), (-.660, h + .001), (-.660, zz - .02)]), SIDE, y - .005, y + .005, 0) for y in (yo + .034, yi - .114)]
    out.append(X.slab("STEP", "blackpaint", rounded([(x(-.573), z(zz) + .001), (x(-.566), z(zz) + .001), (x(-.562), z(zz) - .038), (x(-.569), z(zz) - .038)], 0, 1), SIDE, yo + .03, yi - .11, 0))
    for a, r in ((-2.18, .085), (-2.42, .060)):
        out.append(X.revolve("OIL TANK LID", "body", [(0, 0), (r, 0), (r, .012), (r * .86, .012), (r * .8, .018), (0, .018)], pick(36, 14, 5), "z").moved(t=(x(a), c, z(DECK) - .001)))
        for t in range(6):
            out += few(X.screw((x(a) + r * .92 * math.cos(t * math.pi / 3), c + r * .92 * math.sin(t * math.pi / 3), z(DECK) + .011), (0, 0, 1), .009, "zinc", washer=False))
    # the oil's level glass
    out += few(X.slab("LEVEL GLASS", "blackpaint", rounded([(x(-2.13), z(1.66)), (x(-2.085), z(1.66)), (x(-2.085), z(1.83)), (x(-2.13), z(1.83))], .012, 4), SIDE, yo - .005, yo + .002, .002), X.slab("LEVEL GLASS", "pane", rounded([(x(-2.121), z(1.68)), (x(-2.094), z(1.68)), (x(-2.094), z(1.81)), (x(-2.121), z(1.81))], .008, 4), SIDE, yo - .006, yo, 0))
    return out


def middle(f) -> list:
    """What lies between cab and tanks behind the boom's foot: the valve block under its cover, the plate where the boom's hoses begin."""
    x, z, k = f.x, f.z, f.k
    yl, yr = f.mid + f.ram + .06 * k, f.mid - f.ram - .10 * k
    if not X.near():
        return []
    side = f.P([(-2.005, 1.09), (-2.005, 1.49), (-2.20, 1.63), (-2.45, 1.90), (-2.62, 1.90), (-2.62, 1.09)])     # (its slope: the boom raised, the hoses come this far back)
    y0 = f.boom - .010 * k
    out = [X.pressed("VALVE COVER", "blackpaint", side, [.03, .05, .10, .07, .03, .03], SIDE, f.mid - y0, f.mid + y0, .025, pick(8, 4, 1), pick(5, 3, 1))]
    out += [X.slab("BULKHEAD", "blackpaint", rounded([(f.mid - f.boom - .028 * k, z(1.42)), (f.mid + f.boom + .028 * k, z(1.42)), (f.mid + f.boom + .028 * k, z(1.525)), (f.mid - f.boom - .028 * k, z(1.525))], 0, 1), FRONT, x(-2.040), x(-1.990), .003)]
    for y in (.15, .10, -.10, -.15):
        out += few(rbox("HOSE BLOCK", "blackpaint", (.036, .036, .040), (x(-1.667) - .27 * k if abs(y) < .12 else x(-1.667) - .32 * k, f.mid + y * k, z(1.70) - .185 * k), .004, 1))
    # slew motor on the plate, seen between the feet
    out.append(X.revolve("SLEW MOTOR", "blackpaint", [(0, 0), (.15, 0), (.15, .03), (.115, .05), (.115, .145), (.111, .165), (.100, .180), (.084, .188), (.07, .19), (.07, .245), (.064, .25), (0, .25)], pick(32, 14, 6), "z", 46).moved(t=(x(-1.18), f.mid, z(1.085))))
    for i in range(8):
        a = i * math.pi / 4
        out += few(X.screw((x(-1.18) + .133 * math.cos(a), f.mid + .133 * math.sin(a), z(1.085) + .03), (0, 0, 1), .014, "zinc", washer=False))
    for q in BOTH:                                                    # its two hoses, back under the boom's foot to the valves
        out += few(tube("HOSE", "hose", K.through([(x(-1.205), f.mid + q * .062 * k, z(1.255)), (x(-1.205), f.mid + q * .125 * k, z(1.268)), (x(-1.32), f.mid + q * .128 * k, z(1.300)), (x(-1.56), f.mid + q * .075 * k, z(1.240)), (x(-2.02), f.mid + q * .070 * k, z(1.250))], .05), .0135 * k, 8),
                   tube("HOSE END", "zinc", [(x(-1.205), f.mid + q * .060 * k, z(1.255)), (x(-1.205), f.mid + q * .100 * k, z(1.264))], .019 * k, 6))
    del yl, yr
    return out


def engine_room(f) -> list:
    """The room behind the cab and the tanks up to the counterweight: a dark body, the doors standing out from it, its deck on top."""
    x, z, W = f.x, f.z, f.half
    if not X.near():
        return [X.slab("ENGINE ROOM", "body", f.P([(-2.27, 1.24), (-4.1, 1.24), (-4.1, 2.2), (-2.27, 2.2)]), SIDE, .30, W, 0), X.slab("ENGINE ROOM", "body", f.P([(-2.62, 1.24), (-4.1, 1.24), (-4.1, 2.2), (-2.62, 2.2)]), SIDE, -W, .30, 0),
                *door("DOOR", f.P([(-3.29, 1.26), (-4.08, 1.26), (-4.08, 2.17), (-3.29, 2.17)]), W + .001, 1, thick=.01, grille=[(x(-3.97), z(1.36), x(-3.38), z(2.07))])]
    out = []
    # the frame behind the gaps
    inner = [(x(-2.275), .32), (x(-2.275), W - .030), (x(-4.095), W - .030), (x(-4.095), -W + .030), (x(-2.625), -W + .030), (x(-2.625), .32)]
    out.append(X.slab("ENGINE ROOM", "dark", inner, TOP, z(1.24), z(2.17), 0))
    # left: the cooler's door with its grille, before it a door over the filters; the split between them leans like the cab's rear pillar
    c = lambda P, r: rounded(f.P(P), r, pick(5, 2, 1))                 # noqa: E731
    lo, hi, e = LOW, HIGH, GAP / f.k
    out += door("DOOR", c([(-2.285, lo), (-3.081 + e, lo), (-3.261 + e, hi), (-2.285, hi)], .008), W, 1, handle=(x(-2.98), z(1.75)), hinge=[(x(-2.291), z(1.42)), (x(-2.291), z(1.98))])
    out += door("DOOR", c([(-3.081 - e, lo), (-4.100, lo), (-4.100, hi), (-3.261 - e, hi)], .008), W, 1, handle=(x(-3.24), z(1.62)), hinge=[(x(-4.104), z(1.42)), (x(-4.104), z(1.98))],
                grille=[(x(-3.97), z(1.36), x(-3.36), z(1.78)), (x(-3.97), z(1.86), x(-3.36), z(2.08))])
    # right: the pump's door and the engine's
    out += door("DOOR", c([(-2.607 - e, lo), (-3.340 + e, lo), (-3.340 + e, hi), (-2.607 - e, hi)], .008), -W, -1, handle=(x(-3.24), z(1.75)), hinge=[(x(-2.607), z(1.42)), (x(-2.607), z(1.98))])
    out += door("DOOR", c([(-3.340 - e, lo), (-4.100, lo), (-4.100, hi), (-3.340 - e, hi)], .008), -W, -1, handle=(x(-3.44), z(1.62)), hinge=[(x(-4.104), z(1.42)), (x(-4.104), z(1.98))],
                grille=[(x(-3.97), z(1.36), x(-3.56), z(1.78)), (x(-3.97), z(1.86), x(-3.56), z(2.08))])
    # the deck: a sheet with its edges bent down all round
    o = [(x(-2.272), .315), (x(-2.272), W), (x(-4.102), W), (x(-4.102), -W), (x(-2.607) - GAP, -W), (x(-2.607) - GAP, .315)]
    out.append(X.pressed("DECK", "body", o, [.03, .06, .012, .012, .012, .02], TOP, z(UP), z(DECK), (.004, .012)))
    # front wall over the valve cover
    out.append(X.slab("ENGINE ROOM", "body", [(-.46 + f.mid + .10, z(1.09)), (.312, z(1.09)), (.312, z(2.16)), (-.46 + f.mid + .10, z(2.16))], FRONT, x(-2.625), x(-2.612), .002))
    out.append(X.slab("ENGINE ROOM", "body", [(x(-2.272), z(1.24)), (x(-2.625), z(1.24)), (x(-2.625), z(2.16)), (x(-2.272), z(2.16))], SIDE, .305, .318, .002))
    # where one walks: beside the hood
    out += grip(rounded([(x(-2.36), W - .60), (x(-2.36), W - .115), (x(-3.02), W - .115), (x(-3.02), W - .60)], .03, 4), z(2.203))
    out += grip(rounded([(x(-2.70), -W + .115), (x(-2.70), -W + .60), (x(-3.02), -W + .60), (x(-3.02), -W + .115)], .03, 4), z(2.203))
    return out


def rails(f, deck="both") -> list:
    """Every rail stands on a flat place, on a plate with two bolts. ``deck`` = where there are any beside the engine; the one at the steps is always there."""
    x, z, W, h = f.x, f.z, f.half, 1.306
    out, yo = [], -W + .055
    foot = lambda a, y, b: ((x(a), y, z(b)), (0, 0, 1), (0, 1, 0))    # noqa: E731  (long to the front and the rear: the edge is beside it)
    # right in front, from the open step up beside the tank's falling side to its top
    out += rail([(x(-.690), yo, z(h)), (x(-.690), yo, z(2.06)), (x(-1.33), yo, z(2.90)), (x(-1.80), yo, z(2.90)), (x(-1.80), yo, z(DECK))], bend=.12, feet=[foot(-.690, yo, h), foot(-1.80, yo, DECK)])
    out += rail([(x(-1.063), yo, z(2.55)), (x(-1.80), yo, z(2.55))], r=.0130)
    # on the deck, both sides
    for q, a, b in ((1, -2.34, -2.96), (-1, -2.10, -2.96)):
        if deck == "none" or deck == "right" and q > 0:
            continue
        y = q * (W - .080)
        out += rail([(x(a), y, z(DECK)), (x(a), y, z(3.045)), (x(b), y, z(3.045)), (x(b), y, z(DECK))], bend=.11, feet=[foot(a, y, DECK), foot(b, y, DECK)])
        out += rail([(x(a), y, z(2.63)), (x(b), y, z(2.63))], r=.0130)
    # a mirror right in front
    at = np.array([x(-.690), yo, z(1.92)])
    w = K.against(at + [.085, -.080, .06], (.30, .34, 0))
    out.append(tube("MIRROR ARM", "blackpaint", [at, at + [.080, -.075, .02]], .010, 8))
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
    c, h = (y0 + y1) / 2, (y0 - y1) / 2
    top_, r = z(2.585), .075 * f.k

    def at(q, d):
        """The hood's outline at the height ``q``, ``d`` inside it: steep for a hand's breadth, then leaning in."""
        t = (q - z(2.20)) / (top_ - z(2.20))
        t = .5 * (t + math.sqrt(t * t + .012))                        # (a soft bend between both)
        a0, a1, w = x(-4.082) + .085 * f.k * t, x(-3.090) - .165 * f.k * t, h - .100 * f.k * t
        o = K._ccw(rounded([(a0, c - w), (a1, c - w), (a1, c + w), (a0, c + w)], .085 * f.k, pick(10, 5, 1)))
        return K._ring(o, d) if d else o
    rows = [(q, 0.0) for q in np.linspace(zt - .02, top_ - r, pick(12, 6, 2))] + [(top_ - r + r * math.sin(q), r * (1 - math.cos(q))) for q in np.linspace(0, math.pi / 2, pick(9, 5, 2))[1:]]
    G = np.array([np.concatenate([P_, np.full((len(P_), 1), q)], 1) for q, P_ in ((q, at(q, d)) for q, d in rows)])
    out = [X.whole([X.skin("HOOD", "blackpaint", G, ends=(None, (0, 0, 1))), X.lid("HOOD", "blackpaint", G[-1], (0, 0, 1)), X.lid("HOOD", "blackpaint", G[0], (0, 0, -1))])]
    half = lambda q: at(q, 0)[:, 1].max()                             # noqa: E731
    # its rim where it stands on the deck
    # louvres pressed into its left and right side
    for q in BOTH:
        for i in range(7):
            e = (half(z(2.41)) - half(z(2.39))) / (z(2.41) - z(2.39))
            P, n = (x(-3.40) - i * .062 * f.k, c + q * (half(z(2.40)) - c), z(2.40)), (0, q, -e)
            w = K.against(P, n, (0, 0, 1))
            out += few(X.slab("VENT", "dark", rounded([(-.010, -.075), (.010, -.075), (.010, .075), (-.010, .075)], .0095, 3), K.FLAT, -.003, .0012, 0).moved(*w))
    if X.K.close():
        o = at(z(2.285), 0)                                           # the lid's gap all round, on rubber; two latches, two hinges, a handle; the bolts of its foot
        out.append(tube("HOOD SEAL", "rubber", np.concatenate([o - [0, 0], np.zeros((len(o), 1)) + z(2.285)], 1), .0042, 5, closed=True))
        o = at(z(2.200), -.004)
        out.append(tube("HOOD SEAL", "rubber", np.concatenate([o, np.zeros((len(o), 1)) + z(2.207)], 1), .007, 5, closed=True))
        for u in (-3.30, -3.86):
            s_ = at(z(2.300), 0)
            y_ = s_[np.abs(s_[:, 0] - x(u)).argsort()[:8]][:, 1]
            out += X.put([X.slab("HOOD LATCH", "zinc", rounded([(-.014, -.040), (.014, -.040), (.014, .040), (-.014, .040)], .005, 3), K.FLAT, -.004, .007, .002, seg=1), tube("HOOD LATCH", "zinc", [(-.010, -.030, .010), (-.010, .036, .013), (.010, .036, .013), (.010, -.030, .010)], .003, 6), rbox("HOOD LATCH", "plastic", (.024, .022, .012), (0, -.030, .008), .003, 1)], (x(u), y_.min(), z(2.300)), (0, -1, .18))
        s_ = at(z(2.300), 0)
        out += [p for u in (-3.35, -3.80) for p in X.hinge((x(u), s_[:, 1].max() + .001, z(2.287)), (1, 0, 0), (0, 1, .15), .10)]
        cap = np.array([x(-3.86), (y0 + y1) / 2, z(2.580)])           # the coolant's cap in the hood
        out += [X.revolve("COOLANT CAP", "blackpaint", [(0, 0), (.040, 0), (.040, .010), (.034, .016), (.034, .030), (.028, .036), (0, .036)], 20, "z", 35).moved(t=cap), *(rbox("COOLANT CAP", "blackpaint", (.010, .010, .018), cap + [.034 * math.cos(t), .034 * math.sin(t), .024], 0, 0) for t in np.arange(6) * math.pi / 3)]
        out += X.put(K.sticker("warn", .08), (x(-3.70), (y0 + y1) / 2, z(2.5863)), (0, 0, 1), (1, 0, 0))
    # the exhaust: an oval pipe cut off slantwise, in its collar
    ex, ey = x(-3.44), c
    r = .060 * f.k
    out.append(X.revolve("EXHAUST", "blackpaint", [(0, 0), (r + .045, 0), (r + .045, .010), (r + .020, .030), (r + .010, .034), (0, .034)], pick(36, 16, 6), "z").moved(t=(ex, ey, z(2.562))))
    pipe = [(ex, ey, z(2.55)), (ex, ey, z(2.72)), (ex - .02, ey, z(2.80)), (ex - .10, ey, z(2.885))]
    pipe = K.through(pipe, .025 if X.K.close() else .08)
    out += X.open_pipe("EXHAUST", "chassis", pipe, r, .0045, .15, pick(28, 12, 5))
    if X.K.close():                                                   # a clamp round the pipe, burnt where it leaves the hood
        out += [X.revolve("EXHAUST CLAMP", "zinc", [(r + .0005, .085), (r + .004, .086), (r + .004, .108), (r + .0005, .109)], 28, "z", 40).moved(t=(ex, ey, z(2.562))), rbox("EXHAUST CLAMP", "zinc", (.024, .012, .018), (ex, ey + r + .010, z(2.562) + .097), .002, 1), *X.screw((ex + .012, ey + r + .011, z(2.562) + .097), (1, 0, 0), .009, "zinc", washer=False)]
        out += [p for t in range(4) for p in X.screw((ex + (r + .036) * math.cos(t * math.pi / 2 + .78), ey + (r + .036) * math.sin(t * math.pi / 2 + .78), z(2.562) + .010), (0, 0, 1), .010, "zinc", washer=False)]
    # the air cleaner's pot on the deck
    ax, ay = x(-2.80), .02
    out.append(X.revolve("AIR CLEANER", "blackpaint", [(0, 0), (.055, 0), (.055, .13), (.110, .16), (.118, .18), (.118, .30), (.108, .335), (.06, .355), (0, .36)], pick(28, 12, 6), "z", 35).moved(t=(ax, ay, zt)))
    for i in range(16):
        a = i * math.pi / 8
        out += few(rbox("AIR CLEANER", "dark", (.004, .012, .070), (.1175, 0, 0), 0, 0).moved(np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]]), (ax, ay, zt + .24)))
    # a second flat cover over the coolers, left
    o = rounded([(x(-3.10), .05), (x(-3.10), f.half - .10), (x(-4.04), f.half - .10), (x(-4.04), .05)], .06, 6)
    slots = [K._ccw(rounded([(x(-3.30) - i * .072 * f.k - .011, .22), (x(-3.30) - i * .072 * f.k + .011, .22), (x(-3.30) - i * .072 * f.k + .011, f.half - .27), (x(-3.30) - i * .072 * f.k - .011, f.half - .27)], .0105, 2)) for i in range(9)] if X.K.close() else []
    out.append(X.slab("COOLER COVER", "blackpaint", o, TOP, zt + .012, zt + .040, .010, holes=slots))      # it lies on its rubber: a dark gap all round; through its slots one sees into the dark
    out.append(X.slab("VENT", "dark", K.grown(o, -.012), TOP, zt - .001, zt + .013, 0))
    out += few(*[tube("COVER HANDLE", "blackpaint", K.through([(x(a), f.half - .155, zt + .038), (x(a), f.half - .155, zt + .075), (x(b), f.half - .155, zt + .075), (x(b), f.half - .155, zt + .038)], .03), .008, 6) for a, b in ((-3.50, -3.68),)])
    for y in (.22, f.half - .28):
        out += few(X.hinge((x(-3.098), y, zt + .020), (0, 1, 0), (0, 0, 1), .09))
    return Model(out)


# --------------------------------------------------------------------------------------------- the counterweight
class Casting:
    """The counterweight's shape: its rear turned about the ring's middle (so it swings through an even gap), its flanks flat, the corners and rims round."""
    def __init__(self, f):
        self.f, self.R, self.W, self.lo, self.hi = f, 2.85 * f.k, f.half + .001, f.z(1.022), f.z(2.212)
        self.corner, self.rims = .17 * f.k, (.075 * f.k, .060 * f.k)

    def rear(self, z):
        """How far the rear stands from the ring's middle at a height: a hand's breadth fuller below the middle than above."""
        return self.R - .030 * self.f.k * ((z - self.f.z(1.38)) / (.75 * self.f.k)) ** 2

    def row(self, z, d, n) -> np.ndarray:
        """The outline at the height ``z``, ``d`` inside: from the front edge on the left round the rear to the right; ``n`` = (points on a flank, a corner, the rear)."""
        R, W, r, cx = self.rear(z) - d, self.W - d, max(self.corner - .8 * d, .02), self.f.cx
        xc = -math.sqrt((R - r) ** 2 - (W - r) ** 2)
        t = math.atan2(W - r, xc)                                     # where the corner meets the rear
        left = [(q, W) for q in np.linspace(self.f.x(-4.108) - cx, xc, n[0])]
        left += [(xc + r * math.cos(a), W - r + r * math.sin(a)) for a in np.linspace(math.pi / 2, t, n[1] + 1)[1:]]
        half = [(R * math.cos(a), R * math.sin(a)) for a in np.linspace(t, math.pi, n[2] + 1)[1:]]
        o = np.array(left + half)
        o = np.concatenate([o, o[-2::-1] * [1, -1]])
        return np.concatenate([o + [cx, 0], np.full((len(o), 1), z)], 1)

    def on(self, u, z, out=0.0) -> tuple:
        """A place on the rear, ``u`` to the right along its round -> (place, the way out there)."""
        a, e = u / self.R, 1e-3
        d = np.array([-math.cos(a), -math.sin(a), 0])
        s = (self.rear(z + e) - self.rear(z - e)) / (2 * e)
        n = d - [0, 0, s]
        n /= np.linalg.norm(n)
        return np.array([self.f.cx, 0, z]) + d * self.rear(z) + n * out, n


@drawn
def weight(v):
    f = Frame(v)
    x, z = f.x, f.z
    if not X.near():
        a = X.arc(f.cx, 0, 2.83 * f.k, 180 - 26, 180 + 26, 6)
        return Model([X.slab("COUNTERWEIGHT", "body", [(x(-4.11), f.half), *a, (x(-4.11), -f.half)], TOP, z(1.04), z(2.2), 0)])
    c = Casting(f)
    n, m = pick((4, 12, 16), (3, 6, 8), (2, 2, 2)), pick(8, 4, 2)
    r0, r1 = c.rims
    q = np.linspace(0, math.pi / 2, m + 1)
    rows = [(c.lo + r0 * (1 - math.cos(t)), r0 * (1 - math.sin(t))) for t in q] + [(a, 0.0) for a in np.linspace(c.lo + r0, c.hi - r1, pick(12, 6, 2) + 1)[1:-1]] + [(c.hi - r1 + r1 * math.sin(t), r1 * (1 - math.cos(t))) for t in q]
    G = np.array([c.row(a, d, n) for a, d in rows])
    front = np.concatenate([G[:, 0], G[::-1, -1]])
    out = [X.whole([X.skin("COUNTERWEIGHT", "body", G, closed=False), X.lid("COUNTERWEIGHT", "body", G[0], (0, 0, -1)), X.lid("COUNTERWEIGHT", "body", G[-1], (0, 0, 1)), X.lid("COUNTERWEIGHT", "body", front, (1, 0, 0))])]
    for s in BOTH:                                                    # an eye of thick bar on each side, on its boss
        P = K.through([(x(-4.36), s * .62 - .085, c.hi - .02), (x(-4.36), s * .62 - .080, c.hi + .055), (x(-4.36), s * .62, c.hi + .105), (x(-4.36), s * .62 + .080, c.hi + .055), (x(-4.36), s * .62 + .085, c.hi - .02)], .024 if X.K.close() else .04)
        out.append(tube("LIFTING EYE", "body", P, .016, pick(9, 6, 4)))
        out += few(*[X.revolve("LIFTING EYE", "body", [(0, .010), (.030, .010), (.036, .004), (.036, 0)], 16, "z").moved(t=(x(-4.36), s * .62 + e * .084, c.hi)) for e in BOTH])
    # a dark strip across for lamps and camera
    zc, L, H = z(1.905), 1.02 * f.k, .088 * f.k
    u = np.linspace(-L, L, pick(25, 13, 3))
    o = np.array(rounded([(-L, zc - H), (L, zc - H), (L - .06, zc + H), (-L + .06, zc + H)], .03, pick(5, 2, 1)))
    strip = X.cross(o)
    ps = []
    for a, b in zip(u[:-1], u[1:]):                                   # in upright pieces, so that it bends with the casting
        for g in (strip ^ X.cross([(a, 0), (b, 0), (b, 9), (a, 9)])).to_polygons():
            T = np.asarray(X.m3.triangulate([g]), int)
            P = [c.on(q[0], q[1], .009) for q in g]
            ps.append(part("LAMP STRIP", "plastic", np.array([p_ for p_, _n in P]), T, 60))
            ps[-1].N = np.array([n_ for _p, n_ in P])
    face = X.whole(ps)
    t = face.T
    if np.einsum("ij,ij->i", np.cross(face.V[t[:, 1]] - face.V[t[:, 0]], face.V[t[:, 2]] - face.V[t[:, 0]]), face.N[t[:, 0]]).sum() < 0:
        face.T = t[:, ::-1]
    dense = np.concatenate([np.linspace(p_, q_, max(2, int(np.linalg.norm(q_ - p_) / pick(.08, .2, 1))), endpoint=False) for p_, q_ in zip(o, np.roll(o, -1, 0))])
    rim = np.array([[c.on(*p_, -.004)[0], c.on(*p_, .009)[0]] for p_ in dense])
    i = np.arange(len(rim))
    j = (i + 1) % len(i)
    V = rim.reshape(-1, 3)
    out += [face, part("LAMP STRIP", "plastic", V, np.concatenate([np.stack([2 * i, 2 * j, 2 * j + 1], 1), np.stack([2 * i, 2 * j + 1, 2 * i + 1], 1)])[:, ::-1 if _in(V, i, j) else 1], 40)]
    for s in BOTH:
        for y, mat in ((.86, "lens_red"), (.72, "lens_amber")):
            wh = K.against(*c.on(s * y * f.k, zc, .009))
            out.append(X.slab("TAIL LAMP", "blackpaint", rounded([(-.062, -.050), (.062, -.050), (.062, .050), (-.062, .050)], .020, pick(4, 2, 1)), K.FLAT, -.004, .010, .003, seg=1).moved(*wh))
            out.append(X.slab("TAIL LAMP", mat, rounded([(-.054, -.042), (.054, -.042), (.054, .042), (-.054, .042)], .016, pick(4, 2, 1)), K.FLAT, .006, .019, .006, seg=pick(2, 1, 1), both=False).moved(*wh))
    P, to = c.on(0, zc, .009)
    wh = K.against(P, to - [0, 0, .12])
    out += [X.slab("CAMERA", "blackpaint", rounded([(-.045, -.036), (.045, -.036), (.045, .036), (-.045, .036)], .012, pick(4, 2, 1)), K.FLAT, -.02, .050, .008, seg=pick(2, 1, 1)).moved(*wh), X.turned("CAMERA", "pane", [(0, 0), (.020, 0), (.018, .006), (0, .009)], pick(20, 8, 5)).moved(np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1, 0]]), (0, 0, .050)).moved(*wh)]
    # its name and signs lie on the bent surface
    let = X.bold("FR 22", .150)
    if let:
        out += wrapped([p.moved(t=(-X.bold_wide("FR 22", .150) / 2, -.075, 0)) for p in let], c, z(1.52))
        out += wrapped([p.moved(t=(.98, -.02, 0)) for p in K.sticker("warn", .12)], c, z(1.52))
    if X.K.close():
        out += wrapped([X.slab("STICKER", "signal", rounded([(.88, -.165), (1.08, -.165), (1.08, -.100), (.88, -.100)], .006, 2), K.FLAT, 0, .0006, 0), *[p.moved(t=(.898, -.143, .0006)) for p in K.letters("KEEP AWAY", .020, "ink", out=.0005)]], c, z(1.52))
        out += wrapped([p.moved(t=(-1.06, -.05, 0)) for p in X.plate_sign(["4900 KG"], .16, .07, rows=1)], c, z(1.52))
        for s in BOTH:                                                # reflectors; the plugs of its two bolts; the welds of its eyes
            out += wrapped([X.slab("REFLECTOR", "lens_red", rounded([(-.07, -.022), (.07, -.022), (.07, .022), (-.07, .022)], .008, 3), K.FLAT, 0, .006, .002, seg=1).moved(t=(s * .98 * f.k, 0, 0))], c, z(1.265))
            wh = K.against(*c.on(s * .46 * f.k, z(1.265), 0))
            out += [p.moved(*wh) for p in (X.slab("BOLT PLUG", "rubber", X.circle(0, 0, .046, 24), K.FLAT, -.006, .008, .004, seg=2), X.slab("BOLT PLUG", "rubber", X.circle(0, 0, .018, 14), K.FLAT, .007, .012, .002, seg=1))]
    m = Model(out)
    m.boxes = [((.5 * f.k, 2 * f.half, z(2.2) - z(1.05)), (x(-4.35), 0, (z(2.2) + z(1.05)) / 2))]
    return m


def _in(V, i, j) -> bool:
    """Does a rim's band look inwards?"""
    a = np.cross(V[2 * j] - V[2 * i], V[2 * j + 1] - V[2 * i])
    return float(np.einsum("ij,ij->i", a, V[2 * i] - V.mean(0)).sum()) < 0


def wrapped(ps, c, zc) -> list:
    """Flat thin pieces (u to the right, v up) laid on the counterweight's rear."""
    out = []
    for p in ps:
        q = p.moved(t=(0, 0, 0))
        got = [c.on(a, zc + b, w + .0009) for a, b, w in p.V]
        q.V = np.array([g[0] for g in got])
        n = np.array([g[1] for g in got])
        a = p.V[:, 0] / c.R
        u = np.stack([np.sin(a), -np.cos(a), 0 * a], 1)
        q.N = p.N[:, :1] * u + p.N[:, 1:2] * np.cross(n, u) + p.N[:, 2:] * n
        out.append(q)
    return out


ASKS = ("ring", "width", "n")
MODULES = (Body("excavator_house", "Upper part of a real one", house, weight=5, asks=ASKS, base="excavator_base",
                fields=(Field("handrails", "Handrails on the deck", (Option("both", "Both sides", 5), Option("right", "Right side only", 2), Option("none", "None", 1))),)), Drive("excavator_diesel", "Diesel under its hood", diesel, weight=5, asks=ASKS),
           Weight("excavator_cast", "Cast in one piece", weight, weight=5, asks=ASKS))
