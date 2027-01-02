"""Small floating crane, 30 m (task 0892d): ``ship_parts/barges.py``."""
from ..ship_frame import Type, start
from ..ship_parts.barges import Floating

SIZES = ((23.0, 8.6, 1.95, .95), (30.0, 11.4, 2.50, 1.25), (42.0, 16.0, 3.10, 1.65))
DESIGN = start(Type(
    "floating_crane_small", "Small floating crane", "workcraft", (21, 45, 30.0), SIZES,
    usual={"hull": "floating_crane_hull", "house": "crane_cabin", "house_front": lambda L: Floating(L, 11, 2.5, 1.2).front, "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"floating_crane_hull": 1}, "house": {"crane_cabin": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}},
    slim=(2.2, 3.1), flat=(7.2, 11), free=.2, vessel="BARGE", knots=5, weight=2, offered=True, scheme="BLUE", whole=(200000, 80000, 8000),
    about="A pontoon with a revolving crane: sets blocks and piles, lifts what a harbour needs lifted."))
