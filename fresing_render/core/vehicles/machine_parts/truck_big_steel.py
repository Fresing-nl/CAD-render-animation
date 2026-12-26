"""Forklifts of 25 – 45 t for steel and stone (task 0891c, group B): a long frame with a deck one walks on, the cab high up in front with a grid before its
glass, a bonnet and a heavy tail, or a flat one; a low cab for going into ships. Sizes: ``tasks/0891/REF-trucks-big.md``."""
from __future__ import annotations

import math
from types import SimpleNamespace as NS

import numpy as np

from ..machine_frame import Body, Drive, Mount, Place, Weight
from . import _lift as L
from . import truck_big_cab as C
from . import truck_big_mast as M
from ._lift import FRONT, SIDE, TOP, ball_box, bent, ext, few, grown, rbox, rect, revolve, rod, rounded, soft, tube, turned
from .truck_big import ASKS, arch_of, drive_axle, eye, flanged, front_beams, grip_plate, head, intake, m_tail, name_back, name_on, rail, stack, steer_axle, stripes, tread
from .truck_big_skin import fine
from .truck_big_cab import LIMIT, lean, slab, cast, less, meet, drawn, Cab, hit


ASKED = (*ASKS, "weight")


def lines(v) -> NS:
    R, W, wb = v.tyre_r, v.width / 2, v.wheelbase
    deck = 2 * R + .07
    q = NS(W=W, R=R, wb=wb, deck=deck, sill=v.under + .02, inner=W - 2 * v.tyre_w - .07, wheel=W - 2 * v.tyre_w - .03, tail=v.rear, arch=v.rear_r + .060, hood=v.deck, low=v.floor < deck)
    x1, x0 = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2
    q.beam = min(q.inner, .80)
    q.half = min(v.room[1] / 2, q.beam + .02)
    q.x0, q.x1, q.base = x0, x1, v.floor - C.WALL
    q.step0 = -R - .22                                                # behind the skirt of the fender
    q.step1 = q.step0 - .80
    q.cw = -wb + v.rear_r + .62                                       # the counterweight's front, at the ground
    q.cw1 = -wb + .10                                                 # … at its top
    if v.weight == "steel_flat":                                      # clear of the wheel's hollow all the way up
        a, h = v.rear_r + .62, v.rear_r * .985 - q.sill
        t = math.atan2(h, -a) - math.asin((q.arch + .09) / math.hypot(a, h))
        q.cw1 = max(q.cw1, q.cw + (deck + .12 - q.sill) / math.tan(t) - .02)
    q.back = x0 - .03
    q.hw = q.half + .02                                               # half the bonnet
    return q


def cab_of(v, top, low=False) -> Cab:
    q = lines(v)
    return Cab(q.x0, q.x1, q.base, top, q.half, lean=.05, rake=.20 if low else .26, back=.05, bow=.09, round_=.17, sill=.40, front=.20, roof=.085, mat="greypaint", split=.46, grid=True)


