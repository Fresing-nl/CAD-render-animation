"""Rollers (task 0891g): one drum for soil, two for the road, rubber wheels, walked behind – and the plate that shakes. Sizes: ``tasks/0891/REF-machines.md`` g."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def soil(wb, width, top, drum, half, r, w, rear, floor, deck, waist, cab, room, big=1.0):
    """``drum`` / ``half`` = the drum's radius and half its width, ``cab`` = the cab's front, ``room`` = how wide it is; ``big`` = its body against a 12.5 t's."""
    return {"wheelbase": wb, "width": width, "top": top, "r1": drum, "w1": half, "r2": r, "w2": w, "rear": rear, "floor": floor, "deck": deck, "waist": waist, "cab": cab, "room_w": room, "big": big}


SOIL = (Klass("7", "7 t", 7.0, soil(2.45, 1.80, 2.78, .60, .84, .62, .41, -4.00, 1.22, 1.78, -1.03, -.78, 1.22, .80), 2), Klass("12", "12.5 t", 12.5, soil(2.96, 2.27, 2.985, .75, 1.065, .795, .60, -4.87, 1.40, 2.06, -1.25, -.92, 1.46), 4),
        Klass("20", "20 t", 20.0, soil(3.22, 2.42, 3.13, .80, 1.09, .87, .67, -5.52, 1.55, 2.28, -1.40, -1.04, 1.52, 1.12), 2))


def plan_soil(g) -> Plan:
    s = g.big
    long = min(1.36, 1.36 * s ** .5)
    seat = (g.cab - long / 2, 0.0)
    back = g.cab - long
    mounts = {"back": Mount((g.rear - .021, 0.0, g.r2 * .985 + .06 * s), (-1, 0, 0), .24 * s), "hood": Mount((back - .75 * s, 0.0, g.deck - .06 * s), (0, 0, 1), .20 * s)}
    return Plan(g.rear, g.r1 + .06 + .17 * s, .46 * s, g.floor, g.deck, seat, (long, g.room_w), waist=g.waist, mounts=mounts, exhaust=(back - .24 * s, -.20 * s, g.deck - .02))


def road(wb, width, top, drum, half, floor, deck, tank, long, room, ahead, big, crab=0.0):
    """``tank`` = the water tank's top, ``long`` x ``room`` = the driver's place, ``ahead`` = how far it stands before the joint; ``big`` = against a 10 t's."""
    out = drum + .05 * big
    return {"wheelbase": wb, "width": width, "top": top, "r1": drum, "w1": half, "rear": -wb - out, "nose": out, "floor": floor, "deck": deck, "tank": tank, "long": long, "room_w": room, "ahead": ahead, "crab": crab, "big": big}


ROAD = (Klass("3", "2.8 t", 2.8, road(1.74, 1.31, 2.475, .36, .60, .86, 1.30, 1.18, 1.06, .96, .27, .62), 3), Klass("4", "4 t", 4.0, road(2.05, 1.40, 2.62, .43, .65, 1.00, 1.46, 1.36, 1.10, 1.08, .27, .72), 2),
        Klass("10", "10 t", 9.7, road(3.30, 1.80, 3.05, .60, .84, 1.40, 1.98, 1.86, 1.42, 1.48, .55, 1.0, .17), 4))


def plan_road(g) -> Plan:
    s, w = g.big, -g.wheelbase / 2
    x1 = w + g.ahead
    back = x1 - g.long
    mounts = {"back": Mount((g.rear - .002, 0.0, g.deck - .19 * s), (-1, 0, 0), .24 * s), "hood": Mount((back - .22 * s, 0.0, g.deck - .012 * s), (0, 0, 1), .30 * s)}
    return Plan(g.rear, g.nose, .30 * s, g.floor, g.deck, (x1 - g.long / 2, 0.0), (g.long, g.room_w), waist=w, mounts=mounts, exhaust=(back - .26 * s, -.38 * s, g.deck - .03) if s > .8 else ())


def rubber(wb, width, top, r, w, ahead, behind, floor, deck, cab, long, room, big=1.0):
    return {"wheelbase": wb, "width": width, "top": top, "r1": r, "w1": w, "r2": r, "w2": w, "nose": ahead, "rear": -wb - behind, "floor": floor, "deck": deck, "cab": cab, "long": long, "room_w": room, "big": big}


