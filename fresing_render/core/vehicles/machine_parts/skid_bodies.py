"""A skid steer loader's body (task 0891f): the tub between the wheels with the drives' cases in its sides, open in front where the feet stand; the engine behind the
driver under its hood and the tailgate; the two towers at the very back that hold the arms. ``Look`` = today's or one of the nineties; places: ``skid_arms.geo``."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, m3, math, pick, prism, rounded, tube
from ..kit import FRONT, SIDE, TOP, rbox, solid
from ._kit import Bench, Body
from .bodies import SIZES
from .loader_bodies import louvres
from .skid_arms import C, G, eye, geo


@dataclass(frozen=True)
class Look:
    crown: float = .045                                               # how round the tailgate's edges are
    edge: float = .030                                                # the hood's
    corner: float = .10                                               # the towers' upper corners
    slope: float = .075                                               # how much the hood falls to the back
    low: str = "greypaint"                                            # the bumper
    modern: bool = True


NOW, OLD = Look(), Look(.012, .008, .03, .0, "body", False)


def chord(v, z) -> float:
    """How far a wheel reaches back at a height, with the room round it."""
    r = v.tyre_r + .055
    return -v.wheelbase - math.sqrt(max(r * r - (z - v.tyre_r * .985) ** 2, 0))


def tub(b, v, g, look, x0, x1):
    """The sides with the drives' cases, belly, floor, sill and the front's edge."""
    u, z1, zs, hb, k, xn = v.under, v.deck, v.floor + .075, g.hb, g.k, v.nose
    xb = v.rear + .10 * k
    o = rounded([(xn - .09, u), (xn, u + .10), (xn, zs), (x1 + .015, z1), (xb, z1), (xb, u + .16), (xb + .12, u)], [.03, .05, .05, .16, .01, .05, .05], pick(7, 3, 1))
    t = .012
    for s in BOTH:
        b.add(X.slab("BODY SIDE", "body", o, SIDE, *sorted((s * (hb - t), s * hb)), pick(.004, 0, 0), seg=pick(2, 1, 1)))
    w = hb - t + .002
    zf = v.floor
    b.add(rbox("BELLY", "chassis", (xn - .09 - xb - .10, 2 * w, .012), ((xn - .09 + xb + .10) / 2, 0, u + .008), 0, 0), rbox("CAB FLOOR", "chassis", (xn - .04 - x0, 2 * w, .010), ((xn - .04 + x0) / 2, 0, zf - .006), 0, 0),
          rbox("BULKHEAD", "chassis", (.012, 2 * w, z1 - u - .02), (x0 - .01, 0, (z1 + u) / 2), 0, 0))
    c = v.room[1] / 2 - .034
    for s in BOTH:                                                    # the ledge the cage stands on
        b.add(X.slab("BODY LEDGE", "body", [(x0 - .03, s * c), (x1 + .015, s * c), (x1 + .015, s * (hb - .003)), (x0 - .03, s * (hb - .003))], TOP, z1 - .016, z1 - .004, 0))
    # the front: its plate, the bent sill one steps on
    b.add(X.slab("FRONT PLATE", "body", rounded([(xn - .10, u + .004), (xn - .006, u + .102), (xn - .006, zs - .010), (xn - .020, zs), (xn - .115, zs), (xn - .115, zs - .012), (xn - .020, zs - .012), (xn - .020, u + .106), (xn - .108, u + .014)], [0, .045, .012, .010, 0, 0, 0, .04, 0], pick(5, 2, 1)), SIDE, -w, w, 0))
    if X.near():
        ys = np.linspace(-w * .8, w * .8, pick(9, 5, 1))
        b.add(X.slab("STEP", "blackpaint", rounded([(xn - .108, -w * .92), (xn - .024, -w * .92), (xn - .024, w * .92), (xn - .108, w * .92)], .012, pick(3, 1, 1)), TOP, zs, zs + .006, 0))
        b.add(*few([X.slab("STEP TREAD", "greypaint", K.circle(xn - .082 + .032 * i, y + (.022 if i else 0), .010, 8), TOP, zs + .006, zs + .011, 0) for y in ys for i in (0, 1)]))
        b.add(X.slab("FLOOR MAT", "rubber", rounded([(xn - .13, -w + .03), (x0 + .10, -w + .03), (x0 + .10, w - .03), (xn - .13, w - .03)], .03, pick(4, 1, 1)), TOP, zf - .001, zf + .010, 0))
        # tie-down eyes in the nose, a cover plate
        for s in BOTH:
            y = s * w * .74
            e = K._around(X.slab("TIE EYE", "castiron", rounded([(-.034, -.034), (.034, -.034), (.034, .034), (-.034, .034)], .033, pick(7, 4, 1)), FRONT, -.007, .007, 0, holes=[K.circle(0, 0, .016, pick(16, 8, 5))]), 1)
            b.add(X.whole([e]).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), (xn + .022, y, u + .19)))
        b.add(*few([p for y in np.linspace(-.8, .8, 5) for p in X.screw((xn - .005, y * w, zs - .055), (1, 0, 0), .012, "blackpaint")]))
    return zs


def case(b, v, g):
    """The chain's case in each side: a long pressed panel round both axles with its bolts, the flanges the hubs come out of."""
    r, wb, hb = v.tyre_r, v.wheelbase, g.hb
    if not X.near() or v.run == "skid_tracks":
        return
    z = r * .985
    h = .150 * min(1.0, r / .41)
    o = [(h * 1.05, z - h), (h * 1.05, z + h), (-wb - h * 1.05, z + h), (-wb - h * 1.05, z - h)]
    for s in BOTH:
        b.add(X.pressed("CHAIN CASE", "body", o, h * .93, SIDE, *sorted((s * (hb - .010), s * (hb + .014))), .009, pick(9, 4, 1), pick(3, 1, 1)))
        if K.close():
            for x in np.linspace(-.12, -wb + .12, 9):
                for q in BOTH:
                    b.add(*X.screw((x, s * (hb + .014), z + q * (h - .022)), (0, s, 0), .011, "blackpaint", washer=False))
            b.add(X.slab("COVER", "blackpaint", K.circle(-wb / 2, z, .055, 30), SIDE, *sorted((s * (hb + .010), s * (hb + .021))), .003), *[p for a in range(0, 360, 60) for p in X.screw((-wb / 2 + .042 * math.cos(math.radians(a)), s * (hb + .021), z + .042 * math.sin(math.radians(a))), (0, s, 0), .008, "zinc", washer=False)])


