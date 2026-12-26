"""The old gas forklift (task 0891c), 1.5 to 3 t: square and boxy, a straight cast tail, folded steel sheet, a guard of square tube without glass, the
bottle lying across the counterweight, one lifting cylinder in the middle of the mast. Sizes: ``tasks/0891/REF-trucks-small.md``."""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

from ..machine_frame import Arm, Body, Drive, Mount, Place, Run, Shape
from . import _lift as L
from ._kit import Number
from ._lift import FLAT, FRONT, SIDE, TOP, K, against, ball_box, bolt, both, cast, circle, cross, drawn, ext, few, grown, hit, join, laid, less, letters, many, meet, rbox, rect, rod, rounded, shell, slab, soft, stuck, tube, turned, unit, wide   # noqa: F401
from .lift_mast import Way, height, stand, tall
from .runs import four
from .truck_small import axles, mast_scale, mast_wide, tilt_rams
from .truck_small_hidden import box, light_wheel, lighter, revolve, skin
from .truck_small_lift import ASKED, MOVES, joined_up, plain_tread, rim_of, tyre

ASKS = ("wheelbase", "width", "rear", "nose", "floor", "deck", "top", "under", "tyre_r", "tyre_w", "rear_r", "rear_w", "lifts", "seat", "clear", "face", "arm_wide")


def lines(v) -> SimpleNamespace:
    q = SimpleNamespace(x=v.rear, wb=v.wheelbase, y=v.width / 2 - .010, u=v.under, f=v.floor, d=v.deck, top=v.top, r1=v.tyre_r, w1=v.tyre_w, r2=v.rear_r, w2=v.rear_w)
    q.xs, q.ys = v.seat
    q.k = min(1.15, max(.78, (v.width - .30) / .85))
    q.ra = math.hypot(q.r2, q.w2 / 2) + .040
    q.xj = -q.wb + q.ra + .055                                # joint between hood and casting
    q.zt = q.d + .035                                         # the casting's top
    q.xr = q.xs + .230                                        # the hood's front
    q.xf = -(q.r1 + .070)
    q.xw = -.060 - .3 * (q.r1 - .29)                          # the cowl's front
    q.yh = q.y - .115                                         # the hood is narrower than the chassis
    q.zc = q.f + .13                                          # the chassis' side boxes
    q.yc, q.three = tilt_y(v), False
    return q


def tilt_y(v) -> float:
    return ears_y(v) - (.083 * mast_scale(v) + .022)


def ears_y(v) -> float:
    return mast_wide(v) / 2 - .040 * mast_scale(v)


# --------------------------------------------------------------------------------------------- the body
def weight_skin(q):
    x, y = q.x, q.y
    plan = soft([(x, -y + .13), (x + .13, -y), (q.xj + .5, -y), (q.xj + .5, y), (x + .13, y), (x, y - .13)], [.09, .09, 0, 0, .09, .09])
    lo = q.u + .075
    side = soft([(q.xj, lo), (x + .16, lo), (x + .012, lo + .14), (x, q.zt - .14), (x + .055, q.zt), (q.xj, q.zt)], [.012, .05, .06, .06, .03, .012])
    return plan, side


MOST, WHEEL = (68000, 16000, 850), (11600, 2700, 110)                    # triangles: the casting, the hood and a floor of chequer plate; tyres with blocks