TYRES = (Klass("16", "8 to 16 t", 16.0, rubber(3.05, 1.76, 2.88, .47, .25, .62, .63, 1.42, 1.90, -.92, 1.28, 1.36, .88), 2), Klass("27", "10 to 27 t", 27.0, rubber(3.60, 2.00, 3.05, .53, .285, .70, .70, 1.53, 2.08, -1.02, 1.42, 1.50), 4))


def plan_tyres(g) -> Plan:
    s = g.big
    seat, back = (g.cab - g.long / 2, 0.0), g.cab - g.long
    mounts = {"back": Mount((g.rear + .03, 0.0, g.deck - .20 * s), (-1, 0, 0), .24 * s), "hood": Mount((back - .55 * s, 0.0, g.deck - .02 * s), (0, 0, 1), .40 * s)}
    return Plan(g.rear, g.nose, .36 * s, g.floor, g.deck, seat, (g.long, g.room_w), mounts=mounts, exhaust=(back - .34 * s, -.50 * s, g.deck - .03))


MODULES = (
    Machine("roller_road", "Roller with two drums", None, kind=("roller", "Roller"), sizes=ROAD, plan=plan_road, steers=("bent",),
            has={"body": ("road_roller", "road_roller_old"), "drive": ("diesel", "electric"), "run": ("road_drums", "road_split", "road_old"), "place": ("roller_open", "light_roof", "road_cab")},
            usual={"size": "10", "things": ("beacon",)}, colour="RAL 2000", about="Rolls hot asphalt flat with two wet steel drums; it bends in the middle to steer.",
            starts={"roller_road_10t": ("Roller for asphalt, 10 t", {"place": "road_cab"}), "roller_road_3t": ("Roller for asphalt, 2.8 t", {"size": "3"}), "roller_road_4t": ("Roller for asphalt, 4 t, a roof", {"size": "4", "place": "light_roof"}),
                    "roller_road_old": ("Roller for asphalt of the eighties, 10 t", {"body": "road_roller_old", "run": "road_old", "place": "light_roof"})}),
    Machine("roller_soil", "Roller with one drum", None, kind=("roller", "Roller"), sizes=SOIL, plan=plan_soil, steers=("bent",),
            has={"body": ("soil_roller", "soil_roller_old"), "drive": ("diesel",), "run": ("soil_smooth", "soil_pads", "soil_old"), "place": ("roller_cab", "light_roof", "dozer_canopy")},
            usual={"size": "12", "things": ("beacon",)}, colour="RAL 1003", about="Presses soil and gravel firm with its shaking drum; it bends in the middle to steer.",
            starts={"roller_soil_12t": ("Roller for soil, 12.5 t", {}), "roller_pads_20t": ("Roller with pads, 20 t", {"size": "20", "run": "soil_pads"}), "roller_soil_7t": ("Roller for soil, 7 t, a roof", {"size": "7", "place": "light_roof"}),
                    "roller_soil_old": ("Roller of the eighties, 12.5 t", {"body": "soil_roller_old", "run": "soil_old", "place": "dozer_canopy"})}),
    Machine("roller_tyres", "Roller on rubber wheels", None, kind=("roller", "Roller"), sizes=TYRES, plan=plan_tyres, steers=("front",),
            has={"body": ("tyre_roller", "tyre_roller_old"), "drive": ("diesel",), "run": ("eight_tyres", "seven_tyres", "eight_old"), "place": ("road_cab", "light_roof"), "extra": ("", "tyre_skirts")},
            usual={"size": "27", "things": ("beacon",)}, colour="RAL 1018", about="Kneads asphalt and gravel closed with smooth tyres side by side; ballast in its body makes it heavier.",
            starts={"roller_tyres_27t": ("Roller on rubber wheels, 27 t", {}), "roller_tyres_16t": ("Roller on rubber wheels, 16 t", {"size": "16", "run": "seven_tyres", "place": "light_roof"}),
                    "roller_tyres_old": ("Roller on rubber wheels of the eighties, 27 t", {"body": "tyre_roller_old", "run": "eight_old", "place": "light_roof"})}))
