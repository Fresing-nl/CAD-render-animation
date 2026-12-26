"""A mixer that loads itself (task 0891g): a drum with spirals inside on a frame that turns on the chassis and tips, a loading shovel with a gate on two arms, four
equal wheels that all steer, the driver in front on the left beside the drum's mouth, a chute that folds out.

The drum is drawn lying level along x with its mouth forward, from the hinge ``At.hinge`` it tips about: (``u`` along it, ``h`` over it). As it drives the mouth is
``REST`` degrees up and the whole of it turned ``ASIDE`` to the right, so that the cab stays clear.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, prism, rbox, solid
from ..machines import bent
from . import earth_wheels as EW, power_kit as P
from ._kit import Arm, Bench, Body, Extra, Field, Move, Node, Option, Put, Ram, Rig, Run, Shape
from .loader_bodies import fender, ladder, lamp, louvres
from .site_shell import letters

ASKS = ("rear", "nose", "under", "floor", "deck", "width", "wheelbase", "top", "tyre_r", "tyre_w", "arm", "n")
REST, ASIDE, TIPS = 15.0, 14.0, 23.0
SHELL = ((-1.62, 0.0), (-1.62, .42), (-1.47, .72), (-1.04, 1.0), (-.22, 1.0), (1.10, .53), (1.90, .48))         # the drum: (u, r), as shares
DRUM = (Move("drum_turn", "Drum turned on the frame", 0.0, 180.0, "°", 5.0), Move("drum_tip", "Drum's mouth lowered", 0.0, TIPS, "°", 1.0), Move("drum_spin", "Drum turned round", -360.0, 360.0, "°", 5.0), Move("chute", "Chute folded out", 0.0, 140.0, "°", 5.0))
ARM = (Move("raise", "Shovel's arms at", -34.0, 64.0, "°", 1.0, -30.0), Move("tip", "Shovel tipped back", -65.0, 15.0, "°", 1.0, 0.0), Move("gate", "Shovel's gate open", 0.0, 70.0, "°", 2.0))


class At:
    def __init__(self, v):
        n = dict(v.n)
        self.R, self.k = n["drum"], n["drum"] / .90
        self.b = n["long_drum"]                                       # one share of its length
        z = v.deck
        self.ring = (n["ring"], 0.0, z)
        self.hinge = (n["ring"] + .65 * self.k, 0.0, z + .28 * self.k)
        self.h = 1.109 * self.k
        self.rail = .42 * v.width / 2.4
        self.mouth = SHELL[-1][0] * self.b
        self.mr = SHELL[-1][1] * self.R
        self.cab = (n["cx0"], n["cx1"], n["cy0"], v.width / 2 - .28)                      # x from, x to, y from, y to

    def r(self, u) -> float:
        """The drum's radius at ``u``."""
        return float(np.interp(u / self.b, [p[0] for p in SHELL[1:]], [p[1] for p in SHELL[1:]])) * self.R


def hull(*parts) -> np.ndarray:
    """The tight outline round circles and corners: an ear round its pin."""
    return np.asarray(K._ccw(X.m3.CrossSection.hull_points(np.concatenate([np.asarray(p, float) for p in parts])).to_polygons()[0]))


def smooth_shell(a) -> list:
    """The drum's outside, (u, r), its corners rolled."""
    pts = [(u * a.b, r * a.R) for u, r in SHELL]
    s = a.R
    q = rounded([*pts, (pts[-1][0], 0)], [0, .14 * s, .30 * s, .45 * s, .45 * s, .5 * s, 0, 0], pick(6, 1, 1)) if X.near() else np.array([*pts, (pts[-1][0], 0)])
    q = np.asarray(q)
    i = int(np.argmin(np.hypot(q[:, 0] - pts[0][0], q[:, 1])))
    q = np.roll(q, -i, axis=0)
    if q[1, 1] < 1e-6:
        q = np.concatenate([q[:1], q[:0:-1]])
    return [tuple(p) for p in q if p[1] > 1e-6 or p[0] < 0]


