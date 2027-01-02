"""Sea tug, 26 m (task 0892d): ``ship_parts/tug_sea.py``."""
from ..ship_frame import Type, start
from ..ship_parts.tug_sea import Sea

SIZES = ((26.0, 10.2, 3.60, 2.60), (36.0, 12.5, 4.30, 3.10))
CRANE = ["work_crane", {"stand": "port", "big": 1.3}]
DESIGN = start(Type(
    "sea_tug", "Sea tug", "tug", (24, 38, 26.0), SIZES,
    usual={"hull": "tug_sea_hull", "house": "tug_sea_house", "house_front": lambda L: Sea(L, 10.2, 3.6, 2.6).front, "funnel": "none", "deck": "none", "drive": "harbour_screws", "drive_count": 2, "load": "none", "cranes": (CRANE,)},
    often={"hull": {"tug_sea_hull": 1}, "house": {"tug_sea_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"harbour_screws": 1}, "load": {"none": 1}}, sets={"cranes": (((), 1), ((CRANE,), 3))},
    slim=(2.4, 3.1), flat=(3.2, 4.4), free=.16, vessel="TUG", knots=11, weight=2, offered=True, scheme="BLUE", whole=(200000, 80000, 8000),
    about="Tows at sea and works in shallow water: low after deck with a winch, a crane and a roller in the stern."))
