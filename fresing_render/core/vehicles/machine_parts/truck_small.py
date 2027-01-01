"""The small forklifts with a counterweight (task 0891c): electric on three or four wheels, diesel and gas. One set of lines, drawn from the truck's own
numbers, and the bodies cut from it. The driver's place: ``truck_small_place``; wheels, masts, bottle: ``truck_small_lift``. Sizes: ``tasks/0891/REF-trucks-small.md``.

``lines(v)`` is what they all share: where the hood, the step, the guard and the joint between cover and counterweight lie. ``hull(v)`` = the whole skin
of the lower half; covers and counterweight are cut from it, so they lie flush.
"""
from __future__ import annotations

import functools
import math
from types import SimpleNamespace

import numpy as np

from ..machine_frame import Body, Weight
from . import _lift as L
from ._kit import back_of
from ._lift import (FLAT, FRONT, SIDE, TOP, K, Sd, against, ball_box, bolt, both, cast, circle, cross, drawn, ease, ext, faired, few, grown, hit, join, less, letters, many, meet, rbox, rect,  # noqa: F401
                    rod, rounded, shell, slab, soft, stuck, tube, turned, unit, wide)
from .truck_small_hidden import block, blunt, box, lighter, revolve, skin, sleek

ASKS = ("wheelbase", "width", "rear", "nose", "floor", "deck", "top", "under", "tyre_r", "tyre_w", "rear_r", "rear_w", "lifts", "seat", "room", "run", "drive", "clear", "face", "arm_wide")


def lines(v) -> SimpleNamespace:
    """Where everything lies. ``e`` = an electric one: lower, rounder."""
    q = SimpleNamespace()
    q.e, q.three = v.drive == "truck_battery", v.run == "truck_three"
    q.x, q.wb, q.y, q.u, q.f, q.d, q.top = v.rear, v.wheelbase, v.width / 2 - .008, v.under, v.floor, v.deck, v.top
    q.r1, q.w1, q.r2, q.w2 = v.tyre_r, v.tyre_w, v.rear_r, v.rear_w
    q.xs, q.ys = v.seat                                        # under the seat's middle
    q.k = min(1.25, max(.72, (v.width - .30) / 1.13))          # size of small things, 1 = the 3.5 t one
    q.ra = math.hypot(q.r2, q.w2 / 2) + .034                    # what the rear wheel sweeps
    q.xf = -(q.r1 + .075)                                      # the sill's front end, behind the front wheel
    q.xr = q.xs + .135                                         # the riser under the seat's front edge
    q.sb = -q.wb + (.30 if q.three else q.ra + .105 * q.k)      # joint between cover and counterweight, low …
    q.st = q.sb - (.02 if q.three else .150 * q.k)             # … and high
    q.rise = .165 if q.e else .215                             # the hood behind the seat above the seat's foot
    q.zg = q.d + q.rise                                        # the counterweight's top where the guard stands
    q.xg = max(q.x + (.30 if q.e else .36), q.xs - .66)        # the guard's rear foot
    q.st = max(q.st, q.xg + .06)
    q.xa = -.028 - .25 * (q.r1 - .229)                         # the guard's front foot, on the front frame
    q.za = 2 * q.r1 + .075
    q.zs = q.f * .56 + .02                                     # the step
    q.zb = q.d - (.02 if q.e else .10)                         # the shoulder, in the middle of the truck
    q.zr = q.zg - (.10 if q.e else .11)                        # the counterweight's top at the back
    q.back = q.x + (.045 if q.e else .080)                     # x of the back above the shoulder
    q.yc = tilt_y(v)
    return q


def tilt_y(v) -> float:
    """How far from the middle the tilting cylinders lie: beside the wheels, inside the lifting cylinders."""
    s = mast_scale(v)
    return ears_y(v) - (.083 * s + .022)


def ears_y(v) -> float:
    """How far from the middle the ears stand the mast turns on: inside the lifting cylinders."""
    return mast_wide(v) / 2 - (.075 * mast_scale(v) + .030)


def tilt_rams(v, deep=.135) -> tuple:
    """The tilting cylinders, under the floor: (x of the foot, y, z of the foot, z on the mast, radius)."""
    s = mast_scale(v)
    x0, cr = v.face - back_of(v) - .040 * s - .018 - deep * s, .029 * s
    top = v.floor - .038 - .012 - cr
    return tuple(round(a, 4) for a in (x0 - .030 - cr - (.34 + .10 * s), tilt_y(v), top - .035, top, cr))


