"""Concrete on a building site (task 0891g): pumps on a trailer, mixers that load themselves, the small tip-over mixer. Sizes: ``tasks/0891/REF-machines.md`` g;
[E] there = an estimate.
"""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Plan


def p(mark, rear, nose, width, top, hat, under, hop, pipe, hood, eng, cyl, r, w, bar, stack):
    """x = 0 is the middle of the axles, the delivery pipe ends at ``rear``; ``hop`` = the hopper's size, ``hood`` = where the hood begins, ``hat`` = the exhaust's
    height over it."""
    return {"wheelbase": 1.0, "width": width, "top": top, "r1": r, "w1": w, "mark": mark, "back": rear, "long": nose, "hat": hat, "under_": under, "hop": hop, "pipe": pipe, "hood": hood, "eng": eng, "cyl": cyl, "bar": bar, "stack": stack}


PUMPS = (Klass("30", "2.5 t, 30 m³/h", 2.5, p(30, -1.70, 1.62, 1.12, 2.02, .50, .56, .80, .0665, .02, .84, 3, .315, .185, 1.18, .032), 2),
         Klass("70", "4.9 t, 70 m³/h", 4.9, p(70, -2.18, 2.22, 1.488, 2.511, .59, .64, 1.0, .0755, .10, 1.12, 4, .345, .205, 1.225, .040), 3))


def pump(q) -> Plan:
    c = q.long - .165                                                 # ahead of the hood's flaps, whose edges swing out
    return Plan(q.back, q.long, q.under_, q.under_ + .012, q.top - q.hat, (0.0, 0.0), (1.0, .6), (0.0, 0.0, 1.0), .5, q.long, legs=((c - .16, c + .16), (q.back + .86 * q.hop - .16, q.back + .86 * q.hop + .16)), leg_z=q.under_ - .02)


def m(mark, wb, rear, nose, width, top, r, w, deck, floor, ring, drum, long_drum, cab, cab_top, arm, arms, reach):
    """``ring`` = x the drum turns about, ``drum`` = its radius, ``long_drum`` = one share of its length; ``cab`` = x from, x to, y from; ``arm`` = x, z of the
    shovel's arms' pin, ``arms`` = the shovel's size, ``reach`` = from pin to pin."""
    return {"wheelbase": wb, "width": width, "top": top, "r1": r, "w1": w, "r2": r, "w2": w, "mark": mark, "over": round(rear + wb, 3), "front": nose, "deck_": deck, "floor_": floor, "ring": ring, "drum": drum, "long_drum": long_drum, "cx0": cab[0], "cx1": cab[1], "cy0": cab[2], "px": arm[0], "pz": arm[1], "arms": arms, "reach": reach, "cab_top": cab_top}


MIXERS = (Klass("25", "2.5 m³", 4.8, m(25, 1.92, -2.60, 1.46, 2.14, 2.62, .46, .32, .74, .76, -.96, .765, .915, (.54, 1.40, -.01), 2.10, (.44, 1.24), .88, 1.80), 2),
          Klass("35", "3.5 m³", 7.5, m(35, 2.20, -2.94, 1.64, 2.40, 2.90, .52, .36, .84, .86, -1.10, .86, 1.04, (.62, 1.60, .0), 2.36, (.50, 1.39), 1.0, 2.04), 3))


def mixer(q) -> Plan:
    x0, x1, y0, y1 = q.cx0, q.cx1, q.cy0, q.width / 2 - .34
    arm = (q.px, round(q.width / 2 - .10, 4), q.pz)
    return Plan(q.over - q.wheelbase, q.front, .40 * q.r1 / .55, q.floor_, q.deck_, ((x0 + x1) / 2, (y0 + y1) / 2), (x1 - x0, y1 - y0), arm, 2 * arm[1], q.front)


def s(litres, width, top, axis, drum, half, box, hand, r):
    """``axis`` = the height of the axis the drum tips about, ``drum`` = its radius, ``half`` = from its middle to the frame's ends, ``box`` = the motor box's length,
    ``hand`` = the hand wheel's radius."""
    return {"litres": litres, "wheelbase": .4, "width": width, "top": top, "over": round(top - axis, 4), "r1": r, "w1": .050, "drum": drum, "half": half, "box": box, "hand": hand}


SMALL = (Klass("150", "150 l", .06, s(150, .70, 1.40, .930, .285, .425, .185, .215, .125), 4), Klass("190", "190 l", .08, s(190, .76, 1.50, .985, .312, .462, .200, .235, .140), 2))


def small(q) -> Plan:
    return Plan(-2 * q.half - .02, .04, .25, .30, q.top - q.over, (0.0, 0.0), (.5, .4), (0.0, 0.0, .5), .3, .04)


MODULES = (
    Machine("concrete_pump", "Concrete pump", None, kind=("concrete_pump", "Concrete pump"), sizes=PUMPS, plan=pump, steers=("skid",), tyres=("air",),
            has={"body": ("pump_body",), "drive": ("pump_diesel",), "run": ("power_trailer",), "legs": ("pump_feet",), "extra": ("pump_parts",)}, usual={"size": "70", "things": ()}, colour="RAL 6018",
            about="Stands behind the mixer truck and pushes the concrete through a pipe.", starts={"concrete_pump_70": ("Concrete pump, 4.9 t", {}), "concrete_pump_30": ("Concrete pump, 2.5 t", {"size": "30", "extra_fill": "full"})}),
    Machine("self_mixer", "Mixer that loads itself", None, kind=("self_mixer", "Self-loading mixer"), sizes=MIXERS, plan=mixer, steers=("all", "front"), tyres=("air",),
            has={"body": ("mixer_frame",), "run": ("mixer_wheels",), "place": ("mixer_cab", "mixer_roof"), "arm": ("mixer_shovel",), "extra": ("mixer_drum",)}, usual={"size": "35", "things": ("beacon",)}, colour="RAL 1037",
            about="Scoops sand and gravel, mixes on the way and pours to any side.",
            starts={"self_mixer_35": ("Mixer that loads itself, 3.5 m³", {}), "self_mixer_25": ("Mixer that loads itself, 2.5 m³, open", {"size": "25", "place": "mixer_roof", "extra_fill": "full"})}),
    Machine("site_mixer", "Small mixer", None, kind=("site_mixer", "Small mixer"), sizes=SMALL, plan=small, steers=("skid",), tyres=("air",),
            has={"body": ("site_frame",), "run": ("site_wheels",), "extra": ("site_drum",)}, usual={"size": "150", "things": ()}, colour="RAL 5002",
            about="Mixes a few barrows of concrete; its drum is tipped by hand.", starts={"site_mixer_150": ("Small mixer, 150 l", {}), "site_mixer_190": ("Small mixer, 190 l", {"size": "190", "extra_fill": "full"})}))
