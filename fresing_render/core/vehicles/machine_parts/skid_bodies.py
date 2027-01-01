"""A skid steer loader's body (task 0891f, drawn again after real ones in round 2): narrow between the wheels, a ledge over them, and behind the driver as wide as
the machine: a side plate cut round the rear wheel or track, the arm in the slot between it and the hood, one door right across the back over a heavy bumper.
``Look`` = today's or one of the nineties; places: ``skid_arms.geo``, the tables are read from the same drawing."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, m3, math, pick, prism, rounded, tube
from ..kit import FRONT, SIDE, TOP, rbox, solid
from ._kit import Bench, Body
from .bodies import SIZES
from .loader_bodies import louvres
from .skid_arms import SHELF, geo, outline

# from the side (x, z, how round the corner is); the side plate begins with the bumper's top, then up along the wheel's room, the slanted front edge, the top
SIDE_NOW = [(-2.082, .470, .015), (-1.664, .470, .02), (-1.565, .715, .30), (-1.345, .812, .03), (-1.530, .925, .45), (-1.640, 1.190, .9), (-1.712, 1.394, .10), (-1.860, 1.392, .25), (-2.082, 1.316, .02)]
SIDE_OLD = [(-2.082, .470, .01), (-1.664, .470, .01), (-1.500, .812, .02), (-1.400, .812, .02), (-1.640, 1.100, .03), (-1.640, 1.392, .05), (-2.082, 1.392, .03)]
DOOR = (-2.192, -2.098, .478, 1.306)                                  # x behind, x in front, z below, z above
BUMPER = [(-2.200, .402, .02), (-2.200, .462, .012), (-1.540, .462, .01), (-1.630, .252, .02), (-1.710, .264, .1), (-1.987, .308, .1)]
HOOD = [(-2.082, .60, 0), (-1.190, .60, 0), (-1.190, 1.446, .03), (-1.560, 1.432, .5), (-1.800, 1.388, .5), (-2.082, 1.318, .02)]
HOOD_OLD = [(-2.082, .60, 0), (-1.190, .60, 0), (-1.190, 1.430, .01), (-2.082, 1.392, .01)]
BACK = -1.190                                                         # the hood's front end = the cage's back
VENT = [(-2.030, .860), (-1.800, .860), (-1.715, 1.105), (-2.030, 1.105)]


@dataclass(frozen=True)
class Look:
    crown: float = .040                                               # how round the rear door's edges are
    corner: float = .060                                              # … its corners, seen from behind
    edge: float = .012                                                # the hood's edges
    side: tuple = tuple(SIDE_NOW)
    hood: tuple = tuple(HOOD)
    modern: bool = True


NOW, OLD = Look(), Look(.010, .012, .006, tuple(SIDE_OLD), tuple(HOOD_OLD), False)


def place(v):
    """``M`` = the drawing's points on this machine."""
    g = geo(v)
    g.M = lambda P: np.stack([np.asarray(g.S((x, z))) for x, z in np.asarray(P, float)[:, :2]])
    g.line = lambda P, n=None: np.concatenate([g.M(P), np.asarray(P, float)[:, 2:] * g.k], 1)
    return g


def chord(v, z) -> float:
    """How far a wheel reaches back at a height, with the room round it."""
    r = v.tyre_r + .050
    return -v.wheelbase - math.sqrt(max(r * r - (z - v.tyre_r * .985) ** 2, 0))


def side_plate(v, g, look):
    """The side plate's outline; its lower front corner gives way to the wheel."""
    P = g.line(look.side)
    o = rounded(P[:, :2], P[:, 2], pick(9, 4, 1))
    if not v.run.startswith("skid_track"):
        r = v.tyre_r + .050
        c = cross(o) - cross(K.circle(-v.wheelbase, v.tyre_r * .985, r, pick(110, 60, 20))) - cross([(-v.wheelbase, 0), (0, 0), (0, v.tyre_r + r * .2), (-v.wheelbase, v.tyre_r + r * .2)])
        o = np.asarray(max(c.simplify(.0006).to_polygons(), key=len))
    return o


