"""Plain fronts and rears (task 0888a). b, c and d make their own, with a face of our own; these stay for a type that has none yet."""
from __future__ import annotations

import numpy as np

from ..bus_frame import Front, Rear
from ..kit import Door as Hinge
from ._kit import Bench, cap, facing, lamp_box, number_plate, rbox, tube       # noqa: F401


def faces(b, v, deep, r, sign, screen):
    """The end wall from below: bumper, panel, glass, header; ``screen`` = ((from, to) heights of glass, …)."""
    n, z = v.pick(12, 7, 3), v.skirt - .02
    for lo, hi in (*screen, (v.edge, v.edge)):
        if lo - z > .01:
            b.add(cap("FRONT PANEL" if sign > 0 else "REAR PANEL", "body", v.half, deep, r, z, lo, n, sign=sign))
        if hi - lo > .01:
            b.add(cap("SCREEN GLASS" if sign > 0 else "REAR GLASS", "glass", v.half - .004, deep - .004, r, lo, hi, n, .012, sign))
        z = hi
    rise = v.roof_z - v.edge
    for k, (lo, hi) in enumerate(((0, .4), (.4, .72), (.72, .9), (.9, 1.0)) if b.near else ((0, .55), (.55, 1.0))):      # over the glass in steps, as the roof's shoulder goes
        d = (0, .02, .06, .13)[k] if b.near else (0, .08)[k]
        b.add(cap("ROOF CAP PANEL", "body", v.half - d, deep - d, r, v.edge + rise * lo, v.edge + rise * hi, n, 0, sign))
    x = sign * deep / 2
    b.add(rbox("END FLOOR", "dark", (deep * .85, 2 * v.half - .12, .03), (x - sign * .02, 0, v.skirt + .04), 0, 0))
    if b.near:
        for q in (1, -1):
            b.add(rbox("PILLAR", "black", (.06, .05, v.edge - v.skirt), (sign * .04, q * (v.half - .045), (v.edge + v.skirt) / 2), 0, 0))


def wipers(b, x, z) -> None:
    """Two wipers that lie along the screen's lower edge and sweep up side by side (``wiper_a``, ``wiper_b``)."""
    for node, y in (("wiper_a", .86), ("wiper_b", -.02)):
        for name, r, p in (("WIPER ARM", .011, [(x + .022, y, z), (x + .022, y - .45, z + .015)]), ("WIPER BLADE", .008, [(x + .010, y - .04, z + .035), (x + .010, y - .86, z + .035)])):
            b.rail(name, "black", p, r, 6)
            b.out[-1].node = node
        b.add(rbox("WIPER HOLDER", "black", (.012, .03, .03), (x + .016, y - .45, z + .025), 0, 0, node=node), rbox("WIPER SPINDLE", "black", (.05, .05, .05), (x, y, z), .008, 1, node=node))
        b.doors[node] = Hinge((x, y, z), "x", -85.0, "")


def front(low):
    def make(v):
        b, d, two = Bench(v), v.length, v.upper_z > 0
        screen = ((low if v.skirt < .5 else 1.1, (v.upper_z or v.edge) - .12), *(((v.upper_z + .55, v.edge - .06),) if two else ()))
        faces(b, v, d, .38, 1, screen)
        if b.near:
            b.add(rbox("DESTINATION SIGN", "black", (.10, 1.9, .26), (d - .14, 0, screen[0][1] - .16), .01, 1), rbox("BUMPER LIP", "black", (.05, 1.7, .12), (d + .001, 0, v.skirt + .07), .012, 1))
            wipers(b, d + .012, screen[0][0] + .05)
        x, z = d + .004, .68
        for y, nm, kind, mat, w, fn in ((.93, "dipped.L", "dipped", "lens_glass", .15, ""), (.76, "main.L", "main", "lens_glass", .12, "")):
            b.lamp("HEADLAMP", nm, kind, (.03, w, .12), (x, y, z), (1, 0, 0), .012, mat, both=True, function=fn)
        b.lamp("DAY LIGHT STRIP", "day.L", "daytime", (.02, .30, .022), (x, .85, z + .095), (1, 0, 0), .006, "white_lamp", both=True)
        b.lamp("FRONT INDICATOR", "turn_front.L", "indicator", (.02, .30, .03), (x, .85, z - .10), (1, 0, 0), .006, "lens_amber", both=True, function="left")
        b.lamp("FRONT POSITION LAMP", "position.L", "front_position", (.02, .05, .05), (x, .86, z - .16), (1, 0, 0), .01, "white_lamp", both=True)
        b.lamp("OUTLINE LAMP", "outline_front.L", "outline_front", (.02, .06, .03), (d + .002, v.half - .36, v.edge + .04), (1, 0, 0), .006, "white_lamp", both=True)
        b.add(*number_plate(np.array([d + .002, 0.0, .46]), np.array([1.0, 0, 0])))
        return b.done()
    return make


def rear(low):
    """``low`` = the rear window's lower edge above the floor inside; None = closed."""
    def make(v):
        b, d, top = Bench(v), v.length, v.edge
        screen = () if low is None else ((max(low, 1.5) if not v.upper_z else v.upper_z + .62, top - .22),)
        faces(b, v, d, .20, -1, screen)
        if b.near:
            b.add(rbox("ENGINE COVER PANEL", "body", (.012, 1.5, .62), (-d - .003, 0, 1.12), .004, 1), rbox("REAR BUMPER LIP", "black", (.05, 2.0, .14), (-d - .002, 0, v.skirt + .08), .015, 1))
        x = -d - .006
        for z, nm, kind, mat, fn in ((1.36, "turn_rear.L", "indicator", "lens_amber", "left"), (1.24, "stop.L", "stop", "lens_red", ""), (1.12, "tail.L", "tail", "lens_red", ""), (.96, "reverse.L", "reversing", "lens_white", "")):
            b.lamp("REAR LAMP", nm, kind, (.03, .10, .10), (x, 1.02, z), (-1, 0, 0), .010, mat, both=True, function=fn)
        b.lamp("REAR REFLECTOR", "reflex.L", "reflector_red", (.012, .10, .05), (x, 1.00, .62), (-1, 0, 0), .004, both=True)
        b.lamp("REAR FOG LAMP", "rear_fog", "rear_fog", (.02, .10, .08), (x, -.62 if v.near else .62, .72), (-1, 0, 0))
        b.lamp("HIGH STOP LAMP", "stop_high", "stop", (.02, .40, .03), (x, 0, top - .10), (-1, 0, 0), .006)
        b.lamp("OUTLINE LAMP", "outline_rear.L", "outline_rear", (.02, .06, .03), (-d - .002, v.half - .24, v.edge + .04), (-1, 0, 0), .006, both=True)
        b.add(*number_plate(np.array([x, 0.0, .66]), np.array([-1.0, 0, 0])))
        if b.near:
            b.lamp("PLATE LAMP", "plate", "plate", (.014, .10, .006), (x - .03, 0, .74), (0, 0, -1), .002, "white_lamp")
        return b.done()
    return make


ASKS = ("length", "half", "skirt", "edge", "roof_z", "upper_z")
MODULES = (
    Front("plain_low", "Large screen", front(.95), asks=ASKS, not_for=("coach",), deep=.45),
    Front("plain_high", "High screen", front(1.30), asks=ASKS, fits=("coach", "regional", "old"), deep=.45),
    Rear("plain_window", "With a rear window", rear(1.60), asks=ASKS, deep=.40, gives=("rear_window",), weight=3),
    Rear("plain_closed", "Closed", rear(None), asks=ASKS, deep=.40),
)
