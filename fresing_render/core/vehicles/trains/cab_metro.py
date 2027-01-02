"""The cabs of metro trains (task 0905d2): ``cab_rail``'s way of drawing with sheets of their own – an upright dark face over a painted chin, the lamps low in the corners, the coupling
open below; and the round face of a small tunnel's train, with a door in the middle one leaves by. Sizes and links: ``tasks/0905/REF-looks.md``; the faces are ours."""
from __future__ import annotations

from ..train_frame import Field, Head, Option
from .cab_rail import SHEETS, SIGNS, Sheet, head
from .front_city import ASIDE, aside, split

# the door in the middle with a pane on each side: numbers on each sheet, half widths from the middle
DOOR_METRO = dict(glass=(.265, 1.760, 2.980), door=(.370, 1.180, 3.090), board=(.390, 3.150, 3.370), pane=[(.480, 1.900), (1.165, 1.930), (1.150, 2.55), (1.045, 3.230), (.480, 3.260)], round=[.05, .09, .3, .16, .05],
                  mask=[(.450, 1.265), (1.215, 1.265), (1.215, 2.50), (1.085, 3.32), (.450, 3.34)], mask_round=[.04, .17, .3, .22, .04], low=[(.455, 1.275), (.690, 1.275), (.690, 1.420), (.455, 1.420)], low_round=.02,
                  small=(.560, 1.690), step=(.42, 1.120), warn=1.06)
DOOR_TUBE = dict(glass=(.235, 1.330, 2.290), door=(.335, 1.060, 2.390), board=(.370, 2.445, 2.625), pane=[(.425, 1.330), (1.085, 1.330), (1.060, 1.72), (.985, 2.02), (.800, 2.33), (.640, 2.440), (.425, 2.440)],
                 round=[.05, .05, .4, .3, .22, .16, .05], mask=[(.395, 1.060), (1.130, 1.060), (1.110, 1.72), (1.035, 2.04), (.835, 2.37), (.660, 2.485), (.395, 2.485)], mask_round=[.03, .03, .4, .3, .22, .16, .05],
                 low=[(.395, .800), (.820, .800), (1.080, .930), (1.130, 1.056), (.395, 1.056)], low_round=[.03, .16, .12, .02, .02], small=(.560, .925), step=(.40, 1.010), warn=.62)
METRO = Sheet(
    1.50, front=[(.40, .14), (.55, .07), (.75, .02), (1.0, 0), (1.35, .0), (1.70, .02), (2.0, .055), (2.5, .16), (2.9, .275), (3.2, .385), (3.45, .51), (3.65, .67), (3.77, .86)],
    roof=[(-.3, 0), (.50, 0), (.70, .012), (.95, .065), (1.2, .17), (1.6, .42)], draw=[(-.3, 1), (.45, 1), (.85, .988), (1.2, .955), (1.6, .890)],
    bow=[(.4, .100), (1.2, .100), (2.0, .090), (3.8, .085)], corner=[(.4, .24), (1.2, .24), (2.0, .24), (3.0, .24), (3.77, .30)],
    screen=[(0, 1.930), (1.130, 1.930), (1.130, 2.55), (1.030, 3.330), (0, 3.330)], cap=(1.045, .860, 3.390, 4.2, 1.10),
    lamp=[(.660, 1.455), (1.265, 1.455), (1.265, 1.655), (.660, 1.655)], lamps=((.790, 1.555, .070), (1.140, 1.555, .052), (.955, 1.555, .058)), top=(),
    glass=[(.800, 1.960), (1.130, 1.960), (1.075, 3.000), (.800, 3.000)], door=(.110, .700), apron=[(-.2, .96), (.42, .96), (.80, .905), (4, .905)], mouth=[(0, .420), (.640, .420), (.680, .900), (0, .900)],
    city=True, wide=3.0, high=3.77, low=.40, seat=.62, display=3.21, door_z=(1.62, 2.98, 3.10), wipers=1, deep=.95, aside=ASIDE, face=lambda v: split(DOOR_METRO) if v.way_out == "yes" else aside())
TUBE = Sheet(
    1.20, front=[(.28, .10), (.42, .04), (.62, .0), (1.0, .0), (1.35, .025), (1.7, .075), (2.1, .165), (2.4, .26), (2.65, .37), (2.80, .47), (2.883, .56)],
    roof=[(-.3, 0), (.45, 0), (.62, .012), (.80, .05), (1.0, .14), (1.3, .32)], draw=[(-.3, 1), (.40, 1), (.75, .985), (1.0, .955), (1.4, .89)],
    bow=[(.3, .085), (1.4, .080), (2.9, .070)], corner=[(.3, .20), (1.4, .20), (2.3, .20), (2.88, .24)],
    screen=[(0, 1.455), (1.040, 1.490), (1.010, 1.900), (.760, 2.460), (0, 2.560)], cap=(.790, .780, 2.585, 3.1, .80),
    lamp=[(.500, 1.095), (1.075, 1.095), (1.075, 1.295), (.500, 1.295)], lamps=((.880, 1.195, .076), (.610, 1.195, .044), None), top=(),
    glass=[], door=(.110, .620), apron=[], mouth=[(0, .250), (.430, .250), (.430, .960), (0, .960)],
    city=True, wide=2.68, high=2.883, low=.28, seat=.42, display=2.325, board=(.50, .062, .075), door_z=(1.30, 2.16, 2.36), wipers=2, deep=.70, face=lambda v: split(DOOR_TUBE) if v.way_out == "yes" else None)
SHEETS.update(cab_metro=METRO, cab_tube=TUBE)

CHOICES = (Field("lamps", "Its lamps", (Option("slim", "Lines of light"), Option("round", "Round lamps"))), Field("mask", "Round the screen", (Option("cap", "A dark cap up to the roof"), Option("slim", "Only the screen dark"))),
           Field("way_out", "Door in the middle", (Option("no", "None"), Option("yes", "A door one leaves by"))), Field("sign", "Sign over the screen", tuple(Option(k, SIGNS[k][0]) for k in ("line", "ring", "school", "off"))))


def one(id_, label, mass, weight, fields=CHOICES):
    return Head(id_, label, head, version=2, weight=weight, kinds=("rail_metro",), long=lambda v, L=SHEETS[id_].long: L, mass=mass,
                asks=("wide", "floor", "high", "end", "reach", "front_x", "rear_x", "length", "gear_half"), says=("number",), fields=fields, close=True, full=True)


TUBES = tuple(Field(f.id, f.label, f.options[::-1]) if f.id in ("lamps", "way_out") else f for f in CHOICES)
MODULES = (one("cab_metro", "Cab, metro", 1.0, 5), one("cab_tube", "Cab, small round tunnel", .8, 1, TUBES))
