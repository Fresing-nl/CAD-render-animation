"""The narrow aisle truck that bends in the middle (task 0891c): its mast stands on a front half of its own with two small wheels right behind it, which a
chain swings a quarter turn either way on a stout pin; the driver sits behind the pin, the battery under him, the weight and the driven wheels behind.

Ahead = +x, the forks' way with the wheel straight. The front half is drawn where it stands then; ``steer`` turns it about ``Plan.waist``."""
from __future__ import annotations

import numpy as np

from ..machine_arm import Line, Move, Node, Ram
from ..machine_frame import Arm, Body, Mount, Place, Run, Shape
from . import _lift as L
from ._kit import Field, Number, Option, Put, arc, bar, hose
from ._lift import FRONT, SIDE, TOP, bolt, drawn, few, rbox, rounded, slab, soft, tube, turned
from .lift_mast import Way, height, stand
from .side_loader import air_wheel, boot, floor_mat, steering, tow_pin, treads

ASKS = ("wheelbase", "width", "rear", "nose", "floor", "deck", "top", "under", "tyre_r", "tyre_w", "rear_r", "rear_w", "face", "lifts", "waist", "n")
PIN, WHEEL = .072, .105                                                # the pin's and the chain wheel's radius
Z = {"low": .165, "ear": .215, "chain": .335, "top": .660}             # heights of the lower ears, the chain, the upper ear


def lines(v) -> dict:
    s = max(.72, (v.lifts / 3.5) ** .45)
    x0 = v.face - .048 - .225 * s
    return {"s": s, "x0": x0, "w": v.waist, "y": v.width / 2, "xb": v.waist - .52, "wide": .76 + .02 * v.lifts, "yw": .285, "xs": v.waist - .96, "xc": -v.wheelbase - .02, "zd": v.deck, "fz": v.floor}


@drawn("wheel")
def wheel(m, v):
    small = v.tyre_r < .19
    air_wheel(m, v, "solid", mat="rim", rim=.60 if small else .66, dish=.55 if small else .20, nuts=5 if small else 6, hub=.52, planet=bool(v.driven))