def tub(b, v, g, look, x0, x1):
    """Between the wheels: the sides, belly, floor, the sill one steps on; the drives' cases below, wider, and the ledge over the wheels."""
    u, z1, zs, hb, k, xn = v.under, v.deck, v.floor + .070, g.hb, g.k, v.nose
    xb = g.S((-1.72, 0))[0]
    zl = SHELF * k
    o = rounded([(xn - .10, u), (xn, u + .11), (xn, zs + .02), (x1 + .010, z1), (xb, z1), (xb, u)], [.03, .06, .06, .05, 0, 0], pick(7, 3, 1))
    t = .012
    for s in BOTH:
        b.add(X.slab("BODY SIDE", "body", o, SIDE, *sorted((s * (hb - t), s * hb)), pick(.004, 0, 0), seg=pick(2, 1, 1)))
    w = hb - t + .002
    zf = v.floor
    b.add(rbox("BELLY", "chassis", (xn - .10 - xb, 2 * w, .012), ((xn - .10 + xb) / 2, 0, u + .008), 0, 0), rbox("CAB FLOOR", "chassis", (xn - .04 - x0, 2 * w, .010), ((xn - .04 + x0) / 2, 0, zf - .006), 0, 0),
          rbox("BULKHEAD", "chassis", (.012, 2 * w, z1 - u - .02), (x0 - .01, 0, (z1 + u) / 2), 0, 0))
    b.add(X.slab("FRONT PLATE", "body", rounded([(xn - .11, u + .004), (xn - .006, u + .112), (xn - .006, zs - .010), (xn - .020, zs), (xn - .115, zs), (xn - .115, zs - .012), (xn - .020, zs - .012), (xn - .020, u + .116), (xn - .118, u + .014)], [0, .055, .012, .010, 0, 0, 0, .05, 0], pick(5, 2, 1)), SIDE, -w, w, 0))
    # the ledge over the wheels: a bent plate, its edge turned down; the arms' bars stand on it
    xa, xe = g.S((-1.40, 0))[0], g.S((.035, 0))[0]
    yo, lip = g.y + .056 * k, .085 * k
    if not v.run.startswith("skid_track") and zl - lip < 2 * v.tyre_r + .012:      # wheels put closer together: the ledge ends beside the tyres
        yo = min(yo, v.width / 2 - v.tyre_w + .004)
    e = pick(5, 2, 1)
    prof = rounded([(hb - .004, zl - .012), (yo - .012, zl - .012), (yo - .012, zl - lip), (yo, zl - lip), (yo, zl), (hb - .004, zl)], [0, .010, 0, 0, .022, 0], e)
    for s in BOTH:
        L = prism(cross(prof * [s, 1]), FRONT, xa, xe)
        if X.near():                                                  # cut to the wheel's side in front
            L = L - prism(cross([(xe - .09 * k, 0), (xe + .1, 0), (xe + .1, zl - .010), (xe - .03 * k, zl - .012)]), SIDE, -2, 2)
        b.add(solid("LEDGE", "body", L, 32))
        if X.near():
            b.add(rbox("LEDGE END", "body", (.012, yo - hb, .085 * k), (xa + .006, s * (hb + yo) / 2, zl - .045 * k), 0, 0))
    if X.near():
        ys = np.linspace(-w * .8, w * .8, pick(9, 5, 1))
        b.add(X.slab("STEP", "blackpaint", rounded([(xn - .108, -w * .92), (xn - .024, -w * .92), (xn - .024, w * .92), (xn - .108, w * .92)], .012, pick(3, 1, 1)), TOP, zs, zs + .006, 0))
        b.add(*few([X.slab("STEP TREAD", "greypaint", K.circle(xn - .082 + .032 * i, y + (.022 if i else 0), .010, 8), TOP, zs + .006, zs + .011, 0) for y in ys for i in (0, 1)]))
        b.add(X.slab("FLOOR MAT", "rubber", rounded([(xn - .13, -w + .03), (x0 + .10, -w + .03), (x0 + .10, w - .03), (xn - .13, w - .03)], .03, pick(4, 1, 1)), TOP, zf - .001, zf + .010, 0))
        for s in BOTH:                                                # tie-down eyes in the nose
            y = s * w * .74
            q = K._around(X.slab("TIE EYE", "castiron", rounded([(-.034, -.034), (.034, -.034), (.034, .034), (-.034, .034)], .033, pick(7, 4, 1)), FRONT, -.007, .007, 0, holes=[K.circle(0, 0, .016, pick(16, 8, 5))]), 1)
            b.add(X.whole([q]).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), (xn + .022, y, u + .19)))
        b.add(*few([p for y in np.linspace(-.8, .8, 5) for p in X.screw((xn - .005, y * w, zs - .055), (1, 0, 0), .012, "blackpaint")]))


