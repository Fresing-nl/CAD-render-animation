"""What a terminal tractor pulls (task 0891e): the yard's container trailer with its sloping guides, and the low roll trailer for a ship's ramp on its swan neck.

0 = the king pin at the coupling plate's upper side; the trailer lies behind it, towards -x. It turns about its king pin by itself (``turn``), rides on the
plate as that lifts and tips, and its wheels stay on the road. Sizes: ``tasks/0891/REF-port.md``. Every piece is drawn from its own table of sizes.
"""
from __future__ import annotations

import math

import numpy as np

from .. import port_kit as X
from ..kit import FRONT, SIDE, TOP, cross, m3, plate as sheet_, prism, rbox, revolve, solid, tube as plain
from ..machines import bent
from ..machine_parts.port_tractor import COUPLED, TOP_Z, outlet, truck_rim, truck_tyre
from ..port_kit import BOTH, K, drawn, few, pick, rounded, tube
from ._kit import Field, Line, Move, Node, Option, Put, Rig, Tool, goods, pieces, plus, put

BED = 1.50                              # the yard trailer's bed over the road
NOSE = .62                              # the box's front before the king pin
R, W = .53, .30                         # its tyres
FT40, FT45, FT20 = 12.192, 13.716, 6.058
DECK, FRONT_X, LONG_R, WIDE_R = .80, -2.16, 12.20, 2.59      # the roll trailer: its deck over the road, its front behind the king pin, length, width
RS, WS = .28, .40
FOOT = .003                             # the legs' feet over the road with the plate all the way down: the trailer stands on them, the lift takes them off


def h(z: float) -> float:
    """A height over the road, seen from the king pin."""
    return z - TOP_Z


COATS = (Option("gasred", "Red", 3), Option("chassis", "Dark grey", 2), Option("signal", "Yellow", 2), Option("orange_plate", "Orange", 2))


# --------------------------------------------------------------------------------------------- the yard's container trailer
def yard_x(D):
    """The middle of its two axles, its rear end, its legs."""
    return NOSE - D + 2.05, NOSE - D - .17, -2.72


@drawn
def yard(v):
    D, mat = v.sizes
    xa, xr, xl = yard_x(D)
    yr, xf = .47, NOSE + .02
    zt, zb = h(BED) - .075, h(BED)                                    # the rails' upper side, the bed
    top = [(xr + .10, zt), (xf - .08, zt)]
    low = [(xr + .10, h(1.06)), (-2.95, h(1.06)), (-2.45, h(1.10)), (-2.02, .030), (xf - .08, .030)]
    out = []
    for s in BOTH:                                                    # two I-beams, deep behind the neck
        web = [*low, *top[::-1]]
        if not X.near():
            out.append(X.slab("RAIL", mat, web, SIDE, *sorted((s * (yr - .06), s * (yr + .06))), 0))
            continue
        cut = [rounded([(x, h(1.17)), (x + .34, h(1.17)), (x + .34, h(1.31)), (x, h(1.31))], .07, 5) for x in np.arange(xa + 1.6, -3.4, .95)] if K.close() else ()
        out.append(X.slab("RAIL", mat, web, SIDE, s * yr - .006, s * yr + .006, 0, holes=cut))
        w = .070
        out.append(X.slab("RAIL FLANGE", mat, np.concatenate([X.lean(np.array(top)), X.shifted(np.array(top), -.014)[::-1]]), SIDE, s * yr - w, s * yr + w, pick(.003, 0, 0), seg=1))
        q = rounded_line(low)
        out.append(X.slab("RAIL FLANGE", mat, np.concatenate([X.shifted(q, .014), q[::-1]]), SIDE, s * yr - w, s * yr + w, pick(.003, 0, 0), seg=1))
        if K.close():
            for x in np.arange(xa - 1.0, -2.9, 1.15):                   # ribs between the flanges
                out.append(rbox("RAIL RIB", mat, (.010, .055, zt - h(1.06) - .03), (x, s * (yr + .034), (zt + h(1.06)) / 2), 0, 0))
    # the beams across: at the box's corners, under the 20 ft boxes' ends, a few more
    c40 = [NOSE - .09, NOSE - D + .09]
    mids = [NOSE - D / 2 + .16, NOSE - D / 2 - .16]
    more = [-1.55, -3.70, (mids[1] + xa) / 2 + .2]
    for x in [*c40, *mids]:
        out += cross_beam(x, mat, zb, yr, True)
    for x in more:
        out += cross_beam(x, mat, zb - .018, yr, False)
    for x in (NOSE - .35, NOSE - D * .29, mids[0] + .62, mids[1] - .62, NOSE - D * .71, NOSE - D + .35):
        for s in BOTH:
            out += guide(x, s, mat, zb)
    for s in BOTH:                                                    # the thin beam along each side
        if X.near():
            out.append(rbox("SIDE BEAM", mat, (c40[0] - c40[1] - .12, .05, .09), ((c40[0] + c40[1]) / 2, s * 1.165, zb - .085), .004 if K.close() else 0, 1))
        for x, way in ((xf + .015, 1), (NOSE - D - .035, -1)):        # what stops the box in front and behind
            o = np.array([(0, zb - .15), (0, zb + .16), (way * .10, zb + .34), (way * .112, zb + .335), (way * .014, zb + .15), (way * .014, zb - .15)]) + [x, 0]
            out.append(X.slab("END GUIDE", mat, rounded(o, [0, .06, 0, 0, .06, 0], 5) if K.close() else o if X.near() else o[[0, 1, 2, 5]], SIDE, s * .78 - .16, s * .78 + .16, pick(.003, 0, 0)))
            if X.near():
                out += [X.slab("GUIDE RIB", mat, np.array([(way * .014, zb - .15), (way * .014, zb + .14), (way * .098, zb + .30), (way * .075, zb + .10)]) + [x, 0], SIDE, s * .78 + e - .005, s * .78 + e + .005, 0) for e in (-.10, .10)]
                out.append(rbox("GUIDE FOOT", mat, (.12, .34, .06), (x - way * .045, s * .78, zb - .13), 0, 0))
    out += king(mat, yr, zt)
    out += tail_(xr, mat, zb)
    if X.near():                                                      # the air tank, the pipes along the rail, the axles' hangers
        out.append(revolve("AIR TANK", "blackpaint", [(0, -.36), (.055, -.354), (.088, -.338), (.110, -.312), (.118, -.28), (.118, .28), (.110, .312), (.088, .338), (.055, .354), (0, .36)] if K.close() else [(0, -.36), (.08, -.345), (.108, -.315), (.118, -.28), (.118, .28), (.108, .315), (.08, .345), (0, .36)], pick(20, 9, 5), "x").moved(t=(xa + 2.1, 0, h(1.20))))
        for s in BOTH:
            for x in (xa + 1.235, xa, xa - 1.235):                      # two plates with the springs' ends moving between them
                out += [X.slab("SPRING HANGER", mat, np.array([(-.17, h(1.062)), (.17, h(1.062)), (.10, h(.665)), (-.10, h(.665))]) + [x, 0], SIDE, *sorted((s * (yr + e * .046), s * (yr + e * .055))), 0) for e in BOTH]
        for i, m_ in enumerate(("red_hose", "yellow_hose")):
            P = [(xf - .10, -.10 - .06 * i, zt - .05), (-1.9, -.10 - .06 * i, zt - .05), (-2.4, -.36 - .03 * i, h(1.13)), (xa + 1.9, -.36 - .03 * i, h(1.13))]
            out.append(tube("AIR PIPE", m_, bent(P, .30, pick(8, 5, 2)), .008, pick(7, 4, 3)))
    if K.close():
        out += X.written("60 t", .07, ((c40[0] + c40[1]) / 2 + 1.90, 1.1906, zb - .087), (0, 1.0, 0), mat="white")
        out += X.written("60 t", .07, ((c40[0] + c40[1]) / 2 + 1.90, -1.1906, zb - .087), (0, -1.0, 0), mat="white")
    return out


