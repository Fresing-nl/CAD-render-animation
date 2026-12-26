"""Small open boat, 5.4 m (task 0892f): ``ship_parts/boat_open_boats.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_open_boats import OPEN

DESIGN = start(Type(
    "open_boat", "Small open boat with an outboard", "small", (4.4, 7, 5.4), ((4.4, 1.8, 0.7, 0.24), OPEN.size, (7, 2.45, 0.95, 0.34)),
    usual={"hull": "open_boat_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"open_boat_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}}, sets={},
    slim=(2.0, 3.4), flat=(5.5, 9.5), free=0.45, vessel="RIB", knots=22, weight=2, scheme="ORANGE", whole=(100000, 40000, 4000),
    about="For every small job near the shore: a tiller or a console, room for crates."))
