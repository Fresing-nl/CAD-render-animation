"""A wheel set under a leg (task 0889e): one wheel in a fork, or two on both sides of a post, under a ring that turns; hub motor, brake, hoses.

Own zero: on the ground right under the ring's middle; +y is the machine's outside. ``wheel_1`` / ``wheel_2`` roll, the whole turns ("itself").
Numbers: ``r`` ``w`` tyre, ``n`` wheels, ``gap`` between the middles of two, ``ring`` = the ring's height, ``rr`` its radius, ``solid`` tyres, ``driven``, ``guard`` = bars before the tyre.
"""
from __future__ import annotations

import numpy as np

from ..kit import Door
from ._steel import BED, FRONT, GREY, SIDE, STEEL, TOP, Bench, bar, big_wheel, bolts, plate, rbox, revolve, ring, rounded, slab, tube, tyre_of
from ._straddle import shape


def _fender(b, r, w):
    # The turned-down lip passes outside the tread and inside both fork plates.
    arc = np.radians(np.linspace(45, 135, 13))
    up = np.stack((np.cos(arc), np.zeros_like(arc), np.sin(arc)), axis=1)
    path = (r+.046)*up+[0, 0, r]
    edge = w/2+.033
    b.add(bar("FENDER", BED, path, [(-.007, -edge), (.007, -edge), (.007, edge), (-.007, edge)], up=up, angle=32))
    for sign in (-1, 1):
        y = sign*edge
        b.add(bar("FENDER EDGE", BED, path, [(-.055, y-.006), (.007, y-.006),
                  (.007, y+.006), (-.055, y+.006)], up=up, angle=32))
        for x in (-.235, .235):
            b.block("FENDER CLIP", GREY, (.066, .04, .072), (x, y+sign*.012, r+.731))


