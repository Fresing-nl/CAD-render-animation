"""A compressor on one axle (task 0891g): a base with the wheels let into it, a hood of one piece that opens to the front on two gas springs, the diesel with its
screw block, the vessel the oil is taken out in, valves with claw couplings and the panel in the rear end.

``under`` = the base's underside, ``floor`` = where the hood begins, ``deck`` = its top. x = 0 is the axle.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, prism, rbox, solid
from . import power_kit as P
from ._kit import Bench, Body, Drive, Extra, Move, Node, Put, Ram, Rig, Shape
from .power_runs import rails
from .site_shell import letters, x_at, z_at

ASKS = ("rear", "nose", "under", "floor", "deck", "width", "tyre_r", "tyre_w", "n")
T = .022
MOVES = (Move("hood", "Hood open", 0.0, 62.0, "°", 1.0),)


def plan_view(x0, x1, w, r) -> tuple:
    return [(x0, -w), (x1, -w), (x1, w), (x0, w)], r


def valve(x, y, z, s=1.0) -> list:
    """A ball valve that looks back, with its lever, and the coupling's two claws under a cap on a chain."""
    if not X.near():
        return []
    r = .021 * s
    out = [tube("AIR PIPE", "zinc", [(x + .06, y, z), (x - .01, y, z)], r * .8, pick(14, 6, 4)), P.drum("AIR VALVE", "brass", r * 1.2, 0, .046 * s, (x - .01, y, z), (-1, 0, 0), .004, pick(8, 6, 6)),
           P.spun("CLAW COUPLING", "castiron", [(r * .55, 0), (r * 1.25, 0), (r * 1.25, .018 * s), (r * 1.7, .022 * s), (r * 1.7, .034 * s), (r * .8, .036 * s)], (x - .054 * s, y, z), (-1, 0, 0), pick(22, 8, 5))]
    for i in range(2) if K.close() else ():
        a = math.pi * i + .5
        c = np.array([math.cos(a), math.sin(a)]) * r * 1.55
        o = rounded(np.array([(-.012, -.007), (.012, -.007), (.012, .007), (-.012, .007)]) * s @ np.array([[-math.sin(a), math.cos(a)], [math.cos(a), math.sin(a)]]) + c + [y, z], .003, 2)
        out.append(X.slab("CLAW COUPLING", "castiron", o, FRONT, x - .104 * s, x - .084 * s, .002, seg=1))
    out += few(P.box("VALVE LEVER", "gasred", x - .040 * s, x - .026 * s, y - .004, y + .075 * s, z + r * 1.4, z + r * 1.4 + .004, 0), P.drum("VALVE LEVER", "zinc", .007, 0, r * 1.7, (x - .033 * s, y, z), (0, 0, 1), .001, 8),
               K.hose([(x - .02, y - r, z - r), (x - .035, y - r * 1.6, z - .045 * s), (x - .06 * s, y - r * .8, z - .035 * s), (x - .075 * s, y, z - r * 1.5)], .0025, mat="zinc", ends=False))
    return out