def case(b, v, g):
    """The chain's case in each side, wider than the body over it: a long pressed box round both axles with its bolts, the flanges the hubs come out of."""
    if not X.near():
        return
    hb = g.hb
    if v.run.startswith("skid_track"):
        return
    r, wb = v.tyre_r, v.wheelbase
    z = r * .985
    h = min(.150 * r / .41, z - v.under - .012)
    yo = v.width / 2 - 1.16 * v.tyre_w - .002
    for s in BOTH:
        b.add(X.pressed("CHAIN CASE", "body", [(h * 1.05, z - h), (h * 1.05, z + h), (-wb - h * 1.05, z + h), (-wb - h * 1.05, z - h)], h * .93, SIDE, *sorted((s * (hb - .010), s * yo)), .014, pick(9, 4, 1), pick(3, 1, 1)))
        if K.close():
            for x in np.linspace(-.12, -wb + .12, 9):
                for q in BOTH:
                    b.add(*X.screw((x, s * yo, z + q * (h - .026)), (0, s, 0), .011, "blackpaint", washer=False))
            b.add(X.slab("COVER", "blackpaint", K.circle(-wb / 2, z, .055, 30), SIDE, *sorted((s * (yo - .004), s * (yo + .008))), .003), *[p for a in range(0, 360, 60) for p in X.screw((-wb / 2 + .042 * math.cos(math.radians(a)), s * (yo + .008), z + .042 * math.sin(math.radians(a))), (0, s, 0), .008, "zinc", washer=False)])