# --------------------------------------------------------------------------------------------- the front half
@drawn("body")
def front(m, v):
    """The pin, the arms on it, the beam over the small wheels and what the mast is bolted to."""
    q = lines(v)
    w, x0, r, wide, yw, tw = q["w"], q["x0"], v.tyre_r, q["wide"], q["yw"], v.tyre_w
    xa, xf, zb = -r - .030, x0 - .085, 2 * r + .045                   # the beam: behind, before, its underside
    yo = wide / 2
    m.add(turned("SWING PIN", "castiron", [(0, .84), (PIN * .7, .84), (PIN, .825), (PIN, .125), (PIN * .7, .11), (0, .11)], 36).moved(L.UP, (w, 0, 0)))
    if m.light:
        m.add(rbox("SWING BEAM", "body", (xf - xa, 2 * yo, .40), ((xa + xf) / 2, 0, zb + .20), 0, 0))
        m.box(xa, xf, yo, zb, zb + .4)
        return
    # arms from the beam round the pin: the upper one, the lower one between the wheels
    for z, t, h in ((.735, .040, .135), (.262, .040, .115)):
        arm = np.concatenate([arc(w, 0, h, 90, 270, 24 if m.close else 10), [(xa + .06, -h - .03), (xa + .06, h + .03)]])
        m.add(slab("SWING ARM", "greypaint", arm, TOP, z, z + t, .006))
    m.add(turned("SWING HUB", "greypaint", [(0, .10), (PIN + .030, .10), (PIN + .036, .094), (PIN + .036, 0), (0, 0)], 36).moved(L.UP, (w, 0, .770)),
          turned("SWING CAP", "zinc", [(0, .028), (PIN * .74, .028), (PIN * .80, .022), (PIN * .80, 0), (0, 0)], 32).moved(L.UP, (w, 0, .8695)), *few([bolt((w + (PIN + .018) * np.cos(a), (PIN + .018) * np.sin(a), .870), (0, 0, 1), .009) for a in np.radians(range(0, 360, 60))]),
          turned("CHAIN WHEEL", "castiron", [(0, .030), (WHEEL + .012, .030), (WHEEL + .012, .024), (WHEEL - .004, .022), (WHEEL - .004, -.022), (WHEEL + .012, -.024), (WHEEL + .012, -.030), (0, -.030)], 40).moved(L.UP, (w, 0, Z["chain"])))
    # the beam over the wheels: a box with a cover, its back wall cut away round the pin
    side = rounded([(xa, zb), (xf, zb), (xf, .90), (xa + .07, .90), (xa, .80)], [.004, .004, .02, .03, .03], 5)
    for s in L.BOTH:
        m.add(slab("SWING BEAM", "body", side, SIDE, *sorted((s * (yo - .125), s * (yo - .137))), .004))
    ys = yo - .137
    m.add(rbox("SWING BEAM", "greypaint", (xf - xa, 2 * yo - .09, .045), ((xa + xf) / 2, 0, zb + .0225), .006, 2 if m.close else 1),
          slab("SWING WALL", "body", rounded([(-ys, zb + .045), (ys, zb + .045), (ys, .80), (-ys, .80)], .004, 1), FRONT, xa + .012, xa + .024, .003, holes=[rounded([(-.16, zb + .055), (.16, zb + .055), (.16, .69), (-.16, .69)], .04, 5)]),
          rbox("SWING TOP", "body", (xf - xa - .075, 2 * ys, .012), ((xa + xf) / 2 + .035, 0, .886), .003, 1), rbox("SWING LINK", "greypaint", (.05, .30, .11), (xa + .058, 0, .755), .006, 1))
    m.add(slab("SWING FRONT", "greypaint", rounded([(-ys, zb + .045), (ys, zb + .045), (ys, .88), (-ys, .88)], .004, 1), FRONT, xf - .016, xf - .004, .002, holes=[rounded([(-.12, zb + .12), (.12, zb + .12), (.12, .74), (-.12, .74)], .05, 6)]))
    # plates to the mast's rails, bolted, and the wheels' hangers with their axles
    for s in L.BOTH:
        pl = rounded([(xf - .12, zb + .002), (x0 + .075, zb - .03), (x0 + .075, .84), (x0 + .02, .88), (xf - .12, .70)], [.02, .03, .04, .03, .08], 6)
        m.add(slab("MAST PLATE", "greypaint", pl, SIDE, *sorted((s * (yo + .0015), s * (yo + .0175))), .003), *few([bolt((x0 + .036, s * (yo + .0175), z), (0, s, 0), .013) for z in np.linspace(zb + .06, .78, 5)]),
              rbox("MAST PLATE FOOT", "greypaint", (.10, .144, .014), (xf - .062, s * (yo - .066), .62), .002, 1))
        yi = yw - tw / 2 - .030
        h = rounded([(-.075, r - .05), (.075, r - .05), (.10, zb + .002), (-.10, zb + .002)], [.05, .05, .003, .003], 7)
        m.add(slab("WHEEL HANGER", "greypaint", h, SIDE, *sorted((s * (yi - .009), s * (yi + .009))), .003), tube("WHEEL AXLE", "castiron", [(0, s * (yi - .035), r), (0, s * (yw + tw * .02), r)], .028, 18),
              few(turned("AXLE NUT", "zinc", [(0, .016), (.026, .016), (.028, .012), (.028, 0), (0, 0)], 6).moved(np.diag([1.0, 1, 1]) if s < 0 else np.diag([-1.0, -1, 1]), (0, s * (yi - .035), r))),
              slab("WHEEL GUARD", "blackpaint", rounded([(-r - .022, zb - .012), (r + .012, zb - .012), (r + .012, zb), (-r - .010, zb), (-r - .010, r + .02), (-r - .022, r + .02)], [.02, .003, .003, .012, .003, .003], 4), SIDE, *sorted((s * (yw - tw / 2 - .005), s * (yw + tw / 2 + .005))), .002))
    m.add(rbox("VALVE BLOCK", "alu", (.085, .24, .075), ((xa + xf) / 2 + .02, .06, .9295), .006, 2 if m.close else 1), *few([turned("VALVE CAP", "blackpaint", [(0, .014), (.013, .014), (.015, .010), (.015, 0), (0, 0)], 16).moved(L.UP, ((xa + xf) / 2 + .02, y, .967)) for y in (-.03, .03, .09, .15)]))
    L.signs(m, [("warn", .055, (xa + .011, -.24, .74), (-1, 0, 0)), ("arrow", .055, (xa + .011, .24, .74), (-1, 0, 0)), ("load", .10, (xf - .05, -yo - .018, .55), (0, -1, 0))])
    m.box(xa, xf, yo, zb, .90), m.box(w - .1, xa, .12, .13, .84)


