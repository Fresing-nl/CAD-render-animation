"""The cabs of metro trains (task 0905d2): ``cab_rail``'s way of drawing with sheets of their own – an upright dark face over a painted chin, the lamps low in the corners, the coupling
open below; and the round face of a small tunnel's train, with a door in the middle one leaves by. Sizes and links: ``tasks/0905/REF-looks.md``; the faces are ours."""
from __future__ import annotations

from ..train_frame import Field, Head, Option
from .cab_rail import SHEETS, SIGNS, Sheet, head

METRO = Sheet(
    1.50, front=[(.40, .14), (.55, .07), (.75, .02), (1.0, 0), (1.35, .0), (1.70, .02), (2.0, .055), (2.5, .16), (2.9, .275), (3.2, .385), (3.45, .51), (3.65, .67), (3.77, .86)],
    roof=[(-.3, 0), (.50, 0), (.70, .012), (.95, .065), (1.2, .17), (1.6, .42)], draw=[(-.3, 1), (.45, 1), (.85, .988), (1.2, .955), (1.6, .890)],
    bow=[(.4, .100), (1.2, .100), (2.0, .090), (3.8, .085)], corner=[(.4, .26), (1.2, .28), (2.0, .27), (3.0, .26), (3.77, .30)],
    screen=[(0, 1.820), (1.180, 1.900), (1.165, 2.55), (1.040, 3.330), (0, 3.365)], cap=(1.045, .860, 3.390, 4.2, 1.10),
    lamp=[(.800, 1.330), (1.255, 1.400), (1.300, 1.700), (.880, 1.590)], lamps=((1.140, 1.535, .072), (.930, 1.450, .050), (1.035, 1.500, .040)), top=(),
    glass=[], door=(.110, .680), apron=[(-.2, .96), (.42, .96), (.80, 1.120), (4, 1.120)], mouth=[(0, .480), (.560, .480), (.640, 1.060), (0, 1.060)],
    wide=3.0, high=3.77, low=.40, seat=.62, display=3.21, door_z=(1.96, 2.78, 2.98), wipers=1, deep=.95)
TUBE = Sheet(
    1.20, front=[(.28, .10), (.42, .04), (.62, .0), (1.0, .0), (1.35, .025), (1.7, .075), (2.1, .165), (2.4, .26), (2.65, .37), (2.80, .47), (2.883, .56)],
    roof=[(-.3, 0), (.45, 0), (.62, .012), (.80, .05), (1.0, .14), (1.3, .32)], draw=[(-.3, 1), (.40, 1), (.75, .985), (1.0, .955), (1.4, .89)],
    bow=[(.3, .085), (1.4, .080), (2.9, .070)], corner=[(.3, .24), (1.4, .24), (2.3, .24), (2.88, .26)],
    screen=[(0, 1.455), (1.040, 1.490), (1.010, 1.900), (.760, 2.460), (0, 2.560)], cap=(.790, .780, 2.585, 3.1, .80),
    lamp=[(.600, 1.030), (1.080, 1.055), (1.110, 1.290), (.640, 1.265)], lamps=((.985, 1.170, .064), (.780, 1.150, .046), None), top=(),
    glass=[], door=(.110, .620), apron=[(-.2, .56), (.45, .56), (.70, .720), (4, .720)], mouth=[(0, .470), (.330, .470), (.350, .985), (0, .985)],
    wide=2.68, high=2.883, low=.28, seat=.42, display=2.325, board=(.50, .062, .075), door_z=(1.46, 2.10, 2.32), wipers=2, deep=.70)
SHEETS.update(cab_metro=METRO, cab_tube=TUBE)

CHOICES = (Field("lamps", "Its lamps", (Option("slim", "Lines of light"), Option("round", "Round lamps"))), Field("mask", "Round the screen", (Option("cap", "A dark cap up to the roof"), Option("slim", "Only the screen dark"))),
           Field("way_out", "Door in the middle", (Option("no", "None"), Option("yes", "A door one leaves by"))), Field("sign", "Sign over the screen", tuple(Option(k, SIGNS[k][0]) for k in ("line", "ring", "school", "off"))))


def one(id_, label, mass, weight, fields=CHOICES):
    return Head(id_, label, head, version=2, weight=weight, kinds=("rail_metro",), long=lambda v, L=SHEETS[id_].long: L, mass=mass,
                asks=("wide", "floor", "high", "end", "reach", "front_x", "rear_x", "length", "gear_half"), says=("number",), fields=fields, close=True)


TUBES = tuple(Field(f.id, f.label, f.options[::-1]) if f.id in ("lamps", "way_out") else f for f in CHOICES)
MODULES = (one("cab_metro", "Cab, metro", 1.0, 5), one("cab_tube", "Cab, small round tunnel", .8, 1, TUBES))
