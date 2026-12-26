"""Heavy modules: a goose neck and eight axle lines under one level deck, 3.00 m wide, every wheel steers (task 0836d1)."""
from __future__ import annotations

import numpy as np

from ..kit import SIDE, plate
from ..spec import Design
from ..trailer_parts import HEAVY, Semi, hitch, size as _size

W, DECK, FRONT, PITCH, LINES = 3.0, 1.175, 1.10, 1.50, 8
BED0 = 3.35                                                                                      # where the modules begin
AX = tuple(BED0 + .75 + k * PITCH for k in range(LINES))
FIRST, REAR = AX[0], AX[-1] + .75


def module(s, d0, d1, places, coupling=True):
    """One module: a spine, cross beams, the steel deck, its lines of swinging axles."""
    n = 3 if s.near else 0
    s.box("SPINE", "body", (d0, d1), (-.42, .42), (.62, DECK - .02), .012)
    s.box("DECK", "body", (d0 + .01, d1 - .01), (-W / 2 + .069, W / 2 - .069), (DECK - .030, DECK), .004)
    s.box("DECK EDGE", "body", (d0 + .01, d1 - .01), (W / 2 - .07, W / 2), (DECK - .19, DECK), .008, both=True)
    for y in (.75, 1.05, 1.32)[:n]:
        s.box("DECK SLOT", "dark", (d0 + .15, d1 - .15), (y - .020, y + .020), (DECK, DECK + .0015), 0, 0, both=True)
    for d in np.arange(d0 + .0, d1 + .01, PITCH):
        q = min(max(d, d0 + .08), d1 - .08)
        s.side_plate("CROSS BEAM", "body", [(q - .07, DECK - .03), (q + .07, DECK - .03), (q + .05, DECK - .30), (q - .05, DECK - .30)], (.42, W / 2 - .05))
        if s.near:
            s.box("LASHING PLATE", "galv", (q - .06, q + .06), (W / 2 - .002, W / 2 + .012), (DECK - .15, DECK - .05), .004, both=True)
    if coupling:
        for y in (.30, -.30):
            for z in (.74, DECK - .12):
                s.box("COUPLING EYE", "steel", (d1 - .03, d1 + .07), (y - .05, y + .05), (z - .07, z + .07), .012)
    for d in places:                                                                              # a turntable, a bent arm and its ram a side
        s.tube("SWIVEL", "body", [(d, .98, DECK - .05), (d, .98, DECK - .24)], .20, 20, both=True)
        s.side_plate("SWING ARM", "body", [(d - .16, DECK - .22), (d + .16, DECK - .22), (d + .34, .70), (d + .10, .38), (d - .03, .30), (d - .08, .40), (d + .10, .72)], (.915, 1.045), bevel=.006)
        if s.near:
            s.tube("SWING RAM", "chrome", [(d - .10, .98, DECK - .26), (d + .04, .98, .52)], .042, 10, both=True)
            s.tube("STEER ROD", "steel", [(d - .02, .42, DECK - .29), (d - .02, .84, DECK - .25)], .022, 6, both=True)


def neck(s, d1=BED0):
    out = [(-FRONT, 1.18), (1.75, 1.18), (2.35, .82), (2.55, .60), (d1, .60), (d1, DECK), (2.95, 1.62), (2.55, 1.78), (.2, 1.78), (-FRONT, 1.50)]
    for y in (.56, -.56):
        s.side_plate("NECK ARM", "body", out, (y - .16, y + .16), both=False, bevel=.014)
    for d, z0, z1 in ((-.92, 1.18, 1.46), (.9, 1.45, 1.74), (2.2, 1.35, 1.72), (d1 - .12, .62, 1.12)):
        s.box("NECK BEAM", "body", (d - .12, d + .12), (-.5, .5), (z0, z1), .015)
    for y in (.22, -.22):
        s.tube("NECK RAM", "black", [(1.05, y, 1.60), (2.0, y, 1.36)], .10, 16)
        s.tube("NECK RAM", "chrome", [(2.0, y, 1.36), (2.95, y, 1.10)], .07, 16)
    s.king_pin(1.15, -FRONT + .05, .95)
    s.box("POWER PACK", "black", (-.55, .55), (-.40, .40), (1.50, 2.12), .04, 2)
    s.box("POWER PACK GRILLE", "dark", (-.40, .40), (.395, .407), (1.62, 2.0), .004, both=True)
    s.box("LAMP BAR", "body", (-FRONT - .02, -FRONT + .05), (-1.20, 1.20), (1.22, 1.32), .008)
    s.front_lamps(-FRONT - .02, 1.27, 1.13)
    s.head(-FRONT - .02, 1.27)
    return plate("w", "body", [(s.x(d), z) for d, z in out], SIDE, -.72, .72)


def make(sp, level="near", split=False):
    s = Semi(FIRST, level == "near", "body")
    far = neck(s)
    half = LINES // 2 * PITCH
    module(s, BED0, BED0 + half, AX[:LINES // 2])
    module(s, BED0 + half + .0, REAR, AX[LINES // 2:], False)
    s.box("MODULE GAP", "dark", (BED0 + half - .010, BED0 + half + .010), (-W / 2 - .001, W / 2 + .001), (DECK - .2, DECK + .001), 0, 0)
    s.axles(AX, HEAVY, "deep", hang=.75, steered=tuple(range(LINES)), gear=False)
    if sp["legs"] == "down":
        prop(s, BED0 - .35)
    s.markers(tuple(np.linspace(BED0 + .3, REAR - .3, 6)), DECK - .10, W / 2 + .006, (.10, .014, .034))
    s.marker_boards(2.75, W / 2 - .16, 1.00)
    s.marker_boards(REAR + .014, 1.34, DECK + .17)
    s.rear(REAR + .06, .70, "small", w=2.90, h=.15, arms=.36, arm_top=1.0)
    return s.done([(BED0, REAR, W / 2, DECK - .19, DECK), (BED0, REAR, .42, .62, DECK - .19), (-.55, .55, .40, 1.78, 2.12), (REAR - .1, REAR + .06, 1.45, .62, .78)], far=[far])


def prop(s, d):
    """Two props under the neck while it stands alone."""
    s.box("LEG INNER", "steel", (d - .05, d + .05), (.30, .40), (.02, .66), .008, both=True, node="legs")
    s.box("LEG FOOT", "chassis", (d - .17, d + .17), (.18, .52), (0, .02), .004, both=True, node="legs")


def size(sp):
    return _size(FIRST, FRONT + .05, REAR + .07, W, 2.13, special=True)


DESIGN = Design("semi_heavy_flat", "Heavy modules, eight axle lines", "semi_heavy", size, make, weight=2, colour="RAL 1003", hitch=hitch(FIRST),
                about="A level steel deck of 12 x 3 m at 1.18 m on eight steered lines: transformers, vessels, whole machines.")
