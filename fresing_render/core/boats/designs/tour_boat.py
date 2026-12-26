"""Canal and tour boat, 18.2 m (task 0892f): ``ship_parts/boat_river.py``."""
from ..ship_frame import Type, start
from ..ship_parts._craft import front
from ..ship_parts.boat_river import TOUR

DESIGN = start(Type(
    "tour_boat", "Canal and tour boat", "small", (14, 27, 18.2), ((14, 4.12, 1.45, .70), TOUR.size, (27, 5.2, 1.80, .94)),
    usual={"hull": "tour_hull", "house": "tour_house", "house_front": front(TOUR, 15.45), "funnel": "none", "deck": "none", "drive": "craft_screws", "drive_shaft": 3.0, "load": "none", "cranes": ()},
    often={"hull": {"tour_hull": 1}, "house": {"tour_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"craft_screws": 1}, "load": {"none": 1}}, sets={},
    slim=(3.2, 5.6), flat=(4.0, 7.0), free=.30, vessel="RIB", knots=6, weight=2, scheme="BLUE", whole=(200000, 80000, 8000),
    about="Low enough for old bridges: rows of tables under a long roof of glass, an open deck aft."))