@drawn("body", limits=MOST)
def body(m, v):
    q = lines(v)
    k = q.k
    # ---- the counterweight: one straight casting
    plan, side = weight_skin(q)
    c = q.r2 * .985
    a = q.ra
    ar = soft([(-q.wb - a, -.2), (-q.wb - a, c + a * .52), (-q.wb - a * .52, c + a * .98), (-q.wb + a * .52, c + a * .98), (-q.wb + a, c + a * .52), (-q.wb + a, -.2)], [0, .10, .10, .10, .10, 0])
    if m.light:
        m.add(shell("COUNTERWEIGHT", "body", [(plan, TOP, 0, 3), (side, SIDE, -1, 1)], 0, holes=[(ar, SIDE, v.clear, 1)], both_=True))
    else:
        w = meet(ext(plan, TOP, 0, 3, 0), ext(side, SIDE, -1, 1, 0), .024)
        w = less(w, ext(ar, SIDE, v.clear, 1.2, .012).both(), .010)
        w = less(w, ext(rect(-q.wb - a * .9, 0, q.xj + .1, 2 * q.r2 + .06, .03, 4), SIDE, -v.clear + .05, v.clear - .05, 0), .012)
        # the radiator's opening: a plain hole with bars cast in it
        z1, z0 = q.zt - .115, q.zt - .115 - .205 * k
        yb = .270 * k
        o = rect(-yb, z0, yb, z1, .022, 5)
        w = less(w, ext(o, FRONT, q.x - .2, q.x + .16, .010), .010)
        m.add(slab("RADIATOR", "dark", grown(o, .004), FRONT, q.x + .150, q.x + .162, 0))
        for i in range(5):
            z = z0 + (z1 - z0) * (i + .5) / 5
            m.add(slab("GRILLE BAR", "body", rounded([(q.x + .018, z - .013), (q.x + .024, z + .011), (q.x + .075, z + .017), (q.x + .070, z - .007)], .004, 3), SIDE, -yb - .012, yb + .012, .002))
        m.add([slab("GRILLE POST", "body", rect(q.x + .040, z0 - .01, q.x + .068, z1 + .01, .003, 2), SIDE, y - .008, y + .008, .002) for y in (-yb * .34, yb * .34)])
        # the tow pin in its pocket
        zp, b = (q.u + .075 + z0) / 2 + .02, .070 * k
        pocket = ext(rect(-b, zp - .062, b, zp + .062, .016, 4), FRONT, q.x - .2, q.x + .115, .008)
        w = less(w, pocket, .010)
        xp = q.x + .055
        w = less(w, rod((xp, 0, zp - .11), (xp, 0, zp + .11), .0155), .002)
        # the holes it was lifted by, cast all the way through the edge
        for y in (.30 * k,):
            w = less(w, rod((q.x + .17, y, q.zt - .10), (q.x + .17, y, q.zt + .1), .021).both(), .005)
        m.add(skin("COUNTERWEIGHT", "body", w, .0070, most=None if m.close else .00025))
        m.add(tube("TOW PIN", "worn", [(xp, 0, zp - .080), (xp, 0, zp + .085)], .0140, 16), tube("TOW PIN GRIP", "worn", K.bent([(xp, 0, zp + .080), (xp, 0, zp + .112), (xp - .052, 0, zp + .112), (xp - .058, 0, zp + .085)], .014), .0055, 8))
        h = K.meet(ext(plan, TOP, 0, 3, 0), ext(side, SIDE, -1, 1, 0), .024)
        t = "%d KG" % (round(v.lifts * 58) * 10)
        p, n = hit(h, (q.x - .4, -.33 * k, zp), (1, 0, 0))
        m.add(stuck([s.moved(t=(-wide(t, .030) / 2, 0, 0)) for s in letters(t, .030, "body", .26, .004)], h, against(p, n)))
        p, n = hit(h, (q.x - .4, 0, q.zt - .066), (1, 0, 0))
        L.badge(m, p, unit(n[0], 0, max(n[2], 0)), .044)
        scuffs(m, h, [((q.x - .4, y, z), (1, 0, 0), r, s) for y, z, r, s in ((-.40 * k, q.u + .235, .030, 1), (.44 * k, q.u + .225, .036, 2), (.20 * k, q.u + .215, .020, 3), (-.12 * k, q.u + .22, .024, 4), (.41 * k, zp + .10, .016, 5), (-.22 * k, z0 - .03, .012, 6))]
               + [((-q.wb - a + .02 + d, s * 1.2, z), (0, -s, 0), r, i) for s in (1, -1) for i, (d, z, r) in enumerate(((-.030, q.u + .16, .022), (-.055, q.u + .30, .013)))])
    lamps_rear(m, v, q)
    # ---- the exhaust under it
    if m.near:
        ye = min(.24, v.clear - .055)
        m.add(tube("EXHAUST", "castiron", K.bent([(-q.wb - .08, .10, q.u + .12), (q.x + .30, ye, q.u + .11), (q.x + .13, ye, q.u + .050), (q.x + .060, ye, q.u + .035)], .05), .0215, 18, spline=0))
        m.add(slab("EXHAUST", "dark", circle(0, 0, .0185, 18), FLAT, 0, .001, 0).moved(*against((q.x + .0595, ye, q.u + .035), (-1, 0, -.21))))
    # ---- the engine's hood: folded sheet, louvres, a latch; the seat stands on it
    hood = soft([(q.xj + .004, q.zc - .02), (q.xr, q.zc - .02), (q.xr, q.d - .055), (q.xr - .050, q.d), (q.xj + .004, q.d)], [.004, .004, .055, .055, .010])
    lou = []
    n = 6
    x0 = q.xj + .075
    for i in range(n):
        z = q.d - .085 - .028 * i
        lou.append((rect(x0, z, x0 + .19 * k, z + .010, .004, 3), SIDE, q.yh - .012, 1, .002, .002))
    if m.light:
        m.add(shell("HOOD", "body", [(hood, SIDE, -1, 1), (rect(-9, -q.yh, 9, q.yh, 0, 1), TOP, 0, 3)], .018))
    else:
        hd = meet(ext(hood, SIDE, -1, 1, 0), ext(rect(-9, -q.yh, 9, q.yh, 0, 1), TOP, 0, 3, 0), .018)
        for o, frame, a_, b_, r1, r2 in lou:
            hd = less(hd, ext(o, frame, a_, b_, r2).both(), r1)
        m.add(skin("HOOD", "body", hd, .0075, most=None if m.close else .00025))
    m.two(slab("CHASSIS SIDE", "body", rounded([(q.xj + .006, q.u + .07), (q.xf, q.u + .07), (q.xf, q.f - .16), (q.xr + .03, q.f - .16), (q.xr + .03, q.zc), (q.xj + .006, q.zc)], [.008, .02, .008, .02, .008, .008], 4), SIDE, q.yh - .10, q.y, .006 if m.near else 0))
    m.add(slab("FRAME", "chassis", rounded([(q.xf - .02, q.u + .05), (q.xf - .02, q.f - .05), (q.xj, q.f - .05), (q.xj, q.u + .05)], .01, 2), SIDE, -q.yh + .05, q.yh - .05, 0))
    if m.near:
        for s in L.BOTH:
            y = s * (q.yh + .0005)
            m.add(slab("LOUVRE", "dark", rect(x0 - .006, q.d - .085 - .028 * n + .02, x0 + .19 * k + .006, q.d - .068, .003, 1), SIDE, *sorted((s * (q.yh - .013), s * (q.yh - .011))), 0))
            m.add(L.seam((q.xj + .26 * k, y, q.zc), (q.xj + .26 * k, y, q.d - .02), (0, s, 0), .004))
            for x in (q.xj + .32 * k, q.xr - .10):                                       # the clips that hold the side sheet
                m.add(rbox("HOOD CLIP", "zinc", (.022, .010, .055), (x, s * (q.yh + .004), q.zc + .040), .003, 1), few(tube("HOOD CLIP", "zinc", [(x - .012, s * (q.yh + .012), q.zc + .058), (x + .012, s * (q.yh + .012), q.zc + .058)], .0035, 8)))
        m.add(K.hinge((q.xj + .030, .20, q.d + .001), (0, 1, 0), (0, 0, 1), .08, .007, .028), K.hinge((q.xj + .030, -.20, q.d + .001), (0, 1, 0), (0, 0, 1), .08, .007, .028))
        # the tanks' fillers in the chassis' sides
        m.add(turned("FILLER CAP", "blackpaint", [(0, .026), (.024, .026), (.030, .020), (.030, .0), (0, .0)], 28).moved(L.UP, (q.xj + .13, q.y - .055, q.zc)), few(rbox("FILLER GRIP", "blackpaint", (.052, .010, .010), (q.xj + .13, q.y - .055, q.zc + .030), .003, 1)))
        name = "FR %d" % round(v.lifts * 10)
        x0, x1, z0, z1 = q.xj + .055, q.xr - .005, q.u + .165, q.zc - .070                          # the tank's plate, screwed on
        xm = (x0 + x1) / 2
        hh = .085 * k
        for s in L.BOTH:
            m.add(slab("TANK PLATE", "body", rect(x0, z0, x1, z1, .018, 4), SIDE, *sorted((s * (q.y - .004), s * (q.y + .0035))), .0025))
            m.add(few([p for i, x in enumerate((x0 + .022, xm, x1 - .022)) for z in (z0 + .022, z1 - .022) for p in bolt((x, s * (q.y + .0035), z), (0, s, 0), .0075)]))
            m.add([laid(p.moved(t=(-wide(name, hh) / 2, -hh / 2, 0)), against((xm, s * (q.y + .0035), (z0 + z1) / 2 + .01), (0, s, 0))) for p in letters(name, hh, "white", .20, .0010)])
            m.add(few([laid(p, against((q.xj + .10, s * q.y, q.zc - .036), (0, s, 0))) for p in L.sticker("warn", .040)]))
            m.add(L.seam((q.xj + .012, s * q.y, q.u + .118), (q.xf - .008, s * q.y, q.u + .118), (0, s, 0), .0035))          # the frame's rail under it
        flat = plane_y(q.y)
        scuffs(m, flat, [((x, s * 1.2, z), (0, -s, 0), r, i) for s in (1, -1) for i, (x, z, r) in enumerate(((q.xf - .03, q.u + .11, .020), (q.xf - .055, q.f - .175, .015), ((q.xj + q.xf) / 2, q.u + .085, .026), (q.xr + .025, q.zc - .02, .012)))])
    # ---- step, floor plates
    m.two(rbox("STEP", "blackpaint", (q.xf - q.xr - .05, .115, .010), ((q.xf + q.xr) / 2 + .01, q.y - .055, q.f - .155), .002, 1 if m.near else 0))
    if m.close:
        xs, ys = np.arange(q.xr + .055, q.xf - .02, .030), (q.y - .090, q.y - .058, q.y - .026)
        m.two(K.joined([rbox("STEP GRIP", "worn", (.020, .005, .003), (0, 0, 0), 0, 0).moved(L.turn_z(45 if (i + j) % 2 else -45), (x, y, q.f - .149)) for i, x in enumerate(xs) for j, y in enumerate(ys)]))
    x1 = q.xw - .030
    m.add(slab("FLOOR", "blackpaint", rounded([(x1, -q.yh), (x1, q.yh), (q.xr + .004, q.yh), (q.xr + .004, -q.yh)], .006, 2), TOP, q.f - .010, q.f, .002))
    if m.close:                                                                          # chequer plate: bars across one another
        xs, ys = np.arange(q.xr + .03, x1 - .015, .040), np.arange(-q.yh + .03, q.yh - .02, .040)
        m.add(K.joined([rbox("FLOOR GRIP", "worn", (.020, .0045, .0022), (0, 0, 0), 0, 0).moved(L.turn_z(45 if (i + j) % 2 else -45), (x, y, q.f + .0008)) for i, x in enumerate(xs) for j, y in enumerate(ys)]))
        m.add([bolt((x, s * (q.yh - .02), q.f), (0, 0, 1), .009) for s in L.BOTH for x in (q.xr + .05, x1 - .03)])
    front(m, v, q)
    lighter(m, [])
    m.box(q.x + .02, q.xr, q.y, q.u + .08, q.d), m.box(q.xr, q.xf, q.y, q.u + .08, q.f - .16), m.box(q.xf, max(v.nose, 0), q.yc - .05, q.u + .1, q.f)


