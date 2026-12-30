"""Heavy telehandlers for 12 to 30 t, drawn after real ones (task 0891d): the boom in the middle, its pin high in a tail that curls up at the back, a drop-shaped cab under a hood of steel
that comes up from behind, the engine in a long cover on the right, a box with steps on the left, large tyres. Numbers: ``tasks/0891/REF-telehandlers.md``."""
from __future__ import annotations

from . import tele_small as S
from ._kit import Body, Place, np
from ._lift import SIDE, badge, drawn, rbox, revolve, slab, soft, tube, turned, vents
from .tele_farm import steps
from .tele_small import BODY, Cabin, Fit, smooth


def fit(v):
    return Fit(v, 3.30, .745, -4.70, 3.015)


def ys(v):
    """Where the frame's plates end beside the boom: left, right."""
    s = v.arm_wide / 2 + .046 + .030
    return v.arm[1] + s, v.arm[1] - s


TAIL = [(-2.600, .90), (-2.640, 1.95), (-2.720, 2.100), (-3.350, 2.120), (-3.850, 2.225), (-4.200, 2.430), (-4.400, 2.500), (-4.570, 2.480), (-4.665, 2.340), (-4.690, 1.950), (-4.600, 1.560), (-4.600, .90), (-4.480, .78), (-3.800, .74)]


