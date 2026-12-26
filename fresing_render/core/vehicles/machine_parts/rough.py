"""The forklift for rough ground, 2.5 – 5 t (task 0891c, group B): big lugged tyres in front, smaller steered ones on an axle that swings, a slim cab or a
canopy between the front wheels, a round hood falling to the back. Sizes: ``tasks/0891/REF-trucks-big.md``."""
from __future__ import annotations

from types import SimpleNamespace as NS

import numpy as np

from ..machine_frame import Body, Drive, Mount, Place, Weight
from . import _lift as L
from . import truck_big_mid as MID
from ._lift import FLAT, FRONT, SIDE, TOP, K, cast, drawn, ext, few, grown, less, meet, rbox, rect, revolve, rod, rounded, slab, soft, tube, turned
from .truck_big import ASKS as BIG
from .truck_big import drive_axle, eye, grip_plate, head, m_tail, name_on, spots, stack, steer_axle, tread
from .truck_big_cab import Cab, hit, skin

ASKS = BIG


def lines(v) -> NS:
    R, W, wb = v.tyre_r, v.width / 2, v.wheelbase
    q = NS(R=R, W=W, wb=wb, r=v.rear_r, tail=v.rear, zf=v.floor, zd=v.deck, sill=v.under + .02, inner=W - v.tyre_w - .035)
    q.half = v.room[1] / 2 - .004                                     # the cab stands between the front wheels
    q.hw = q.half - .05
    q.x1, q.x0 = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2
    q.hood0 = v.seat[0] - .26
    q.box0, q.box1 = -R - .09, -wb + v.rear_r + .20                    # the steps and the tank between the wheels
    q.out = W - .10
    return q


@drawn("body")
def body(m, v):
    q = lines(v)
    f = hood_body(q)
    # ---- the hood: one round shape, open at the back for the cooler, the slots in its sides
    b = f
    if m.near:
        b = less(b, meet(f.grown(-.045), ext(rect(q.tail + .12, -1, 2, 4, .06, 4), SIDE, -3, 3, 0), .01), .01)
        b = less(b, ext(rear_hole(q), FRONT, q.tail - 1, q.tail + .30, .01), .018)
        for o in louvre(q):
            b = less(b, ext(o, SIDE, .2, 2, .003).both(), .004)
    m.add(cast("HOOD", "body", b, .010, tol=1.2, even=1.6) if m.near else cast("HOOD", "body", b, .03))
    if m.near:
        lou = np.concatenate(louvre(q))
        lo, hi = lou.min(0) - .012, lou.max(0) + .012
        for s in L.BOTH:
            m.add(slab("VENT", "dark", rect(lo[0], lo[1], hi[0], hi[1], .01, 2), SIDE, *sorted((s * (q.half - .042), s * (q.half - .036))), 0))
            m.add(L.seam((q.hood0 - .34, s * (q.half + .0004), q.sill + .42), (q.hood0 - .34, s * (q.half + .0004), q.zd - .10), (0, s, 0)))
            for x in (q.hood0 - .10, q.hood0 - .62):
                p, n = hit(f, (x, s * 2, q.zd - .20), (0, -s, 0))
                m.add(few(rbox("HOOD LATCH", "rubber", (.040, .020, .095), p + n * .006, .007, 2)))
        grille(m, q)
        # the air filter's pot on the hood
        x, y = q.hood0 - .22, -q.half * .45
        z = hit(f, (x, y, 4), (0, 0, -1))[0][2]
        m.add(revolve("AIR FILTER", "plastic", [(0, .27), (.060, .27), (.105, .245), (.112, .225), (.112, .175), (.100, .165), (.060, .160), (.055, .14), (.055, .02), (.068, .012), (.068, -.01), (0, -.01)], 36 if m.close else 18, "z").moved(t=(x, y, z)))
        m.add(few(revolve("FILTER CLAMP", "zinc", [(.0555, .10), (.060, .10), (.060, .115), (.0555, .115)], 24, "z").moved(t=(x, y, z))))
    # ---- the tank with its steps, on both sides between the wheels
    for s in L.BOTH:
        a, e = sorted((s * (q.half - .06), s * q.out))
        x0, x1 = q.box1, q.box0
        xs = x1 - .42                                                 # in front of this the steps, behind it the box
        o = soft([(x0 + .10, q.sill + .03), (xs, q.sill + .03), (xs, q.zf - .12), (xs - .05, q.zf - .06), (x0, q.zf - .06), (x0, q.sill + .20)], [.10, .02, .03, .04, .05, .06])
        m.add(slab("TANK" if s > 0 else "BOX", "body", o, SIDE, a, e, .025))
        y = q.half - .05
        tread(m, xs + .010, x1 - .010, y, q.out + .02, q.sill + .13, s)
        tread(m, xs + .010, x1 - .010, y, q.out - .09, q.sill + .13 + (q.zf - q.sill - .13) * .5, s)
        for x in (xs + .004, x1 - .004):
            k = np.asarray(rounded([(y - .02, q.sill + .03), (q.out + .02, q.sill + .03), (q.out + .02, q.sill + .16), (q.out - .20, q.zf - .05), (y - .02, q.zf - .05)], .03, 4)) * [s, 1]
            m.add(slab("STEP SIDE", "blackpaint", k, FRONT, x - .004, x + .004, .002))
        if m.near:
            w = max(xs - x0 - .16, .12)
            m.add(L.cover("BOX LID", "body", rounded([(x0 + .09, q.sill + .14), (x0 + .09 + w, q.sill + .14), (x0 + .09 + w, q.zf - .15), (x0 + .05, q.zf - .15)], .03, 4), s * q.out, s, .006))
            m.add([L.laid(p, L.against((x0 + .05 + w * .5, s * (q.out + .0065), q.zf - .22), (0, s, 0))) for p in L.sticker("warn", .05)])
            if s > 0:
                m.add(revolve("FILLER CAP", "plastic", [(0, .042), (.034, .042), (.042, .034), (.042, .008), (.050, .004), (.050, 0)], 28 if m.close else 14, "z").moved(t=(xs - .16, q.out - .10, q.zf - .06)))
    grip_plate(m, rounded([(q.hood0 + .1, -q.half + .01), (-.06, -q.half + .01), (-.06, q.half - .01), (q.hood0 + .1, q.half - .01)], .03, 3), q.zf - .006)
    fenders(m, v, q)
    if m.near:
        for s in L.BOTH:
            name_on(m, f, "FR %d" % round(v.lifts * 10), .090, (-q.wb - .07, q.zd - .250), s)
    m.box(q.tail + .1, q.hood0, q.half, q.sill + .3, q.zd - .1), m.box(q.box1, q.box0, q.out, q.sill, q.zf - .06), m.box(q.box0, 0, q.half, q.sill + .2, q.zf)