def plane_y(y):
    return K.Sd(lambda P: np.abs(P[:, 1]) - y, [-9, -y, -9], [9, y, 9])


def scuffs(m, h, rows):
    """Places where the paint is gone, down to dark iron: a spot with smaller ones round it and a scratch or two."""
    if not m.close:
        return
    for at, to, r, seed in rows:
        g = np.random.default_rng(int(seed) + 17)
        for j in range(5):
            size, off = (r, np.zeros(2)) if j == 0 else (r * g.uniform(.15, .38), g.uniform(-2.4, 2.4, 2) * r * [1, .5])
            n = 10
            a = np.linspace(0, 2 * math.pi, n, endpoint=False)
            flat_ = g.uniform(.10, .18) if j > 2 else g.uniform(.35, .7)
            o = np.stack([np.cos(a) * size * (2.4 if j > 2 else 1), np.sin(a) * size * flat_ * (2 if j > 2 else 1)], 1) * g.uniform(.62, 1.35, (n, 1)) + off
            p, d = hit(h, at, to)
            if not np.isfinite(p).all() or np.linalg.norm(p - np.asarray(at)) > 1.5:
                continue
            m.add(stuck([slab("SCUFF", "castiron", K._ccw(o), FLAT, 0, .0005, 0)], h, against(p, d)))


