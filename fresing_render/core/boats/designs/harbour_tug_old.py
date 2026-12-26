"""Old harbour tug with one screw, 15 m (task 0892d): ``ship_parts/tug_old.py``."""
from ..ship_frame import Type, start
from ..ship_parts.tug_old import Old

SIZES = ((14.6, 4.64, 2.46, 1.98), (19.0, 5.3, 2.90, 2.32), (24.8, 6.1, 3.35, 2.68))
DESIGN = start(Type(
    "harbour_tug_old", "Old harbour tug, one screw", "tug", (14, 25, 14.6), SIZES,
    usual={"hull": "tug_old_hull", "house": "tug_old_house", "house_front": lambda L: Old(L, 4.64, 2.1, 1.72).front, "funnel": "none", "deck": "none", "drive": "harbour_screws", "load": "none", "cranes": ()},
    often={"hull": {"tug_old_hull": 1}, "house": {"tug_old_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"harbour_screws": 1}, "load": {"none": 1}},
    slim=(2.8, 4.4), flat=(1.8, 3.4), free=.16, vessel="TUG", knots=8, weight=2, offered=True, scheme="BLUE", whole=(200000, 80000, 8000),
    about="Slim, with a low aft deck and a high bow: for barges on rivers and in small harbours."))
