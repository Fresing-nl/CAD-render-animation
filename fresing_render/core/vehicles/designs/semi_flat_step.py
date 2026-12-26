"""Flat bed with a step: a lower deck behind the neck, on small wheels, for tall machines (task 0836d1)."""
from __future__ import annotations

import numpy as np

from ..kit import SIDE, plate
from ..spec import Design
from ..trailer_bodies import headboard, lashing
from ..trailer_parts import SMALL, Semi, hitch, rest, size as _size

FIRST, FRONT, STEP, REAR, NECK, FLOOR = 7.90, 1.50, 2.62, 11.97, 1.36, .92
AX = (7.90, 9.21, 10.52)


def deck(s, d0, d1, z, mat="body", floor="wood", h=.16):
    s.box("FLOOR", floor, (d0 + .02, d1 - .02), (-1.22, 1.22), (z - .035, z), .002, 0)
    s.box("SIDE RAIL", mat, (d0, d1), (1.20, 1.275), (z + .010 - h, z + .010), .010, both=True)
    s.box("END RAIL", mat, (d0, d0 + .05), (-1.199, 1.199), (z + .008 - h, z + .008), .008)
    s.box("END RAIL", mat, (d1 - .05, d1), (-1.199, 1.199), (z + .008 - h, z + .008), .008)
    if s.near:
        for y in np.linspace(-1.2, 1.2, 11)[1:-1]:
            s.box("FLOOR JOINT", "dark", (d0 + .06, d1 - .06), (y - .003, y + .003), (z, z + .0012), 0, 0)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near", "body")
    t, b = NECK - .04, FLOOR - .04
    s.girder([(-FRONT + .03, t), (STEP + .02, t)], [(-FRONT + .03, 1.165), (1.75, 1.165), (STEP + .02, 1.0)], .55)
    s.side_plate("NECK", "body", [(STEP - .75, t), (STEP + .02, t), (STEP + .12, b), (STEP + .7, b), (STEP + .7, b - .26), (STEP - .10, b - .26), (STEP - .75, 1.17)], (.535, .565), bevel=.004)
    s.girder([(STEP + .05, b), (REAR - .04, b)], [(STEP + .05, b - .26), (AX[0] - .8, b - .26), (AX[0] - .5, b - .11), (REAR - .04, b - .11)], .55)
    s.bearers(-1.0, STEP - .2, t - .012, 2.40, .6, .08)
    s.bearers(STEP + .3, REAR - .2, b - .010, 2.40, .6, .08)
    deck(s, -FRONT, STEP, NECK)
    deck(s, STEP, REAR, FLOOR)
    s.box("STEP WALL", "body", (STEP - .01, STEP + .012), (-1.24, 1.24), (FLOOR, NECK - .14), .003)
    s.king_pin(1.15, -FRONT + .2, 1.0)
    s.axles(AX, SMALL, "deep", hang=.80, beam_y=.58)
    s.guards(AX, SMALL, "none")
    s.legs(2.20, 1.12, y=.80, up=sp["legs"] == "up")
    s.side_guard(3.10, AX[0] - .55, "one", (.40, .70))
    s.tool_box(3.35, 4.25, (.70, 1.19), (.36, .72))
    headboard(s, FRONT, NECK, .62, planks=3, post="body")
    lashing(s, -FRONT + .2, STEP, NECK, 1.272, .9)
    lashing(s, STEP, REAR, FLOOR, 1.272, .9)
    for d in (3.0, 5.8, 8.6, 11.6):
        s.box("STAKE POCKET", "body", (d - .07, d + .07), (1.215, 1.279), (FLOOR - .17, FLOOR + .006), .006, both=True)
    s.markers((-1.1, 1.5), NECK - .09, 1.281, (.10, .014, .034))
    for k, d in enumerate((4.2, 6.8, 9.4, 11.8)):
        s.lamp("SIDE MARKER", f"side_{k + 3}.L", "side_marker", (.10, .014, .034), (d, 1.281, FLOOR - .08), (0, 1, 0), .005, "reflex_amber", both=True)
    s.front_lamps(-FRONT - .035, NECK + .04, 1.12)
    s.head(-FRONT - .03, NECK + .22)
    s.rear(REAR + .02, .60, "small", h=.15, arms=.55, arm_top=.80)
    s.rubber_arms(REAR - .05, .80)
    s.m.far = [plate("w", "body", [(s.x(STEP - .6), 1.17), (s.x(STEP - .6), NECK - .1), (s.x(STEP + .1), FLOOR), (s.x(STEP + .1), FLOOR - .3)], SIDE, -.6, .6)]
    return s.done([(-FRONT, STEP, 1.275, NECK - .16, NECK), (STEP, REAR, 1.275, FLOOR - .16, FLOOR), (STEP, AX[0] - .7, .60, .62, FLOOR - .16), (-FRONT - .03, -FRONT + .04, 1.24, NECK, NECK + .62), (REAR - .08, REAR + .02, 1.21, .53, .67)], far=s.m.far)


def size(sp):
    return _size(FIRST, FRONT + .04, REAR + .03, 2.55, NECK + .64)


DESIGN = Design("semi_flat_step", "Flat bed with a low deck", "semi_flat", size, make, weight=1, colour="RAL 1007", hitch=hitch(FIRST),
                about="Behind a step the deck lies at 0.92 m, on small twin wheels: 9.35 m for tall machines.")
