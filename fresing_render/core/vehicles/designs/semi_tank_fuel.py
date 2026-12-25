"""Tank for fuel: a low suitcase-shaped aluminium tank with a rail and walkway on top, valves at the side (task 0836d1)."""
from __future__ import annotations

import numpy as np

from ..spec import Design
from ..trailer_bodies import ladder, loft, manhole, orange_plate, ring_on, suitcase, tank
from ..trailer_parts import SINGLE, Semi, hitch, rest, size as _size

FIRST, FRONT, REAR, Z0, Z1, W = 6.10, 1.25, 10.0, 1.22, 3.24, 2.50
AX = (6.10, 7.41, 8.72)


def outline(k=1.0, low=0.0, n=44):
    return suitcase(W * k, Z0 + low, Z1 - .20 * (1 - k) * 5, n)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near")
    n = 44 if s.near else 16
    a, b = -FRONT + .16, REAR - .30
    s.girder([(-FRONT + .02, 1.30), (1.9, 1.30)], [(-FRONT + .02, 1.165), (1.9, 1.165)], .50, .15)
    s.girder([(1.9, 1.24), (REAR - .25, 1.24)], [(1.9, 1.0), (2.6, .92), (REAR - 1.0, .92), (REAR - .25, 1.02)], .50, .15)
    s.king_pin(1.15, -FRONT + .3, .95)
    s.zone = 1
    st = [(a, outline(.985, .0, n)), (a + .05, outline(1, .0, n)), (1.75, outline(1, .0, n)), (1.95, outline(1, -.07, n)), (b - .05, outline(1, -.07, n)), (b, outline(.985, -.07, n))]
    tank(s, st, .16)
    if s.near:
        for d in (a + .06, 1.85, 3.85, 5.85, 7.85, b - .06):
            ring_on(s, d, outline(1, 0 if d < 1.8 else -.07, 60), .010, .07, "body")
    s.zone = 0
    # the top: two coamings with the walkway between them, five lids, a rail that folds down
    for y in (.42, -.42):
        s.box("COAMING", "alu", (a + .25, b - .25), (y - .012, y + .012), (Z1 - .06, Z1 + .17), .004)
    s.box("COAMING", "alu", (a + .24, a + .27), (-.42, .42), (Z1 - .06, Z1 + .17), .004)
    s.box("COAMING", "alu", (b - .27, b - .24), (-.42, .42), (Z1 - .06, Z1 + .17), .004)
    s.box("WALKWAY", "alu", (a + .3, b - .25), (-.98, -.46), (Z1 + .02, Z1 + .045), .004)
    for d in np.linspace(a + 1.0, b - 1.0, 5):
        manhole(s, d, Z1 + .0)
    for d in np.linspace(a + .4, b - .35, 7):
        s.tube("TOP RAIL POST", "alu", [(d, -1.02, Z1 - .02), (d + .30, -1.03, Z1 + .16)], .016, 6)
    s.tube("TOP RAIL", "alu", [(a + .5, -1.03, Z1 + .16), (b, -1.03, Z1 + .16)], .019, 8)
    ladder(s, REAR - .08, .55, .80, Z1 + .10, lean=.0)
    for y in (.37, .73):
        s.tube("LADDER", "alu", [(REAR - .08, y, Z1 + .10), (b - .20, y, Z1 + .17)], .017, 6)
    # the side: valves in their cabinet, a long tube for hoses, smooth panels under the tank
    s.axles(AX, SINGLE, "alu", hang=.95)
    s.guards(AX, SINGLE, "wide", top=1.14, gap=.07)
    s.legs(2.05, 1.12, y=.74, up=sp["legs"] == "up")
    s.box("VALVE CABINET", "stainless", (2.95, 5.05), (.62, 1.20), (.50, 1.10), .02, 2, both=True)
    s.box("VALVE CABINET BACK", "dark", (3.02, 4.98), (1.195, 1.203), (.56, 1.05), .002)
    for k in range(5):
        d = 3.24 + k * .38
        s.add(revolve_y("VALVE", "alu", [(0, .07), (.055, .07), (.062, .055), (.062, .02), (.075, .015), (.075, 0)], 16, (s.x(d), 1.20, .78)))
        s.box("VALVE LEVER", ("lens_red", "yellow_hose", "mark_green", "lens_red", "black")[k], (d - .012, d + .012), (1.205, 1.235), (.90, 1.0), .004)
    s.box("CABINET LID", "stainless", (2.95, 5.05), (1.20, 1.225), (1.07, 1.10), .004)
    s.tube("HOSE TUBE", "alu", [(5.25 - .1, -1.08, .58), (2.65, -1.08, .58)], .085, 14)
    s.tube("HOSE TUBE", "alu", [(5.25 - .1, -1.08, .78), (2.65, -1.08, .78)], .085, 14)
    s.side_plate("SKIRT", "body", [(1.55, 1.20), (AX[0] - .72, 1.20), (AX[0] - .72, 1.10), (2.85, 1.10), (1.75, 1.13)], (1.205, 1.222))
    s.tool_box(9.55, 9.55 + .32, (.72, 1.18), (.62, 1.0))
    orange_plate(s, -FRONT - .05, -.62, 1.58, 1)
    orange_plate(s, REAR - .06, -.62, 1.36, -1)
    s.box("PLATE HOLDER", "chassis", (REAR - .16, REAR - .06), (-.66, -.58), (1.0, 1.36), .004)
    s.box("PLATE HOLDER", "chassis", (-FRONT - .045, -FRONT - .015), (-.66, -.58), (1.34, 1.70), .004)
    s.markers((2.2, 4.6, (7.41, 1.115), (9.71, .94)), 1.17, 1.238, (.10, .014, .034))
    s.tape(a + .3, b - .3, 1.95, 1.2535, (REAR - .055, .56, 1.12))
    s.box("REAR PANEL", "body", (REAR - .10, REAR - .06), (-1.16, 1.16), (1.02, 1.20), .010)
    s.front_lamps(-FRONT - .04, 1.31, 1.0)
    s.box("LAMP BAR", "chassis", (-FRONT - .04, -FRONT + .03), (-1.08, 1.08), (1.27, 1.35), .008)
    s.head(-FRONT - .035, 1.31)
    s.rear(REAR, .60, "strip", arms=.50, arm_top=1.05)
    far = [loft("w", "body", [np.column_stack([np.full(12, s.x(d)), suitcase(W * k, Z0 - .03, Z1, 12)]) for d, k in ((a - .12, .9), (a + .05, 1), (b - .05, 1), (b + .12, .9))])]
    return s.done([(-FRONT + .2, REAR - .25, .52, .95, Z0), (2.95, 5.05, 1.2, .5, 1.1), (REAR - .1, REAR, 1.21, .53, .67)], far=far)


def revolve_y(name, mat, prof, n, at):
    from ..trailer_parts import revolve
    return revolve(name, mat, prof, n, "y").moved(t=at)


def size(sp):
    return _size(FIRST, FRONT + .06, REAR, 2.53, Z1 + .19)


DESIGN = Design("semi_tank_fuel", "Tank for fuel", "semi_tank", size, make, weight=2, colour="RAL 9016", hitch=hitch(FIRST),
                about="Low, with a flat-sided section, five lids and a walkway on top, valves and hose tubes at the sides.")
