"""The rear half of the site dumper whose driver's place turns (task 0891f, round 2): it drives with its engine first, like a small truck. A nose with an upright
grille between two lamps, over the wheels bent fenders, on them the hood as wide as the driver's place that stands on it: four posts with a roof, open or glazed.
Drawn from photographs and the maker's table (``tasks/0891/REF-dumpers.md``: wheels, overhang, width and height are the table's, the rest is measured in the
photographs); metres on the 9-tonner, whose wheels are .59 m: ``k`` = this one's against that."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, pick, prism, rounded, tube
from ..kit import FRONT, SIDE, TOP, Door, Model, rbox, solid
from ._kit import Bench, Body, Mount, Place
from ._skin import pressed
from .bodies import SIZES
from .site_dumper_bodies import frame, halves

STEEL = "alu_paint"                                                   # the light grey the frame is painted in


class At:
    """Where its things stand on this machine."""
    def __init__(self, v):
        self.k = k = v.tyre_r / .59
        self.w = .745 * k + .02                                       # half the hood's width
        self.xn, self.xf = v.rear + .055, v.waist - .80 * v.tyre_r / .53      # the nose's face, the edge to the tub
        self.zh, self.zd, self.floor = v.floor - .030, v.deck, v.floor        # the hood's lower and upper edge, where he stands
        self.c = self.w - .055                                        # half the frame's width


def ring_(o, by):
    return cross(o) - cross(K.grown(o, -by))


def fenders(b, v, g):
    """A bent sheet over each rear wheel, falling to the nose, and the dark side between it and the hood."""
    k, xw, wi = g.k, -v.wheelbase, halves(v)[1]
    P = np.array([(xw + .68 * k, 1.00 * k), (xw + .53 * k, g.zh - .035), (xw - .06 * k, g.zh - .030), (xw - .66 * k, .965 * k), (g.xn + .34 * k, .80 * k)])
    t = .016
    sheet = K._ccw(np.concatenate([P[:4], (P[:4] + [0, t])[::-1]]))
    y0, yo = wi - .05, v.width / 2 - .13 * k
    plan = [(P[0, 0] + .1, y0), (P[0, 0] + .1, yo), (xw - .20 * k, yo), (P[3, 0] - .03, g.w + .02), (P[3, 0] - .03, y0)]
    side = [(g.xn + .34 * k, .80 * k), tuple(P[3]), tuple(P[2]), tuple(P[1]), (xw + .53 * k, g.zh + .02), (g.xn + .34 * k, g.zh + .02)]
    lip = K._ccw(np.concatenate([P[:4] - [0, .055 * k], (P[:4] + [0, t])[::-1]]))
    for s in BOTH:
        Q = lambda o: prism(cross(K._ccw(np.array([(x, s * y) for x, y in o]))), TOP, 0, 3)      # noqa: E731
        M = prism(cross(sheet), SIDE, *sorted((s * y0, s * yo))) ^ Q(plan)
        if X.near():                                                  # its outer edge turned down
            inner = [(a, min(y, yo - .014) if i in (1, 2) else y - (.014 if i == 3 else 0)) for i, (a, y) in enumerate(plan)]
            M = M + ((prism(cross(lip), SIDE, *sorted((s * y0, s * yo))) ^ Q(plan)) - Q(inner))
        b.add(solid("FENDER", "greypaint", M, 32))
        b.add(X.slab("FENDER SIDE", "greypaint", side, SIDE, *sorted((s * (g.w - .045), s * (g.w - .012))), 0))
        b.add(X.slab("FENDER SIDE", "greypaint", [(P[0, 0] - .02, P[0, 1] - .16 * k), (P[0, 0] + .01, P[0, 1] - .16 * k), (P[0, 0] + .01, P[0, 1] + .01), (P[0, 0] - .02, P[0, 1] + .01)], SIDE, *sorted((s * y0, s * yo)), 0))


def hood(b, v, g):
    """What the driver's place stands on: open above, he stands sunk in it."""
    k, w = g.k, g.w
    xa = g.xn + .36 * k
    o = [(xa, -w), (g.xf, -w), (g.xf, w), (xa, w)]
    M = X.cushion(o, [0, .10 * k, .10 * k, 0], TOP, g.zh, g.zd, (.022, .045 * k), pick(8, 3, 1), pick(5, 2, 1))
    room = rounded([(g.xn + .20 * k, -g.c + .01), (g.xf - .06, -g.c + .01), (g.xf - .06, g.c - .01), (g.xn + .20 * k, g.c - .01)], .06, pick(5, 2, 1))
    M = M - prism(cross(room), TOP, g.floor, 4)
    b.add(solid("HOOD", "body", M, 32), X.slab("FLOOR", "rubber", K.grown(room, -.004), TOP, g.floor - .004, g.floor + .012, 0))
    if not X.near():
        return
    # the dark edge the frame stands on
    b.add(K.sheet("SILL", "blackpaint", ring_(K.grown(rounded([(g.xn + .20 * k, -g.c - .01), (g.xf - .035, -g.c - .01), (g.xf - .035, g.c + .01), (g.xn + .20 * k, g.c + .01)], .07, pick(6, 2, 1)), 0), .05), TOP, g.zd - .01, g.zd + .012, pick(.004, 0, 0), seg=1))
    h = g.zd - g.zh
    for s in BOTH:                                                    # mesh over the air's way in, a latch, a small vent, the seam before the nose
        y = s * w
        x1, x0 = g.xf - .13 * k, g.xf - .46 * k
        P = [(x0, g.zh + .14 * h), (x1, g.zh + .14 * h), (x1, g.zh + .74 * h), (x0, g.zh + .74 * h)]
        b.add(X.slab("SIDE VENT", "blackpaint", rounded(P, .015, pick(3, 1, 1)), SIDE, *sorted((y - s * .004, y + s * .005)), pick(.003, 0, 0), seg=1))
        n, m = pick(12, 6, 1), pick(10, 0, 0)
        for i in range(n):
            x = x0 + .02 + (x1 - x0 - .04) * (i + .5) / n
            b.add(rbox("SIDE VENT", "body", ((x1 - x0) / n * .42, .003, .6 * h - .04), (x, y + s * .0065, g.zh + .44 * h), 0, 0))
        for i in range(m):
            z = g.zh + .14 * h + .02 + (.6 * h - .04) * (i + .5) / m
            b.add(rbox("SIDE VENT", "body", (x1 - x0 - .04, .002, .6 * h / m * .42), ((x0 + x1) / 2, y + s * .0088, z), 0, 0))
        xl = x0 - .16 * k
        b.add(pressed("LATCH", "blackpaint", [(xl - .075 * k, g.zh + .20 * h), (xl + .075 * k, g.zh + .20 * h), (xl + .075 * k, g.zh + .30 * h), (xl - .075 * k, g.zh + .30 * h)], .018 * k, SIDE, *sorted((y - s * .004, y + s * .024)), (0, .008) if s > 0 else (.008, 0), pick(4, 1, 1), pick(3, 1, 1)))
        xv = xl - .30 * k
        b.add(X.slab("SIDE VENT", "blackpaint", rounded([(xv - .11 * k, g.zh + .12 * h), (xv + .11 * k, g.zh + .12 * h), (xv + .11 * k, g.zh + .27 * h), (xv - .11 * k, g.zh + .30 * h)], .01, pick(2, 1, 1)), SIDE, *sorted((y - s * .004, y + s * .004)), 0))
        b.add(*X.badge(f"FR {v.lifts:g}", xv - .18 * k, xl + .05 * k, g.zh + .50 * h, g.zh + .78 * h, y, s))