# --------------------------------------------------------------------------------------------- the chassis
@drawn
def body(v):
    b, a = Bench(v), At(v)
    x0, x1, z1, zu, w, wb, R = v.rear, v.nose, v.deck, v.under, v.width / 2, v.wheelbase, v.tyre_r
    y, k = a.rail, a.k
    zr = z1 - .24 * k
    for s in BOTH:
        b.add(X.slab("CHASSIS RAIL", "chassis", rounded([(x0 + .10, zr), (x1 - .12, zr), (x1 - .02, zr + .10), (x1 - .02, z1), (x0 + .10, z1)], [.02, .04, .04, .01, .01], pick(4, 1, 1)), SIDE, *sorted((s * (y - .035), s * (y + .035))), pick(.004, 0, 0), seg=1))
    if not X.near():
        b.add(P.box("ENGINE HOOD", "body", x0, -wb + .1, -y - .1, y + .1, zu, z1 + .06, 0), P.box("RING", "castiron", a.ring[0] - .5 * k, a.ring[0] + .5 * k, -.5 * k, .5 * k, z1, z1 + .06, 0), *[P.box("TANK", "body", -wb + R + .12, -R - .14, *sorted((s * (y + .08), s * (w - .08))), zu, z1 + .005, 0) for s in BOTH],
              P.box("PLATFORM", "body", a.cab[0], x1, a.cab[2], a.cab[3], zr, v.floor, 0), P.box("ARM TOWER", "body", v.arm[0] - .06, v.arm[0] + .06, -v.arm[1], v.arm[1], z1, v.arm[2] + .05, 0))
        b.boxes = [((x1 - x0, 1.6 * w, v.floor - zu + .2), ((x0 + x1) / 2, 0, (v.floor + zu) / 2)), ((2.5 * a.R, 1.7 * a.R, 1.7 * a.R), (a.ring[0], 0, z1 + a.R))]
        return b.done()
    for x in (x0 + .20, -wb - .30 * k, -wb + .42 * k, -.42 * k, .30 * k, x1 - .10):
        b.add(P.box("CROSS MEMBER", "chassis", x - .05, x + .05, -y, y, zr + .03, z1 - .03, 0))
    # ---- axles' seats
    for x in (0.0, -wb):
        b.add(P.box("AXLE SEAT", "chassis", x - .13, x + .13, -y - .05, y + .05, R + .085, zr + .004, pick(.012, 0, 0)))
    # ---- the slewing ring: its lower half on a plate, bolts round it
    xr, _y, zz = a.ring
    n = pick(56, 20, 8)
    r = .47 * k
    b.add(X.slab("RING PLATE", "chassis", K.circle(xr, 0, r + .05, n), TOP, zz - .012, zz + .010, pick(.003, 0, 0)), P.spun("SLEWING RING", "castiron", [(r - .10, .009), (r + .01, .009), (r + .01, .034), (r - .10, .034)], (xr, 0, zz), (0, 0, 1), n))
    b.add(*few(*[X.screw((xr + (r + .030) * math.cos(q), (r + .030) * math.sin(q), zz + .010), (0, 0, 1), .014) for q in np.arange(16) * math.pi / 8]))
    # ---- the engine low behind, under where the drum passes: a hood with louvres, the weight behind with the lamps
    xh0, xh1, hh, zh = x0 + .16, -wb + .02, min(y + .16 * k, w - v.tyre_w - .32), z1 + .002
    zt = zh + .20 * k
    o = [(xh0, zu + .10), (xh1, zu + .10), (xh1, zh), (xh0 + .42 * k, zh + .01), (xh0 + .30 * k, zt), (xh0, zt)]
    b.add(X.pressed("ENGINE HOOD", "body", o, [.01, .01, .03, .10, .10, .07], SIDE, -hh, hh, .022, pick(6, 2, 1), pick(4, 2, 1)))
    for s in BOTH:
        b.add(*[X.slab("LOUVRE", "blackpaint", [(xh0 + .10, z), (xh0 + .52 * k, z), (xh0 + .52 * k, z + .012), (xh0 + .10, z + .012)], SIDE, *sorted((s * (hh - .004), s * (hh + .012))), 0) for z in np.linspace(zu + .22, zh - .05, pick(7, 4, 1))])
    b.add(tube("EXHAUST", "steel", bent([(xh0 + .12, -hh + .10, zt - .03), (xh0 + .12, -hh + .10, zt + .10), (xh0 - .02, -hh + .10, zt + .13)], .05, pick(8, 4, 1)), .030, pick(18, 7, 4)))
    cw = X.pressed("REAR WEIGHT", "chassis", [(-w + .10, zu + .02), (w - .10, zu + .02), (w - .06, z1 + .02), (-w + .06, z1 + .02)], [.10, .10, .06, .06], FRONT, x0, x0 + .165, .03, pick(7, 3, 1), pick(5, 2, 1))
    b.add(cw)
    for s in BOTH:
        P.rear_light(b, x0 - .040, s * (w - .24), z1 - .12, s, .085, .22)
        b.add(*P.triangle(x0 - .0005, s * (w - .24), z1 - .24, size=.12))
    b.add(*few(tube("TOWING PIN", "zinc", [(x0 - .06, 0, zu + .10), (x0 - .06, 0, zu + .30)], .016, 12), P.box("TOWING JAW", "castiron", x0 - .095, x0 + .01, -.05, .05, zu + .13, zu + .155, .006), P.box("TOWING JAW", "castiron", x0 - .095, x0 + .01, -.05, .05, zu + .245, zu + .27, .006)))
    # ---- between the wheels: the water tank on the left with its hose reel's cap, fuel and oil on the right with steps
    ta, tb = -wb + R + .13, -R - .15
    yi = y + .075
    for s in BOTH:
        yo = w - .10
        out = [(yi * s, z1 + .005), (yi * s, zu + .10), ((yi + .06) * s, zu), ((yo - .06) * s, zu), (yo * s, zu + .10), (yo * s, z1 + .005)]
        b.add(X.pressed("WATER TANK" if s > 0 else "FUEL TANK", "body", out if s > 0 else out[::-1], .06, FRONT, ta, tb, .03, pick(6, 2, 1), pick(4, 2, 1)))
        for x in (ta + .16, tb - .16) if K.close() else ():
            b.add(tube("TANK STRAP", "zinc", bent([(x, s * (yi - .003), z1 - .06), (x, s * (yi - .003), zu - .003), (x, s * (yo + .003), zu - .003), (x, s * (yo + .003), z1 + .008), (x, s * (yi - .003), z1 + .008)], .07, 5), .007, 6))
        b.add(P.box("TANK BRACKET", "chassis", (ta + tb) / 2 - .05, (ta + tb) / 2 + .05, *sorted((s * (y + .03), s * (yi + .03))), zr + .02, z1 - .02, 0))
        b.add(P.drum("TANK CAP", "container" if s > 0 else "blackpaint", .045, 0, .024, ((ta + tb) / 2 + .12, s * (yo - .10), z1 + .003), (0, 0, 1), .005, pick(26, 9, 5)))
        b.add(rbox("SIDE REFLECTOR", "reflex_amber", (.09, .006, .036), ((ta + tb) / 2, s * (yo + .002), zu + .11), 0, 0))
        b.add(*(letters(f"FR {int(dict(v.n)['mark'])}", .092 * k, ((ta + tb) / 2, s * (yo + .0008), zu + .27 * k), (0, s, 0)) if s > 0 else []))
        # mudguards
        for x, p0, p1 in ((0.0, 25, 158), (-wb, 28, 158)):
            b.add(*fender("MUDGUARD", "plastic", x, R * .985, R + .055, p0, p1, s * (w - v.tyre_w - .02), s * (w - .01), .010, .03))
            e, a_ = (-1, 158) if x == 0 else (1, 28)                  # held at the tank between the wheels: nothing over it, the drum's frame turns there
            xg, zg = x + (R + .058) * math.cos(math.radians(a_)), R * .985 + (R + .058) * math.sin(math.radians(a_))
            ym = s * (w - v.tyre_w * .5 - .02)
            b.add(P.box("MUDGUARD ARM", "chassis", *sorted((xg - e * .012, xg + e * .20)), ym - .10, ym + .10, zg - .030, zg - .004, pick(.004, 0, 0)))
    b.add(*louvres("OIL COOLER", ta + .10, tb - .10, zu + .16, z1 - .02, 9, -(w - .088), -1, .012)) if K.close() else None
    # ---- in front: the driver's platform on the left with its steps, on the right a deck of tread plate, the towers of the arms
    c0, c1, ca, cb = a.cab
    b.add(X.pressed("PLATFORM", "body", [(c0 - .02, zr + .02), (c1 - .02, zr + .02), (c1 + .02, zr + .16), (c1 + .02, v.floor), (c0 - .02, v.floor)], [.02, .06, .04, .01, .01], SIDE, ca - .02, cb, .010, pick(5, 2, 1), pick(3, 1, 1)))
    b.add(P.box("TREAD DECK", "blackpaint", c0, x1 - .04, -w + .30, ca - .03, z1 - .001, z1 + .012, 0), P.box("BATTERY BOX", "blackpaint", c0 + .05, c0 + .50, -w + .33, -y - .10, z1 + .010, z1 + .20, pick(.005, 0, 0)))
    b.add(*few(*[P.box("LATCH", "zinc", c0 + .20 + q, c0 + .25 + q, -w + .318, -w + .331, z1 + .10, z1 + .16, .003) for q in (0, .14)]))
    b.add(*ladder(c0 + .22, c0 + .60, cb - .11, zu + .02, zr + .04, 1, 2))
    fx = x1 - .02
    b.add(P.box("FRONT PLATE", "chassis", fx - .004, fx + .022, -w + .26, w - .26, zr - .04, z1 - .004, pick(.006, 0, 0)))
    for s in BOTH:
        lamp(b, fx + .125, s * (w - .46), (zr - .04 + z1) / 2 - .0, s, .16)
    # towers: a plate on each rail, the tube across with the arms' pins at its ends
    ax, ay, az = v.arm
    ye = ay - .034 * k - .002                                                    # the tube's ends
    for s in BOTH:
        o = rounded([(ax - .17, z1 - .10), (ax + .14, z1 - .10), (ax + .09, az + .02), (ax + .06, az + .09), (ax - .06, az + .09), (ax - .09, az + .02)], [.01, .01, .04, .05, .05, .04], pick(5, 2, 1))
        for q in BOTH:
            b.add(X.slab("ARM TOWER", "body", o, SIDE, *sorted((s * y + q * .036, s * y + q * .050)), pick(.003, 0, 0), seg=1))
        b.add(P.drum("ARM TOWER", "body", .10 * k, -.022, 0, (ax, s * ye, az), (0, s, 0), .006, pick(32, 12, 6)))
    b.add(tube("CROSS TUBE", "body", [(ax, -ye + .005, az), (ax, ye - .005, az)], .072 * k, pick(32, 12, 6)))
    for s in BOTH:                                                    # the lifting cylinders' feet
        (bx, by, bz) = lift(v)[0]
        o = rounded([(bx - .07, bz - .06), (bx + .07, bz - .06), (bx + .10, zr + .10), (bx - .10, zr + .10)], .03, pick(4, 1, 1))
        for q in BOTH:
            b.add(X.slab("CYLINDER FOOT", "chassis", o, SIDE, *sorted((s * by + q * .058, s * by + q * .072)), 0))
        b.add(tube("CYLINDER PIN", "castiron", [(bx, s * by - .080, bz), (bx, s * by + .080, bz)], .026 * k, pick(20, 8, 5)))
        b.add(P.box("CYLINDER FOOT BEAM", "chassis", bx - .08, bx + .08, *sorted((s * (y + .02), s * (by - .060))), zr + .02, zr + .11, 0), P.box("CYLINDER FOOT", "chassis", bx - .060, bx + .060, *sorted((s * (by - .060), s * (by + .060))), bz - .075, bz - .060, 0))
    b.add(*few(*P.sign("warn", .11, (fx + .0225, 0, (zr + z1) / 2 - .02), (1, 0, 0))))
    b.boxes = [((x1 - x0, 1.6 * w, v.floor - zu + .2), ((x0 + x1) / 2, 0, (v.floor + zu) / 2)), ((2.5 * a.R, 1.7 * a.R, 1.7 * a.R), (a.ring[0], 0, z1 + a.R))]
    return b.done()


