"""Coaster, box, 89.75 m (task 0892e): ``ship_parts/coasters.py``."""
from ..ship_frame import Type, start
from ..ship_parts.coasters import Straight

SIZES = ((80.0, 11.6, 6.55, 5.1), (89.75, 12.5, 7.0, 5.48), (100.0, 13.4, 7.45, 5.8))
DESIGN = start(Type(
    "coaster_box", "Coaster, box", "cargo", (78, 102, 89.75), SIZES,
    usual={"hull": "coaster_box_hull", "house": "coaster_box_house", "house_front": lambda L: Straight(L, *SIZES[1][1:]).front, "funnel": "none", "deck": "none", "drive": "coaster_screw", "drive_ring": "open", "load": "none"},
    often={"hull": {"coaster_box_hull": 1}, "house": {"coaster_box_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"coaster_screw": 1}, "load": {"none": 1}},
    slim=(6.4, 8.0), flat=(2.0, 2.7), free=0.13, vessel="PSV", knots=11.8, weight=2, offered=True, scheme="GREEN", whole=(200000, 80000, 8000),
    about="One long hold like a box, a gantry that lifts its hatches, the house aft."))
