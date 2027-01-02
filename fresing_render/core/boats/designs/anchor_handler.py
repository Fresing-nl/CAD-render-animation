"""Anchor handler, 66 m (task 0892e): ``ship_parts/supply.py``, ``supply_house.py``."""
from ..ship_frame import Type, start
from ..ship_parts.supply import Handler

SIZES = ((61.3, 14.6, 6.20, 4.80), (66.0, 16.4, 6.80, 5.20), (74.1, 19.0, 8.00, 6.40))
DESIGN = start(Type(
    "anchor_handler", "Anchor handler", "offshore", (60, 77, 66.0), SIZES,
    usual={"hull": "handler_hull", "house": "handler_bridge", "house_front": lambda L: Handler(L, 16, 7, 5).front, "funnel": "none", "deck": "none", "drive": "harbour_screws", "drive_count": 2, "load": "none", "cranes": ()},
    often={"hull": {"handler_hull": 1}, "house": {"handler_bridge": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"harbour_screws": 1}, "load": {"none": 1}},
    slim=(3.7, 4.5), flat=(2.7, 3.5), free=.14, vessel="PSV", knots=14, weight=2, offered=True, scheme="RED", whole=(200000, 80000, 8000),
    about="Tows platforms and lays out their anchors: a big winch under the house, a roller in the open stern."))