@drawn
def axle(v):
    """The cast axle of a wheel loader, its ends made for wheels that steer: a slim arm goes on into the rim, to the pin the wheel turns about."""
    m = EW.axle(v)
    parts = [p for p in m.parts if p.name != "HUB"]
    if not X.near():
        return Model(parts)
    t, r = max(v.track, .12), v.r
    y1 = t + v.wide - .4 * .694 * r / .24 + .08                       # the pin: the wheel's middle (``wide`` = to its disc, a tyre is .694 of its radius wide)
    n = pick(22, 6, 5)
    for s in BOTH:
        parts += [P.spun("AXLE ARM", "castiron", [(0, t - .03), (r * .95, t - .03), (r * .95, t + .01), (r * .56, t + .08), (r * .44, y1 - .05), (0, y1 - .02)], (0, 0, 0), (0, s, 0), n),
                  tube("STEERING PIN", "castiron", [(0, s * y1, -r * .98), (0, s * y1, r * .98)], r * .30, n),
                  *[P.drum("AXLE FORK", "castiron", r * .46, .52 * r, .90 * r, (0, s * y1, 0), (0, 0, e), 0, n) for e in BOTH],
                  *[X.slab("AXLE FORK", "castiron", rounded([(-r * .34, s * (y1 - r * 1.35)), (r * .34, s * (y1 - r * 1.35)), (r * .34, s * y1), (-r * .34, s * y1)][::s], .01, 1), TOP, *sorted((e * r * .52, e * r * .74)), 0) for e in BOTH],
                  P.box("AXLE FORK", "castiron", -r * .34, r * .34, *sorted((s * (y1 - r * 1.40), s * (y1 - r * 1.05))), -r * .73, r * .73, 0)]
    return Model(X.flat(parts))


@drawn
def knuckle(v):
    """What turns with a steered wheel: the boss between the fork's arms, its stub to the wheel's disc."""
    n = pick(22, 9, 5)
    r = v.r / .6
    return Model([P.drum("KNUCKLE", "castiron", r * .46, -.50 * r, .50 * r, (0, 0, 0), (0, 0, 1), 0, n), tube("KNUCKLE", "castiron", [(0, 0, 0), (0, v.wide, 0)], r * .48, n)])


# --------------------------------------------------------------------------------------------- the drum
def cone(a, inner=0.0):
    """The drum's hollow as a solid, ``inner`` less than its outside, x along it from the hinge, its axis at height ``h``."""
    q = [(u + (inner if u < -1.4 * a.b else 0), max(r - inner, 0)) for u, r in smooth_shell(a)]
    return P.turned_solid([(r, u) for u, r in q] + [(0, q[-1][0])], pick(48, 24, 8)).rotate((0, 90, 0))