def axles(m, v, q, ear, room, roof=0.0):
    """The drive axle between the front wheels – slim where the mast's ears clasp it (``ear``) and beside its cylinders (``room`` = the radius
    free there) – and the steered one under the counterweight, with its cylinder and rods."""
    s, z = mast_scale(v), q.r1 * .985
    e, R = .022 * s + .030, min(.24 * q.r1, room)
    yi, yh = q.y + .008 - q.w1, q.y + .008 - max(.1 * q.w1 + .068, .3 * q.w1)
    n = 26 if m.close else 14 if m.near else 6
    put = lambda p: p.moved(t=(0, 0, z))                                                 # noqa: E731
    m.add(put(turned("AXLE PIN", "castiron", [(0, yh), (R * .78, yh), (R * .78, -yh), (0, -yh)], n)))
    b = ear - e
    m.add(put(turned("DRIVE AXLE", "castiron", [(0, b), (R * .85, b), (R * .85, b * .42), (min(R * 1.5, .3 * q.r1), b * .22), (min(R * 1.5, .3 * q.r1), -b * .22), (R * .85, -b * .42), (R * .85, -b), (0, -b)], n)))
    if m.near:
        m.two(put(turned("BRAKE DRUM", "castiron", [(0, yh), (.41 * q.r1, yh), (.41 * q.r1, yi + .015), (.36 * q.r1, yi + .004), (.22 * q.r1, yi + .002), (R, max(ear + e, yi - .03)), (0, max(ear + e, yi - .03))], n)))
    if q.three:                                                                          # the pair turns under a ring in the well's roof, on a leg between its tyres
        t, zr = 2 * q.r2 + .012, q.r2 * .985
        top = 2 * q.r2 + .075
        m.add(revolve("KNUCKLE", "castiron", [(0, zr - .05), (.018, zr - .05), (.022, zr - .04), (.022, t - .03), (.030, t), (.085, t + .006), (.105, t + .022), (.105, top), (0, top)], n, "z").moved(t=(-q.wb, 0, 0)))
        return
    a = steered(v)
    c, zr, x, g = a.c, a.z, -q.wb, a.g
    top = (roof or zr + .078 * g + .065)                                                 # it hangs in the casting's hollow
    if m.light:
        m.add(rbox("STEERING AXLE", "castiron", (.16 * g, 2 * c, .10 * g), (x, 0, zr), 0, 0))
        return
    w0, w1 = a.mid, a.mouth                                                              # a flat box, open at both ends: the arms with the wheels come out of it
    plan = rounded([(x - w0, 0), (x - w1, -c), (x + w1, -c), (x + w0, 0), (x + w1, c), (x - w1, c)], [.05, .016, .016, .05, .016, .016], 4)
    m.add(slab("STEERING AXLE", "castiron", plan, TOP, zr - .044 * g, zr - .029 * g, .004, seg=2), slab("STEERING AXLE", "castiron", plan, TOP, zr + .064 * g, zr + .080 * g, .004, seg=2))
    t = .013
    for s_ in (1, -1):
        wall = [(x + s_ * w0, 0), (x + s_ * w1, c - .012), (x + s_ * (w1 - t), c - .012), (x + s_ * (w0 - t), 0), (x + s_ * (w1 - t), -c + .012), (x + s_ * w1, -c + .012)]
        m.add(slab("STEERING AXLE", "castiron", np.array(wall), TOP, zr - .030 * g, zr + .066 * g, 0))
    m.add(rbox("STEERING AXLE", "castiron", (.20, .10, top - zr - .078 * g), (x, 0, (zr + .078 * g + top) / 2), .012, 2))
    m.add(few([bolt((x + a_ * (w1 - .030), b * (c - .032), zr + .080 * g), (0, 0, 1), .010) for a_ in (1, -1) for b in (1, -1)]))


def steered(v) -> SimpleNamespace:
    """The steered axle of the trucks on four wheels, from its middle outwards: a box (half ``mid`` / ``mouth`` long, ``c`` wide), an arm that swings a little
    in it, the wheel's king pin ``e`` inside the wheel's middle, its lug ``lug`` behind the pin with the rod that steers it."""
    g = min(max(v.rear_r / .29, .74), 1.15)
    e, half = v.rear_w / 2 + .005, .026 * g
    hole = v.rear_r * (.50 if v.rear_r < .26 else .56) * .80                             # the hollow of its rim
    slip = math.atan2(half + .004, hole)                                                 # so far the arm must turn out of the tyre's plane
    y = (v.width * .91 - v.rear_w) / 2
    return SimpleNamespace(g=g, e=e, half=half, slip=slip, y=y, c=v.clear - .012, z=v.rear_r * .985, long=y - e - .012, lug=.050 * g, mid=.085 * g, mouth=e + .028 + half)


def beside_tyre(q) -> float:
    """Half the width free between the front tyres."""
    return q.y + .008 - q.w1 - .016


def front_room(v) -> float:
    """The radius free round the front axle in front of the lifting cylinders."""
    s = mast_scale(v)
    return v.face - back_of(v) - .040 * s - .018 - .135 * s - .024 - 2 * (.026 * s + .004) - .006


def mast_scale(v) -> float:
    return .83 if v.lifts < 2.01 else 1.0 if v.lifts < 4.1 else 1.16


def mast_wide(v) -> float:
    return min(v.arm_wide, .56 + .045 * v.lifts)


# --------------------------------------------------------------------------------------------- the skin
BACK = ((.589, 1.0), (.374, .984), (.249, .887), (.141, .680), (.066, .436), (.019, .172), (0, 0))          # 0891b's diesel: a corner that bends evenly


@functools.lru_cache(64)
def _plan(x, y, c, front, n, e):
    """The body from above, its corner ``c`` long at the back. Round (``e``) or with 0891b's flatter corner."""
    if e:
        half = [(front, y), ((front + x + c) / 2, y), (x + c, y)] + [(x + c * (1 - (1 - u ** n) ** (1 / n)), y * u) for u in (.985, .93, .84, .70, .52, .32, .12, 0)]
    else:
        half = [(front, y), ((front + x + c) / 2, y)] + [(x + c * a / .589, y * b) for a, b in BACK]
    return faired(half + [(a, -b) for a, b in half[-2::-1]], .005, .016, bow=True)


def cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


def soft_step(v, k):
    return np.where(v <= -k, 0, np.where(v >= k, v, (v + k) ** 2 / (4 * k)))


def arch(v, d=0.0):
    """The opening round a rear wheel, turned too."""
    q = lines(v)
    k = q.ra / .400
    pts = [(-1.665, .02), (-1.635, .263), (-1.618, .455), (-1.677, .625), (-1.790, .725), (-1.956, .774), (-2.132, .785), (-2.290, .752), (-2.392, .672), (-2.432, .52), (-2.435, .02)]
    o = [(-q.wb + (a + 2.03) * k, q.r2 + (b - .36) * k * (1.0 if b > .3 else 1.4)) for a, b in pts]
    return faired(o, .006, bow=True)


KEPT = {}


