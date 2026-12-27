"""The small site dumper's two halves (task 0891f, round 2): behind the hood over the engine, the driver's platform and the leaning desk with the steering
wheel, the cast tail; in front the short frame with the lamps under the tub. And its open place: a seat under a roll bar that folds.

The outlines are read off the drawings of a 6-tonner and of a 1.5-tonner (tasks/0891/REF-dumpers.md): metres from the front edge of the driver's room, over
its floor. ``k`` = this one's size against the 6-tonner's, by its tyres; what hands and feet touch stays as large as they are.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, m3, prism, rbox, solid
from ..machines import bent
from ._kit import Bench, Body, Field, Mount, Option, Place, Run, Shape
from . import dumper_forms as D
from .bodies import SIZES
from .dumper_bodies import hinge_plate
from .earth_cabs import driver, seat
from .earth_wheels import four
from .runs import ROWS


def frame(b, k, xh, x1, z0, z1, yf, fork, name):
    """Two plates from the hinge to ``x1``, the plate behind the hinge, the hinge's half: a ``fork`` or the eye between."""
    s = 1 if x1 > xh else -1
    xa = xh + s * .20 * k
    for q in BOTH:
        b.add(X.slab(name, "greypaint", rounded([(xa, z0), (x1, z0 + .02 * k), (x1, z1 - .02 * k), (xa, z1)], .03 * k, pick(4, 1, 1)), SIDE, *sorted((q * (yf - .014), q * (yf + .010))), pick(.004, 0, 0), seg=1))
    b.add(rbox(name, "greypaint", (.03 * k, 2 * yf, z1 - z0), (xa + s * .012, 0, (z0 + z1) / 2), 0, 0), rbox(name, "greypaint", (.03 * k, 2 * yf, (z1 - z0) * .8), (x1 - s * .03, 0, (z0 + z1) / 2), 0, 0))
    for z in (z1 - .045 * k, z0 + .055 * k):
        for q in BOTH if fork else (0,):
            t = .012 * k if fork else .026 * k
            b.add(X.slab("HINGE PLATE" if fork else "HINGE EYE", "greypaint", hinge_plate(xa, xh, yf * .80, .070 * k), TOP, z + q * .045 * k - t, z + q * .045 * k + t, pick(.004, 0, 0), seg=1))
        if fork:
            b.add(tube("HINGE PIN", "castiron", [(xh, 0, z - .068 * k), (xh, 0, z + .068 * k)], .032 * k, pick(20, 9, 5)))
            b.add(*few(X.slab("HINGE PIN CAP", "castiron", K.circle(xh, 0, .052 * k, 20), TOP, z + .058 * k, z + .070 * k, .003), X.screw((xh, 0, z + .070 * k), (0, 0, 1), .018 * k)))


def halves(v):
    """(its size, half the room between the tyres, half the frames' width)."""
    k = v.tyre_r / .53
    wi = v.width / 2 - v.tyre_w
    return k, wi, min(.24 * k, wi - .08 * k)


class Spots:
    """Where the driver's things stand: ``x1`` = the front edge of the driver's room, ``s`` = the length behind it against the 6-tonner's."""
    def __init__(self, v):
        self.x1, self.z0 = v.seat[0] + v.room[0] / 2, v.floor
        self.s = s = (self.x1 - v.rear) / 1.838
        self.k = v.tyre_r / .53
        self.seat, self.hood, self.bar = (self.x1 - a - b * s for a, b in ((.640, .195), (.230, .275), (.540, .750)))

    def P(self, pts):
        return [(self.x1 + a, self.z0 + b) for a, b in pts]


DESK = ((.311, .002), (.040, .004), (-.156, .724), (-.214, .697), (-.251, .788), (-.113, .870))      # the desk's side: foot, back, the shelf under the wheel, its top
PEDALS = ((-.003, .004), (-.076, .103), (-.222, .004))


