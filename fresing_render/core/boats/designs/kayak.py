"""Kayak, 4.3 m (task 0892f): ``ship_parts/boat_sports.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_sports import KAYAK

DESIGN = start(Type(
    "kayak", "Kayak", "small", (3.2, 5.2, 4.3), ((3.2, 0.66, 0.3, 0.12), KAYAK.size, (5.2, 0.56, 0.32, 0.12)),
    usual={"hull": "kayak_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"kayak_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}}, sets={},
    slim=(4.0, 9.8), flat=(3.8, 6.5), free=0.35, vessel="RIB", knots=3, weight=2, scheme="RED", whole=(50000, 20000, 2500),
    about="A closed deck, a spray skirt, a paddle with two blades."))