def hood_body(q):
    X, z = q.tail, q.zd
    side = soft([(q.hood0, q.sill + .35), (q.hood0, z), (-q.wb + .25, z - .015), (X + .26, z - .17), (X + .03, z - .40), (X + .03, .92 * z - .26), (X + .10, q.sill + .35)], [0, .015, .8, .35, .16, .05, 0])
    h = q.half
    plan = soft([(q.hood0, -h), (q.hood0, h), (-q.wb - .10, h), (X + .10, h - .075), (X + .028, h * .45), (X + .018, 0), (X + .028, -h * .45), (X + .10, -h + .075), (-q.wb - .10, -h)], [0, 0, .5, .13, .3, .5, .3, .13, .5])
    face = soft([(-h, -1), (h, -1), (h, z - .16), (h - .045, z + .02), (-h + .045, z + .02), (-h, z - .16)], [0, 0, .30, 0, 0, .30])
    b = meet(meet(ext(side, SIDE, -3, 3, 0), ext(plan, TOP, -2, 5, 0), .075), ext(face, FRONT, -9, 9, 0), .075)
    return b


def rear_hole(q):
    lo, hi = .92 * q.zd - .20, q.zd - .33
    lo = min(lo, hi - .20)
    w = q.half - .13
    return soft([(-w, lo), (w, lo), (w + .02, (lo + hi) / 2), (w - .05, hi), (-w + .05, hi), (-w - .02, (lo + hi) / 2)], .035)


def louvre(q):
    x1, z = q.hood0 - .30, q.zd - .15
    return [soft([(x1 - .30 + .012 * k, z - .046 * k), (x1 + .012 * k, z - .046 * k), (x1 + .018 + .012 * k, z + .018 - .046 * k), (x1 - .294 + .012 * k, z + .018 - .046 * k)], .008) for k in range(6)]