@drawn("body", limits=S.MOST["body"])
def heavy(m, v):
    """The frame and its tail, the weight with the slits behind the wheels, the engine's cover, filter and decks over the rear wheels, the box with the steps, the guards."""
    q, w, (hx, hy, hz) = fit(v), v.width / 2, v.arm
    (yl, yr), R, k = ys(v), v.tyre_r, v.width / 2.50
    S.frame(m, v, q([(.36, .62), (.46, .90), (.44, 1.22), (.34, 1.44), (.02, 1.50), (-1.20, 1.56), (-2.40, 1.72), (-3.00, 1.90), (-3.30, 1.90), (-3.30, .95), (-2.90, .72), (-2.30, .56), (-.90, .56), (-.45, .66)]),
            [.10, .12, .15, .12, .3, .5, .5, .1, .03, .03, .2, .2, .2, .2], belly=(q.x(.38), q.x(-4.10), q.z(.58), q.z(.88)), t=.030, tubes=((q.x(.38), q.z(.86), .060),), gap=.046, mat="body")
    # ---- the tail: narrow between the wheels, curled up round the boom's pin
    S.tail_box(m, v, q(TAIL), [.05, .10, .12, .8, .9, .35, .16, .12, .16, .5, .3, .10, .10, .3], yl + .035 * k, yr - .035 * k, v.arm_wide / 2 + .042, min(q.z(1.12), hz + S.own(v, "bfz", -1) - 1.8 * S.own(v, "br", .09)), hx - .30, .16, rnd=.045)
    # ---- the weight behind the wheels: its sides stand back above, the slits of the cooler in its rear
    back = q([(-4.130, .80), (-4.080, 1.10), (-4.150, 1.52), (-4.330, 1.640), (-4.610, 1.620), (-4.700, 1.45), (-4.660, 1.20), (-4.700, .98), (-4.620, .790), (-4.400, .745)])
    half = w - .30 * k
    S.weight_bar(m, v, back, [.08, .3, .20, .12, .10, .12, .2, .12, .10, .2], half, .20, rnd=.040, holes=[([(q.x(-4.44), hy - v.arm_wide / 2 - .042), (q.x(-3.9), hy - v.arm_wide / 2 - .042), (q.x(-3.9), hy + v.arm_wide / 2 + .042), (q.x(-4.44), hy + v.arm_wide / 2 + .042)], S.TOP, q.z(1.02), 9)])
    if m.near:
        for z, wd in ((1.29, .92), (1.07, .92)):
            m.add(vents((q.x(-4.676 if z > 1.2 else -4.682), 0, q.z(z)), (-1, 0, .0), (0, 1, 0), wd * k, .17 * k, 5))
        badge(m, (q.x(-4.696) + .003, 0, q.z(1.475)), (-1, 0, 0), .10)
        m.add(tube("TOW PIN", "zinc", [(q.x(-4.79), 0, q.z(.77)), (q.x(-4.79), 0, q.z(1.04))], .026, 16), *(slab("TOW EYE", "blackpaint", S.rounded([(q.x(-4.60), -.11), (q.x(-4.87), -.11), (q.x(-4.87), .11), (q.x(-4.60), .11)], .055, 5), S.TOP, z, z + .026, .004) for z in (q.z(.80), q.z(.95))))
    S.tail_lamps(m, (q.x(-4.690), half - .22 * k, q.z(1.475)), w=.26, h=.105)
    # ---- the engine's cover
    hood = q([(-1.06, .57), (-.93, 1.06), (-.66, 1.56), (-.545, 1.76), (-.60, 1.885), (-.78, 1.930), (-1.60, 1.965), (-2.30, 1.930), (-2.58, 1.83), (-2.66, 1.70), (-2.54, 1.42), (-2.40, 1.02), (-2.25, .57)])
    sec = [(yr - .002, q.z(.5)), (yr - .002, q.z(2.01)), (-w + .42 * k, q.z(2.00)), (-w + .15 * k, q.z(1.90)), (-w + .035, q.z(1.66)), (-w + .025, q.z(1.10)), (-w + .035, q.z(.72)), (-w + .14, q.z(.5))]
    S.pod(m, v, hood, [.10, .3, .2, .10, .10, .3, 1.2, .5, .12, .10, .3, .4, .10], sec, [.004, .004, .3, .25, .25, .3, .14, .08], split=q([(-.3, 1.235), (-3.0, 1.235)]), handle=(q.x(-1.55), -w + .030, q.z(1.36)), rnd=.045)
    if m.near:
        for x, wd in ((-1.10, .30), (-2.16, .34)):
            m.add(vents((q.x(x), -w + .029, q.z(1.52)), (0, -1, .03), (1, 0, 0), wd * k, .26 * k, 7))
        m.add(vents((q.x(-1.62), -w + .026, q.z(.93)), (0, -1, 0), (1, 0, 0), .62 * k, .24 * k, 7))
    # ---- decks over the rear wheels: the filter and the silencer on the right, the oil tank under its cover on the left
    z = q.z(1.655)
    m.add(rbox("DECK", "body", (abs(q.x(-3.98) - q.x(-2.56)), abs(-w + .20 * k - yr) + .02, .026), ((q.x(-3.98) + q.x(-2.56)) / 2, (-w + .20 * k + yr + .02) / 2, z), .008 if m.near else 0, 2 if m.close else 1 if m.near else 0))
    r, y = .150 * k, (yr - w + .20 * k) / 2 - .03
    x0, x1 = q.x(-2.72), q.x(-3.20)
    m.add(revolve("AIR FILTER", "black", [(0, 0), (r * .80, 0), (r * .94, .012), (r, .035), (r, .075), (r * .95, .085), (r * .95, x0 - x1 - .06), (r * .86, x0 - x1 - .02), (r * .45, x0 - x1), (0, x0 - x1)], 48 if m.close else 20 if m.near else 7, "x").moved(t=(x1, y, z + r + .035)))
    if m.near:
        for x in (.25, .75):
            xx = x1 + (x0 - x1) * x
            m.add(turned("FILTER STRAP", "zinc", [(r * .955 + .004, -.014), (r * .955 + .004, .014), (r * .93, .014), (r * .93, -.014)], 40).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), (xx, y, z + r + .035)), rbox("FILTER FOOT", "blackpaint", (.05, r * 1.3, .09), (xx, y, z + .035), .006, 1))
    oil = q([(-2.60, 1.665), (-2.70, 1.96), (-2.80, 2.010), (-3.30, 2.030), (-3.72, 1.94), (-3.95, 1.665)])
    S._box(m, "OIL TANK", "body", [(smooth(oil, [.03, .10, .10, .5, .3, .04], .05), SIDE, yl + .02, w - .24 * k, .045)], .040)
    # ---- left: the box with the steps, the flank that goes up behind the cab
    steps(m, q, yl + .004, w - .045, (-1.090, -.925, -1.190, -1.700, -2.395, -2.215), (.515, 1.172), (.590, .790, .985), .24, "body")
    flank = q([(-1.560, 1.180), (-1.600, 1.262), (-2.390, 1.985), (-2.625, 1.985), (-2.625, 1.66), (-2.455, 1.180)])
    S._box(m, "FLANK", "body", [(smooth(flank, [.03, .05, .05, .02, .5, .03], .03), SIDE, yl + .004, w - .045, .025)], .025)
    if m.near:
        m.add(turned("TANK CAP", "black", [(0, .040), (.050, .040), (.058, .032), (.060, .006), (.060, -.02), (0, -.02)], 32).moved(np.array([[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]]), (q.x(-2.06), w - .046, q.z(.98))))
        m.add(tube("GRIP", "blackpaint", S.bent([(q.x(-1.80), w - .048, q.z(1.10)), (q.x(-1.80), w + .008, q.z(1.10)), (q.x(-1.98), w + .008, q.z(1.10)), (q.x(-1.98), w - .048, q.z(1.10))], .04), .012, 12 if m.close else 7))
    ww = v.tyre_w
    for x, a, b in ((0, 52, 158), (-v.wheelbase, 24 + 8, 128)):
        zz = 2 * R + .055
        ins = [(x - .10, yl - .014, 2 * R - .06), (x - .10, yl + .05, 2 * R - .06), (x - .10, yl + .05, zz)] if x > -.1 else [(q.x(-3.08), yl + .02, zz + .01), (q.x(-3.08), yl + .10, zz + .01)]
        rgt = [(x - .10, yr + .014, 2 * R - .06), (x - .10, yr - .05, 2 * R - .06), (x - .10, yr - .05, zz)] if x > -.1 else [(q.x(-3.50), yr - .02, zz + .01), (q.x(-3.50), yr - .10, zz + .01)]
        S.fender(m, x, R, a, b, w - ww - .02, w - .004, .080, stays=((104 if x > -.1 else 74, ins),))
        S.fender(m, x, R, a if x > -.1 else 78, b, -w + ww + .02, -w + .004, .080, stays=((104, rgt),))
    S.axles(m, v, 1.10)
    S.fronts(m, v, (q.x(-.18), w - .20 * k, q.z(1.90)), (q.x(.02), yl - .014, q.z(1.42)), (q.x(.02), yr + .014, q.z(1.42)), size=(.175, .150, .080))
    name = f"FR {int(round(v.lifts))}.{int(round(S.own(v, 'lift', 10)))}"
    S.names(m, name, (q.x(-4.08), yl + .035 * k, q.z(2.13)), .150 * k ** .5, sides=(1,))
    S.names(m, name, (q.x(-1.62), -w + .03, q.z(1.60)), .165 * k ** .5, sides=(-1,))