def hood(b, v, g, look):
    """The engine's cover between the arms: painted sides, a dark lid with the cooler's grille in it, the exhaust."""
    k, hb = g.k, g.hb
    P = g.line(look.hood)
    o = rounded(P[:, :2], P[:, 2], pick(8, 3, 1))
    b.add(X.slab("HOOD", "body", o, SIDE, -hb, hb, pick(look.edge, 0, 0), seg=pick(4, 1, 1)))
    if not X.near():
        return
    top = lambda x: float(np.interp(x, *g.M(np.array(look.hood)[::-1][:-2]).T))      # noqa: E731    the lid's height
    xa, xb = g.S((-1.995, 0))[0], g.S((-1.235, 0))[0]
    w = hb - .045 * k
    xs = [x for x in np.linspace(xa, xb, pick(26, 9, 2))]
    lid = [(x, top(x) - .004) for x in xs] + [(x, top(x) + .012) for x in xs[::-1]]
    ga, gb = g.S((-1.900, 0))[0], g.S((-1.560, 0))[0]
    gw = w - .075 * k
    M = prism(cross(lid), SIDE, -w, w) ^ prism(cross(rounded([(xa, -w), (xb, -w), (xb, w), (xa, w)], .05 * k, pick(6, 3, 1))), TOP, 0, 3)
    M = M - prism(cross(rounded([(ga, -gw), (gb, -gw), (gb, gw), (ga, gw)], .035 * k, pick(5, 2, 1))), TOP, 0, 3)
    b.add(solid("HOOD LID", "blackpaint" if look.modern else "body", M, 32))
    N = pick(17, 7, 2)
    b.add(X.slab("COOLER", "dark", [(ga - .01, top(ga) + .001), (gb + .01, top(gb) + .001), (gb + .01, top(gb) + .004), (ga - .01, top(ga) + .004)], SIDE, -gw - .005, gw + .005, 0))
    for x in np.linspace(ga, gb, N + 2)[1:-1]:                        # slats that lean back
        z, d = top(x), (gb - ga) / N
        b.add(X.slab("GRILLE", "blackpaint", [(x - d * .32, z + .003), (x - d * .32 + .004, z + .003), (x + d * .30, z + .0115), (x + d * .30 - .004, z + .0115)], SIDE, -gw, gw, 0))
    b.add(*[rbox("GRILLE", "blackpaint", (gb - ga, .012, .006), ((ga + gb) / 2, y, (top(ga) + top(gb)) / 2 + .008), 0, 0).moved(*tilt((ga + gb) / 2, (top(ga) + top(gb)) / 2 + .008, math.atan2(top(gb) - top(ga), gb - ga))) for y in np.linspace(-gw, gw, pick(5, 3, 2))[1:-1]])
    # the exhaust's end beside it, a filler's cap, the lid's two hinges
    x, y, z = g.S((-1.440, 0))[0], w - .11 * k, top(g.S((-1.440, 0))[0])
    b.add(tube("EXHAUST", "steel", K.through([(x, y, z - .01), (x, y, z + .060 * k), (x - .045 * k, y, z + .105 * k)], pick(.01, .02, 1)), .028 * k, pick(20, 8, 4)), *few(tube("EXHAUST", "dark", [(x - .0445 * k, y, z + .104 * k), (x - .048 * k, y, z + .1082 * k)], .024 * k, 16)))
    b.add(X.turned("HEAT SHIELD", "blackpaint", [(.030 * k, 0), (.052 * k, 0), (.052 * k, .012), (.030 * k, .016)], pick(26, 9, 5)).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (x, y, z + .010)))
    if K.close():
        x, y = g.S((-1.360, 0))[0], -w + .13 * k
        z = top(x) + .012
        b.add(X.turned("FILLER CAP", "plastic", [(0, 0), (.044, 0), (.044, .016), (.038, .022), (0, .022)], 26).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (x, y, z)))
        for s in BOTH:
            b.add(*X.hinge((xb + .012, s * w * .62, top(xb) + .006), (0, 1, 0), (0, 0, 1), .10))


def tilt(x, z, a):
    """A turn about y at a place: (R, t) for ``moved``."""
    R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1.0, 0], [math.sin(a), 0, math.cos(a)]])
    p = np.array([x, 0, z])
    return R, p - R @ p


def vents(b, v, g):
    """A dark grille in the body's side before the hood, seen under the arm: the engine's air comes in there."""
    k = g.k
    if not X.near():
        return
    P = g.M([(-1.400, .800), (-1.215, .800), (-1.215, 1.075), (-1.400, 1.045)])
    for s in BOTH:
        y = s * g.hb
        b.add(X.slab("AIR INLET", "blackpaint", rounded(P, .014, pick(4, 1, 1)), SIDE, *sorted((y - s * .004, y + s * .010)), pick(.003, 0, 0), seg=1, holes=[K.grown(P, -.018)]))
        q = K.grown(P, -.017)
        b.add(X.slab("AIR INLET", "dark", q, SIDE, *sorted((y + s * .001, y + s * .002)), 0))
        x0, z0 = q.min(0)
        x1, z1 = q.max(0)
        c = cross(q)
        bars = None
        for x in np.linspace(x0, x1, pick(5, 3, 2))[1:-1]:
            r = cross([(x - .006, z0), (x + .006, z0), (x + .006, z1), (x - .006, z1)])
            bars = r if bars is None else bars + r
        for z in np.linspace(z0, z1, pick(9, 4, 2))[1:-1]:
            bars = bars + cross([(x0, z - .005), (x1, z - .005), (x1, z + .005), (x0, z + .005)])
        b.add(K.sheet("AIR INLET", "blackpaint", bars ^ c, SIDE, *sorted((y + s * .002, y + s * .007)), 0))


