"""Multicat, 19 m (task 0892d): ``ship_parts/multicat.py``."""
from ..ship_frame import Type, start
from ..ship_parts.multicat import Cat

SIZES = ((10.9, 4.14, 1.85, 1.10), (19.05, 8.0, 2.75, 1.72), (27.3, 12.45, 3.90, 2.60))
PORT, STARBOARD = ["work_crane", {"stand": "port"}], ["work_crane", {"stand": "starboard"}]
DESIGN = start(Type(
    "multicat", "Multicat", "workcraft", (10.5, 29, 19.05), SIZES,
    usual={"hull": "multicat_hull", "house": "multicat_house", "house_front": lambda L: Cat(L, 8.0, 2.75, 1.7).front, "funnel": "none", "deck": "none", "drive": "harbour_screws", "drive_count": 2, "load": "none", "cranes": (PORT,)},
    often={"hull": {"multicat_hull": 1}, "house": {"multicat_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"harbour_screws": 1}, "load": {"none": 1}}, sets={"cranes": (((), .5), ((PORT,), 3), ((PORT, STARBOARD), 1))},
    slim=(2.1, 2.9), flat=(3.4, 5.2), free=.30, vessel="MULTICAT", knots=8, weight=2, offered=True, scheme="RED", whole=(200000, 80000, 8000),
    about="A floating work deck: cranes, a winch, a bow roller, planks to put anything on."))
