"""Line boat, 10 m (task 0892d): ``ship_parts/line_boat.py``."""
from ..ship_frame import Type, start
from ..ship_parts.line_boat import Line

SIZES = ((8.4, 3.0, 1.55, 1.05), (10.5, 3.6, 1.85, 1.25), (12.6, 4.1, 2.10, 1.42))
DESIGN = start(Type(
    "line_boat", "Line boat, steel", "workcraft", (8, 13.5, 10.5), SIZES,
    usual={"hull": "line_boat_hull", "house": "line_boat_house", "house_front": lambda L: Line(L, 3.6, 1.8, 1.2).front, "funnel": "none", "deck": "none", "drive": "harbour_screws", "load": "none", "cranes": ()},
    often={"hull": {"line_boat_hull": 1}, "house": {"line_boat_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"harbour_screws": 1}, "load": {"none": 1}},
    slim=(2.5, 3.4), flat=(2.4, 3.4), free=.26, vessel="TUG", knots=9, weight=2, offered=True, scheme="ORANGE", whole=(200000, 80000, 8000),
    about="Takes a big ship's lines to the bollards: a soft nose, a towing hook, hoops that keep the rope off her screw."))