@drawn
def shell(v):
    """The drum round its axis at 0, open at its mouth, the ring it runs on, a band of colour, the flange of its drive."""
    a = At(v)
    n = pick(64, 32, 9)
    q = smooth_shell(a)
    if not X.near():
        out = [P.spun("DRUM", "white", [(r, u) for u, r in q] + [(0, q[-1][0])], (0, 0, 0), (1, 0, 0), n), P.drum("DRUM MOUTH", "worn", a.mr * .92, a.mouth, a.mouth + .003, (0, 0, 0), (1, 0, 0), 0, 9)]
        return Model(out)
    t = .010
    if not K.close():                                                 # every second place is enough from a little way off
        q = [p for i, p in enumerate(q) if i < 2 or i > len(q) - 2 or i % 2 == 0]
    k = 2
    inner = [(u + (t if i == 0 else 0), max(r - t, 0)) for i, (u, r) in enumerate(q) if i % k == 0 or i > len(q) - 2]
    prof = [(r, u) for u, r in q] + [(r, u) for u, r in inner[::-1]]
    prof[-1] = (0, q[0][0] + t)
    out = [P.spun("DRUM", "white", prof, (0, 0, 0), (1, 0, 0), n)]
    M = a.mouth
    ba = [u for u in np.linspace(.62, .92, pick(4, 2, 1)) * a.b]       # a band of the machine's colour round its neck
    out.append(P.spun("DRUM BAND", "body", [*[(float(np.interp(u, [p[0] for p in q[1:]], [p[1] for p in q[1:]])) + .0025, u) for u in ba], *[(float(np.interp(u, [p[0] for p in q[1:]], [p[1] for p in q[1:]])) - .004, u) for u in ba[::-1]]], (0, 0, 0), (1, 0, 0), n))
    out.append(P.spun("DRUM RIM", "body", [(a.mr - t, M - .030), (a.mr + .014, M - .030), (a.mr + .014, M), (a.mr - t, M)], (0, 0, 0), (1, 0, 0), n))
    # the track it runs on, the seams its plates are welded with, the hand hole's lid
    ur = track(a)[0]
    rr = track(a)[1]
    out.append(P.spun("DRUM TRACK", "worn", [(a.r(ur - .05) - .010, ur - .045), (rr, ur - .045), (rr, ur + .045), (a.r(ur + .05) - .012, ur + .045)], (0, 0, 0), (1, 0, 0), n))
    if K.close():
        for u in (-1.04 * a.b, -.22 * a.b):
            r = min(a.r(u), a.R * .985)
            r = float(np.interp(u, [p[0] for p in q[1:]], [p[1] for p in q[1:]]))
            out.append(P.spun("DRUM SEAM", "white", [(r - .003, u - .008), (r + .003, u - .004), (r + .003, u + .004), (r - .003, u + .008)], (0, 0, 0), (1, 0, 0), n))
        u = -.63 * a.b
        o = P.rect(u - .16, u + .16, -.12, .12, .05, 6)
        out.append(X.slab("DRUM LID", "castiron", o, TOP, a.R - .012, a.R + .014, .004))
        out += [p for e in BOTH for f in BOTH for p in X.screw((u + e * .12, f * .08, a.R + .014), (0, 0, 1), .016)]
    u0 = q[0][0]
    out += [P.drum("DRUM FLANGE", "castiron", .24 * a.k, -.020, .004, (u0, 0, 0), (1, 0, 0), .004, pick(36, 14, 6)), *few(*[X.screw((u0 - .020, .20 * a.k * math.cos(w), .20 * a.k * math.sin(w)), (-1, 0, 0), .016) for w in np.arange(10) * math.pi / 5])]
    return Model(X.flat(out))


@drawn
def blades(v):
    """Two spirals welded to its inside, from the mouth down to the widest part."""
    if not X.near():
        return Model([])
    a = At(v)
    out = []
    n = pick(44, 16, 4)
    for j in range(2):
        t = np.linspace(0, 1, n + 1)
        u = a.mouth - .03 - t * 2.30 * a.b
        w = math.pi * j + t * 2 * math.pi * 1.55
        rad = np.array([np.interp(x, [p[0] for p in smooth_shell(a)[1:]], [p[1] for p in smooth_shell(a)[1:]]) for x in u]) - .009
        deep = np.interp(t, [0, .15, 1], [.10, .18, .26]) * a.k
        d = np.stack([0 * w, np.cos(w), np.sin(w)], 1)
        A, B = np.stack([u, 0 * u, 0 * u], 1) + d * rad[:, None], np.stack([u + .02, 0 * u, 0 * u], 1) + d * (rad - deep)[:, None]
        e = np.array([.004, 0, 0])
        V = np.concatenate([A - e, A + e, B + e, B - e])
        m = n + 1
        F = []
        for i in range(n):
            for p, q in ((0, 1), (1, 2), (2, 3), (3, 0)):
                F += [(p * m + i, q * m + i, q * m + i + 1), (p * m + i, q * m + i + 1, p * m + i + 1)]
        F += [(0, 2 * m, m), (0, 3 * m, 2 * m), (n, m + n, 2 * m + n), (n, 2 * m + n, 3 * m + n)]
        F = np.array(F)
        c = V[F]
        if np.einsum("ij,ij->i", c[:, 0], np.cross(c[:, 1], c[:, 2])).sum() < 0:
            F = F[:, ::-1]
        out.append(solid("DRUM SPIRAL", "worn", X.m3.Manifold(X.m3.Mesh64(V, F.astype(np.uint64))), 40))
    return Model(out)


@drawn
def concrete(v):
    """What is in the drum: level as it drives, up to under the mouth's lower edge."""
    a = At(v)
    if not X.near():
        return Model([])
    c, s = math.cos(math.radians(REST)), math.sin(math.radians(REST))
    M = cone(a, .012)
    low = np.array([a.mouth, 0, -a.mr])                               # the lip's lowest point; the level is a little under it
    lev = low[0] * s + low[2] * c - .035                              # height, square to the true level
    big = X.m3.Manifold.cube((8, 4, .06), True).rotate((0, REST, 0))
    M = M ^ big.translate((s * (lev - .03), 0, c * (lev - .03)))
    return Model([solid("CONCRETE", "concrete", M, 40)])


def track(a) -> tuple:
    u = .36 * a.k
    return u, a.r(u - .05) + .030


# --------------------------------------------------------------------------------------------- its frame
def beam_low(a, u) -> float:
    """The cradle's beams lie level as it drives: their underside at ``u``, over the hinge."""
    return -math.tan(math.radians(REST)) * u - .035 * a.k