def rounded_line(P, r=.18):
    """The lower flange's line with its bends."""
    P = [np.asarray(p, float) for p in P]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        d = min(r, .4 * np.linalg.norm(a - b), .4 * np.linalg.norm(c - b))
        n = pick(5, 2, 1)
        p, q = b + u * d, b + w * d
        out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in np.linspace(0, 1, n + 1)]
    return np.array([*out, P[-1]])


def cross_beam(x, mat, zb, yr, corner) -> list:
    """An outrigger to both sides: deep between the rails, running out thin; pads where a box's corners stand."""
    y1, d = 1.19, .10
    o = [(-y1, zb - .13), (-yr - .08, zb - .24), (yr + .08, zb - .24), (y1, zb - .13), (y1, zb - .012), (-y1, zb - .012)]
    if not X.near():
        return [X.slab("CROSS BEAM", mat, [(-y1, zb - .2), (y1, zb - .2), (y1, zb), (-y1, zb)], FRONT, x - d / 2, x + d / 2, 0)]
    out = [X.slab("CROSS BEAM", mat, o, FRONT, x - e - .006, x - e + .006, 0) for e in ((-.055, .055) if corner else (0,))]
    out.append(rbox("CROSS BEAM", mat, (.16 if corner else .10, 2 * y1, .012), (x, 0, zb - .0061), .003 if K.close() else 0, 1))
    if K.close():
        for s in BOTH:
            a, b = np.array([s * (yr + .08), zb - .24]), np.array([s * y1, zb - .13])
            out.append(X.slab("CROSS BEAM", mat, K._ccw(np.array([a, b, b + [0, -.012], a + [0, -.012]])), FRONT, x - .08 if corner else x - .05, x + .08 if corner else x + .05, 0))
    if corner:
        for s in BOTH:
            out.append(rbox("BOX PAD", "worn", (.17, .19, .010), (x, s * 1.09, zb - .004 + .0005), .003 if K.close() else 0, 1))
    return out


def guide(x, s, mat, zb) -> list:
    """A plate that leads a box down onto the bed: upright beside it, then leaning out, with two ribs behind."""
    w = .17
    q = np.array([(1.238, zb - .14), (1.238, zb + .10), (1.395, zb + .40), (1.408, zb + .394), (1.252, zb + .096), (1.252, zb - .14)]) * [s, 1]
    if not X.near():
        return [X.slab("GUIDE", mat, K._ccw(q[[0, 2, 3]]), FRONT, x - w, x + w, 0)]
    out = [X.slab("GUIDE", mat, K._ccw(rounded(q, [0, .06, 0, 0, .06, 0], 5) if K.close() else q), FRONT, x - w, x + w, pick(.003, 0, 0))]
    for e in (-.11, .11):
        out.append(X.slab("GUIDE RIB", mat, K._ccw(np.array([(1.2505, zb - .14), (1.300, zb - .13), (1.398, zb + .30), (1.389, zb + .36), (1.2505, zb + .092)]) * [s, 1]), FRONT, x + e - .005, x + e + .005, 0))
    out.append(rbox("GUIDE FOOT", mat, (.28, .11, .05), (x, s * 1.196, zb - .105), 0, 0))
    if K.close():                                                     # rubbed bright where the boxes slide down
        a, b = np.array([1.238 * s, zb + .13 - .03]), np.array([1.395 * s, zb + .40])
        d = (b - a) / np.linalg.norm(b - a)
        nn = np.array([-abs(d[1]) * s, abs(d[0])])                  # its side to the box
        c = a + (b - a) * .55 + nn * .0008
        out.append(rbox("GUIDE WEAR", "worn", (.27, .20, .0014), (0, 0, 0), 0, 0).moved(np.array([[1.0, 0, 0], [0, d[0], nn[0]], [0, d[1], nn[1]]]), (x, c[0], c[1])))
    return out


def king(mat, yr, zt) -> list:
    """The plate that lies on the tractor's, and the king pin in its middle."""
    out = [X.slab("RUB PLATE", "greased" if X.near() else mat, rounded([(-1.05, -yr - .03), (.60, -yr - .03), (.60, yr + .03), (-1.05, yr + .03)], .05, pick(3, 1, 1)), TOP, 0, .012, 0)]
    if not X.near():
        return out
    out += [X.slab("NECK BEAM", mat, [(-yr + .01, .012), (yr - .01, .012), (yr - .01, .17), (-yr + .01, .17)], FRONT, x - .005, x + .005, 0) for x in (-.95, -.42, .10, .52)]
    out.append(revolve("KING PIN", "steel", [(0, -.082), (.030, -.082), (.0355, -.076), (.0355, -.056), (.0254, -.052), (.0254, -.022), (.0365, -.018), (.0365, .010), (0, .010)], pick(24, 10, 5), "z"))
    return out