def hull(v):
    """-> (the skin, the arch or the well for the wheels)."""
    q = lines(v)
    key = tuple(round(float(a), 4) for a in (q.x, q.wb, q.y, q.u, q.d, q.r2, q.w2, q.zb, q.xg)) + (q.e, q.three)
    if key in KEPT:
        return KEPT[key]
    c = min(.62 * q.y if q.e else .84 * q.y, -.62 * q.x)
    inset = .038 if q.e else .050
    o = ext(_plan(q.x, q.y, c, .4, 2.5 if q.three else 2.9, q.e), TOP, -.4, 2.4, 0)
    u = ext(_plan(q.back, q.y - inset, c * .95, .4, 2.5 if q.three else 2.9, q.e), TOP, -.4, 2.4, 0)
    a = None if q.three else ext(arch(v), SIDE, -1, 1, 0)
    fall = .10 if not q.e else .065
    narrow = 0.0 if q.three or q.e else float(ease((.102 - (q.sb + q.wb - .395 / .400 * q.ra)) / .010))      # a narrow leg in front of the wheel: there the proud edge dies out downwards

    def f(P):
        x, z = P[:, 0], P[:, 2]
        at = z - (q.zb - fall * ease((q.x + .72 - x) / .62))
        up = ease(at / .085)
        d = o.f(P)
        e = d + up * (u.f(P) - d) + .05 * soft_step(at - .085, .05) + (.16 if q.e else .13) * soft_step(q.u + .20 - z, .13)
        if q.e:                                                                      # below the shoulder the flank falls in a little, one long hollow
            e = e + .006 * ease((at + .36) / .30) * (1 - ease((at + .06) / .05))
        if a is not None:                                                            # the edge round the wheel stands proud on the flank
            w = np.stack([x, 0 * x, z], 1)
            e = e - .008 * ease(1 - (a.f(w) - .012) / .045) * (1 - up) * ease((x - q.x - .10) / .16) * (1 - narrow * ease((x + q.wb) / .15) * (1 - ease((z - q.u - .22) / (1.1 * q.ra))))
        return e
    h = Sd(f, [q.x - .02, -q.y - .02, -.4], [.4, q.y + .02, 2.4])
    KEPT[key] = (h, a)
    while len(KEPT) > 40:
        KEPT.pop(next(iter(KEPT)))
    return KEPT[key]


def hoodline(q, d=0.0):
    """The hood from the riser under the seat back to the counterweight, seen from the side; ``d`` = that much lower."""
    k = q.rise / .215
    return [(q.xs + .135 - d * .8, q.f), (q.xs + .075 - d * .7, q.d - .05 - d * .3), (q.xs - .075 - d * .35, q.d + .085 * k - d * .8), (q.xs - .27, q.d + .150 * k - d)]


@functools.lru_cache(64)
def _over(a, za, b, zb, sag):
    return faired([(a, za), ((a + b) / 2, (za + zb) / 2 + sag), (b, zb)], .003, .02, bow=True)


def over_line(q, up=0.0):
    """The counterweight's top from the back to the guard's foot, one even bow: [(x, z) …]."""
    return _over(*(round(float(c), 5) for c in (q.x - .05, q.zr + .003 - .04 + up, q.st, q.zg + .003 + up, .030)))


def weight_side(v, q):
    lo = q.u + (.02 if q.e else .10)
    if q.three:
        low, r = [(q.st, q.d - .1), (q.sb, lo), (-q.wb - .02, lo), (q.x + .06, .31), (q.x - .05, .40)], [.6, .012, .10, .10, 0]
    else:
        low, r = [(q.st + .02, q.d - .08), (q.sb, lo), (q.x + .07, lo), (q.x - .04, lo + .125)], [.3, .008, .05, 0]
    top = over_line(q)
    return np.concatenate([soft([tuple(top[-1]), *low, tuple(top[0])], [0, *r, 0]), top[1:-1]])


def flat_side(o):
    """For traffic: the same outline with few corners."""
    return cross(o).simplify(.014).to_polygons()[0]


def lamp_at(v, h):
    """Where the left tail lamp sits: (point, outward)."""
    q = lines(v)
    z = q.zb - (.182 if q.e else .116 + .076 * q.k ** .5)                   # all of it under the shoulder
    return hit(h, (q.x + .42 - 1.2 * .72, 1.2 * .70 + .10, z), (.72, -.70, 0))


# --------------------------------------------------------------------------------------------- the body
MOST, FLANKS = (64000, 16500, 850), (32000, 9000, 350)                  # triangles: a large smooth casting and covers


def spare(m, names, share=.6):
    """Thin the small things by their own ``share`` first, so that what one looks along keeps its triangles."""
    if m.light:
        return
    some = [p for p in m.parts if p.name in names]
    new = iter(K.fewer(some, int(K.triangles(some) * share), 24))
    m.parts[:] = [next(new) if p.name in names else p for p in m.parts]


def thin(m, names, close, near):
    """Every one of these pieces with this share of its triangles, rubber and prints too (``spare`` leaves them out)."""
    if not m.light:
        m.parts[:] = [K.thinned(p, close if m.close else near) if p.name in names and len(p.T) > 40 and (close if m.close else near) < 1 else p for p in m.parts]


@drawn("body", limits=MOST)
def body(m, v):
    q = lines(v)
    h, a = hull(v)
    weight(m, v, q, h, a)
    covers(m, v, q, h)
    front(m, v, q, h)
    if not m.close:
        spare(m, ("REAR LAMP",), .5)
    spare(m, ("FLOOR MAT RIB", "BRAKE DRUM", "KNUCKLE", "STEERING AXLE", "VENT FIN", "FRONT PILLAR", "RADIATOR FIN", "HOOD VENT"), .5)
    thin(m, ("REAR LAMP",), 1, .6)
    thin(m, ("STEP PLATE",), 1, .3)
    thin(m, ("FLOOR MAT RIB", "FIN BODY", "FRONT WALL", "VENT FIN", "BRAKE DRUM", "FRAME"), .65, .6)
    thin(m, ("BADGE", "BOLT"), .75, .5)
    sleek(m, ("FENDER",))
    thin(m, ("STEP WELL",), 1, 1 if q.three else .6)
    thin(m, ("REAR LAMP", "STEERING AXLE", "FRONT PILLAR", "BADGE", "STEP", "TOW PIN", "TOW PIN GRIP", "FLOOR"), 1, .6)
    thin(m, ("FIN BODY", "FRONT WALL", "VENT FIN", "TOW SHELF", "DRIVE AXLE", "FLOOR MAT", "STEP", "TOW PIN"), 1, .6)
    lighter(m, [block([(q.sb + .003, q.u + .08), (q.sb + .003, q.zs), (q.st + .003, q.d - .08), (q.st + .003, q.zg - .045), (q.xs - .12, q.d - .02), (q.xr + .02, q.d - .02), (q.xr + .02, q.zs), (q.xf, q.zs - .03), (q.xf, q.u + .08)], q.y - .02)])
    m.box(q.x + .02, q.xr, q.y, q.u + .05, q.zr)
    m.box(q.xr, q.xf, q.y, q.u, q.zs)
    m.box(q.xf, max(v.nose, .02), min(q.yc, q.y), q.u, q.f)