def hood(b, v, g, look, x0, zh):
    """The engine's cover between the towers, the cooler's grille in its top, the tailgate behind."""
    hb, k, z1 = g.hb - .012, g.k, v.deck
    xr, e = v.rear + .085 * k, look.edge
    n, m = pick(9, 4, 1), pick(5, 3, 1)
    x0 = x0 - .035
    zr = zh - look.slope * k
    P, R = [(x0, z1 - .10), (x0, zh), (xr, zr), (xr, z1 - .10)], [1.2 * e, 1.8 * e, 1.8 * e, 1.2 * e]
    M = X.cushion(P, R, SIDE, -hb, hb, e, n, m) ^ m3.Manifold.cube((4, 4, 2)).translate((-4 + x0 + .5, -2, z1 - .002))
    way = math.atan2(zh - zr, x0 - xr)
    a, c, w = x0 - .10 * k, xr + .10 * k, hb - .10 * k
    zt = lambda x: zr + (x - xr) * (zh - zr) / (x0 - xr)              # noqa: E731
    if X.near():                                                      # the opening for the hot air
        M = M - prism(cross(rounded([(c, -w), (a, -w), (a, w), (c, w)], .035 * k, pick(6, 3, 1))), TOP, zr - .045, zh + .1)
        lo = (z1 + .09 * k, zh - .13 * k)
        side = (xr + .33 * k, x0 - .08 * k)
        if side[1] - side[0] > .12 and look.modern:
            for s in BOTH:
                M = M - prism(cross(rounded([(side[0], lo[0]), (side[1], lo[0]), (side[1], lo[1]), (side[0], lo[1])], .03, pick(5, 1, 1))), SIDE, *sorted((s * (hb - .024), s * (hb + .1))))
                b.add(*louvres("LOUVRE", *side, *lo, 5, s * hb, s))
    b.add(X.true(solid("HOOD", "body", M, 32), X.Curve(P, R, SIDE, -hb, hb, e)))
    zm = lambda x: zt(x) - .014                                       # noqa: E731
    if X.near():
        L = (a - c) / math.cos(way)
        R_ = np.array([[math.cos(way), 0, -math.sin(way)], [0, 1.0, 0], [math.sin(way), 0, math.cos(way)]])
        at = ((a + c) / 2, 0, zm((a + c) / 2))
        out = [rbox("COOLER", "dark", (L + .01, 2 * w + .01, .004), (0, 0, -.022), 0, 0)]
        for x in np.linspace(-L / 2, L / 2, pick(16, 7, 2))[1:-1]:
            out.append(rbox("GRILLE", "blackpaint", (pick(.012, .03, .1), 2 * w + .004, .010), (x, 0, 0), 0, 0))
        out += [rbox("GRILLE", "blackpaint", (L, .014, .012), (0, y, -.007), 0, 0) for y in np.linspace(-w, w, pick(7, 4, 2))[1:-1]]
        b.add(*[p.moved(R_, at) for p in out])
        # the exhaust's end in the corner
        b.add(tube("EXHAUST", "steel", K.through([(a - .09 * k, w - .09 * k, zm(a) - .03), (a - .09 * k, w - .09 * k, zm(a) + .045), (a - .125 * k, w - .09 * k, zm(a) + .085)], pick(.01, .02, 1)), .030 * k, pick(18, 8, 4)))
        b.add(*few(tube("EXHAUST", "dark", [(a - .124 * k, w - .09 * k, zm(a) + .084), (a - .128 * k, w - .09 * k, zm(a) + .0882)], .025 * k, 14)))
    return zr