@drawn
def front(v):
    b, near = Bench(v), X.near()
    k, wi, yf = halves(v)
    zt, x1, W = v.arm[2] - .10 * k, .16 * k, v.width / 2
    frame(b, k, v.waist, x1, .43 * k, zt, yf, False, "FRONT FRAME")
    b.add(rbox("AXLE SEAT", "castiron", (.24 * k, 2 * yf + .10 * k, .10 * k), (0, 0, v.tyre_r + .11 * k), 0, 0), X.slab("FRONT FRAME", "greypaint", [(v.waist + .24 * k, -yf), (x1, -yf), (x1, yf), (v.waist + .24 * k, yf)], TOP, zt - .014, zt, 0))
    if near:
        b.add(*(rbox("CYLINDER FOOT", "greypaint", (.09 * k, .11 * k, .018 * k), (v.waist + .30 * k, yf + .055 * k, .62 * k + q * .036 * k), 0, 0) for q in BOTH))
    # ---- the box across in front of the axle, between the tyres: the lamps look out of it under the tub's lip
    yo, xa, xb, za, zb = wi - .035, .14 * k, .40 * k, v.tyre_r - .04 * k, zt + .045 * k
    o = rounded([(xa, za + .02 * k), (xb - .05 * k, za), (xb, za + .06 * k), (xb, zb - .03 * k), (xb - .03 * k, zb), (xa, zb)], .02 * k, pick(4, 1, 1)) if near else [(xa, za), (xb, za), (xb, zb), (xa, zb)]
    b.add(X.slab("LAMP BEAM", "greypaint", o, SIDE, -yo, yo, pick(.008, 0, 0), seg=pick(2, 1, 1)))
    if near:
        o = rounded([(-.40 * yo, za + .05 * k), (.40 * yo, za + .05 * k), (.40 * yo, zb - .05 * k), (-.40 * yo, zb - .05 * k)], .02, pick(4, 1, 1))
        b.add(X.slab("LAMP BEAM", "blackpaint", o, FRONT, xb - .004, xb + .006, pick(.003, 0, 0), seg=1))
        for i, z in enumerate((.10, .20)):                            # its towing eye and a hook plate
            b.add(*few(X.slab("TOW JAW", "castiron", rounded([(xb, -.07 * k), (xb + .085 * k, -.045 * k), (xb + .085 * k, .045 * k), (xb, .07 * k)], .02, 3), TOP, za + z * k, za + (z + .024) * k, .003, seg=1)))
        for s in BOTH:
            c, y = "L" if s > 0 else "R", s * yo * .72
            zl, r = (za + zb) / 2, min(.080 * k, .24 * yo, .36 * (zb - za))
            D.round_lamp(b, "HEAD LAMP", f"dipped.{c}", "dipped", (xb + .010, y, zl), (1, 0, 0), r)
            b.lamp("TURN LAMP", f"indicator_front.{c}", "indicator", (.022, .035, .8 * r), (xb + .008, s * (yo - .028), zl), (1, 0, 0), .006, "lens_amber", function="left" if s > 0 else "right")
    return b.done()


