"""Heavy modules with a deep bed between them: two lines in front, five behind, the load hangs low (task 0836d1)."""
from __future__ import annotations

import numpy as np

from ..kit import SIDE, plate
from ..spec import Design
from ..trailer_bodies import lashing
from ..trailer_parts import HEAVY, Semi, hitch, size as _size
from .semi_heavy_flat import BED0, DECK, FRONT, PITCH, W, module, neck, prop

A = tuple(BED0 + .75 + k * PITCH for k in range(2))
E0, E1, FLOOR = BED0 + 3.0, BED0 + 3.0 + 9.6, .52                                        # the bed with its two swan necks
B = tuple(E1 + .75 + k * PITCH for k in range(5))
FIRST, REAR = A[0], B[-1] + .75


def make(sp, level="near", split=False):
    s = Semi(FIRST, level == "near", "body")
    far = [neck(s)]
    module(s, BED0, E0, A)
    module(s, E1, REAR, B, False)
    # the deep bed: deep side beams that swing down behind the first module and up again before the second
    side = [(E0 + .06, DECK + .02), (E0 + .55, DECK + .02), (E0 + 1.25, .74), (E1 - 1.25, .74), (E1 - .55, DECK + .02), (E1 - .06, DECK + .02), (E1 - .06, .62), (E1 - .42, .60), (E1 - 1.05, .20), (E0 + 1.05, .20), (E0 + .42, .60), (E0 + .06, .62)]
    for y in (1.36, -1.36):
        s.side_plate("BRIDGE BEAM", "body", side, (y - .14, y + .14), both=False, bevel=.014)
    s.box("BRIDGE HEAD", "body", (E0 + .06, E0 + .40), (-1.30, 1.30), (.64, DECK), .015)
    s.box("BRIDGE HEAD", "body", (E1 - .40, E1 - .06), (-1.30, 1.30), (.64, DECK), .015)
    for d in np.linspace(E0 + 1.35, E1 - 1.35, 8 if s.near else 4):
        s.box("BRIDGE BEARER", "body", (d - .09, d + .09), (-1.24, 1.24), (.24, .50), .008)
    s.box("BRIDGE FLOOR", "wood", (E0 + 1.3, E1 - 1.3), (-1.21, 1.21), (FLOOR - .05, FLOOR), .003, 0)
    if s.near:
        for y in np.linspace(-1.2, 1.2, 10)[1:-1]:
            s.box("FLOOR JOINT", "dark", (E0 + 1.31, E1 - 1.31), (y - .004, y + .004), (FLOOR, FLOOR + .0012), 0, 0)
    lashing(s, E0 + 1.2, E1 - 1.0, .74, 1.50, 1.0)
    s.axles(A + B, HEAVY, "deep", hang=.75, steered=tuple(range(7)), gear=False)
    if sp["legs"] == "down":
        prop(s, BED0 - .35)
    k = 1
    for d, z in [(BED0 + .3, DECK - .10), (BED0 + 2.7, DECK - .10), (E0 + 1.9, .47), (E0 + 4.4, .47), (E0 + 6.9, .47), (E1 + .3, DECK - .10), (E1 + 2.6, DECK - .10), (E1 + 4.8, DECK - .10), (REAR - .5, DECK - .10)]:
        s.lamp("SIDE MARKER", f"side_{k}.L", "side_marker", (.10, .014, .034), (d, W / 2 + .006, z), (0, 1, 0), .005, "reflex_amber", both=True)
        k += 1
    s.marker_boards(2.75, W / 2 - .16, 1.00)
    s.marker_boards(REAR + .014, 1.34, DECK + .17)
    s.rear(REAR + .06, .70, "small", w=2.90, h=.15, arms=.36, arm_top=1.0)
    far.append(plate("w", "body", [(s.x(d), z) for d, z in side], SIDE, -1.5, 1.5))
    return s.done([(BED0, E0, W / 2, DECK - .19, DECK), (E1, REAR, W / 2, DECK - .19, DECK), (-.55, .55, .40, 1.78, 2.12), (REAR - .1, REAR + .06, 1.45, .62, .78)], far=far)


def size(sp):
    return _size(FIRST, FRONT + .05, REAR + .07, W, 2.13, special=True)


DESIGN = Design("semi_heavy_bridge", "Heavy modules with a deep bed", "semi_heavy", size, make, weight=1, colour="RAL 5012", hitch=hitch(FIRST),
                about="Two lines in front, five behind, a bed of 7 m at 0.52 m between them: the tallest and heaviest single pieces.")