def nose(b, v, g):
    """The engine's front: two pressed parts one above the other round a slanting opening, upright bars in it, a dark field with its name above them."""
    k, w, xn = g.k, g.w + .012, g.xn
    z0, zs, z1 = .600 * k, .900 * k, g.zd
    r, xa = .165 * k, xn + .372 * k
    o = [(xn, -w), (xn, w), (xa, w), (xa, -w)]
    zt, zb, zm = z1 - .125 * k, .725 * k, z1 - .415 * k
    H = [(-.500 * k, zb), (.500 * k, zb), (.605 * k, zt), (-.605 * k, zt)]
    hole = prism(cross(rounded(H, .045 * k, pick(5, 2, 1))), FRONT, xn - .2, xn + .075 * k)
    room = prism(cross([(xn + .20 * k, -g.c + .01), (xa + .1, -g.c + .01), (xa + .1, g.c - .01), (xn + .20 * k, g.c - .01)]), TOP, g.floor, 4)
    for za, zc, e in ((z0, zs - .003, (.050 * k, .006)), (zs + .003, z1, (.006, .055 * k))):
        M = X.cushion(o, [r, r, 0, 0], TOP, za, zc, e, pick(10, 5, 1), pick(6, 2, 1))
        b.add(solid("NOSE", "body", M - hole - room if X.near() else M - room, 32))
    if not X.near():
        b.add(X.slab("GRILLE", "blackpaint", H, FRONT, xn - .004, xn + .004, 0))
        return
    b.add(rbox("NOSE", "dark", (.012, 2 * w - .1, .02), (xn + .05, 0, zs), 0, 0), X.slab("GRILLE", "dark", K.grown(np.array(H), -.002), FRONT, xn + .066 * k, xn + .078 * k, 0))
    at = lambda z: .500 * k + .105 * k * (z - zb) / (zt - zb)         # noqa: E731    half the opening's width
    b.add(X.slab("NAME FIELD", "greypaint", rounded([(-at(zm) + .012, zm + .012), (at(zm) - .012, zm + .012), (at(zt) - .014, zt - .012), (-at(zt) + .014, zt - .012)], .025 * k, pick(4, 1, 1)), FRONT, xn + .010, xn + .070 * k, pick(.004, 0, 0), seg=1))
    n = 17 if K.close() else 9
    for i in range(n):                                                # each bar as long as the opening is there
        y = (i - (n - 1) / 2) * 1.06 * k / n
        lo = zb + .012 if abs(y) < .47 * k else zb + (abs(y) - .47 * k) / (.105 * k) * (zt - zb) + .06 * k
        b.add(X.slab("GRILLE", "blackpaint", [(xn + .012, y - .010 * k), (xn + .070 * k, y - .016 * k), (xn + .070 * k, y + .016 * k), (xn + .012, y + .010 * k)], TOP, lo, zm + .002, 0))
    zc = (zm + zt) / 2 + .002
    b.add(X.slab("PLATE", "white", rounded([(-.225 * k, zc - .066 * k), (.225 * k, zc - .066 * k), (.225 * k, zc + .066 * k), (-.225 * k, zc + .066 * k)], .012, pick(3, 1, 1)), FRONT, xn + .003, xn + .014, pick(.002, 0, 0), seg=1))
    t = X.bold(f"FR {v.lifts:g}", .078 * k)
    if t:
        W_ = K.against((xn + .0024, 0, zc - .039 * k), (-1, 0, 0))
        m = min(p.V[:, 0].min() for p in t) + max(p.V[:, 0].max() for p in t)
        for p in t:
            p.mat = "ink"
        b.add(*[p.moved(t=(-m / 2, 0, 0)).moved(*W_) for p in t])
    b.add(*few([X.screw((xn + .010, s * (at(z) - .035 * k), z), (-1, 0, 0), .014, "zinc", washer=False) for s in BOTH for z in (zm + .045 * k, zt - .045 * k)]))
    for z in (.02, .10):                                              # the jaw it is towed by
        b.add(X.slab("TOW JAW", "castiron", rounded([(xn + .12, -.10 * k), (xn + .12, .10 * k), (v.rear, .055 * k), (v.rear, -.055 * k)], .02, 2), TOP, z0 - .04 * k + z * k, z0 - .04 * k + (z + .024) * k, 0))
    b.add(tube("TOW PIN", "steel", [(v.rear + .035, 0, z0 - .05 * k), (v.rear + .035, 0, z0 + .10 * k)], .013 * k, pick(14, 6, 4)))


