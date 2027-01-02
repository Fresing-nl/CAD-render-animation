"""Wheel, axle, exhaust, battery, frame (task 0887a). The wheel: its middle at 0, the left one. The axle: x = 0 its middle, z = 0 the road.
Exhaust and battery: x = 0 the front axle, z = 0 the road. The frame of a chassis: x = 0 the cab's back wall, z = 0 its upper edge."""
from __future__ import annotations

import numpy as np

from .. import van_kit
from ..chassis._kit import Bench
from ..kit import Model, bar, rbox, revolve, tube
from ..van_frame import Shape


def wheel(v):
    return Model(van_kit.wheel(v))


def axle(v):
    b, z = Bench(v), v.axle_z
    end = v.track - (.16 if v.twin else .08)
    b.rail("FRONT AXLE" if v.steered else "REAR AXLE", "chassis", [(0, -end, z - (.05 if v.steered else 0)), (0, end, z - (.05 if v.steered else 0))], .042, 10)
    if v.driven:
        b.add(revolve("DIFFERENTIAL", "castiron", [(0, -.13), (.08, -.12), (.14, -.04), (.14, .04), (.08, .12), (0, .13)], 18 if v.near else 6).moved(t=(0, 0, z)))
    if v.near:
        b.pair([bar("LEAF SPRING", "chassis", [(d, .52, z + .06 + .10 * (d / .6) ** 2) for d in np.linspace(-.55, .55, 7)], [(-.012, -.035), (.012, -.035), (.012, .035), (-.012, .035)], [0, 0, 1.0]),
                revolve("BRAKE DRUM", "castiron", [(0, .05), (.13, .05), (.13, -.03), (0, -.03)], 20).moved(t=(0, end, z))])
        if not v.steered and not v.driven and v.form == "chassis" and v.drive == "front":
            # The wheel carries the rotor. Only its bearing housing remains on the dead beam.
            m = b.done()
            m.parts = [p for p in m.parts if p.name != "BRAKE DRUM"]
            for side in (-1, 1):
                m.parts.append(tube("REAR HUB", "castiron", [(0, side * end, z), (0, side * (v.track - .013), z)], .071, 16))
            return m
    return b.done()


def exhaust(v):
    b, r = Bench(v), -v.wheelbase
    z = .33
    end = r + .66                                                      # out at the right side, before the rear wheel: nothing of it is at the rear
    b.rail("EXHAUST", "steel", [(-.6, -.35, z), (r * .6, -.38, z), (end + .25, -.42, z), (end, -.62, z - .02), (end, -.80, z - .03)], .028, 8)
    if v.near:
        b.block("SILENCER", "steel", (.55, .26, .14), (r * .5, -.38, z), .06, 3)
    return b.done()


def battery(v):
    b, long = Bench(v), v.wheelbase - 1.15
    b.block("BATTERY BOX", "dark", (long, 1.25, .15), (-v.wheelbase / 2, 0, .295), .02, 2)
    if v.near:
        for x in np.arange(-long / 2 + .2, long / 2 - .1, .45):
            b.block("BATTERY RIB", "chassis", (.04, 1.27, .012), (-v.wheelbase / 2 + float(x), 0, .216), .003, 1)
    return b.done()


def tank(v):
    """(length, middle) of the fuel tank between the cab and the rear wheel, on the left; None = no room for one."""
    room = v.wheelbase + v.cab_back - max(v.tyre_r + .10, .64)             # (the spring reaches further than the tyre)
    return (min(.75, room), -.06 - min(.75, room) / 2) if room > .30 else None


def light_rails(b, v, L):
    for y in (.38, -.38):
        b.block("FRAME RAIL", "chassis", (L, .06, .15), (-L / 2, y, -.075), 0, 0)
    if tank(v):
        b.block("FUEL TANK", "dark", (tank(v)[0], .42, .26), (tank(v)[1], .60, -.24), 0, 0)
    b.boxes = [((L, .90, .16), (-L / 2, 0, -.075))]
    return b.done()


def rails(v):
    b, L, h, y = Bench(v), v.length, .075, .38
    C = [(0, -h), (.06, -h), (.06, -h + .006), (.006, -h + .006), (.006, h - .006), (.06, h - .006), (.06, h), (0, h)]
    if not v.near:
        return light_rails(b, v, L)
    for s in (1, -1):
        b.add(bar("FRAME RAIL", "chassis", [(.35, s * y, -h), (-L + .03, s * y, -h)], [(-p, q) for p, q in C], [0, float(s), 0]))
    for x in np.linspace(-.3, -L + .25, max(2, round(L / .8))):
        press = v._got.get("press")
        if v.full and press is not None and abs(x - press) < .27:
            x = press + .29
        b.add(tube("CROSS MEMBER", "chassis", [(float(x), -y, -h), (float(x), y, -h)], .03, 8 if v.near else 4))
    b.block("END BEAM", "chassis", (.05, 1.5, .12), (-L + .03, 0, -h), .01, 1)
    if tank(v):
        b.block("FUEL TANK", "dark", (tank(v)[0], .42, .26), (tank(v)[1], .60, -.24), .05, 2)
        if v.full:
            length, centre = tank(v)
            for x in (centre - .3 * length, centre + .3 * length):
                path = [(x, y, z) for y, z in ((.38, -.10), (.795, -.10), (.818, -.14), (.818, -.345),
                                                (.787, -.379), (.413, -.379), (.383, -.34), (.383, -.14))]
                b.add(bar("TANK STRAP", "steel", path, [(-.017, -.003), (.017, -.003), (.017, .003), (-.017, .003)], [1., 0, 0]))
    if v.full and v._got.get("press") is not None:
        # Cab equaliser, paired cables and loops to the wheel ends. The last bend takes axle travel.
        rear = -v.wheelbase - v.cab_back
        for sign in (-1, 1):
            path = [(0., .051 + sign * .052, -.257), (-.245, sign * .165, -.241),
                    (rear + .47, sign * .178, -.238), (rear + .188, sign * .321, -.29),
                    (rear + .106, sign * .59, -.325), (rear, sign * .808, -.35)]
            b.add(tube("PARK CABLE", "black", path, .006, 8))
            for x, y, z in path[1:-2]:
                b.block("CABLE CLIP", "steel", (.013, .023, .026), (x, y, z), .003, 1)
        if tank(v):
            b.add(tube("TANK FEED", "black", [(centre, .397, -.219), (centre, .318, -.207),
                                              (-.166, .277, -.181), (0., .277, -.181)], .007, 8))
    b.boxes = [((L, .90, .16), (-L / 2, 0, -h))]
    return b.done()


MODULES = (
    Shape("wheel", "Wheel", wheel, asks=("tyre_r", "tyre_w", "rim_r", "rim", "twin")),
    Shape("axle", "Axle", axle, asks=("axle_z", "track", "driven", "steered", "twin", "form", "drive"), close=False),
    Shape("exhaust", "Exhaust", exhaust, asks=("wheelbase",), close=False),
    Shape("battery", "Battery", battery, asks=("wheelbase",), close=False),
    Shape("rails", "Frame", rails, full=True, asks=("length", "wheelbase", "cab_back", "tyre_r"), close=False),
)
