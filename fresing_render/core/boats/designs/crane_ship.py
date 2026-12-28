"""Ship with one very big crane (task 0890a a first plain one, 0890e1 the look); her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

BIG = ["great_crane", {"stand": "starboard"}]
KIT = [["work_kit", {"side": "port", "mix": "2"}], ["work_kit", {"side": "starboard", "mix": "3"}]]
DESIGN = start(Type(
    "crane_ship", "Crane ship", "offshore", (110, 230, 180), ((126, 30, 9.5, 6.2), (183, 47, 18.2, 11), (211, 46, 17, 10.5), (216.3, 49, 16.8, 11)),
    usual={"hull": "work", "hull_bow": "bulb", "hull_stern": "slope", "hull_full": .74, "hull_tunnels": 3, "hull_fore": lambda L: .26 * L, "hull_fore_high": lambda L: 3.2 if L < 150 else 4.6, "house": "work_house", "house_at": "fore", "house_floors": lambda L: 6 if L < 150 else 7 if L < 200 else 8,
           "funnel": "none", "deck": "laydown", "load": "none", "drive": "azimuths", "drive_count": 4, "stands": KIT, "cranes": [BIG, ["knuckle_crane", {"stand": "port"}]], "ends": ["work_winches"], "top": ["work_mast"]},
    often={"hull": {"work": 1}, "house": {"work_house": 1}, "house_at": {"fore": 1}, "deck": {"laydown": 1}, "load": {"none": 2, "foundations": 2, "turbines": 1}, "drive": {"azimuths": 1}, "funnel": {"none": 1}},
    sets={"stands": ((KIT, 1), (KIT[:1], 1)), "cranes": (([BIG, ["knuckle_crane", {"stand": "port"}]], 3), ([["great_crane", {"stand": "starboard", "foot": "crane"}]], 1), ([["tub_crane", {"stand": "starboard"}]], 1)), "ends": ((["work_winches"], 1),), "top": ((["work_mast"], 1),)},
    version=2, slim=(3.6, 5.4), flat=(3.2, 5.4), free=.25, vessel="CLV", knots=13, scheme="BLACK", about="One hull, a broad deck and a crane that lifts thousands of tonnes."))
