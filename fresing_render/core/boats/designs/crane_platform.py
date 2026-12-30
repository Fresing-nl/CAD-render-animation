"""Crane vessel on two pontoons under water (task 0890c): one or two great cranes at the stern, the crew's house at the bow, a deck as large as a field; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

TWO = [["offshore_crane", {"stand": "starboard"}], ["offshore_crane", {"stand": "port"}], ["post_crane", {"stand": "port", "lifted": 62, "tower": "no"}]]         # (parked upright: beside the house there is no deck to lay its boom on)
ONE = [TWO[0], TWO[2]]
BOATS = [["boat_row", {"side": "port"}], ["boat_row", {"side": "starboard"}], ["rigging", {"side": "starboard"}]]
DESIGN = start(Type(
    "crane_platform", "Crane vessel on pontoons", "platform", (130, 225, 201.6), ((137, 81, 42, 11.5), (165, 86, 45, 11.8), (201.6, 88.4, 49.5, 12.2), (220, 102, 49.5, 12.4)),
    usual={"hull": "semi", "hull_columns": "8", "house": "semi_house", "house_at": "fore", "funnel": "none", "deck": "laydown", "load": "none", "drive": "thrusters", "drive_count": lambda L: 8 if L > 190 else 6,
           "cranes": TWO, "ends": ["bow_helideck"], "top": ["heavy_mast"], "stands": BOATS},
    often={"hull": {"semi": 1}, "house": {"semi_house": 1}, "house_at": {"fore": 1}, "deck": {"laydown": 1}, "load": {"none": 3, "jacket": 1, "supplies": 1, "block": 1}, "drive": {"thrusters": 1}, "funnel": {"none": 1}},
    sets={"cranes": ((TWO, 3), (ONE, 1)), "ends": ((["bow_helideck"], 1),), "top": ((["heavy_mast"], 1),), "stands": ((BOATS, 1),)}, sunk=((137, 23), (165, 25), (201.6, 27), (220, 30)), limits={"beam": (60, 110), "depth": (30, 56), "draught": (8, 34)},
    keeps=("hull", "house", "deck", "offshore_crane"), slim=(1.4, 2.6), flat=(2.6, 9.5), free=.30, vessel="JACKUP", knots=8, scheme="BLUE", version=2, whole=(500000, 80000, 8000), about="Two pontoons deep under the water carry columns and a deck as large as a field: waves hardly move her while she lifts."))
