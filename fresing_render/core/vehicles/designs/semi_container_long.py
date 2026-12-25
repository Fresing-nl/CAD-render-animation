"""Container chassis with a gooseneck, for 20, 40 and 45 ft (task 0836d1)."""
from __future__ import annotations

from ..spec import Design
from ..trailer_bodies import container, twist_locks
from ..trailer_parts import Tyre, Semi, hitch, rest, size as _size

FIRST, REAR, PIN, BED = 7.05, 12.0, 1.08, 1.09
AX, LOW = (7.05, 8.36, 9.67), Tyre(.4980, .385, .2858, 1.03)          # 385/55 R 22.5
# load: (its front behind the king pin, length, height)
LOADS = {"c40": (-.43, 12.192, 2.591), "c45": (-1.716, 13.716, 2.896), "c20": (5.70, 6.058, 2.591)}


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    s = Semi(FIRST, level == "near", "body")
    # the neck lies in the tunnel of the container's floor, the frame behind it 0.12 m lower
    top = [(-1.62, 1.215), (2.55, 1.215), (2.75, BED - .02), (REAR - .05, BED - .02)]
    s.girder(top, [(-1.62, PIN + .014), (2.0, PIN + .014), (2.9, .72), (AX[0] - .9, .66), (REAR - 1.5, .72), (REAR - .05, .86)], .45, .15)
    s.king_pin(PIN, -1.55, 1.1)
    for d in (-1.55, -.3, 1.0, 2.2, 3.6, 5.0, 6.35, 9.0, 10.4, 11.4):
        z = 1.20 if d < 2.6 else BED - .04
        s.box("CROSS MEMBER BEAM", "body", (d - .05, d + .05), (-.45, .45), (max(z - .16, PIN + .02) if d < 2.6 else z - .22, z), .008)
    s.box("BOLSTER", "body", (-1.70, -1.54), (-1.21, 1.21), (BED - .02, BED + .145), .012)                # the front cross beam
    for d in (5.79, 8.35, REAR - .10):
        s.box("BOLSTER", "body", (d - .09, d + .09), (-1.22, 1.22), (BED - .20, BED - .012), .012)
        if d < 6:
            for y in (1, -1):
                s.side_plate("BOLSTER ARM", "body", [(d - .06, BED - .19), (d + .06, BED - .19), (d + .03, .74), (d - .03, .74)], (y * .45, y * .47), both=False)
    twist_locks(s, (5.79, 11.68), BED, 1.13)
    twist_locks(s, (-1.63,), BED, 1.13)
    s.axles(AX, LOW, "steel", hang=.86)
    s.guards(AX, LOW, "each", top=1.07, gap=.055)
    s.legs(2.95, 1.02, y=.70, up=sp["legs"] == "up")
    s.side_guard(3.5, AX[0] - .70)
    for d in (3.7, 4.9, 6.1):
        s.box("GUARD ARM", "body", (d - .03, d + .03), (.45, 1.17), (.90, .95), .006, both=True)
    s.tanks(4.4)
    s.tool_box(10.55, 11.35, (.70, 1.19), (.50, .86))
    s.markers((3.7, 6.2, 8.9, 11.4), .90, 1.225, (.10, .014, .034))
    for d in (8.9, 11.4):
        s.box("MARKER ARM", "body", (d - .03, d + .03), (.45, 1.215), (.88, .92), .005, both=True)
    s.front_lamps(-1.70, 1.17, 1.10)
    s.head(-1.70, 1.175)
    s.rear(REAR, .60, "strip", arms=.45, arm_top=.90)
    s.box("RUBBER BUFFER", "rubber", (REAR - .01, REAR + .06), (1.02, 1.20), (BED - .19, BED - .03), .015, both=True)
    boxes = [(-1.70, 2.6, .52, PIN, 1.21), (2.6, REAR, .52, .70, BED), (REAR - .1, REAR, 1.21, .53, .67)]
    if sp["load"] in LOADS:
        d, n, h = LOADS[sp["load"]]
        container(s, d, n, BED, h)
        boxes.append((d, d + n, 1.219, BED, BED + h))
    return s.done(boxes)


def size(sp):
    d, n, h = LOADS.get(sp["load"], (0, 0, .14))
    return _size(FIRST, max(1.72, -d), REAR, 2.55, BED + h)


DESIGN = Design("semi_container_long", "Container chassis, 20 to 45 ft", "semi_container", size, make, weight=3, colour="RAL 5010", hitch=hitch(FIRST, PIN),
                only={"load": ("c40", "none", "c20", "c45")}, about="A gooseneck chassis with low tyres: one 20, 40 or 45 ft container, also a high one within 4.00 m.")