def weight(m, v, q, h, a):
    side = weight_side(v, q)
    if m.light:
        plan = K.grown(_plan(q.x, q.y, .5 * q.y, .4, 2.6, True), 0)
        holes = [(rect(q.st - .3, -v.clear, 1, v.clear, 0, 1), TOP, 0, 0.0)] * 0
        if q.three:
            holes = [(rect(q.x - .1, -.27, -q.wb + .27, .27, 0, 1), TOP, 0, 2 * q.r2 + .05)]
        else:
            holes = [(flat_side(arch(v)), SIDE, v.clear, 1.0)]
        m.add(shell("COUNTERWEIGHT", "body", [(plan, TOP, 0, 2), (flat_side(side), SIDE, -1, 1)], 0, holes=holes, both_=not q.three))
    else:
        w = meet(h, ext(side, SIDE, -1, 1, 0), .012)
        if q.three:                                                              # the wheels turn in a round well that opens to the back
            rw = math.hypot(q.r2, .5 * q.w2 + .06 + .5 * q.w2) + .030
            well = rod((-q.wb, 0, -.1), (-q.wb, 0, 2 * q.r2 + .055), rw, .035)
            w = less(w, join(well, ext(soft([(-rw + .012, -.2), (rw - .012, -.2), (rw - .040, 2 * q.r2 - .02), (.10, 2 * q.r2 + .045), (-.10, 2 * q.r2 + .045), (-rw + .040, 2 * q.r2 - .02)], [0, 0, .05, .10, .10, .05]), FRONT, q.x - .2, -q.wb, 0), .02), .016)
        else:
            hole = ext(arch(v), SIDE, v.clear, 1.2, .02).both()                    # behind the wheel its edge is thin: blunt there, as a casting is
            w = Sd(lambda P, w=w: blunt(w(P), -hole.by(P), .018 + .022 * ease((-q.wb - .30 * q.ra - P[:, 0]) / (.70 * q.ra))), w.lo, w.hi)
            y = q.y - .030 - q.w2 - .055                                          # and hollow behind them, over the axle
            w = less(w, ext(rect(max(-q.wb - q.ra * 1.12, q.x + .19), -.2, -q.wb + q.ra * 1.12, q.r2 + 1.16 * q.ra, .020, 4), SIDE, -y, y, .012), .008)
        F, at = lampframe(v, h)
        lw, lh = (.036, .098) if q.e else (.044 * q.k ** .5, .076 * q.k ** .5)
        w = less(w, ext(rect(-lw - .0045, -lh - .0045, lw + .0045, lh + .0045, .016, 5), FLAT, -.020, .2, .008).at(at, F).both(), .006)
        w, signs = tail_of(m, v, q, h, w)
        small = q.three or not q.e and q.ra < .345
        m.add(skin("COUNTERWEIGHT", "body", w, .0080 if small and not m.close else .0085, most=None if m.close else .00042 if q.three else .00048 if q.e else .00066 if small else .00064))
        signs()
        lamps(m, v, q, F, at, lw, lh)
    top_cover(m, v, q, h)


def lampframe(v, h):
    p, n = lamp_at(v, h)
    n = n * [1, 1, 0]
    n = n / np.linalg.norm(n)
    F, at = against(p + .004 * n, n)
    return F, at


def lamps(m, v, q, F, at, w, h):
    """An upright bar of light in the casting's corner."""
    for side, tail, fn in ((1, "L", "left"), (-1, "R", "right")):
        put = lambda p: p.moved(F, at) if side > 0 else p.moved(F, at).mirrored()                    # noqa: E731
        m.add(put(slab("REAR LAMP", "black", rect(-w, -h, w, h, .014, 5), FLAT, -.022, -.009, .004)))
        for nm, kind, mat, z0, z1 in (("tail", "tail", "lens_red", .00, .93), ("stop", "stop", "lens_red", -.30, -.03), ("turn_rear", "indicator", "lens_amber", -.62, -.33), ("reverse", "reversing", "lens_white", -.93, -.65)):
            o = rounded([(-w * .84, z0 * h), (w * .84, z0 * h), (w * .84, z1 * h), (-w * .84, z1 * h)], [.004 if z0 > -.9 else .010] * 2 + [.004 if z1 < .9 else .010] * 2, 4)
            p = put(slab("REAR LAMP", mat, o, FLAT, -.011, -.002, .003))
            m.add(L.tagged(p, f"{nm}.{tail}", "face"))
            c = at + F @ [0, (z0 + z1) / 2 * h, -.002]
            m.lamps.append(L.Lamp(f"{nm}.{tail}", kind, tuple((c * [1, side, 1]).tolist()), tuple((F[:, 2] * [1, side, 1]).tolist()), w * 1.7, (z1 - z0) * h, function=fn if kind == "indicator" else ""))


