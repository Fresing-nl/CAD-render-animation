"""The forklift a lorry carries with it, hung on its back (task 0891c): three big wheels, an open frame – two legs with a wheel outside each, the mast between
them –, the engine across the back, the driver low on the left. Its mast slides out over the whole opening; the wheel behind turns right round.

**Ahead = the way its forks look** (+x). ``Plan.face`` = the forks' front face, slid in; the legs' inner sides are the opening."""
from __future__ import annotations

import numpy as np

from ..machine_arm import Move, Put
from ..machine_frame import Arm, Body, Mount, Place, Run, Shape
from . import _lift as L
from ._kit import Number
from ._lift import FRONT, SIDE, TOP, K, bolt, drawn, few, rbox, rect, rounded, slab, soft, tube, turned
from .four_way import fork
from .lift_mast import Way, height
from .side_loader import _mirror, across, air_wheel, floor_mat, long_rails, steering, treads

ASKS = ("wheelbase", "width", "rear", "nose", "floor", "deck", "top", "under", "tyre_r", "tyre_w", "rear_r", "rear_w", "face", "lifts", "n")
LEG = .100                                                            # a leg's thickness


def lines(v) -> dict:
    y, s = v.width / 2, max(.75, (v.lifts / 3.5) ** .45)
    yw = y - v.tyre_w / 2
    yo = yw - v.tyre_w / 2 - .045                                     # a leg's outer side
    gh = yo - LEG
    wide = .74 + .03 * v.lifts
    back = v.face - .048 - .225 * s
    xb = back - .27                                                   # the wall behind the mast
    ra = float(np.hypot(v.rear_r, v.rear_w / 2 + .075)) + .02
    return {"y": y, "s": s, "yw": yw, "yo": yo, "gh": gh, "wide": wide, "back": back, "xb": xb, "ra": ra, "ye": yo + .10, "x0": -v.wheelbase - ra + .05, "zd": 2 * v.rear_r + .075, "zl": v.tyre_r + .115,
            "reach": dict(v.n)["reach"], "yd": .47, "zf": v.under + .30, "ht": 2 * v.rear_r + .075 + .60}


@drawn("wheel")
def wheel(m, v):
    air_wheel(m, v, "grip", dish=.10, nuts=9, planet=True, hub=.52, rim=.53)


@drawn("arm")
def rear_fork(m, v):
    """What the wheel behind hangs in; it turns with it."""
    fork(m, v.r, v.wide, True)
    m.add(tube("LEG AXLE", "castiron", [(0, -v.wide / 2 - .03, 0), (0, .4 * v.wide - .078, 0)], .045, 16))