@drawn("body")
def steel(m, v):
    flat = v.weight == "steel_flat"
    q = lines(v)
    W, R = q.W, q.R
    wall = W - .50                                                   # the frame's side behind the steps
    d = q.deck
    front = q.cw1 + .02
    # ---- the frame's upper part: the deck's box, from the front wheels to the counterweight
    side = fine([(front - .8, q.sill), (-R - .06, q.sill), (-R - .06, 1.5 * R), (-R + .05, d - .045), (.08, d - .045), (.08, d - .02), (front - .8, d - .02)], [0, .016, .3, .016, .01, .01, 0])
    f = meet(ext(side, SIDE, -3, 3, 0), ext(rect(front - .3, -wall, 1, wall, .02, 3), TOP, -1, 4, 0), .030)
    b = f
    if m.near:
        b = less(b, ext(rect(front - 1, -q.beam + .10, .02, q.beam - .10, .03, 3), TOP, q.sill + .15, d - .10 if q.x1 > -R else 4, .02), .02)
        if q.low:                                                    # the low cab stands in a well between the wheels
            b = less(b, ext(rect(q.x0 - .06, -q.half - .02, 1.5, q.half + .02, .03, 3), TOP, q.base - .06, 4, .01), .012)
        b = less(b, ext(rect(-1.1, -q.beam + .06, 1.5, q.beam - .06, .03, 3), TOP, d - .55, 4, .01), .012)             # the room for the tilting cylinders
    b, f = (less(w, ext(arch_of(v, q), SIDE, -4, 4, 0).grown(-.024), .020) for w in (b, f))
    m.add(cast("DECK BOX", "body", b, .010, even=1) if m.near else cast("DECK BOX", "body", f, .03))
    for s in L.BOTH:                                                 # the plate one walks on, to the machine's edge
        yi = q.hw + .012 if q.x1 > -R * .4 else q.beam - .04
        o = rounded([(front, q.hw + .012), (-R * .40, yi), (-R * .40, W - .03), (q.step0, W - .03), (q.step0, wall - .03), (q.step1, wall - .03), (q.step1, W - .03), (front, W - .03)], .03, 3)
        o = np.asarray(o) * [1, s]
        grip_plate(m, o if s > 0 else o[::-1], d + .004)
        for xa, xb in ((front - .02, q.step1), (q.step0, -R * .5)):
            m.add(slab("DECK EDGE", "body", rounded([(xa, d - .10), (xb, d - .10), (xb, d + .010), (xa, d + .010)], .012, 3), SIDE, *sorted((s * (W - .050), s * (W - .012))), .008))
    fenders(m, v, q)
    # ---- the tank with its door, the running board under it
    t0, t1 = q.step1 - .02, q.cw + .10
    if t0 - t1 > .35:
        y = W - .10
        o = soft([(t1 - .24, q.sill + .10), (t0, q.sill + .10), (t0, d - .28), (t0 - .08, d - .20), (t1 - .34, d - .20)], [0, .04, .05, .05, 0])
        for s in L.BOTH:
            m.add(slab("TANK", "body", o, SIDE, *sorted((s * (wall - .05), s * y)), .022))
            if m.near:
                lo, hi = q.sill + .20, d - .36
                xx = t0 - .12 - min(.55, (t0 - t1) * .6)
                flanged(m, "TANK DOOR", "body", rounded([(xx, lo), (t0 - .12, lo), (t0 - .12, hi), (xx, hi)], .04, 5), y, s)
                m.add([L.laid(k, L.against((xx - .09, s * y, hi - .02), (0, s, 0))) for k in L.sticker("warn", .06)])
        if m.near:                                                    # filler caps on the tank
            for i, x in enumerate((t0 - .20, t0 - .34)):
                m.add(revolve("FILLER CAP", "plastic" if i else "zinc", [(0, .050), (.036, .050), (.044, .042), (.044, .010), (.052, .006), (.052, 0)], 28 if m.close else 14, "z").moved(t=(x, W - .28, d - .20)))
    for s in L.BOTH:
        tread(m, q.cw + .06, q.step0 - .02, W - .34, W + .0, q.sill + .05, s)
        n = max(3, int(round((d - q.sill) / .33)))
        for k in range(1, n):                                         # the steps between the skirt and the tank
            z = q.sill + .05 + (d - q.sill - .05) * k / n
            tread(m, q.step1 + .012, q.step0 - .012, wall - .002, W - .06 - .20 * k / n, z, s)
        if m.near:
            m.add(slab("STEP SIDE", "body", np.asarray(rounded([(wall - .02, q.sill + .03), (W - .06, q.sill + .03), (W - .20, d - .01), (wall - .02, d - .01)], .03, 3)) * [s, 1], FRONT, q.step1 - .004, q.step1 + .010, .003))
    bonnet(m, v, q, flat)
    if m.near:
        rails(m, v, q)
    if flat and m.near and t0 - t1 > .35:                            # with a high tail the name stands on that
        L.signs(m, [("FR %d" % round(v.lifts * 10), .12, (t0 - .12 - min(.55, (t0 - t1) * .6) / 2, s * (W - .09), (q.sill + d) / 2 - .06), (0, s, 0)) for s in L.BOTH])
    m.box(front, -R - .1, wall, q.sill, d), m.box(q.cw1, q.back, q.hw, d, q.hood)
    for s in L.BOTH:
        m.box(-R - .3, R * .7, (W - q.inner) / 2, d - .06, d, s * (W + q.inner) / 2)


