"""Rollers (task 0891g): one drum for soil, two for the road, rubber wheels, walked behind – and the plate that shakes. Sizes: ``tasks/0891/REF-machines.md`` g."""
from __future__ import annotations

import math

from ..machine_frame import Klass, Machine, Mount, Plan


def soil(wb, width, top, drum, half, r, w, rear, floor, deck, waist, cab, room, big=1.0):
    """``drum`` / ``half`` = the drum's radius and half its width, ``cab`` = the cab's front, ``room`` = how wide it is; ``big`` = its body against a 12.5 t's."""
    return {"wheelbase": wb, "width": width, "top": top, "r1": drum, "w1": half, "r2": r, "w2": w, "rear": rear, "floor": floor, "deck": deck, "waist": waist, "cab": cab, "room_w": room, "big": big}


SOIL = (Klass("7", "7 t", 7.0, soil(2.45, 1.80, 2.78, .60, .84, .62, .41, -4.00, 1.22, 1.78, -1.03, -.78, 1.22, .80), 2), Klass("12", "12.5 t", 12.5, soil(2.96, 2.27, 2.985, .75, 1.065, .795, .60, -4.87, 1.40, 2.06, -1.25, -.92, 1.46), 4),
        Klass("20", "20 t", 20.0, soil(3.22, 2.42, 3.13, .80, 1.09, .87, .67, -5.52, 1.55, 2.28, -1.40, -1.04, 1.52, 1.12), 2))


WIDE = {k.id: k.n["width"] for k in SOIL}
LONG = {k.id: k.n["wheelbase"] for k in SOIL}


def plan_soil(g) -> Plan:
    s = g.big
    long = min(1.36, 1.36 * s ** .5)
    seat = (g.cab - long / 2, 0.0)
    back = g.cab - long
    up = lambda x: math.sqrt(max(g.r2 ** 2 - max(back - x, 0.0) ** 2, 0.0))        # noqa: E731   how high a tyre at ``x`` stands under the cab's back
    floor = g.floor + max(0.0, up(-g.wheelbase) - up(-LONG[g.id]))
    mounts = {"back": Mount((g.rear - .021, 0.0, g.r2 * .985 + .06 * s), (-1, 0, 0), .24 * s), "hood": Mount((back - .75 * s, 0.0, g.deck - .06 * s), (0, 0, 1), .20 * s)}
    return Plan(g.rear, g.r1 + .06 + .17 * s, .46 * s, floor, g.deck, seat, (long, g.room_w - max(0.0, WIDE[g.id] - g.width)), waist=g.waist, mounts=mounts, exhaust=(back - .24 * s, -.20 * s, g.deck - .02))


def road(wb, width, top, drum, half, floor, deck, tank, long, room, ahead, big, crab=0.0):
    """``tank`` = the water tank's top, ``long`` x ``room`` = the driver's place, ``ahead`` = how far it stands before the joint; ``big`` = against a 10 t's."""
    out = drum + .05 * big
    return {"wheelbase": wb, "width": width, "top": top, "r1": drum, "w1": half, "rear": -wb - out, "nose": out, "floor": floor, "deck": deck, "tank": tank, "long": long, "room_w": room, "ahead": ahead, "crab": crab, "big": big}


ROAD = (Klass("3", "2.8 t", 2.8, road(1.74, 1.31, 2.475, .36, .60, .86, 1.30, 1.18, 1.06, .96, .27, .62), 3), Klass("4", "4 t", 4.0, road(2.05, 1.40, 2.66, .43, .65, 1.07, 1.50, 1.38, 1.10, 1.08, .27, .72), 2),
        Klass("10", "10 t", 9.7, road(3.30, 1.80, 3.05, .60, .84, 1.40, 1.98, 1.86, 1.42, 1.48, .55, 1.0, .17), 4))


def plan_road(g) -> Plan:
    s, w = g.big, -g.wheelbase / 2
    x1 = w + g.ahead
    back = x1 - g.long
    mounts = {"back": Mount((g.rear - .002, 0.0, g.deck - .19 * s), (-1, 0, 0), .24 * s), "hood": Mount((back - .22 * s, 0.0, g.deck - .012 * s), (0, 0, 1), .30 * s)}
    return Plan(g.rear, g.nose, .30 * s, g.floor, g.deck, (x1 - g.long / 2, 0.0), (g.long, g.room_w), waist=w, mounts=mounts, exhaust=(back - .26 * s, -.38 * s, g.deck - .03) if s > .8 else ())


def led(width, bed, deck, half, x0, x1, bar, big, wb=.5, r=.2, w=.3, rear=None, nose=None, flat=0):
    """Walked behind: the engine's bed from ``x0`` to ``x1`` at the height ``bed``, ``bar`` = (hinge x, z, end x, z, half width) of its handle; ``flat`` 1 = it goes forwards only."""
    return {"wheelbase": wb, "width": width, "top": deck, "r1": r, "w1": w, "r2": r, "w2": w, "rear": rear, "nose": nose, "bed": bed, "half": half, "x0": x0, "x1": x1, "hx": bar[0], "hz": bar[1], "ex": bar[2], "ez": bar[3], "hw": bar[4], "big": big, "flat": flat}