# --------------------------------------------------------------------------------------------- the truck behind it
MOST, BODY = (38000, 12300, 900), (60000, 11900, 850)               # a little less than others may have: the mast and its swing take more


@drawn("body", limits=BODY)
def chassis(m, v):
    q = lines(v)
    w, y, xb, xs, xc, zd, fz, u, X0, R, wb = q["w"], q["y"], q["xb"], q["xs"], q["xc"], q["zd"], q["fz"], v.under, v.rear, v.rear_r, v.wheelbase
    # ---- the nose: two ears on the pin, open between them so that one sees the chain, on a post that rises to the cowl
    for z, t in ((Z["low"], .045), (.680, .045)):
        ear = np.concatenate([arc(w, 0, .110, -90, 90, 26 if m.near else 8), [(xb + .06, .185), (xb + .06, -.185)]])
        m.add(slab("NOSE EAR", "greypaint", ear, TOP, z, z + t, .006))
    if m.near:
        web = rounded([(xb + .055, Z["low"] + .044), (w - .175, Z["low"] + .044), (w - .24, .40), (w - .20, .681), (xb + .055, .681)], [.003, .02, .12, .02, .003], 6)
        m.add(*[slab("NOSE WEB", "greypaint", web, SIDE, *sorted((s * .150, s * .164)), .003, holes=[rounded([(xb + .10, .275), (w - .285, .275), (w - .30, .405), (xb + .10, .405)], .035, 5)]) for s in L.BOTH],
              *[turned("NOSE RING", "castiron", [(PIN + .003, .010), (PIN + .024, .010), (PIN + .026, .006), (PIN + .026, 0), (PIN + .003, 0)], 32).moved(L.UP, (w, 0, z)) for z in (.7245, Z["low"] + .0445)],
              *few([turned("GREASE NIPPLE", "zinc", [(0, .016), (.004, .014), (.005, .008), (.007, .004), (.007, 0), (0, 0)], 10).moved(L.UP, (w - .15, 0, .7245))]))
        m.add(rbox("HOSE PLATE", "blackpaint", (.010, .17, .06), (xb + .0605, 0, .795), .003, 1))
    # ---- the frame under the driver
    m.two(slab("FRAME", "greypaint", rounded([(xs - .02, u), (xb + .06, u), (xb + .06, fz - .012), (xs - .02, fz - .012)], [.004, .05, .03, .004], 5), SIDE, .195, y - .012, .010))
    m.add(rbox("FRAME BOTTOM", "greypaint", (xb + .06 - xs + .02, .392, .016), ((xb + .04 + xs) / 2, 0, u + .008), 0, 0), rbox("FLOOR", "greypaint", (xb - xs + .05, 2 * y - .024, .012), ((xb + xs + .01) / 2, 0, fz - .006), .003, 1))
    if m.near:
        sx0, sx1 = xs + .06, xb - .14                                 # a step pressed into each side
        for s in L.BOTH:
            m.add(slab("STEP", "dark", rounded([(sx0, u + .10), (sx1, u + .10), (sx1, u + .25), (sx0, u + .25)], .025, 5), SIDE, *sorted((s * (y - .013), s * (y - .0113))), 0), slab("STEP FRAME", "blackpaint", rounded([(sx0 - .014, u + .086), (sx1 + .014, u + .086), (sx1 + .014, u + .264), (sx0 - .014, u + .264)], .035, 5 if m.close else 3), SIDE, *sorted((s * (y - .013), s * (y - .006))), .002, holes=[rounded([(sx0, u + .10), (sx1, u + .10), (sx1, u + .25), (sx0, u + .25)], .025, 5)]),
                  rbox("STEP TREAD", "blackpaint", (sx1 - sx0 - .02, .030, .010), ((sx0 + sx1) / 2, s * (y - .004), u + .108), .002, 1))
    # ---- the cowl before the driver, its corners taken off so the front half swings clear
    ct = zd + .27
    if m.near:
        plan = rounded([(xb - .185, -y + .012), (xb - .02, -y + .012), (xb + .055, -y + .15), (xb + .055, y - .15), (xb - .02, y - .012), (xb - .185, y - .012)], [.03, .09, .10, .10, .09, .03], 9 if m.close else 4)
        side = rounded([(xb - .19, fz - .01), (xb + .06, fz - .01), (xb + .06, ct - .14), (xb - .02, ct), (xb - .19, ct)], [.004, .004, .14, .06, .03], 8 if m.close else 4)
        m.add(L.shell("COWL", "body", [(plan, TOP, 0, 9), (side, SIDE, -9, 9)], .016, h=.0075 if m.close else .013))
        m.add(slab("COWL PANEL", "plastic", rounded([(-y + .055, fz + .03), (y - .055, fz + .03), (y - .055, ct - .055), (-y + .055, ct - .055)], .05, 6), FRONT, xb - .1905, xb - .182, .004))
        L.badge(m, (xb + .0555, y - .36, ct - .20), (1, 0, 0), .050) if m.close else None
    else:
        m.add(rbox("COWL", "body", (.23, 2 * y - .02, ct - fz), (xb - .06, 0, (ct + fz) / 2), 0, 0))
    # ---- the battery's box under the seat, a door on each side
    xr = -wb + .245
    m.add(slab("BATTERY BOX", "body", rounded([(xr - .02, -y + .012), (xs, -y + .012), (xs, y - .012), (xr - .02, y - .012)], [.004, .045, .045, .004], 7 if m.close else 3), TOP, u, zd - .052, .008))
    m.add(slab("BATTERY HOOD", "body", rounded([(xr - .02, -y + .006), (xs + .008, -y + .006), (xs + .008, y - .006), (xr - .02, y - .006)], [.004, .050, .050, .004], 7 if m.close else 3), TOP, zd - .046, zd, .016))
    if m.near:
        a, b = xr + .035, xs - .06
        for s in L.BOTH:
            m.add(L.cover("BATTERY DOOR", "body", rounded([(a, u + .06), (b, u + .06), (b, zd - .10), (a, zd - .10)], .035, 6), y - .012, s, .006))
            m.add(few([slab("LATCH", "plastic", rounded([((a + b) / 2 - .06, zd - .165), ((a + b) / 2 + .06, zd - .165), ((a + b) / 2 + .06, zd - .125), ((a + b) / 2 - .06, zd - .125)], .012, 4), SIDE, *sorted((s * (y - .0065), s * (y + .003))), .003)]))
        L.signs(m, [("warn", .06, ((a + .05), y - .0055, u + .12), (0, 1, 0)), ("round", .06, ((a + .05), -y + .0055, u + .12), (0, -1, 0))])
    # ---- the weight behind with the arches of the driven wheels
    zt = zd + .16
    if m.near:
        plan = soft([(X0, -y + .004), (xr, -y + .004), (xr, y - .004), (X0, y - .004)], [.24, .012, .012, .24])
        side = soft([(X0 + .04, .13), (xr, .13), (xr, zt - .03), (xr - .05, zt), (X0 + .16, zt), (X0, zt - .17), (X0, .27)], [.12, .01, .02, .03, .15, .16, .12])
        arch = np.concatenate([arc(-wb, R, R + .045, 180, 0, 26 if m.close else 14), [(-wb + R + .045, 0), (-wb - R - .045, 0)]])
        yi = y - v.rear_w - .055
        hl = [(arch, SIDE, yi, y + 1, .010), (arch, SIDE, -y - 1, -yi, .010)]
        fan = (rounded([(-.23, zd - .15), (.23, zd - .15), (.23, zd + .02), (-.23, zd + .02)], .03, 5), FRONT, X0 - 1, X0 + .035, .008)
        m.add(L.shell("WEIGHT", "body", [(plan, TOP, 0, 9), (side, SIDE, -9, 9)], .034, holes=[*hl, fan], h=.0075 if m.close else .016, tol=.8 if m.close else 1.3))
        m.add(L.vents((X0 + .020, 0, zd - .065), (-1, 0, 0), (0, -1, 0), .445, .155, 5))
        nm = "FR B%d" % round(v.lifts * 10)
        L.signs(m, [(nm, .070, (-wb + .02, s * (y - .0035), zt - .17), (0, s, 0)) for s in L.BOTH])
        L.badge(m, (X0 - .0005, 0, zd - .235), (-1, 0, 0), .050)
        tow_pin(m, (X0 + .004, 0, .36), -1)
        m.add(tube("DRIVE AXLE", "castiron", [(-wb, -yi - .10, R), (-wb, yi + .10, R)], .050, 20), *[turned("AXLE FLANGE", "castiron", [(0, .022), (.085, .022), (.095, .014), (.095, 0), (0, 0)], 30).moved(np.diag([-1.0, -1, 1]) if s > 0 else np.eye(3), (-wb, s * (yi - .002), R)) for s in L.BOTH])
        for s in L.BOTH:
            m.add(rbox("REFLECTOR", "lens_red", (.004, .055, .055), (X0 + .003, s * (y - .285), .32), .002, 1))
    else:
        m.add(rbox("WEIGHT", "body", (xr - X0, 2 * (y - v.rear_w - .05), 2 * R - .07), ((xr + X0) / 2, 0, R + .095), 0, 0), rbox("WEIGHT", "body", (xr - X0, 2 * y - .01, zt - 2 * R - .05), ((xr + X0) / 2, 0, (zt + 2 * R + .05) / 2), 0, 0))
    m.logo = []
    m.box(X0, xr, y, .13, zt), m.box(xr, xs, y, u, zd), m.box(xs, xb + .06, y, u, fz), m.box(xb - .19, xb + .06, y, fz, ct), m.box(xb + .06, w, .15, .16, .72)