def sides(b, v, g, look):
    """The side plates with a lip turned in all round, the bent sheet over the wheel, the floor of the slot the arm lies in."""
    k = g.k
    o = side_plate(v, g, look)
    ya, yb = g.out - .012 * k, g.out
    zb = .468 * k
    near = X.near()
    slot = g.M(VENT)
    if near:
        slot = rounded(slot, .022 * k, pick(5, 2, 1))
    for s in BOTH:
        b.add(X.slab("SIDE PLATE", "body", o, SIDE, *sorted((s * ya, s * yb)), pick(.0045, 0, 0), seg=pick(2, 1, 1), holes=[slot] if near and look.modern else ()))
        if not near:
            continue
        c = cross(o)
        lip = c.offset(-.003, m3.JoinType.Round, 2.0, 24) - c.offset(-.013 * k, m3.JoinType.Round, 2.0, 24)
        for q in lip.simplify(.0006).decompose():
            b.add(K.sheet("SIDE PLATE", "body", q, SIDE, *sorted((s * (ya - .026 * k), s * (ya + .002))), 0))
        if look.modern:                                               # the opening in it: slats, dark behind them
            c = cross(slot)
            b.add(X.slab("SIDE VENT", "dark", slot, SIDE, *sorted((s * (ya - .004), s * (ya - .002))), 0))
            z0, z1, x0, x1 = slot[:, 1].min(), slot[:, 1].max(), slot[:, 0].min(), slot[:, 0].max()
            N = pick(7, 4, 2)
            for i in range(N):
                z = z0 + (z1 - z0) * (i + .5) / N
                q = c ^ cross([(x0, z - .013 * k), (x1, z - .013 * k), (x1, z + .009 * k), (x0, z + .009 * k)])
                b.add(K.sheet("SIDE VENT", "blackpaint", q, SIDE, *sorted((s * (ya - .003), s * (yb - .003))), pick(.003, 0, 0), seg=1))
        # over the wheel, between plate and body
        yi = g.hb - .002
        P = np.array([p for p in o if p[0] > g.S((-1.72, 0))[0] and p[1] < .835 * k and p[1] > zb + .002])
        if len(P) > 1:
            P = P[np.argsort(P[:, 1])]
            d = np.gradient(P, axis=0)
            d /= np.linalg.norm(d, axis=1)[:, None]
            Q = P + np.stack([-d[:, 1], d[:, 0]], 1) * .010 * k
            b.add(X.slab("WHEEL ROOM", "body", np.concatenate([P, Q[::-1]]), SIDE, *sorted((s * yi, s * (ya + .002))), 0))
        xa, xe = g.S((-2.075, 0))[0], float(o[o[:, 1] < zb + .02][:, 0].max())
        b.add(rbox("SLOT FLOOR", "body", (xe - xa, ya - yi + .004, .010), ((xe + xa) / 2, s * (ya + yi) / 2, zb + .009), 0, 0))
        b.add(*few([K.bolt((x, s * yb, z), (0, s, 0), .010, "blackpaint") for x, z in g.M([(-2.045, .56), (-2.045, .78), (-2.045, 1.26), (-1.80, .52)])]))