def fenders(m, v, q):
    """A folded cover over the twin wheels, its rear skirt down to the running board."""
    R, W, d = q.R, q.W, q.deck
    y0 = max(q.inner - .03, min(M.side(v) + .014, q.wheel - .006))                     # (clear of the mast and its cylinders on a narrow truck)
    P = [(R * .86, d - .30), (R * .52, d + .004), (-R * .50, d + .004), (-R - .095, R * 1.34), (-R - .185, q.sill + .02)]
    a = soft([*P, *[(x, z) for x, z in ((-R - .220, q.sill + .02), (-R - .132, R * 1.36), (-R * .50 - .03, d + .038), (R * .52 + .02, d + .038), (R * .86 + .035, d - .285))]], [.004, .10, .10, .16, .004, .004, .20, .14, .14, .004])
    lip = soft([(R * .80, d - .30), (R * .50, d - .035), (-R * .49, d - .035), (-R - .050, R * 1.32), (-R - .135, q.sill + .02), (-R - .220, q.sill + .02), (-R - .132, R * 1.36), (-R * .50 - .03, d + .038), (R * .52 + .02, d + .038), (R * .86 + .035, d - .285)],
               [.004, .09, .09, .15, .004, .004, .20, .14, .14, .004])
    a, lip = lean(a), lean(lip)
    m.two(slab("FENDER", "body", a, SIDE, y0, W - .02, 0), slab("FENDER", "body", lip, SIDE, W - .035, W + .004, .010, seg=3))
    for s, i in ((1, "dipped.L"), (-1, "dipped.R")):
        head(m, i, (R * .48, s * (W - .34), d + .115), s)
    if m.near:
        o = rounded([(-R * .38, y0 + .12), (R * .30, y0 + .12), (R * .30, W - .10), (-R * .38, W - .10)], .03, 3)
        for s in L.BOTH:
            k = np.asarray(o) * [1, s]
            grip_plate(m, k if s > 0 else k[::-1], d + .040, "rubber")


def bonnet(m, v, q, flat):
    """The engine's bonnet, its long edges bevelled, cooling slots in its sides, the air through its top."""
    x0, x1, h, d, z = q.cw1 - .05, q.back, q.hw, q.deck, q.hood
    o = soft([(-h, d - .02), (h, d - .02), (h, z - .20), (h - .17, z), (-h + .17, z), (-h, z - .20)], [0, 0, .06, .05, .05, .06])
    m.add(slab("BONNET", "body", o, FRONT, x0, x1, .018) if m.near else rbox("BONNET", "body", (x1 - x0, 2 * h, z - d), ((x0 + x1) / 2, 0, (z + d) / 2), 0, 0))
    if m.light:
        return
    long = x1 - x0
    for s in L.BOTH:
        a, b = x1 - .13 - long * .28, x1 - .10
        m.add(L.vents(((a + b) / 2, s * (h + .001), d + (z - .2 - d) * .55), (0, s, 0), (-s, 0, 0), b - a, max((z - .22 - d) * .66, .10), 6))
        m.add(L.seam((x1 - .16 - long * .28, s * (h + .0005), d + .02), (x1 - .16 - long * .28, s * (h + .0005), z - .21), (0, s, 0)))
        for x in (x0 + .22, x1 - .30 - long * .28):
            m.add(few(rbox("BONNET LATCH", "rubber", (.05, .022, .11), (x, s * (h + .010), z - .27), .008, 2)))
    xa, xb = x0 + .12, x1 - .30
    m.add(slab("BONNET GRILLE", "plastic", rect(xa, -h + .24, xb, h - .24, .04, 4), TOP, z - .01, z + .016, .006, holes=[rect(xa + .04, -h + .28, xb - .04, h - .28, .02, 3)]), slab("BONNET GRILLE", "dark", rect(xa + .03, -h + .27, xb - .03, h - .27, .02, 3), TOP, z - .008, z + .004, 0))
    for x in np.arange(xa + .07, xb - .05, .060 if m.close else .12):
        m.add(rbox("BONNET FIN", "plastic", (.040, 2 * h - .53, .006), (0, 0, 0), 0, 0).moved(np.array([[.88, 0, .47], [0, 1, 0], [-.47, 0, .88]]), (x, 0, z + .010)))