def tail_(xr, mat, zb) -> list:
    """The beam behind: warning stripes, no lamps."""
    y = 1.20
    out = [rbox("END BEAM", mat, (.14, 2 * y, .20), (xr + .072, 0, zb - .25), .008 if K.close() else 0, 2)]
    where = K.plane((xr + .002, 0, zb - .25), (0, -1.0, 0), (0, 0, 1.0))
    for s in BOTH:
        a, b = sorted((s * .42, s * (y - .03)))
        out += X.stripes("STRIPES", [(a, -.075), (b, -.075), (b, .075), (a, .075)], where, .10, 1.0 * s, ("gasred", "white")) if X.near() else []
    if X.near():
        for s in BOTH:                                                # rubber the crane's trucks may touch
            out.append(rbox("BUFFER", "rubber", (.09, .11, .24), (xr - .042, s * .30, zb - .26), .014 if K.close() else 0, 3))
    return out


@drawn
def yard_legs(v):
    """The two legs it stands on when it is left: a foot plate on a square tube in a tube, braces, the crank. 0 = the king pin's height over their middle."""
    (mat,) = v.sizes
    out, y, zt = [], .62, h(1.30)
    for s in BOTH:
        if not X.near():
            out.append(rbox("LEG", mat, (.12, .12, zt - h(.02)), (0, s * y, (zt + h(.02)) / 2), 0, 0))
            continue
        out += [rbox("LEG", mat, (.13, .13, .70), (0, s * y, h(.95)), pick(.010, 0, 0), 2), rbox("LEG", "zinc", (.10, .10, .60), (0, s * y, h(.38)), pick(.008, 0, 0), 2),
                X.slab("LEG FOOT", mat, [(-.13, h(FOOT)), (.13, h(FOOT)), (.13, h(FOOT + .02)), (.05, h(FOOT + .08)), (-.05, h(FOOT + .08)), (-.13, h(FOOT + .02))], SIDE, s * y - .12, s * y + .12, pick(.004, 0, 0), angle=30),
                rbox("LEG PLATE", mat, (.20, .10, .34), (0, s * (y - .10), h(1.14)), 0, 0)]
        P = [(0, s * (y - .02), h(.86)), (-.62, s * .47, h(1.085))]
        out.append(sheet_strip("LEG BRACE", mat, P, .06))
        if K.close():
            for z in (h(1.02), h(1.26)):
                for x in (-.075, .075):
                    out += X.screw((x, s * (y - .049), z), (0, s, 0), .012) if abs(x) > .066 else []
    if X.near():
        out += [tube("LEG SHAFT", "zinc", [(.0, -y, h(1.18)), (.0, y, h(1.18))], .016, pick(10, 5, 3)), sheet_strip("LEG BRACE", mat, [(.0, -y + .05, h(.88)), (.0, y - .05, h(1.09))], .05)]
        P = [(0, y + .06, h(1.18)), (0, y + .20, h(1.18)), (0, y + .20, h(.98)), (0, y + .30, h(.98))]
        P = bent(P, .035, pick(7, 9, 2))
        out.append(tube("LEG CRANK", "zinc", P, .011, pick(8, 4, 3)))
    return out


