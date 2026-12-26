"""Sailing yacht, 12.3 m (task 0892f): ``ship_parts/boat_yachts.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_yachts import SAILING_YACHT

DESIGN = start(Type(
    "sailing_yacht", "Sailing yacht", "small", (10, 14.5, 12.3), ((10, 3.45, 2.75, 1.70), SAILING_YACHT.size, (14.5, 4.55, 3.45, 2.15)),
    usual={"hull": "sailing_yacht_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "craft_screws", "drive_shaft": 4.0, "load": "none", "cranes": ()},
    often={"hull": {"sailing_yacht_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"craft_screws": 1}, "load": {"none": 1}}, sets={},
    slim=(2.6, 3.6), flat=(1.8, 2.6), free=.30, vessel="RIB", knots=7, weight=2, scheme="WHITE", whole=(200000, 80000, 8000),
    about="A sloop with a fin keel: the sails set or put away, teak on deck, a wheel aft."))
