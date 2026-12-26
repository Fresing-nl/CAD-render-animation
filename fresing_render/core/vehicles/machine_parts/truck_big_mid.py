"""Forklifts of 5 – 9 t (task 0891c, group B): the 3.5 t diesel's lines (0891b) on a longer, wider frame, two steps up, the driver on the engine's hood under
a guard or in a cab. The skin is one body (``hull``); covers, hood and counterweight are cut from it. Sizes: ``tasks/0891/REF-trucks-big.md``."""
from __future__ import annotations

import math
from types import SimpleNamespace as NS

import numpy as np

from ..machine_frame import Body, Drive, Mount, Place, Weight
from . import _lift as L
from . import truck_big_cab as C
from ._lift import FLAT, FRONT, SIDE, TOP, K, Sd, ball_box, bent, cast, drawn, ease, ext, faired, few, grown, less, meet, rbox, rect, revolve, rod, rounded, slab, soft, tube
from .truck_big import ASKS as BIG
from .truck_big import arch_of, corner, drive_axle, eye, grip_plate, head, hit_back, m_tail, name_on, rail, stack, steer_axle, tread
from .truck_big_cab import Cab, fair, hit, skin

ASKS = BIG


def lines(v) -> NS:
    R, W, wb = v.tyre_r, v.width / 2, v.wheelbase
    q = NS(W=W, R=R, wb=wb, B=W - .012, zf=v.floor, zd=v.deck, tail=v.rear, sill=v.under + .03, arch=v.rear_r + .075, inner=W - v.tyre_w * (2 if v.run == "big_twin" else 1) - (.06 if v.run == "big_twin" else .03))
    q.half = min(v.room[1] / 2, W - .24)                              # the cab, the guard
    q.hw = q.half - .075                                              # the hood between its sides
    q.x1, q.x0 = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2
    q.step0 = -R - .10
    q.step1 = q.step0 - .50
    q.hood0 = v.seat[0] - .26                                         # behind the seat the hood is the body's, before it the place's
    q.split = -wb + v.rear_r + .13                                    # between side cover and counterweight, at the ground
    q.zs = q.zf - .035                                                # the shoulder in front
    return q


def split_line(q):
    return [(q.split, q.sill - .3), (q.split - .02, q.sill + .10), (q.split - .20, q.zs - .10), (q.split - .24, q.zd + .4)]


def hull(v, q) -> Sd:
    W, X, wb, B = q.W, q.tail, q.wb, q.B
    xf = .3
    o_ = [(xf, B - .010), (-wb * .6, B), (-wb + .1, B), (-wb - .22, B - .035), (X + .20, W * .80), (X + .065, W * .52), (X, 0)]
    plan = fair(o_ + [(x, -y) for x, y in o_[-2::-1]], .008, .03, True)
    u_ = [(xf, q.hw + .02), (-wb * .55, q.hw + .03), (-wb + .2, q.hw + .10), (-wb - .18, W - .21), (X + .27, W * .66), (X + .13, W * .42), (X + .070, 0)]
    upper = fair(u_ + [(x, -y) for x, y in u_[-2::-1]], .015, .03, False)
    o, u = ext(plan, TOP, -.5, 3.5, 0), ext(upper, TOP, -.5, 3.5, 0)
    ar = ext(arch_of(v, q), SIDE, -2, 2, 0)
    z0, z1 = q.zs, q.zd - .13

    def f(P):
        x, z = P[:, 0], P[:, 2]
        at = z - (z0 + (z1 - z0) * ease((-wb + .55 - x) / 1.0))
        up = ease(at / .11)
        d = o.f(P)
        flare = .010 * ease(1 - (ar.f(np.stack([x, 0 * x, z], 1)) - .016) / .055) * (1 - up)
        return d + up * (u.f(P) - d) + .10 * ease((at - .10) / .5) - flare + .13 * ease((.80 - z) / .62) * ease((-wb - .20 - x) / .4)
    return Sd(f, [X - .02, -W - .02, -.3], [xf, W + .02, 2.6])


