"""Wheel, axle, exhaust, battery, frame (task 0887a). The wheel: its middle at 0, the left one. The axle: x = 0 its middle, z = 0 the road.
Exhaust and battery: x = 0 the front axle, z = 0 the road. The frame of a chassis: x = 0 the cab's back wall, z = 0 its upper edge."""
from __future__ import annotations

import numpy as np

from .. import van_body, wheels
from ..chassis._kit import Bench
from ..kit import Model, bar, rbox, revolve, tube
from ..van_frame import Shape


def wheel(v):
    if not v.near:                                                     # in traffic: a tyre and a disc in it
        r, w, q = v.tyre_r, v.tyre_w / 2, v.rim_r
        deep = w - (.10 if v.twin else .03)
        return Model([revolve("TYRE", "rubber", [(q, -w), (r * .97, -w), (r, 0), (r * .97, w), (q, w), (q, deep)], 12, angle=50), revolve("RIM", "rim", [(q, deep), (0, deep + .02)], 12, angle=50)])
    out = [wheels.tyre(v.tyre_r, v.tyre_w, v.rim_r + .012, 32, True), *van_body.rim_of(v.rim, v.rim_r, v.tyre_w, True)]
    if v.twin:
        turn, inner = np.diag([-1., -1., 1.]), (0, -v.tyre_w - .03, 0)
        out += [wheels.tyre(v.tyre_r, v.tyre_w, v.rim_r + .012, 24, False).moved(turn, inner), out[1].moved(turn, inner)]
    return Model(out)


def axle(v):
    b, z = Bench(v), v.axle_z
    end = v.track - (.16 if v.twin else .08)
    b.rail("FRONT AXLE" if v.steered else "REAR AXLE", "chassis", [(0, -end, z - (.05 if v.steered else 0)), (0, end, z - (.05 if v.steered else 0))], .042, 10)
    if v.driven:
        b.add(revolve("DIFFERENTIAL", "castiron", [(0, -.13), (.08, -.12), (.14, -.04), (.14, .04), (.08, .12), (0, .13)], 18 if v.near else 6).moved(t=(0, 0, z)))
    if v.near:
        b.pair([bar("LEAF SPRING", "chassis", [(d, .52, z + .06 + .10 * (d / .6) ** 2) for d in np.linspace(-.55, .55, 7)], [(-.012, -.035), (.012, -.035), (.012, .035), (-.012, .035)], [0, 0, 1.0]),
                revolve("BRAKE DRUM", "castiron", [(0, .05), (.13, .05), (.13, -.03), (0, -.03)], 20).moved(t=(0, end, z))])
    return b.done()


def exhaust(v):
    b, r, e = Bench(v), -v.wheelbase, v.rear
    z = .33
    b.rail("EXHAUST", "steel", [(-.6, -.35, z), (r * .6, -.38, z), (r * .85, -.44, z)] + ([(r - .55, -.55, z - .02), (max(e + .08, r - 1.1), -.60, z - .02)] if v.near else []), .028, 8)
    if v.near:
        b.block("SILENCER", "steel", (.55, .26, .14), (r * .55, -.38, z), .06, 3)
    return b.done()


def battery(v):
    b, long = Bench(v), v.wheelbase - 1.15
    b.block("BATTERY BOX", "dark", (long, 1.25, .15), (-v.wheelbase / 2, 0, .295), .02, 2)
    if v.near:
        for x in np.arange(-long / 2 + .2, long / 2 - .1, .45):
            b.block("BATTERY RIB", "chassis", (.04, 1.27, .012), (-v.wheelbase / 2 + float(x), 0, .216), .003, 1)
    return b.done()


def light_rails(b, L):
    for y in (.38, -.38):
        b.block("FRAME RAIL", "chassis", (L, .06, .15), (-L / 2, y, -.075), 0, 0)
    b.block("FUEL TANK", "dark", (.75, .42, .26), (-.75, .60, -.24), 0, 0)
    b.boxes = [((L, .90, .16), (-L / 2, 0, -.075))]
    return b.done()


def rails(v):
    b, L, h, y = Bench(v), v.length, .075, .38
    C = [(0, -h), (.06, -h), (.06, -h + .006), (.006, -h + .006), (.006, h - .006), (.06, h - .006), (.06, h), (0, h)]
    if not v.near:
        return light_rails(b, L)
    for s in (1, -1):
        b.add(bar("FRAME RAIL", "chassis", [(.35, s * y, -h), (-L + .03, s * y, -h)], [(-p, q) for p, q in C], [0, float(s), 0]))
    for x in np.linspace(-.3, -L + .25, max(2, round(L / .8))):
        b.add(tube("CROSS MEMBER", "chassis", [(float(x), -y, -h), (float(x), y, -h)], .03, 8 if v.near else 4))
    b.block("END BEAM", "chassis", (.05, 1.5, .12), (-L + .03, 0, -h), .01, 1)
    b.block("FUEL TANK", "dark", (.75, .42, .26), (-.75, .60, -.24), .05, 2)
    b.boxes = [((L, .90, .16), (-L / 2, 0, -h))]
    return b.done()


MODULES = (
    Shape("wheel", "Wheel", wheel, asks=("tyre_r", "tyre_w", "rim_r", "rim", "twin"), close=False),
    Shape("axle", "Axle", axle, asks=("axle_z", "track", "driven", "steered", "twin"), close=False),
    Shape("exhaust", "Exhaust", exhaust, asks=("wheelbase", "rear"), close=False),
    Shape("battery", "Battery", battery, asks=("wheelbase",), close=False),
    Shape("rails", "Frame", rails, asks=("length",), close=False),
)