def tail_of(m, v, q, h, w):
    """What the back shows: a radiator behind heavy fins or a vent, the pocket with the tow pin, the eyes it is lifted by, its mass cast on."""
    k = q.k
    zp = max(2 * q.r2 + .148, .43) if q.three else q.u + .36 * k - .010
    if q.e:
        z = q.zb - .118                                                          # a dark slot from lamp to lamp, slats in it
        o = soft([(-.235 * k, z - .030), (.235 * k, z - .030), (.255 * k, z + .030), (-.255 * k, z + .030)], .018)
        w = less(w, ext(o, FRONT, q.x - .2, q.x + .055, .01), .008)
        m.add(slab("VENT", "dark", grown(o, .002), FRONT, q.x + .050, q.x + .056, 0))
        for d in (-.018, 0, .018):
            m.add(slab("VENT FIN", "plastic", rect(-.25 * k, z + d - .0035, .25 * k, z + d + .0035, .002, 2), FRONT, q.x + .030, q.x + .052, .001))
    else:
        z0, z1 = q.zb - .256, q.zb - .124
        o = soft([(-.340 * k, z0), (.340 * k, z0), (.372 * k, (z0 + z1) / 2), (.326 * k, z1), (-.326 * k, z1), (-.372 * k, (z0 + z1) / 2)], .022)
        w = less(w, ext(o, FRONT, q.x - .5, q.x + .20, 0), .012)
        m.add(slab("RADIATOR", "dark", rect(-.36 * k, z0 - .01, .36 * k, z1 + .01, 0, 1), FRONT, q.x + .185, q.x + .200, 0))
        line = hull_back(v, q, h, (z0 + z1) / 2)
        for y in np.arange(-6, 7) * .0545 * k:
            d = np.interp(abs(y), *line)
            f = rounded([(d + .006, z0 - .008), (d + .020, z1 + .008), (d + .12, z1 + .008), (d + .12, z0 - .008)], [.004, .004, 0, 0], 3)
            m.add(slab("FIN BODY", "body", f, SIDE, y - .0115 * k, y + .0115 * k, .008, seg=1))
        if m.close:
            for z in np.arange(z0, z1, .012):
                m.add(rbox("RADIATOR FIN", "chassis", (.006, .70 * k, .0035), (q.x + .184, 0, z), 0, 0))
    # the pocket with its shelf, the pin with a grip through it
    b, c = .088 * k ** .6, (.066 if q.three else .088) * k ** .6                 # over the pair's well there is less room
    pocket = ext(soft([(-b, zp - c), (b, zp - c), (b * 1.14, zp + c), (-b * 1.14, zp + c)], .024), FRONT, q.x - .3, q.x + .115, .008)
    xp = q.x + .058
    w = less(w, pocket, .008)
    rim, zp = zp + c, zp - (.013 if q.three else 0)
    m.add(shelf_of(q, zp, b, h))
    m.add(tube("TOW PIN", "zinc", [(xp, 0, zp - c * (.52 if q.three else .68)), (xp, 0, zp + .034)], .0145, 18), revolve("TOW PIN", "zinc", [(0, .042), (.019, .042), (.022, .036), (.022, .022), (0, .022)], 18, "z").moved(t=(xp, 0, zp)),
          tube("TOW PIN GRIP", "zinc", L.bent([(xp, -.024, zp + .035), (xp, -.024, zp + .070), (xp, .024, zp + .070), (xp, .024, zp + .035)], .018), .0045, 8))
    if not q.e:                                                                  # the eyes it was lifted by
        w = less(w, rod((q.xg - .16, .36 * k * 1.25, q.zg - .06), (q.xg - .16, .36 * k * 1.25, 2.0), .019).both(), .004)
        m.two(few(revolve("PLUG", "plastic", [(0, .0), (.017, .0), (.018, -.02), (0, -.02)], 16, "z").moved(t=(q.xg - .16, .45 * k, q.zg - .022))))
    kg = "%d KG" % (round(v.lifts * (430 if q.e else 520) / 10) * 10)
    # the badge
    zb = q.zb - .198 if q.e else q.zb - .292
    aside = q.three or rim + .040 > zb + .006                                    # little room over the pocket: beside it
    p, n = hit(h, (q.x - .4, (.155 if q.three else .175) * k if aside else 0, zp - .004 if aside else max(zb, rim + .040)), (1, 0, 0))
    mark = p, unit(n[0], n[1], max(n[2], 0))
    y = -(.120 * k if aside else .075) - wide(kg, .026) / 2                      # the mass cast on beside it, facing the reader
    p, n = hit(h, (q.x - .4, y, p[2]), (1, 0, 0))
    m.add(few(stuck([s.moved(t=(-wide(kg, .026) / 2, -.013, 0)) for s in letters(kg, .026, "body", .24, .003)], h, against(p, n))))
    return w, lambda: L.badge(m, *mark, .050)


def shelf_of(q, zp, b, h):
    """The tow pocket's shelf, a little behind the skin and round like it; the pin goes through it."""
    line = [hit(h, (q.x - .4, y, zp), (1, 0, 0))[0][0] + .024 for y in np.linspace(-b * 1.1, b * 1.1, 9)]
    o = [*zip(line, np.linspace(-b * 1.1, b * 1.1, 9)), (q.x + .125, b * 1.1), (q.x + .125, -b * 1.1)]
    return slab("TOW SHELF", "body", o, TOP, zp - .014, zp + .014, .004, holes=[circle(q.x + .058, 0, .0165, 24)])


def hull_back(v, q, h, z):
    """-> (distances from the middle, x of the skin there), for what follows the back's curve."""
    ys = np.linspace(0, .42 * q.k, 8)
    return ys, [hit(h, (q.x - .4, y, z), (1, 0, 0))[0][0] for y in ys]


def slope_of(a, b):
    """The frame of a slope from ``a`` back to ``b`` (x, z), its length: u along it, v across, w up."""
    d = np.array([b[0] - a[0], b[1] - a[1]], float)
    n = float(np.hypot(*d))
    u = np.array([d[0] / n, 0, d[1] / n])
    v = np.array([0, -1.0, 0])
    return np.stack([u, v, np.cross(u, v)], 1), np.array([a[0], 0, a[1]]), n


