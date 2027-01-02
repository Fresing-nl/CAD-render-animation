"""Motor yacht, 12.6 m (task 0892f): ``ship_parts/boat_yachts.py``."""
from ..ship_frame import Type, start
from ..ship_parts._craft import front
from ..ship_parts.boat_yachts import MOTOR_YACHT

DESIGN = start(Type(
    "motor_yacht", "Motor yacht with a flying bridge", "small", (11, 15.5, 12.6), ((11, 3.86, 2.15, .90), MOTOR_YACHT.size, (15.5, 4.85, 2.60, 1.12)),
    usual={"hull": "motor_yacht_hull", "house": "motor_yacht_house", "house_front": front(MOTOR_YACHT, 9.55), "funnel": "none", "deck": "none", "drive": "craft_screws", "drive_count": 2, "drive_shaft": 9.0, "load": "none", "cranes": ()},
    often={"hull": {"motor_yacht_hull": 1}, "house": {"motor_yacht_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"craft_screws": 1}, "load": {"none": 1}}, sets={},
    slim=(2.6, 3.6), flat=(3.4, 5.6), free=.35, vessel="RIB", knots=22, weight=2, scheme="WHITE", whole=(200000, 80000, 8000),
    about="A saloon behind raked glass, a flying bridge over it, teak in the cockpit."))