def lamps_rear(m, v, q):
    """Round lamps on the casting's back."""
    z = q.zt - .175
    for s, t, fn in ((1, "L", "left"), (-1, "R", "right")):
        for dz, nm, kind, mat in ((.040, "tail", "tail", "lens_red"), (-.044, "turn_rear", "indicator", "lens_amber")):
            at = np.array([q.x - .001, s * .375 * q.k, z + dz])
            F = against(at, (-1, 0, 0))
            m.add(laid(revolve("REAR LAMP", "blackpaint", [(0, .012), (.033, .012), (.036, .008), (.036, -.01), (0, -.01)], 28 if m.close else 14 if m.near else 7, "z"), F))
            m.add(L.tagged(laid(revolve("REAR LAMP", mat, [(0, .024), (.014, .023), (.026, .018), (.030, .011), (0, .011)], 28 if m.close else 14 if m.near else 7, "z"), F), f"{nm}.{t}", "face"))
            m.lamps.append(L.Lamp(f"{nm}.{t}", kind, tuple((at - [.024, 0, 0]).tolist()), (-1.0, 0, 0), .056, .056, function=fn if kind == "indicator" else ""))


def front(m, v, q):
    """The cowl with its sheet folded back, the fenders of flat plate, the frame that carries the mast."""
    axles(m, v, q, ears_y(v), .044)
    k = q.k
    n = v.nose
    yi = q.yc - .055 * mast_scale(v)
    m.add(slab("FRONT FRAME", "chassis", rounded([(n, q.f - .18), (n, q.f - .025), (q.xf - .03, q.f - .015), (q.xf - .03, q.u + .05), (-.09, q.r1)], .012, 2), SIDE, -yi, yi, .005 if m.near else 0))
    zc = q.f + .46                                                                       # the cowl's upper edge
    o = soft([(q.xw, q.f - .02), (q.xw, zc - .035), (q.xw - .035, zc), (q.xw - .105, zc - .012), (q.xw - .150, zc - .110), (q.xw - .115, zc - .125), (q.xw - .03, q.f + .20), (q.xw - .03, q.f - .02)], [.004, .03, .03, .02, .012, .008, .02, .004])
    m.add(shell("COWL", "body", [(o, SIDE, -q.yh, q.yh)], .010) if m.light else skin("COWL", "body", ext(o, SIDE, -q.yh, q.yh, .010), .006 if m.close else .005, most=None if m.close else .00015))
    m.two(slab("COWL CHEEK", "body", rounded([(q.xw + .001, q.f - .02), (q.xw + .001, zc - .02), (q.xw - .03, zc + .003), (q.xw - .108, zc - .010), (q.xw - .154, zc - .114), (q.xw - .13, q.f + .10), (q.xw - .13, q.f - .02)], [.004, .02, .02, .02, .012, .06, .004], 4), SIDE, q.yh - .006, q.yh + .004, .002 if m.near else 0))
    if m.near:                                                                           # instruments: gauges and a plate, looking up at the driver
        F, at = against((q.xw - .1300, 0, zc - .062), unit(-.90, 0, .43))
        put = lambda p, y: laid(p.moved(t=(-y, 0, 0)), (F, at))                              # noqa: E731
        m.add(put(slab("DASH PLATE", "blackpaint", rect(-.155, -.040, .155, .040, .006, 3), FLAT, -.002, .0016, .001), -.14))
        for y in (-.24, -.14, -.05):
            m.add(put(revolve("GAUGE", "zinc", [(.027, .006), (.031, .006), (.033, .0), (.027, .0)], 28, "z"), y), put(slab("GAUGE", "white", circle(0, 0, .027, 24), FLAT, 0, .003, 0), y), few(put(slab("GAUGE", "gasred", [(-.0015, -.006), (.0015, -.006), (.0008, .020), (-.0008, .020)], FLAT, .003, .0036, 0), y)))
        m.add(put(revolve("KEY SWITCH", "zinc", [(0, .010), (.010, .010), (.012, .006), (.012, 0), (0, 0)], 18, "z"), .035))
    # ---- fenders: bent plate with an edge turned down
    c, R = q.r1 * .985, q.r1 + .055
    p = np.array([(R * .80, c + R * .48), (R * .50, c + R * .90), (-R * .42, c + R * .94), (-R * .98, c + R * .42), (q.xf + .006, c - .03), (q.xf + .006, q.f - .16)])
    t = .005
    way = rounded(np.concatenate([p, p[::-1] + [[-.0055, -.0045], [-.002, -.0055], [.0025, -.0055], [.0055, -.003], [.0055, 0], [.0055, 0]][::-1]]), [0, .05, .05, .04, .02, 0, 0, .02, .04, .05, .05, 0], 4)
    y0, y1 = q.y - q.w1 - .03, q.y + .012
    m.two(slab("FENDER", "body", way, SIDE, y0, y1, .0015 if m.near else 0))
    if m.near:
        m.two(slab("FENDER EDGE", "body", rounded(np.concatenate([p, p[::-1] + np.array([(-.020, -.016), (-.008, -.024), (.010, -.024), (.022, -.012), (.022, .0), (.022, 0)])[::-1]]), [0, .05, .05, .04, .02, 0, 0, .02, .03, .04, .04, 0], 4), SIDE, y1 - .005, y1, .001))
    assert t and k


