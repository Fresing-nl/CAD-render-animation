"""River ferry, 24 m without her flaps (task 0892f): ``ship_parts/boat_river.py``."""
from ..ship_frame import Type, start
from ..ship_parts._craft import front
from ..ship_parts.boat_river import FERRY

DESIGN = start(Type(
    "river_ferry", "River ferry with two flaps", "small", (19, 40, 24.0), ((19, 9.0, 1.55, .66), FERRY.size, (40, 11.5, 2.0, .95)),
    usual={"hull": "river_ferry_hull", "house": "river_ferry_house", "house_front": front(FERRY, 14.6), "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"river_ferry_hull": 1}, "house": {"river_ferry_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}}, sets={},
    slim=(1.9, 4.0), flat=(8, 14), free=.35, vessel="RIB", knots=6, weight=2, scheme="GREEN", whole=(200000, 80000, 8000),
    about="Cars drive on at one end and off at the other; the wheelhouse stands over the engine house at her side."))