@drawn
def cradle(v):
    """Two beams under the drum from the hinge at 0, a wall behind with the drive, two rollers in front, the brackets of the chute."""
    a = At(v)
    k, h = a.k, a.h
    y = .525 * k
    ua, ub = -1.80 * a.b, .44 * k
    out = []
    t = math.tan(math.radians(REST))
    for s in BOTH:
        o = [(ua, -t * ua - .020 * k), (0, -.050 * k), (ub, -t * ub - .020 * k), (ub, -t * ub + .070 * k), (0, .060 * k), (-1.10 * a.b, t * 1.10 * a.b + .052 * k), (ua, -t * ua + .085 * k)]
        out.append(X.slab("DRUM BEAM", "chassis", rounded(o, [.02, .06, .02, .02, .06, .06, .02], pick(4, 1, 1)), SIDE, *sorted((s * (y - .035 * k), s * (y + .035 * k))), pick(.005, 0, 0), seg=1))
    if not X.near():
        return Model([*out, P.box("DRIVE WALL", "chassis", ua, ua + .05, -y, y, -t * ua, h + .1, 0)])
    for s in BOTH:
        out += X.boss("HINGE EYE", (0, s * y, 0), .048 * k, .058 * k, .0)
        out += X.pin("HINGE PIN", (0, s * y, 0), .110 * k, .030 * k, s, 90)
        # the lugs of the tipping cylinders on the wall
        (_b, tu, ty, tw) = tip_pins(a)
        for q in BOTH:
            yy = s * ty + q * .052 * k
            out.append(X.slab("CYLINDER EAR", "chassis", hull(K.circle(tu, tw, .055 * k, pick(24, 10, 6)), [(ua + .02, tw - .16 * k), (ua + .02, tw + .12 * k)]), SIDE, *sorted((yy - .007, yy + .007)), 0))
        out += X.pin("CYLINDER PIN", (tu, s * ty, tw), .080 * k, .022 * k, s, 90)
    # the wall: a frame of plate, ribs to the beams, the gear box with its motor and the flange that carries the drum
    w0 = -t * ua
    o = rounded([(-y + .06 * k, w0 - .02 * k), (y - .06 * k, w0 - .02 * k), (y + .035 * k, w0 + .06 * k), (y + .035 * k, w0 + .36 * k), (.27 * k, h + .27 * k), (-.27 * k, h + .27 * k), (-y - .035 * k, w0 + .36 * k), (-y - .035 * k, w0 + .06 * k)], [.02, .02, .02, .16 * k, .12 * k, .12 * k, .16 * k, .02], pick(7, 2, 1))
    out.append(X.slab("DRIVE WALL", "chassis", o, FRONT, ua, ua + .022, pick(.004, 0, 0), seg=1))
    for s in BOTH:
        out.append(X.slab("WALL RIB", "chassis", [(ua + .02, w0 + .05 * k), (ua + .34 * k, w0 - .02 * k), (ua + .02, w0 + .34 * k)], SIDE, *sorted((s * (y - .006), s * (y + .006))), 0))
    n = pick(36, 12, 6)
    ue = -1.62 * a.b - .020
    out += [P.spun("DRUM GEAR BOX", "castiron", [(0, ua - .06 * k), (.13 * k, ua - .06 * k), (.17 * k, ua), (.17 * k, ue - .06 * k), (.21 * k, ue - .055 * k), (.21 * k, ue + .002), (0, ue + .002)], (0, 0, h), (1, 0, 0), n), P.drum("DRUM MOTOR", "greypaint", .075 * k, ua - .24 * k, ua - .05 * k, (0, 0, h), (1, 0, 0), .010, pick(26, 9, 5))]
    out += few(*[X.screw((ua - .002, .19 * k * math.cos(w), h + .19 * k * math.sin(w)), (-1, 0, 0), .014) for w in np.arange(10) * math.pi / 5], K.hose([(ua - .16 * k, .05 * k, h - .05 * k), (ua - .17 * k, .10 * k, h - .30 * k), (ua - .06 * k, .16 * k, w0 + .20 * k), (ua - .01, .18 * k, w0 + .06 * k)], .012, ends=False), K.hose([(ua - .12 * k, .07 * k, h), (ua - .13 * k, .16 * k, h - .30 * k), (ua - .05 * k, .21 * k, w0 + .20 * k), (ua - .01, .23 * k, w0 + .06 * k)], .012, ends=False))
    out += few(P.box("HOSE BLOCK", "zinc", ua - .035 * k, ua + .004, .145 * k, .265 * k, w0 + .035 * k, w0 + .095 * k, 0))
    # in front: a beam across, two posts with the rollers under the track
    um, rr = track(a)
    q = math.radians(36)
    ro = .075 * k
    zb = -t * um + .035 * k
    out.append(P.box("ROLLER BEAM", "chassis", um - .06 * k, um + .06 * k, -y + .02, y - .02, zb - .05 * k, zb + .055 * k, pick(.006, 0, 0)))
    for s in BOTH:
        yr, wr = s * (rr + ro + .001) * math.sin(q), h - (rr + ro + .001) * math.cos(q)
        out.append(P.drum("DRUM ROLLER", "worn", ro, -.050, .050, (um, yr, wr), (1, 0, 0), .004, pick(30, 11, 6)))
        for e in BOTH:
            c = rounded([(yr - .07 * k, zb), (yr + .07 * k, zb), (yr + .045 * k, wr + .02 * k), (yr - .045 * k, wr + .02 * k)], [.004, .004, .04 * k, .04 * k], pick(5, 2, 1))
            out.append(X.slab("ROLLER POST", "chassis", c, FRONT, *sorted((um + e * .054, um + e * .066)), 0))
        out.append(tube("ROLLER PIN", "castiron", [(um - .085, yr, wr), (um + .085, yr, wr)], .018 * k, pick(16, 7, 4)))
        # the bar that carries the chute's hinge under the mouth
        c_ = chute_at(a)
        out.append(tube("CHUTE POST", "chassis", bent([(um + .03, s * .36 * k, zb + .02 * k), (um + .34 * k, s * .35 * k, h - math.sqrt(a.r(.70 * k) ** 2 - (.35 * k) ** 2) - .055 * k), (c_[0], s * .275 * k, c_[1])], .22 * k, pick(12, 5, 1)), .022 * k, pick(11, 5, 4)))
    c_ = chute_at(a)
    out.append(tube("CHUTE PIN", "castiron", [(c_[0], -.30 * k, c_[1]), (c_[0], .30 * k, c_[1])], .016 * k, pick(14, 6, 4)))
    # a lip that leads what runs out into the chute
    g = [(-math.sin(w) * (a.mr + .045), h - math.cos(w) * (a.mr + .045)) for w in np.radians(np.linspace(-62, 62, pick(20, 6, 4)))]
    g2 = [(p[0] * 1.022, h + (p[1] - h) * 1.022) for p in g[::-1]]
    out.append(X.slab("MOUTH LIP", "body", [*g, *g2], FRONT, a.mouth - .10 * k, a.mouth + .17 * k, 0))
    yb = .272 * k
    zl = h - math.sqrt((a.mr + .047) ** 2 - (yb + .004) ** 2)
    out += [X.slab("LIP BRACKET", "chassis", rounded([(c_[0] - .03, c_[1] - .028), (c_[0] + .03, c_[1] - .028), (c_[0] + .08, zl), (c_[0] - .09, zl)], [.028, .028, .004, .004], pick(5, 2, 1)), SIDE, *sorted((s * (yb - .004), s * (yb + .004))), 0) for s in BOTH]
    return Model(X.flat(out))


def tip_pins(a) -> tuple:
    """((x, z) of the cylinders' feet from the hinge, before it tips; the pin on the wall: u, y, height over the hinge)."""
    k = a.k
    return (-1.20 * k, -.055 * k), -1.80 * a.b + .10 * k, .41 * k, .80 * k


def chute_at(a) -> tuple:
    return a.mouth + .035 * a.k, a.h - a.mr - .115 * a.k


