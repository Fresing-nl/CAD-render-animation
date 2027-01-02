"""Sailing dinghy, 4.2 m (task 0892f): ``ship_parts/boat_sports.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_sports import DINGHY

DESIGN = start(Type(
    "sailing_dinghy", "Sailing dinghy", "small", (3.4, 5, 4.2), ((3.4, 1.36, 0.41, 0.125), DINGHY.size, (5, 1.75, 0.53, 0.16)),
    usual={"hull": "dinghy_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"dinghy_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}}, sets={},
    slim=(2.2, 3.4), flat=(8, 13), free=0.45, vessel="RIB", knots=5, weight=2, scheme="RED", whole=(60000, 24000, 3000),
    about="One mast, one sail, one sailor sitting out."))