@drawn
def base(v):
    """The lower half: a tub of plastic round the wheels, its rear end with the valves and the panel, the lamps in its corners."""
    b, x0, x1, w = Bench(v), v.rear, v.nose, v.width / 2
    zu, zs, near = v.under, v.floor, X.near()
    R, zh = v.tyre_r + .050, v.tyre_r * .985
    if not near:
        b.add(X.slab("TUB", "plastic", [(x0, zu), (-R, zu), (-R * .7, zh + R * .7), (R * .7, zh + R * .7), (R, zu), (x1, zu), (x1, zs), (x0, zs)], SIDE, -w, w, 0), rbox("PANEL", "dark", (.004, 1.4 * w, .16), (x0 - .001, 0, zs - .14), 0, 0))
        b.boxes = [((x1 - x0, 2 * w, v.deck - zu), ((x0 + x1) / 2, 0, (v.deck + zu) / 2))]
        return b.done()
    pts = plan_view(x0, x1, w, 0)[0]
    M = X.cushion(pts, .10, TOP, zu, zs - .004, (.03, .006), pick(8, 4, 1), pick(4, 2, 1))
    c = X.Curve(pts, .10, TOP, zu, zs - .004, (.03, .006))
    M = M - prism(cross(rounded([(x0 + T, -w + T), (x1 - T, -w + T), (x1 - T, w - T), (x0 + T, w - T)], .08, pick(5, 3, 1))), TOP, zu + .02, zs + .1)
    yi = w - .125 - v.tyre_w * .35
    arch = cross(np.concatenate([K.arc(0, zh, R, 0, 180, pick(40, 16, 6)), [(-R, zu - .1), (R, zu - .1)]]))
    for s in BOTH:
        M = M - prism(arch, SIDE, *sorted((s * yi, s * (w + .1))))
        b.add(solid("WHEEL ARCH", "plastic", prism(arch.offset(.012, P.ROUND, 2.0, 40) - arch, SIDE, *sorted((s * (yi - .002), s * (w - .002)))) ^ prism(cross(P.rect(-1, 1, zu + .004, zs - .008, 0, 1)), SIDE, -w, w), 40))
        b.add(solid("WHEEL ARCH", "plastic", prism(arch, SIDE, *sorted((s * (yi - .010), s * yi))) ^ prism(cross(P.rect(-1, 1, zu + .004, zs - .008, 0, 1)), SIDE, -w, w), 40))
    # ---- the rear end: valves to the left, the panel to the right, each in its niche
    z0, z1 = zu + .10, zs - .050
    for a, c_ in ((.035, w - .105), (-w + .105, -.035)):
        M = M - prism(cross(P.rect(a, c_, z0, z1, .016, pick(4, 2, 1))), FRONT, x0 - .1, x0 + .1)
        d = .085
        b.add(P.box("NICHE", "blackpaint", x0 + d, x0 + d + .005, a - .01, c_ + .01, z0 - .01, z1 + .01, 0))
        for y in (a, c_):
            b.add(P.box("NICHE", "blackpaint", x0 + T - .002, x0 + d, y, y + (.004 if y == c_ else -.004), z0 - .004, z1 + .004, 0))
        for z in (z0, z1):
            b.add(P.box("NICHE", "blackpaint", x0 + T - .002, x0 + d, a, c_, z, z + (.004 if z == z1 else -.004), 0))
    n = int(dict(v.n)["valves"])
    ya, yb = .035, w - .105
    for i in range(n):
        b.add(*valve(x0 + .085, ya + (yb - ya) * (i + .5) / n - .012, (z0 + z1) / 2, .80))
    b.add(*P.panel((x0 + .085, -(ya + yb) / 2, (z0 + z1) / 2), (-1, 0, 0), yb - ya - .02, z1 - z0 - .02, 2))
    b.add(X.true(solid("TUB", "plastic", M, 32), c))
    # ---- lamps in the corners, the number, triangles; a bumper bar
    for s in BOTH:
        P.rear_light(b, x0 - .040, s * (w - .125), zu + .050, s, .062, .20)
        b.add(*P.triangle(x0 - .0005, s * (w - .285), zu + .050, size=.075))
        b.add(rbox("SIDE REFLECTOR", "reflex_amber", (.09, .006, .036), (x1 - .22, s * (w + .002), zu + .10), 0, 0))
        b.add(*few(*[X.screw((x, s * w, zs - .05), (0, s, 0), .010) for x in (x0 + .14, x1 - .14)]))
    # ---- the floor all stands on, the springs' feet, the hood's hinges
    b.add(P.box("FLOOR PLATE", "blackpaint", x0 + .10, x1 - .02, -yi + .02, yi - .02, zu + .014, zu + .022, 0))
    (sx, sy, sz), _h, hx, _r = spring(v)
    for s in BOTH:
        b.add(X.slab("SPRING FOOT", "zinc", P.rect(sx - .022, sx + .022, sz - .045, sz + .018, .010, pick(4, 1, 1)), SIDE, *sorted((s * (sy + .012), s * (sy + .017))), 0), P.box("SPRING FOOT", "zinc", sx - .022, sx + .022, s * (sy + .012), s * (w - T + .001), sz - .045, sz - .041, 0))
        b.add(P.box("HOOD HINGE", "zinc", hx - .035, hx + .012, s * .28 - .020, s * .28 + .020, zs - .040, zs - .006, .003))
    b.boxes = [((x1 - x0, 2 * w, v.deck - zu), ((x0 + x1) / 2, 0, (v.deck + zu) / 2))]
    return b.done()


