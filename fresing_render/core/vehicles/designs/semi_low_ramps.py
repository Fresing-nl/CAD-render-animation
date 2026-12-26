"""Low loader: a level deck at 0.86 m over small twin wheels, folding ramps at the rear (task 0836d1)."""
from __future__ import annotations

import numpy as np

from ..kit import SIDE, Door, plate, rbox
from ..parts import opened
from ..spec import Design
from ..trailer_bodies import lashing
from ..trailer_parts import SMALL, Semi, hitch, rest, size as _size

FIRST, FRONT, STEP, REAR, NECK, FLOOR, W = 7.55, 1.50, 2.70, 12.0, 1.33, .86, 2.55
AX = (7.55, 8.91, 10.27)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near", "body")
    down = sp["ramps"] == "down"
    t, b = NECK - .035, FLOOR - .045
    s.girder([(-FRONT + .05, t), (STEP, t)], [(-FRONT + .05, 1.165), (1.6, 1.165), (STEP, 1.05)], .55, .20)
    s.side_plate("NECK", "body", [(STEP - .9, t), (STEP, t), (STEP + .42, b), (STEP + 1.1, b), (STEP + 1.1, b - .30), (STEP - .02, b - .30), (STEP - .9, 1.17)], (.53, .57), bevel=.005)
    s.girder([(STEP + .4, b), (REAR - .35, b)], [(STEP + .4, b - .30), (AX[0] - .75, b - .30), (AX[0] - .45, b - .06), (REAR - .35, b - .06)], .55, .20)
    s.king_pin(1.15, -FRONT + .2, 1.05)
    s.bearers(-1.1, STEP - .1, t - .010, 2.40, .55, .09)
    s.bearers(STEP + .6, REAR - .5, b - .010, 2.40, .55, .09)
    # neck deck, sloping plate, main deck: planks with steel edges
    s.box("DECK", "alu", (-FRONT + .02, STEP), (-W / 2 + .05, W / 2 - .05), (NECK - .035, NECK), .003, 0)
    s.box("SIDE RAIL", "body", (-FRONT, STEP), (W / 2 - .06, W / 2), (NECK - .16, NECK + .008), .010, both=True)
    s.box("END RAIL", "body", (-FRONT, -FRONT + .06), (-W / 2 + .061, W / 2 - .061), (NECK - .16, NECK + .10), .010)
    s.side_plate("SLOPE", "body", [(STEP, NECK), (STEP + .55, FLOOR), (STEP + .55, FLOOR - .03), (STEP, NECK - .03)], (-W / 2 + .02, W / 2 - .02), both=False)
    s.side_plate("SLOPE SIDE", "body", [(STEP - .02, NECK + .008), (STEP + .04, NECK + .008), (STEP + .58, FLOOR + .008), (STEP + .58, FLOOR - .16), (STEP + .42, FLOOR - .16), (STEP - .02, NECK - .16)], (W / 2 - .06, W / 2), bevel=.004)
    n = 9 if s.near else 1
    for k in range(n):
        y0, y1 = -W / 2 + .06 + (W - .12) * k / n, -W / 2 + .06 + (W - .12) * (k + 1) / n
        s.box("DECK PLANK", "wood", (STEP + .55, REAR - .35), (y0 + .004, y1 - .004), (FLOOR - .045, FLOOR), .004, 0)
    for y in (.55, -.55):
        s.box("DECK STRIP", "steel", (STEP + .55, REAR - .35), (y - .03, y + .03), (FLOOR - .04, FLOOR + .005), .002, 0)
    s.box("SIDE RAIL", "body", (STEP + .55, REAR), (W / 2 - .06, W / 2), (FLOOR - .17, FLOOR + .008), .010, both=True)
    s.side_plate("REAR SLOPE", "body", [(REAR - .36, FLOOR), (REAR, FLOOR - .10), (REAR, FLOOR - .17), (REAR - .36, FLOOR - .17)], (-W / 2 + .06, W / 2 - .06), both=False)
    s.axles(AX, SMALL, "deep", hang=.76, beam_y=.55, steered=(2,))
    s.legs(2.30, 1.14, y=.82, up=sp["legs"] == "up")
    s.side_guard(STEP + 1.0, AX[0] - .55, "one", (.36, .66))
    s.tool_box(STEP + 1.3, STEP + 2.3, (.72, 1.19), (.34, .66), "body")
    lashing(s, -FRONT + .3, STEP, NECK, 1.272, .9)
    lashing(s, STEP + .7, REAR - .5, FLOOR, 1.272, .85)
    # the hydraulic unit and the spare wheels on the neck
    s.box("HYDRAULIC BOX", "body", (-FRONT + .30, -FRONT + .95), (-1.10, -.15), (NECK, NECK + .52), .03, 2)
    s.box("HYDRAULIC LID", "black", (-FRONT + .34, -FRONT + .91), (-1.06, -.19), (NECK + .515, NECK + .53), .006)
    # two ramps, each folded once
    ramps = []
    for sgn in (1, -1):
        y = sgn * .80
        for q in ((-.36, .36) if s.near else ()):
            ramps.append(rbox("RAMP SIDE", "body", (.10, .05, 2.62), (s.x(REAR + .06), y + q, FLOOR - .05 + 1.31), .008, 1, "ramps"))
        if not s.near:
            ramps.append(rbox("RAMP SIDE", "body", (.10, .76, 2.62), (s.x(REAR + .06), y, FLOOR - .05 + 1.31), .0, 0, "ramps"))
        for z in np.arange(.12, 2.56, .16) if s.near else ():
            ramps.append(rbox("RAMP RUNG", "body", (.045, .70, .035), (s.x(REAR + .085), y, FLOOR - .05 + z), .004, 0, "ramps"))
        ramps.append(rbox("RAMP PLATE", "wood", (.030, .68, 2.40), (s.x(REAR + .04), y, FLOOR + 1.30), .003, 0, "ramps"))
        ramps.append(plate("RAMP TOE", "body", [(s.x(REAR + .01), FLOOR + 2.55), (s.x(REAR + .11), FLOOR + 2.55), (s.x(REAR + .03), FLOOR + 2.80), (s.x(REAR + .01), FLOOR + 2.80)], SIDE, y - .38, y + .38, node="ramps"))
        s.tube("RAMP RAM", "chrome" if down else "steel", [(REAR - .30, y - sgn * .48, FLOOR - .16), (REAR + (.30 if down else .06), y - sgn * .48, FLOOR + (.02 if down else .55))], .032, 10)
        s.tube("RAMP HINGE", "steel", [(REAR + .04, y - .40, FLOOR - .06), (REAR + .04, y + .40, FLOOR - .06)], .035, 10)
    s.m.doors["ramps"] = Door((s.x(REAR + .04), 0.0, FLOOR - .06), "y", 106.3)
    for r in ramps:
        r.zone = 0
    s.add(opened(ramps, s.m.doors, {"ramps": 1.0}) if down else ramps)
    s.markers((-1.1, 1.6), NECK - .09, 1.281, (.10, .014, .034))
    for k, d in enumerate((4.4, 6.9, 9.6, 11.7)):
        s.lamp("SIDE MARKER", f"side_{k + 3}.L", "side_marker", (.10, .014, .034), (d, 1.281, FLOOR - .08), (0, 1, 0), .005, "reflex_amber", both=True)
    s.marker_boards(REAR - .05, 1.10, FLOOR + .22) if down else None
    s.front_lamps(-FRONT, NECK - .02, 1.10)
    s.head(-FRONT, NECK - .06)
    s.rear(REAR + .02, .56, "small", h=.15, arms=.55, arm_top=.72)
    far = [plate("w", "body", [(s.x(STEP - .6), 1.17), (s.x(STEP - .6), NECK), (s.x(STEP), NECK), (s.x(STEP + .55), FLOOR), (s.x(STEP + .55), FLOOR - .3)], SIDE, -W / 2, W / 2)]
    far += opened([rbox("w", "body", (.10, 2.36, 2.78), (s.x(REAR + .06), 0, FLOOR + 1.34), 0, 0, "ramps")], s.m.doors, {"ramps": 1.0 if down else 0})
    return s.done([(-FRONT, STEP, W / 2, NECK - .16, NECK), (STEP + .5, REAR, W / 2, FLOOR - .17, FLOOR), (STEP + .4, AX[0] - .7, .65, .52, FLOOR - .17), (REAR - .1, REAR + .02, 1.21, .49, .64)], far=far)


def size(sp):
    down = sp["ramps"] == "down"
    return _size(FIRST, FRONT + .01, REAR + (2.80 if down else .12), 2.55, FLOOR + (1.0 if down else 2.80), special=True)


DESIGN = Design("semi_low_ramps", "Low loader with ramps", "semi_low", size, make, weight=2, colour="RAL 1028", hitch=hitch(FIRST),
                about="A deck of 9.3 m at 0.86 m over the wheels, two ramps: machines on tracks and wheels drive on by themselves.")