def cabin(v) -> Cabin:
    q = fit(v)
    return Cabin(
        line=q([(-.545, 1.700), (-.541, 1.977), (-.770, 2.455), (-.916, 2.747), (-1.186, 2.863), (-1.977, 2.892), (-2.247, 2.809), (-2.350, 2.540), (-2.400, 2.300), (-2.393, 2.018), (-1.519, 1.228), (-1.352, 1.186), (-.874, 1.190), (-.700, 1.430)]),
        r=(.25, .20, .8, .16, .16, 1.0, .14, .7, .5, .16, .10, .10, .14, .3), y0=ys(v)[0] + .020, y1=v.width / 2 - .018, z0=q.z(1.90), lean=.035, rim=.058,
        door=(q([(-.605, 1.740), (-.610, 1.965), (-.930, 2.640), (-1.090, 2.785), (-1.690, 2.820), (-1.690, 1.250), (-1.360, 1.250), (-.900, 1.262), (-.740, 1.470)]), [.18, .15, .16, .12, .05, .05, .06, .08, .25]),
        glass=((q([(-.720, 2.050), (-.965, 2.590), (-1.110, 2.722), (-1.628, 2.748), (-1.628, 2.095), (-1.180, 2.060)]), [.05, .12, .10, .05, .05, .4]),
               (q([(-.700, 1.800), (-1.100, 1.835), (-1.628, 1.870), (-1.628, 1.320), (-.930, 1.330), (-.780, 1.520), (-.690, 1.680)]), [.05, .8, .05, .05, .07, .2, .10])),
        quarter=((q([(-1.758, 2.755), (-2.010, 2.755), (-2.155, 2.655), (-2.270, 2.270), (-2.185, 2.110), (-1.758, 2.075)]), [.04, .10, .10, .12, .08, .04]), (q([(-1.758, 1.905), (-2.130, 1.920), (-1.758, 1.590)]), [.04, .04, .05])),
        wind=(q(((-.560, 1.985),))[0], q(((-.900, 2.700),))[0]), rear=(q(((-2.400, 2.16),))[0], q(((-2.275, 2.72),))[0]),
        right=(q([(-.700, 2.050), (-.965, 2.600), (-1.110, 2.725), (-2.010, 2.735), (-2.140, 2.650), (-2.260, 2.270), (-2.200, 2.050)]), [.06, .12, .10, .10, .10, .2, .06]),
        roof=(q.x(-1.18), q.x(-1.86)), hinge=q.x(-1.724), handle=(q.x(-.800), q.z(1.955)), bars=0, even=.038, band=q([(-.606, 1.900), (-.608, 1.955), (-.640, 2.020), (-1.686, 2.075), (-1.686, 1.912), (-1.100, 1.872), (-.606, 1.835)]))