# --------------------------------------------------------------------------------------------- under the hood
def stands(v) -> tuple:
    n = dict(v.n)
    s, cyl = n["eng"], int(n["cyl"])
    L = P.engine_long(s, cyl)
    xc = v.nose - .20                                                 # the cooler
    xe = xc - .19 * s - .09 - L
    return s, cyl, L, xc, xe, v.under + .09 + .28 * s


@drawn
def motor(v):
    s, cyl, _L, _xc, xe, zc = stands(v)
    return Model(X.flat(P.engine(xe, 0, zc, s, cyl)) if X.near() else [])


@drawn
def beside(v):
    """The screw block behind the diesel, the vessel, coolers, the tank for fuel, the battery."""
    if not X.near():
        return Model([])
    s, _cyl, L, xc, xe, zc = stands(v)
    zf, w, k = v.under + .02, v.width / 2, dict(v.n)["screw"]
    xa = xe - .09 * s
    n = pick(30, 12, 6)
    # ---- the screw block: two bores side by side in one casting, ribs, the inlet valve on top
    long = .34 * k
    o = K.sym([(0, -.115 * k), (.10 * k, -.100 * k), (.158 * k, -.030 * k), (.150 * k, .055 * k), (.075 * k, .098 * k), (0, .102 * k)]) if False else [(-.150 * k, -.045 * k), (-.095 * k, -.110 * k), (.100 * k, -.110 * k), (.160 * k, -.045 * k), (.155 * k, .050 * k), (.085 * k, .105 * k), (-.085 * k, .105 * k), (-.150 * k, .050 * k)]
    out = [X.pressed("SCREW BLOCK", "alu_paint", [(y, zc + z) for y, z in o], .055 * k, FRONT, xa - long, xa - .06 * k, .012, pick(6, 2, 1), pick(3, 1, 1)), P.spun("SCREW BLOCK", "alu_paint", [(0, 0), (.150 * k, 0), (.215 * s, .065 * k), (.225 * s, .070 * k), (.225 * s, .085 * k + .002), (0, .085 * k + .002)], (xa - .085 * k, 0, zc), (1, 0, 0), n)]
    if K.close():
        for i in range(6):
            x = xa - long + .045 * k + i * .036 * k
            out.append(X.slab("SCREW BLOCK", "alu_paint", rounded([(y * 1.055, zc + z * 1.07) for y, z in o], .058 * k, 5), FRONT, x, x + .007, 0))
        for i in range(10):
            a = 2 * math.pi * i / 10
            out += X.screw((xa - .015, .212 * s * math.cos(a), zc + .212 * s * math.sin(a)), (-1, 0, 0), .010, washer=False)
    xi = xa - long * .55
    out += [P.drum("INLET VALVE", "alu", .070 * k, -.01, .075 * k, (xi, 0, zc + .105 * k), (0, 0, 1), .008, n), tube("AIR PIPE", "hose", K.through([(xi, 0, zc + .16 * k), (xi, -.01, zc + .25 * k), (xi + .04, -.09 * k, zc + .315 * k), (xi + .14, -.12 * k, zc + .32 * k)], pick(.025, .08, .3)), .042 * k, pick(14, 6, 4)),
            P.drum("AIR FILTER", "plastic", .085 * k, 0, .26 * k, (xi + .13, -.12 * k, zc + .32 * k), (1, 0, 0), .010, n), P.box("FILTER BRACKET", "blackpaint", xi + .19, xi + .23, -.15 * k, -.09 * k, zc + .20 * s, zc + .245 * k, 0)]
    # ---- the vessel the oil settles in, standing on the right, its lid with bolts, the safety valve, the gauge
    xv, yv, rv, hv = xa - long - .115 * k, -.17 * k, .115 * k, .46 * k
    out += [P.spun("OIL VESSEL", "blackpaint", [(0, 0), (rv * .7, .008), (rv, .05), (rv, hv), (rv * 1.17, hv), (rv * 1.17, hv + .018), (0, hv + .018)], (xv, yv, zf), (0, 0, 1), n), P.drum("OIL VESSEL", "blackpaint", rv * 1.17, hv + .019, hv + .036, (xv, yv, zf), (0, 0, 1), .003, n)]
    if K.close():
        for i in range(10):
            a = 2 * math.pi * i / 10
            out += X.screw((xv + rv * 1.05 * math.cos(a), yv + rv * 1.05 * math.sin(a), zf + hv + .036), (0, 0, 1), .012, washer=False)
        out += [P.drum("SAFETY VALVE", "brass", .013, 0, .055, (xv + rv * .3, yv, zf + hv + .034), (0, 0, 1), .003, 10), tube("PRESSURE PIPE", "zinc", bent_([(xv, yv + rv * .3, zf + hv + .03), (xv, yv + rv * .3, zf + hv + .09), (xv, .16, zf + hv + .09), (xv - .02, .16, zf + .26)]), .016, 10), *P.sign("warn", .07, (xv - rv - .001, yv, zf + hv * .6), (-1, 0, 0)),
                tube("PRESSURE HOSE", "hose", K.through([(xa - long * .5, .10 * k, zc - .10 * k), (xa - long * .8, .15 * k, zc - .19 * k), (xv + .05, .05, zf + .12), (xv, yv + rv * .8, zf + .14)], .025), .020, 12)]
    out += [P.drum("OIL FILTER", "white", .045, 0, .15, (xv + .01, .13 * k, zf + .16), (0, 0, 1), .008, pick(22, 8, 5)), P.drum("FILTER HEAD", "alu", .048, .149, .19, (xv + .01, .13 * k, zf + .16), (0, 0, 1), .004, pick(20, 8, 5)), P.box("FILTER BRACKET", "blackpaint", xv - .02, xv + .04, .13 * k + .04, .13 * k + .055, zf, zf + .34, 0), P.box("FILTER BRACKET", "blackpaint", xv - .02, xv + .04, .13 * k, .13 * k + .055, zf + .31, zf + .345, 0)]
    # ---- in front: the water's and the oil's coolers side by side
    wc = w - .115
    out += P.cooler(xc, 0, zf + .02, min(zc + .27 * s + .34 * s + .05, v.deck - .17), wc, .07)
    # ---- the bed, feet on rubber, the tank on the left, the battery on the right
    yr = .23 * s
    for q in BOTH:
        out.append(P.box("ENGINE BED", "blackpaint", xa - long - .02, xc - .01, q * yr - .024, q * yr + .024, zf - .002, zf + .045, 0))
        for x, y1, z1 in ((xe + .82 * L, .13 * s, zc - .09 * s), (xa - long * .5, .09 * k, zc - .06 * k)):
            out += [P.drum("RUBBER MOUNT", "rubber", .024, .043, .068, (x, q * yr, zf), (0, 0, 1), .003, pick(16, 6, 4)), X.slab("ENGINE FOOT", "blackpaint", [(q * (yr + .028), zf + .066), (q * (yr + .028), zf + .075), (q * y1, z1 + .05), (q * y1, z1 - .02), (q * (yr - .028), zf + .066)], FRONT, x - .028, x + .028, 0)]
            out += few(X.screw((x, q * (yr + .016), zf + .072), (0, 0, 1), .012))
    ya, yb = .235 * s + .045, w - .125 - v.tyre_w * .35 - .03
    ht = min(.34, v.floor - zf + .12)
    if yb - ya > .05:
        out += [P.box("FUEL TANK", "plastic", xe - .02, xe + L + .02, ya, yb, zf, zf + ht, .02), P.drum("FUEL CAP", "gasred", .035, 0, .02, (xe + L * .8, (ya + yb) / 2, zf + ht - .001), (0, 0, 1), .004, pick(24, 8, 5))]
    out += P.battery(xa - long * .4, -(ya + yb) / 2 - .02, zf, .72)
    return Model(X.flat(out))