def rear_door(b, v, g, look):
    """One door right across the back, in the machine's colour: a wide grille, the lamps let into dark cases at its ends, the latch."""
    k, hw = g.k, g.out - .004
    x0, x1, z0, z1 = (g.S((DOOR[0], 0))[0], g.S((DOOR[1], 0))[0], DOOR[2] * k, (DOOR[3] if look.modern else 1.385) * k)
    e = (look.crown * k, 0)
    P, c = [(-hw, z0), (hw, z0), (hw, z1), (-hw, z1)], look.corner * k
    M = X.cushion(P, c, FRONT, x0, x1, e, pick(9, 4, 1), pick(7, 3, 1))
    a = .335 * hw / .645
    q = [(-a - .060 * k, .700 * k), (a + .060 * k, .700 * k), (a, 1.185 * k), (-a, 1.185 * k)][::1] if look.modern else [(-.36 * k, .66 * k), (.36 * k, .66 * k), (.36 * k, 1.20 * k), (-.36 * k, 1.20 * k)]
    gr = rounded(q, (.045 if look.modern else .012) * k, pick(7, 3, 1))
    yl, wl = hw - .110 * k, (.058 if look.modern else .052) * k
    la, lb = (.905 * k, 1.205 * k) if look.modern else (1.00 * k, 1.20 * k)
    if X.near():
        M = M - prism(cross(gr), FRONT, x0 - .1, x0 + .060 * k)
        for s in BOTH:
            M = M - prism(cross(rounded([(s * yl - wl, la), (s * yl + wl, la), (s * yl + wl, lb), (s * yl - wl, lb)], .022 * k, pick(5, 1, 1))), FRONT, x0 - .1, x0 + .026 * k)
        if look.modern and K.close():                                 # a pressed line under the grille
            zz = .630 * k
            M = M - prism(cross(rounded([(-hw * .80, zz), (hw * .80, zz), (hw * .80, zz + .010), (-hw * .80, zz + .010)], .004, 3)), FRONT, x0 - .1, x0 + .005)
    b.add(X.true(solid("REAR DOOR", "body", M, 32), X.Curve(P, c, FRONT, x0, x1, e)))
    if not X.near():
        b.add(X.slab("GRILLE", "dark", gr, FRONT, x0 - .003, x0 + .002, 0))
    else:
        g0 = cross(gr)
        b.add(X.slab("COOLER", "dark", gr, FRONT, x0 + .056 * k, x0 + .060 * k, 0))
        zz0, zz1 = gr[:, 1].min(), gr[:, 1].max()
        N = pick(11, 6, 2)
        for i in range(N):
            z = zz0 + (zz1 - zz0) * (i + .5) / N
            h = (zz1 - zz0) / N
            wy = float(np.interp(z, [zz0, zz1], [abs(q[0][0]), abs(q[2][0])])) + .001
            b.add(X.slab("GRILLE", "blackpaint", [(x0 + .008 * k, z - h * .34), (x0 + .013 * k, z - h * .36), (x0 + .046 * k, z + h * .30), (x0 + .041 * k, z + h * .32)], SIDE, -wy, wy, 0))
        for y in np.linspace(-a, a, 4 if look.modern else 5)[1:-1]:
            b.add(rbox("GRILLE", "blackpaint", (.010, .012, zz1 - zz0), (x0 + .034 * k, y, (zz0 + zz1) / 2), 0, 0))
        del g0
        z = .588 * k                                                  # the latch: a flap one pulls in a cup
        b.add(X.pressed("LATCH", "blackpaint", [(-.085 * k, z - .034 * k), (.085 * k, z - .034 * k), (.085 * k, z + .034 * k), (-.085 * k, z + .034 * k)], .014 * k, FRONT, x0 - .007, x0 + .010, (.005, 0), pick(5, 2, 1), pick(3, 1, 1)), *few(rbox("LATCH", "seal", (.004, .110 * k, .030 * k), (x0 - .0085, 0, z - .004), 0, 0)))
        for z in (.60 * k, 1.15 * k):
            b.add(*few(tube("HINGE", "blackpaint", [(x1 + .006, -hw - .004, z - .05 * k), (x1 + .006, -hw - .004, z + .05 * k)], .011 * k, 14)))
        # dark between the door and the machine
        b.add(rbox("DOOR SEAL", "seal", (.022 * k, 2 * hw - .05, z1 - z0 - .05), (x1 + .008 * k, 0, (z0 + z1) / 2), 0, 0))
    for s in BOTH:
        d = "L" if s > 0 else "R"
        b.add(X.pressed("REAR LAMP", "blackpaint", [(s * yl - wl + .003, la + .003), (s * yl + wl - .003, la + .003), (s * yl + wl - .003, lb - .003), (s * yl - wl + .003, lb - .003)], .019 * k, FRONT, x0 + .006, x0 + .024 * k, (.004, 0), pick(5, 2, 1), pick(3, 1, 1)))
        h = (lb - la) / 3
        for i, (nm, fn, m) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
            b.lamp("REAR LAMP", f"{nm}.{d}", fn, (.012, 1.62 * wl, h * .80), (x0 - .006, s * yl, la + h * (i + .5)), (-1, 0, 0), .006 * k, m, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))


