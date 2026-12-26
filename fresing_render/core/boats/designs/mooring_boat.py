"""Mooring boat, 10 m (task 0892d): ``ship_parts/mooring_boat.py``."""
from ..ship_frame import Type, start
from ..ship_parts.mooring_boat import Open

SIZES = ((6.7, 2.49, .50, .34), (8.4, 2.90, .64, .47), (10.4, 3.30, .77, .60))
DESIGN = start(Type(
    "mooring_boat", "Mooring boat, open", "workcraft", (6.4, 11, 10.4), SIZES,
    usual={"hull": "mooring_hull", "house": "mooring_console", "house_front": lambda L: Open(L, 3, .7, .5).front, "funnel": "none", "deck": "none", "drive": "outboards", "load": "none", "cranes": ()},
    often={"hull": {"mooring_hull": 1}, "house": {"mooring_console": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"outboards": 1}, "load": {"none": 1}},
    slim=(2.4, 3.6), flat=(4.6, 7.8), free=.18, vessel="PILOT", knots=25, weight=2, offered=True, scheme="BLACK", whole=(200000, 80000, 8000),
    about="Small, quick, soft all round: brings a ship's lines ashore, people and tools about the harbour."))