def bent_(pts, r=.04):
    from ..machines import bent
    return bent(pts, r, pick(5, 2, 1))


# --------------------------------------------------------------------------------------------- the hood
def spring(v) -> tuple:
    """(its lower pin, its pin in the hood, the hinge's x, the spring's radius); y = how far from the middle."""
    x1, zs = v.nose, v.floor
    hx = x1 - .012
    y = v.width / 2 - .070
    k = min(1.0, (v.nose - v.rear) / 1.57)
    return (hx - .20 * k, y, zs - .10), (hx - .62 * k, y, zs + .17), hx, .010


def outline(v) -> list:
    x0, x1, zs, z1 = v.rear, v.nose, v.floor, v.deck
    h = z1 - zs
    return [(x0 + .004, zs - .12), (x1 - .004, zs - .12), (x1 - .004, zs + .10), (x1 - .16 * h, z1 - .02), (x0 + .30 * h, z1), (x0 + .02, z1 - .16 * h), (x0 + .004, zs + .10)]


def lid(v, base_) -> Rig:
    a, b_, hx, r = spring(v)
    puts = [Put("air_hood", {**{k: getattr(v, k) for k in ("rear", "nose", "floor", "deck", "width", "n")}}, "hood", kind="weight"), Put("air_rest", {k: getattr(v, k) for k in ASKS}, base_, kind="weight")]
    nodes = [Node("hood", "Hood", base_, (hx, 0.0, v.floor), "y", lambda p, at: -p["hood"])]
    rams = [Ram(f"spring_{t}", f"Gas spring, {t}", (base_, (a[0], s * a[1], a[2])), ("hood", (b_[0], s * b_[1], b_[2])), r) for s, t in ((1, "left"), (-1, "right"))]
    return Rig(MOVES, nodes, puts, rams, marks=[("body", (v.rear - .050, 0, v.under + .05)), ("hood", (v.rear + .1, 0, v.deck)), ("hood", (v.rear + .02, 0, v.floor + .1))])