def grille(m, q):
    """The cooler behind a sheet full of holes."""
    o = rear_hole(q)
    x = q.tail + .085
    m.add(slab("COOLER GRID", "blackpaint", grown(o, -.004), FRONT, x, x + .003, 0))
    if m.close:
        lo, hi = o.min(0), o.max(0)
        c = L.cross(grown(o, -.022))
        hexa = np.array([(.0085 * np.cos(a), .0085 * np.sin(a)) for a in np.arange(6) * np.pi / 3])
        F = np.stack([[0, -1.0, 0], [0, 0, 1.0], [-1.0, 0, 0]], 1)
        at = [(x - .0006, y, z) for i, z in enumerate(np.arange(lo[1] + .02, hi[1], .021)) for y in np.arange(lo[0] + .02 + (i % 2) * .012, hi[0], .024) if not (c ^ L.cross(L.circle(y, z, .002, 6))).is_empty()]
        m.add(spots("COOLER HOLE", "dark", hexa, [(F, p) for p in at]))
    m.add(*(tube("COOLER BAR", "blackpaint", [(x - .018, -q.half + .10, z), (x - .018, q.half - .10, z)], .011, 10 if m.close else 6) for z in np.linspace(o[:, 1].min() + .06, o[:, 1].max() - .06, 3)))


def fenders(m, v, q):
    """A broad plate over each front wheel, bent down in front and behind, stiffened at its edge."""
    R, W, y0 = q.R, q.W, q.half + .004
    t = 2 * R + .075
    P = L.faired([(R * .80, t - .13), (R * .58, t - .035), (R * .30, t), (-R * .30, t), (-R * .72, t - .075), (-R - .035, R * 1.42), (-R - .070, R * 1.02)], .008, .03, bow=True)
    n = np.gradient(P, axis=0)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    d = np.stack([-n[:, 1], n[:, 0]], 1)
    m.two(slab("FENDER", "plastic", np.concatenate([P, (P + d * .018)[::-1]]), SIDE, y0, W - .002, .008), slab("FENDER", "plastic", np.concatenate([P[1:-1], (P + d * .055)[1:-1][::-1]]), SIDE, W - .024, W, .010))
    if m.near:
        m.two(*(tube("FENDER ARM", "blackpaint", [(x, q.half - .02, z), (x, W - .10, z)], .016, 12) for x, z in ((R * .42, t - .045), (-R * .55, t - .060))))
    for s in L.BOTH:
        head(m, "dipped.L" if s > 0 else "dipped.R", (R * .56, s * (W - .19), t + .050), s)


@drawn("weight")
def tail(m, v):
    """The cast tail: full width behind the wheels, slim between them, the lamps let into its ends, a tow hook."""
    q = lines(v)
    X, wb, W = q.tail, q.wb, q.W - .03
    z0, z1 = q.sill + .03, .92 * q.zd - .275
    xb = -wb - v.rear_r - .055
    plan = soft([(-wb + .25, -v.clear + .03), (-wb + .25, v.clear - .03), (xb, v.clear - .03), (xb, W), (X + .13, W), (X + .012, W * .62), (X, 0), (X + .012, -W * .62), (X + .13, -W), (xb, -W), (xb, -v.clear + .03)], [.03, .03, .05, .03, .09, .4, 0, .4, .09, .03, .05])
    side = soft([(-wb + .3, z0 + .30), (-wb + .3, z1), (X + .10, z1), (X, z1 - .09), (X, z0 + .20), (X + .16, z0), (xb + .1, z0), (-wb - .18, z0 + .22)], [0, 0, .04, .05, .12, .08, .05, .05])
    c = q.half
    face = soft([(-W, z0 + .07), (-c, z0 - .01), (c, z0 - .01), (W, z0 + .07), (W, z1 - .15), (c + .10, z1 - .045), (c - .05, z1), (-c + .05, z1), (-c - .10, z1 - .045), (-W, z1 - .15)], [.05, .2, .2, .05, .06, .25, .10, .10, .25, .06])
    b = meet(meet(ext(plan, TOP, -1, 3, 0), ext(side, SIDE, -3, 3, 0), .035), ext(face, FRONT, -9, 9, 0), .035)
    zl = z1 - .245
    if m.near:
        for s in L.BOTH:
            b = less(b, ext(rect(s * (W - .21) - .125, zl - .055, s * (W - .21) + .125, zl + .055, .02, 4), FRONT, X - 1, X + .085, .008), .010)
        b = less(b, ext(rect(-.11, z0 + .10, .11, z0 + .34, .03, 4), FRONT, X - 1, X + .12, .01), .014)
        b = less(b, rod((X + .06, 0, z0), (X + .06, 0, z0 + .42), .017), .003)
    m.add(cast("COUNTERWEIGHT", "body", b, .010, tol=1.3, even=1.6) if m.near else cast("COUNTERWEIGHT", "body", b, .03))
    m.box(X, xb, W, z0, z1)
    if m.light:
        return
    for s in L.BOTH:
        m_tail(m, "tail", (X + .070, s * (W - .21), zl), (-1, 0, 0), s, .215, .075)
        if m.near:
            for i in range(5):                                        # its ends marked: they swing out
                y = s * (W - .40 - i * .05)
                p, _n = hit(b, (X - 1, y - s * .03, zl), (1, 0, 0))
                k = [(y, zl - .035), (y - s * .032, zl - .035), (y - s * .062, zl + .035), (y - s * .03, zl + .035)]
                m.add(slab("EDGE MARK", "signal" if i % 2 else "ink", k if s < 0 else k[::-1], FRONT, p[0] - .0022, p[0] + .012, 0))
        eye(m, xb - .10, s * (c - .02), z1 - .010, .9)
    m.add(turned("TOW PIN", "zinc", [(0, 0), (.0155, 0), (.0155, .34), (0, .34)], 18).moved(L.UP, (X + .06, 0, z0 + .06)), tube("TOW PIN GRIP", "zinc", L.bent([(X + .06, -.03, z0 + .398), (X + .06, -.03, z0 + .45), (X + .06, .03, z0 + .45), (X + .06, .03, z0 + .398)], .02, 4), .006, 8))