def top_line(q, up=0.0):
    X, z = q.tail, q.zd + up
    P = fair([(q.hood0 + .4, z - .012), (q.hood0 - .3, z), (-q.wb + .1, z + .012), (-q.wb - .20, z - .004), (X + .22, z - .060), (X + .05, z - .125)], .006, .04)
    return np.concatenate([P, [(X - .05, z - .30), (X - .05, -1), (q.hood0 + .6, -1), (q.hood0 + .6, z)]])


@drawn("body")
def mid(m, v):
    q = lines(v)
    W, R, wb, B = q.W, q.R, q.wb, q.B
    f, arch = hull(v, q), arch_of(v, q)
    s1 = split_line(q)
    # ---- side covers with their leaning front edge, cut round the wheel
    side = soft([(q.step1, q.sill), *[(x + .005, max(z, q.sill)) for x, z in s1[:2]], *[(x + .005, z) for x, z in s1[2:]], (q.hood0 + .002, q.zd + .4), (q.hood0 + .002, q.zs + .02), (q.step1 - .07, q.zs - .03), (q.step1 - .01, q.sill + .30)], [.03, .0, .3, .3, 0, 0, .03, .10, .4])
    b = meet(f, ext(side, SIDE, -3, 3, 0), .012)
    b = meet(b, ext(top_line(q), SIDE, -3, 3, 0), .030)
    b = meet(b, ext(seam_line(q, -.0025, False), SIDE, -3, 3, 0), .008)
    b = less(b, ext(arch, SIDE, v.clear - .02, 3, .02).both(), .012)
    if m.near:
        b = less(b, meet(f.grown(-.055), ext(seam_line(q, -.19, False), SIDE, -3, 3, 0), .01), .01)
        lou = louvre(q)
        for o in lou:
            b = less(b, ext(o, SIDE, .2, 2, .003).both(), .004)
    m.add(cast("SIDE COVER", "body", b, .010, tol=1.6, even=2.4) if m.near else cast("SIDE COVER", "body", b, .03))
    if m.near:
        for s in L.BOTH:
            m.add(skin("VENT", "dark", f, grown(np.array([(o[:, 0].min(), o[:, 1].min()) for o in [np.concatenate(lou)]] * 1 + [(np.concatenate(lou)[:, 0].max(), np.concatenate(lou)[:, 1].min()), (np.concatenate(lou)[:, 0].max(), np.concatenate(lou)[:, 1].max()), (np.concatenate(lou)[:, 0].min(), np.concatenate(lou)[:, 1].max())]), .01), SIDE, s, -.028, .06))
            p, n = hit(f, (q.step1 - .30, s * 3, q.zs - .16), (0, -s, 0), 6)
            m.add([L.laid(k, L.against(p, n)) for k in (slab("COVER LATCH", "plastic", rect(-.042, -.020, .042, .020, .012, 4), FLAT, -.002, .007, .003), slab("COVER LATCH", "dark", rect(-.028, -.011, .028, .011, .009, 3), FLAT, .006, .0072, 0))])
            p, n = hit(f, (q.step1 - .30, s * 3, q.zs - .055), (0, -s, 0), 6)
            m.add([K.stuck(k, f, L.against(p, (0, s, 0)), .0008) for k in L.sticker("warn", .055)])
    # ---- the hood behind the seat, its lines pressed in
    xh = -wb + .02
    hood = meet(f, ext(top_line(q), SIDE, -3, 3, 0), .030)
    hood = meet(meet(hood, ext(seam_line(q, .0025, True), SIDE, -3, 3, 0), .008), ext(rect(xh, -1, q.hood0, 5, 0, 1), SIDE, -3, 3, 0), .012)
    if m.near:
        hood = less(hood, meet(f.grown(-.05), ext(rect(xh - 1, -1, 3, q.zd - .06, 0, 1), SIDE, -3, 3, 0), .01), .01)
        for y in (.30, .0):
            for s in ((1, -1) if y else (1,)):
                hood = less(hood, ball_box((xh + .06, s * y - .010, q.zd - .006), (q.hood0 - .06, s * y + .010, q.zd + .2), .006), .008)
    m.add(cast("HOOD", "blackpaint", hood, .010, tol=1.8, even=2.4) if m.near else cast("HOOD", "blackpaint", hood, .03))
    # ---- steps, the deck they lead to, fenders
    y = q.half - .06
    zs = np.linspace(q.sill + .10, q.zf, 3)
    for s in L.BOTH:
        for i in range(2):
            tread(m, q.step1 + .022, q.step0 - .012, y, B - .02 - (B - y - .22) * i / 2.2, zs[i], s)
        for x in (q.step1 + .012, q.step0 - .006):
            e = np.asarray(rounded([(y - .1, q.sill), (B - .02, q.sill), (B - .02, q.sill + .13), (B - .26, q.zf - .05), (y - .1, q.zf - .05)], .03, 4)) * [s, 1]
            m.add(slab("STEP SIDE", "blackpaint", e, FRONT, x - .004, x + .004, .002))
        m.add(slab("STEP WALL", "blackpaint", rounded([(q.step1 - .04, q.sill), (q.step0 + .02, q.sill), (q.step0 + .02, q.zf - .02), (q.step1 - .04, q.zf - .02)], .02, 3), SIDE, *sorted((s * (y - .02), s * y)), .004))
        if m.near:
            m.add(few(rbox("SILL", "blackpaint", (q.step0 - q.step1, .05, .07), ((q.step0 + q.step1) / 2, s * (B - .045), q.sill + .035), .01, 2)))
    grip_plate(m, rounded([(q.hood0 + .1, -q.half + .02), (-.02 - R * .15, -q.half + .02), (-.02 - R * .15, q.half - .02), (q.hood0 + .1, q.half - .02)], .03, 3), q.zf - .006)
    fenders(m, v, q)
    name = "FR %d" % round(v.lifts * 10)
    xn = min(-wb + v.rear_r + .52, q.step1 - .62)
    for s in L.BOTH:
        name_on(m, f, name, .095, (xn, q.zs - .20), s, "white")
    m.box(q.tail, q.step1, W * .96, v.under, q.zs), m.box(q.tail + .06, q.hood0, q.hw, q.zs, q.zd), m.box(q.step1, 0, q.half, v.under + .1, q.zf)


