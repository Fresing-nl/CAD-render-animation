"""Work pontoon with two spuds, 30 m (task 0892d): ``ship_parts/barges.py``."""
from ..ship_frame import Type, start
from ..ship_parts.barges import Pontoon

SIZES = ((18.0, 7.6, 1.85, .80), (30.0, 11.2, 2.50, 1.15), (44.0, 15.0, 3.10, 1.45))
DESIGN = start(Type(
    "work_pontoon", "Work pontoon with spuds", "workcraft", (16, 46, 30.0), SIZES,
    usual={"hull": "pontoon_hull", "house": "site_cabin", "house_front": lambda L: Pontoon(L, 11, 2.5, 1.1).front, "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"pontoon_hull": 1}, "house": {"site_cabin": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}},
    slim=(2.1, 3.3), flat=(7.8, 12), free=.2, vessel="BARGE", knots=5, weight=2, offered=True, scheme="BLACK", whole=(200000, 80000, 8000),
    about="A flat deck that stands fast on two legs: for building a quay, driving piles, carrying stone."))