def bumper(b, v, g, look):
    """Heavy, dark, as wide as the machine: it slopes up to the back so that the machine can climb; a pin to pull at, a flap in its underside."""
    k = g.k
    P = g.line(BUMPER)
    o = rounded(P[:, :2], P[:, 2], pick(5, 2, 1))
    hw = g.out + .004
    x0, xw = P[0][0], g.S((-1.690, 0))[0]
    if not v.run.startswith("skid_track"):
        xw = min(xw, chord(v, .35 * k) - .01, chord(v, .45 * k) - .01)
    r = (.075 if look.modern else .015) * k
    plan = [(x0, -hw), (x0, hw), (xw, hw), (xw, -hw)]
    M = X.cushion(plan, [r, r, .012, .012], TOP, .20 * k, .462 * k, (0, .010 if K.close() else 0), pick(9, 3, 1), pick(4, 1, 1)) ^ prism(cross(o), SIDE, -hw - .1, hw + .1)
    yi = g.hb - .004
    M = M + (prism(cross(o), SIDE, -yi, yi) ^ m3.Manifold.cube((3, 3, 3)).translate((xw - .02, -1.5, -1)))
    if X.near():
        M = M - prism(cross(rounded([(-.10 * k, .335 * k), (.10 * k, .335 * k), (.10 * k, .430 * k), (-.10 * k, .430 * k)], .015, pick(4, 1, 1))), FRONT, x0 - .1, x0 + .10 * k)
        for s in BOTH:                                                # the eyes to tie it down with
            M = M - prism(cross(rounded([(s * .50 * k - .045 * k, .372 * k), (s * .50 * k + .045 * k, .372 * k), (s * .50 * k + .045 * k, .424 * k), (s * .50 * k - .045 * k, .424 * k)], .024 * k, pick(6, 2, 1))), FRONT, x0 - .1, x0 + .07 * k)
    b.add(solid("BUMPER", "blackpaint", M, 32))
    if X.near():
        b.add(tube("TOW PIN", "steel", [(x0 + .032 * k, 0, .325 * k), (x0 + .032 * k, 0, .470 * k)], .013 * k, pick(14, 7, 4)), *few(X.turned("TOW PIN HEAD", "steel", [(0, 0), (.022 * k, 0), (.022 * k, .010), (0, .010)], 18).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (x0 + .032 * k, 0, .461 * k))))


def body(look):
    @drawn
    def make(v):
        b, g = Bench(v), place(v)
        k = g.k
        x0, x1 = v.seat[0] - v.room[0] / 2, v.seat[0] + v.room[0] / 2
        tub(b, v, g, look, x0, x1)
        case(b, v, g)
        hood(b, v, g, look)
        vents(b, v, g)
        sides(b, v, g, look)
        rear_door(b, v, g, look)
        bumper(b, v, g, look)
        xb = g.S((-2.15, 0))[0]
        zh = 1.36 * k
        b.boxes = [((x0 - xb, 2 * g.out, zh - .33 * k), ((x0 + xb) / 2, 0, (zh + .33 * k) / 2)), ((v.nose - x0, 2 * g.hb, v.floor + .05 - v.under), ((v.nose + x0) / 2, 0, (v.floor + v.under) / 2))]
        return b.done()
    return make


ASKS = (*SIZES, "lifts", "top", "run")
MODULES = (Body("skid", "Today's, round", body(NOW), weight=5, asks=ASKS), Body("skid_old", "Of the nineties, flat sheets", body(OLD), weight=1, asks=ASKS))

del louvres, outline