def rails(m, v, q):
    """The rails along the deck, a high one at the steps."""
    W, d = q.W, q.deck
    y = W - .07
    xa, xb = q.step1 - .05, q.cw1 + .12
    for s in L.BOTH:
        rail(m, [(xa, s * y, d + .01), (xa, s * y, d + .92), (xb, s * y, d + .92), (xb, s * y, d + .01)], .019, bend=.10)
        rail(m, [(xa + .003, s * y, d + .48), (xb - .003, s * y, d + .48)], .014)
        n = 1 if xa - xb < 1.7 else 2
        for x in np.linspace(xa, xb, n + 2)[1:-1]:
            rail(m, [(x, s * y, d + .01), (x, s * y, d + .915)], .015)
        for x in np.linspace(xa, xb, n + 2):
            m.add(revolve("RAIL FOOT", "blackpaint", [(0, .012), (.036, .012), (.042, .006), (.042, -.004), (0, -.004)] if m.close else [(0, .012), (.039, .011), (.042, -.004)], 22 if m.close else 8, "z").moved(t=(x, s * y, d + .008)))
        rail(m, [(q.step0 + .05, s * y, d + .01), (q.step0 + .05, s * y, d + .86), (q.step0 + .36, s * y, d + .86), (q.step0 + .36, s * y, d + .02)], .017)
        for x in (q.step0 + .05, q.step0 + .36):
            m.add(revolve("RAIL FOOT", "blackpaint", [(0, .012), (.036, .012), (.042, .006), (.042, -.004), (0, -.004)] if m.close else [(0, .012), (.039, .011), (.042, -.004)], 22 if m.close else 8, "z").moved(t=(x, s * y, d + .010)))


# --------------------------------------------------------------------------------------------- the tail
def tail_(m, v, flat):
    q = lines(v)
    W, X, wb = q.W, q.tail, q.wb
    z1 = q.deck + .12 if flat else q.hood + .14
    side = fine([(q.cw, q.sill), (q.cw1 + .02, z1), (X + .30, z1), (X, z1 - .52), (X, .72), (X + .20, v.under + .10), (-wb, v.under + .10), (-wb + .3, q.sill)], [.07, .07, .34, .40, .36, .09, 0, 0])
    plan = fine([(q.cw + .1, -W + .015), (q.cw + .1, W - .015), (-wb - .30, W - .015), (X + .02, W * .66), (X, 0), (X + .02, -W * .66), (-wb - .30, -W + .015)], [0, 0, .40, .34, 0, .34, .40])
    c = .20 if flat else .30
    face = fine([(-W, -.2), (W, -.2), (W, z1 - c), (W - .85 * (c + .3), z1 + .3), (-W + .85 * (c + .3), z1 + .3), (-W, z1 - c)], [0, 0, .06, .06, .06, .06])
    arch = arch_of(v, q)
    f = meet(meet(less(ext(side, SIDE, -4, 4, 0), ext(arch, SIDE, -4, 4, 0), .036), ext(plan, TOP, -2, 6, 0), .040), ext(face, FRONT, -20, 4, 0), .040)
    w = f
    m.box(X, q.cw1, W * .84, .75, z1 - .06)                         # (the tail from afar)
    zl = q.deck - .18
    if m.near:
        zb, zp = .82, min(zl - .30, .98)
        grille = soft([(.25, zb), (W * .47, zb), (W * .47, zl - .12), (.25, zl - .12)], .05)
        for s in L.BOTH:                                              # a hollow for the cooler on both sides, between them the pocket with the tow pin
            w = less(w, ext(grille * [s, 1] if s > 0 else (grille * [s, 1])[::-1], FRONT, X - 1, X + .10, .01), .016)
        pocket = ext(soft([(-.15, .60), (.15, .60), (.17, zp + .16), (-.17, zp + .16)], .04), FRONT, X - 1, X + .22, .02)
        shelf = meet(f.grown(-.030), ball_box((X - 1, -.4, .76), (X + 1, .4, .81), .008), .01)
        w = less(w, less(pocket, shelf, .012), .02)
        w = less(w, rod((X + .10, 0, .58), (X + .10, 0, zp + .10), .034), .003)
        for s in L.BOTH:                                              # the lamps' boxes at the corners, looking back
            w = less(w, ext(rect(s * W * .60 - .20, zl - .075, s * W * .60 + .20, zl + .075, .03, 4), FRONT, X - 1, X + .105, .01), .012)
    m.add(cast("COUNTERWEIGHT", "body", w, .0075, even=1) if m.near else cast("COUNTERWEIGHT", "body", w, .03))
    if m.light:
        return
    # ---- the cooler's grid at the back
    g = grown(grille, -.004)
    y0, y1, z0, z2 = .25, W * .47, zb, zl - .12
    m.two(slab("REAR GRILLE", "dark", g, FRONT, X + .086, X + .094, 0),
          *(rbox("REAR GRILLE BAR", "blackpaint", (.024, .008, z2 - z0 - .01), (X + .072, y, (z0 + z2) / 2), 0) for y in np.arange(y0 + .03, y1 - .02, .055 if m.close else .12)),
          *(rbox("REAR GRILLE BAR", "blackpaint", (.014, y1 - y0 - .01, .014), (X + .080, (y0 + y1) / 2, z), 0) for z in np.linspace(z0, z2, 5)[1:-1]))
    for s in L.BOTH:
        m.add(rbox("LAMP BACK", "blackpaint", (.05, .39, .145), (X + .100, s * W * .60, zl), .01, 1))
        m_tail(m, "tail", (X + .070, s * W * .60, zl), (-1, 0, 0), s, .34, .105)
        eye(m, X + .62 if not flat else X + .50, s * (W - .62), z1 - .006, 1.7, w)
        for x in (q.cw1 - .20,):
            eye(m, x, s * (W - .62), z1 - .006, 1.7, w)
    m.add(turned("TOW PIN", "zinc", [(0, 0), (.030, 0), (.030, .32), (.020, .35), (0, .35)], 22).moved(L.UP, (X + .10, 0, zp - .30)), tube("TOW PIN GRIP", "zinc", bent([(X + .10, -.015, zp + .032), (X + .10, -.05, zp + .032), (X + .10, -.05, zp + .080), (X + .10, .05, zp + .080), (X + .10, .05, zp + .032), (X + .10, .015, zp + .032)], .018, 4), .009, 10))
    name_back(m, f, "%d t" % round(v.lifts), .12, X, zl + .005, up=.0008)
    if not flat:
        for s in L.BOTH:
            name_on(m, f, "FR %d" % round(v.lifts * 10), .15, (-wb - .12, q.deck + .22), s)
    for s in L.BOTH:
        stripes(m, w, W * .52, W * .86, .67, s)