@drawn
def turntable(v):
    """What turns on the ring: a plate, two cheeks to the hinge, the feet of the tipping cylinders."""
    a = At(v)
    k = a.k
    dx, dz = a.hinge[0] - a.ring[0], a.hinge[2] - a.ring[2]
    r = .47 * k
    y = .525 * k
    out = [P.drum("TURNTABLE", "chassis", r, .034, .058, (0, 0, 0), (0, 0, 1), pick(.004, 0, 0), pick(52, 20, 8))]
    b0 = tip_pins(a)[0]
    for s in BOTH:
        ye = s * (y + .072 * k)
        for q in BOTH if X.near() else (1,):
            yy = ye if q > 0 else s * (y - .072 * k)
            o = rounded([(dx - .42 * k, .036), (dx + .05 * k, .036), (dx + .075 * k, dz - .02 * k), (dx, dz + .055 * k), (dx - .075 * k, dz - .02 * k)], [.004, .03, .06, .06, .06], pick(5, 2, 1))
            out.append(X.slab("TURNTABLE EAR", "chassis", o, SIDE, *sorted((yy - .009, yy + .009)), 0))
    out.append(P.box("TURNTABLE", "chassis", dx - .42 * k, dx - .14 * k, -y - .081 * k, y + .081 * k, .030, .062, 0))
    out.append(P.box("TURNTABLE", "chassis", -.10 * k, dx - .20 * k, -.30 * k, .30 * k, .032, .060, 0))
    if X.near():
        bx, bz = dx + b0[0], dz + b0[1]
        for s in BOTH:
            for q in BOTH:
                yy = s * tip_pins(a)[2] + q * .052 * k
                out.append(X.slab("CYLINDER FOOT", "chassis", rounded([(bx - .10 * k, .036), (bx + .12 * k, .036), (bx + .045 * k, bz + .045 * k), (bx - .045 * k, bz + .045 * k)], [.004, .004, .045 * k, .045 * k], pick(5, 2, 1)), SIDE, *sorted((yy - .007, yy + .007)), 0))
            out += X.pin("CYLINDER PIN", (bx, s * tip_pins(a)[2], bz), .080 * k, .022 * k, s, 90)
        out.append(P.box("TURNTABLE", "chassis", bx - .12 * k, bx + .14 * k, -.47 * k, .47 * k, .030, .060, 0))
    return Model(X.flat(out))


@drawn
def chute(v):
    """The chute from its hinge at 0, forward: a half round trough with a rolled edge, a grip at its end."""
    L, r = v.long, v.r
    n = pick(18, 8, 4)
    w = np.radians(np.linspace(-78, 78, n + 1))
    g = [(math.sin(q) * r, r * .72 - math.cos(q) * r) for q in w]
    g2 = [(math.sin(q) * (r - .006), r * .72 - math.cos(q) * (r - .006)) for q in w[::-1]]
    out = [X.slab("CHUTE", "body", [*g, *g2], FRONT, .035, L, 0)]
    gz = r * .72 - math.sqrt(r * r - .01) + .004
    if X.near():
        for s in BOTH:
            e = g[-1] if s > 0 else g[0]
            out.append(tube("CHUTE EDGE", "body", [(.035, e[0], e[1]), (L, e[0], e[1])], .010, pick(10, 5, 4)))
            out.append(X.slab("CHUTE EAR", "body", hull(K.circle(0, 0, .030, pick(30, 14, 6)), [(.16, -.015), (.16, r * .40)]), SIDE, *sorted((s * .80 * r, s * (.80 * r + .008))), 0))
            out.append(P.box("CHUTE EAR", "body", .05, .15, *sorted((s * .62 * r, s * .82 * r)), -.012, -.004, 0))
        out.append(tube("CHUTE GRIP", "blackpaint", bent([(L - .06, -.10, gz), (L - .06, -.10, -r * .28 - .045), (L - .06, .10, -r * .28 - .045), (L - .06, .10, gz)], .02, pick(5, 1, 1)), .008, pick(10, 5, 4)))
    return Model(out)


def drum(v, base) -> Rig:
    a = At(v)
    k = a.k
    H = a.hinge
    axis = (H[0], 0.0, H[2] + a.h)
    c = chute_at(a)
    hang = (H[0] + c[0], 0.0, H[2] + c[1])
    nodes = [Node("drum_ring", "Drum's turntable", base, a.ring, "z", lambda p, at: -(ASIDE + p["drum_turn"] * (180.0 - ASIDE) / 180.0)), Node("drum_frame", "Drum's frame", "drum_ring", H, "y", lambda p, at: REST - p["drum_tip"]),
             Node("drum", "Drum", "drum_frame", axis, "x", lambda p, at: p["drum_spin"]), Node("chute", "Chute", "drum_frame", hang, "y", lambda p, at: -(168.0 - p["chute"]))]
    f = {q: getattr(v, q) for q in ("deck", "width", "n")}
    puts = [Put("mixer_turntable", f, "drum_ring", a.ring), Put("mixer_cradle", f, "drum_frame", H), Put("mixer_drum", f, "drum", axis, "weight"), Put("mixer_blades", f, "drum", axis), Put("mixer_chute", {"long": round(.78 * k, 3), "r": round(.255 * k, 3)}, "chute", hang)]
    if v.fill == "full":
        puts.append(Put("mixer_concrete", f, "drum_frame", axis, "thing"))
    (bx, bz), tu, ty, tw = tip_pins(a)
    rams = [Ram(f"drum_{t}", f"Drum's tipping cylinder, {t}", ("drum_ring", (H[0] + bx, s * ty, H[2] + bz)), ("drum_frame", (H[0] + tu, s * ty, H[2] + tw)), .042 * k) for s, t in ((1, "left"), (-1, "right"))]
    top = (H[0] - .22 * a.b, 0.0, H[2] + a.h + a.R)
    return Rig(DRUM, nodes, puts, rams, marks=[("drum_frame", top), ("drum_frame", (H[0] - .6 * a.b, 0.0, top[2])), *(("chute", (hang[0] + d * k, s * .26 * k, hang[2] + u * k)) for s in BOTH for d in (0.0, .78) for u in (-.07, .12))]
               + [("drum_frame", (H[0] + u * a.b, s * r * a.R, H[2] + a.h)) for u, r in (SHELL[1], SHELL[3], SHELL[-1]) for s in BOTH] + [("drum_frame", (H[0] + u * a.b, 0.0, H[2] + a.h + s * r * a.R)) for u, r in (SHELL[1], SHELL[-1]) for s in BOTH] + [("drum_frame", (H[0] - 1.87 * k, s * .54 * k, H[2] + u * k)) for u in (-.13, 1.16) for s in BOTH])


# --------------------------------------------------------------------------------------------- the shovel
def lift(v) -> tuple:
    """(the lifting cylinder's foot, its pin on the arm as shares: along, over)."""
    x, y, z = v.arm
    k = dict(v.n)["arms"]
    return (x + .583 * k, y - .10 * k, z - .88 * k), (.34 * k * math.cos(math.radians(-9)), .34 * k * math.sin(math.radians(-9)))


def reach(v) -> float:
    return dict(v.n)["reach"]