# --------------------------------------------------------------------------------------------- the driver's place
def posts(q):
    h = q.top - q.f
    return [(q.xw - .050, q.f + .02), (q.xw - .058, q.f + .46), (q.xw - .058 - .125 * h, q.top - .03)], [(q.xj - .030, q.zt), (q.xj - .030 + .030, q.zt + .30), (q.xj + .150, q.top - .03)]


@drawn("cab")
def guard(m, v):
    q = lines(v)
    f, r = posts(q)
    w = q.yh + .046
    # square tube, straight, welded; bars along the truck
    a, b = .050, .050
    xf, xr = f[-1][0], r[-1][0]
    for P in (f, r):
        for s in L.BOTH:
            m.add(L.post("GUARD POST", "blackpaint", [(x, s * (w - b / 2), z) for x, z in P], a, b, (1, 0, .2), .005, .05))
    z = q.top - .025
    for x in (xf, xr):
        m.add(rbox("GUARD FRAME", "blackpaint", (a, 2 * w + (.004 if x == xf else 0), .050), (x, 0, z), .005, 1 if m.near else 0))
    m.two(rbox("GUARD FRAME", "blackpaint", (xf - xr, b, .050), ((xf + xr) / 2, w - b / 2, z), .005, 1 if m.near else 0))
    n = 9 if m.near else 4
    for y in np.linspace(-w + b, w - b, n + 2)[1:-1]:
        m.add(rbox("GUARD BAR", "blackpaint", (xf - xr - .03, .010, .036), ((xf + xr) / 2, y, z), .002, 1 if m.near else 0))
    if m.near:
        for s in L.BOTH:                                                                 # weld beads and feet with bolts
            for x in (xf, xr):
                m.add(tube("WELD", "blackpaint", [(x - .025, s * (w - b), z - .026), (x + .025, s * (w - b), z - .026)], .004, 8))
            for (x, zz), l in ((r[0], .13),):
                m.add(rbox("GUARD FOOT", "blackpaint", (l, .085, .012), (x, s * (w - b / 2 - .008), zz + .006), .003, 1), [bolt((x + d, s * (w - b / 2 - .030), zz + .012), (0, 0, 1), .015) for d in (-.048, .048)])
            m.add([bolt((f[0][0], s * (w + .000), q.f + zz), (0, s, 0), .013) for zz in (.09, .19)])
    seat(m, v, q)
    controls(m, v, q)
    # ---- round headlamps on the posts, a horn below
    zl = q.top - .42
    xl = float(np.interp(zl, [f[1][1], f[2][1]], [f[1][0], f[2][0]]))
    for s, t in ((1, "L"), (-1, "R")):
        at = np.array([xl + .085, s * (w + .010), zl])
        F = against(at, (1, 0, -.10))
        N = 36 if m.close else 18 if m.near else 7
        m.add(laid(revolve("HEADLAMP", "blackpaint", [(0, -.070), (.030, -.066), (.056, -.046), (.070, -.012), (.072, .004), (.066, .008), (0, .008)], N, "z"), F))
        m.add(laid(revolve("HEADLAMP RIM", "chrome", [(.060, .006), (.066, .013), (.073, .010), (.074, .000), (.066, .000)], N, "z", closed=True), F)) if m.near else None
        m.add(L.tagged(laid(revolve("HEADLAMP LENS", "lens_glass", [(0, .018), (.030, .016), (.050, .012), (.062, .007), (0, .007)], N, "z"), F), f"dipped.{t}", "face"))
        m.lamps.append(L.Lamp(f"dipped.{t}", "dipped", tuple((at + F[0][:, 2] * .019).tolist()), tuple(F[0][:, 2].tolist()), .12, .12))
        m.add(tube("LAMP ARM", "blackpaint", K.bent([(xl, s * (w - .02), zl - .070), (xl + .055, s * (w + .010), zl - .105), (xl + .055, s * (w + .010), zl - .050)], .02), .009, 10))
        b_ = np.array([xl + .010, s * (w + .012), zl - .19])
        l_ = f"turn.{t}"
        m.add(rbox("FRONT INDICATOR", "blackpaint", (.045, .050, .050), b_, .008, 2 if m.near else 0), L.tagged(turned("FRONT INDICATOR", "lens_amber", [(0, .016), (.014, .014), (.020, .0), (0, 0)], 20 if m.near else 7).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), b_ + [.021, 0, 0]), l_, "face"))
        m.lamps.append(L.Lamp(l_, "indicator", tuple((b_ + [.038, 0, 0]).tolist()), (1.0, 0, 0), .040, .040, function="left" if s > 0 else "right"))
    if m.near:
        m.two(tube("GRAB HANDLE", "worn", K.bent([(r[1][0] + .012, w - .012, r[1][1] + .05), (r[1][0] + .055, w + .012, r[1][1] + .06), (r[1][0] + .095, w + .012, r[1][1] + .42), (r[1][0] + .065, w - .012, r[1][1] + .43)], .03), .010, 12))
        m.add(rbox("DATA PLATE", "alu", (.0012, .15, .09), (q.xw - .037, -.02, q.f + .27), .0004, 1))
    m.box(xr, xf, w, q.top - .06, q.top - .01)
    for s in L.BOTH:
        for P in (f, r):
            m.box((P[1][0] + P[2][0]) / 2 - .03, (P[1][0] + P[2][0]) / 2 + .03, .025, P[0][1], q.top - .03, s * (w - .025))
    m.box(q.xs - .25, q.xs + .22, .23, q.d, q.d + .28)
    lighter(m, [box(q.xj, q.xs, -q.y + .06, q.y - .06, q.f, q.d - .012)])