def hood(b, k, xh, xr, zt, zb, yh, badge):
    """The cover over the engine from its straight front ``xh`` back to ``xr``: one skin, its corners round, its back falling; slots in its sides and its back."""
    near, long = X.near(), xh - xr
    r = min(.075 * k, .28 * (zt - zb))
    half = [(-xh, yh, 0), (-xr - .16 * k, yh, .5), (-xr, yh - .06 * k, min(.17 * k, .4 * long)), (-xr + .02 * k, yh * .45, .9)]
    fall = lambda u: .035 * k * D.over((u + xh - .25 * long) / long, .15)      # noqa: E731    its top falls a little to the back

    def laid(d):
        def to(V):
            u, y, z = V.T
            t = (z - zb) / (zt - zb)
            return np.stack([-(u - .045 * k * t * D.step(u, -xh + .3 * long, -xr) - d), -y, z - fall(u) * D.step(t, .2, 1)], 1)
        return to
    M = D.blown(half, r, zb, zt, laid(0), .10, pick(8, 3, 1), pick(3, 1, 1), 0, seg=pick(5, 2, 1))
    if not near:
        b.add(D.piece("HOOD", "body", M))
        return
    dark = D.blown([(a - (.012 if i > 1 else 0), w - .012, max(e - .012, 0)) for i, (a, w, e) in enumerate(half)], max(r - .012, .02), zb + .002, zt - .012, laid(0), .14, pick(4, 2, 1), 1, 0, seg=pick(4, 2, 1))
    la, lz = (xr + .20 * k, min(xr + .56 * k, xh - .12 * k)), (zb + .22 * (zt - zb), zb + .74 * (zt - zb))
    if la[1] - la[0] > .12:                                           # upright slots at the back of its sides, leaning like the tail
        n = pick(5, 3, 1)
        w = (la[1] - la[0]) / n
        for s in BOTH:
            C = m3.Manifold.batch_boolean([D.cut(rounded([(la[0] + i * w + .02, lz[0]), (la[0] + (i + .55) * w + .02, lz[0]), (la[0] + (i + .55) * w - .02, lz[1]), (la[0] + i * w - .02, lz[1])], .010, pick(3, 1, 1)), SIDE, s * yh * .5, s * 3) for i in range(n)], m3.OpType.Add)
            M = M - C
            b.add(D.piece("LOUVRE", "dark", dark ^ C))
    gy = yh - .24 * k
    C = m3.Manifold.batch_boolean([D.cut(rounded([(-gy, a), (gy, a), (gy, a + .4 * h), (-gy, a + .4 * h)], .008, pick(3, 1, 1)), FRONT, xr - 1, xr + .30 * k) for h in [(lz[1] - lz[0]) / 4] for a in np.arange(4) * h + lz[0]], m3.OpType.Add)
    M = M - C
    b.add(D.piece("LOUVRE", "dark", dark ^ C), D.piece("HOOD", "body", M))
    if K.close():
        room = max(xh - la[1] - .10 * k, .2 * long)
        for s in BOTH if room > .34 * k else ():
            b.add(*X.badge(badge, xh - .05 * k - room, xh - .05 * k, zb + .30 * (zt - zb), zb + .66 * (zt - zb), s * yh, s, .12 * k))
        b.add(X.slab("COVER LATCH", "blackpaint", rounded([(-.05, zb + .02), (.05, zb + .02), (.05, zb + .05), (-.05, zb + .05)], .008, 3), FRONT, xr + .004, xr + .024, .003))


def weight(b, k, xr, xc, yw, zu, zc, zl):
    """The cast tail round the back under the hood, the lamps in its corners, its towing pin."""
    near = X.near()
    half = [(-xc, yw, 0), (-xr - .20 * k, yw, .6), (-xr, yw - .10 * k, .10 * k), (-xr + .012, yw * .5, 1.5)]
    to = lambda V: np.stack([-(V[:, 0] - (.27 * k * np.maximum(1 - (V[:, 2] - zu) / (.13 * k), 0) + .10 * k * (V[:, 2] - zu) / (zc - zu)) * D.step(V[:, 0], -xc, -xr)), -V[:, 1], V[:, 2]], 1)      # noqa: E731
    b.add(D.piece("COUNTERWEIGHT", "greypaint", D.blown(half, .025 * k, zu, zc, to, .12, 1, pick(5, 2, 1), .03 * k)))
    if near:
        jaw = rounded([(xr + .10, -.09 * k), (xr + .10, .09 * k), (xr - .070 * k, .06 * k), (xr - .070 * k, -.06 * k)], .02, 2)
        zj = zu + .30 * (zc - zu)
        b.add(*(X.slab("TOW JAW", "castiron", jaw, TOP, zj + z * k, zj + (z + .025) * k, pick(.004, 0, 0), seg=1) for z in (0, .10)), tube("TOW PIN", "steel", [(xr - .036 * k, 0, zj - .03 * k), (xr - .036 * k, 0, zj + .18 * k)], .014 * k, pick(14, 7, 4)))
        for s in BOTH:
            y, h = s * (yw - .20 * k), .055 * k
            b.add(rbox("REAR LAMP CASE", "blackpaint", (.05, .17 * k, 1.5 * h), (xr + .036 * k, y, zl), .006 if K.close() else 0, 1))
            for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                b.lamp("REAR LAMP", f"{nm}.{'L' if s > 0 else 'R'}", fn, (.014, .046 * k, h), (xr + .036 * k - .030, y + s * (i - 1) * .051 * k, zl), (-1, 0, 0), .005, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))


