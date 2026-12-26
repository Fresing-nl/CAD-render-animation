"""The small dumpers' tubs (task 0891f): one that tips over the front end, one that turns on a ring first.

A tub = two outlines, across and along, both with their welded corners round; its hinge is at 0 and it tips over + x. One cylinder with one stage stands
between the frame and an eye close to the hinge.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, cross, m3, prism, solid
from ..machines import bent
from ._kit import Arm, Bench, Move, Node, Put, Ram, Rig, Shape, hose
from .dumper_beds import shine

FLAT_SHARE = .35                                                      # this much of the rim behind is level, then it falls to the lip


class Tub:
    """``sizes`` = its back, its lip, the floor's underside, the back's top, the lip's height, half the width of the floor, half of the top, how high the narrow
    part between the tyres goes (the floor: it widens from there), the plate."""
    def __init__(self, v):
        k = self.k = v.r
        self.xr, self.xf, self.z0, self.z1, self.zl, self.a, self.w, self.zn, self.t = v.sizes[:9]
        z0, z1, a, w, zn = self.z0, self.z1, self.a, self.w, self.zn
        up = .6                                                       # drawn on past the rim, cut off there
        sl = min((w - a) * .72, .30 * k)                              # the slope over the tyre
        if zn > z0 + .02:
            half = [(a - .04 * k, z0), (a, z0 + .06 * k), (a, zn), (a + sl, zn + .16 * k), (w + (w - a - sl) * up / max(z1 - zn, .2), z1 + up)]
            r = [.05 * k, .06 * k, .10 * k, .14 * k, 0]
        else:
            half = [(a, z0), (a + sl, z0 + .20 * k), (w + (w - a - sl) * up / max(z1 - z0 - .2 * k, .2), z1 + up)]
            r = [.10 * k, .16 * k, 0]
        self.across, self.ra = np.array(half + [(-y, z) for y, z in half[::-1]]), np.array(r + r[::-1])
        self.back = .16 * (z1 - z0)                                   # its back leans
        fl = min(.24 * k, self.xf * .35)
        xm = self.xm = self.xr + FLAT_SHARE * (self.xf - self.xr)
        low = self.zl - .05 * k                                       # the lip's underside
        self.along = np.array([(self.xr + self.back, z0), (fl, z0), (self.xf, low), (self.xf, self.zl), (xm, z1), (self.xr, z1)])
        self.rl = np.array([.13, .55, 0, 0, .5, 0]) * k
        t, d = self.t, (low - z0) / (self.xf - fl)
        out = self.xf + .5
        self.inside = np.array([(self.xr + self.back + t, z0 + t), (fl - t * .3, z0 + t), (out, low + .5 * d + t * math.hypot(1, d)), (out, z1 + 1), (self.xr + t - .16, z1 + 1)])
        self.ri = np.array([.13, .55, 0, 0, 0]) * k

    @staticmethod
    def bent(P, r):
        return X.less(rounded(P, r, 12), .003) if K.close() else K.rounded(P, r, 7) if X.near() else np.asarray(P, float)

    @staticmethod
    def in_(o, d):
        return K._ccw(np.asarray(max(cross(o).offset(-d, m3.JoinType.Miter, 4.0).to_polygons(), key=lambda p: abs(cross(p).area()))))

    def lines(self) -> tuple:
        o, a, i = (rounded(P, r, 40) for P, r in ((self.across, self.ra), (self.along, self.rl), (self.inside, self.ri)))
        return (o, FRONT), (a, SIDE), (self.in_(o, self.t), FRONT), (i, SIDE)

    def room(self, less=0.0):
        long = self.bent(self.inside, self.ri)
        return prism(cross(self.in_(self.bent(self.across, self.ra), self.t + less)), FRONT, self.xr - 1, self.xf + 1) ^ prism(cross(self.in_(long, less) if less else long), SIDE, -2, 2)

    def width_at(self, z):
        P = self.across[:len(self.across) // 2]
        return float(np.interp(z, P[:, 1], P[:, 0]))


@drawn
def tub(v):
    """Its sheets, the bright inside, the round rim, ribs outside."""
    b, f, near = Bench(v), Tub(v), X.near()
    k, xr, xf, z0, z1, zl, xm = f.k, f.xr, f.xf, f.z0, f.z1, f.zl, f.xm
    o, a = f.bent(f.across, f.ra), f.bent(f.along, f.rl)
    outer = prism(cross(o), FRONT, xr - .1, xf + .1) ^ prism(cross(a), SIDE, -2, 2)
    b.add(shine(solid("TUB", "body", outer - f.room(), 32), *(f.lines() if near else ())))
    if near:
        cut = [(xr - .3, z0 - 1), (xf - .02 * k, z0 - 1), (xf - .02 * k, zl - .10 * k), (xm, z1 - .10 * k), (xr - .3, z1 - .10 * k)]
        b.add(shine(solid("TUB LINING", "worn", (f.room() - f.room(.003)) ^ prism(cross(cut), SIDE, -2, 2), 32), *((f.in_(P, .003), F) for P, F in f.lines()[2:])))
        # the rim: a round bar along one side from the lip, round the back, along the other side
        side = [(x, f.width_at(z) - .012 * k, z) for x, z in ((xf - .01, zl), (xm, z1), (xr + .015 * k, z1))]
        P = [*side, *((x, -y, z) for x, y, z in side[::-1])]
        b.add(tube("TUB RIM", "body", bent(P, .09 * k, pick(9, 7, 1)), .024 * k, pick(12, 6, 3)))
        wl = f.width_at(zl)
        b.add(X.slab("TUB LIP", "worn", [(xf - .015, -wl + .02 * k), (xf + .020 * k, -wl + .10 * k), (xf + .020 * k, wl - .10 * k), (xf - .015, wl - .02 * k)], TOP, zl - .052 * k, zl - .028 * k, pick(.004, 0, 0), seg=1))
        # ribs: from over the tyres up to under the rim
        low = max(f.zn + .02 * k, z0 + .06 * k)
        ring = (cross(f.in_(o, -.040 * k)) - cross(f.in_(o, .003))) ^ m3.CrossSection([[(-2, low), (2, low), (2, z1 - .03 * k), (-2, z1 - .03 * k)]])
        ring = ring.simplify(pick(.0008, .008, .02))
        under = prism(cross([(xr - 1, z0 - 1), (xf + 1, z0 - 1), (xf, zl - .05 * k), (xm, z1 - .05 * k), (xr - 1, z1 - .05 * k)]), SIDE, -2, 2) ^ prism(cross(a), SIDE, -2, 2)
        for u in (.16, .42, .66):
            x = xr + u * (xf - xr)
            b.add(solid("TUB RIB", "body", prism(ring, FRONT, x - .026 * k, x + .026 * k) ^ under, 30))
        for y in (-.55 * f.a, .55 * f.a):                             # the back's stiffeners
            b.add(X.slab("TUB RIB", "body", [(xr + .012 * k, z1 - .07 * k), (xr + f.back * .85, z0 + .14 * k), (xr + f.back * .85 - .045 * k, z0 + .16 * k), (xr - .030 * k, z1 - .07 * k)], SIDE, y - .02 * k, y + .02 * k, 0))
    zn = max(f.zn, z0)
    b.boxes = [((xf - xr - .25 * k, 2 * f.w, (zl + z1) / 2 - zn), ((xf + xr) / 2 - .05 * k, 0, ((zl + z1) / 2 + zn) / 2)), ((.6 * (xf - xr), 2 * f.a, .2 * k), (xr + .42 * (xf - xr), 0, z0 + .1 * k))]
    return b.done()


@drawn
def feet(v):
    """What is welded under a tub: plates at its hinge, plates for the cylinder's eye. ``sizes`` = its floor's underside, half the hinge's width, the cylinder's
    eye (x, y, z), how thick the cylinder is."""
    b, k = Bench(v), v.r
    z0, half, ex, ey, ez, e = v.sizes
    n, near = pick(7, 3, 1), X.near()
    for s in BOTH:
        for q in BOTH if near else (0,):
            y = s * half + q * .048 * k
            b.add(X.slab("TIP EAR", "body", rounded([(-.055 * k, -.055 * k), (.055 * k, -.055 * k), (.13 * k, z0 + .012 * k), (-.17 * k, z0 + .012 * k)], [.052 * k, .052 * k, 0, 0], n), SIDE, y - .010 * k, y + .010 * k, pick(.003, 0, 0), seg=1))
        if near:
            b.add(*X.flat(X.pin("TIP PIN", (0, s * half, 0), .078 * k, .026 * k, s, 60, side=(s,))))
        if ey or s > 0:
            for q in BOTH if near else (0,):
                y = s * ey + q * (e * 1.35 + .012 * k)
                b.add(X.slab("CYLINDER EAR", "body", rounded([(ex - .05 * k, ez - .05 * k), (ex + .05 * k, ez - .05 * k), (ex + .12 * k, z0 + .012 * k), (ex - .12 * k, z0 + .012 * k)], [.048 * k, .048 * k, 0, 0], n), SIDE, y - .008 * k, y + .008 * k, pick(.003, 0, 0), seg=1))
            if near:
                b.add(*X.flat(X.pin("CYLINDER PIN", (ex, s * ey, ez), e * 1.35 + .040 * k, .020 * k, s, -90, side=(s,))))
    return b.done()


@drawn
def stand(v):
    """What a tub stands on: two posts with the hinge's eyes and the cylinder's foot between them; with ``count`` = 1 they stand on a plate over a ring that
    turns. ``sizes`` = half the hinge's width, the foot (x, y, z), how thick the cylinder is, how deep the posts reach, the ring's x, how deep it lies; the hinge is at 0."""
    b, k, near = Bench(v), v.r, X.near()
    half, fx, fy, fz, e, deep, x0, low = v.sizes
    n = pick(7, 3, 1)
    for s in BOTH:
        b.add(X.slab("HINGE POST", "chassis", rounded([(.050 * k, -deep), (.060 * k, .03 * k), (0, .058 * k), (-.060 * k, .03 * k), (-.20 * k, -deep)], [.0, .05 * k, .05 * k, .04 * k, 0], n), SIDE, s * half - .030 * k, s * half + .030 * k, pick(.004, 0, 0), seg=1))
        if fy or s > 0:
            for q in BOTH if near else (0,):
                y = s * fy + q * (e * 1.35 + .012 * k)
                b.add(X.slab("CYLINDER FOOT", "chassis", rounded([(fx - .05 * k, fz + .05 * k), (fx - .09 * k, -deep), (fx + .09 * k, -deep), (fx + .05 * k, fz + .05 * k)], [.048 * k, 0, 0, .048 * k], n), SIDE, y - .009 * k, y + .009 * k, pick(.003, 0, 0), seg=1))
            if near:
                b.add(*X.flat(X.pin("CYLINDER PIN", (fx, s * fy, fz), e * 1.35 + .036 * k, .020 * k, s, 90, side=(s,))))
    if v.count:
        wide = max(half + .06 * k, .24 * k)
        a = min(fx - .12 * k, x0 - .22 * k)
        b.add(X.slab("TURNTABLE", "chassis", rounded([(a, -wide), (.10 * k, -wide), (.10 * k, wide), (a, wide)], .06 * k, pick(6, 2, 1)), TOP, -deep - .030 * k, -deep + .004, pick(.004, 0, 0), seg=1))
        top = low - deep - .030 * k                                   # a column up from the ring, plates between it and the arm
        b.add(X.revolve("TURNING RING", "castiron", [(0, 0), (.235 * k, 0), (.235 * k, .028 * k), (.205 * k, .034 * k), (.150 * k, .060 * k), (.135 * k, top), (0, top)], pick(48, 20, 7), "z", 40).moved(t=(x0, 0, -low)))
        if near:
            b.add(*(X.slab("TURNTABLE", "chassis", [(x0 + .05 * k, -deep - .02 * k), (x0 + .05 * k, -low + .10 * k), (x0 + .16 * k, -low + .10 * k), (-.02 * k, -deep - .06 * k), (-.02 * k, -deep - .02 * k)], SIDE, s * .10 * k - .010 * k, s * .10 * k + .010 * k, 0) for s in BOTH))
    return b.done()


def rig(turns):
    def make(v, base) -> Rig:
        n = dict(v.n)
        k = v.tyre_r / .53
        x, _y, z = v.arm                                              # z = the front frame's top + 0.10 k: the hinge of a tub that only tips
        W, wi = v.width / 2, v.width / 2 - v.tyre_w
        z0, r = .135 * k, .046 * k                                    # the floor over the hinge; the cylinder
        d = .75 * W                                                   # on a turntable the hinge stands this far from the ring's middle: turned, the tub tips beyond the tyre
        if turns:
            x = d
        deep = .10 * k                                                # down to the frame's top, or to the turntable's plate over the tyres
        hz = 2 * v.tyre_r + .085 * k + deep if turns else z
        half = min(.20 * k, wi - .10 * k)
        lip = v.face - x
        back = -.78 * k - d if turns else v.waist + .22 * k - x
        top = n["tub"] - hz + (.32 * k if turns else 0)
        if turns:                                                     # narrower, all of it above the tyres: it turns to both sides
            sizes = (back, lip, z0, top, z0 + (top - z0) * .62, W * .50, W * .79, 0.0, .020)
            foot, eye = (-.80 * k, 0.0, -.02 * k), (-.36 * k, 0.0, .03 * k)
        else:
            sizes = (back, lip, z0, top, z0 + (top - z0) * .60, wi - .045 * k, W - .05, 2 * v.tyre_r + .05 * k - hz, .020)
            foot, eye = (-1.12 * k, 0.0, -.02 * k), (-.50 * k, 0.0, .03 * k)
        on, nodes, at = base, [], (x, 0.0, hz)
        if turns:
            nodes.append(Node("turntable", "Turntable", base, (0.0, 0.0, z), "z", lambda p, at_: p["turn"]))
            on = "turntable"
        nodes.append(Node("tub", "Tub", on, at, "y", lambda p, at_: -p["tip"]))
        R = lambda *q: tuple(round(float(a), 4) for a in q)           # noqa: E731
        P = lambda q: tuple(np.add(at, q).tolist())                   # noqa: E731
        puts = [Put("site_stand", {"sizes": R(half, *foot, r, deep, -d, hz - z + .07 * k), "r": round(k, 4), "count": int(turns)}, on, at, "arm"), Put("site_tub", {"sizes": R(*sizes), "r": round(k, 4)}, "tub", at, "arm"),
                Put("tub_feet", {"sizes": R(z0, half, *eye, r), "r": round(k, 4)}, "tub", at, "arm")]
        ys, zs = min(.24 * k, wi - .08 * k) + .075 * k, .56 * k       # the steering cylinder, on the left of the hinge
        rams = [Ram("tip", "Tipping cylinder", (on, P(foot)), ("tub", P(eye)), r), Ram("steer", "Steering cylinder", ("body", (v.waist - .34 * k, ys, zs)), (base, (v.waist + .30 * k, ys, zs)), .030 * k, (0.0, 0.0, 1.0))]
        lines = [hose(f"waist_hose_{i + 1}", "Hose over the hinge", "body", ("body", (v.waist - .20 * k, (.04 - .08 * i) * k, .812 * k)), (.6, 0, .8), (base, (v.waist + .30 * k, (.04 - .08 * i) * k, z - .10 * k)), (-.35, 0, .94), .011 * max(k, .8), 1.08) for i in range(2)]
        return Rig([TURN, TIP] if turns else [TIP], nodes, puts, rams, lines, None, [("tub", P((a, s * sizes[6], b))) for s in BOTH for a, b in ((lip, sizes[4]), (back, top))],
                   [("tub", P((back + (lip - back) * q, s * sizes[6], top + (sizes[4] - top) * q))) for s in BOTH for q in np.linspace(0, 1, 13).tolist()] if turns else [])
    return make


TIP, TURN = Move("tip", "Tub tipped", 0.0, 60.0, "°", 1.0), Move("turn", "Tub turned", -90.0, 90.0, "°", 1.0)
ASKS = ("arm", "face", "width", "tyre_r", "tyre_w", "waist", "n")
MODULES = (
    Arm("site_tub", "Tub tips forward", None, weight=5, asks=ASKS, rig=rig(False), moves=(TIP,), head=""), Arm("site_turntable", "Tub on a turntable", None, weight=3, asks=ASKS, rig=rig(True), moves=(TURN, TIP), head=""),
    Shape("site_tub", "Tub", tub, asks=("sizes", "r")), Shape("tub_feet", "The tub's eyes", feet, asks=("sizes", "r")), Shape("site_stand", "What the tub stands on", stand, asks=("sizes", "r", "count")))
