"""Today's farm telehandler, drawn after real ones (task 0891d): the boom beside the middle in a tall round tail, a long hood that slopes down to the front on its right, large
wheels, a cab with a pane behind the door and the rear of its roof in the machine's colour. Numbers: ``tasks/0891/REF-telehandlers.md``. Drawn with what ``tele_small`` holds."""
from __future__ import annotations

from . import tele_small as S
from ._kit import Body, Place, np
from ._lift import SIDE, TOP, badge, drawn, rbox, rounded, slab, soft, tube, turned, vents  # noqa: F401
from .tele_small import BODY, Cabin, Fit, smooth


def fit(v):
    return Fit(v, 2.75, .617, -3.762, 2.49)


def ys(v):
    """Where the frame's plates end beside the boom: left, right."""
    s = v.arm_wide / 2 + .036 + .024
    return v.arm[1] + s, v.arm[1] - s


TAIL = [(-2.39, 1.02), (-2.412, 1.600), (-2.70, 1.665), (-3.20, 1.728), (-3.56, 1.768), (-3.690, 1.660), (-3.735, 1.377), (-3.745, 1.201), (-3.710, .892), (-3.722, .826), (-3.650, .583), (-3.373, .561), (-2.90, .64), (-2.50, .80)]


def steps(m, q, y0, y1, xs, zs, treads, deep=.20, mat="plastic"):
    """The box under a cab with the way up in it: a tank before and behind, between them ``treads`` (heights) in a niche ``deep`` deep. ``xs`` = its front below and above, the
    niche's front and rear, its rear above and below; ``zs`` = its lower and upper side."""
    a0, a1, n0, n1, b1, b0 = xs
    z0, z1 = zs
    if m.light:
        m.add(slab("TANK", mat, np.array(q([(a0, z0), (a1, z1), (b1, z1), (b0, z0)])), SIDE, y0, y1, 0))
        return
    for o in ([(a0, z0), (a1, z1), (n0, z1), (n0, z0)], [(n1, z0), (n1, z1), (b1, z1), (b0, z0)]):
        S._box(m, "TANK", mat, [(smooth(q(o), [.05, .02, .02, .05], .045), SIDE, y0, y1, .016)], .018)
    m.add(slab("STEP WALL", mat, np.array(q([(n0 + .01, z0 + .03), (n0 + .01, z1 - .01), (n1 - .01, z1 - .01), (n1 - .01, z0 + .03)])), SIDE, y0, y1 - deep, .004))
    for k, z in enumerate(treads):
        x0, x1 = q.x(n0) - .012, q.x(n1) + .012
        y = y1 - (.012 if k == 0 else .045)
        m.add(rbox("STEP", "steel", (x0 - x1, y - y1 + deep + .01, .022), ((x0 + x1) / 2, (y + y1 - deep - .01) / 2, q.z(z)), .004, 1))
        if m.close:
            m.add([rbox("STEP TREAD", "steel", (x0 - x1 - .06, .010, .006), ((x0 + x1) / 2, y - .025 - .034 * i, q.z(z) + .013), .002, 1) for i in range(4)])