HAND = (Klass("600", "0.6 t", .6, led(.72, .49, .93, .33, -.72, .20, (-.76, .56, -1.62, 1.03, .17), 1.0, .50, .20, .325, -.76, .24), 3), Klass("700", "0.7 t", .7, led(.80, .535, 1.02, .37, -.79, .22, (-.83, .61, -1.74, 1.06, .19), 1.08, .55, .22, .365, -.83, .265), 2))
PLATE = (Klass("100", "100 kg", .1, led(.45, .205, .56, .185, -.24, .20, (-.28, .265, -.92, .98, .135), .72, rear=-.30, nose=.32, flat=1), 3), Klass("250", "250 kg", .25, led(.55, .245, .70, .235, -.32, .24, (-.36, .31, -1.12, 1.02, .16), .92, rear=-.43, nose=.43), 2),
         Klass("500", "500 kg", .5, led(.70, .285, .86, .305, -.41, .31, (-.45, .36, -1.30, 1.04, .19), 1.12, rear=-.52, nose=.52), 2))


KINDS = {k.id: k.n["wheelbase"] for k in (*HAND, *PLATE)}


def plan_led(g) -> Plan:
    k, d = (1.0, KINDS[g.id] - g.wheelbase) if g.lifts > .55 else (g.wheelbase / KINDS[g.id], 0.0)
    return Plan(g.rear * k + d, g.nose * k, .05, g.bed, g.top)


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
            has={"body": ("soil_roller", "soil_roller_old"), "drive": ("diesel",), "run": ("soil_smooth", "soil_pads", "soil_old"), "place": ("roller_cab", "light_roof", "roller_canopy")},
            usual={"size": "12", "things": ("beacon",)}, colour="RAL 1003", about="Presses soil and gravel firm with its shaking drum; it bends in the middle to steer.",
            starts={"roller_soil_12t": ("Roller for soil, 12.5 t", {}), "roller_pads_20t": ("Roller with pads, 20 t", {"size": "20", "run": "soil_pads"}), "roller_soil_7t": ("Roller for soil, 7 t, a roof", {"size": "7", "place": "light_roof"}),
                    "roller_soil_old": ("Roller of the eighties, 12.5 t", {"body": "soil_roller_old", "run": "soil_old", "place": "roller_canopy"})}),
    Machine("roller_tyres", "Roller on rubber wheels", None, kind=("roller", "Roller"), sizes=TYRES, plan=plan_tyres, steers=("front",),
            has={"body": ("tyre_roller", "tyre_roller_old"), "drive": ("diesel",), "run": ("eight_tyres", "seven_tyres", "eight_old"), "place": ("road_cab", "light_roof"), "extra": ("", "tyre_skirts")},
            usual={"size": "27", "things": ("beacon",)}, colour="RAL 1018", about="Kneads asphalt and gravel closed with smooth tyres side by side; ballast in its body makes it heavier.",
            starts={"roller_tyres_27t": ("Roller on rubber wheels, 27 t", {}), "roller_tyres_16t": ("Roller on rubber wheels, 16 t", {"size": "16", "run": "seven_tyres", "place": "light_roof"}),
                    "roller_tyres_old": ("Roller on rubber wheels of the eighties, 27 t", {"body": "tyre_roller_old", "run": "eight_old", "place": "light_roof"})}),
    Machine("roller_hand", "Roller one walks behind", None, kind=("roller", "Roller"), sizes=HAND, plan=plan_led, steers=("skid",), has={"body": ("hand_roller", "hand_roller_open"), "run": ("hand_drums",), "extra": ("handle_loop", "handle_grips")},
            usual={"size": "600"}, colour="RAL 1007", about="Two small drums close together and an engine on top: for paths, trenches and places where a big roller cannot come.",
            starts={"roller_hand_06t": ("Roller one walks behind, 0.6 t", {}), "roller_hand_07t": ("Roller one walks behind, 0.7 t, engine in a cage", {"size": "700", "body": "hand_roller_open", "extra": "handle_grips"})}),
    Machine("plate", "Vibrating plate", None, kind=("plate", "Vibrating plate"), sizes=PLATE, plan=plan_led, steers=("skid",), has={"body": ("plate_top", "plate_top_open"), "run": ("shake_plate",), "extra": ("handle_grips", "handle_loop")},
            usual={"size": "250"}, colour="RAL 1007", about="A steel plate that shakes: it packs sand and paving stones where a roller is too big.",
            starts={"plate_250kg": ("Vibrating plate, 250 kg", {}), "plate_100kg": ("Vibrating plate, 100 kg", {"size": "100", "body": "plate_top_open"}), "plate_500kg": ("Vibrating plate, 500 kg", {"size": "500", "extra": "handle_loop"})}))