def seat(m, v, q):
    """A flat pan on a plain frame, a cushion with piping, a low back."""
    x, y, z = q.xs, q.ys, q.d
    if m.light:
        m.add(rbox("SEAT", "vinyl", (.44, .46, .11), (x, y, z + .10), 0, 0), rbox("SEAT", "vinyl", (.08, .44, .32), (x - .245, y, z + .33), 0, 0))
        return
    m.add([rbox("SEAT RUNNER", "zinc", (.40, .030, .022), (x, y + s * .17, z + .011), .003, 1) for s in L.BOTH], slab("SEAT PAN", "blackpaint", rounded([(x + .215, y - .225), (x + .215, y + .225), (x - .235, y + .225), (x - .235, y - .225)], .04, 5), TOP, z + .024, z + .056, .006))
    c = meet(ext(soft([(x + .225, z + .050), (x + .232, z + .120), (x + .190, z + .146), (x - .215, z + .134), (x - .235, z + .050)], [.015, .035, .04, .03, .015]), SIDE, -2, 2, 0), ext(soft([(x + .235, y - .235), (x + .235, y + .235), (x - .24, y + .235), (x - .24, y - .235)], .055), TOP, 0, 9, 0), .030)
    dent = lambda P: -.006 * np.cos(np.clip((P[:, 1] - y) / .118 * math.pi, -99, 99)) ** 8 * K.ease((.20 - np.abs(P[:, 0] - x)) / .05) * K.ease((.205 - np.abs(P[:, 1] - y)) / .04)       # noqa: E731 – sewn in stripes
    m.add(skin("SEAT CUSHION", "vinyl", K.Sd(lambda P: c.f(P - np.stack([0 * P[:, 0], 0 * P[:, 0], dent(P)], 1)), c.lo, c.hi), .007))
    b = meet(ext(soft([(x - .190, z + .175), (x - .225, z + .455), (x - .245, z + .480), (x - .285, z + .470), (x - .262, z + .175)], [.02, .03, .02, .03, .02]), SIDE, -2, 2, 0), ext(soft([(y - .225, z + .165), (y + .225, z + .165), (y + .205, z + .485), (y - .205, z + .485)], [.05, .05, .09, .09]), FRONT, -9, 9, 0), .028)
    m.add(skin("SEAT BACK", "vinyl", b, .007))
    m.add([tube("SEAT FRAME", "blackpaint", K.bent([(x - .19, y + s * .15, z + .036), (x - .255, y + s * .15, z + .040), (x - .278, y + s * .15, z + .24), (x - .292, y + s * .15, z + .40)], .04), .011, 12) for s in L.BOTH])
    m.add(few([rbox("BELT BUCKLE", "blackpaint", (.045, .012, .070), (x - .13, y - .248, z + .12), .004, 1), rbox("BELT BUCKLE", "gasred", (.020, .008, .014), (x - .13, y - .255, z + .14), .002, 1), rbox("SEAT BELT", "seal", (.046, .003, .30), (x - .15, y + .240, z + .11), .001, 1).moved(np.eye(3), (0, 0, 0))]))