@drawn("body", limits=S.MOST["body"])
def farm(m, v):
    """The frame with its tail, the engine under its long hood, tank and steps under the cab, the weight, four guards."""
    q, W, (hx, hy, hz) = fit(v), v.width, v.arm
    w, (yl, yr), R = W / 2, ys(v), v.tyre_r
    S.frame(m, v, q([(.40, .44), (.47, .70), (.42, .92), (.15, 1.02), (-.55, 1.03), (-1.80, 1.12), (-2.45, 1.52), (-2.80, 1.56), (-2.80, .76), (-2.40, .60), (-1.90, .46), (-.80, .44), (-.45, .52), (.05, .46)]),
            [.07, .10, .12, .15, .4, .4, .15, .03, .03, .2, .15, .1, .2, .2], belly=(q.x(.36), q.x(-3.20), q.z(.46), q.z(.70)), t=.024, tubes=((q.x(.40), q.z(.66), .042),), gap=.036)
    S.tail_box(m, v, q(TAIL), [.05, .08, .6, .8, .10, .10, .3, .1, .08, .04, .10, .1, .2, .1], yl + .005, yr - .005, v.arm_wide / 2 + .032, min(q.z(.80), v.arm[2] + S.own(v, "bfz", -1) - 1.8 * S.own(v, "br", .07)), hx - .22, .13, rnd=.035)
    # ---- the engine
    hood = q([(-.70, .50), (-.68, .82), (-.55, 1.06), (-.485, 1.22), (-.53, 1.33), (-.74, 1.43), (-1.30, 1.515), (-2.20, 1.585), (-2.95, 1.610), (-3.28, 1.55), (-3.42, 1.40), (-3.42, 1.315), (-2.42, 1.315), (-2.14, 1.10), (-2.02, .78), (-1.98, .50)])
    sec = [(yr - .002, q.z(.42)), (yr - .002, q.z(1.66)), (-w + .56, q.z(1.64)), (-w + .26, q.z(1.56)), (-w + .075, q.z(1.38)), (-w + .030, q.z(1.10)), (-w + .030, q.z(.62)), (-w + .10, q.z(.42))]
    S.pod(m, v, hood, [.06, .14, .14, .08, .10, .3, 1.0, 1.6, .8, .20, .08, .03, .14, .25, .3, .06], sec, [.004, .004, .35, .28, .24, 1.0, .12, .06], split=q([(-.2, 1.075), (-1.90, 1.075), (-2.20, 1.36), (-3.8, 1.36)]),
          grille=(q.x(-1.36), -w + .030, q.z(.84), .66, .27, 9), handle=(q.x(-1.35), -w + .040, q.z(1.19)), rnd=.040, mats=("body", "blackpaint"))
    if m.near:
        for x in (-2.40, -2.72):
            m.add(vents((q.x(x), -w + .160, q.z(1.462)), (0, -1, 1.0), (1, 0, .02), .26, .085, 4))
        m.add(vents((q.x(-.500), -w + .42, q.z(1.24)), (1, 0, .05), (0, 1, 0), .44, .13, 6))
    # ---- the weight, its lamps, the hitch
    back = q([(-3.455, .60), (-3.455, 1.02), (-3.52, 1.075), (-3.758, 1.055), (-3.766, .72), (-3.70, .60)])
    S.weight_bar(m, v, back, [.04, .03, .05, .05, .10, .05], w - .30, .13, rnd=.030)
    S.tail_lamps(m, (q.x(-3.768), w - .50, q.z(.955)), w=.25, h=.095)
    # ---- left: the tank with two steps in it, under the cab
    steps(m, q, yl + .004, w - .050, (-.93, -.900, -1.17, -1.62, -1.99, -1.905), (.435, .922), (.510, .735))
    if m.near:
        F = np.stack([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]], 0).T
        m.add(turned("TANK CAP", "black", [(0, .034), (.040, .034), (.047, .028), (.049, .004), (.049, -.02), (0, -.02)], 28).moved(F @ np.diag([1, 1, 1.0]), (q.x(-1.78), w - .052, q.z(.79))))
    for x, a, b in ((0, 50, 160), (-v.wheelbase, 62, 166)):
        ww = v.tyre_w
        S.fender(m, x, R, a, b, w - ww - .02, w - .004, .075, stays=((104, [(x - .10, yl - .014, q.z(.95)), (x - .10, yl + .03, 2 * R + .045)]),) if x > -.1 else ((70, [(q.x(-2.46), yl - .02, 2 * R + .03), (q.x(-2.46), yl + .05, 2 * R + .04)]),))
        S.fender(m, x, R, a if x > -.1 else 108, b, -w + ww + .02, -w + .004, .075, stays=((104, [(x - .10, yr + .014, q.z(.95)), (x - .10, yr - .03, 2 * R + .045)]),) if x > -.1 else ((132, [(q.x(-3.20), yr + .02, 2 * R - .06), (q.x(-3.24), yr - .06, 2 * R - .06)]),))
    S.axles(m, v)
    S.fronts(m, v, (q.x(-.10), w - .17, q.z(1.60)), (q.x(.05), yl - .012, q.z(.92)), (q.x(.05), yr + .012, q.z(.92)), size=(.165, .135, .070))
    if m.near:
        badge(m, (q.x(-3.738), hy, q.z(1.43)), (-1, 0, .1), .07)
        m.add(tube("TOW PIN", "zinc", [(q.x(-3.83), 0, q.z(.62)), (q.x(-3.83), 0, q.z(.88))], .020, 14), *(slab("TOW EYE", "blackpaint", rounded([(q.x(-3.72), -.08), (q.x(-3.90), -.08), (q.x(-3.90), .08), (q.x(-3.72), .08)], .04, 4), TOP, z, z + .020, .003) for z in (q.z(.66), q.z(.80))))
        name = f"FR {int(round(v.lifts * 10))}.{int(round(S.own(v, 'lift', 7) * 10))}"
        S.names(m, name, (q.x(-2.92), yl, q.z(1.50)), .120, sides=(1,))
        S.names(m, name, (q.x(-1.75), -w + .06, q.z(1.275)), .115, sides=(-1,))


