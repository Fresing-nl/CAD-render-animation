"""Real sorts of goods wagons as sets of choices (task 0905a). Every number: ``tasks/0905/REF-trains.md``, family 2."""
from __future__ import annotations

from ..train_frame import Start


def wagon(i, label, usual, tare, about="", **kw):
    return Start(i, label, kind="rail_wagon", usual=usual, tare=tare, about=about, **{"weight": 1, "colour": "RAL 8012", **kw})


CONTAINER = {"body": "containers"}
AMERICA = {"front": "knuckle", "rear": "knuckle", "gear": "us_goods"}
MODULES = (
    # ---- containers and trailers
    wagon("container_40", "Container wagon, 40 ft", {**CONTAINER, "length": 13.61, "pivots": 7.925, "loads": ("c40",)}, 17.5, weight=4, bend=75),
    wagon("container_60", "Container wagon, 60 ft", {**CONTAINER, "length": 19.74, "pivots": 14.2, "loads": ("c40", "c20")}, 20.0, "the most common one", weight=9, bend=75),
    wagon("container_80", "Container wagon, 80 ft, one frame", {**CONTAINER, "length": 25.94, "pivots": 19.3, "loads": ("c40", "c40")}, 21.5, weight=2, bend=75),
    wagon("container_80_half", "Container wagon, half of 80 ft", {**CONTAINER, "length": 13.195, "pivots": 10.425, "rear": "shared", "loads": ("c40",)}, 14.8, "two halves on three bogies", weight=0, bend=75),
    wagon("container_90_half", "Container wagon, half of 90 ft", {**CONTAINER, "length": 14.795, "pivots": 12.025, "rear": "shared", "loads": ("c45",)}, 16.6, "two halves on three bogies", weight=0, bend=75),
    wagon("pocket", "Pocket wagon for a trailer", {"body": "pocket", "length": 20.0, "pivots": 14.2, "body_sunk": 10.4}, 21.0, "a trailer's wheels stand 270 mm above the rail", weight=2),
    wagon("pocket_half", "Pocket wagon, half of a double one", {"body": "pocket", "length": 17.1, "pivots": 14.2, "rear": "shared", "body_sunk": 10.4}, 19.0, weight=0),
    # ---- flat, steel
    wagon("flat_stakes", "Flat wagon with stakes", {"body": "flat", "length": 22.35, "pivots": 17.0, "body_stakes": "up", "loads": ("pipes",)}, 24.0, weight=5),
    wagon("timber", "Timber wagon", {"body": "flat", "length": 20.77, "pivots": 15.23, "body_bed": 1.27, "body_stakes": "up", "body_stake_high": 2.3, "body_ends": "yes", "loads": ("logs", "logs", "logs", "logs")}, 22.0, weight=3),
    wagon("flat_six", "Heavy flat wagon, six axles", {"body": "flat", "length": 16.4, "pivots": 9.15, "gear": "goods_three", "body_bed": 1.3, "loads": ("machine",)}, 29.4, "plates, machines, up to 101 t", weight=2),
    wagon("coils", "Coil wagon with hoods", {"body": "coils", "length": 12.04, "pivots": 7.0}, 22.0, weight=4),
    # ---- closed
    wagon("sliding_four", "Sliding wall wagon, four axles", {"body": "closed", "length": 23.9, "pivots": 18.7}, 28.0, weight=5),
    wagon("sliding_two", "Sliding wall wagon, two axles", {"body": "closed", "length": 15.5, "pivots": 9.0, "gear": "single", "body_top": 4.2}, 15.4, weight=4),
    wagon("box_two", "Box wagon, two axles", {"body": "closed", "length": 14.02, "pivots": 8.0, "gear": "single", "body_door": "one", "body_roof": "round", "body_top": 4.1}, 14.5, weight=2),
    wagon("box_short", "Box wagon, short, two axles", {"body": "closed", "length": 10.58, "pivots": 6.0, "gear": "single", "body_door": "one", "body_roof": "round", "body_top": 3.9}, 12.5, "the old standard one", weight=1),
    wagon("box_four", "Box wagon, four axles", {"body": "closed", "length": 16.52, "pivots": 11.48, "body_door": "one", "body_roof": "round"}, 23.5, weight=1),
    # ---- open, hoppers
    wagon("open", "Open wagon", {"body": "open", "length": 14.04, "pivots": 9.0}, 21.6, "scrap, coal, sand", weight=6),
    wagon("open_large", "Open wagon, larger", {"body": "open", "length": 15.74, "pivots": 10.7, "body_top": 3.35}, 24.0, weight=3),
    wagon("hopper", "Hopper for coal and ore", {"body": "hopper", "length": 12.54, "pivots": 7.5}, 24.5, "empties itself at both sides in one go", weight=5),
    wagon("hopper_ballast", "Ballast hopper", {"body": "hopper", "length": 12.68, "pivots": 7.64, "body_top": 3.4}, 21.0, weight=2),
    wagon("hopper_grain", "Grain hopper", {"body": "hopper", "length": 14.8, "pivots": 9.8, "body_cover": "roof", "body_top": 4.295}, 20.0, weight=3, bend=75),
    wagon("tipping", "Self-tipping wagon", {"body": "tipping", "length": 12.54, "pivots": 7.5}, 28.5, "two tubs tip 45 degrees", weight=2),
    wagon("silo", "Cement silo wagon", {"body": "silo", "length": 16.24, "pivots": 11.2}, 17.3, weight=3),
    # ---- tanks
    wagon("tank", "Tank wagon, oil and chemicals", {"body": "tank", "length": 17.0, "pivots": 11.46}, 24.0, weight=6, bend=75),
    wagon("tank_gas", "Tank wagon, gas under pressure", {"body": "tank", "length": 18.0, "pivots": 12.0, "body_tank": 3.11, "body_top": 4.6, "body_band": "yes", "body_shield": "yes", "body_inside": "gas", "body_walk": "none", "body_skin": "bare", "load": 50}, 33.0, weight=3, bend=75),
    # ---- cars, heavy things
    wagon("cars_half", "Car carrier, one half", {"body": "cars", "length": 15.5, "pivots": 10.0, "rear": "bar"}, 16.3, "two halves, two decks", weight=0),
    wagon("well_eight", "Low bed wagon, eight axles", {"body": "well", "length": 24.78, "pivots": 17.2, "loads": ("machine",)}, 42.0, "a bed 8.5 m long, 700 mm above the rail", weight=1),
    wagon("well_twelve", "Low bed wagon, twelve axles", {"body": "well", "length": 31.44, "pivots": 19.1, "gear": "goods_three", "body_sunk": 8.0, "loads": ("machine",)}, 84.0, weight=.4),
    wagon("heavy_half", "Half of a twenty-axle wagon", {"body": "half", "length": 15.9, "gear": "goods_five"}, 41.5, "the load hangs between two of them", weight=0),
    wagon("heavy_load", "Load that hangs between two halves", {"body": "hung", "length": 9.0}, 0.0, "a transformer: it is the bridge", weight=0),
    # ---- behind a steam engine, field railway
    wagon("tender", "Tender", {"body": "tender", "length": 9.075, "pivots": 4.1, "front": "bar"}, 26.0, "water and coal behind a steam engine", weight=0),
    wagon("field_tub", "Tipping tub, field railway", {"body": "tub", "length": 1.9}, .7, "600 mm track", weight=.2, bend=8),
    # ---- United States
    wagon("us_well", "American well wagon, containers two high", {**AMERICA, "body": "containers", "length": 21.6, "pivots": 17.4, "body_bed": 1.2, "body_top": 1.2, "loads": ("c40",)}, 22.0, "plain: the well itself comes with 0905b", weight=.6),
    wagon("us_hopper", "American covered hopper", {**AMERICA, "body": "hopper", "length": 18.3, "pivots": 13.5, "body_cover": "roof", "body_top": 4.7, "body_across": 3.2}, 29.0, weight=1),
    wagon("us_tank", "American tank wagon", {**AMERICA, "body": "tank", "length": 18.0, "pivots": 13.0, "body_tank": 3.0, "body_top": 4.6, "body_walk": "side", "body_skin": "bare", "body_inside": "alcohol"}, 33.0, weight=.8),
)
