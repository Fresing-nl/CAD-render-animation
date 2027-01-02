"""Jack-up ship, 61 m (task 0892e): ``ship_parts/jackups.py``."""
from ..ship_frame import Type, start
from ..ship_parts.jackups import JackShip

SIZES = ((61.0, 36.0, 6.0, 3.60), (81.0, 41.0, 7.0, 4.40))
DESIGN = start(Type(
    "jackup_ship", "Jack-up ship", "offshore", (58, 82, 61.0), SIZES,
    usual={"hull": "jackup_ship_hull", "house": "jackup_house", "house_front": lambda L: JackShip(L, 36, 6, 3.6).front, "funnel": "none", "deck": "none", "drive": "jackup_thrusters", "load": "none", "cranes": ()},
    often={"hull": {"jackup_ship_hull": 1}, "house": {"jackup_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"jackup_thrusters": 1}, "load": {"none": 1}},
    slim=(1.6, 2.15), flat=(7.5, 13), free=.3, vessel="JACKUP", knots=8, weight=1, offered=True, scheme="BLUE", whole=(200000, 80000, 8000),
    about="She sails to a wind farm by herself, stands on her four legs there and houses the people who work on it."))