def desk(b, q, ys):
    """The leaning desk with the steering wheel and the dials, a rail beside it, the pedals on their wedge."""
    near = X.near()
    o = q.P(DESK)
    if not near:
        b.add(X.slab("DESK", "greypaint", o, SIDE, -ys, ys, 0))
        return
    b.add(X.pressed("DESK", "greypaint", o, [.03, .05, .06, .02, .02, .09], SIDE, -ys, ys, .055, pick(8, 3, 1), pick(5, 2, 1)))
    P = q.P([(-.150, .848), (-.236, .778)])                           # the dials on its shelf
    t = K.unit(P[0][0] - P[1][0], 0, P[0][1] - P[1][1])
    n = np.array([t[2], 0, -t[0]]) * -1.0
    m = np.array([(P[0][0] + P[1][0]) / 2, 0, (P[0][1] + P[1][1]) / 2])
    R = np.stack([t, [0, 1.0, 0], np.cross(t, [0, 1.0, 0])], 1)
    if R[2, 2] < 0:
        R[:, 1:] *= -1
        n = R[:, 2]
    b.add(X.slab("DIALS", "gloss", rounded([(-.040, .05), (.040, .05), (.040, ys - .045), (-.040, ys - .045)], .01, pick(3, 1, 1)), K.FLAT, -.004, .005, pick(.003, 0, 0), seg=1).moved(R, m))
    b.add(*few(*(X.turned("SWITCH", "blackpaint", [(0, 0), (.011, 0), (.010, .012), (0, .012)], 12).moved(R @ np.array([[1, 0, 0], [0, 0, -1.0], [0, 1, 0]]), m + R @ np.array([.012, -.06 - .035 * i, .002])) for i in range(3))))
    # the wheel on its column, turned to the driver
    c, t = np.array([q.x1 - .220, 0, q.z0 + 1.000]), K.unit(-.50, 0, .866)
    R = np.stack([K.unit(*np.cross([0, 1.0, 0], t)), [0, 1.0, 0], t], 1)
    a = np.linspace(0, 2 * math.pi, pick(36, 16, 7), endpoint=False)
    b.add(tube("STEERING WHEEL", "rubber", np.stack([.190 * np.cos(a), .190 * np.sin(a), 0 * a], 1), .014, pick(9, 5, 3), closed=True).moved(R, c))
    spoke = rounded([(-.185, -.030), (-.05, -.045), (.045, -.180), (.088, -.168), (.060, -.02), (.060, .02), (.088, .168), (.045, .180), (-.05, .045), (-.185, .030)], [.01, .04, .01, .01, .04, .04, .01, .01, .04, .01], pick(4, 1, 1))
    b.add(X.slab("STEERING WHEEL", "blackpaint", spoke, K.FLAT, -.020, -.004, pick(.005, 0, 0)).moved(R, c), tube("COLUMN", "blackpaint", [c - t * .19, c - t * .012], .030, pick(14, 6, 4)), *few(X.revolve("STEERING KNOB", "plastic", [(0, 0), (.012, 0), (.012, .022), (.022, .040), (.022, .050), (.014, .060), (0, .062)], 14, "z").moved(t=(.10, .155, .010)).moved(R, c)))
    for s in BOTH:                                                    # the rail one climbs up by
        b.add(*X.pipe([(q.x1 + .19, s * (ys - .02), q.z0 + .12), (q.x1 + .16, s * (ys + .075), q.z0 + .20), (q.x1 - .02, s * (ys + .075), q.z0 + .74), (q.x1 - .13, s * (ys - .02), q.z0 + .76)], .014, .06, "blackpaint", "HAND RAIL", False, 6))
        o = q.P(PEDALS)
        yy = sorted((s * .07, s * min(.20, ys + .05)))
        b.add(X.slab("PEDAL", "blackpaint", o, SIDE, *yy, pick(.004, 0, 0), seg=1))