def controls(m, v, q):
    """A big thin wheel on a long upright column, three levers with balls beside it, pedals, the hand brake."""
    y = q.ys
    c = np.array([q.xs + .440, y, q.d + .355])
    t = unit(-.27, 0, .963)
    R1 = np.stack([unit(*np.cross([0, 1.0, 0], t)), [0, 1.0, 0], t], 1)
    n = 44 if m.close else 20 if m.near else 9
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    m.add(tube("STEERING WHEEL", "gloss", np.stack([.190 * np.cos(a), .190 * np.sin(a), 0 * a], 1), .0115, 10 if m.close else 6, closed=True, node="steer").moved(R1, c))
    foot = (q.xw - .075, y, q.f)
    m.add(tube("COLUMN", "blackpaint", [c - t * .025, foot], .021, 16 if m.close else 6))
    if m.light:
        return
    for g in (90, 210, 330):
        p = np.array([math.cos(math.radians(g)), math.sin(math.radians(g)), 0])
        m.add(tube("STEERING WHEEL", "chrome", [p * .03 + [0, 0, -.022], p * .10 + [0, 0, -.018], p * .184], .0055, 10).moved(R1, c))
    m.add(revolve("STEERING WHEEL", "gloss", [(0, .004), (.030, .003), (.040, -.006), (.036, -.030), (0, -.030)], 28, "z").moved(R1, c), revolve("STEERING KNOB", "gloss", [(0, .058), (.012, .056), (.020, .047), (.020, .036), (.010, .020), (.010, 0), (0, 0)], 20, "z").moved(t=(.02, .186, .008)).moved(R1, c),
          rbox("COLUMN CLAMP", "blackpaint", (.06, .09, .05), (q.xw - .115, y, q.f + .37), .006, 1))
    for k in range(3):                                                                   # levers rise from the cowl
        yy = y - .245 - .050 * k
        b = np.array([q.xw - .085, yy, q.f + .455])
        e = b + [-.085 - .008 * k, 0, .215]
        m.add(tube("LEVER", "chrome", [b, b + [-.012, 0, .07], e], .0055, 10), revolve("LEVER", "gloss", [(0, .036), (.011, .033), (.0175, .022), (.0175, .014), (.010, .003), (0, 0)], 20, "z").moved(t=e - [0, 0, .008]), revolve("LEVER BOOT", "rubber", [(0, .020), (.012, .018), (.022, .006), (.024, 0), (0, 0)], 18, "z").moved(t=b + [0, 0, -.004]))
    hb = np.array([q.xw - .105, y + .235, q.f + .36])
    m.add(tube("HAND BRAKE", "blackpaint", [(q.xw - .06, y + .235, q.f + .08), hb, hb + [-.050, 0, .115]], .008, 10), tube("HAND BRAKE", "gloss", [hb + [-.030, 0, .070], hb + [-.058, 0, .135]], .0125, 12))
    for yy, w_ in ((.105, .060), (-.02, .080), (-.13, .075)):
        F = np.stack([unit(-.70, 0, -.71), [0, 1.0, 0], unit(-.71, 0, .70)], 1)
        p = (q.xw - .175, y + yy, q.f + .095)
        m.add(slab("PEDAL", "rubber", rounded([(-.045, -w_ / 2), (.045, -w_ / 2), (.045, w_ / 2), (-.045, w_ / 2)], .008, 3), FLAT, 0, .010, .003).moved(F, p), few([rbox("PEDAL RIB", "rubber", (.005, w_ * .85, .003), (d, 0, .011), .001, 1).moved(F, p) for d in (-.03, -.015, 0, .015, .03)]),
              tube("PEDAL ARM", "blackpaint", [np.array(p) + [.01, 0, -.004], (q.xw - .06, y + yy, q.f + .19)], .007, 8))


def mounts(v) -> dict:
    q = lines(v)
    f, r = posts(q)
    w = q.yh + .046
    return {"roof_front": Mount((f[-1][0], 0, v.top - .001), (0, 0, 1), w - .06), "roof_rear": Mount((r[-1][0], 0, v.top - .001), (0, 0, 1), w - .06), "post_rear": Mount(((r[1][0] + r[2][0]) / 2 - .01, w, (r[1][1] + r[2][1]) / 2), (0, 1, 0), .14),
            "post_l": Mount((f[1][0] - .02, w, f[1][1] + .18), (0, 1, 0), .12), "post_r": Mount((f[1][0] - .02, -w, f[1][1] + .18), (0, -1, 0), .12)}


# --------------------------------------------------------------------------------------------- wheels, mast, bottle
BLOCK = [[(-.20, 1.005), (-.24, .62), (.16, .56), (.24, 1.005)], [(.24, .50), (.30, .10), (.70, .04), (.66, .44)]]