def lamps(b, v, g):
    """A lamp on an arm at each corner of the nose: white to drive by, below it red and amber."""
    k = g.k
    x, y, z, h = g.xn + .30 * k, g.w + .125 * k, 1.045 * k, .36 * k
    for s in BOTH:
        c = "L" if s > 0 else "R"
        o = [(x - .075 * k, z - h / 2), (x + .075 * k, z - h / 2 + .03 * k), (x + .085 * k, z + h / 2 - .02 * k), (x - .065 * k, z + h / 2)]
        b.add(X.slab("LAMP CASE", "blackpaint", o, SIDE, *sorted((s * (y - .082 * k), s * (y + .082 * k))), 0) if K.light() else pressed("LAMP CASE", "blackpaint", o, .020 * k, SIDE, *sorted((s * (y - .082 * k), s * (y + .082 * k))), .012 * k, pick(4, 1, 1), pick(3, 1, 1)))
        b.add(rbox("LAMP ARM", "blackpaint", (.09 * k, .10 * k, .12 * k), (x + .02 * k, s * (g.w + .022 * k), z), .008 if K.close() else 0, 1))
        xf = x - .0765 * k
        b.lamp("WORK LAMP", f"work_rear.{c}", "work", (.016, .128 * k, .150 * k), (xf + .004, s * y, z + .080 * k), (-1, 0, 0), .006, "lens_white")
        for i, (nm, fn, m) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
            b.lamp("REAR LAMP", f"{nm}.{c}", fn, (.016, .128 * k, .042 * k), (xf - .001, s * y, z - (.028 + .050 * i) * k), (-1, 0, 0), .005, m, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))