@drawn
def rear(v):
    b, W, near = Bench(v), v.width / 2, X.near()
    k, wi, yf = halves(v)
    q = Spots(v)
    R, xw = v.rear_r, -v.wheelbase
    open_ = v.place not in ("site_cab", "round_cab", "turning_cab")
    x1, xr, zf, zu = q.x1, v.rear, v.floor, v.under + .22 * k
    xe = v.waist - .185 * k                                                # the platform's front edge
    back = v.seat[0] - v.room[0] / 2
    xh = q.hood if open_ else back - .02
    zp = zf - .010
    zr = zp - .080 * k                                                # the frame's top
    # ---- the hinge and the box between the wheels
    frame(b, k, v.waist, v.waist - .60 * k, .43 * k, v.arm[2] - .10 * k, yf, True, "REAR FRAME")
    if near:
        b.add(*(rbox("CYLINDER FOOT", "greypaint", (.09 * k, .11 * k, .018 * k), (v.waist - .34 * k, yf + .055 * k, .62 * k + e * .036 * k), 0, 0) for e in BOTH))
    yb = min(wi - .035, .62 * k)
    xc = v.waist - .52 * k                                            # before it is room for the steering cylinder
    b.add(X.slab("REAR FRAME", "greypaint", [(xc + .02, .72 * k), (xe - .05 * k, .86 * k), (xe - .05 * k, zr), (xc + .02, zr)], SIDE, -yf, yf, pick(.006, 0, 0), seg=1))
    o = [(xc, zu), (xc, zr), (xr + .30 * k, zr), (xr + .30 * k, zu)]
    b.add(X.slab("REAR FRAME", "greypaint", o if not near else rounded(o, .03 * k, pick(4, 1, 1)), SIDE, -yb, yb, pick(.008, 0, 0), seg=1))
    b.add(rbox("AXLE SEAT", "castiron", (.24 * k, 2 * yf + .10 * k, .10 * k), (xw, 0, R + .11 * k), 0, 0))
    # ---- the plate one stands on, over the wheels to the tail, its edge turned down
    half = min(W - .10 * k, .98 * k)
    xk = min(back, xr + .46 * k)                                      # where the cast tail begins
    P = [(xk - .02, -half), (xe - .80 * k, -half), (xe - .42 * k, -half + .045), (xe, -half * .36), (xe, half * .36), (xe - .42 * k, half - .045), (xe - .80 * k, half), (xk - .02, half)]
    b.add(X.slab("PLATFORM", "greypaint", rounded(P, [0, 0, .06 * k, .08 * k, .08 * k, .06 * k, 0, 0], pick(5, 2, 1)) if near else P, TOP, zp - .070 * k, zp, pick(.010, .006, 0), seg=pick(2, 1, 1)))
    xt = (max(q.hood, back) if open_ else x1 + .02) + .03
    if near:
        o = rounded([(xt, -half + .06), (xe - .45 * k, -half + .06), (xe - .05 * k, -half * .34), (xe - .05 * k, half * .34), (xe - .45 * k, half - .06), (xt, half - .06)], .03, pick(3, 1, 1))
        b.add(X.slab("STEP TREAD", "rubber", o, TOP, zp - .002, zp + .006, 0))
    # ---- between the wheels: on both sides a step let into a box
    xs0, xs1 = xw + R + .10 * k, xe - .26 * k
    y0, y1 = max(yb - .01, yf + .17 * k), half - .015
    if xs1 - xs0 > .14 and y1 - y0 > .06:
        zs = v.under + .13 * k
        for s in BOTH:
            o = [(xs0, zs + .10 * k), (xs0 + .06 * k, zs), (xs1, zs), (xs1, zr + .02), (xs0, zr + .02)]
            M = prism(cross(rounded(o, .03 * k, pick(4, 1, 1)) if near else o), SIDE, *sorted((s * y0, s * y1)))
            if near:
                w = min(.46 * k, xs1 - xs0 - .08)
                xc = (xs0 + xs1) / 2 + .01
                for z in ((zs + .06 * k, zs + .24 * k), (zs + .29 * k, zr - .02 * k)):
                    if z[1] - z[0] > .06:
                        M = M - prism(cross(rounded([(xc - w / 2, z[0]), (xc + w / 2, z[0]), (xc + w / 2, z[1]), (xc - w / 2, z[1])], .02, pick(4, 1, 1))), SIDE, *sorted((s * max(y1 - .17, y0 + .02), s * (y1 + .1))))
                        b.add(*few([rbox("STEP TREAD", "zinc", (w - .05, .012, .006), (xc, s * (y1 - .025 - .03 * i), z[0] + .002), 0, 0) for i in range(min(4, int((y1 - y0) / .035)))]))
            b.add(solid("STEP BOX", "greypaint", M, 32))
    # ---- the hood, the cast tail under it
    zt, yh = v.deck, min(half - .10 * k, .66 * k)
    hood(b, k, xh, xr + .10 * k, zt, zp - .004, yh, f"FR {v.lifts:g}")
    weight(b, k, xr, xk, half, zu, zp + .06 * k, zp - .14 * k)
    if open_:
        desk(b, q, min(.245, half - .12))
    b.boxes = [((xh - xr - .1 * k, 2 * yh, zt - zp), ((xh + xr) / 2 + .05 * k, 0, (zt + zp) / 2)), ((xe - xr, 2 * yb, zp - zu), ((xe + xr) / 2, 0, (zp + zu) / 2))]
    return b.done()