def top_cover(m, v, q, h):
    """The plastic lid behind the guard."""
    x0, x1 = q.xg - .085, q.back + .085
    if x0 - x1 < .06:
        return
    t = over_line(q)
    z = lambda x: np.interp(x, t[:, 0], t[:, 1])                                                    # noqa: E731
    if m.light:
        m.add(slab("TOP COVER", "plastic", rect(x1, -.6 * q.y, x0, .6 * q.y, .05, 1), TOP, z(x1) - .03, z(x0) + .008, 0))
        return
    b = q.y * .66
    o = soft([(x0, -b), (x0, b), (x1 + .03, b * .94), (x1, b * .70), (x1, -b * .70), (x1 + .03, -b * .94)], [.03, .03, .06, .07, .07, .06])
    s = np.concatenate([[(x0 + .1, z(x1) - .10), (x0 + .1, t[-1][1] + .010)], over_line(q, .010)[::-1], [(q.x - .05, z(x1) - .10)]])
    inner = K.Sd(lambda P: h.f(P) + .022, h.lo, h.hi)                              # it keeps inside the casting's own edge
    lid = meet(meet(ext(o, TOP, 0, 3, 0), inner, .05), ext(s, SIDE, -1, 1, 0), .010)
    n = int((x0 - x1 - .10) / .030) if not q.e else 0
    if n > 2:                                                                    # a grille let into it: warm air comes out here
        w, a, c = b * .60, x0 - .040, x1 + .060
        X = np.linspace(a, c, 9)
        up = lambda d: [(x, z(x) + .010 + d) for x in X]                                          # noqa: E731
        m.add(slab("VENT", "dark", [*up(-.006), *up(.0012)[::-1]], SIDE, -w, w, 0))
        fine = (.003, 1) if m.close else (0, 0)
        for i in range(n + 1):
            F, at, _n = slope_of(up(0)[0], up(0)[-1])
            x = a + (c - a) * i / n
            m.add(rbox("VENT FIN", "plastic", (.012, 2 * w + .014, .012), (0, 0, 0), *fine).moved(F, (x, 0, z(x) + .011)))
        m.two(rbox("VENT FIN", "plastic", (_n + .012, .012, .012), (0, 0, 0), *fine).moved(F, ((a + c) / 2, w + .004, z((a + c) / 2) + .008)))
    m.add(skin("TOP COVER", "plastic", lid, .0068))


def covers(m, v, q, h):
    """Between the axles: step, hood, floor, frame."""
    low = q.zs - .035
    hl = hoodline(q, .045)
    if m.near:
        # ---- the step in it
        x0, x1, h0 = q.xr - .020, q.xf - .012, hoodline(q)[0][0] + .03
        yw = min(hit(h, (x, 1.5, z), (0, -1, 0))[0][1] for x, z in ((x0, low + .07), (x0, q.f), hl[1])) - .020
        yt = hit(h, ((x0 + x1) / 2, 1.5, q.f - .01), (0, -1, 0))[0][1] - .020
        low1 = [(x0 - .010, low + .012), (x0 - .020, low + .06), (hl[0][0], q.f)]
        m.two(slab("STEP WELL", "plastic", rounded([(x1, low + .012), *low1, (h0, q.f + .008), (x1, q.f + .008)], [.002, .01, .03, .06, .01, .002], 4), SIDE, q.y - .175, q.y - .150, .002),
              slab("STEP WELL", "plastic", rounded([(x0, low + .012), *low1, hl[1], (hl[1][0] + .055, hl[1][1] + .015), (h0, q.f + .010), (h0, q.f - .032), (x0, q.f - .050)], [.002, .004, .03, .06, .02, .02, .04, .010, .03], 5), SIDE, q.y - .154, yw, .006),
              slab("STEP WELL", "plastic", rounded([(h0 - .02, q.y - .154), (x1, q.y - .154), (x1, yt), (h0 - .02, yt)], .004, 2), TOP, q.f - .032, q.f + .008, .006))
        x0, x1, y0, y1 = q.xr - .012, q.xf - .030, q.y - .152, q.y - .016
        ys, xs = np.arange(y0 + .024, y1 - .014, .034), np.arange(x0 + .02, x1 - .014, .042)
        at = [(x + .018 * (i % 2), y) for i, y in enumerate(ys) for x in xs[:-1]] if m.close else []
        m.two(slab("STEP PLATE", "alu", rect(x0, y0, x1, y1, .012, 3), TOP, low + .012, low + .024, .0025, holes=[circle(x, y, .0072, 8) for x, y in at], seg=1), rbox("STEP", "dark", (x1 - x0 - .01, y1 - y0 - .01, .012), ((x0 + x1) / 2, (y0 + y1) / 2, low + .005), .002, 1))
        if m.close:
            m.two(K.joined([revolve("STEP GRIP", "alu", [(.0072, 0), (.0074, .0030), (.0112, 0)], 6, "z").moved(t=(x, y, low + .024)) for x, y in at]))
    # ---- the hood under the seat
    pts = [hoodline(q)[1], *[p for p in hoodline(q)[2:] if p[0] > q.st + .09]]
    (xa, za), (xb, zb) = pts[-2:]
    top = faired([*pts, (q.st - .015, min(q.zg - .003, zb + .5 * (zb - za) / (xb - xa) * (q.st - .015 - xb)))], .010, .012, bow=True)
    a, b, t = np.array([q.xr, q.f - .01]), top[0], top[3] - top[4]
    edge = a + (b - a) * cross2(top[3] - a, t) / cross2(b - a, t)                         # the riser runs on to where the hood's own line meets it
    H = np.concatenate([[a], soft([a, edge, top[3]], [0, .030, 0])[1:-1], top[3:], [(q.xg - .04, q.zg - .030), (q.xg - .04, q.d - .10), (q.xs - .06, q.d - .10), (q.xs, q.f - .01)]])
    if m.light:
        m.add(slab("HOOD", "blackpaint", flat_side(H), SIDE, -q.y + .05, q.y - .05, 0))
    else:
        hd = meet(ext(H, SIDE, -1, 1, 0), Sd(lambda P: h.f(P) + .007, h.lo, h.hi), .024)
        m.add(skin("HOOD", "plastic" if q.e else "blackpaint", hd, .0075 if m.close else .0072 if q.three else .0085 if q.e else .0082, most=None if m.close else .00048 if q.e else .0005))
    # ---- floor and mat, the wall under the seat
    xt = min(-math.sqrt(max(q.r1 ** 2 - max(q.f - .038 - q.r1 * .985, 0) ** 2, 0)) - .018, q.xa - .03)      # beside the tyres it is narrower
    bt = min(beside_tyre(q), q.y - .035)
    m.add(slab("FLOOR", "blackpaint", rounded([(q.xa - .02, -bt), (xt, -bt), (xt, -q.y + .035), (q.xr - .03, -q.y + .035), (q.xr - .03, q.y - .035), (xt, q.y - .035), (xt, bt), (q.xa - .02, bt)], [.02, .004, .02, .02, .02, .02, .004, .02], 3), TOP, q.f - .038, q.f, .007))
    if m.near:
        m.add(L.mat_of(q.xr + .02, q.xa - .11, -q.y + .16, q.y - .07, q.f))
    # ---- the frame inside, seen from below and between the wheels
    fx = tilt_rams(v)[0] - .060
    xe = max(q.st - .05, -q.wb + q.ra + .055)
    side_ = lambda a, z0, z1: rounded([(a, q.u + .06 + z0), (a, q.f - .04), (q.xr - .02, q.f - .04), (xe, q.d + z1), (xe, q.u + .06)], .02, 2)           # noqa: E731
    m.add(slab("FRAME", "chassis", side_(fx, 0, 0), SIDE, -min(q.y - .16, beside_tyre(q)), min(q.y - .16, beside_tyre(q)), .006 if m.near else 0))
    yi = q.yc - .052 * mast_scale(v)
    m.add(slab("FRAME", "chassis", rect(fx - .02, q.u + .05, q.xf + .02, q.f - .05, .01, 2), SIDE, -yi, yi, .005 if m.near else 0))


