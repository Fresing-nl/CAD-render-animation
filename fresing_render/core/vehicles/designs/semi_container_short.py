"""Straight, short container chassis for one 20 ft box, twin wheels: harbour work and heavy boxes (task 0836d1)."""
from __future__ import annotations

from ..spec import Design
from ..trailer_bodies import container, twist_locks
from ..trailer_parts import TWIN, Semi, hitch, rest, size as _size

FIRST, REAR, BED = 3.95, 6.75, 1.35
AX = (3.95, 5.31)
D0 = .60


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near", "body")
    s.girder([(-.85, BED - .03), (REAR - .04, BED - .03)], [(-.85, 1.165), (1.1, 1.165), (1.75, .92), (REAR - .9, .92), (REAR - .04, 1.05)], .45, .16)
    s.king_pin(1.15, -.80, .9)
    for d in (-.80, .10, .70, 1.8, 2.8, 3.3, 4.65, 5.9, 6.58):
        wide = d in (.70, 6.58)
        s.box("BOLSTER" if wide else "CROSS MEMBER BEAM", "body", (d - (.09 if wide else .05), d + (.09 if wide else .05)), (-1.215 if wide else -.45, 1.215 if wide else .45), (BED - .18, BED - .012), .010)
    for d in (.70, 6.58):
        for y in (1, -1):
            s.side_plate("BOLSTER ARM", "body", [(d - .08, BED - .17), (d + .08, BED - .17), (d + .05, BED - .36), (d - .05, BED - .36)], (y * .46, y * .62), both=False)
    twist_locks(s, (D0 + .09, D0 + 6.058 - .09), BED, 1.13)
    s.axles(AX, TWIN, "deep", hang=1.0)
    s.guards(AX, TWIN, "wide", top=1.115, gap=.075)
    s.legs(1.75, 1.18, y=.78, up=sp["legs"] == "up", style="wheel")
    s.side_guard(2.25, AX[0] - .70, "three", (.44, 1.0))
    for d in (2.45, 3.05):
        s.box("GUARD ARM", "body", (d - .03, d + .03), (.45, 1.17), (1.05, 1.10), .006, both=True)
    s.tanks(2.7, n=1)
    s.markers((.72, 2.75, (4.63, 1.10), 6.6), BED - .10, 1.222, (.09, .014, .05))
    s.box("MARKER ARM", "body", (2.72, 2.78), (.45, 1.215), (BED - .12, BED - .08), .005, both=True)
    s.front_lamps(.60, BED - .10, 1.10)
    s.head(-.86, 1.27)
    s.rear(REAR, .64, "old", w=2.40, h=.12, arms=.45, arm_top=1.06)
    s.rubber_arms(REAR - .05, 1.10)
    boxes = [(-.86, REAR, .53, .93, BED), (D0, D0 + .2, 1.21, BED - .18, BED), (REAR - .26, REAR, 1.21, BED - .18, BED), (REAR - .1, REAR, 1.20, .57, .70)]
    if sp["load"] == "c20":
        container(s, D0, 6.058, BED, 2.591)
        boxes.append((D0, D0 + 6.058, 1.219, BED, BED + 2.591))
    return s.done(boxes)


def size(sp):
    return _size(FIRST, .88, REAR + .02, 2.50, BED + (2.591 if sp["load"] == "c20" else .04))


DESIGN = Design("semi_container_short", "Container chassis, 20 ft", "semi_container", size, make, weight=1, colour="RAL 2002", hitch=hitch(FIRST),
                only={"load": ("c20", "none")}, about="Short, straight and high, two axles with twin wheels: one heavy 20 ft box.")
