"""What hangs on the frame's sides (task 0883a, plain; 0883e makes them in detail). Drawn for the left side: x = 0 the front end, the
thing reaches back to -room; z = 0 the frame's upper edge; y from the vehicle's middle (the rail stands at 0.43).
"""
from __future__ import annotations

import numpy as np

from ..kit import SIDE, plate, rbox, rect, revolve
from ..truck_frame import Field, Number, Option, Thing
from ._kit import Bench, markers

WIDE, HIGH = .64, .62                       # an aluminium tank across and upright: 0.39 m2, so 600 litres are 1.5 m long


def tank_room(v):
    return round(.0 + (v.litres or 0) / 1000 / (WIDE * HIGH) * 1.0, 3)


def tank(v):
    b, L = Bench(v), tank_room(v)
    z, y = -.38, .86
    if v.style == "drum":
        r = .315
        b.add(revolve("FUEL TANK", "alu", [(0, -L / 2), (r - .03, -L / 2), (r, -L / 2 + .03), (r, L / 2 - .03), (r - .03, L / 2), (0, L / 2)], 36 if v.near else 8, "x").moved(t=(-L / 2, y, z)))
        b.boxes.append(((L, .56, .56), (-L / 2, y, z)))
    else:
        b.block("FUEL TANK", "alu" if v.style == "alu" else "chassis", (L, WIDE, HIGH), (-L / 2, y, z), .13 if v.style == "alu" else .04, 3, far=True)
        for q in (-.32, .32):
            b.block("TANK STRAP", "steel", (.045, WIDE + .015, HIGH + .015), (-L / 2 + q * L, y, z), .135 if v.style == "alu" else .045)
    b.add(revolve("TANK CAP", "black", [(0, .035), (.048, .035), (.055, .028), (.055, -.03)], 20, "z").moved(t=(-L / 2, y + .1, z + HIGH / 2)))
    return b.done()


def box(name, mat, h, w, ribs=0):
    def make(v):
        b, L = Bench(v), v.length
        z, y = -.02 - h / 2, .56 + w / 2
        b.block(name, mat, (L, w, h), (-L / 2, y, z), .03, 2, far=True)
        for q in range(ribs):
            b.block(name + " RIB", mat, (L - .06, .02, .05), (-L / 2, y + w / 2 + .003, z - h * .26 + h * .26 * q), .01, 1)
        if not ribs:
            for q in (-.3, .3):
                b.block(name + " CATCH", "steel", (.05, .015, .09), (-L / 2 + q * L, y + w / 2 + .004, z + h * .30), .004, 1)
        return b.done()
    return make


def exhaust(v):
    b = Bench(v)
    b.block("SILENCER", "steel", (.62, .60, .56), (-.31, .86, -.32), .06, 3, far=True)
    b.rail("EXHAUST", "steel", [(-.31, 1.10, -.46), (-.31, 1.17, -.52)], .06)
    return b.done()


def spare(v):
    from ..truck_kit import truck_wheel
    from ..wheels import tyre
    b, r = Bench(v), v.tyre_r
    flat = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
    for p in [tyre(r, v.tyre_w, v.rim_r + .016, 28 if v.near else 8, False, truck=True), *truck_wheel("steel", v.rim_r, v.tyre_w, v.near)[:2]]:
        b.add(p.moved(flat, (-r, .66, -.05 - .19)))
    b.boxes.append(((2 * r, 1.0, .3), (-r, .68, -.24)))
    return b.done()


def guard(v):
    """The side guard of a truck: two rails 0.35 … 0.95 m above the road, at most 0.12 m inside the body (UN R73)."""
    b, L, d = Bench(v), v.length, -v.frame_z
    for z in (.50, .77):
        b.block("SIDE GUARD", "alu", (L, .03, .10), (-L / 2, 1.215, z + d), .008, 1)
    for x in np.linspace(-.12, -L + .12, max(2, round(L / 1.1))):
        b.block("GUARD POST", "chassis", (.05, .03, .55), (float(x), 1.19, .72 + d), .004, 1)
    if L > .9:
        markers(b, (-L / 2,), 1.235, .77 + d, 2, side=1)
    b.boxes.append(((L, .03, .40), (-L / 2, 1.215, .64 + d)))
    return b.done()


def skirt(v):
    b, L, d = Bench(v), v.length, -v.frame_z
    n = max(1, round(L / 1.1))
    for k in range(n):
        a, c = -L * k / n - .004, -L * (k + 1) / n + .004
        b.add(plate("SKIRT PANEL", "body", np.asarray(rect(c, .33 + d, a, -.03, .012, 2)), SIDE, 1.185, 1.215, .008))
    b.block("SKIRT FOOT", "black", (L - .02, .05, .07), (-L / 2, 1.185, .31 + d), .015, 1)
    if L > .9:
        markers(b, (-L / 2,), 1.217, .62 + d, 2, side=1)
    b.boxes.append(((L, .03, -.33 - d), (-L / 2, 1.20, (.30 + d) / 2)))
    return b.done()


long_ = lambda lo, hi, step=.05: Number("length", "Length", lo, hi, step, "m")                      # noqa: E731
room = lambda v: v.length or 0.0                                                                # noqa: E731
MODULES = (
    Thing("tank", "Fuel tank", tank, weight=5, where="side", room=tank_room, grow="litres", likes=600, most=2, mass=lambda v: .1 + .00085 * v.litres,
          fields=(Number("litres", "Litres", 150, 900, 50, "l"), Field("style", "Shape", (Option("alu", "Aluminium, round edges"), Option("drum", "Drum"), Option("box", "Steel box"))))),
    Thing("battery", "Battery box", box("BATTERY BOX", "black", .46, .56, 3), weight=4, room=room, grow="length", likes=.55, fields=(long_(.40, .90),), mass=.15),
    Thing("traction", "Traction batteries", box("BATTERY", "chassis", .62, .60), weight=0, room=room, grow="length", likes=2.2, most=2, fields=(long_(.70, 2.40, .1),), gives=("traction",), mass=lambda v: .55 * v.length),
    Thing("adblue", "AdBlue tank", box("ADBLUE TANK", "black", .50, .46), weight=3, room=room, grow="length", likes=.40, fields=(long_(.30, .60),), mass=.08),
    Thing("toolbox", "Tool box", box("TOOL BOX", "stainless", .46, .56), weight=2, room=room, grow="length", likes=.70, most=4, fields=(long_(.40, 1.50),), mass=.05),
    Thing("silencer", "Silencer", exhaust, weight=2, room=lambda v: .64, mass=.12),
    Thing("spare", "Spare wheel", spare, weight=1, asks=("tyre_r", "tyre_w", "rim_r"), room=lambda v: 2 * v.tyre_r + .02, mass=.10),
    Thing("side_guard", "Side guard", guard, weight=5, asks=("length", "frame_z"), fills=True, mass=.04),
    Thing("skirts", "Side skirts", skirt, weight=2, asks=("length", "frame_z"), fills=True, mass=.05),
)
