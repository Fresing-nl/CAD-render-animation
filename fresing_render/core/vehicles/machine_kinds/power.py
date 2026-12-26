"""Power on a building site (task 0891g): generators, compressors, light towers. Sizes: ``tasks/0891/REF-machines.md`` g; [E] there = an estimate.

x = 0 is the middle of the machine: a towed one has its axle there. A skid's height is part of the height said; on wheels it stands higher by ``ride``.
"""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Plan


def g(long, width, top, kva, doors, cabin, blow, eng, cyl, alt, r, w, ride, base, eye=0.0, bar=1.2, stack=.16):
    """``long`` x ``width`` x ``top`` on its skid; ``cabin`` = the rear end with the panel, ``blow`` = the front end the air leaves by; ``eng`` / ``cyl`` = the diesel's size and
    cylinders, ``alt`` = the alternator's length; ``r`` / ``w`` = the wheels when it is towed; ``ride`` = how much higher it stands then; ``base`` = the skid's feet, half apart."""
    return {"wheelbase": base, "width": width, "top": top, "r1": r, "w1": w, "long": long, "kva": kva, "doors": doors, "cabin": cabin, "blow": blow, "eng": eng, "cyl": cyl, "alt": alt, "ride": ride, "eye": eye, "bar": bar, "stack": stack}


GENSETS = (Klass("20", "20 kVA", .9, g(2.05, .95, 1.28, 20, 1, .46, .22, .86, 3, .30, .29, .155, .42, .70), 3), Klass("60", "60 kVA", 1.7, g(2.73, 1.10, 1.795, 60, 2, .52, .26, 1.10, 4, .46, .32, .185, .46, 1.0), 4),
           Klass("200", "200 kVA", 4.0, g(3.85, 1.40, 2.12, 200, 3, .66, .34, 1.36, 6, .70, .34, .205, .52, 1.4, bar=1.35), 2))


def generator(q) -> Plan:
    h = q.long / 2
    towed = q.run == "power_trailer"
    under = .13 + (q.ride if towed else 0.0)
    return Plan(-h, h, under, under + .11, q.top + (q.ride if towed else 0.0), (0.0, 0.0), (1.0, .6), (0.0, 0.0, 1.0), .5, h)


def c(long, width, top, air, eng, cyl, screw, valves, r, w, ride, scale, bar, eye=0.0):
    """``long`` x ``width`` x ``top`` = the box over the base's underside, ``ride`` = how high that is; ``screw`` = its block's size, ``valves`` = air outlets."""
    return {"wheelbase": 1.0, "width": width, "top": top + ride, "r1": r, "w1": w, "long": long, "air": air, "eng": eng, "cyl": cyl, "screw": screw, "valves": valves, "ride": ride, "scale": scale, "bar": bar, "tuck": -.060, "eye": eye}


AIRS = (Klass("26", "2.6 m3/min", .5, c(1.57, 1.06, .99, 26, .56, 3, .80, 2, .272, .145, .26, .9, .86, .02), 4), Klass("50", "5 m3/min", .75, c(1.94, 1.18, 1.15, 50, .66, 4, 1.0, 3, .290, .155, .28, 1.0, .95, .03), 3))


def compressor(q) -> Plan:
    h = q.long / 2
    return Plan(-h, h, q.ride, q.ride + .355, q.top, (0.0, 0.0), (1.0, .6), (0.0, 0.0, 1.0), .5, h)


def t(mark, long, width, top, box, r, w, ride, bar, way):
    """``long`` x ``width`` = the cabinet's tray, ``top`` = the lamps' upper edge with the mast down, ``box`` = the cabinet's height, ``ride`` = the tray's underside, ``way`` = how far each tube of the mast
    slides out."""
    return {"wheelbase": 1.0, "width": width, "top": top, "r1": r, "w1": w, "long": long, "box": box, "ride": ride, "bar": bar, "way": way, "mark": mark}


TOWERS = (Klass("75", "Mast 7.5 m", .82, t(75, 1.46, .76, 2.42, .84, .285, .150, .49, 1.12, 1.27), 3), Klass("80", "Mast 8 m", 1.0, t(80, 1.62, .80, 2.59, .92, .30, .160, .50, 1.05, 1.37), 4))


def light_tower(q) -> Plan:
    h = q.long / 2
    f = q.ride + .06
    return Plan(-h, h, q.ride, f, f + q.box, (0.0, 0.0), (1.0, .6), (0.0, 0.0, 1.0), .5, h, legs=((h - .36, h - .04), (-h + .03, -h + .35)), leg_z=q.ride - .122)


MODULES = (
    Machine("generator", "Generator", None, kind=("generator", "Generator"), sizes=GENSETS, plan=generator, steers=("skid",), tyres=("air",),
            has={"body": ("genset_house", "genset_house_old"), "drive": ("genset",), "run": ("power_skid", "power_trailer"), "extra": ("genset_doors", "genset_doors_old")},
            usual={"size": "60", "things": ()}, colour="RAL 7035", about="Makes power where there is none; stands on a skid a fork-lift takes, or is towed.",
            starts={"generator_60": ("Generator, 60 kVA", {}), "generator_20": ("Generator, 20 kVA, towed", {"size": "20", "run": "power_trailer"}), "generator_200": ("Generator, 200 kVA", {"size": "200"}),
                    "generator_old": ("Generator, 60 kVA, of the nineties", {"body": "genset_house_old", "extra": "genset_doors_old", "run": "power_trailer"})}),
    Machine("compressor", "Compressor", None, kind=("compressor", "Compressor"), sizes=AIRS, plan=compressor, steers=("skid",), tyres=("air",),
            has={"body": ("air_base",), "drive": ("air_diesel",), "run": ("power_trailer",), "extra": ("air_lid",)}, usual={"size": "50", "things": ()}, colour="RAL 5015",
            about="Air for breakers and drills, towed by a van; its hood opens as one piece.", starts={"compressor_50": ("Compressor, 5 m3/min", {}), "compressor_26": ("Compressor, 2.6 m3/min", {"size": "26"})}),
    Machine("light_tower", "Light tower", None, kind=("light_tower", "Light tower"), sizes=TOWERS, plan=light_tower, steers=("skid",), tyres=("air",),
            has={"body": ("tower_cabinet",), "drive": ("tower_set",), "run": ("power_trailer",), "arm": ("tower_mast", "tower_mast_old"), "legs": ("tower_feet",), "extra": ("tower_doors",)}, usual={"size": "80", "things": ()}, colour="RAL 2011",
            about="Four lamps on a mast that slides up to 8 m, for work at night; brings its own power.",
            starts={"light_tower_80": ("Light tower, 8 m", {}), "light_tower_75": ("Light tower, 7.5 m, round lamps", {"size": "75", "arm": "tower_mast_old"})}))