def seam_line(q, d, above):
    """Where the black hood and the coloured side part: along the shoulder, rising with it to the back."""
    x = np.linspace(q.hood0 + .7, q.tail - .1, 60)
    z = q.zs + .112 + (q.zd - .13 - q.zs) * ease((-q.wb + .55 - x) / 1.0) + d
    e = 9.0 if above else -1.0
    return np.concatenate([np.stack([x, z], 1), [(x[-1], e), (x[0], e)]])


def louvre(q):
    x1, x0, z = q.step1 - .50, q.step1 - .80, q.zs - .30
    return [soft([(x0 + .020 * k, z - .044 * k), (x1 + .020 * k, z - .044 * k), (x1 + .026 * k * .9, z + .017 - .044 * k), (x0 + .006 + .020 * k, z + .017 - .044 * k)], .008) for k in range(5)]


def fenders(m, v, q):
    """One round cover over the front wheels, thick at its edge."""
    R, W, y0 = q.R, q.W, q.inner - .02
    z = R * .985
    top = 2 * R + .055
    P = fair([(R * .88, top - .115), (R * .62, top - .035), (R * .20, top), (-R * .30, top - .002), (-R * .82, top - .085), (-R - .040, R * 1.35), (-R - .072, R * .88), (-R - .075, q.sill + .06)], .008, .03, True)
    n = np.gradient(P, axis=0)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    down = np.stack([-n[:, 1], n[:, 0]], 1)
    yo = W + .012
    m.two(slab("FENDER", "plastic", np.concatenate([P, (P + down * .024)[::-1]]), SIDE, y0, yo - .003, .010), slab("FENDER", "plastic", np.concatenate([P[1:-1], (P + down * .062)[1:-1][::-1]]), SIDE, yo - .030, yo, .012))
    m.two(slab("FENDER INSIDE", "blackpaint", np.concatenate([(P + down * .02), [(-R - .07, q.sill + .06), (-R * .5, R * .9), (R * .5, R * 1.1)]]), SIDE, y0 - .02, y0, .003))
    assert z


