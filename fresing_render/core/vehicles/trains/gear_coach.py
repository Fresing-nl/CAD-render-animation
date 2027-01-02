"""Bogies of passenger trains (task 0905d1): a light welded frame that dips in the middle, an air spring on each side under the car, axle boxes on arms with a coil spring over them, dampers
upright and lengthwise, brake discs on the axle with their calipers, a magnet brake between the wheels, a motor and its gear case when it is driven. x forward, z from the rail, its middle
at x = 0. Sizes and links: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, revolve, rounded, tube
from ..train_frame import Gear
from ..trains_plain.gear import ASKS, YES, moved, two
from ._look import LIMITS, Look, drawn
from .gear_loco import damper, spring

B = "bogiegrey"


def corners(s, q):
    for p in q:
        s.put(p, p.mirrored(), p.moved(np.diag([-1., -1, 1])), p.mirrored().moved(np.diag([-1., -1, 1])))


def draw(v, more=None, city=None):
    """``more(s, v, y, X, r, top)`` = what another sort of bogie carries besides; ``city(s, v, X, r)`` draws a metro's own motors, gear cases, discs and calipers in place of these."""
    s, r, X, top = Look(v, LIMITS["bogie"], drop=("FLANGE",)), v.wheel_r, v.axles_x[0], v.gear_high
    g = (v.gauge - 1.435) / 2
    y, q = 1.0 + g, []
    lo, hi = r + .155, r + .335                                                      # the frame over the axle boxes; in the middle it lies .22 lower
    dip, end = .25, X + .30
    under = [(0, lo - dip), (X * .36, lo - dip), (X * .66, lo), (X + .20, lo + .010), (end, lo + .05)]
    over = [(end, hi - .06), (X + .18, hi), (X * .70, hi), (X * .42, hi - dip + .03), (0, hi - dip + .03)]
    half = [*under, *over]
    full = [*half[1:-1], *((-a, b) for a, b in half[1:-1][::-1])]
    # The Far mesh is baked from Near. Keep both side frames up to the spring seats.
    s.boxes += [((2 * end, .2, top - lo + dip), (0, k * y, (top + lo - dip) / 2)) for k in (1, -1)]
    if not v.near:
        s.both(M.slab("BOGIE SIDE", B, np.array(full), SIDE, y - .07, y + .07, 0))
        for x in (X, -X):
            s.box("AXLE BOX", B, (x - .15, x + .15), (y - .05, y + .13), (r - .13, r + .17), 0, 0, both=True)
        s.box("AIR SPRING", "black", (-.26, .26), (y - .24, y + .22), (hi - dip, top), 0, 0, both=True)
        s.box("BOGIE MIDDLE", "chassis", (-.22, .22), (-y, y), (lo - dip, hi - dip), 0, 0)
        return s.ready()
    outline = rounded(full, [.20, .22, .10, .03, .05, .10, .18, .22, .22, .18, .10, .05, .03, .10, .22, .20], v.pick(6, 3, 1))
    s.both(M.slab("BOGIE SIDE", B, outline, SIDE, y - .075, y + .075, v.pick(.010, .006, 0)))
    if v.close:                                                                      # the lips of the box beam
        for h in (y - .088, y + .066):
            s.both(M.slab("BOGIE FLANGE", B, M.grown(outline, .010), SIDE, h, h + .022, .003, seg=1))
    # ---- at each axle: the box, its arm, the spring over it, a damper beside it
    o = y + .062
    body = M.join(M.rod((X, y - .10, r), (X, o, r), .140, .012), M.ext(rounded([(X - .08, r - .10), (X - .60, r - .005), (X - .66, r + .045), (X - .60, r + .095), (X - .08, r + .10)], .03, 3), SIDE, y - .045, y + .045, .012), .035)
    body = M.join(body, M.ext(rounded([(X - .13, r + .07), (X + .13, r + .07), (X + .15, r + .125), (X - .15, r + .125)], .015, 2), SIDE, y - .10, y + .07, .006), .02)
    q.append(M.cast("AXLE BOX", "castiron", body, v.pick(.022, .032, .05), tol=2.0))
    q += spring("AXLE SPRING", (X, y - .012), .092, .016, r + .125, hi - .055, 3.0)
    q.append(revolve("SPRING POT", B, [(0, hi + .030), (.075, hi + .030), (.108, hi + .012), (.112, hi - .02), (.112, lo - .01), (0, lo - .01)], v.pick(26, 12, 6), "z").moved(t=(X, y - .012, 0)))
    q.append(tube("ARM BUSH", B, [(X - .62, y - .10, r + .045), (X - .62, y + .10, r + .045)], .060, v.pick(14, 8, 5)))
    q.append(M.slab("ARM BRACKET", B, rounded([(X - .70, r - .02), (X - .55, r - .02), (X - .50, lo + .03), (X - .74, lo + .01)], .03, 2), SIDE, y + .070, y + .086, .003, seg=1))
    q.append(M.turned("AXLE COVER", "bogiegrey", [(0, o + .040), (.050, o + .040), (.060, o + .034), (.064, o + .012), (.100, o + .010), (.106, o + .004), (.130, o + .002), (.136, o - .006), (.136, o - .040), (0, o - .040)], v.pick(28, 14, 6)).moved(t=(X, 0, r)))
    if v.close:
        q += [p.moved(t=(X, 0, r)) for p in M.around([p.moved(t=(.082, o + .009, 0)) for p in M.bolt((0, 0, 0), (0, 1, 0), .012, washer=False)], 6)]
        q += M.hose([(X + .02, o + .036, r + .03), (X + .10, o + .06, r - .01), (X + .20, o + .06, r + .05), (X + .24, y + .085, lo + .08)], .009)
    q += damper("AXLE DAMPER", (X + .215, y + .010, r + .015), (X + .215, y + .010, hi + .01), .028, .55)
    q.append(M.slab("DAMPER LUG", B, rounded([(X + .10, r - .05), (X + .25, r - .02), (X + .25, r + .05), (X + .10, r + .05)], .02, 2), SIDE, y - .05, y - .02, .003, seg=1))
    # ---- the rail guard before the wheel, the magnet brake that lies between the wheels just over the rail
    w = .755 + g
    f = X + r + .05
    if f + .05 < v.gear_half - .02:
        q.append(M.slab("RAIL GUARD", B, rounded([(f - .02, .14), (f + .02, .14), (f + .02, .40), (end - .02, hi - .05), (end - .10, hi - .05), (f - .02, .40)], .015, 2), SIDE, w - .04, w + .04, .003, seg=1))
    magnet = X - r - .10
    if v.gear_high > .92 and magnet > .4:
        q.append(M.slab("MAGNET BRAKE", "blackpaint", rounded([(0, .115), (magnet - .05, .115), (magnet, .15), (magnet, .235), (0, .235)], [0, .02, .02, .01, 0], 2), SIDE, w - .055, w + .055, .004, seg=1))
        q.append(M.slab("MAGNET SHOE", "worn", [(0, .085), (magnet - .06, .085), (magnet - .03, .115), (0, .115)], SIDE, w - .035, w + .035, .002, seg=1))
        q.append(tube("MAGNET HANGER", "zinc", [(magnet - .16, w, .23), (magnet - .16, w, lo - .10)], .022, v.pick(12, 7, 4)))
    # ---- brake discs on the axle, their calipers from the middle beam
    for yy in () if city else (.22, .46) if not driven(v) else (.50,):
        R = r * .74
        ring = [(.10, yy - .035), (.13, yy - .055), (R - .01, yy - .055), (R, yy - .050), (R, yy + .050), (R - .01, yy + .055), (.13, yy + .055), (.10, yy + .035)]
        d = M._revolved("AXLE DISC", "discrust", ring, v.pick(36, 18, 8), 34).moved(t=(X, 0, r))
        q.append(d)
        q.append(M.slab("BRAKE CALIPER", B, rounded([(X - R * .98, r - .05), (X - R * .45, r + .02), (X - R * .45, r + .16), (X - R * .98, r + .15)], .03, 2), SIDE, yy + .060, yy + .095, .004, seg=1))
        if v.close:
            q.append(M.slab("BRAKE CALIPER", B, rounded([(X - R * .98, r - .05), (X - R * .45, r + .02), (X - R * .45, r + .16), (X - R * .98, r + .15)], .03, 2), SIDE, yy - .095, yy - .060, .004, seg=1))
    corners(s, q)
    middle(s, v, y, top, lo - dip, hi - dip + .03, X, r, city)
    if more:
        more(s, v, y, X, r, top)
    return s.ready()