@drawn("cab", limits=MOST)
def place(m, v):
    """Seat, wheel, levers and pedals; the guard over them on four posts."""
    q = lines(v)
    y, xb, xs, zd, fz, xc = q["y"], q["xb"], q["xs"], q["zd"], q["fz"], q["xc"]
    ct, X = zd + .27, v.seat[0]
    L.guard(m, [(xb - .055, ct - .02), (xb - .13, 1.75), (xb - .23, v.top - .025)], [(v.rear + .30, zd + .155), (v.rear + .28, 1.75), (v.rear + .40, v.top - .025)], y - .045, v.top, .055, .050, 9 if m.close else 8, inset=.05, along=True)
    if m.light:
        m.box(X - .25, X + .25, .25, zd, zd + .9), m.add(L.seat((X, 0, zd + .001), 0, 1.0), steering((X + .52, .05, zd + .50), 0, .30, .165, 20))
        return
    m.add(L.seat((X, 0, zd + .001), 0, 1.0), steering((X + .52, .05, zd + .50), 0, .32, .165, 20), boot((X + .52 + .23 * .364, .05, ct - .001)))
    # the levers on a console at the right, a screen, the pedals
    m.add(slab("CONSOLE", "plastic", rounded([(X - .16, zd - .002), (X + .22, zd - .002), (X + .26, zd + .27), (X + .22, zd + .31), (X - .12, zd + .29), (X - .18, zd + .22)], [.01, .02, .04, .03, .04, .05], 6), SIDE, -.435, -.315, .014),
          [p for k in range(4) for p in L.stick((X + .10 + .035 * k, -.352 - .012 * (k % 2) - .012, zd + .290), .085, (-.12, 0, 1), mat=("plastic", "plastic", "plastic", "gasred")[k])], rbox("ARM PAD", "vinyl", (.26, .085, .035), (X - .055, -.375, zd + .315), .014, 3 if m.close else 1),
          floor_mat(xs + .02, xb - .20, -y + .03, y - .03, fz + .001), treads((xb - .26, 0, fz + .012)), L.screen((xb - .16, -.26, ct + .13), (-.95, .12, .28), .17, .115, (xb - .11, -.26, ct - .01)))
    L.grab(m, [(xb - .092, y - .070, 1.20), (xb - .125, y - .12, 1.23), (xb - .165, y - .12, 1.58), (xb - .150, y - .075, 1.62)])
    # lamps
    zt = v.top - .052
    for s, t in ((1, "l"), (-1, "r")):
        L.work(m, f"work_front_{t}", (xb - .165, s * (y - .16), zt - .075), (1, 0, -.22), (.12, .085, .05), bow=False)
        m.add(rbox("LAMP FOOT", "blackpaint", (.05, .035, .055), (xb - .200, s * (y - .16), zt - .030), .004, 1 if m.close else 0))
        L.tail(m, "tail", (v.rear + .247, s * (y - .072), 1.36), (-1, 0, 0), .058, .16, s)
    L.work(m, "work_rear", (v.rear + .335, 0, zt - .075), (-1, 0, -.30), (.12, .085, .05), bow=False)
    m.add(rbox("LAMP FOOT", "blackpaint", (.05, .035, .055), (v.rear + .375, 0, zt - .030), .004, 1 if m.close else 0))
    L.blue_spot(m, (v.rear + .335, -y + .22, zt - .06), (-.9, 0, -.45))
    m.box(X - .25, X + .25, .25, zd, zd + .9)