def shovel(v, base) -> Rig:
    x, y, z = v.arm
    k, L = dict(v.n)["arms"], reach(v)
    foot, (ea, eo) = lift(v)
    pin = (x + L, 0.0, z)
    q = math.radians(105)
    ear = (pin[0] + .30 * k * math.cos(q), .30 * k * math.sin(q))
    ti = (x + L - 1.06 * k, .05 * k)
    ys = y - .10 * k
    nodes = [Node("arms", "Shovel's arms", base, (x, 0.0, z), "y", lambda p, at: p["raise"]), Node("shovel", "Shovel", "arms", pin, "y", lambda p, at: 40.0 + p["tip"] - .45 * (p["raise"] + 30.0))]
    W = 2 * (y - .115 * k)
    gate = (pin[0] + .055 * k, 0.0, z + .10 * k)
    nodes.append(Node("gate", "Shovel's gate", "shovel", gate, "y", lambda p, at: -p["gate"]))
    f = {"long": round(L, 3), "wide": round(2 * y, 3), "high": round(k, 3)}
    puts = [Put("mixer_arms", {**f, "sizes": (round(ea, 4), round(eo, 4), round(L - 1.06 * k, 4), round(.05 * k, 4))}, "arms", (x, 0.0, z), "arm"), Put("mixer_shovel", {"wide": round(W, 3), "high": round(k, 3), "long": round(2 * y, 3)}, "shovel", pin, "tool"), Put("mixer_gate", {"wide": round(W * .56, 3), "high": round(k, 3)}, "gate", gate, "arm")]
    rams = []
    for s, t in ((1, "left"), (-1, "right")):
        rams += [Ram(f"raise_{t}", f"Lifting cylinder, {t}", (base, (foot[0], s * foot[1], foot[2])), ("arms", (x + ea, s * foot[1], z + eo)), .050 * k),
                 Ram(f"tip_{t}", f"Shovel's tipping cylinder, {t}", ("arms", (ti[0], s * ys, z + ti[1])), ("shovel", (ear[0], s * ys, z + ear[1])), .040 * k)]
    rams.append(Ram("gate", "Gate's cylinder", ("shovel", (pin[0] - .03 * k, 0.0, z + .50 * k)), ("gate", (pin[0] - .07 * k, 0.0, z - .02 * k)), .021 * k))
    return Rig(ARM, nodes, puts, rams, marks=[("shovel", (pin[0] + .76 * k, 0.0, z - .16 * k)), ("shovel", (pin[0] + .5 * k, y, z)), ("shovel", (pin[0] + .5 * k, -y, z)), *(("shovel", (pin[0] + d * k, 0.0, z + u * k)) for d, u in ((.06, -.23), (.06, .42), (.24, .50), (.50, .36), (.76, -.23)))])


@drawn
def arms(v):
    """Both arms from the pin at 0 to the shovel's at (``long``, 0): plates that widen in the middle, eyes, a tube across in front of the cab's foot."""
    L, k, w = v.long, v.high, v.wide / 2
    t = .020 * k
    ex, ez, tx, tz = v.sizes
    o = rounded([(-.09 * k, -.07 * k), (.02 * k, -.10 * k), (ex, -.115 * k), (.58 * L, -.10 * k), (L - .1 * k, -.08 * k), (L + .075 * k, -.06 * k), (L + .075 * k, .06 * k), (L - .12 * k, .085 * k), (.55 * L, .13 * k), (.30 * L, .13 * k), (.02 * k, .10 * k), (-.09 * k, .07 * k)],
                [.06 * k, .3, .5, .8, .3, .06 * k, .06 * k, .3, .6, .6, .3, .06 * k], pick(9, 6, 1))
    out = []
    for s in BOTH:
        out.append(X.slab("LIFT ARM", "body", o, SIDE, *sorted((s * w - t, s * w + t)), pick(.006, 0, 0), seg=pick(2, 1, 1)))
        if not X.near():
            continue
        for x, z, r in ((0, 0, .082 * k), (L, 0, .072 * k)):
            out += X.boss("ARM EYE", (x, s * w, z), t + .012 * k, r)
        out += X.pin("ARM PIN", (0, s * w, 0), t + .055 * k, .036 * k, s, 60) + X.pin("SHOVEL PIN", (L, s * w, 0), t + .050 * k, .032 * k, s, 170)
        for x, z, r in ((ex, ez, .030 * k), (tx, tz, .026 * k)):      # the cylinders' pins stand out to the inside, in bosses
            ya, yb = s * (w - t + .004), s * (w - .155 * k)
            out += [tube("CYLINDER PIN", "castiron", [(x, ya, z), (x, yb, z)], r, pick(22, 9, 5)), P.spun("PIN EYE", "body", [(r * .98, 0), (r * 1.9, 0), (r * 1.7, .030 * k), (r * .98, .030 * k)], (x, ya, z), (0, -s, 0), pick(26, 10, 5))]
        out += few(X.pipe([(.14 * L, s * (w - t - .016), .03 * k), (.30 * L, s * (w - t - .016), .05 * k), (tx - .05 * k, s * (w - t - .016), tz + .012 * k)], .009, .10), X.clamp((.24 * L, s * (w - t), .043 * k), (0, -s, 0), (1, 0, .1), 1, .03, .009))
    xc = L - .17 * k
    r = .052 * k
    out.append(X.turned("CROSS TUBE", "body", [(r * .8, -w + t - .002), (r, -w + t - .002), (r, w - t + .002), (r * .8, w - t + .002)], pick(32, 12, 6)).moved(t=(xc, 0, -.02 * k)))
    return Model(X.flat(out))