@drawn("weight")
def mid_weight(m, v):
    """One heavy casting: a shoulder, cast fins before the cooler, the pocket for the tow pin, lamps set into its corners."""
    q = lines(v)
    f, arch = hull(v, q), arch_of(v, q)
    X, z, W, wb = q.tail, q.zd, q.W, q.wb
    s1 = split_line(q)
    side = soft([(s1[0][0] - .005, v.under + .04), (s1[1][0] - .005, q.sill + .10), (s1[2][0] - .005, s1[2][1]), (s1[3][0] - .005, z + .4), (X - .3, z + .4), (X - .3, v.under + .13), (X + .05, v.under + .13), (X + .30, v.under + .04)], [0, .2, .3, 0, 0, 0, .05, .05])
    top = less(ext(top_line(q, .002), SIDE, -3, 3, 0), ext([(-wb + .015, q.zs + .055), (3, q.zs + .055), (3, 9), (-wb + .015, 9)], SIDE, -3, 3, 0), .012)
    w = meet(meet(f, ext(side, SIDE, -3, 3, 0), .012), top, .035)
    w = less(w, ext(arch, SIDE, v.clear - .02, 3, .02).both(), .014)
    w = less(w, corner(q, v.under + .12), .03)
    if m.near:
        w = less(w, ext(rect(-wb - .12, -1, 1, z - .14, .05, 3), SIDE, -q.hw + .05, q.hw - .05, 0), .01)
        hole = soft([(-W * .52, z - .44), (W * .52, z - .44), (W * .57, z - .36), (W * .50, z - .20), (-W * .50, z - .20), (-W * .57, z - .36)], .03)
        w = less(w, less(ext(hole, FRONT, X - 1, X + .40, 0), f.grown(-.085), .004), .014)
        pocket = ext(soft([(-.14, z - .85), (.14, z - .85), (.165, z - .56), (-.165, z - .56)], .035), FRONT, X - 1, X + .16, .02)
        shelf = meet(f.grown(-.032), ball_box((X - 1, -.4, z - .72), (X + 1, .4, z - .682), .006), .009)
        w = less(w, less(pocket, shelf, .011), .016)
        w = less(w, rod((X + .085, 0, z - .87), (X + .085, 0, z - .52), .021), .003)
        for s in L.BOTH:
            p, n = hit_back(f, X, s * W * .74, z - .33)
            F, at = L.against(p, n * [1, 1, 0])
            w = less(w, ext(rect(-.052, -.118, .052, .118, .022, 5), FLAT, -.024, .2, .01).at(at, F), .008)
    m.add(cast("COUNTERWEIGHT", "body", w, .010, tol=2.6, even=4.0) if m.near else cast("COUNTERWEIGHT", "body", w, .03))
    if m.light:
        return
    m.add(skin("COOLER", "dark", f, grown(hole, -.002), FRONT, -1, -.083, .06))
    lo, hi = z - .44, z - .20
    for y in np.arange(-W * .50, W * .505, W * .0835):                # cast fins that keep a post out of the cooler
        (a, _n), (b, _k) = hit_back(f, X, y, lo + .02), hit_back(f, X, y, hi - .02)
        o = rounded([(a[0] + .012, lo - .02), (b[0] + .012, hi + .02), (b[0] + .10, hi + .02), (a[0] + .10, lo - .02)], [.006, .006, 0, 0], 3)
        m.add(slab("FIN BODY", "body", o, SIDE, y - .013, y + .013, .010, seg=4 if m.close else 1))
    for s in L.BOTH:
        lamps_up(m, f, X, s * W * .74, z - .33, s)
        eye(m, -wb - .20, s * W * .56, z - .006, 1.0)
        p, n = hit_back(f, X, s * W * .60, z - .62)
        m.add(few(revolve("REFLEX", "lens_red", [(0, .007), (.026, .007), (.030, .003), (.030, 0)], 24, "z").moved(L.against(p, n)[0], p)))
    m.add(tube("TOW PIN", "zinc", [(X + .085, 0, z - .86), (X + .085, 0, z - .545)], .019, 18), tube("TOW PIN GRIP", "zinc", bent([(X + .085, -.035, z - .548), (X + .085, -.035, z - .495), (X + .085, .035, z - .495), (X + .085, .035, z - .548)], .02, 4), .0065, 8))
    if m.near:
        text = "%.1f T" % v.lifts
        p, n = hit_back(f, X, W * .36, z - .62)
        m.add(few(K.stuck([k.moved(t=(-L.wide(text, .045) / 2, 0, 0)) for k in L.letters(text, .045, "body", .24, .003)], f, L.against(p, n))))