@drawn("cab", limits=S.MOST["cab"])
def cab(m, v):
    """The drop-shaped cab: large panes, a band in the machine's colour across the door, a hood of steel over its roof that comes up behind it."""
    q, c = fit(v), cabin(v)
    S.cab(m, v, c)
    guard = q([(-1.640, 2.920), (-1.665, 3.005), (-2.351, 2.996), (-2.518, 2.892), (-2.640, 2.400), (-2.692, 2.143), (-2.622, 1.998), (-2.425, 1.998), (-2.468, 2.143), (-2.425, 2.420), (-2.335, 2.809), (-2.200, 2.895), (-1.977, 2.925)])
    S._box(m, "ROOF GUARD", "body", [(smooth(guard, [.02, .06, .20, .20, .8, .12, .03, .02, .15, .8, .14, .14, .3], .045), SIDE, c.y0 + .004, c.wall(q.z(2.6)) - .002, .030)], .026)
    if m.near:
        for x in (-1.72, -2.10):
            for y in (c.y0 + .14, c.wall(q.z(2.9)) - .14):
                m.add(tube("GUARD MOUNT", "rubber", [(q.x(x), y, q.z(2.860)), (q.x(x), y, q.z(2.935))], .024, 14))
    S.driver(m, c, (q.x(-.92), q.x(-1.72), q.z(1.255)), (q.x(-1.72), q.z(1.62)), (q.x(-1.18), q.z(2.13)),
             (q([(-.62, 1.72), (-.66, 1.94), (-.80, 2.02), (-.96, 1.99), (-.94, 1.86), (-.96, 1.62), (-.80, 1.56)]), [.05, .06, .08, .04, .06, .08, .05]), 1.06)
    if m.near:
        x, z, y = q.x(-.42), q.z(2.36), c.wall(q.z(2.36))
        S.mirror(m, (x, y + .10, z), (-1, -.25, 0), .20, .40, [(q.x(-.72), y - .012, z - .06), (x + .03, y + .04, z - .06), (x + .006, y + .10, z)])


def mounts(v):
    c, q = cabin(v), fit(v)
    top = q.z(2.880)
    M = S.mounts_of(c.line, c.y0, c.y1, c.lean, c.z0, top)
    g = M["roof_rear"]
    M["roof_rear"] = type(g)((q.x(-2.20), g.at[1], q.z(2.985)), (0, 0, 1), g.half) if hasattr(g, "half") else g
    return M


MODULES = (Body("tele_heavy", "Tail that curls up round the boom's pin", heavy, asks=(*BODY, "lifts"), budget=S.MOST["body"]), Place("tele_heavy_cab", "Drop-shaped cab under a steel hood", cab, asks=(*BODY, "doors"), budget=S.MOST["cab"], mounts=mounts, gives=("roof", "door")))
