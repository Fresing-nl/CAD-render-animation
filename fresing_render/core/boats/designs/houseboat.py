"""Houseboat, 17 m (task 0892f): ``ship_parts/boat_river.py``."""
from ..ship_frame import Type, start
from ..ship_parts._craft import front
from ..ship_parts.boat_river import TUB

DESIGN = start(Type(
    "houseboat", "Houseboat", "small", (12, 25, 17.0), ((12, 5.0, 1.55, .92), TUB.size, (25, 6.4, 1.70, 1.05)),
    usual={"hull": "houseboat_hull", "house": "houseboat_house", "house_front": front(TUB, 15.6), "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"houseboat_hull": 1}, "house": {"houseboat_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}}, sets={},
    slim=(2.2, 4.4), flat=(4.6, 6.4), free=.30, vessel="RIB", knots=1, weight=2, scheme="BLACK", whole=(140000, 55000, 5500),
    about="A timber house on a concrete tub: a terrace with a table aft, solar panels on the roof, a gangway to the quay."))
