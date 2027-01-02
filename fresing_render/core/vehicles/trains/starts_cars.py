"""Real sorts of cars people sit in, as sets of choices (task 0905a). Every number: ``tasks/0905/REF-trains.md``, family 3; a car's own weight is
its train's empty weight divided over the cars."""
from __future__ import annotations

from ..train_frame import Start


def of(kind):
    def make(i, label, usual, tare, about="", **kw):
        return Start(i, label, kind=kind, usual=usual, tare=tare, about=about, **{"weight": 1, "colour": "RAL 5015", **kw})
    return make


coach, metro, tram = of("rail_coach"), of("rail_metro"), of("rail_tram")
HAULED = {"body": "car", "front": "screw_wide", "rear": "screw_wide", "body_doors": "2", "body_doors_at": "ends", "body_door_wide": .9, "body_toilet": "yes"}
FAST = {"body": "car", "gear": "fast", "body_across": 2.95, "body_top": 3.89, "body_doors": "2", "body_doors_at": "ends", "body_door_wide": .9, "body_panes": "band", "body_pane_wide": 1.5, "body_skirt": "full", "body_toilet": "yes"}
REGIO = {"body": "car", "gear": "regional", "body_across": 2.88, "body_top": 4.3 - .35, "body_bed": 1.1, "body_entry": .76, "body_door_wide": 1.3, "body_skirt": "full", "roof": ("air", "air")}
CITY = {"body": "car", "body_doors": "2", "body_doors_at": "ends", "body_door_wide": 1.0, "body_panes": "band", "body_pane_wide": 1.5, "body_skirt": "full", "body_toilet": "yes", "speed": 160}
FLOOR = {"body": "tram_car", "gear": "tram"}
MODULES = (
    # ---- behind a locomotive
    coach("coach", "Coach", {**HAULED, "length": 26.4, "pivots": 19.0}, 42.0, "the European standard one", weight=5, bend=150),
    coach("coach_cab", "Coach with a cab at the end", {**HAULED, "length": 26.4, "pivots": 19.0, "head": "cab_flat", "head_sign": "city"}, 44.0, weight=1, bend=150),
    coach("sleeper", "Sleeping coach", {**HAULED, "length": 26.4, "pivots": 19.0, "body_inside": "beds", "body_panes": "small"}, 50.0, weight=1, bend=150),
    # ---- intercity sets
    coach("intercity_end", "Intercity, end car", {**CITY, "length": 26.8, "pivots": 18.0, "shift": -.9, "head": "cab_slope", "head_sign": "city", "front": "auto", "gear_motor": "yes", "body_inside": "first", "roof": ("pantograph", "air"), "power": 625}, 48.0, weight=0),
    coach("intercity_mid", "Intercity, middle car", {**CITY, "length": 26.5, "pivots": 19.0, "roof": ("air",)}, 42.0, weight=0),
    coach("double_end", "Double deck intercity, end car", {"body": "car_double", "length": 27.0, "pivots": 19.2, "body_across": 3.02, "body_top": 4.67, "head": "cab_tall", "head_sign": "city", "front": "auto", "body_doors": "2", "gear_motor": "yes", "power": 1200, "speed": 160}, 62.0, weight=0),
    coach("double_mid", "Double deck intercity, middle car", {"body": "car_double", "length": 27.0, "pivots": 19.2, "body_across": 3.02, "body_top": 4.67, "body_doors": "2", "speed": 160}, 56.5, weight=0),
    # ---- high speed
    coach("fast_end", "High speed train, end car", {**FAST, "length": 25.835, "pivots": 17.375, "shift": -.6, "head": "cab_fast", "front": "auto", "gear_motor": "yes", "power": 2000, "speed": 330}, 53.0, weight=0),
    coach("fast_mid", "High speed train, middle car", {**FAST, "length": 24.775, "pivots": 17.375, "speed": 330}, 50.0, weight=0),
    coach("fast_wire", "High speed train, middle car with a pantograph", {**FAST, "length": 24.775, "pivots": 17.375, "gear_motor": "yes", "power": 2000, "speed": 330, "roof": ("pantograph",)}, 53.0, weight=0),
    coach("fast_power", "High speed train, power car", {**FAST, "length": 22.15, "pivots": 14.0, "shift": -1.4, "head": "cab_fast", "front": "auto", "body_doors": "0", "gear_motor": "yes", "body_panes": "grilles", "body_inside": "empty", "body_people": "none", "body_top": 4.1, "roof": ("pantograph", "gear_box", "pantograph"),
                                                        "tail": "wall", "power": 4400, "pull": 180, "speed": 320}, 68.0, "pulls and pushes a row on shared bogies", weight=0),
    coach("fast_shared_end", "High speed double deck, first car", {"body": "car_double", "gear": "shared", "length": 21.8, "pivots": 18.7, "rear": "shared", "head": "wall", "body_across": 2.9, "body_top": 4.303, "body_doors": "1", "speed": 320}, 32.0, weight=0),
    coach("fast_shared_mid", "High speed double deck, on shared bogies", {"body": "car_double", "gear": "shared", "length": 18.7, "front": "rests", "rear": "shared", "body_across": 2.9, "body_top": 4.303, "body_doors": "1", "speed": 320}, 29.0, weight=0),
    # ---- regional
    coach("regional_end", "Regional train, end car", {**REGIO, "length": 21.68, "pivots": 15.6, "shift": -.5, "head": "cab", "front": "auto", "rear": "rests", "body_doors": "2", "gear_motor": "yes", "power": 600, "speed": 160}, 38.0, weight=0),
    coach("regional_mid", "Regional train, middle car", {**REGIO, "length": 16.2, "front": "shared", "rear": "shared", "gear": "shared", "body_doors": "2", "roof": ("pantograph", "air"), "speed": 160}, 34.0, weight=0),
    coach("light_end", "Light train, end body", {**REGIO, "body_across": 3.0, "body_top": 3.9, "body_bed": .8, "body_entry": None, "length": 16.7, "pivots": 13.4, "head": "cab", "front": "auto", "rear": "rests", "body_doors": "2", "speed": 140}, 18.0,
          "rests on the short engine room", weight=0),
    coach("light_power", "Light train, engine room", {"body": "power_box", "length": 5.6, "body_top": 3.85, "power": 800, "speed": 140, "roof": ("cooler",)}, 22.0, weight=0),
    coach("diesel_car", "Diesel railcar", {**REGIO, "length": 27.26, "pivots": 19.6, "head": "cab", "tail": "cab", "front": "screw_wide", "rear": "screw_wide", "body_doors": "2", "gear_motor": "yes", "power": 630, "speed": 120}, 41.0, "one car, two cabs", weight=1, bend=125),
    # ---- metro
    metro("metro_end", "Metro, end car", {"body": "metro_car", "length": 20.296, "pivots": 12.6, "shift": -.4, "head": "cab_metro", "front": "metro", "gear_motor": "yes", "power": 420, "speed": 90, "body_panes": "band", "roof": ("air_flat",)}, 33.0, weight=0),
    metro("metro_mid", "Metro, middle car", {"body": "metro_car", "length": 18.89, "pivots": 12.6, "gear_motor": "yes", "power": 420, "speed": 90, "body_panes": "band", "roof": ("air_flat",)}, 31.0, weight=0),
    metro("metro_tube", "Metro for a small round tube", {"body": "metro_car", "length": 16.66, "pivots": 9.84, "shift": -.6, "body_across": 2.68, "body_top": 2.883, "body_bed": .7, "body_doors": "3", "head": "cab_tube", "gear": "metro_low", "front": "metro", "rear": "metro", "tail": "wall"}, 24.6, weight=.5),
    # ---- tram
    tram("tram_end", "Tram, end body on a bogie", {**FLOOR, "length": 5.85, "under": "middle", "shift": -1.0, "head": "cab_tram", "front": "tram", "rear": "carries", "body_doors": "1", "body_doors_at": "ends", "body_door_wide": .8, "gear_motor": "yes", "power": 240, "speed": 70, "roof": ("cabinet",)}, 9.0, weight=0),
    tram("tram_mid", "Tram, hanging body with doors", {**FLOOR, "length": 7.2, "body_doors": "2", "speed": 70, "roof": ("air", "cabinet")}, 5.6, "stands on its neighbours", weight=0),
    tram("tram_short", "Tram, short body on a bogie", {**FLOOR, "length": 4.8, "under": "middle", "front": "carries", "rear": "carries", "body_doors": "0", "speed": 70, "roof": ("pantograph", "resistor")}, 7.6, weight=0),
    tram("tram_old", "Old tram, one body", {"body": "tram_car", "gear": "old_tram", "gear_motor": "yes", "body_inside": "rows", "body_pane_wide": .95, "length": 15.0, "pivots": 6.0, "body_across": 2.54, "body_bed": .85, "body_top": 3.1, "head": "cab_round", "tail": "cab_round", "front": "tram_rod", "rear": "tram_rod",
                                            "body_doors": "3", "body_doors_at": "ends", "body_door_wide": 1.1, "body_entry": .42, "body_panes": "single", "body_wheels": "open", "roof": (["pantograph", {"arms": "four"}],), "power": 160, "speed": 60}, 17.0, "round at both ends, steps inside the doors", weight=1, bend=17),
)
