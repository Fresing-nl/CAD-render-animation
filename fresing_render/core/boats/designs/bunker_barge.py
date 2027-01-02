"""Bunker barge, 63 m (task 0892d): ``ship_parts/barges.py``."""
from ..ship_frame import Type, start
from ..ship_parts.barges import Bunker

SIZES = ((42.0, 11.0, 2.60, 1.40), (63.1, 16.5, 3.00, 1.55), (80.0, 19.0, 3.90, 2.20))
DESIGN = start(Type(
    "bunker_barge", "Bunker barge", "workcraft", (40, 84, 63.1), SIZES,
    usual={"hull": "bunker_hull", "house": "pump_cabin", "house_front": lambda L: Bunker(L, 16, 3, 1.5).front, "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"bunker_hull": 1}, "house": {"pump_cabin": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}},
    slim=(3.3, 4.6), flat=(7, 12.5), free=.2, vessel="BARGE", knots=5, weight=2, offered=True, scheme="RED", whole=(200000, 80000, 8000),
    about="Brings fuel to a ship alongside: tanks, red pipes, a hose on a small crane."))
