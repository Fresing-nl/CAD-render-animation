"""Fishing cutter, 26 m (task 0892f): ``ship_parts/boat_fishing.py``."""
from ..ship_frame import Type, start
from ..ship_parts._craft import front
from ..ship_parts.boat_fishing import CUTTER

DESIGN = start(Type(
    "fishing_cutter", "Cutter with net drums", "small", (23, 30, 26.1), ((23, 6.8, 3.45, 2.60), CUTTER.size, (30, 7.8, 3.95, 2.98)),
    usual={"hull": "cutter_hull", "house": "cutter_house", "house_front": front(CUTTER, 20.2), "funnel": "none", "deck": "none", "drive": "craft_screws", "drive_ring": "nozzle", "drive_shaft": 3.0, "load": "none", "cranes": ()},
    often={"hull": {"cutter_hull": 1}, "house": {"cutter_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"craft_screws": 1}, "load": {"none": 1}}, sets={},
    slim=(3.2, 4.3), flat=(2.2, 3.1), free=.12, vessel="MULTICAT", knots=11, weight=2, scheme="RED", whole=(200000, 80000, 8000),
    about="Two net drums and the trawl doors at her stern; she tows one or two nets behind her."))