def ladder(b, v, g):
    """Up on the right behind the wheel: two steps between hanging sheets."""
    k = g.k
    y0, y1 = g.w - .05, g.w + .235 * k
    x0, x1 = g.xn + .07 * k, g.xn + .36 * k
    z1 = .86 * k
    for x in (x0, x1):
        b.add(X.slab("LADDER", "blackpaint", rounded([(-y1, .36 * k), (-y0 - .10 * k, .36 * k), (-y0, z1 - .10 * k), (-y0, z1), (-y1 + .06 * k, z1)], .02, pick(3, 1, 1)), FRONT, x - .006, x + .006, 0))
    for z in (.385 * k, .625 * k):
        b.add(rbox("STEP TREAD", "blackpaint", (x1 - x0, .17 * k, .022), ((x0 + x1) / 2, -(y1 - .10 * k), z), 0, 0))
        b.add(*few([rbox("STEP TREAD", "zinc", (x1 - x0 - .03, .010, .006), ((x0 + x1) / 2, -(y1 - (.04 + .04 * i) * k), z + .013), 0, 0) for i in range(4)]))


@drawn
def rear(v):
    b, g = Bench(v), At(v)
    k, wi, yf = halves(v)
    xw, q = -v.wheelbase, g.k
    frame(b, k, v.waist, v.waist - .60 * k, .43 * k, v.arm[2] - .10 * k, yf, True, "REAR FRAME")
    if X.near():
        b.add(*(rbox("CYLINDER FOOT", "greypaint", (.09 * k, .11 * k, .018 * k), (v.waist - .34 * k, yf + .055 * k, .62 * k + e * .036 * k), 0, 0) for e in BOTH))
    yb = wi - .035
    xc = v.waist - .52 * k
    b.add(X.slab("REAR FRAME", "greypaint", [(g.xf - .05, .62 * k), (xc - .06 * k, .62 * k), (xc - .06 * k, .96 * k), (g.xf - .05, g.zh + .01)], SIDE, -yf, yf, 0))
    o = [(g.xf - .03, .62 * k), (g.xf - .03, g.zh + .01), (g.xn + .20 * q, g.zh + .01), (g.xn + .20 * q, .62 * q)]
    b.add(X.slab("REAR FRAME", "greypaint", o, SIDE, -yb, yb, pick(.008, 0, 0), seg=1))
    b.add(rbox("AXLE SEAT", "castiron", (.24 * k, 2 * yf + .10 * k, .14 * k), (xw, 0, v.rear_r + .11 * k), 0, 0))
    fenders(b, v, g)
    hood(b, v, g)
    nose(b, v, g)
    lamps(b, v, g)
    if not K.light():
        ladder(b, v, g)
    b.boxes = [((g.xf - g.xn, 2 * g.w, g.floor - .62 * q), ((g.xf + g.xn) / 2, 0, (g.floor + .62 * q) / 2))]
    return b.done()