def front(m, v, q, h):
    """What stands round the front axle: the frame that carries the mast, the fenders, the wall under the windscreen."""
    n = v.nose
    yi = q.yc - .052 * mast_scale(v)
    z0 = q.r1 + .02
    m.add(slab("FRONT FRAME", "chassis", rounded([(n, q.f - .16), (n, q.f - .045), (q.xf - .03, q.f - .042), (q.xf - .03, q.u + .05), (q.xf + .10, q.u + .05), (-.09, z0)], .02, 3), SIDE, -yi, yi, .008 if m.near else 0))
    # ---- fenders: a pressed plate that follows the wheel, its outer corner round
    k = (q.r1 + .085) / .451
    c = q.r1 * .985
    way = np.array([(.300, .765), (.215, .815), (.090, .868), (-.060, .880), (-.215, .832), (-.350, .722), (-.440, .560), (-.476, .400), (-.480, .245)])
    way = np.stack([way[:, 0] * k * .86, c + (way[:, 1] - .36) * k * .86], 1)
    way[-2:] = [(q.xf + .012, c + .04), (q.xf + .012, q.zs - .03)]
    way[-3] = (q.xf + .030, way[-3][1])
    way = faired(way, .004, .03, bow=True)
    t = np.gradient(way, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    nn = np.stack([t[:, 1], -t[:, 0]], 1)
    nn = nn if nn[4][1] > 0 else -nn
    a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    R = .085 * k
    n_ = 24 if m.close else 14 if m.near else 8
    at_ = np.concatenate([R * (1 - np.cos(np.linspace(0, math.pi / 2, 7))) if m.near else [0], np.linspace(R if m.near else a[-1] / n_, a[-1], n_)[1 if m.near else 0:]])
    y1, y0 = v.width / 2 + .012, q.y - q.w1 - .035
    rings = []
    for s in at_:
        p = np.array([np.interp(s, a, way[:, i]) for i in (0, 1)])
        u = unit(*[np.interp(s, a, nn[:, i]) for i in (0, 1)])
        y = y1 - R + math.sqrt(max(R ** 2 - max(R - s - .004, 0) ** 2, 0))
        prof = [(y - .012 + .012 * math.sin(b), -.012 + .012 * math.cos(b)) for b in np.linspace(0, math.pi / 2, 5 if m.close else 3)]
        prof = [(y0, 0), *prof, (y, -.036), (y - .003, -.039), (y - .010, -.039), (y - .013, -.036), (y - .013, -.016), (y0, -.016)]
        rings.append([(p[0] + u[0] * d, y_, p[1] + u[1] * d) for y_, d in prof])
    m.two(L.loft("FENDER", "plastic", rings))
    # ---- the front foot of the guard, the wall between them
    x = q.xa
    zt = q.r1 * 1.985 + .014                                                        # over the tyre; its leg goes down beside it
    m.two(slab("FRONT PILLAR", "blackpaint", rounded([(x + .035, zt), (x + .035, q.za + .02), (x - .070, q.za + .02), (x - .080, zt)], .012, 3), SIDE, yi + .02, q.y - .035, .006 if m.near else 0))
    y0, y1 = q.yc + .029 * mast_scale(v) + .014, beside_tyre(q)
    if y1 - y0 > .02:
        m.two(slab("FRONT PILLAR", "blackpaint", rounded([(x + .030, q.f - .05), (x + .030, zt + .02), (x - .066, zt + .02), (x - .082, q.f - .05)], .010, 3), SIDE, y0, y1, .005 if m.near else 0))
    axles(m, v, q, ears_y(v), front_room(v), q.r2 + 1.16 * q.ra + .010)
    top = q.f + .30 * (q.d - q.f) / .36 + .10
    bt, tt = beside_tyre(q), q.r1 * 1.985 + .014
    wall = [(x - .025, q.f - .02), (x - .030, top - .04), (x - .055, top), (x - .085, top), (x - .085, q.f - .02)]
    if m.light:
        m.add(slab("FRONT WALL", "blackpaint", wall, SIDE, -bt, bt, 0))
    else:
        def cut(z):                                                                       # pressed sheet: a header, a piece on each side, one over each tyre
            return max((cross(rounded(wall, [.002, .02, .02, .010, .002], 3)) ^ cross(rect(x - 1, z, x + 1, z + 9, 0, 1))).to_polygons(), key=len)
        a, zt, zh = .315 * q.k, max(tt, q.f - .02), top - .10
        m.add(slab("FRONT WALL", "blackpaint", cut(zh), SIDE, -a, a, .003))
        m.two(slab("FRONT WALL", "blackpaint", cut(q.f - .02), SIDE, a, bt, .003), slab("FRONT WALL", "blackpaint", cut(zt), SIDE, bt, q.y - .10, .006))


@drawn("weight", limits=FLANKS)
def flanks(m, v):
    """The battery's or engine's cover on each side and the sill under it: a module of its own, they carry long lights as the casting does."""
    q = lines(v)
    h, _a = hull(v)
    yi = q.y - .11
    low = q.zs - .035
    g = .005
    hl = hoodline(q, .045)
    zt = q.zg - .040
    # ---- the big cover on each side
    if hl[3][0] < q.st + .09:                                                           # a short one: the line ends at the joint
        hl = [*hl[:3], (q.st + .04, float(np.interp(q.st + .04, (hl[3][0], hl[2][0]), (hl[3][1], hl[2][1]))))]
        zt = min(zt, hl[3][1] - .004)
    o = soft([(q.st + g, zt), (q.st + .02 + g, q.d - .08), (q.sb + g - .03 * (q.sb - q.st) / .15, low + .06), (q.xr - .025, low + .06), (hl[0][0], q.f), hl[1], hl[2], hl[3]], [.010, .6, .015, .03, .10, .14, .16, .25 if hl[3][0] > q.st + .09 else .01])
    if m.light:
        m.two(slab("SIDE COVER", "body", flat_side(o), SIDE, q.y - .06, q.y - .005, 0), rbox("SILL", "greypaint", (q.xf - q.sb, .20, low - q.u - .02), ((q.xf + q.sb) / 2, q.y - .11, (low + q.u) / 2), 0, 0))
    else:
        side = meet(h, ext(o, SIDE, yi, 1, .012), .010)
        x0, x1 = max(q.st, q.sb) + .05, q.xs + .02
        z = q.d - (.090 if q.e else .080)
        pk = (x1 - .165, x1 - .035, z - .16, z - .105)                               # the pocket one opens it by
        yp = hit(h, ((pk[0] + pk[1]) / 2, 1.5, (pk[2] + pk[3]) / 2), (0, -1, 0))[0][1]
        side = less(side, ext(rect(pk[0], pk[2], pk[1], pk[3], .018, 5), SIDE, yp - .022, 1.2, .008), .007)
        ps = []
        nv = 4
        xv0, xv1 = q.st + .070, min(q.st + .070 + .20 * q.k, pk[0] - .05)
        if xv1 - xv0 > .10:
            zv = q.d + (.00 if q.e else .02)
            for i in range(nv):
                zz, dx = zv - .036 * i, .011 * i
                side = less(side, ext(soft([(xv0 + dx, zz), (xv1 + dx, zz), (xv1 + dx + .006, zz + .018), (xv0 + dx + .006, zz + .018)], .0085), SIDE, q.y - .055, 1.2, .005), .007)
            ps.append(slab("VENT", "dark", rect(xv0 - .012, zv - .036 * nv + .020, xv1 + .055, zv + .026, .01, 2), SIDE, q.y - .061, q.y - .053, 0))
        ps.append(skin("SIDE COVER", "body", side, .0085 if m.close else .009 if q.e else .0105, most=None if m.close else .00052 if q.three else .0008))
        ps += [rbox("COVER LATCH", "plastic", (pk[1] - pk[0] - .02, .010, (pk[3] - pk[2]) * .5), ((pk[0] + pk[1]) / 2, yp - .012, pk[3] - .018), .004, 2 if m.close else 1)]
        ps += few(revolve("LOCK", "zinc", [(0, .004), (.007, .004), (.009, .002), (.009, -.004), (0, -.004)], 14).moved(t=(pk[1] + .022, yp - .001, (pk[2] + pk[3]) / 2)))
        m.two(ps)
        # ---- the chassis under it: two tones, a bumper strip
        sill = meet(Sd(lambda P: h.f(P) + .003, h.lo, h.hi), ext(soft([(q.sb + g, q.u + (.02 if q.e else .08)), (q.sb + g - .03, low + .055), (q.xr - .05, low + .055), (q.xr + .015, low), (q.xf, low), (q.xf, q.u + (.02 if q.e else .08))], [.01, .008, .06, .06, .025, .03]), SIDE, .28, 1, .010), .016)
        m.two(skin("SILL", "greypaint", sill, .0068 if m.close else .0075, most=None if m.close else .00048 if q.e else .0006))
    lighter(m, [box(q.sb - .3, q.xf, -yi + .006, yi - .006, q.u, q.d - .01)])
    # ---- its name, two signs
    name = ("FR E%d" if q.e else "FR %dD" if v.drive == "truck_diesel" else "FR %dG") % round(v.lifts * 10)
    zn = low + .06 + (q.d - low) * (.30 if q.e else .24)
    hh = .058 * q.k ** .5
    xn = (q.sb + q.xr) / 2 - .01
    rows = []
    beside = xn - wide(name, hh) / 2 - q.sb > .10                                        # room for them behind the name: one over the other
    zh = zn + (.012 if beside else hh * .5 + .050)
    xh = max(q.sb + .06, float(np.interp(zh + .08, (low + .06, q.d - .08), (q.sb - .03, q.st + .02))) + .055)          # the cover's edge leans
    for s in (1, -1):
        for what, sz, x, z in ((name, hh, xn, zn), ("hook", .036, xh, zh), ("warn", .042, xh + (0 if beside else .050), zh + (.056 if beside else 0))):
            p, n = hit(h, (x, s * 1.5, z), (0, -s, 0))
            if m.close or what == name:
                rows.append((what, sz, p, n))
    L.signs(m, rows)


MODULES = (Body("truck_small", "Small forklift", body, budget=MOST, asks=ASKS), Weight("truck_small_covers", "Side covers", flanks, budget=FLANKS, asks=ASKS))