@drawn("wheel", limits=WHEEL)
def wheel(m, v):
    """A tyre with plain blocks on a painted split rim: a ring bolted on the disc, round holes in it."""
    R, W, rim = v.tyre_r, v.tyre_w, rim_of(v)
    b, k, f = W / 2, rim / .205, v.driven
    if m.light:
        light_wheel(m, R, W, rim, b * (.50 if f else .34), "white")
        return
    n = 22 if R > .28 else 18
    bl = BLOCK + [[(u + .5, -y) for u, y in o[::-1]] for o in BLOCK]
    m.add(tyre(m, R, W, rim, bl, n, .013, .075, .03, 44))
    face = b * (.50 if f else .34)
    N = 40 if m.close else 52
    X = lambda P: [(r * k, y) for r, y in P]                                                       # noqa: E731
    mat = "white"
    m.add(turned("RIM", mat, X([(.140, face - .010), (.166, face + .006), (.186, face + .008), (.190, b * .76), (.206, b * .85), (.213, b * .85), (.213, b * .80), (.202, b * .74), (.196, b * .70), (.194, -b * .8), (.170, -b * .8), (.170, face - .03), (.140, face - .022)]), N, 12))
    m.add(turned("RIM RING", mat, X([(.150, face + .010), (.184, face + .012), (.187, face + .004), (.187, face - .004), (.150, face - .004)]), N, 25))
    m.add(turned("DISC", mat, X([(0, face - .014), (.100, face - .014), (.112, face - .004), (.156, face - .004), (.156, face - .03), (0, face - .03)]), N, 20))
    m.add(turned("HUB", "castiron", X([(0, face + (.040 if f else .055)), (.046, face + (.040 if f else .055)), (.056, face + (.032 if f else .046)), (.062, face), (.078, face - .008), (.078, face - .02), (0, face - .02)]), 36))
    e = max(.75, k)
    nut = lambda s: revolve("WHEEL NUT", "zinc", [(0, .016 * s), (.011 * s, .016 * s), (.014 * s, .012 * s), (.014 * s, 0)], 6, "y", 20)                  # noqa: E731
    m.add(K.around([nut(e).moved(t=(.098 * k, face - .014, 0))], 5), few(K.around([nut(.66 * e).moved(t=(.168 * k, face + .011, 0))], 10, .1)), few(K.around([revolve("RIM HOLE", "dark", [(0, .0006), (.013 * k, .0006), (.013 * k, 0)], 16).moved(t=(.132 * k, face - .0038, 0))], 5, .3)))
    lighter(m, least=60)
    plain_tread(m)


def way(v) -> Way:
    s = mast_scale(v)
    deep = .125 * s
    fx, _y, fz, mz, cr = tilt_rams(v, .125)
    return Way(2, "small", v.height or 3.0, s, deep, .058 * s ** .7, mast_wide(v), min(v.width - .05, .90 + .07 * v.lifts), tilt=(0.0, v.tyre_r * .985), cylinders=(fx, round(tilt_y(v), 4), fz, mz, cr), ears=round(ears_y(v), 4), middle=True, side=False)


def work(v):
    lift, bad = v.height, []
    if lift is None:
        lift = max(2.0, min(4.5, tall(v, 2, "small", mast_scale(v))))
    return {"height": round(float(lift), 3)}, bad


def rig(v, base):
    o = way(v)
    r = stand(v, base, o)
    joined_up(v, r, o)
    r.moves = [L_MOVE(v), MOVE_TILT]
    return r


def L_MOVE(v):
    from ..machine_arm import Move
    return Move("lift", "Forks at", 0.0, v.height or 3.0, "m", .01, .08)


def _tilt():
    from ..machine_arm import Move
    return Move("tilt", "Mast tilted back", -6.0, 9.0, "°", .5)


MOVE_TILT = _tilt()


@drawn("drive")
def gas(m, v):
    """The bottle lies across the casting in two saddles, held by two bands."""
    from .truck_small_lift import bottle
    bottle(m, v.bottle, mat="galv")


ROWS = ("wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w", "steer")
MODULES = (
    Body("truck_old_body", "Old forklift, square", body, budget=MOST, asks=ASKS), Place("truck_old_guard", "Roof guard of square tube", guard, asks=ASKS, mounts=mounts, gives=("roof",)),
    Shape("truck_old_wheel", "Old forklift's wheel", wheel, budget=WHEEL, asks=("tyre_r", "tyre_w", "tyre", "driven")), Run("truck_old_four", "Four wheels, old rims", None, asks=ROWS, wheels=four, steers=("rear",), angle={"rear": 62.0}, wheel="truck_old_wheel", second="truck_old_wheel", beam=False),
    Arm("truck_old_mast", "Mast with one cylinder in the middle", None, asks=ASKED, work=work, rig=rig, moves=(MOVES[0], MOVE_TILT), high=lambda v: height(way(v)), wide=.50, gives=("lifts_forks",),
        stands={"half": {"lift": .5}, "up": {"lift": 1.0}}, fields=(Number("height", "Lifts to", 2.0, 4.5, .05),)),
    Drive("truck_old_gas", "Gas", gas, asks=("bottle",), gives=("engine", "bottle")))