# ------------------------------------------------------------------------------------------------- the frame he sits in
def corners(v, g):
    """The four posts' feet and heads: [x, half y, z]."""
    lo, hi = g.zd + .008, v.top - .045
    f, r = g.xf - .072, g.xn + .245 * g.k
    return {"f": (np.array([f, g.c - .015, lo]), np.array([f - .035, g.c - .075, hi])), "r": (np.array([r, g.c - .015, lo]), np.array([r + .085, g.c - .075, hi]))}


def beam(name, a, b, wide, high, up=(0, 0, 1.0), mat=STEEL):
    """A square tube from one place to another."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    x = d / L
    y = K.unit(*np.cross(up, x))
    e = .010 if K.close() else 0
    o = [(-wide / 2, -high / 2), (wide / 2, -high / 2), (wide / 2, high / 2), (-wide / 2, high / 2)]
    p = X.slab(name, mat, rounded(o, e, 3) if e else o, K.FLAT, 0, L, 0)
    return p.moved(np.stack([y, np.cross(x, y), x], 1), a)


def pane_of(name, P, inset):
    """A pane in the plane through three corners: ``P`` = its outline's corners in order, seen from outside."""
    P = np.asarray(P, float)
    u = K.unit(*(P[1] - P[0]))
    n = K.unit(*np.cross(P[1] - P[0], P[2] - P[0]))
    R = np.stack([u, np.cross(n, u), n], 1)
    q = (P - P[0]) @ R
    return X.pane(name, K.grown(rounded(q[:, :2], .05, pick(5, 2, 1)), -inset), (R, P[0]))