@drawn("body")
def chassis(m, v):
    q = lines(v)
    y, gh, yo, xb, x0, zd, zl, u, ye, yd, ra, R, wb, X1 = q["y"], q["gh"], q["yo"], q["xb"], q["x0"], q["zd"], q["zl"], v.under, q["ye"], q["yd"], q["ra"], v.tyre_r, v.wheelbase, v.nose
    zf, ht = q["zf"], q["ht"]
    # ---- the two legs with the wheels' motors on them
    for s in L.BOTH:
        o = rounded([(xb - .30, u + .03), (-.34, u + .03), (-.16, R - .13), (.10, R - .13), (X1, R - .06), (X1, zl), (xb - .30, zl)], [.004, .10, .10, .05, .05, .03, .004], 7)
        m.add(slab("LEG", "greypaint", o, SIDE, *sorted((s * gh, s * yo)), .012))
        m.add(turned("LEG HUB", "castiron", [(0, -.005), (.135, -.005), (.150, .005), (.150, .030), (.110, .040), (.110, .115), (0, .115)], 40 if m.close else 14).moved(np.diag([1.0, s, 1]) if s > 0 else np.diag([-1.0, -1, 1]), (0, s * yo, R * .985)))
        m.add(tube("LEG AXLE", "castiron", [(0, s * yo, R * .985), (0, s * (q["yw"] + .4 * v.tyre_w - .078), R * .985)], .045, 16))
        if m.near:
            m.add(turned("LEG MOTOR COVER", "greypaint", [(0, .012), (.105, .012), (.118, .006), (.118, 0), (0, 0)], 36).moved(np.diag([-1.0, -1, 1]) if s > 0 else np.diag([1.0, 1, 1]), (0, s * gh, R * .985)))
            for a in range(0, 360, 60):
                m.add(few(bolt((.088 * np.cos(np.radians(a)), s * (gh - .012), R * .985 + .088 * np.sin(np.radians(a))), (0, -s, 0), .011)))
            # what it hangs on the lorry by: an ear with a hole and a rest on each leg
            ear = rounded([(-.30, zl - .02), (-.14, zl - .02), (-.16, zl + .13), (-.22, zl + .17), (-.28, zl + .13)], [.004, .004, .05, .05, .05], 6)
            for b in (yo - .030, gh + .030):
                m.add(slab("HANGING EAR", "greypaint", ear, SIDE, s * b - .008, s * b + .008, .003, holes=[L.circle(-.22, zl + .10, .022, 20)]))
            m.add(tube("HANGING PIN", "zinc", [(-.22, s * (gh + .010), zl + .10), (-.22, s * (yo - .010), zl + .10)], .020, 18), rbox("LEG REST", "rubber", (.16, LEG - .02, .030), (.03 + .02, s * (gh + yo) / 2, zl + .013), .010, 2),
                  rbox("REFLECTOR", "lens_amber", (.09, .004, .030), (xb + .13, s * (yo + .0012), zl - .05), .002, 1))
            # the hose to the motor along the leg's outer side
            m.add(*[tube("MOTOR HOSE", "hose", L.bent([(xb - .06, s * (yo + .014), zl - .07 - k), (-.28, s * (yo + .014), zl - .07 - k), (-.17, s * (yo + .030), R + .04 - k), (-.09, s * (yo + .060), R + .03 - k)], .08, 6), .0095, 8) for k in (0, .030)],
                  *[rbox("HOSE CLAMP", "blackpaint", (.024, .030, .070), (x, s * (yo + .012), zl - .085), .004, 1) for x in (xb + .02, -.32)])
    long_rails(m, gh, xb + .02, X1 - .02, v.under + .22)
    # ---- the frame across: a beam behind the mast, the plate over the rear wheel, its walls
    m.add(slab("FRAME BEAM", "greypaint", rounded([(xb - .19, u + .02), (xb - .004, u + .02), (xb - .004, zd + .05), (xb - .19, zd + .05)], .015, 4), SIDE, -ye, ye - .006, .006))
    plan = [(x0, -ye + .02), (xb - .02, -ye + .02), (xb - .02, yd), (x0, yd)]
    m.add(slab("FRAME DECK", "greypaint", rounded(plan, [.16, .01, .01, .06], 10 if m.close else 4), TOP, zd, zd + .06, .008))
    if m.near:
        m.add(turned("WHEEL RING", "castiron", [(0, .0), (v.rear_r * .52, 0), (v.rear_r * .52, .014), (0, .014)], 40).moved(L.UP, (-wb, 0, zd - .0135)))
    # the tank at the right, the driver's floor at the left, each a box beside the wheel
    a, b = x0 + .16, xb - .185
    tank = rounded([(a, -ye + .025), (b, -ye + .025), (b, -ra - .02), (a, -ra - .02)], [.08, .01, .01, .05], 8 if m.close else 4)
    tank_ok = ye - .025 - ra - .02 > .12
    if tank_ok:
        m.add(slab("TANK", "blackpaint", tank, TOP, u + .06, zd + .002, .014))
    floor = [(x0 + .05, yd - .03), (xb - .10, yd - .03), (xb - .10, ye), (x0 + .05, ye)]
    m.add(slab("STEP FRAME", "greypaint", rounded(floor, [.02, .01, .02, .09], 8 if m.close else 4), TOP, zf - .10, zf, .008))
    m.add(rbox("STEP FRAME", "greypaint", (.05, ye - yd, zd - zf + .16), (xb - .165, (ye + yd) / 2 - .008, (zd + zf) / 2 - .02), .006, 1), slab("STEP WALL", "body", rounded([(x0 + .06, zf - .08), (xb - .12, zf - .08), (xb - .12, zd + .05), (x0 + .06, zd + .05)], .01, 3), SIDE, yd - .028, yd - .012, .003))
    # ---- the hood over the engine: across the back and along the right
    xf, xr, yl, yr = xb - .030, x0 + .012, yd - .012, -ye + .034
    if m.near:
        side = soft([(xr, zd + .03), (xf, zd + .03), (xf, ht), (xr + .30, ht - .012), (xr + .07, ht - .10), (xr, ht - .33)], [.01, .01, .05, .34, .16, .20])
        cut = soft([(yr, zd + .03), (yl, zd + .03), (yl, ht + .02), (yr + .24, ht + .02), (yr, ht - .16)], [.01, .01, .04, .20, .16])
        plan = soft([(xr, yr), (xf, yr), (xf, yl), (xr, yl)], [.14, .04, .02, .06])
        gr = (rounded([(yr + .17, zd + .135), (yl - .10, zd + .135), (yl - .10, ht - .27), (yr + .17, ht - .27)], .04, 6), FRONT, xr - .1, xr + .066, .010)
        m.add(L.shell("HOOD", "body", [(plan, TOP, 0, 9), (side, SIDE, -9, 9), (cut, FRONT, -9, 9)], .030, holes=[gr], h=.0075 if m.close else .011, tol=.8))
        m.add(L.vents((xr + .050, (yl + yr) / 2 + .035, zd + .135 + (ht - .405 - zd) / 2), (-1, 0, 0), (0, -1, 0), yl - yr - .30, ht - .425 - zd, 6))
        c0, c1 = xr + .24, xf - .09
        m.add(L.cover("ENGINE DOOR", "body", rounded([(c0, zd + .09), (c1, zd + .09), (c1, ht - .315), (c0, ht - .315)], .04, 7), -yr - .001, -1, .006), L.vents(((c0 + c1) / 2, yr - .004, zd + .183), (0, -1, 0), (1, 0, 0), (c1 - c0) * .70, .095, 4))
        L.signs(m, [("FR C%d" % round(v.lifts * 10), .065, ((c0 + c1) / 2, yr - .001, ht - .252), (0, -1, 0))])
        L.badge(m, (xr + .010, (yl + yr) / 2, zd + .098), (-1, 0, 0), .040)
        cx = xf - .20
        m.add(turned("FUEL CAP", "plastic", [(0, .040), (.030, .040), (.038, .034), (.040, .012), (.044, 0), (0, 0)], 30, 26).moved(L.UP, (cx, yr + .30, ht - .004)))
        ex, ey = xf - .13, -.10                                       # the exhaust, short, turned away
        m.add(turned("EXHAUST FOOT", "blackpaint", [(0, .020), (.052, .020), (.068, .008), (.070, 0), (0, 0)], 30).moved(L.UP, (ex, ey, ht - .005)), tube("EXHAUST", "castiron", L.bent([(ex, ey, ht - .02), (ex, ey, ht + .26), (ex - .10, ey - .02, ht + .33)], .06, 8), .030, 26 if m.close else 12),
              tube("EXHAUST GUARD", "blackpaint", [(ex, ey, ht + .05), (ex, ey, ht + .21)], .046, 28 if m.close else 12))
        # the hydraulic block on the beam, the hoses that go from it into the legs
        m.add(rbox("VALVE BLOCK", "alu", (.09, .34, .10), (xb - .075, -yo + .26, zd + .10), .006, 2))
        if tank_ok:
            m.add(turned("TANK CAP", "plastic", [(0, .034), (.034, .034), (.042, .028), (.044, 0), (0, 0)], 30, 26).moved(np.diag([-1.0, -1, 1]), ((a + b) / 2 + .10, -ye + .027, zd - .12)), turned("TANK GLASS", "zinc", [(0, .008), (.020, .008), (.024, .004), (.024, 0), (0, 0)], 26).moved(np.diag([-1.0, -1, 1]), ((a + b) / 2 - .12, -ye + .027, zd - .16)),
                  few(turned("TANK GLASS", "lens_amber", [(0, .009), (.013, .009), (.013, .007), (0, .007)], 20).moved(np.diag([-1.0, -1, 1]), ((a + b) / 2 - .12, -ye + .027, zd - .16))))
        # the step up on the left
        xs0, xs1 = x0 + .42, xb - .22
        m.add(slab("STEP", "blackpaint", rounded([(xs0, ye - .13), (xs1, ye - .13), (xs1, ye + .015), (xs0, ye + .015)], .02, 4), TOP, u + .02, u + .035, .003), few([rbox("STEP TOOTH", "zinc", (.012, .11, .006), (x, ye - .055, u + .037), .001, 1) for x in np.linspace(xs0 + .03, xs1 - .03, 11)]),
              *[rbox("STEP ARM", "blackpaint", (.012, .06, zf - u - .10), (x, ye - .055, (zf + u) / 2 - .035), .003, 1) for x in (xs0 + .006, xs1 - .006)])
        L.signs(m, [("load", .10, (xf + .001, yr + .13, ht - .23), (1, 0, 0)), ("warn", .075, (xf + .001, yr + .24, ht - .23), (1, 0, 0)), ("round", .075, (xf + .001, yr + .34, ht - .23), (1, 0, 0)), ("hook", .060, (xb + .24, yo + .0012, zl - .055), (0, 1, 0)), ("hook", .060, (xb + .24, -yo - .0012, zl - .055), (0, -1, 0))])
    else:
        m.add(rbox("HOOD", "body", (xf - xr, yl - yr, ht - zd - .03), ((xf + xr) / 2, (yl + yr) / 2, (ht + zd) / 2), 0, 0), tube("EXHAUST", "castiron", [(xf - .13, -.10, ht), (xf - .13, -.10, ht + .30)], .035, 5))
    for s in L.BOTH:                                                  # lamps behind on brackets
        yy = -ye + .16 if s < 0 else ye - .10
        zz = zd - .02 if s < 0 else zf - .02
        L.tail(m, "tail", (x0 + (.158 if s < 0 and tank_ok else .048) - .004, yy, (zd - .16 if s < 0 else zf + .10)), (-1, 0, 0), .07, .18, s)
        if s > 0:
            m.add(rbox("LAMP PLATE", "greypaint", (.012, .10, .22), (x0 + .058, yy, zz + .11), .004, 1))
    m.logo = []
    m.box(xb, X1, LEG / 2, u + .03, zl, (gh + yo) / 2), m.box(xb, X1, LEG / 2, u + .03, zl, -(gh + yo) / 2), m.box(xr, xb, (yl - yr) / 2, zd, ht, (yl + yr) / 2), m.box(x0, xb, ye, u + .1, zd)