@drawn
def bogie(v):
    return draw(v)


def driven(v):
    return bool(getattr(v, "motor", "no") == "yes")


def middle(s, v, y, top, z0, z1, X, r, city=None):
    """The cross beam, the air springs, the dampers that hold the car's swing, the long one against hunting, the roll bar, motors."""
    s.put(M.slab("BOGIE MIDDLE", B, rounded([(-.24, z0 + .01), (.24, z0 + .01), (.24, z1 - .01), (-.24, z1 - .01)], .03, 3), SIDE, -y + .07, y - .07, .006, seg=1))
    h = top - z1
    bag = [(0, z1 + .012), (.21, z1 + .012), (.225, z1 + .03), (.215, z1 + .05), (.262, z1 + .05 + h * .20), (.272, z1 + .05 + h * .35), (.255, z1 + .05 + h * .52), (.225, top - .03), (.245, top - .022), (.245, top), (0, top)]
    s.both(revolve("AIR SPRING", "bellows", bag, v.pick(36, 18, 8), "z").moved(t=(0, y, 0)), revolve("AIR SPRING PLATE", "bogiegrey", [(0, z1), (.25, z1), (.25, z1 + .016), (0, z1 + .016)], v.pick(28, 14, 8), "z").moved(t=(0, y, 0)))
    o, d = y + .175, .36 if not city else .285                                        # (a metro's shorter arms have their bush at .42)
    s.both(damper("LIFT DAMPER", (d, o - (.06 if not city else .046), z0 + .10), (d, o - (.06 if not city else .046), top - .01), .036, .60))
    s.both(M.slab("DAMPER FOOT", B, rounded([(d - .07, z0 + .05), (d + .07, z0 + .05), (d + .04, z0 + .15), (d - .04, z0 + .15)], .02, 2), SIDE, y + .06, o - .10, .003, seg=1))
    if v.gear_high > .92:                                                            # fast ones: a long damper lies along the side
        s.both(damper("YAW DAMPER", (-.34, o, top - .10), (-.34 - .62, o, top - .13), .048, .60))
        s.both(M.slab("DAMPER BRACKET", B, rounded([(-1.03, top - .24), (-.90, top - .24), (-.88, top - .06), (-1.04, top - .06)], .02, 2), SIDE, y + .06, o - .035, .004, seg=1),
               M.slab("DAMPER ARM", "chassis", rounded([(-.42, top - .17), (-.28, top - .17), (-.22, top + .02), (-.46, top + .02)], .02, 2), SIDE, o - .045, o - .030, .003, seg=1),
               M.slab("DAMPER ARM", "chassis", rounded([(-.42, top - .17), (-.28, top - .17), (-.22, top + .02), (-.46, top + .02)], .02, 2), SIDE, o + .030, o + .045, .003, seg=1))
    if city:  # The motors hang beside the cross beam.
        x, w, z, up = -.185, y - .28, z1 + .045, -.115
        s.put(tube("ROLL BAR", "castiron", [(x, -w, z), (x, w, z)], .030, v.pick(12, 7, 4)))
        w -= .03
        s.both(tube("ROLL BAR ROD", "zinc", [(x, w, z), (up, w, top + .02)], .016, v.pick(10, 6, 4)))
    else:
        s.put(tube("ROLL BAR", "castiron", [(-.33, -y + .02, z0 + .06), (-.33, y - .02, z0 + .06)], .030, v.pick(12, 7, 4)))
        # The upper seat spans the spring and carries the roll link clevis.
        s.box("SPRING CAP", "chassis", (-.36, .14), (y - .18, y + .10), (top - .01, top - .001), 0, 0, both=True)
        s.box("ROLL LINK MOUNT", "chassis", (-.37, -.25), (y - .18, y - .08), (top - .035, top - .005), .005, 1, both=True)
        s.both(tube("ROLL BAR ROD", "zinc", [(-.33, y - .13, z0 + .06), (-.31, y - .13, top - .01)], .016, v.pick(10, 6, 4)))
    s.put(revolve("PIVOT", "castiron", [(0, z0 + .02), (.12, z0 + .02), (.12, top - .02), (0, top - .02)], v.pick(20, 10, 6), "z"))
    s.both(tube("BRAKE PIPE", "galv", [(-X * .95, y + .083, z1 + .13), (-X * .6, y + .083, z1 + .12), (-X * .40, y + .083, z1 - .05), (X * .40, y + .083, z1 - .05), (X * .6, y + .083, z1 + .12), (X * .95, y + .083, z1 + .13)], .008, v.pick(8, 5, 4)))
    if v.close:
        for x, k in ((.10, 1), (-.10, -1)):
            s.both(M.hose([(x, y + .08, z0 + .12), (x + k * .05, y + .15, z0 + .02), (x + k * .12, y + .15, z0 + .10), (x + k * .10, y + .10, z1 - .03)], .012))
        s.both(M.slab("BOGIE PLATE", "alu", M.rect(-.10, z0 + .115, .04, z0 + .20, .006, 1), SIDE, y + .0755, y + .078, 0))
    if city:
        city(s, v, X, r)
    elif driven(v):
        for k in (1, -1):
            m = k * X * .52
            s.put(M.turned("MOTOR", "chassis", [(0, -.36), (.21, -.36), (.235, -.33), (.235, .33), (.21, .36), (0, .36)], v.pick(26, 12, 6)).moved(t=(m, 0, r + .03)),
                  M.slab("GEAR CASE", "chassis", rounded([(k * X * .38, .27), (k * X * 1.0, .20), (k * (X + .20), .30), (k * (X + .20), r + .14), (k * X, r + .22), (k * X * .42, r + .22)], .08, v.pick(4, 2, 1)), SIDE, -.40, -.16, .008, seg=1))


def one(id_, label, weight, base, wheel, half, high, load, speed, mass, bend):
    return Gear(id_, label, bogie, version=2, weight=weight, kinds=("rail_coach",), axles=two(base), wheel=lambda v: wheel, half=lambda v: half, high=high, load=load, speed=speed, mass=mass, bend=bend, driven=moved,
                fields=(YES,), asks=(*ASKS, "gear_half"))


MODULES = (one("coach", "Bogie, for 200 km/h", 4, 2.5, .46, 1.75, .98, 18, 200, 6.4, 100), one("fast", "Bogie, for high speed", 2, 2.5, .46, 1.75, .98, 18, 330, 7.6, 125),
           one("regional", "Bogie, regional", 5, 2.3, .425, 1.6, .90, 18, 160, 6.0, 90), one("shared", "Bogie, long, to be shared", 2, 2.7, .425, 1.8, .90, 20, 330, 6.6, 90))
