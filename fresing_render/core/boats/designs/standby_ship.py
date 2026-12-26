"""Standby ship, 48 m (task 0892e): ``ship_parts/standby.py``."""
from ..ship_frame import Type, start
from ..ship_parts.standby import Standby

SIZES = ((41.0, 10.2, 5.20, 4.00), (48.2, 11.0, 5.50, 4.25), (60.0, 13.4, 6.20, 4.80))
DESIGN = start(Type(
    "standby_ship", "Standby ship", "offshore", (40, 62, 48.2), SIZES,
    usual={"hull": "standby_hull", "house": "standby_house", "house_front": lambda L: Standby(L, 11, 5.5, 4.25).X(20.2), "funnel": "none", "deck": "none", "drive": "harbour_screws", "drive_count": 1, "load": "none", "cranes": ()},
    often={"hull": {"standby_hull": 1}, "house": {"standby_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"harbour_screws": 1}, "load": {"none": 1}},
    slim=(3.8, 4.8), flat=(2.2, 3.0), free=.14, vessel="PSV", knots=13, weight=2, offered=True, scheme="ORANGE", whole=(200000, 80000, 8000),
    about="Waits beside platforms and takes people out of the water: a low open side amidships, two rescue craft."))
