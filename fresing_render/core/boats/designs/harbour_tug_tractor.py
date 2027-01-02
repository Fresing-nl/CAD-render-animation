"""Tractor tug, 25 m (task 0892d): ``ship_parts/tug_tractor.py``."""
from ..ship_frame import Type, start
from ..ship_parts.tug_tractor import Tractor

SIZES = ((24.7, 13.1, 4.95, 3.40), (29.7, 11.5, 4.6, 3.35), (34.6, 12.8, 5.3, 3.8))
DESIGN = start(Type(
    "harbour_tug_tractor", "Tractor tug", "tug", (23, 35, 24.7), SIZES,
    usual={"hull": "tug_tractor_hull", "house": "tug_tractor_house", "house_front": lambda L: Tractor(L, 12, 5, 3.4).front, "funnel": "none", "deck": "none", "drive": "tug_pods", "load": "none", "cranes": ()},
    often={"hull": {"tug_tractor_hull": 1}, "house": {"tug_tractor_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"tug_pods": 1}, "load": {"none": 1}},
    slim=(1.75, 2.9), flat=(3.0, 4.3), free=.24, vessel="TUG", knots=12, weight=2, offered=True, scheme="GREEN", whole=(200000, 80000, 8000),
    about="Her two drives stand ahead of the middle and pull her; she tows and pushes with her stern."))
