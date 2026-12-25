"""Deep loader: a bed 0.38 m above the road between a goose neck and a bogie, 2.74 m wide, for the tallest machines (task 0836d1)."""
from __future__ import annotations

from ..kit import SIDE, plate
from ..spec import Design
from ..trailer_bodies import lashing
from ..trailer_parts import SMALL, Semi, hitch, rest, size as _size

FIRST, FRONT, BED0, BED1, REAR, FLOOR, BOGIE, W = 11.05, 1.15, 2.60, 10.15, 14.35, .375, 1.0, 2.74
AX = (11.05, 12.41, 13.77)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    from dataclasses import replace
    s = Semi(FIRST, level == "near", "body")
    ty = replace(SMALL, y=1.20, twin=.93)
    # the goose neck: two deep arms that lie over the truck and come down in front of the bed
    neck = [(-FRONT, 1.175), (1.55, 1.175), (2.02, .62), (2.02, .13), (BED0, .13), (BED0, .62), (BED0 - .08, 1.28), (2.05, 1.62), (.3, 1.62), (-FRONT + .1, 1.42)]
    for y in (.62, -.62):
        s.side_plate("NECK ARM", "body", neck, (y - .15, y + .15), both=False, bevel=.012)
    for d, z0, z1 in ((-.95, 1.18, 1.36), (.7, 1.30, 1.58), (2.30, .20, 1.15)):
        s.box("NECK BEAM", "body", (d - .16, d + .16), (-.62, .62), (z0, z1), .015)
    s.tube("NECK RAM", "chrome", [(.3, .0, 1.46), (1.75, .0, 1.08)], .075, 16)
    s.tube("NECK RAM", "black", [(-.5, .0, 1.67), (.55, .0, 1.40)], .105, 16)
    s.king_pin(1.15, -FRONT + .05, .95)
    s.box("NECK DECK", "alu", (-FRONT + .15, 1.9), (-.46, .46), (1.62, 1.64), .002, 0)
    s.box("HYDRAULIC BOX", "black", (.35, 1.45), (-1.18, -.80), (1.22, 1.70), .03, 2)
    s.box("TOOL BOX", "black", (.35, 1.45), (.80, 1.18), (1.22, 1.62), .03, 2)
    s.box("NECK STEP", "body", (2.02, BED0), (.77, 1.25), (.40, .50), .008, both=True)
    # the bed: two outer beams and two inner ones, planks between, the sides stand out as brackets
    s.box("BED BEAM", "body", (BED0 - .05, BED1), (.30, .62), (.125, FLOOR - .01), .012, both=True)
    s.box("BED EDGE", "body", (BED0, BED1), (W / 2 - .13, W / 2), (.15, FLOOR + .012), .012, both=True)
    s.box("BED FLOOR", "wood", (BED0 + .15, BED1 - .15), (.64, W / 2 - .14), (FLOOR - .05, FLOOR), .003, 0, both=True)
    s.box("BED FLOOR", "steel", (BED0 + .1, BED1 - .1), (.30, .63), (FLOOR - .02, FLOOR + .003), .002, 0, both=True)
    s.box("BED FLOOR", "wood", (BED0 + .15, BED1 - .15), (-.29, .29), (FLOOR - .05, FLOOR - .01), .003, 0)
    if s.near:
        for y in (.80, .97, 1.12):
            s.box("FLOOR JOINT", "dark", (BED0 + .15, BED1 - .15), (y - .004, y + .004), (FLOOR, FLOOR + .0012), 0, 0, both=True)
    for k in range(9 if s.near else 0):
        d = BED0 + .5 + k * .82
        s.box("BED BEARER", "body", (d - .04, d + .04), (.6, W / 2 - .02), (.16, FLOOR - .05), .004, both=True)
    s.box("BED END", "body", (BED0 - .02, BED0 + .14), (-W / 2 + .131, W / 2 - .131), (.13, FLOOR + .06), .012)
    s.box("BED END", "body", (BED1 - .14, BED1 + .03), (-W / 2 + .131, W / 2 - .131), (.13, FLOOR + .06), .012)
    lashing(s, BED0, BED1, FLOOR + .01, W / 2, .82)
    # the bogie: a slope up from the bed, a deck with a trough for the digger's arm, wheels under covers
    b0 = BED1 + .03
    s.side_plate("BOGIE BEAM", "body", [(b0, .13), (b0 + .30, .13), (b0 + .55, .62), (REAR - .30, .66), (REAR - .05, .78), (REAR - .05, BOGIE - .02), (b0 + .52, BOGIE - .02), (b0, FLOOR + .05)], (.42, .60), bevel=.008)
    s.side_plate("BOGIE SLOPE", "body", [(b0, FLOOR + .05), (b0 + .50, BOGIE), (b0 + .50, BOGIE - .04), (b0, FLOOR - .02)], (.42, W / 2 - .04))
    s.box("BOGIE DECK", "body", (b0 + .50, REAR), (.40, W / 2 - .04), (BOGIE - .03, BOGIE), .004, both=True)
    s.box("BOGIE GRIP", "alu", (b0 + .60, REAR - .1), (.62, W / 2 - .12), (BOGIE, BOGIE + .004), .001, 0, both=True)
    s.box("BOGIE SIDE", "body", (b0 + .50, REAR), (W / 2 - .06, W / 2), (BOGIE - .13, BOGIE + .004), .010, both=True)
    s.box("BOGIE FLOOR", "chassis", (b0 + .50, REAR - .2), (-.42, .42), (.70, .73), .003)
    s.box("BOGIE REAR", "body", (REAR - .06, REAR - .001), (-W / 2 + .061, W / 2 - .061), (.80, BOGIE + .004), .010)
    s.axles(AX, ty, "deep", hang=.80, beam_y=.51, steered=(1, 2))
    for d in ((AX[0] + AX[1]) / 2, (AX[1] + AX[2]) / 2):
        s.side_plate("WHEEL COVER", "black", [(d - .22, BOGIE - .10), (d + .22, BOGIE - .10), (d + .16, .70), (d - .16, .70)], (W / 2 - .05, W / 2 - .03))
    s.box("MUD FLAP", "black", (REAR - .10, REAR - .09), (.80, 1.33), (.18, .80), .003, both=True)
    legs_up = sp["legs"] == "up"                                                             # the bed stands on blocks when alone, the neck on one ram
    from ..kit import Door, rbox
    from ..parts import opened
    foot = [rbox("LEG INNER", "steel", (.10, .10, .95), (s.x(1.15), y, .80), .008, 1, "legs") for y in (.62, -.62)]
    foot += [rbox("LEG FOOT", "chassis", (.34, .34, .02), (s.x(1.15), y, .32), .004, 0, "legs") for y in (.62, -.62)]
    s.m.doors["legs"] = Door((s.x(1.15), 0.0, .8), "slide", (0.0, 0.0, .60))
    s.add([p.moved(t=(0, 0, -.31)) for p in foot] if not legs_up else opened([p.moved(t=(0, 0, -.31)) for p in foot], s.m.doors, {"legs": 1.0}))
    for k, (d, z) in enumerate(((.9, 1.17 + .10), (3.8, .28), (6.4, .28), (8.9, .28), (AX[0] + .68, BOGIE - .06), (REAR - .3, BOGIE - .06))):
        y = 1.19 if k == 0 else W / 2 + .007
        s.lamp("SIDE MARKER", f"side_{k + 1}.L", "side_marker", (.10, .014, .034), (d, y, z), (0, 1, 0), .005, "reflex_amber", both=True)
    s.box("LAMP BAR", "body", (-FRONT - .02, -FRONT + .05), (-1.20, 1.20), (1.22, 1.32), .008)
    s.front_lamps(-FRONT - .02, 1.27, 1.13)
    s.head(-FRONT - .02, 1.27)
    s.marker_boards(2.30, W / 2 - .16, .85)
    s.marker_boards(REAR + .012, 1.21, BOGIE + .20)
    s.rear(REAR + .04, .62, "small", w=2.66, h=.15, arms=.50, arm_top=.85)
    out = [(s.x(d), z) for d, z in neck]
    far = [plate("w", "body", out, SIDE, -.77, .77), plate("w", "body", [(s.x(b0), .13), (s.x(b0), FLOOR + .05), (s.x(b0 + .5), BOGIE), (s.x(REAR), BOGIE), (s.x(REAR), .75), (s.x(b0 + .5), .62)], SIDE, -W / 2 + .0, W / 2)]
    return s.done([(BED0, BED1, W / 2, .13, FLOOR), (REAR - .1, REAR + .04, 1.33, .55, .70)], far=far)


def size(sp):
    return _size(FIRST, FRONT + .05, REAR + .05, W, 1.74, special=True)


DESIGN = Design("semi_low_deep", "Deep loader with a goose neck", "semi_low", size, make, weight=1, colour="RAL 3020", hitch=hitch(FIRST),
                only={"ramps": ("up",)}, about="A bed of 7.55 x 2.74 m only 0.38 m above the road: big excavators, transformers, tall machines.")