@drawn("drive")
def diesel(m, v):
    """The frame high above the ground, the front axle, the one behind that swings on its pin, the exhaust at the cab's corner."""
    q = lines(v)
    R, k, n = q.R, q.R / .56, v.nose
    b = q.half - .03
    o = soft([(-q.wb - .1, q.sill + .32), (-q.wb + v.rear_r + .05, q.sill + .10), (-R - .1, q.sill + .05), (-R * .5, R * .66), (n - .02, R * .66), (n, R * .8), (n, q.zf - .06), (n - .06, q.zf - .035), (-q.wb - .1, q.zf - .035)], [0, .08, .08, .05, .05, .05, .05, .03, 0])
    m.two(slab("FRAME", "greypaint", o, SIDE, b - .035, b, .005))
    m.add(rbox("FRAME WALL", "greypaint", (.02, 2 * b - .06, q.zf - .1 - R * .7), (-R * .72, 0, (q.zf - .1 + R * .7) / 2), .004, 1), rbox("GEARBOX", "castiron", (.70, .46, .34), (-R - .32, 0, q.sill + .26), .05, 3))
    if m.near:
        m.add(tube("SHAFT", "chassis", [(-R - .60, 0, q.sill + .22), (-q.wb + .1, 0, q.r)], .035, 14), *(tube("HOSE", "hose", [(-R * .68, y, R + .16), (-R * .4, y, R + .20), (n - .08, y * .8, R + .06)], .010, 8, spline=4) for y in (-.12, -.07, -.02, .03, .08)))
    drive_axle(m, R, q.inner + .03, k * .92)
    steer_axle(m, -q.wb, v.rear_r, max(v.clear * .98, .26), q.r / .56)
    if m.near:
        stack(m, q.x0 - .055, -q.half + .055, q.zd - .10, v.top - .08, .034)


@drawn("cab")
def canopy(m, v):
    """Open, under a canopy on four posts."""
    q = lines(v)
    MID.open_place(m, v, q, hit(hood_body(q), (q.x0 + .02, q.half - .06, 4), (0, 0, -1))[0][2] if m.near else q.zd - .05)


def cab_of(v) -> Cab:
    q = lines(v)
    return Cab(q.x0, q.x1 + .02, q.zf - .02, v.top, q.half, lean=.035, rake=.24, back=.10, bow=.06, round_=.12, sill=.36, front=.18, roof=.085, split=.36)


@drawn("cab")
def closed(m, v):
    """A slim closed cab between the front wheels."""
    MID.closed_place(m, v, lines(v), cab_of(v))


def canopy_mounts(v):
    q = lines(v)
    return {"roof_front": Mount((q.x1 - .32, 0.0, v.top + .002), half=q.half - .12), "roof_rear": Mount((q.x0 + .17, 0.0, v.top + .002), half=q.half - .12)}


def cab_mounts(v):
    o = cab_of(v)
    return {"roof_front": Mount((o.x1 - o.rake - .20, 0.0, v.top + .004), half=o.half - o.lean - .10), "roof_rear": Mount((o.x0 + o.back + .13, 0.0, v.top + .004), half=o.half - o.lean - .12)}


MODULES = (Body("rough_body", "High above the ground", body, asks=ASKS), Weight("rough_tail", "Cast across the back", tail, asks=ASKS), Drive("rough_diesel", "Diesel", diesel, asks=ASKS),
           Place("rough_canopy", "Open, under a canopy", canopy, asks=ASKS, mounts=canopy_mounts), Place("rough_cab", "Slim closed cab", closed, asks=ASKS, mounts=cab_mounts))
assert FLAT is not None and K and skin