@drawn("weight")
def tail_high(m, v):
    """A tail that stands above the bonnet, bevelled, a cooler's grid behind."""
    tail_(m, v, False)


@drawn("weight")
def tail_flat(m, v):
    """A tail as low as the deck: one sees over it."""
    tail_(m, v, True)


@drawn("drive")
def engine(m, v):
    """The frame in front with its axle, the steered axle, the exhaust and the air filter on the bonnet's side."""
    q = lines(v)
    R, d = q.R, q.deck
    k = R / .62
    n = v.nose
    yb = front_beams(m, v, q.wheel, d - .06, -R - .5, q.sill + .03)[0]
    zw = min(d - .12, dict(v.n)["tz"] - .16)                        # the wall ends under the tilting cylinders
    zv = min(R + .62, zw - .02)                                      # the valve block bolted to it
    m.add(rbox("FRAME WALL", "greypaint", (.03, 2 * yb + .02, zw - q.sill - .08), (-R - .10, 0, (zw + q.sill) / 2 + .04), .006, 1))
    if m.near:
        m.add(tube("CROSS TUBE", "greypaint", [(-R * .72, -yb - .01, d - .32), (-R * .72, yb + .01, d - .32)], .065, 22), rbox("VALVE BLOCK", "zinc", (.16, .46, .20), (-R - .008, -.04, zv), .012, 2),
              *(tube("HOSE", "hose", [(-R, y, zv), (-R + .22, y, zv + .02), (-R * .3, y * .8, min(R + .42, zv - .10)), (n - .20, y * .7, R + .34)], .013, 8, spline=4) for y in (-.20, -.13, -.06, .01, .08, .15)))
    drive_axle(m, R, q.inner + .02, k, q.W, v.tyre_w, True)
    steer_axle(m, v, k, v.rear_r * .985 + q.arch)
    if m.near:
        z = q.hood - .08
        stack(m, q.cw1 + .16, -q.hw - .16, d + .02, (v.top if not q.low else q.hood + .75) - .10, .058)
        # the air filter lying on its feet beside the bonnet, its snorkel up
        y = -q.hw - .20                                              # (on the side one does not climb up)
        m.add(turned("AIR FILTER", "plastic", [(0, .30), (.13, .30), (.145, .285), (.145, .20), (.150, .195), (.150, .180), (.145, .175), (.145, -.29), (.13, -.30), (0, -.30)], 40).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), (q.cw1 + .78, y, d + .22)))
        m.add(*(rbox("FILTER FOOT", "blackpaint", (.04, .24, .09), (q.cw1 + .78 + s * .17, y, d + .055), .006, 1) for s in L.BOTH))
        intake(m, q.cw1 + .78 + .20, y, d + .30, z + .52, .062)