def place(glazed):
    @drawn
    def make(v):
        b, g = Bench(v), At(v)
        C, k = corners(v, g), g.k
        S = lambda p, s: p * [1, s, 1]                                # noqa: E731
        m = Model([])
        for s in BOTH:
            for i in "fr":
                a, h = C[i]
                b.add(beam("FRAME POST", S(a, s), S(h, s), .055, .070, (1.0, 0, 0)))
            b.add(beam("ROOF BEAM", S(C["f"][1], s) + [.035, 0, 0], S(C["r"][1], s) - [.035, 0, 0], .050, .075), beam("SILL BEAM", S(C["f"][0], s), S(C["r"][0], s), .045, .030))
        for i, q in (("f", 1), ("r", -1)):
            a, h = C[i]
            b.add(beam("ROOF BEAM", S(h, -1), S(h, 1), .070, .075), beam("SILL BEAM", S(a, -1), S(a, 1), .045, .030))
        x0, x1 = C["r"][1][0], C["f"][1][0]
        zt, y = C["f"][1][2], C["f"][1][1]
        for u in (.36, .68):
            b.add(rbox("ROOF BEAM", STEEL, (.045, 2 * y - .04, .045), (x0 + (x1 - x0) * u, 0, zt), 0, 0))
        b.add(X.slab("ROOF", "body" if glazed else "greypaint", rounded([(x0 + .02, -y + .01), (x1 - .02, -y + .01), (x1 - .02, y - .01), (x0 + .02, y - .01)], .03, pick(3, 1, 1)), TOP, zt + .022, zt + .040, pick(.004, 0, 0), seg=1))
        f0, f1, r0, r1 = (C[i][j] for i in "fr" for j in (0, 1))
        if glazed:
            e = np.array([0, .018, 0])
            up = np.array([0, 0, .03])
            m.parts += pane_of("FRONT", [S(f0, -1) + up, S(f0, 1) + up, S(f1, 1) - up, S(f1, -1) - up], .022)
            m.parts += pane_of("REAR", [S(r0, 1) + up, S(r0, -1) + up, S(r1, -1) - up, S(r1, 1) - up], .022)
            m.parts += pane_of("SIDE", [S(f0, 1) + up + e, S(r0, 1) + up + e, S(r1, 1) - up + e, S(f1, 1) - up + e], .022)
            if X.near():                                              # the wiper on the pane he looks through as he drives
                n = K.unit(*np.cross(r1 - r0, [0, 1.0, 0]))
                n = n if n[0] < 0 else -n
                a, t = r0 * [1, 0, 1] + [0, -.10, .10] + n * .035, r0 * [1, 0, 1] * .45 + r1 * [1, 0, 1] * .55 + [0, .22, 0] + n * .035
                b.add(tube("WIPER", "blackpaint", [a, t], .007, pick(7, 4, 3)), rbox("WIPER MOTOR", "blackpaint", (.05, .10, .06), a - n * .012, .006 if K.close() else 0, 1))
                w = K.unit(*(r1 - r0) * [1, 0, 1])
                b.add(tube("WIPER", "seal", [t - w * .26, t + w * .26], .007, pick(6, 4, 3)))
        elif X.near():                                                # a bar at each side to hold on to
            u = .34
            for s in BOTH:
                b.add(tube("HAND RAIL", STEEL, [S(f0 + (f1 - f0) * u, s), S(r0 + (r1 - r0) * u, s)], .014, pick(12, 6, 4)))
        if X.near():
            for s in BOTH:                                            # a mirror on a bow at both upper corners of the nose's side
                p = S(r1, s) + [-.03, s * .03, -.03]
                b.add(tube("MIRROR ARM", "blackpaint", K.through([p, p + [-.02, s * .06, .07], p + [-.10, s * .20, .09], p + [-.13, s * .27, .06], p + [-.13, s * .28, -.05]], pick(.02, .06, 1)), .0095, pick(9, 5, 3)))
                w = K.against(p + [-.150, s * .28, -.17], (-1, -s * .12, 0))
                o = [(-.075, -.135), (.075, -.135), (.075, .135), (-.075, .135)]
                b.add(K.laid(pressed("MIRROR", "plastic", o, .030, K.FLAT, -.045, 0, (.020, .004), pick(6, 2, 1), pick(4, 2, 1)), w), K.laid(X.slab("MIRROR GLASS", "mirror", K.grown(rounded(o, .030, pick(5, 2, 1)), -.008), K.FLAT, 0, .0015, 0), w))
            a = S(r0, -1) + [-.10 * k, -.075, 0]                      # the rail one climbs up by, red to be seen
            b.add(tube("HAND RAIL", "gasred", K.through([a + [.05, .06, .56], a + [0, 0, .58], a + [-.02, -.01, .50], a + [-.02, -.01, -.16], a + [0, .035, -.24]], pick(.02, .08, 1)), .016, pick(12, 6, 4)))
        b.out += m.parts
        out = b.done()
        out.far = [rbox("ROOF", "greypaint", (x1 - x0, 2 * y, .06), ((x0 + x1) / 2, 0, zt), 0, 0)]
        return out
    return make


def mounts(v):
    g = At(v)
    C = corners(v, g)
    x0, x1, z = C["r"][1][0], C["f"][1][0], C["f"][1][2] + .036
    return {"roof_front": Mount((x1 - .30, 0.0, z), (0, 0, 1), g.c - .20), "roof_rear": Mount((x0 + .22, 0.0, z), (0, 0, 1), g.c - .20), "post_l": Mount((C["f"][0][0], g.c + .012, g.zd + .5), (0, 1, 0), .06)}


ASKS = ("floor", "top", "deck", "rear", "waist", "tyre_r", "seat", "room")
MODULES = (Body("dual_body", "Nose with a grille, he sits above it", rear, weight=5, asks=(*SIZES, "n", "waist", "lifts", "top"), base="site_front"),
           Place("dual_frame", "Open frame with a roof", place(False), weight=5, asks=ASKS, mounts=mounts, gives=("roof",)), Place("dual_cab", "Frame with panes", place(True), weight=3, asks=ASKS, mounts=mounts, gives=("roof",)))
