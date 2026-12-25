"""What every truck has: the frame's rails, an axle, a wheel (task 0883a, plain: 0836c1's shapes; 0883e makes them in detail).

The rails: x = 0 the front axle, z = 0 their upper edge. The axle: x = 0 its middle, z = 0 the road. The wheel: its middle at 0, the left one.
"""
from __future__ import annotations

import numpy as np

from ..kit import Model, bar, rbox, revolve, tube
from ..truck_frame import Shape
from ..truck_kit import truck_wheel
from ..wheels import tyre
from ._kit import Bench


def rails(v):
    b = Bench(v)
    end, h, y = -v.length, .135, .425
    C = [(-.0, -h), (.075, -h), (.075, -h + .008), (.008, -h + .008), (.008, h - .008), (.075, h - .008), (.075, h), (.0, h)]
    for s in (1, -1):
        b.add(bar("CHASSIS RAIL", "chassis", [(v.front, s * y, -h), (end + .04, s * y, -h)], [(-p, q) for p, q in C], [0, float(s), 0]))
    n = max(2, round((v.length - 1.0) / 1.1))
    for x in (*np.linspace(-1.0, end + .8, n), end + .06):
        b.add(rbox("CROSS MEMBER", "chassis", (.10 if x < end + .1 else .03, 2 * y, .20), (float(x), 0, -h), .01, 1))
    b.add(rbox("ENGINE", "castiron", (1.5, .76, .60), (.05, 0, -.22), .08 if v.near else 0, 1 if v.near else 0))
    for q in (-.18, .18):                                              # the air tanks between the rails
        b.add(tube("AIR TANK", "chassis", [(v.axles_x[0] + 1.6, q, -.38), (v.axles_x[0] + .85, q, -.38)], .115, 16 if v.near else 6))
    b.boxes = [((v.length - .5, .95, .30), ((-.5 - v.length) / 2, 0, -.14))]
    return b.done()


def axle(v):
    b = Bench(v)
    z, r, zf = v.axle_z, v.tyre_r, v.frame_z
    if v.track > 1.0 and not v.twin and v.to_axle == 0 and v.steered:   # a steered one: a cranked beam between the wheels
        s = v.track - .24
        b.add(tube("FRONT AXLE", "castiron", [(0, -s, z - .05), (0, -.55, z - .13), (0, .55, z - .13), (0, s, z - .05)], .06, 10))
    else:
        b.add(tube("REAR AXLE", "castiron", [(0, -.78, z), (0, .78, z)], .085 if v.driven else .06, 14 if v.near else 6))
    if v.driven:
        b.add(revolve("DIFFERENTIAL", "castiron", [(0, -.17), (.10, -.16), (.19, -.05), (.20, .05), (.12, .17), (0, .19)], 12 if v.near else 6).moved(t=(0, 0, z + .01)))
        if v.to_axle:
            b.add(tube("DRIVE SHAFT", "chassis", [(v.to_axle, 0, zf - .26), (.22, 0, z + .03)], .055, 12 if v.near else 6))
    for s in (1, -1):
        if v.springs == "air":
            for d in (-.42, .42):
                b.add(revolve("AIR SPRING", "rubber", [(0, .13), (.11, .13), (.135, .09), (.125, .03), (.14, -.03), (.115, -.08), (.08, -.09), (.08, -.12), (0, -.12)], v.pick(20, 10, 4), "z").moved(t=(d, s * .52, zf - .32)))
        steel = v.springs == "steel"
        b.add(bar("SPRING BEAM", "chassis", [(d, s * .50, z + .02 + (.10 * (abs(d) / .5) ** 2 if steel else -.05 * abs(d) / .5)) for d in np.linspace(-.55, .55, 7 if v.near else 2)],
                  [(-.025, -.05), (.025, -.05), (.025, .05), (-.025, .05)], [0, 0, 1.0]))
    if v.to_axle or not v.steered or v.twin:
        w = .325 if v.twin else max(.20, v.tyre_w / 2 + .04)
        guard(b, v, min(.925 if v.twin else v.track, 1.265 - w), w)
    return b.done()


def guard(b, v, y, w):
    """Plastic mudguards in three pieces, close over the wheel and under the frame's upper edge."""
    r, z = v.tyre_r + .055, v.axle_z
    top = v.frame_z - z - .02                                          # where a body lies low over the wheel, the guard is flat on top
    for s in (1, -1):
        for a0, a1 in ((10, 58), (62, 118), (122, 170)) if v.near else ((10, 170),):
            a = np.radians(np.linspace(a0, a1, v.pick(12, 5, 5)))
            path = np.stack([r * np.cos(a), np.full(len(a), s * y), z + np.minimum(r * np.sin(a), max(top, v.tyre_r + .012))], 1)
            up = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
            sec = [(0, -w), (.0, -w + .01), (.010, -w + .025), (.010, w - .025), (.0, w - .01), (0, w), (-.030, w), (-.030, w - .006), (-.006, w - .02), (-.006, -w + .02), (-.030, -w + .006), (-.030, -w)] if v.close else [(0, -w), (0, w), (-.01, w), (-.01, -w)]
            b.add(bar("MUDGUARD", "black", path, sec, up, angle=30))


def wheel(v):
    if not v.near:                                                     # in traffic: a tyre and a disc in it
        r, w, q = v.tyre_r, v.tyre_w / 2, v.rim_r
        deep = w - (.12 if v.twin else .03)
        return Model([revolve("TYRE", "rubber", [(q, -w), (r * .97, -w), (r, 0), (r * .97, w), (q, w), (q, deep)], 12, angle=50), revolve("RIM", "alu" if v.rim in ("alloy", "cover") else "rim", [(q, deep), (0, deep + .03)], 12, angle=50)])
    k = 32
    out = [tyre(v.tyre_r, v.tyre_w, v.rim_r + .016, k, True, truck=True, block=.022 if v.tread == "site" else .010)] + truck_wheel(v.rim, v.rim_r, v.tyre_w, True, dish=v.twin)
    if v.twin:
        turn = np.diag([-1., -1., 1.])
        out += [tyre(v.tyre_r, v.tyre_w, v.rim_r + .016, 24, False).moved(turn, (0, -v.tyre_w - .03, 0)), out[1].moved(turn, (0, -v.tyre_w - .03, 0))]
    return Model(out)


MODULES = (
    Shape("rails", "Frame", rails, asks=("length", "front", "axles_x")),
    Shape("axle", "Axle", axle, asks=("axle_z", "tyre_r", "tyre_w", "frame_z", "springs", "driven", "steered", "twin", "track", "to_axle")),
    Shape("wheel", "Wheel", wheel, asks=("tyre_r", "tyre_w", "rim_r", "rim", "tread", "twin")),
)