def sheet_strip(name, mat, P, w):
    a, b = np.array(P[0], float), np.array(P[1], float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.cross(d, [1.0, 0, 0]) if abs(d[0]) < .7 else np.cross(d, [0, 0, 1.0])
    n /= np.linalg.norm(n)
    u = np.cross(n, d)
    M = np.stack([d, u, n], 1)
    return rbox(name, mat, (np.linalg.norm(b - a), w, .010), (0, 0, 0), 0, 0).moved(M, (a + b) / 2)


@drawn
def yard_axles(v):
    """Two axles on leaf springs with a rocker between them. 0 = between the wheels at their middle."""
    (mat, half) = v.sizes
    out = []
    for x in (.655, -.655):
        if not X.near():
            out.append(rbox("AXLE", "chassis", (.13, 2 * half, .13), (x, 0, 0), 0, 0))
            continue
        out.append(rbox("AXLE", "chassis", (.14, 1.28, .14), (x, 0, 0), .016 if K.close() else 0, 4))
        out.append(tube("AXLE", "chassis", [(x, -half - .13, 0), (x, half + .13, 0)], .055, pick(16, 8, 4)))
        for s in BOTH:
            y = s * .47
            L = .60 if K.close() else .58
            for k in range(pick(5, 2, 1)):
                l_ = L * (1 - .17 * k)
                a = np.linspace(-l_, l_, pick(11, 5, 3))
                P = [(x + e, y, .165 - .013 * k + .055 * (e / L) ** 2) for e in a]
                out.append(X.bar("LEAF SPRING", "castiron", P, [(-.0058, -.038), (.0058, -.038), (.0058, .038), (-.0058, .038)], (0, 0, 1.0), angle=30) if X.near() else plain("LEAF SPRING", "castiron", P, .018, 4, flat=3.0))
            out.append(rbox("SPRING SEAT", "castiron", (.16, .11, (zs := .160 - .013 * (pick(5, 2, 1) - 1)) - .058), (x, y, (zs + .058) / 2), .006 if K.close() else 0, 1))
            if K.close():
                for e in BOTH:
                    out.append(tube("SPRING BOW", "zinc", bent([(x + e * .06, y - .050, -.10), (x + e * .06, y - .050, .165), (x + e * .06, y, .182), (x + e * .06, y + .050, .165), (x + e * .06, y + .050, -.10)], .03, 3), .009, 5))
                out.append(rbox("SPRING PLATE", "castiron", (.18, .14, .018), (x, y, -.082), .004, 1))
                out.append(revolve("BRAKE CYLINDER", "blackpaint", [(0, -.09), (.07, -.085), (.078, -.02), (.086, -.015), (.086, .015), (.078, .02), (.072, .08), (0, .09)], 16, "x").moved(t=(x + .17, s * .27, .06)))
                out.append(tube("BRAKE ROD", "steel", [(x + .09, s * .27, .06), (x + .03, s * .27, -.07)], .009, 6))
                out.append(tube("BRAKE SHAFT", "steel", [(x + .03, s * .24, -.10), (x + .03, s * (half - .05), -.10)], .018, 8))
    return out


@drawn
def yard_wheel(v):
    """Two tyres side by side on steel rims; the outer one's dish lies deep. 0 = between them."""
    (mat,) = v.sizes
    d, q = W / 2 + .018, .286
    if not X.near():
        return [X.turned("TYRE", "rubber", [(.06, -2 * d + .03), (R - .02, -2 * d + .02), (R - .02, 2 * d - .02), (.06, 2 * d - .03)], 9, 45), X.turned("RIM", mat, [(0, 2 * d - .028), (q - .01, 2 * d - .028), (q - .01, 2 * d - .024), (0, 2 * d - .024)], 7)]
    rim = truck_rim(q, W, True, mat, 31)
    out = [p.moved(t=(0, d, 0)) for p in [*[truck_tyre(R, W, q, lugs=False)], *rim] for p in (p if isinstance(p, list) else [p])]
    out += [p.moved(t=(0, -d, 0)) for p in truck_tyre(R, W, q, True)]
    b = W / 2 * .82
    if not K.close():
        out.append(X.turned("RIM", mat, [(q - .036, -b), (q + .008, -b), (q + .008, b - .01), (q - .036, b - .01)], 12).moved(t=(0, d, 0)))
    out.append(X.turned("HUB", "castiron", [(0, -d), (.105, -d), (.105, d - .03), (0, d - .03)], pick(15, 9, 5)))
    out.append(X.turned("RIM", mat, [(q - .036, -b), (q + .008, -b), (q + .008, 2 * d - b + .004), (q - .030, 2 * d - b + .004)], pick(26, 12, 7)).moved(t=(0, -d, 0)))
    return out


# --------------------------------------------------------------------------------------------- the roll trailer
def roll_x():
    """Between its two rows of wheels, its rear end."""
    return FRONT_X - LONG_R + 2.35, FRONT_X - LONG_R


@drawn
def neck(v):
    """The swan neck: a flat head on the coupling plate, two arms down behind the tractor, a tongue in the trailer's pocket."""
    (mat,) = v.sizes
    out = []
    low = [(.46, .026), (-1.37, .026), (-1.93, h(.86)), (-2.02, h(.44)), (FRONT_X - .42, h(.44))]
    top = [(.46, .150), (-1.46, .235), (-2.02, .100), (-2.10, h(.70)), (FRONT_X - .42, h(.66))]
    if not X.near():
        o = [*low, *top[::-1]]
        return [X.slab("SWAN NECK", mat, K._ccw(np.array(o)), SIDE, s * .36 - .06, s * .36 + .06, 0) for s in BOTH] + [rbox("RUB PLATE", mat, (1.3, .84, .03), (-.12, 0, .016), 0, 0)]
    L, T_ = rounded_line(low, .16)[::-1], rounded_line(top, .16)[::-1]
    for s in BOTH:
        out += [p.moved(t=(0, s * .36, 0)) for p in X.box("SWAN NECK", T_, L, .15, .014, .012, .018, mat)]
    out.append(X.slab("RUB PLATE", "greased", rounded([(-1.22, -.43), (.50, -.43), (.50, .43), (-1.22, .43)], .06, pick(3, 1, 1)), TOP, 0, .014, 0))
    out.append(X.slab("NECK PLATE", mat, [(-1.20, -.42), (.48, -.42), (.48, .42), (-1.20, .42)], TOP, .013, .027, 0))
    out.append(revolve("KING PIN", "steel", [(0, -.082), (.030, -.082), (.0355, -.076), (.0355, -.056), (.0254, -.052), (.0254, -.022), (.0365, -.018), (.0365, .010), (0, .010)], pick(24, 10, 5), "z"))
    for x, z0, z1 in ((.40, .02, .13), (-.30, .02, .15), (-1.10, .02, .19)):
        out.append(rbox("NECK BEAM", mat, (.014, .60, z1 - z0), (x, 0, (z0 + z1) / 2), 0, 0))
    out.append(X.slab("NECK COVER", mat, [(-1.44, .190), (-2.00, .075), (-2.07, h(.72)), (-2.056, h(.72)), (-1.99, .088), (-1.44, .204)], SIDE, -.29, .29, 0))
    if K.close():
        where = K.against((-2.072 + .004, 0, h(.95)), (-1.0, 0, .12))
        for x in (-.75, -.02):                                        # what a crane or a fork takes it by
            out.append(plain("LIFT EYE", "zinc", [(x + .045 * np.cos(a), .36, .235 + .035 * (1 if x < -.5 else .4) + .045 * np.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)], .011, 7, closed=True))
        for s in BOTH:
            out += X.pin("NECK PIN", (FRONT_X - .10, s * .36, h(.55)), .095, .030, keeper=s, side=(s,))
    else:
        out += [tube("NECK PIN", "steel", [(FRONT_X - .10, s * .27, h(.55)), (FRONT_X - .10, s * .46, h(.55))], .030, 8) for s in BOTH]
    return out


@drawn
def roll(v):
    """The low trailer: two deep side beams, beams across, a deck of steel with strips of hard wood, rings to lash to."""
    (mat,) = v.sizes
    x0, x1, H = FRONT_X - LONG_R, FRONT_X, WIDE_R / 2
    zt, zl = h(DECK), h(.44)
    xa, _ = roll_x()
    out = []
    if not X.near():
        return [rbox("DECK", mat, (x1 - x0, 2 * H, .20), ((x0 + x1) / 2, 0, zt - .10), 0, 0), *[rbox("SIDE BEAM", mat, (x1 - x0 - .6, .12, .18), ((x0 + x1) / 2, s * .80, zt - .28), 0, 0) for s in BOTH], rbox("DECK WOOD", "wood", (x1 - x0 - .5, 1.9, .004), ((x0 + x1) / 2, 0, zt + .002), 0, 0)]
    side = rounded_line([(x0, zt - .16), (x0 + .55, zt - .17), (x0 + .95, zt - .20), (x1 - .9, zl + .02), (x1 - .15, zl), (x1, zl)], .15)
    for s in BOTH:
        o = [*side, (x1, zt - .018), (x0, zt - .018)]
        out.append(X.slab("SIDE BEAM", mat, o, SIDE, *sorted((s * (H - .20), s * (H - .188))), 0))
        out.append(X.slab("SIDE BEAM", mat, np.concatenate([X.shifted(side, .016), side[::-1]]), SIDE, *sorted((s * (H - .27), s * (H - .12))), pick(.003, 0, 0), seg=1))
        # the rim: a channel all along with pockets for stakes
        yy = s * (H - .006)
        rim = [(x0, zt - .15), (x1, zt - .15), (x1, zt), (x0, zt)]
        holes = [rounded([(x - .06, zt - .115), (x + .06, zt - .115), (x + .06, zt - .035), (x - .06, zt - .035)], .012, 2) for x in np.arange(x0 + .55, x1 - .3, RINGS)] if K.close() else ()
        out.append(X.slab("DECK RIM", mat, rim, SIDE, *sorted((yy, yy - s * .012)), pick(.003, 0, 0), seg=1, holes=holes))
        out.append(rbox("DECK RIM", mat, (x1 - x0, .07, .012), ((x0 + x1) / 2, s * (H - .052), zt - .144), 0, 0))
        for i, x in enumerate(np.arange(x0 + .95, x1 - .5, RINGS)):        # rings
            q = K.against((x, s * (H + .001), zt - .085), (0, s, 0))
            out += [K.laid(p, q) for p in (plain("LASH RING", "zinc", [(.038 * np.cos(a), -.026 + .040 * np.sin(a), .012) for a in np.linspace(0, 2 * math.pi, pick(10, 7, 5), endpoint=False)], .0085, pick(5, 4, 3), closed=True), *few(rbox("LASH LUG", mat, (.045, .030, .022), (0, .012, .011), 0, 0)))]
    for x in np.arange(x0 + .36, x1 - .1, .62 if K.close() else 1.24):
        out.append(rbox("CROSS BEAM", mat, (.012 if K.close() else .05, 2 * H - .42, .13), (x, 0, zt - .092), 0, 0))
    # the deck: steel plate, planks let in
    out.append(X.slab("DECK", mat, [(x0, -H + .005), (x1, -H + .005), (x1, H - .005), (x0, H - .005)], TOP, zt - .026, zt - .012, 0))
    for a, b in ((x0 + .008, x0 + .50), (x1 - .40, x1 - .008)):
        out.append(X.slab("DECK", mat, [(a, -H + .012), (b, -H + .012), (b, H - .012), (a, H - .012)], TOP, zt - .013, zt - .0005, pick(.002, 0, 0), seg=1))
    out += [X.slab("DECK EDGE", mat, [(x0 + .50, s * (H - .012)), (x1 - .40, s * (H - .012)), (x1 - .40, s * (H - .16)), (x0 + .50, s * (H - .16))][::s], TOP, zt - .013, zt - .0008, 0) for s in BOTH]
    n = pick(8, 4, 1)
    w = 2 * (H - .165) / n
    for i in range(n):
        y = -H + .165 + w * (i + .5)
        for a, b in (((x0 + .505, (x0 + x1) / 2 + (.4 if i % 2 else -.7)), ((x0 + x1) / 2 + (.403 if i % 2 else -.697), x1 - .405)) if K.close() else ((x0 + .505, x1 - .405),)):
            out.append(rbox("DECK WOOD", "wood", (b - a, w - .006, .013), ((a + b) / 2, y, zt - .0065 + .002), .002 if K.close() else 0, 1))
    # in front: the pocket the tongue goes in; behind: a plate with stripes
    pocket = [(-.95, zl), (.95, zl), (.95, zt - .02), (-.95, zt - .02)]
    hs = [rounded([(s * .36 - .10, zl + .02), (s * .36 + .10, zl + .02), (s * .36 + .10, zt - .10), (s * .36 - .10, zt - .10)], .015, 2) for s in BOTH]
    out.append(X.slab("FRONT PLATE", mat, rounded([(-H + .02, zt - .20), (-.98, zl), (.98, zl), (H - .02, zt - .20), (H - .02, zt - .02), (-H + .02, zt - .02)], 0, 1), FRONT, x1 - .016, x1, 0, holes=[K._ccw(np.asarray(q)) for q in hs]))
    for s in BOTH:
        out += [X.slab("NECK POCKET", mat, [(x1 - .62, zl), (x1 - .01, zl), (x1 - .01, zt - .03), (x1 - .62, zt - .03)], SIDE, s * .36 + e - .007, s * .36 + e + .007, 0) for e in (-.105, .105)]
        out.append(rbox("FRONT FOOT", mat, (.30, .16, .20), (x1 - .30, s * (H - .195), zl - .10 + .005), .006 if K.close() else 0, 1))
        out.append(rbox("FRONT FOOT", "rubber", (.28, .15, .03), (x1 - .30, s * (H - .195), zl - .205), 0, 0))
    out.append(X.slab("END PLATE", mat, [(-H + .02, zt - .17), (H - .02, zt - .17), (H - .02, zt - .005), (-H + .02, zt - .005)], FRONT, x0 - .001, x0 + .014, 0))
    where = K.plane((x0 - .0012, 0, zt - .086), (0, -1.0, 0), (0, 0, 1.0))
    for s in BOTH:
        a, b = sorted((s * .55, s * (H - .04)))
        out += X.stripes("STRIPES", [(a, -.065), (b, -.065), (b, .065), (a, .065)], where, .09, 1.0 * s, ("signal", "ink"))
    out.append(rbox("ROCKER BEAM", mat, (.24, 2 * H - .42, .13), (xa, 0, zt - .0915), .004 if K.close() else 0, 1))
    for s in BOTH:                                                    # what the rockers hang on
        for e in (-.085, .085):
            out.append(X.slab("ROCKER EAR", mat, rounded([(xa - .16, zt - .155), (xa + .16, zt - .155), (xa + .07, h(.34)), (xa - .07, h(.34))], [0, 0, .06, .06], pick(5, 1, 1)), SIDE, s * .62 + e - .011, s * .62 + e + .011, 0))
        if K.close():
            out += X.written("80 t", .09, (x1 - 1.6, s * (H - .1868), zl + .16), (0, s, 0), mat="white")
    return out


@drawn
def rocker(v):
    """A pair of small solid wheels before and behind on a beam that rocks. 0 = its pin."""
    (mat,) = v.sizes
    dz = RS * .99 - .40
    if not X.near():
        return [rbox("ROCKER", mat, (.8, .10, .10), (0, 0, dz / 2), 0, 0)]
    o = rounded([(-.42, dz - .06), (.42, dz - .06), (.44, dz + .05), (.10, .085), (-.10, .085), (-.44, dz + .05)], [.05, .05, .05, .06, .06, .05], pick(6, 2, 1))
    out = [X.slab("ROCKER", mat, o, SIDE, -.055, .055, pick(.008, 0, 0))]
    out += X.pin("ROCKER PIN", (0, 0, 0), .115, .032, keeper=0) if K.close() else [tube("ROCKER PIN", "steel", [(0, -.115, 0), (0, .115, 0)], .032, 7)]
    for x in (.36, -.36):
        out.append(tube("ROCKER AXLE", "steel", [(x, -.42, dz), (x, .42, dz)], .034, pick(14, 7, 4)))
    return out


@drawn
def small_wheel(v):
    """A solid tyre pressed on a wide steel rim."""
    r, w, d = RS, WS / 2 * .80, 0
    if not X.near():
        return [X.turned("SOLID TYRE", "solid_rubber", [(.04, -w), (r - .02, -w), (r - .02, w), (.04, w)], 8, 45)]
    n = pick(38, 18, 8)
    P = [(.205, -w + .012), (.215, -w), (r - .030, -w), (r - .010, -w + .008), (r, -w + .030), (r, w - .030), (r - .010, w - .008), (r - .030, w), (.215, w), (.205, w - .012)]
    out = [X.turned("SOLID TYRE", "solid_rubber", P, n, 32)]
    c = [(.205, -w + .012), (.205, w - .012), (.185, w - .014), (.180, w - .055), (.095, w - .070), (.085, w - .03), (.055, w - .026), (.040, w - .010), (0, w - .010)]
    out.append(X.turned("RIM", "white", [*[(r_, -y) for r_, y in c[::-1]][:-1], *c[1:]], pick(26, 12, 8), 32))
    if K.close():
        for k in range(5):
            a = 2 * math.pi * k / 5
            for s in BOTH:
                out += X.screw((.120 * math.cos(a), s * (w - .066), .120 * math.sin(a)), (0, s, 0), .016, washer=False)
    return out


# --------------------------------------------------------------------------------------------- what holds a load on the roll trailer
RINGS = .815                            # from one ring in the side beam to the next
LOADS = {"coil": (6, 2), "reel": (4, 3), "crate": (6, 2)}      # how many, how many rings apart


def wedge(name, r, z0, x0, x1, along, side) -> list:
    """A wedge of hard wood under something round: its slope lies against it 35 degrees up. ``along`` "x": from x0 to x1, the round thing's axis the same way."""
    a = math.radians(35)
    at = lambda s: (r * math.sin(a) + s * math.cos(a), z0 + r - r * math.cos(a) + s * math.sin(a))                     # noqa: E731
    p, q = at(-.16), at(.11)
    o = np.array([(p[0], z0), (q[0] + .06, z0), (q[0] + .06, q[1]), q, p]) * [side, 1]
    return [X.slab(name, "wood", K._ccw(o), FRONT if along == "x" else SIDE, x0, x1, pick(.003, 0, 0), seg=1)]


def lashing(x, over, H, side) -> list:
    """A strap from a ring in one side beam over the load to the ring in the other: hooks, a ratchet at ``side``, edge guards where it bends. ``over`` = its way over the load for y > 0, from the outside to the middle."""
    rim = (H + .003, .001)
    half = [(H + .016, -.030), rim, *over]
    P = np.array(half + [(-y, z) for y, z in half[::-1]])
    P = P[[True, *(np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-5)]]
    d = np.diff(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = np.stack([d[:, 1], -d[:, 0]], 1)                              # away from the load
    m = np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]])
    m /= np.linalg.norm(m, axis=1, keepdims=True)
    m[1:-1] /= np.maximum((m[1:-1] * n[1:]).sum(1), .5)[:, None]
    if m[len(m) // 2][1] < 0:
        m = -m
    out = [X.slab("STRAP", "signal", K._ccw(np.concatenate([P + m * .0032, P[::-1]])), FRONT, x - .025, x + .025, 0, angle=30)]
    for s in BOTH if K.close() else ():
        out.append(tube("STRAP HOOK", "zinc", bent([(x, s * (H + .019), -.020), (x, s * (H + .030), -.050), (x, s * (H + .030), -.092), (x, s * (H + .013), -.088)], .012, 4), .006, 5))
    a, b = np.array(rim), np.array(over[0])
    L = np.linalg.norm(b - a)
    e = (b - a) / L
    c = a + e * min(.30, L * .4)
    o = np.array([e[1], -e[0]]) * (1 if e[1] > 0 else -1)
    if K.close():
        M = np.array([[1.0, 0, 0], [0, e[0] * side, o[0] * side], [0, e[1], o[1]]])
        if np.linalg.det(M) < 0:
            M[:, 0] = -M[:, 0]
        ps = [rbox("RATCHET", "zinc", (.004, .150, .034), (q * .030, 0, .014), 0, 0) for q in BOTH]
        ps += [plain("RATCHET", "steel", [(-.036, 0, .020), (.036, 0, .020)], .013, 10), rbox("RATCHET", "zinc", (.056, .075, .006), (0, -.045, .030), 0, 0), rbox("RATCHET", "blackpaint", (.062, .040, .014), (0, .068, .032), .004, 1)]
        out += [p.moved(M, (x, c[0] * side, c[1])) for p in ps]
        out += [rbox("EDGE GUARD", "blackpaint", (.09, .006, .05), (x, s * (H + .001), -.027), 0, 0) for s in BOTH]
    return out


@drawn
def held(v):
    """What keeps one load where it is: wedges under what is round, two straps to the rings beside it. 0 = the middle of the load, on the deck."""
    (load,) = v.sizes
    a, b, c = goods.GOODS[load].size
    H, out, xs = WIDE_R / 2, [], (-RINGS / 2, RINGS / 2)
    if load == "crate":
        over = [(b / 2 + .004, c + .003)]
        if not X.near():
            return [rbox("STRAP", "signal", (.05, b, .006), (x, 0, c + .003), 0, 0) for x in xs]
        for x in xs if K.close() else ():
            for s in BOTH:
                out += [rbox("EDGE GUARD", "blackpaint", (.11, .004, .07), (x, s * (b / 2 + .0025), c - .032), 0, 0), rbox("EDGE GUARD", "blackpaint", (.11, .07, .004), (x, s * (b / 2 - .031), c + .0012), 0, 0)]
    elif load == "coil":
        R_ = b / 2
        p = np.array([H + .003, .001 - R_])
        t0 = math.atan2(p[1], p[0]) + math.acos((R_ + .004) / np.linalg.norm(p))
        over = [((R_ + .004) * math.cos(t), R_ + (R_ + .004) * math.sin(t)) for t in np.linspace(t0, math.pi / 2, pick(12, 5, 2))]
        for s in BOTH:
            out += wedge("COIL WEDGE", R_, 0, -.56, .56, "x", s)
        out += [rbox("COIL FRAME", "wood", (.09, 1.02, .07), (s * .606, 0, .035), .004 if K.close() else 0, 1) for s in BOTH]
        if not X.near():
            return out
    else:
        R_ = c / 2
        z = R_ + math.sqrt(R_ ** 2 - (RINGS / 2 - .025) ** 2) + .001
        over = [(b / 2 + .003, z)]
        for s in BOTH:
            out += wedge("REEL WEDGE", R_, 0, -b / 2 - .03, b / 2 + .03, "y", s)
        if not X.near():
            return out
    return out + [p for i, x in enumerate(xs) for p in lashing(x, over, H, 1 if i else -1)]


# --------------------------------------------------------------------------------------------- how they hang
RZ = (0.0, 1.0, 0.0, -1.0, 0.0, 0.0, 0.0, 0.0, 1.0)                    # a box lies along the trailer, its doors behind


def box_put(i, on, at, x, z) -> Put:
    """A container, the middle of its length at ``x``, standing on ``z``."""
    c = goods.GOODS[i].size
    return Put("load", {"part": i}, on, plus(at, x, c[0] / 2, z), "tool", rot=RZ)


def hangs(base, at, long) -> list:
    """The king pin in the plate: what it turns about, how the trailer rides on a plate that tips the other way, and its own slope up to the plate. ``long`` = to its wheels."""
    at = np.asarray(at, float)

    def slope(_p, a):                                                 # how far the plate looks up now
        d = np.asarray(a(base, at + [1.0, 0, 0])) - np.asarray(a(base, at))
        return math.degrees(math.atan2(d[2], d[0]))

    def own(_p, a):
        return math.degrees(math.asin(max(-.5, min(.5, (float(a(base, at)[2]) - TOP_Z) / long))))

    def ride(p, a):                                                   # the edge that comes up first
        t, s, o = math.radians(p.get("turn", 0.0)), math.radians(slope(p, a)), math.radians(own(p, a))
        return .455 * math.hypot(math.sin(o) * math.cos(t) - math.sin(s), math.sin(o) * math.sin(t))
    return [Node("port_level", "King pin", base, tuple(at), "y", lambda p, a: -slope(p, a)), Node("port_turn", "Trailer turned", "port_level", tuple(at), "z", lambda p, _a: p["turn"]),
            Node("port_ride", "Trailer on the plate", "port_turn", tuple(at), "slide", ride), Node("trailer", "Trailer", "port_ride", tuple(at), "y", own)]


def axles(at, x, z, slope_of="trailer") -> Node:
    """The wheels stay level on the road whatever the trailer's slope."""
    P = plus(at, x, 0, z)

    def level(_p, a):
        d = np.asarray(a("trailer", np.asarray(P) + [1.0, 0, 0], "port_ride")) - np.asarray(a("trailer", P, "port_ride"))
        return -math.degrees(math.atan2(d[2], d[0]))
    return Node("trailer_wheels", "Trailer's axles", "trailer", P, "y", level)


TURN = Move("turn", "Trailer to the side", -90.0, 90.0, "°", 1.0, 0.0)


# ---- the hoses from the tractor
PLUGS = {"air": (-.10, .05), "electric": (.10, -.05)}        # where they go in at the trailer's front: across, up from the middle


@drawn
def plugs(v):
    """The plate at a trailer's front with what the hoses go into. 0 = the middle of its rear side."""
    out = [rbox("PLUG PLATE", "galv", (.010, .34, .20), (.0045, 0, 0), .002 if K.close() else 0, 1)]
    for (y, z), mat in zip((PLUGS["air"], PLUGS["electric"], (0, 0)), ("gasred", "blackpaint", "signal")):
        if not X.near():
            continue
        out.append(rbox("PLUG", "castiron" if mat != "blackpaint" else mat, (.046, .044, .044), (.032, y, z), .006 if K.close() else 0, 1))
        if K.close():                                                 # the head's round cover; the one that is not used is shut
            out.append(X.turned("PLUG COVER", mat, [(0, 0), (.026, 0), (.026, .008), (0, .012)], 14).moved(t=(.036, y + .020, z)))
            out.append(plain("PLUG NUT", "brass", [(.054, y, z), (.066, y, z)], .013, 6))
    return out


def wrapped(C, B, S) -> list:
    """The way of a tight string from ``C`` at a trailer's front to ``B``, seen from above, round the points ``S`` (y >= 0; the other side is the same)."""
    side = 1.0 if B[1] >= 0 else -1.0
    P = [np.array([B[0], side * B[1]])] + [np.array(p) * min(1.0, (math.hypot(*B) - .01) / math.hypot(*p)) for p in S]      # (a corner that comes past the board: between the two)
    now, out = np.array([C[0], side * C[1]]), [np.array(C, float)]
    for _k in range(len(P)):
        best = P[0]
        for q in P[1:]:
            a, b = best - now, q - now
            if np.linalg.norm(b) > 1e-6 and a[0] * b[1] - a[1] * b[0] < 0:
                best = q
        out.append(best * [1.0, side])
        if best is P[0]:
            break
        now = best
    return out


def to_board(v, at, front, up, outline) -> list:
    """The air hose and the lamps' cable from the board behind the cab to the trailer's front, round its corner when it stands across. ``front``, ``up`` =
    the plugs' middle; ``outline`` = the trailer's front half seen from above, y >= 0."""
    at = np.asarray(at, float)
    right = v.seat[1] - v.room[1] / 2
    S = [(x + .125 * math.cos(a), y + .125 * math.sin(a)) for x, y in outline for a in np.radians(np.linspace(0, 90, 6))]

    def way(which):
        y, dz = PLUGS[which]
        end = np.array([front + .066, y, up + dz])
        o = np.array(outlet(at[0], right, which))

        def path(a, _p):
            A, L = (np.asarray(a("body", q, "trailer")) - at for q in (o, o - [.07, 0, 0]))
            flat = wrapped((max(end[0] + .09, .82 if front > .55 else 0), y), L[:2], S)
            Q = np.array([end[:2], *flat, A[:2]])
            d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
            u = np.linspace(0, 1, 121)
            F = np.stack([np.interp(u * d[-1], d, Q[:, k]) for k in range(2)], 1)
            for _k in range(14):                                      # its corners round
                F[1:-1] = (F[:-2] + 2 * F[1:-1] + F[2:]) / 4
            sag = .03 + .13 * min(1.0, max(0.0, (2.2 - d[-1]) / 1.2))
            e = u * u * (3 - 2 * u)
            z = end[2] + (A[2] - end[2]) * e - sag * 4 * u * (1 - u) + dz * np.clip((1 - u) * 8, 0, 1) * np.clip(u * 8, 0, 1) * 2 * u
            return (np.concatenate([F, z[:, None]], 1) + at)[::6]
        return path
    return [Line("trailer_" + w, "Air hose to the trailer" if w == "air" else "Cable to the trailer's lamps", "trailer", way(w), "port_coil", {"part": w}, False) for w in COUPLED]


def corners(at, x0, x1, y, z0, z1) -> list:
    return [("trailer", plus(at, a, b, c)) for a in (x0, x1) for b in (-y, y) for c in (z0, z1)]


def yard_rig(v, base, at):
    D = FT45 if v.long == "45" else FT40
    xa, xr, xl = yard_x(D)
    zw = h(.985 * R)
    N = [*hangs(base, at, -xa), axles(at, xa, zw)]
    y = 1.215 - 2 * (W / 2 + .018) + W / 2 + .018
    y = round(1.225 - W - .018, 3)
    Q = [put("port_yard", "chassis", (D, v.coat), "trailer", at), put("port_yard", "legs", (v.coat,), "trailer", plus(at, xl)), put("port_yard", "axles", (v.coat, y), "trailer_wheels", plus(at, xa, 0, zw))]
    Q += [put("port_yard", "wheel", ("white",), "trailer_wheels", plus(at, xa + e, s * y, zw), s) for e in (.655, -.655) for s in BOTH]
    zb = h(BED)
    Q.append(put("port_yard", "plugs", (), "trailer", plus(at, .591, 0, .18)))
    lines = to_board(v, at, .591, .18, ((.77, .94), (.66, 1.24), (.45, 1.41), (.09, 1.41)))
    top = zb + .02
    if v.load == "box":
        i = "c45" if D == FT45 else "c40"
        Q.append(box_put(i, "trailer", at, NOSE - D / 2, zb + .002))
        top = zb + goods.GOODS[i].size[2]
    elif v.load == "two":
        Q += [box_put("c20", "trailer", at, x, zb + .002) for x in (NOSE - FT20 / 2, NOSE - D + FT20 / 2)]
        top = zb + goods.GOODS["c20"].size[2]
    nose = NOSE + (.0 if v.load != "none" else 0)
    marks = corners(at, xr - .07, NOSE + .12, 1.40, zb - .1, zb + .38) + corners(at, xr + .17, nose, 1.219, zb, top)
    feels = [("trailer", plus(at, NOSE + .10, s * .9, z)) for s in BOTH for z in (zb, max(top, zb + .3))] + [("trailer", plus(at, NOSE - .1, s * 1.38, zb + .3)) for s in BOTH]
    return Rig([TURN], N, Q, [], lines, marks=marks, feels=feels)


def roll_rig(v, base, at):
    xa, xr = roll_x()
    zw = h(.40)
    N = [*hangs(base, at, -xa), axles(at, xa, zw)]
    Q = [put("port_roll", "neck", (v.coat,), "trailer", at), put("port_roll", "deck", (v.coat,), "trailer", at)]
    dz = RS * .99 - .40
    for s in BOTH:
        Q.append(put("port_roll", "rocker", (v.coat,), "trailer_wheels", plus(at, xa, s * .62, zw), s))
        Q += [put("port_roll", "wheel", (), "trailer_wheels", plus(at, xa + e, s * .62 + q * .235, zw + dz), s) for e in (.36, -.36) for q in BOTH]
    Q.append(put("port_roll", "plugs", (), "trailer", plus(at, .452, 0, .1265)))
    lines = to_board(v, at, .452, .1265, ((.50, .44), (-1.30, .47), (FRONT_X, 1.30)))
    zt = h(DECK) + .0025
    top, wide = zt, WIDE_R / 2
    if v.load == "box":
        Q.append(box_put("c40", "trailer", at, FRONT_X - LONG_R / 2, zt - .004))
        top = zt + goods.GOODS["c40"].size[2]
    elif v.load != "none":
        a, b, c = goods.GOODS[v.load].size
        n, step = LOADS[v.load]
        for k in range(n):                                            # each between two rings
            x = FRONT_X - LONG_R + .95 + RINGS * (.5 + (12 - (n - 1) * step) // 2 + k * step)
            Q.append(put("port_roll", "held", (v.load,), "trailer", plus(at, x, 0, zt)))
            Q.append(Put("load", {"part": v.load}, "trailer", plus(at, x - a / 2, 0, zt), "tool"))
        top = zt + c
    marks = corners(at, xr, FRONT_X, wide, h(.45), max(top, zt)) + corners(at, -1.0, .50, .43, 0, .24)
    feels = [("trailer", plus(at, .50, s * .43, .15)) for s in BOTH]
    return Rig([TURN], N, Q, [], lines, marks=marks, feels=feels)


def small_box(_v):
    """Only the piece round the king pin: the rest turns about it and is given as the rig's own corners (``marks``)."""
    return (-.45, -.42, .0), (.45, .42, .20)


def field(coats=COATS, first="gasred"):
    return Field("coat", "Trailer's paint", tuple(sorted(coats, key=lambda o: o.id != first)))


MODULES = (
    pieces("port_yard", "Container trailer", {"chassis": yard, "legs": yard_legs, "axles": yard_axles, "wheel": yard_wheel, "plugs": plugs}), pieces("port_roll", "Roll trailer", {"neck": neck, "deck": roll, "rocker": rocker, "wheel": small_wheel, "held": held, "plugs": plugs}),
    Tool("port_yard_trailer", "Container trailer of a yard", None, weight=3, asks=("lifts", "seat", "room"), heads=("plate",), box=small_box, rig=yard_rig, moves=(TURN,),
         fields=(Field("load", "Carries", (Option("none", "Nothing", 2), Option("box", "One long box", 4), Option("two", "Two 20 ft boxes", 2))), Field("long", "Its length", (Option("40", "40 ft", 3), Option("45", "45 ft", 1))), field())),
    Tool("port_roll_trailer", "Low roll trailer on a swan neck", None, weight=1.5, asks=("lifts", "seat", "room"), heads=("plate",), box=small_box, rig=roll_rig, moves=(TURN,),
         fields=(Field("load", "Carries", (Option("none", "Nothing", 2), Option("box", "A 40 ft box", 2), Option("coil", "Steel coils", 2), Option("reel", "Cable drums", 1), Option("crate", "Crates", 1))), field(first="orange_plate"))))