@drawn
def hood(v):
    """One pressed shell: sides that fall in a little, louvres low on both sides, an outlet in front, a handle and two latches behind."""
    x0, x1, zs, z1, w = v.rear, v.nose, v.floor, v.deck, v.width / 2
    n_ = dict(v.n)
    o, h = outline(v), z1 - zs
    rr = [.01, .01, .30, .22 * h, .8 * h, .12 * h, .20]
    if not X.near():
        M = Model([X.slab("HOOD", "body", [(x0, zs), (x1, zs), (x1 - .01, zs + .1), (x1 - .2 * h, z1), (x0 + .2 * h, z1), (x0, z1 - .2 * h)], SIDE, -w, w, 0), rbox("LOUVRE", "dark", (.45, 2 * w + .004, .16), ((x0 + x1) / 2 + .2, 0, zs + .20), 0, 0)])
        return M
    e = .085
    M = X.cushion(o, rr, SIDE, -w, w, e, pick(9, 5, 1), pick(8, 3, 1))
    c = X.Curve(o, rr, SIDE, -w, w, e)
    q = K.grown(K._ccw(rounded(o, rr, pick(7, 4, 1))), -T)
    M = M - X.cushion(q, 0, SIDE, -w + T, w - T, e * .7, 1, pick(4, 2, 1)) - prism(cross(P.rect(x0 - 1, x1 + 1, zs - 1, zs, 0, 1)), SIDE, -2, 2)
    out = []
    # ---- louvres low in the sides, the outlet in front
    k = pick(1, 1, 1)
    del k
    xa, xb = x1 - .30 * h - .52 * n_["scale"], x1 - .30 * h
    za, zb = zs + .075, zs + .075 + .30 * h
    for s in BOTH:
        M = M - prism(cross(P.rect(xa, xb, za, zb, .022, pick(5, 2, 1))), SIDE, *sorted((s * (w - .1), s * (w + .1))))
        out += P.slats("LOUVRE", xa - .002, xb + .002, za - .002, zb + .002, 7, s * (w - .001), s, .030, "plastic")
        out += [solid("LOUVRE FRAME", "plastic", prism(cross(P.rect(xa - .010, xb + .010, za - .010, zb + .010, .028, pick(5, 2, 1))) - cross(P.rect(xa, xb, za, zb, .022, pick(5, 2, 1))), SIDE, *sorted((s * (w - .004), s * (w + .003)))), 40)]
    gw = w - .17
    zc, zd = zs + .10, zs + .10 + .46 * h
    xg = x_at(o, (zc + zd) / 2)
    lean = math.atan2(x_at(o, zd) - x_at(o, zc), zd - zc)
    G = P.rect(-gw, gw, zc, zd, .03, pick(5, 2, 1))
    M = M - prism(cross(G), FRONT, xg - .16, xg + .2)
    for z in np.linspace(zc, zd, pick(11, 5, 2) + 1)[1:-1]:
        x = x_at(o, z) - .006
        out.append(X.slab("OUTLET", "plastic", np.array([(-.030, -.008), (0, .008), (.002, .004), (-.028, -.012)]) + [x, z], SIDE, -gw - .004, gw + .004, 0))
    for y in np.linspace(-gw, gw, 5)[1:-1]:
        out.append(X.slab("OUTLET", "plastic", [(x_at(o, zc) - .034, zc - .004), (x_at(o, zc) - .010, zc - .004), (x_at(o, zd) - .010, zd + .004), (x_at(o, zd) - .034, zd + .004)], SIDE, y - .003, y + .003, 0))
    del lean
    for s in BOTH:                                                    # the slats' ends
        out.append(X.slab("OUTLET", "plastic", [(x_at(o, zc) - .040, zc - .012), (x_at(o, zc) - .004, zc - .012), (x_at(o, zd) - .004, zd + .012), (x_at(o, zd) - .040, zd + .012)], SIDE, *sorted((s * gw, s * (gw + .006))), 0))
    # ---- a line pressed round it, its name, latches, a handle, the plates of the hinges and springs
    if K.close():
        zl = zs + .035
        ring = cross(P.rect(x0 - 1, x1 + 1, zl, zl + .006, 0, 1))
        M = M - (prism(ring, SIDE, -2, 2) - X.cushion(K.grown(K._ccw(rounded(o, rr, 9)), -.004), 0, SIDE, -w + .004, w - .004, e, 1, 8))
    out.append(X.true(solid("HOOD", "body", M, 34), c))
    for s in BOTH:
        out += letters("FR " + {26: "2.6", 50: "5.0"}.get(int(n_["air"]), ""), .115 * n_["scale"], (x0 + .30 * h + .26 * n_["scale"], s * (w + .0008), zs + .30 * h + .02), (0, s, 0))
        yl = s * (w - .20)
        xl = x_at(o, zs + .06, -1)
        out += few(P.box("HOOD LATCH", "blackpaint", xl - .010, xl + .004, yl - .030, yl + .030, zs + .010, zs + .085, .004), P.box("HOOD LATCH", "zinc", xl - .013, xl - .009, yl - .014, yl + .014, zs + .020, zs + .070, .002))
    xl = x_at(o, zs + .15, -1)
    from .site_shell import grip
    out += grip((xl + .006, -.10, zs + .15), (xl + .006, .10, zs + .15), (-1, 0, 0), .009, .034)
    a, b_, hx, _r = spring(v)
    for s in BOTH:
        out += [P.box("HOOD HINGE", "zinc", hx - .032, hx - .006, s * .28 - .030, s * .28 + .030, zs + .002, zs + .070, 0), tube("HOOD HINGE", "zinc", [(hx, s * .28 - .035, zs + .001), (hx, s * .28 + .035, zs + .001)], .008, pick(10, 6, 4)),
                X.slab("SPRING EYE", "zinc", P.rect(b_[0] - .02, b_[0] + .02, b_[2] - .018, b_[2] + .035, .008, pick(3, 1, 1)), SIDE, *sorted((s * (b_[1] + .012), s * (b_[1] + .017))), 0), P.box("SPRING EYE", "zinc", b_[0] - .02, b_[0] + .02, s * (b_[1] + .012), s * (w - T + .002), b_[2] + .031, b_[2] + .035, 0)]
    out += P.eye((x0 + x1) / 2 + n_["eye"], 0, z_at(o, (x0 + x1) / 2 + n_["eye"]) + .055, .055, .016, .022, mat="blackpaint")
    return Model(X.flat(out))


MODULES = (
    Body("air_base", "Tub with the wheels let in", base, asks=ASKS), Drive("air_diesel", "Diesel", motor, asks=ASKS),
    Extra("air_lid", "Hood that opens to the front", None, asks=ASKS, rig=lid, moves=MOVES),
    Shape("air_hood", "Hood", hood, asks=("rear", "nose", "floor", "deck", "width", "n")), Shape("air_rest", "Screw block, vessel, coolers", beside, asks=ASKS))

del rails