# --------------------------------------------------------------------------------------------- mast, chain, wheels
@drawn("arm")
def chain(m, v):
    """The chain that swings the front half: it lies flat, round its wheel."""
    P, w, t = np.array(v.points, float), v.wide / 2, v.thick / 2
    d = np.gradient(P, axis=0)
    n = np.stack([d[:, 1], -d[:, 0], 0 * d[:, 0]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    k = 3 if m.close else 1
    for j in range(k):
        a, b = w * (2 * j / k - 1) + .0008, w * (2 * (j + 1) / k - 1) - .0008
        m.add(bar("CHAIN", "greased", P, [(-t, a), (t, a), (t, b), (-t, b)], n))
    if m.close:
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        at = np.stack([np.interp(np.arange(.012, s[-1], .0254), s, P[:, i]) for i in range(3)], 1)
        m.add(*[tube("CHAIN PIN", "steel", [a - [0, 0, w * 1.1], a + [0, 0, w * 1.1]], t * .6, 5) for a in at])


@drawn("arm")
def eye(m, v):
    """What joins a rod to the chain's end."""
    m.add(rbox("CHAIN END", "zinc", (.055, .032, .034), (.012, 0, 0), .006, 2), few(tube("CHAIN PIN", "steel", [(.026, 0, -.022), (.026, 0, .022)], .006, 12)))


def way(v) -> Way:
    q = lines(v)
    return Way(int(v.stages or 3), "small", v.height or 5.5, q["s"], .140 * q["s"], .064 * q["s"], q["wide"], min(1.04, v.arm_wide), foot=.045, nod=True, side=True)


def work(v):
    return {"height": round(float(v.height or 5.5), 3), "stages": str(int(v.stages or 3))}, []


def rig(v, base):
    o, w, r, z = way(v), v.waist, WHEEL + .008, Z["chain"]
    g = stand(v, base, o)
    g.moves = [Move("lift", "Forks at", 0.0, o.lift, "m", .01, .10), MOVES[1], MOVES[2]]
    mid = w - .30
    pull = lambda s: (lambda p, at: -s * r * np.radians(p.get("steer", 0.0)))          # noqa: E731
    for s, t in ((1, "l"), (-1, "r")):
        n = Node(f"swing_{t}", "Chain that swings the mast", "body", (mid, s * r, z), "slide", pull(s), (1.0, 0.0, 0.0))
        g.nodes[n.id] = n
        g.puts.append(Put("bent_chain_end", {}, f"swing_{t}", (mid, s * r, z), "arm"))
        g.rams.append(Ram(f"swing_{t}", f"Swinging cylinder, {'left' if s > 0 else 'right'}", ("body", (w - .925, s * r, z)), (f"swing_{t}", (mid - .015, s * r, z)), .024))

    def loop(at, p):
        a, b = at("swing_l", (mid + .02, r, z), "body"), at("swing_r", (mid + .02, -r, z), "body")
        q = np.radians(np.linspace(90, -90, 17))
        return [tuple(a), *[(w + r * np.cos(k), r * np.sin(k), z) for k in q], tuple(b)]
    g.lines.append(Line("swing_chain", "Chain that swings the mast", "body", loop, "bent_chain", {"wide": .024, "thick": .012}))
    xb, xv = lines(v)["xb"], -.06
    for k, y_ in enumerate((-.045, 0.0, .045)):                       # the hoses over the pin
        g.lines.append(hose(f"swing_hose_{k}", "Hose over the pin", "body", ("body", (xb + .068, y_, .795)), (1, 0, .9), ("front", (xv - .02, y_ + .04, .935)), (-1, 0, .55), .0085, 1.12))
    return g


def wheels(v) -> list:
    return [(0.0, .285, True, False, False, False), (-v.wheelbase, v.width / 2 - v.rear_w / 2, False, False, True, False)]


MOVES = (Move("lift", "Forks at", 0.0, 12.0, "m", .01, .10), Move("tilt", "Forks tilted back", -2.5, 3.0, "°", .5), Move("side", "Forks to the side", -.06, .06, "m", .01))
MODULES = (
    Body("bent_aisle", "Bends in the middle", chassis, budget=BODY, asks=ASKS, base="bent_front"),
    Shape("bent_front", "Front half on its pin", front, asks=ASKS),
    Place("bent_seat", "Seat behind the pin, under a guard", place, budget=MOST, asks=ASKS + ("seat", "room"), mounts=lambda v: {"roof_rear": Mount((v.rear + .40, 0.0, v.top), half=.30)}, gives=("roof",)),
    Shape("bent_wheel", "Smooth wheel", wheel, asks=("tyre_r", "tyre_w", "driven")),
    Shape("bent_chain", "Chain that lies flat", chain, asks=("points", "wide", "thick")),
    Shape("bent_chain_end", "End of a chain", eye),
    Run("bent_wheels", "Two small ones under the mast, two behind", asks=("wheelbase", "width", "rear_w"), wheels=wheels, steers=("bent",), angle={"bent": 90.0}, wheel="bent_wheel", beam=False),
    Arm("bent_mast", "Mast on the front half", None, asks=("lifts", "face", "deck", "width", "wheelbase", "waist", "arm_wide", "nose", "floor", "n"), work=work, rig=rig, moves=MOVES, high=lambda v: height(way(v)), wide=.6, gives=("lifts_forks",),
        stands={"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": .6}}, fields=(Field("stages", "Sections", (Option("2", "Two", 1), Option("3", "Three", 4))), Number("height", "Lifts to", 3.0, 9.0, .05))))