def tailgate(b, v, g, look, zr):
    """The door behind the engine: a pressed frame round its grille, the latch, lamps, what the machine is called."""
    hb, k, x0 = g.hb - .018, g.k, v.rear
    z0, z1 = v.under + .30 * k, zr - .012
    n, m, e = pick(9, 4, 1), pick(6, 3, 1), look.crown * k
    c = (.10 if look.modern else .03) * k
    P = [(-hb, z0), (hb, z0), (hb, z1), (-hb, z1)]
    x1 = x0 + .080 * k
    M = X.cushion(P, c, FRONT, x0, x1, (e, 0), n, m)
    if look.modern:                                                   # a wide opening, narrower below
        q = [(-.42 * hb / .50, z0 + .30 * k), (.42 * hb / .50, z0 + .30 * k), (.42 * hb / .50, z1 - .10 * k), (-.42 * hb / .50, z1 - .10 * k)]
        rr = .05 * k
    else:
        q = [(-.70 * hb, z0 + .16 * k), (.70 * hb, z0 + .16 * k), (.70 * hb, z1 - .10 * k), (-.70 * hb, z1 - .10 * k)]
        rr = .015
    if X.near():
        M = M - prism(cross(rounded(q, rr, pick(7, 3, 1))), FRONT, x0 - .1, x0 + .055 * k)
        if K.close():
            zz = z0 + .22 * k
            M = M - prism(cross([(-2, zz), (2, zz), (2, zz + .005), (-2, zz + .005)]), FRONT, x0 - .1, x0 + .008) if look.modern else M
    b.add(X.true(solid("TAILGATE", "body", M, 32), X.Curve(P, c, FRONT, x0, x1, (e, 0))))
    ya, za, zb = q[1][0], q[0][1], q[2][1]
    b.add(rbox("COOLER", "dark", (.004, 2 * ya, zb - za), (x0 + .052 * k, 0, (za + zb) / 2), 0, 0) if X.near() else X.slab("GRILLE", "dark", q, FRONT, x0 - .003, x0 + .002, 0))
    if X.near():
        N = pick(9, 5, 2) if look.modern else pick(13, 6, 2)
        h = (zb - za) / N
        for i in range(N):                                            # slats that lean, their lower edge out
            z = za + h * (i + .5)
            t = .006
            o = [(x0 + .012 * k, z - h * .36), (x0 + .012 * k + t, z - h * .36), (x0 + .044 * k, z + h * .30), (x0 + .044 * k - t, z + h * .30)]
            b.add(X.slab("GRILLE", "blackpaint", o, SIDE, -ya + .001, ya - .001, 0))
        for y in (-ya / 3, ya / 3) if look.modern else (-ya / 2, 0, ya / 2):
            b.add(rbox("GRILLE", "blackpaint", (.010, .012, zb - za), (x0 + .034 * k, y, (za + zb) / 2), 0, 0))
        zl = z0 + .11 * k
        b.add(X.slab("LATCH", "blackpaint", rounded([(-.075 * k, zl - .032 * k), (.075 * k, zl - .032 * k), (.075 * k, zl + .032 * k), (-.075 * k, zl + .032 * k)], .012 * k, pick(4, 1, 1)), FRONT, x0 - .010, x0 + .006, pick(.003, 0, 0), seg=1), *few(rbox("LATCH", "seal", (.006, .10 * k, .022 * k), (x0 - .010, 0, zl), 0, 0)))
        for z in (z0 + .16 * k, z1 - .16 * k):
            b.add(*few(tube("HINGE", "blackpaint", [(x0 + .045 * k, -hb - .004, z - .05 * k), (x0 + .045 * k, -hb - .004, z + .05 * k)], .011 * k, 12)))
        # behind and under it: the bumper, heavy, with the eye to pull at
        ub, zt = v.under + .03, z0 - .012
        o = [(x0 - .012 * k, -hb), (x0 - .012 * k, hb), (x0 + .12 * k, hb + .010), (x0 + .12 * k, -hb - .010)]
        w0 = X.cushion(o, [.05 * k, .05 * k, .01, .01], TOP, ub, zt, .014 * k, pick(7, 3, 1), pick(4, 2, 1))
        cv = X.Curve(o, [.05 * k, .05 * k, .01, .01], TOP, ub, zt, .014 * k)
        w0 = w0 - prism(cross(rounded([(-.09 * k, ub + .06 * k), (.09 * k, ub + .06 * k), (.09 * k, zt - .06 * k), (-.09 * k, zt - .06 * k)], .015, pick(4, 1, 1))), FRONT, x0 - .1, x0 + .09 * k)
        b.add(X.true(solid("BUMPER", look.low, w0, 32), cv), rbox("TOW POCKET", "dark", (.004, .17 * k, zt - ub - .13 * k), (x0 + .085 * k, 0, (ub + zt) / 2), 0, 0), tube("TOW PIN", "steel", [(x0 + .030 * k, 0, ub + .04 * k), (x0 + .030 * k, 0, zt + .0)], .013 * k, pick(14, 7, 4)))
        if K.close():
            wh = K.against((x0 - .0008, 0, z0 + .245 * k + (.02 if look.modern else -.13) * k), (-1, 0, 0))
    else:
        b.add(rbox("BUMPER", look.low, (.12 * k, 2 * hb, z0 - v.under - .04), (x0 + .05 * k, 0, (z0 + v.under + .02) / 2), 0, 0))


