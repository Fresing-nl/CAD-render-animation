"""Real sorts of locomotives as sets of choices (task 0905a). Every number: ``tasks/0905/REF-trains.md``, family 1; what that note marks [E] is an
estimate there too. No maker, no name of a type, no railway company."""
from __future__ import annotations

from ..train_frame import Start

BOX = {"body": "loco_box", "front_on": ("plough",), "rear_on": ("plough",)}
WIRE = {**BOX, "roof": ("pantograph", "gear_box", "pantograph"), "gear": "electric"}
HOOD = {"body": "loco_hood", "below": ("fuel_tank",)}
AMERICA = {"front": "knuckle", "rear": "knuckle", "body_hood_wide": 1.9, "body_hood_high": .86, "body_across": 3.13, "body_bed": 1.65}


def loco(i, label, usual, tare, about="", **kw):
    return Start(i, label, kind="rail_loco", usual=usual, tare=tare, about=about, **{"colour": "RAL 3020", **kw})


MODULES = (
    # ---- diesel, shunting
    loco("shunter_two", "Shunter, two axles", {**HOOD, "length": 7.22, "body_cab": "end", "body_cab_long": 1.9, "body_across": 2.8, "body_top": 3.6, "gear": "stiff", "gear_axles": "2", "gear_wheel": 1.0, "gear_base": 2.8, "under": "middle",
                                               "below": (), "head": "wall", "tail": "wall", "power": 60, "speed": 60}, 21.0, "tiny, for a siding", weight=1, bend=50),
    loco("shunter_three", "Shunter, three axles", {**HOOD, "length": 10.45, "body_cab": "rear", "body_across": 3.1, "body_top": 4.54, "gear": "stiff", "gear_axles": "3", "gear_wheel": 1.25, "gear_base": 4.4, "under": "middle", "below": (),
                                                   "power": 480, "pull": 118, "speed": 60}, 53.0, "the yard's work horse since 1955", weight=4, bend=100),
    loco("shunter_new", "Shunter, three axles, modern", {**HOOD, "length": 10.35, "body_cab": "near", "body_cab_long": 2.0, "body_skirt": "deep", "body_hood_high": .67, "body_across": 3.08, "body_bed": 1.43, "body_top": 4.225, "gear": "stiff", "gear_axles": "3", "gear_wheel": 1.0, "gear_base": 4.4, "gear_skew": -.70, "under": "middle",
                                                         "below": (), "power": 650, "pull": 220, "speed": 80}, 67.0, "takes a bend of 50 m", weight=2, bend=50),
    loco("shunter_battery", "Works shunter with a battery", {**HOOD, "length": 7.44, "body_cab": "middle", "body_cab_long": 1.6, "body_across": 2.4, "body_top": 2.8, "body_bed": 1.35, "body_hood_wide": 1.9, "gear": "stiff", "gear_axles": "2",
                                                             "gear_wheel": .9, "gear_base": 2.6, "under": "middle", "below": (), "head": "wall", "tail": "wall", "front": "shunting", "rear": "shunting", "power": 200, "speed": 10}, 44.0, weight=.5, bend=35),
    loco("shunter_four", "Heavy shunter, four axles", {**HOOD, "length": 14.0, "pivots": 7.0, "power": 820, "pull": 201, "speed": 80}, 80.0, weight=2),
    # ---- diesel, the line
    loco("diesel_dutch", "Diesel for goods, four axles", {**HOOD, "length": 14.4, "pivots": 7.4, "body_cab": "rear", "power": 1180, "pull": 290, "speed": 120}, 80.0, "the Dutch goods work horse", weight=5),
    loco("diesel_hood", "Diesel, cab off the middle", {**HOOD, "length": 14.7, "pivots": 7.2, "power": 1500, "pull": 282, "speed": 100}, 90.0 - 4, "for goods, all over Europe", weight=6),
    loco("diesel_middle", "Diesel, cab in the middle", {**HOOD, "length": 17.0, "pivots": 8.6, "body_cab": "middle", "body_top": 4.31, "power": 1800, "pull": 291, "speed": 120}, 88.0, weight=2, bend=55),
    loco("diesel_two_cabs", "Diesel, two cabs", {**BOX, "length": 17.4, "pivots": 8.9, "gear": "diesel", "body_across": 3.08, "body_top": 4.22, "head": "loco_flat", "tail": "loco_flat", "below": ("fuel_tank",), "roof": ("cooler",), "power": 2240,
                                                 "pull": 282, "speed": 120}, 88.0, weight=2),
    loco("diesel_six", "Diesel, six axles, two cabs", {"body": "loco_low", "length": 21.35, "pivots": 13.14, "gear": "six", "body_across": 2.64, "body_top": 3.905, "head": "loco_low", "tail": "loco_low", "front": "screw_wide", "rear": "screw_wide", "below": (["battery", {"long": 1.4}], ["fuel_tank", {"long": 4.5, "deep": .72}], ["battery", {"long": 1.3}]),
                                                       "power": 2420, "pull": 409, "speed": 120}, 130.0, "heavy goods; low enough for Britain", weight=5),
    loco("diesel_fast", "Diesel for passengers and goods", {**BOX, "length": 19.275, "pivots": 10.36, "gear": "diesel", "body_across": 2.87, "below": ("fuel_tank",), "roof": ("cooler", "cooler"), "power": 2000, "pull": 235, "speed": 140}, 80.0, weight=2),
    # ---- electric
    loco("electric", "Electric, four axles", {**WIRE, "length": 18.98, "pivots": 9.5, "body_across": 2.90, "body_top": 3.86, "roof": (["pantograph", {"size": "large"}], ["gear_box", {"long": 7.2}], ["pantograph", {"size": "large"}]), "below": (["battery", {"long": 1.6}], ["converter", {"long": 2.4}]), "power": 6400, "pull": 300, "speed": 200}, 88.0, "goods and passengers, the most common new one", weight=9, bend=150),
    loco("electric_second", "Electric, four axles, flat cab", {**WIRE, "length": 18.9, "pivots": 10.4, "head": "loco_flat", "tail": "loco_flat", "body_across": 2.98, "body_top": 3.86, "roof": ("pantograph", "pantograph", "gear_box", "pantograph", "pantograph"),
                                                               "power": 5600, "pull": 300, "speed": 160}, 85.0, "four pantographs, one for each country's wire", weight=7),
    loco("electric_six", "Electric, six axles, 1970s", {"body": "loco_seventy", "front_on": ("rail_blades",), "rear_on": ("rail_blades",), "front": "screw_wide", "rear": "screw_wide", "length": 19.49, "pivots": 9.21, "gear": "six_large", "head": "loco_seventy", "tail": "loco_seventy",
                                                        "body_across": 3.11, "body_top": 3.93, "roof": (["pantograph", {"size": "large"}], ["gear_box", {"long": 7.6}], ["pantograph", {"size": "large"}]), "power": 6290, "pull": 395, "speed": 120}, 118.0,
         "heavy goods", weight=1, bend=140),
    loco("electric_nose", "Electric, sloping nose, 1980s", {**WIRE, "length": 17.6, "pivots": 9.0, "body_top": 3.8, "power": 4600, "pull": 294, "speed": 160}, 83.0, weight=1),
    # ---- two sources
    loco("dual_six", "Electric and diesel, six axles", {**WIRE, "length": 23.0, "pivots": 14.4, "gear": "six", "body_top": 3.9, "below": ("fuel_tank",), "power": 7000, "pull": 500, "speed": 120}, 126.0, "also where there is no wire", weight=2),
    loco("dual_four", "Electric and diesel, four axles", {**WIRE, "length": 19.975, "pivots": 10.5, "body_top": 3.86, "below": ("fuel_tank",), "power": 2400, "pull": 300, "speed": 160}, 88.0, weight=2),
    # ---- old ones, field railway
    loco("steam_goods", "Steam, for goods, 1942", {"body": "loco_steam", "length": 13.9, "gear_base": 6.6, "rear": "bar", "front": "screw", "speed": 80, "power": 1200, "pull": 200}, 84.0, "ten driving wheels; its tender is a vehicle of its own", weight=.4, bend=140),
    loco("field", "Field railway engine", {"body": "loco_cart", "length": 3.2, "power": 15, "speed": 15}, 3.0, "600 mm track: peat, clay, building sites", weight=.2, bend=10),
    # ---- United States
    loco("us_six", "American, six axles", {**HOOD, **AMERICA, "length": 20.98, "pivots": 13.26, "body_cab": "front", "body_top": 4.6, "gear": "us_six", "power": 2200, "pull": 400, "speed": 105}, 167.0, "a long hood with walkways outside", weight=1),
    loco("us_big", "American, six axles, modern", {**HOOD, **AMERICA, "length": 22.3, "pivots": 14.0, "body_cab": "front", "body_top": 4.72, "gear": "us_six", "power": 3300, "pull": 800, "speed": 120}, 193.0, weight=1),
    loco("us_four", "American, four axles", {**HOOD, **AMERICA, "length": 18.03, "pivots": 10.4, "body_cab": "front", "body_top": 4.6, "gear": "us_four", "power": 1500, "pull": 271, "speed": 105}, 113.0, weight=.6),
    loco("us_switcher", "American, yard engine", {**HOOD, **AMERICA, "length": 13.61, "pivots": 6.7, "body_cab": "end", "body_hood_high": .7, "body_top": 4.57, "gear": "us_four", "power": 1100, "speed": 95}, 112.0, weight=.6),
)