def lamps_up(m, f, X, y, z, s):
    """The upright tail lamp in its hollow: tail and stop, indicator, reversing lamp."""
    p, n = hit_back(f, X, y, z)
    F, at = L.against(p, n * [1, 1, 0])
    d, fn = ("L", "left") if s > 0 else ("R", "right")
    m.add(L.laid(slab("REAR LAMP", "black", rect(-.048, -.114, .048, .114, .020, 5), FLAT, -.030, -.010, .004), (F, at)))
    for nm, kind, mat, a, b in (("tail", "tail", "lens_red", .010, .106), ("turn_rear", "indicator", "lens_amber", -.052, .005), ("reverse", "reversing", "lens_white", -.106, -.057)):
        m.add(L.tagged(L.laid(slab("REAR LAMP", mat, rect(-.040, a, .040, b, .012, 4), FLAT, -.014, .003, .006), (F, at)), f"{nm}.{d}", "face"))
        m.lamps.append(L.Lamp(f"{nm}.{d}", kind, tuple((at + F @ [0, (a + b) / 2, .003]).tolist()), tuple(F[:, 2].tolist()), .08, b - a, function=fn if kind == "indicator" else ""))
    m.lamps.append(L.Lamp(f"stop.{d}", "stop", tuple((at + F @ [0, .058, .003]).tolist()), tuple(F[:, 2].tolist()), .08, .09))


@drawn("drive")
def mid_drive(m, v):
    """What drives it: the frame, both axles, the exhaust behind the right post."""
    q = lines(v)
    R, k = q.R, min(q.R / .56, 1.0)
    b = min(q.inner - .02, q.half - .02)
    n = v.nose
    o = soft([(q.split, v.under + .05), (-R * .6, v.under + .05), (-R * .45, R * .55), (n - .02, R * .55), (n, R * .7), (n, 2 * R - .02), (n - .06, q.zf - .035), (-R - .02, q.zf - .035), (q.step1 - .2, q.zf - .035), (q.split, q.zf - .10)], [0, .05, .05, .03, .05, .05, .05, 0, 0, 0])
    m.two(slab("FRAME", "greypaint", o, SIDE, b - .035, b, .005))
    m.add(slab("FRAME WALL", "greypaint", rounded([(-R * .55, R * .6), (-R * .55, q.zf - .03), (-R * .60, q.zf - .03), (-R * .60, R * .6)], 0, 1), SIDE, -b + .03, b - .03, .003), rbox("FRAME", "chassis", (q.step1 - q.split + .2, 2 * b - .10, .40), ((q.step1 + q.split) / 2, 0, v.under + .28), .02, 1))
    if m.near:
        m.add(*(tube("HOSE", "hose", [(-R * .54, y, R + .20), (-R * .3, y, R + .22), (n - .10, y * .8, R + .10)], .010, 8, spline=4) for y in (-.12, -.07, -.02, .03, .08)))
    drive_axle(m, R, q.inner + .02, k)
    steer_axle(m, -q.wb, v.rear_r, max(v.clear * .98, .3), k)
    if m.near:
        stack(m, q.x0 - .10, -q.half + .02, q.zd - .15, v.top + .06, .040)