def towers(b, v, g, look):
    """A narrow box on each side, open to the front: the arm, its link and the foot of the lifting cylinder stand in it."""
    k, S, (ta, tb) = g.k, g.S, g.tower
    near = X.near()
    back, zb = v.rear + .015, v.under + .16
    zt = S((0, C[1] + .125 if look.modern else C[1] + .11))[1]
    F = lambda x, z: (min(S((x, 0))[0], chord(v, z)), z)              # noqa: E731
    z2, z3 = S((0, .92))[1], S((0, .64))[1]
    front = [F(-1.555, zb), F(-1.51, z3), F(-1.40, z2), (S((-1.415, 0))[0], S((0, 1.22))[1]), (S((-1.49, 0))[0], zt)]
    o = [(back, zb), *front, (back, zt)]
    ro = rounded(o, [.03 * k, .02, .12 * k, .10 * k, .10 * k, .09 * k, look.corner * k], pick(8, 3, 1))
    for s in BOTH:
        for q in BOTH:
            a, c = sorted((s * g.y + q * ta, s * g.y + q * tb))
            b.add(X.slab("TOWER", "body", ro, SIDE, a, c, pick(.0045, 0, 0), seg=pick(2, 1, 1)))
            if near:
                out = s * g.y + q * tb
                x, z = S(G)
                w, r = (x, out, z), .042
                b.add(*few(eye("TOWER EYE", w, q, r * k, .009 * k)))
        # its back: one bent sheet from the bumper over the top
        c = cross(ro)
        ring = (c.offset(-.004, m3.JoinType.Round, 2.0, 24) - c.offset(-.016 * k, m3.JoinType.Round, 2.0, 24)) ^ cross([(back - 1, zb - 1), (back + .035 * k, zb - 1), (back + .035 * k, zt - .10 * k), (S((-1.60, 0))[0], zt - .05 * k), (S((-1.60, 0))[0], zt + 1), (back - 1, zt + 1)])
        b.add(K.sheet("TOWER BACK", "body", ring, SIDE, s * g.y - ta - .001, s * g.y + ta + .001, 0))
        if not near:
            continue
        # pins: the cylinder's foot goes through both plates; the arm's own pins stand on the arm, the link's here
        x, z = S(G)
        b.add(*X.flat(X.pin("TOWER PIN", (x, s * g.y, z), tb + .016 * k, .024 * k, s, 150, side=(s,))))
        # the cover over the hoses, screwed on the outer plate
        z4, z5, xa, xb, y = S((0, .90))[1], S((0, 1.33))[1], back + .055 * k, S((-1.475, 0))[0], s * (g.y + tb)
        b.add(X.pressed("TOWER COVER", "body", [(xa, z4), (xb, z4), (xb, z5), (xa, z5)], .035 * k, SIDE, *sorted((y - s * .006, y + s * .008)), .005, pick(6, 2, 1), pick(3, 1, 1)))
        b.add(*X.flat([K.bolt((x, y + s * .008, z), (0, s, 0), .010, "blackpaint") for x in (xa + .022 * k, xb - .022 * k) for z in (z4 + .022 * k, z5 - .022 * k)]))
        # inside, between tower and body
        b.add(rbox("TOWER FOOT", "body", (.16 * k, g.y - tb - g.hb + .014, .20 * k), (back + .13 * k, s * (g.y - tb + g.hb) / 2, zb + .22 * k), 0, 0), rbox("TOWER FOOT", "body", (.14 * k, g.y - tb - g.hb + .014, .12 * k), (back + .13 * k, s * (g.y - tb + g.hb) / 2, v.deck + .08 * k), 0, 0))
        lamps(b, v, g, look, s, back)