@drawn("cab")
def place(m, v):
    """The driver low at the left, a guard of bent tube over the seat, open to the side."""
    q = lines(v)
    xb, x0, zf, ye, yd, zd, ht = q["xb"], q["x0"], q["zf"], q["ye"], q["yd"], q["zd"], q["ht"]
    yc = (yd + ye) / 2 - .01
    xs = x0 + .43
    m.add(L.seat((xs, yc, zf + .17), 0, .92), rbox("SEAT BOX", "plastic", (.40, .40, .165), (xs, yc, zf + .083), .02, 3), steering((xs + .46, yc, zf + .69), 0, .24, .165))
    # ---- the guard: two hoops of tube, a frame between them with bars
    r, zt, n = .026, v.top - .026, 20 if m.close else 10
    xa, xr, yi, yo = xb - .13, x0 + .10, yd - .06, ye - .035
    for x, lean in ((xa, -.06), (xr, .04)):
        m.add(tube("GUARD HOOP", "blackpaint", L.bent([(x, yo, zf - .02), (x, yo, zf + .9), (x + lean, yo - .02, zt), (x + lean, yi, zt), (x, yi, ht - .1), (x, yi, zd + .05)], .10, 8 if m.close else 4), r, n))
    ax, rx = xa - .06, xr + .04
    for y in (yo - .10, yi + .08):
        m.add(tube("GUARD FRAME", "blackpaint", [(ax, y, zt), (rx, y, zt)], r * .85, n))
    if m.light:
        m.add(rbox("GUARD ROOF", "blackpaint", (ax - rx, yo - yi - .1, .02), ((ax + rx) / 2, (yo + yi) / 2, zt), 0, 0))
        m.box(rx, ax, (yo - yi) / 2, zt - .03, zt + .03, (yo + yi) / 2), m.box(xs - .25, xs + .25, .25, zf, zf + .95, yc)
        return
    m.add(*[rbox("GUARD BAR", "blackpaint", (.010, yo - yi - .19, .032), (x, (yo + yi) / 2 - .01, zt + .004), .003, 1) for x in np.linspace(rx + .07, ax - .07, 8)],
          slab("GUARD ROOF", "clear", rect(rx + .03, yi + .07, ax - .03, yo - .09, .03, 4), TOP, zt + .022, zt + .028, 0), *[rbox("GUARD CLIP", "blackpaint", (.03, .05, .012), (x, y, zt + .024), .003, 1) for x in (rx + .06, ax - .06) for y in (yo - .10, yi + .08)])
    m.box(rx, ax, (yo - yi) / 2, zt - .03, zt + .03, (yo + yi) / 2), m.box(xs - .25, xs + .25, .25, zf, zf + .95, yc)
    # ---- before the driver: a dash on the beam, levers on it, pedals, a screen
    xd = xb - .055
    m.add(slab("DASH", "plastic", rounded([(xd - .10, zf + .02), (xd + .015, zf + .02), (xd + .015, zf + .56), (xd - .05, zf + .60), (xd - .15, zf + .52), (xd - .12, zf + .40)], .025, 5), SIDE, yd + .010, ye - .075, .010))
    m.add([p for k in range(4) for p in L.stick((xd - .075 + .012 * (k % 2), yd + .075 + .042 * k, zf + .575), .10, (-.10, 0, 1), mat=("plastic", "plastic", "plastic", "gasred")[k])],
          floor_mat(x0 + .12, xd - .10, yd - .005, ye - .03, zf + .001), treads((xd - .19, yc, zf + .012)), L.screen((xd - .06, ye - .17, zf + .70), (-.93, -.1, .34), .15, .11, (xd - .06, ye - .17, zf + .56)))
    m.add(slab("FOOT WALL", "greypaint", rounded([(yd + .004, zf + .004), (ye - .012, zf + .004), (ye - .012, zd + .066), (yd + .004, zd + .066)], .012, 4), FRONT, xb - .1965, xb - .1885, .002))
    m.add(rbox("SIDE PAD", "vinyl", (.34, .035, .20), (xs, yd + .012, zd + .22), .014, 3))
    L.grab(m, [(xa + .0, yo + .026, zf + .30), (xa, yo + .075, zf + .33), (xa, yo + .075, zf + .80), (xa, yo + .026, zf + .83)])
    # ---- lamps, mirror
    for s, y in (("l", yo - .06), ("r", yi + .04)):
        L.work(m, f"work_front_{s}", (ax + .075, y, zt - .085), (1, 0, -.28), (.11, .085, .05), bow=False)
        m.add(rbox("WORK LAMP FOOT", "blackpaint", (.06, .035, .05), (ax + .030, y, zt - .045), .004, 1))
    L.work(m, "work_rear", (rx - .075, yo - .10, zt - .085), (-1, 0, -.35), (.11, .085, .05), bow=False)
    m.add(rbox("WORK LAMP FOOT", "blackpaint", (.06, .035, .05), (rx - .030, yo - .10, zt - .045), .004, 1))
    a = np.array([xa - .03, yo - .005, zt - .30])
    b = a + (.05, .16, .02)
    m.add(tube("MIRROR ARM", "blackpaint", L.bent([a, b, b - (0, 0, .20)], .04, 5), .009, 10), [p.moved(L.turn_z(8), b - (0, 0, .11)) for p in _mirror(.22, .15)])