# --------------------------------------------------------------------------------------------- the cabs
def cab_place(m, v, top, low):
    o = cab_of(v, top, low)
    f = C.shell(m, o, v.doors)
    C.fit_out(m, o)
    m.box(o.x0, o.x1 - .1, o.half, o.z0, o.z1)
    C.roof_bars(m, o, 9)
    C.front_grid(m, o, f, 11)
    if m.light:
        return
    C.mirrors(m, o, f, reach=.34)
    q = lines(v)
    if not low:                                                       # the pedestal it stands on
        d = q.deck
        h = min(o.half - .10, M.cylinder_y(v) - 1.9 * M.sizes(v)["tilt_r"])
        m.add(slab("CAB PEDESTAL", "blackpaint", soft([(o.x0 + .06, d - .02), (o.x1 - .32, d - .02), (o.x1 - .22, o.z0 - .035), (o.x0 + .06, o.z0 - .035)], .012), SIDE, -h, h, .010, seg=4 if m.close else 2), slab("CAB PEDESTAL", "blackpaint", rounded([(o.x0 + .06, d - .02), (o.x0 + .16, d - .02), (o.x0 + .16, o.z0 - .035), (o.x0 + .06, o.z0 - .035)], .012, 6), SIDE, -o.half + .10, o.half - .10, .010, seg=4 if m.close else 2))
    for s in L.BOTH:
        xd = o.x0 + (o.x1 - o.x0) * o.split - .09
        a, _n = hit(f, (xd, s * 3, o.z0 + .36), (0, -s, 0), 5)
        b, _n = hit(f, (xd, s * 3, o.z0 + 1.12), (0, -s, 0), 5)
        m.add(L.grab(m, [a - [0, s * .004, 0], a + [0, s * .065, 0], b + [0, s * .065, 0], b - [0, s * .004, 0]], .0125))


@drawn("cab")
def high_place(m, v):
    """A cab high above the wheels, bars before its windscreen and over its roof."""
    cab_place(m, v, v.top, False)


def ship_top(v) -> float:
    return round(v.floor + 1.56, 3)


@drawn("cab")
def ship_place(m, v):
    """A cab sunk between the wheels: under three metres, for a ship's decks."""
    cab_place(m, v, ship_top(v), True)


def mounts(low):
    def of(v):
        got = C.roof_mounts(cab_of(v, ship_top(v) if low else v.top, low))
        return {i: Mount((q.at[0], 0.0, q.at[2] + .050), half=q.half) for i, q in got.items()}         # on the bars over the roof
    return of


MODULES = (Body("steel_deck", "Long, with a deck to walk on", steel, asks=ASKED, budget=LIMIT["body"]), Weight("steel_tail", "High behind the bonnet", tail_high, asks=ASKED, budget=LIMIT["weight"]), Weight("steel_flat", "Flat, one sees over it", tail_flat, asks=ASKED, budget=LIMIT["weight"]),
           Drive("steel_diesel", "Diesel", engine, asks=ASKED, budget=LIMIT["drive"]), Place("steel_cab", "High cab with a grid", high_place, asks=(*ASKED, "doors"), budget=LIMIT["cab"], gives=("roof", "door"), mounts=mounts(False)),
           Place("ship_cab", "Low cab for ships", ship_place, asks=(*ASKED, "doors"), budget=LIMIT["cab"], gives=("door",), mounts=mounts(True), roof=False, high=ship_top))