def make(v, d):
    b = Bench(v)
    r, w, H, rr = d.r, d.w, d.ring, d.rr
    c = .006 if v.close else 0
    ys = [0.0] if d.n == 1 else [d.gap / 2, -d.gap / 2]
    t = max(.03, .045 * r)
    portal = v.full and d.limit == 55 and d.n == 1
    if portal:
        _fender(b, r, w)
        b.block("ROTARY UNION", GREY, (.24, .10, .12), (0, -.34, H-.119))
    # the ring that turns: two races and the bolts between
    if v.near:
        b.add(revolve("SLEW RING", STEEL, [(rr, H), (rr, H - .045), (rr * .985, H - .05), (rr * .80, H - .05), (rr * .80, H)], v.pick(40, 20, 10), "z", closed=True))
        b.add(revolve("SLEW RING", BED, [(0, H - .05), (rr * 1.04, H - .05), (rr * 1.04, H - .05 - t), (0, H - .05 - t)], v.pick(40, 20, 10), "z"))
    if v.close:
        b.add(bolts("RING BOLTS", [(x, y, H - .05 - t) for x, y in ring(0, 0, rr * .93, 24)], "-z", .013, .015))
    top = H - .05 - t
    if d.n == 1:                                                # a fork over the tyre
        y1 = w / 2 + (.045 if portal else .055) + t
        crown = 2 * r + .07
        dep = min(rr * 1.0, .62 * r)
        if v.near:
            for s in (1, -1):
                o = [(-dep, top), (dep, top), (dep * .96, r + .62 * r), (.30 * r, r - .12 * r), (.16 * r, r - .27 * r), (-.16 * r, r - .27 * r), (-.30 * r, r - .12 * r), (-dep * .96, r + .62 * r)]
                b.add(slab("FORK CHEEK", BED, rounded(o, [0, 0, .12, .10, .08, .08, .10, .12], v.pick(4, 1, 1)), SIDE, s * (y1 - t), s * y1, c, sides=2))
                for x in (1, -1):                               # an edge flange along each cheek
                    p = np.array([(x * dep, top), (x * dep * .96, r + .62 * r), (x * .30 * r, r - .12 * r)])
                    q = np.array([p[0], p[1], p[2]]) + [[-x * t, 0], [-x * t, 0], [-x * t, 0]]
                    b.add(slab("FORK FLANGE", BED, np.concatenate([p, q[::-1]]), SIDE, s * (y1 - .5 * t), s * (y1 + .055), 0))
            b.block("FORK CROWN", BED, (2 * dep, 2 * y1 - 2 * t, max(.05, top - crown)), (0, 0, (top + crown) / 2), .01 if v.close else 0, 1)
            for s in (1, -1):
                cap = .055 if portal else .07
                b.add(revolve("AXLE HOUSING", GREY, [(0, cap), (.13 * r + .06, cap), (.13 * r + .09, .04), (.13 * r + .09, 0), (0, 0)], v.pick(24, 12, 6)).moved(np.diag([1., s, 1]), (0, s * y1, r)))
                if v.close:
                    b.add(bolts("AXLE BOLTS", [(x, s * (y1 + .04), z) for x, z in ring(0, r, .13 * r + .07, 10)], "y" if s > 0 else "-y", .013, .014))
            if d.driven:                                        # the motor stands out on the inner side
                b.add(revolve("HUB MOTOR", "castiron", [(0, .30), (.10, .30), (.115, .28), (.115, .16), (.145, .15), (.145, .06), (0, .06)], v.pick(22, 12, 6)).moved(np.diag([1., -1, 1]), (0, -y1, r)))
                if v.close:
                    for k, x in enumerate((-.05, .05)):
                        b.add(tube("HUB HOSE", "black", [(x, -y1 - .28, r + .02), (x * 1.5, -y1 - .34, r + .30), (x * 2, -y1 - .16, top - .35), (x * 1.5, -y1 - .06, top - .02)], .018, 8, spline=5))
        else:
            b.block("FORK CHEEK", BED, (dep * 1.7, 2 * y1, top - 1.5 * r), (0, 0, (top + 1.5 * r) / 2), 0, 0)
        guard = y1
    else:                                                       # a post between two tyres
        pw = max(.16, d.gap - w - .10)
        dep = min(rr, .60 * r)
        o = [(-dep, top), (dep, top), (dep * .92, r + .85 * r), (.36 * r, r + .10 * r), (.28 * r, r - .24 * r), (-.28 * r, r - .24 * r), (-.36 * r, r + .10 * r), (-dep * .92, r + .85 * r)]
        if v.near:
            for s in (1, -1):
                b.add(slab("POST CHEEK", BED, rounded(o, [0, 0, .15, .10, .08, .08, .10, .15], v.pick(4, 1, 1)), SIDE, s * (pw / 2 - .02), s * pw / 2, c))
            i = [(x * .90, z if z > top - 1e-6 else z + .03) for x, z in o]
            b.add(plate("POST BOX", BED, rounded(i, [0, 0, .15, .10, .08, .08, .10, .15], v.pick(4, 1, 1)), SIDE, -pw / 2 + .015, pw / 2 - .015))
            b.block("POST HEAD", BED, (2 * dep + .06, min(2 * rr, d.gap + w * .6), .10), (0, 0, top - .05), .01 if v.close else 0, 1)
            for x in (1, -1):
                q = slab("POST GUSSET", BED, [(-rr * .9, 0), (rr * .9, 0), (pw / 2, -min(.5 * r, top - 2 * r - .02 if top - 2 * r > .12 else .10)), (-pw / 2, -min(.5 * r, top - 2 * r - .02 if top - 2 * r > .12 else .10))], FRONT, -.012, .012, 0)
                b.add(q.moved(t=(x * dep * .8, 0, top - .10)))
            for s in (1, -1):
                b.add(revolve("HUB MOTOR" if d.driven else "AXLE HOUSING", GREY, [(0, .02), (.34 * r, .02), (.34 * r, -.03), (0, -.03)], v.pick(26, 12, 6)).moved(np.diag([1., s, 1]), (0, s * (pw / 2 + .01), r)))
            if v.close:
                b.add(rbox("STEER VALVE", STEEL, (.16, pw * .7, .12), (0, 0, top - .16), .01, 1))
                for k, x in enumerate((-.06, .06)):
                    b.add(tube("HUB HOSE", "black", [(x, pw / 2 + .02, top - .12), (x * 1.6, pw / 2 + .05, r + r * .75), (x * .8, pw / 2 + .035, r + .22 * r)], .018, 8, spline=5))
        else:
            b.block("POST BOX", BED, (dep * 1.6, pw, top - r), (0, 0, (top + r) / 2), 0, 0)
        guard = d.gap / 2 + w / 2 + .05
    ty = tyre_of(r, w, solid=bool(d.solid))
    doors = {"itself": Door((0.0, 0.0, 0.0), "z", float(d.limit))}
    for k, y in enumerate(ys):
        node = f"wheel_{k + 1}"
        big_wheel(b, ty, node, (0, y, r), 1 if y >= 0 else -1, d.driven)
        doors[node] = Door((0.0, y, r), "y", 360.0)
    if v.close and d.guard:                                     # a guard before the tyre at both ends: nobody's foot gets under
        for x in (1, -1):
            for s in (1, -1):
                b.add(tube("WHEEL GUARD", GREY, [(x * .10 * r, s * guard, r * .92), (x * (r + .10), s * guard, .40)], .026, 10))
            b.block("WHEEL GUARD", "yellow_hose", (.05, 2 * guard + .10, .22), (x * (r + .12), 0, .38), .015, 1)
            for y in np.linspace(-guard + .05, guard - .05, 4):
                b.add(slab("WHEEL GUARD", "black", [(-.05, -.11), (0, -.11), (.05, .11), (0, .11)], TOP, 0, .003, 0).moved(np.array([[0., 0, x], [x, 0, 0], [0, 1, 0]]), (x * (r + .145), y, .38)))
    b.boxes = [((2 * r, max(ys) - min(ys) + w, 2 * r * .98), (0, 0, r))]
    b.doors = doors
    return b.done()


shape("wheel_set", "Wheel set", make, full=True)
