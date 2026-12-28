"""Ship on legs that puts up wind turbines (task 0890a a first plain one, 0890e1 the look); her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

BIG = ["leg_crane", {"stand": "starboard"}]
DESIGN = start(Type(
    "wind_installer", "Wind turbine installer", "offshore", (80, 175, 140), ((90, 34, 7.2, 4.8), (132, 39, 9, 5.8), (147, 50, 11, 6.5), (162, 60, 14.6, 7)),
    usual={"hull": "work", "hull_bow": "bulb", "hull_stern": "slope", "hull_full": .84, "hull_middle": .7, "hull_tunnels": 3, "hull_fore": lambda L: .285 * L, "hull_fore_high": lambda L: 3.0, "house": "work_house", "house_at": "fore", "house_floors": lambda L: 5 if L < 110 else 6 if L < 150 else 7,
           "funnel": "none", "deck": "laydown", "load": "none", "drive": "thrusters", "drive_count": 4, "stands": ["work_legs", ["work_kit", {"side": "port", "mix": "1"}], ["work_kit", {"side": "starboard", "mix": "2"}]], "cranes": [BIG, ["knuckle_crane", {"stand": "port"}]], "ends": ["work_winches"], "top": ["work_mast"]},
    often={"hull": {"work": 1}, "house": {"work_house": 1}, "house_at": {"fore": 1}, "deck": {"laydown": 1}, "load": {"none": 2, "turbines": 3, "foundations": 3}, "drive": {"thrusters": 1}, "funnel": {"none": 1}},
    sets={"stands": (([["work_legs", {"count": "4"}]], 3), ([["work_legs", {"kind": "lattice"}]], 2), ([["work_legs", {"count": "6"}]], .5)), "cranes": (([BIG], 3), ([["leg_crane", {"stand": "port"}]], 1)), "ends": ((["work_winches"], 1),), "top": ((["work_mast"], 1),)},
    version=2, slim=(2.3, 3.6), flat=(5, 10.5), free=.3, vessel="JACKUP", knots=9, scheme="BLUE", about="She stands on the sea bed on her own legs while her crane puts up a turbine."))
