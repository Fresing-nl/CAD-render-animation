"""Jet craft, 3.3 m (task 0892f): ``ship_parts/boat_sports.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_sports import JET

DESIGN = start(Type(
    "jet_craft", "Jet craft", "small", (2.8, 3.8, 3.3), ((2.8, 1.15, 0.55, 0.27), JET.size, (3.8, 1.3, 0.64, 0.31)),
    usual={"hull": "jet_craft_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"jet_craft_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}}, sets={},
    slim=(2.2, 3.2), flat=(3.4, 5.0), free=0.35, vessel="RIB", knots=30, weight=2, scheme="RED", whole=(60000, 24000, 3200),
    about="A seat for two over a jet, steered by bars."))