# --------------------------------------------------------------------------------------------- mast and wheels
def way(v) -> Way:
    q = lines(v)
    return Way(2, "small", v.height or 3.05, q["s"], .140 * q["s"], .064 * q["s"], q["wide"], min(1.20, 2 * q["gh"] - .20), foot=v.under - .07, reach=True, nod=True, side=True)


def work(v):
    return {"height": round(float(v.height or 3.05), 3)}, []


def rig(v, base):
    q = lines(v)
    stand_ = across(v, way(v), 0.0, v.face, q["reach"], (-2.5, 3.0), q["xb"] + .01, v.under + .22, 2 * q["gh"], ahead=.10, left=False, stop=v.nose - .038)

    def whole(b):
        r = stand_(b)
        r.moves.append(Move("side", "Forks to the side", -.06, .06, "m", .01))
        r.puts.append(Put("carried_fork", {"r": v.rear_r, "wide": v.rear_w}, "wheel_rl", (-v.wheelbase, 0.0, round(v.rear_r * .985, 4)), "arm"))
        return r
    return whole(base)


def wheels(v) -> list:
    return [(0.0, v.width / 2 - v.tyre_w / 2, True, False, True, False), (-v.wheelbase, 0.0, False, True, True, False)]


MOVES = (Move("lift", "Forks at", 0.0, 7.0, "m", .01, .08), Move("reach", "Mast slid out", 0.0, 1.60, "m", .01), Move("tilt", "Forks tilted back", -7.0, 7.0, "°", .5), Move("side", "Forks to the side", -.06, .06, "m", .01))
MODULES = (
    Body("carried", "Carried on a lorry", chassis, gives=("engine",), asks=ASKS),
    Place("carried_seat", "Seat low at the left, a guard over it", place, asks=ASKS, mounts=lambda v: {"roof_rear": Mount((lines(v)["x0"] + .14, lines(v)["ye"] - .12, v.top), half=.12)}),
    Shape("carried_wheel", "Big wheel with a gear in its hub", wheel, asks=("tyre_r", "tyre_w", "driven")),
    Shape("carried_fork", "Fork of the wheel behind", rear_fork, asks=("r", "wide")),
    Run("carried_wheels", "Three big wheels", asks=("wheelbase", "width", "tyre_w"), wheels=wheels, steers=("rear",), angle={"rear": 180.0}, wheel="carried_wheel", beam=False),
    Arm("carried_mast", "Mast that slides out over the opening", None, asks=("lifts", "face", "deck", "width", "wheelbase", "tyre_r", "tyre_w", "rear_r", "rear_w", "under", "nose", "n"), work=work, rig=rig, moves=MOVES, high=lambda v: height(way(v)), wide=.6, gives=("lifts_forks",),
        stands={"half": {"lift": .5, "reach": 1.0}, "up": {"lift": 1.0, "reach": 1.0}, "out": {"reach": 1.0, "lift": .35}}, fields=(Number("height", "Lifts to", 2.6, 4.0, .05),)))