# --------------------------------------------------------------------------------------------- where the driver sits
def engine_front(m, v, q, ahead=.30):
    """The hood under the seat, sloping to the floor."""
    x, z, h = v.seat[0], q.zd, q.hw - .02
    o = soft([(q.hood0 + .006, q.zf - .02), (x + ahead + .06, q.zf - .02), (x + ahead + .01, z - .13), (x + ahead - .10, z - .010), (q.hood0 + .006, z - .004)], [0, 0, .10, .06, .01])
    b = meet(ext(o, SIDE, -3, 3, 0), ext(soft([(-h, q.zf - .1), (h, q.zf - .1), (h - .03, z), (-h + .03, z)], [0, 0, .06, .06]), FRONT, -9, 9, 0), .035)
    m.add(cast("HOOD", "blackpaint", b, .012, tol=1.6, even=1) if m.near else rbox("HOOD", "blackpaint", (x + ahead - q.hood0, 2 * h, z - q.zf), ((x + ahead + q.hood0) / 2, 0, (z + q.zf) / 2), 0, 0))
    if m.near:
        m.two(few(rbox("HOOD LATCH", "rubber", (.045, .020, .10), (x + .10, h + .004, z - .13), .008, 2)))


@drawn("cab")
def guard_place(m, v):
    """An open place on the hood under an overhead guard of thick bent tubes."""
    q = lines(v)
    open_place(m, v, q, hit(hull(v, q), (q.x0 + .02, q.half - .06, 4), (0, 0, -1))[0][2] if m.near else q.zs)


def open_place(m, v, q, zr):
    """``zr`` = what the rear posts stand on."""
    x, z = v.seat[0], q.zd
    top, h = v.top, q.half
    engine_front(m, v, q)
    L.guard(m, [(q.x1 - .02, q.zf - .01), (q.x1 - .06, q.zf + .35), (q.x1 - .32, top - .025)], [(q.x0 + .02, zr - .01), (q.x0 + .05, top - .40), (q.x0 + .17, top - .025)], h, top, .085, .070, 13, inset=.05, bend=.14)
    m.add(C.lean_(L.seat((x, 0, z - .006), 0, 1.0)))
    xw = x + .47
    m.add(L.wheel_column((xw, 0, z + .50), 0, .60))
    m.steer = ((xw, 0.0, z + .50), tuple(L.unit(-.5, 0, .866).tolist()))
    # the panel in front of the knees
    xp = q.x1 - .13
    o = soft([(xp, q.zf - .01), (xp - .05, q.zf - .01), (xp - .17, z + .28), (xp - .33, z + .36), (xp - .30, z + .42), (xp - .10, z + .34)], [0, 0, .10, .03, .03, .08])
    m.add(cast("COWL", "plastic", meet(ext(o, SIDE, -3, 3, 0), ext(rect(-h + .11, 0, h - .11, 4, .08, 6), FRONT, -9, 9, 0), .02), .012, tol=1.5, even=1) if m.near else slab("COWL", "plastic", o, SIDE, -h + .11, h - .11))
    if m.light:
        return
    m.add(C.lean_(L.pedals((xw + .19, -.02, q.zf + .012), 0)), C.lean_(L.armrest((x, 0, z - .006), 0)), L.screen((xp - .28, -.40, z + .56), (-1, .4, .2), .18, .12, (xp - .24, -.40, z + .36)))
    for i in range(3):
        m.add(tube("LEVER", "blackpaint", [(xp - .24, -.20 - i * .06, z + .34), (xp - .30, -.20 - i * .06, z + .50)], .007, 8), revolve("LEVER KNOB", "black", [(0, .022), (.012, .018), (.017, .004), (.012, -.012), (0, -.016)], 14, "z").moved(t=(xp - .305, -.20 - i * .06, z + .51)))
    if m.near:
        for s in L.BOTH:
            xm = q.x1 - .15
            C.mirror(m, (xm + .10, s * (h + .20), top - .62), (-1, -s * .3, 0), arm=[(xm - .035, s * (h - .05), top - .55), (xm + .11, s * (h + .20), top - .55), (xm + .115, s * (h + .20), top - .62)])
            L.grab(m, [(q.x1 - .145, s * (h + .000), q.zf + .62), (q.x1 - .10, s * (h + .05), q.zf + .64), (q.x1 - .24, s * (h + .035), q.zf + 1.10), (q.x1 - .28, s * (h - .015), q.zf + 1.08)], .012)
            head(m, "dipped.L" if s > 0 else "dipped.R", (q.x1 - .14, s * (h + .075), top - .30), s)


