"""Coaster, low, 88.77 m (task 0892e): ``ship_parts/coasters.py``."""
from ..ship_frame import Type, start
from ..ship_parts.coasters import Low

SIZES = ((78.0, 10.6, 5.0, 3.95), (88.77, 11.3, 5.4, 4.35), (101.0, 11.95, 5.75, 4.6))
DESIGN = start(Type(
    "coaster_low", "Coaster, low", "cargo", (76, 102, 88.77), SIZES,
    usual={"hull": "coaster_low_hull", "house": "coaster_low_house", "house_front": lambda L: Low(L, *SIZES[1][1:]).front, "funnel": "none", "deck": "none", "drive": "coaster_screw", "drive_ring": "open", "load": "none"},
    often={"hull": {"coaster_low_hull": 1}, "house": {"coaster_low_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"coaster_screw": 1}, "load": {"none": 1}},
    slim=(6.9, 9.0), flat=(2.2, 3.1), free=0.12, vessel="PSV", knots=10.6, weight=2, offered=True, scheme="BLUE", whole=(200000, 80000, 8000),
    about="Goes up rivers and over sea: a low side, one long hold with a gantry over its hatches, a bridge that comes down and masts that lie flat."))
