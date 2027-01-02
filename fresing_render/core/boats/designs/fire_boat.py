"""Fire boat, 22 m (task 0892f): ``ship_parts/boat_river.py``."""
from ..ship_frame import Type, start
from ..ship_parts._craft import front
from ..ship_parts.boat_river import FIRE

DESIGN = start(Type(
    "fire_boat", "Fire boat with four monitors", "small", (18, 32, 22.0), ((18, 5.7, 2.45, 1.30), FIRE.size, (32, 8.2, 3.5, 2.0)),
    usual={"hull": "fire_boat_hull", "house": "fire_boat_house", "house_front": front(FIRE, 15.2), "funnel": "none", "deck": "none", "drive": "craft_screws", "drive_count": 2, "drive_shaft": 4.5, "load": "none", "cranes": ()},
    often={"hull": {"fire_boat_hull": 1}, "house": {"fire_boat_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"craft_screws": 1}, "load": {"none": 1}}, sets={},
    slim=(3.0, 4.6), flat=(3.2, 5.2), free=.25, vessel="RIB", knots=16, weight=2, scheme="RED", whole=(200000, 80000, 8000),
    about="Four water cannons that turn and tip, hose outlets aft, a wheelhouse with glass all round."))
