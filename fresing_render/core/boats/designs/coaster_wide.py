"""Coaster, wide, 86.6 m (task 0892e): ``ship_parts/coasters.py``."""
from ..ship_frame import Type, start
from ..ship_parts.coasters import Wide

SIZES = ((86.6, 15.2, 8.75, 6.55), (98.8, 15.2, 8.75, 6.55), (110.5, 15.2, 8.75, 6.55))
DESIGN = start(Type(
    "coaster_wide", "Coaster, wide", "cargo", (84, 112, 86.6), SIZES,
    usual={"hull": "coaster_wide_hull", "house": "coaster_wide_house", "house_front": lambda L: Wide(L, *SIZES[1][1:]).front, "funnel": "none", "deck": "none", "drive": "coaster_screw", "drive_ring": "ring", "load": "none"},
    often={"hull": {"coaster_wide_hull": 1}, "house": {"coaster_wide_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"coaster_screw": 1}, "load": {"none": 1}},
    slim=(5.4, 7.6), flat=(2.0, 2.7), free=0.15, vessel="PSV", knots=11.0, weight=2, offered=True, scheme="BLUE", whole=(200000, 80000, 8000),
    about="Broad and high-sided with an upright bow: carries more in the same length of quay."))
