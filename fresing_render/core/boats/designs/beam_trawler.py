"""Beam trawler, 26.4 m (task 0892f): ``ship_parts/boat_fishing.py``."""
from ..ship_frame import Type, start
from ..ship_parts._craft import front
from ..ship_parts.boat_fishing import TRAWLER

DESIGN = start(Type(
    "beam_trawler", "Beam trawler", "small", (24, 31, 26.4), ((24, 6.85, 3.45, 2.60), TRAWLER.size, (31, 7.9, 3.95, 2.98)),
    usual={"hull": "trawler_hull", "house": "trawler_house", "house_front": front(TRAWLER, 21.4), "funnel": "none", "deck": "none", "drive": "craft_screws", "drive_ring": "nozzle", "drive_shaft": 3.0, "load": "none", "cranes": ()},
    often={"hull": {"trawler_hull": 1}, "house": {"trawler_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"craft_screws": 1}, "load": {"none": 1}}, sets={},
    slim=(3.2, 4.3), flat=(2.2, 3.1), free=.12, vessel="MULTICAT", knots=11, weight=2, scheme="SKY_BLUE", whole=(200000, 80000, 8000),
    about="She fishes for sole and plaice: two booms that swing out, a beam with its net on each."))