# ------------------------------------------------------------------------------------------------- the open place
def bar_at(v) -> tuple:
    """(x of the roll bar's joints, half their distance, their height, its top, how far its foot stands behind them, how far its top before them)."""
    n = dict(v.n)
    if "face" in n and "tub0" not in n:                               # a site dumper: behind the seat, beside the hood
        x1 = v.seat[0] + v.room[0] / 2
        s = (x1 - (n["rear"])) / 1.838
        up = n["bar"] - v.floor
        return x1 - .540 - .750 * s, min(.50, v.room[1] / 2 - .05), v.floor + (.56 if s > .8 else .60) * up, n["bar"], (.18 * min(s, 1)) if s > .8 else 0.0, .22
    return v.seat[0] - v.room[0] / 2 + .06, min(.46, v.room[1] / 2 - .05), v.floor + 1.02, n["bar"], 0.0, .10


@drawn
def open_place(v):
    b, near = Bench(v), X.near()
    x, y, zj, zt, foot_, lean_ = bar_at(v)
    z0, r = v.floor, .036
    m = Model([])
    if "tub0" in dict(v.n):                                           # its own machine has no desk: column, pedals and all
        small = v.room[1] < 1.05
        s = .36 if small else .42
        reach = v.room[0] - .06 - s - .055 - .015                     # from the seat's middle to the back of the shield
        foot = min(max((reach - .455) / .345, .30), 1.0)
        driver(m, x + s, 0.0, z0, not small, 0 if small else -1, .9 if small else 1.0, foot=foot, near_=max(.455 + .345 * foot - reach, 0.0))
        b.add(X.pressed("SEAT BASE", "blackpaint", [(x + .02, z0), (x + .62, z0), (x + .58, z0 + .20), (x + .02, z0 + .20)], .03, SIDE, -.24, .24, .02, pick(5, 2, 1), pick(3, 1, 1)))
    else:                                                             # the seat stands on the hood's front, a box with the levers beside it
        q = Spots(v)
        zs = v.deck
        slim = .9 if v.room[1] < 1.05 else 1.0
        seat(m, q.seat, 0.0, zs + .11, slim)
        b.add(X.pressed("SEAT BASE", "blackpaint", [(q.hood + .010, zs - .16), (q.hood + .010, zs + .02), (q.seat + .20, zs + .085), (q.seat - .24, zs + .085), (q.seat - .24, zs - .16)], [.02, .04, .03, .03, .02], SIDE, -.25 * slim, .25 * slim, .02, pick(5, 2, 1), pick(3, 1, 1)))
        if near:
            yy = -(.25 * slim + .085)
            b.add(X.pressed("CONSOLE", "greypaint", [(q.hood + .015, zs - .10), (q.hood - .01, zs + .22), (q.seat - .16, zs + .27), (q.seat - .20, zs - .10)], [.02, .05, .05, .02], SIDE, yy - .075, yy + .075, .02, pick(5, 2, 1), pick(3, 1, 1)))
            c = np.array([q.hood - .09, yy, zs + .225])
            b.add(*few(X.revolve("LEVER BOOT", "rubber", [(0, 0), (.038, 0), (.034, .014), (.026, .022), (.028, .030), (.016, .040), (0, .044)], 14, "z", 50).moved(t=c), tube("LEVER", "blackpaint", [c + [0, 0, .02], c + [.02, 0, .13]], .007, 8), tube("LEVER", "plastic", [c + [.018, 0, .11], c + [.022, 0, .145], c + [.030, 0, .195]], [.016, .024, .014], 12)))
            for s in BOTH:                                            # a hoop at each hip
                y_ = s * (.25 * slim + (.17 if s < 0 else .05))
                b.add(*X.pipe([(q.hood + .12, y_, z0 + .005), (q.hood + .12, y_, zs + .22), (q.hood - .16, y_, zs + .26), (q.hood - .22, y_, zs - .02)], .015, .07, "blackpaint", "HAND RAIL", False, 6))
    b.out += m.parts
    b.lamps += m.lamps
    # the lower posts, then the bow on its two joints
    n, side = pick(8, 6, 1), pick(16, 7, 4)
    for s in BOTH:
        b.add(tube("ROLL BAR", "blackpaint", [(x - foot_, s * y, z0 - .03), (x, s * y, zj)], r, side), rbox("ROLL BAR FOOT", "blackpaint", (.15, .13, .014), (x - foot_, s * y, z0 + .001), 0, 0))
        if near:
            b.add(*(X.slab("BAR EAR", "blackpaint", rounded([(x - .050, zj - .11), (x + .050, zj - .11), (x + .055, zj + .05), (x - .045, zj + .06)], .035, pick(6, 2, 1)), SIDE, s * y + q_ * (r + .006) - .005, s * y + q_ * (r + .006) + .005, 0) for q_ in BOTH), tube("BAR PIN", "zinc", [(x, s * y - .060, zj), (x, s * y + .060, zj)], .012, pick(12, 6, 4)))
    up = zt - zj
    a = 0.0
    if v.bar == "folded":                                             # folded, it hangs down behind the hood, or lies on it
        a = -math.pi / 2 - math.asin(min(max((zj - v.deck - .02) / up, 0), .5))
    R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1.0, 0], [-math.sin(a), 0, math.cos(a)]])
    P = [(0, y, .0), (lean_ * .82, y, up * .86), (lean_, y, up - r), (lean_, -y, up - r), (lean_ * .82, -y, up * .86), (0, -y, 0)]
    bow = [tube("ROLL BAR", "blackpaint", bent(P, .15, n), r, side)]
    if near:
        bow.append(tube("ROLL BAR", "blackpaint", [(lean_ * .70, -y + .01, up * .73), (lean_ * .70, y - .01, up * .73)], .018, pick(12, 6, 4)))
    b.add(*(p.moved(R, (x, 0, zj)) for p in bow))
    b.boxes = [((.5, .5, .8), (v.seat[0], v.seat[1], z0 + .45))]
    if v.seat[1]:                                                     # the driver sits to one side
        b.out = [p.moved(t=(0, v.seat[1], 0)) for p in b.out]
    return b.done()