@drawn
def bucket(v):
    """The shovel from its pins at 0: a rolled bottom, sides that lean, an edge with a bolted blade, ears behind; its back is open where the gate is."""
    k, w = v.high, v.wide / 2
    t = .010
    side = [(.06, .42), (.06, .02), (.10, -.16), (.20, -.23), (.76, -.20), (.60, .30), (.34, .50), (.10, .50)]
    side = [(x * k, z * k) for x, z in side]
    if not X.near():
        return Model([X.slab("SHOVEL SIDE", "body", side, SIDE, *sorted((s * w, s * (w - .02))), 0) for s in BOTH] + [X.slab("SHOVEL", "body", [side[0], side[1], side[2], side[3], side[4], (.74 * k, -.185 * k), (.21 * k, -.21 * k), (.12 * k, -.15 * k), (.08 * k, .02 * k), (.08 * k, .42 * k)], SIDE, -w, w, 0)])
    q = pick(8, 3, 1)
    line = rounded([side[7], side[0], side[1], side[2], side[3], side[4]], [0, .02, .10 * k, .10 * k, .12 * k, 0], q)
    line = [p for p in np.asarray(line)]
    i = int(np.argmin([math.hypot(p[0] - side[4][0], p[1] - side[4][1]) for p in line]))
    j = int(np.argmin([math.hypot(p[0] - side[7][0], p[1] - side[7][1]) for p in line]))
    P0 = np.array(line)
    P0 = np.roll(P0, -j, axis=0)
    i = int(np.argmin(np.hypot(P0[:, 0] - side[4][0], P0[:, 1] - side[4][1])))
    P0 = P0[:i + 1] if np.hypot(*(P0[1] - np.array(side[0]))) < .3 * k or i > 2 else P0[i:]
    inner = X.shifted(P0, t)
    if np.mean(np.asarray(inner)[:, 0]) < np.mean(P0[:, 0]):
        inner = X.shifted(P0, -t)
    skin = np.concatenate([P0, np.asarray(inner)[::-1]])
    hg = v.wide * .56 / 2 + .006                                      # half the gate's opening
    M = prism(cross(K._ccw(skin)), SIDE, -w + .004, w - .004) - prism(cross(P.rect(-.1 * k, .19 * k, -.30 * k, .085 * k, .001, 1)), SIDE, -hg, hg)
    out = [solid("SHOVEL", "body", M, 32)]
    for s in BOTH:
        out.append(X.slab("SHOVEL SIDE", "body", rounded(side, [.02, .10 * k, .10 * k, .12 * k, .03, .10 * k, .06, .03], q), SIDE, *sorted((s * w, s * (w - .010))), 0))
        out.append(X.slab("SHOVEL SIDE", "body", [(.765 * k, -.21 * k), (.605 * k, .305 * k), (.565 * k, .295 * k), (.72 * k, -.20 * k)], SIDE, *sorted((s * w, s * (w + .012))), 0))
        # the ears: the pin below, the tipping cylinder's above
        yp = s * (v.long / 2 - .075 * k)
        e = (.30 * k * math.cos(math.radians(105)), .30 * k * math.sin(math.radians(105)))
        o = hull(K.circle(0, 0, .062 * k, pick(40, 14, 6)), K.circle(*e, .055 * k, pick(40, 14, 6)), [(.10 * k, -.06 * k), (.11 * k, .40 * k)])
        for y_ in (yp + s * .030 * k, s * (v.long / 2 - .150 * k)):
            out.append(X.slab("SHOVEL EAR", "body", o, SIDE, *sorted((y_ - .007, y_ + .007)), 0))
        out += [tube("CYLINDER PIN", "castiron", [(e[0], s * (v.long / 2 - .165 * k), e[1]), (e[0], s * (v.long / 2 - .035 * k), e[1])], .026 * k, pick(20, 8, 5))]
        out.append(P.box("SHOVEL EAR", "body", .055 * k, .075 * k, *sorted((s * (w - .10 * k), yp + s * .037 * k)), -.02 * k, .38 * k, 0))
    # the blade under its edge, with its bolts; a rim along its back; ribs
    out.append(X.slab("SHOVEL BLADE", "worn", [(.60 * k, -.216 * k), (.79 * k, -.207 * k), (.80 * k, -.200 * k), (.78 * k, -.190 * k), (.60 * k, -.200 * k)], SIDE, -w, w, 0))
    out.append(tube("SHOVEL RIM", "body", [(.095 * k, -w + .005, .50 * k), (.095 * k, w - .005, .50 * k)], .022 * k, pick(14, 6, 4)))
    if K.close():
        out += [p for y in np.linspace(-w + .12, w - .12, 8) for p in X.screw((.68 * k, y, -.187 * k), (0, 0, 1), .018, washer=False)]
        out += [X.slab("SHOVEL RIB", "body", rounded([(.055 * k, .44 * k), (.055 * k, .13 * k), (.03 * k, .17 * k), (.03 * k, .40 * k)], .01, 2), SIDE, y - .006, y + .006, 0) for y in (-.5 * w, .5 * w)]
    # the gate's cylinder's ears, the hinges' eyes
    for s in BOTH:
        out.append(X.slab("CYLINDER EAR", "body", rounded([(-.055 * k, .47 * k), (.06 * k, .40 * k), (.06 * k, .49 * k), (-.03 * k, .53 * k)], .015, pick(3, 1, 1)), SIDE, *sorted((s * .034 * k, s * .046 * k)), 0))
        out.append(P.box("GATE HINGE EYE", "body", .035 * k, .075 * k, *sorted((s * (hg + .004), s * (hg + .034))), .080 * k, .120 * k, 0))
    out.append(tube("CYLINDER PIN", "castiron", [(-.03 * k, -.052 * k, .50 * k), (-.03 * k, .052 * k, .50 * k)], .012 * k, pick(14, 6, 4)))
    return Model(X.flat(out))


@drawn
def gate(v):
    """The gate from its hinge at 0: it closes the shovel's back below and part of its floor, and swings out backwards."""
    k, w = v.high, v.wide / 2
    o = [(-.004, -.012), (-.004, -.085), (.036, -.265), (.135, -.335), (.135, -.325), (.042, -.257), (.004, -.083), (.004, -.012)]
    o = [(x * k, z * k) for x, z in o]
    out = [X.slab("SHOVEL GATE", "worn", o, SIDE, -w, w, 0)]
    if X.near():
        out += [tube("GATE HINGE PIN", "zinc", [(0, -w - .035, 0), (0, w + .035, 0)], .012 * k, pick(14, 6, 4)), P.box("SHOVEL GATE", "worn", -.012 * k, .008 * k, -w, w, -.04 * k, .0, 0)]
        for s in BOTH:
            out.append(X.slab("CYLINDER EAR", "worn", rounded([(-.002, -.04 * k), (-.002, -.20 * k), (-.125 * k, -.155 * k), (-.150 * k, -.115 * k), (-.12 * k, -.085 * k)], [.002, .02, .03, .025, .03], pick(4, 1, 1)), SIDE, *sorted((s * .034 * k, s * .046 * k)), 0))
        out.append(tube("CYLINDER PIN", "castiron", [(-.125 * k, -.052 * k, -.12 * k), (-.125 * k, .052 * k, -.12 * k)], .012 * k, pick(14, 6, 4)))
    return Model(X.flat(out))


FILL = (Field("fill", "Concrete in the drum", (Option("none", "Empty", 2), Option("full", "Filled", 2))),)
F = ("deck", "width", "n")
MODULES = (
    Run("mixer_wheels", "Four wheels that all steer", None, asks=EW.ROWS, wheels=EW.four, angle={"all": 28.0, "front": 32.0}, shapes={"wheel": "block_wheel", "axle": "mixer_axle", "spindle": "mixer_knuckle"}), Shape("mixer_knuckle", "Steered hub", knuckle, asks=("long", "wide", "r")), Shape("mixer_axle", "Axle for wheels that steer", axle, asks=("track", "r", "driven", "steered", "wide")),
    Body("mixer_frame", "Chassis with tanks", body, asks=ASKS), Extra("mixer_drum", "Drum that turns on the frame", None, asks=ASKS, rig=drum, moves=DRUM, fields=FILL),
    Arm("mixer_shovel", "Loading shovel with a gate", None, asks=ASKS, rig=shovel, moves=ARM, head="shovel", stands={"half": {"raise": .4}, "up": {"raise": 1.0}}, digs=True),
    Shape("mixer_turntable", "Turntable", turntable, asks=F), Shape("mixer_cradle", "Drum's frame", cradle, asks=F), Shape("mixer_drum", "Drum", shell, asks=F), Shape("mixer_blades", "Spirals in the drum", blades, asks=F), Shape("mixer_concrete", "Concrete", concrete, asks=F),
    Shape("mixer_chute", "Chute", chute, asks=("long", "r")), Shape("mixer_arms", "Shovel's arms", arms, asks=("long", "wide", "high", "sizes")), Shape("mixer_shovel", "Shovel", bucket, asks=("wide", "high", "long")), Shape("mixer_gate", "Gate", gate, asks=("wide", "high")))