def lamps(b, v, g, look, s, back):
    """A tower's rear lamps, in a case let into its back."""
    k = g.k
    c = "L" if s > 0 else "R"
    z = g.S((0, 1.16))[1]
    w = .066 * k
    b.add(X.pressed("REAR LAMP", "blackpaint", [(s * g.y - w, z - .135 * k), (s * g.y + w, z - .135 * k), (s * g.y + w, z + .135 * k), (s * g.y - w, z + .135 * k)], (.022 if look.modern else .006) * k, FRONT, back - .020, back + .006, (.006, 0), pick(5, 2, 1), pick(3, 1, 1)))
    for i, (nm, fn, m) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
        b.lamp("REAR LAMP", f"{nm}.{c}", fn, (.012, 1.62 * w, .070 * k), (back - .022, s * g.y, z + (i - 1) * .080 * k), (-1, 0, 0), .005, m, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))


def body(look):
    @drawn
    def make(v):
        b, g = Bench(v), geo(v)
        k = g.k
        x0, x1 = v.seat[0] - v.room[0] / 2, v.seat[0] + v.room[0] / 2
        zh = 1.255 * k
        tub(b, v, g, look, x0, x1)
        case(b, v, g)
        zr = hood(b, v, g, look, x0, zh)
        tailgate(b, v, g, look, zr)
        towers(b, v, g, look)
        xb = v.rear + .06
        b.boxes = [((x0 - xb, 2 * g.hb, zh - v.under - .05), ((x0 + xb) / 2, 0, (zh + v.under) / 2)), ((v.nose - x0, 2 * g.hb, v.floor + .05 - v.under), ((v.nose + x0) / 2, 0, (v.floor + v.under) / 2))]
        return b.done()
    return make


ASKS = (*SIZES, "lifts", "top", "run")
MODULES = (Body("skid", "Today's, round", body(NOW), weight=5, asks=ASKS), Body("skid_old", "Of the nineties, flat sheets", body(OLD), weight=1, asks=ASKS))
