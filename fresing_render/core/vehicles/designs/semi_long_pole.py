"""Extendable pole trailer: a front turntable, a telescopic beam, a steered bogie with a bolster – masts, blades, tubes (task 0836d1)."""
from __future__ import annotations

from ..kit import Door
from ..spec import Design
from ..trailer_bodies import lashing
from ..trailer_parts import SMALL, Semi, hitch, revolve, rest, size as _size
from .semi_flat_step import deck

FRONT, NECK, REAR, OUT = 1.45, 1.36, 12.2, 12.0
AX = (8.45, 9.81, 11.17)
P1 = 2.60                                                                                      # the front platform's rear edge


def pulled(sp):
    return OUT if sp["length"] == "out" else 0.0


def bolster(s, node, d, z):
    """A turning beam with uprights that hold a tube."""
    s.add(revolve("TURNTABLE", "steel", [(0, 0), (.52, 0), (.52, .05), (.46, .07), (0, .07)], 32, "z").moved(t=(s.x(d), 0, z)))
    s.box("BOLSTER", "body", (d - .16, d + .16), (-1.22, 1.22), (z + .07, z + .26), .02, 2, node=node)
    s.box("BOLSTER PAD", "rubber", (d - .13, d + .13), (-.95, .95), (z + .26, z + .29), .008, node=node)
    for y in (1.10, -1.10):
        s.box("BOLSTER POST", "body", (d - .07, d + .07), (y - .05, y + .05), (z + .2, z + .98), .015, 2, node=node)
        s.box("BOLSTER POST PAD", "rubber", (d - .06, d + .06), (y - (.07 if y > 0 else -.05), y - (.05 if y > 0 else -.07)), (z + .32, z + .92), .004, node=node)
        s.tube("BOLSTER BRACE", "body", [(d, y * .78, z + .22), (d, y * .965, z + .55)], .025, 8, node=node)
    s.m.doors[node] = Door((s.x(d), 0.0, z), "z", 90.0)


def make(sp, level="near", split=False):
    sp = rest(sp, split)
    e = pulled(sp)
    first, rear, ax = AX[0] + e, REAR + e, tuple(a + e for a in AX)
    s = Semi(first, level == "near", "body")
    # front platform, its turntable; the beam hangs below it and runs to the rear
    s.girder([(-FRONT + .04, NECK - .04), (P1, NECK - .04)], [(-FRONT + .04, 1.165), (1.6, 1.165), (P1, .98)], .55)
    s.bearers(-1.2, P1 - .2, NECK - .05, 2.40, .6, .08)
    deck(s, -FRONT, P1, NECK, floor="alu")
    s.king_pin(1.15, -FRONT + .15, 1.0)
    bolster(s, "bolster_f", .35, NECK)
    s.side_plate("NECK", "body", [(1.2, 1.17), (1.8, 1.17), (2.35, .98), (3.2, .98), (3.2, .52), (2.35, .52)], (-.26, .26), both=False, bevel=.008)
    # three tubes, one in the other: (from, to, half width, z)
    a0, end = 2.9, ax[0] - .9
    stage = [(a0, 7.3, .25, .53, .97)] + ([(7.3, 13.0, .215, .57, .93), (13.0, end + .4, .18, .61, .89)] if e else [])
    for k, (d0, d1, w, z0, z1) in enumerate(stage):
        s.box("BEAM", "body", (d0, d1), (-w, w), (z0, z1), .03, 2)
        s.box("BEAM COLLAR", "body", (d1 - .16, d1), (-w - .035, w + .035), (z0 - .035, z1 + .035), .015)
        s.box("BEAM LOCK", "steel", (d1 - .40, d1 - .30), (w, w + .05), ((z0 + z1) / 2 - .05, (z0 + z1) / 2 + .05), .008, both=True)
    # the bogie: low frame, wheels, turntable with its bolster above
    b0 = end
    s.side_plate("BOGIE BEAM", "body", [(b0 - .2, .52), (rear - .5, .60), (rear - .1, .74), (rear - .1, .94), (b0 - .2, .98)], (-.30, .30), both=False, bevel=.008)
    s.box("BOGIE DECK", "alu", (ax[0] - .64, rear - .01), (-1.21, 1.21), (.93, .955), .004)
    s.box("BOGIE SIDE", "body", (ax[0] - .65, rear), (1.20, 1.275), (.82, .962), .010, both=True)
    s.box("BOGIE END", "body", (ax[0] - .65, ax[0] - .59), (-1.199, 1.199), (.82, .962), .008)
    s.box("BOGIE END", "body", (rear - .06, rear), (-1.199, 1.199), (.82, .962), .008)
    bolster(s, "bolster_r", ax[1], .955)
    s.axles(ax, SMALL, "deep", hang=.80, beam_y=.58, steered=(0, 1, 2))
    s.box("POWER PACK", "black", (rear - .70, rear - .15), (-1.05, -.35), (.955, 1.50), .03, 2)
    s.legs(2.15, 1.12, y=.80, up=sp["legs"] == "up")
    lashing(s, -FRONT + .1, P1, NECK, 1.272, .9)
    s.markers((-1.1, 1.2, 2.45), NECK - .09, 1.281, (.10, .014, .034))
    k = 4
    for d in [4.9] + ([7.6, 10.4, 13.4, 16.2, 18.8] if e else [7.0]):                               # lamps on arms from the beam
        s.tube("MARKER ARM", "black", [(d, -.9, .75), (d, .9, .75)], .012, 6)
        s.lamp("SIDE MARKER", f"side_{k}.L", "side_marker", (.10, .014, .05), (d, .905, .75), (0, 1, 0), .005, "reflex_amber", both=True)
        k += 1
    for d in (ax[0] - .3, ax[1] + .2, rear - .3):
        s.lamp("SIDE MARKER", f"side_{k}.L", "side_marker", (.10, .014, .034), (d, 1.281, .89), (0, 1, 0), .005, "reflex_amber", both=True)
        k += 1
    s.front_lamps(-FRONT, NECK - .06, 1.12)
    s.head(-FRONT, NECK - .06)
    s.marker_boards(rear + .012, 1.12, 1.13)
    s.rear(rear + .04, .60, "small", h=.15, arms=.55, arm_top=.82)
    boxes = [(-FRONT, P1, 1.275, NECK - .16, NECK), (a0 - .7, 7.3, .25, .53, .97), (ax[0] - .65, rear, 1.27, .82, .96), (.2, .5, 1.2, NECK, NECK + .28), (ax[1] - .16, ax[1] + .16, 1.2, .96, 1.24), (rear - .1, rear + .04, 1.21, .53, .67)]
    if e:
        boxes.append((7.3, ax[0] - .5, .20, .59, .91))
    return s.done(boxes)


def size(sp):
    e = pulled(sp)
    return _size(AX[0] + e, FRONT + .01, REAR + .05 + e, 2.55, NECK + .98, special=True)


def _hitch(sp):
    return "fifth_wheel", (AX[0] + pulled(sp), 0.0, 1.15)


DESIGN = Design("semi_long_pole", "Extendable pole trailer", "semi_long", size, make, weight=1, colour="RAL 6029", hitch=_hitch,
                about="Two turning beams on a telescopic boom, 13.7 m to 25.7 m, all wheels steer: masts, tubes, blades.")