def cab_of(v) -> Cab:
    q = lines(v)
    return Cab(q.x0, q.x1 + .04, q.zf - .03, v.top, q.half, lean=.055, rake=.30, back=.07, bow=.10, round_=.18, sill=.40, front=.20, roof=.10, split=.36)


@drawn("cab")
def cab_place(m, v):
    """A closed cab on rubber feet: big doors, a curved windscreen, wipers."""
    closed_place(m, v, lines(v), cab_of(v))


def closed_place(m, v, q, o):
    f = C.shell(m, o)
    engine_front(m, v, q)
    x, z = v.seat[0], q.zd
    m.add(C.lean_(L.seat((x, 0, z - .006), 0, 1.0)))
    xw = x + .47
    m.add(L.wheel_column((xw, 0, z + .50), 0, .60))
    m.steer = ((xw, 0.0, z + .50), tuple(L.unit(-.5, 0, .866).tolist()))
    m.box(o.x0, o.x1 - .1, o.half, o.z0, o.z1)
    if m.light:
        return
    C.dash(m, o, z + .12)
    m.add(C.lean_(L.mat_of(x + .40, o.x1 - .16, -o.half + .12, o.half - .12, q.zf + .02)), C.lean_(L.pedals((xw + .19, -.02, q.zf + .03), 0)), C.lean_(L.armrest((x, 0, z - .006), 0)), L.screen((o.x1 - .36, -.40, z + .42), (-1, .45, .12), .20, .14, (o.x1 - .30, -.40, z + .10)))
    C.mirrors(m, o, f, reach=.22)
    if m.near:
        for s in L.BOTH:
            head(m, "dipped.L" if s > 0 else "dipped.R", (o.x1 - .16, s * (o.half + .10), o.z0 + .50), s)


def guard_mounts(v):
    q = lines(v)
    return {"roof_front": Mount((q.x1 - .32, 0.0, v.top + .002), half=q.half - .14), "roof_rear": Mount((q.x0 + .17, 0.0, v.top + .002), half=q.half - .14)}


def cab_mounts(v):
    o = cab_of(v)
    return {"roof_front": Mount((o.x1 - o.rake - .22, 0.0, v.top + .004), half=o.half - o.lean - .10), "roof_rear": Mount((o.x0 + o.back + .13, 0.0, v.top + .004), half=o.half - o.lean - .12)}


MODULES = (Body("mid_body", "Two steps up", mid, asks=ASKS), Weight("mid_weight", "Cast, round at the back", mid_weight, asks=ASKS), Drive("mid_diesel", "Diesel, exhaust standing up", mid_drive, asks=ASKS),
           Place("mid_guard", "Open, under a guard", guard_place, asks=ASKS, mounts=guard_mounts), Place("mid_cab", "Closed cab on the hood", cab_place, asks=ASKS, mounts=cab_mounts))
assert m_tail and rail and faired and math