def bar_mounts(v):
    x, y, _zj, zt, _f, lean_ = bar_at(v)
    return {} if v.bar == "folded" else {"roof_front": Mount((x + lean_, v.seat[1], zt), (0, 0, 1), y - .14)}


def fits(v) -> list:
    """The cast tail stands right behind the rear tyres, the tub's posts between the front ones."""
    n = dict(v.n)
    most = round(max(n["wheelbase"], .03 - n["rear"] - .46 * v.rear_r / .53 - v.rear_r), 2)
    out = [] if v.wheelbase < most + 1e-6 else [(f"On a longer wheelbase the rear tyres would touch the tail: this one has at most {most:.2f} m", ("wheelbase",))]
    least = round(.96 * n["width"], 2)
    return out + ([] if v.width > least - 1e-6 else [(f"A narrower one has no room for the turning tub between its front tyres: this one is at least {least:.2f} m wide", ("width",))])


MODULES = (
    Body("site_dumper", "Hood behind the driver", rear, weight=5, asks=(*SIZES, "n", "waist", "lifts", "top", "place"), base="site_front"), Shape("site_front", "Site dumper's front half", front, asks=(*SIZES, "n", "waist")),
    Place("roll_bar", "Seat under a roll bar", open_place, weight=6, asks=("floor", "seat", "room", "n", "deck", "rear", "tyre_r"), mounts=bar_mounts, roof=False, high=lambda v: bar_at(v)[3] if v.bar == "up" else bar_at(v)[2] + .16, fields=(Field("bar", "Roll bar", (Option("up", "Up", 5), Option("folded", "Folded", 1))),)),
    Run("four_site", "Four, tyres with bars", None, weight=5, fits=fits, asks=(*ROWS, "n"), wheels=four, steers=("bent",), angle={"bent": 30.0}, shapes={"wheel": "site_wheel", "axle": "earth_axle"}))