def cabin(v) -> Cabin:
    q = fit(v)
    return Cabin(
        line=q([(-.800, .870), (-.500, 1.225), (-.515, 1.345), (-.700, 1.500), (-.745, 1.600), (-1.045, 2.385), (-1.160, 2.470), (-1.806, 2.500), (-2.275, 2.480), (-2.350, 2.400), (-2.380, 2.260), (-2.455, 1.642), (-2.358, 1.413), (-2.026, .925), (-.950, .925)]),
        r=(.06, .08, .08, .10, .10, .12, .12, 1.4, .08, .08, .5, .14, .3, .06, .06), y0=ys(v)[0] + .018, y1=v.width / 2 - .022, z0=q.z(1.55), lean=.032, rim=.055,
        door=(q([(-.790, 1.580), (-1.120, 2.400), (-1.150, 2.420), (-1.790, 2.432), (-1.790, .985), (-1.010, .985), (-.830, 1.430)]), [.10, .05, .05, .06, .06, .08, .2]),
        glass=((q([(-.880, 1.625), (-1.150, 2.310), (-1.190, 2.350), (-1.730, 2.372), (-1.730, 1.590), (-1.300, 1.580)]), [.06, .06, .05, .06, .06, .5]),
               (q([(-1.000, 1.460), (-1.300, 1.485), (-1.726, 1.492), (-1.726, 1.050), (-1.090, 1.050), (-.960, 1.160), (-.950, 1.380)]), [.05, .5, .05, .06, .06, .08, .06])),
        quarter=((q([(-1.862, 2.395), (-2.150, 2.345), (-2.260, 2.150), (-2.395, 1.687), (-2.330, 1.510), (-2.050, 1.260), (-1.862, 1.260)]), [.05, .10, .3, .10, .12, .08, .05]),),
        wind=(q(((-.690, 1.500),))[0], q(((-1.040, 2.372),))[0]), rear=(q(((-2.440, 1.72),))[0], q(((-2.372, 2.32),))[0]),
        right=(q([(-.900, 1.690), (-1.150, 2.310), (-1.200, 2.350), (-2.200, 2.340), (-2.270, 2.150), (-2.345, 1.690)]), [.06, .07, .07, .1, .2, .06]),
        roof=(q.x(-1.20), q.x(-1.74)), hinge=q.x(-1.826), handle=(q.x(-.985), q.z(1.545)), bars=0, even=.038)


@drawn("cab", limits=S.MOST["cab"])
def cab(m, v):
    """The cab over the steps: its nose reaches over the front wheel, a large door, a pane behind it, the rear of the roof drawn down over the rear window."""
    q, c = fit(v), cabin(v)
    S.cab(m, v, c)
    S.roof_cap(m, c, q([(-1.800, 2.478), (-1.800, 2.516), (-2.200, 2.516), (-2.372, 2.496), (-2.420, 2.420), (-2.408, 2.345), (-2.375, 2.345), (-2.340, 2.430), (-2.260, 2.478)]), [.004, .02, .4, .06, .06, .012, .012, .06, .06])
    S.driver(m, c, (q.x(-.98), q.x(-2.06), q.z(.985)), (q.x(-1.86), q.z(1.30)), (q.x(-1.30), q.z(1.80)),
             (q([(-.62, 1.36), (-.74, 1.56), (-.92, 1.66), (-1.06, 1.63), (-1.03, 1.52), (-1.00, 1.30), (-.92, 1.20)]), [.05, .06, .08, .04, .06, .08, .05]), 1.0)
    if m.near:
        x, z, y = q.x(-.62), q.z(1.94), c.wall(q.z(1.94))
        S.mirror(m, (x, y + .16, z), (-1, -.25, 0), .18, .36, [(q.x(-.93), y - .012, z - .02), (x + .02, y + .08, z - .02), (x + .006, y + .16, z)])
        yy = c.wall(q.z(1.9))
        m.add(tube("GRIP", "blackpaint", S.bent([(q.x(-2.352), yy - .03, q.z(2.18)), (q.x(-2.44), yy - .03, q.z(2.16)), (q.x(-2.50), yy - .03, q.z(1.84)), (q.x(-2.425), yy - .03, q.z(1.80))], .05), .014, 12 if m.close else 7))


def mounts(v):
    c = cabin(v)
    return S.mounts_of(c.line, c.y0, c.y1, c.lean, c.z0, v.top)


MODULES = (Body("tele_farm", "Long hood beside the boom", farm, asks=(*BODY, "lifts"), budget=S.MOST["body"]), Place("tele_farm_cab", "Farm cab", cab, asks=(*BODY, "doors"), budget=S.MOST["cab"], mounts=mounts, gives=("roof", "door")))
