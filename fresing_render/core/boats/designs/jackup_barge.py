"""Jack-up barge, 50 m (task 0892e): ``ship_parts/jackups.py``."""
from ..ship_frame import Type, start
from ..ship_parts.jackups import JackBarge

SIZES = ((27.0, 17.1, 2.44, 1.45), (50.0, 24.0, 4.30, 2.40), (60.0, 32.0, 4.30, 2.40))
DESIGN = start(Type(
    "jackup_barge", "Jack-up barge", "offshore", (27, 62, 50.0), SIZES,
    usual={"hull": "jackup_barge_hull", "house": "jackup_cabins", "house_front": lambda L: JackBarge(L, 24, 4.3, 2.4).front, "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"jackup_barge_hull": 1}, "house": {"jackup_cabins": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}},
    slim=(1.45, 2.3), flat=(8, 15), free=.3, vessel="JACKUP", knots=4, weight=1, offered=True, scheme="RED", whole=(200000, 80000, 8000),
    about="She is towed to the spot, puts her legs on the sea bed and climbs out of the water: a still floor to work from."))
