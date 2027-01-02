"""Small cutter dredger, 17 m of hull (task 0892d): ``ship_parts/dredger.py``."""
from ..ship_frame import Type, start
from ..ship_parts.dredger import Dredge

SIZES = ((16.5, 6.0, 1.55, .90), (23.4, 7.35, 1.80, 1.10), (30.0, 9.0, 2.30, 1.45))
DESIGN = start(Type(
    "cutter_dredger", "Small cutter dredger", "workcraft", (15, 31, 16.5), SIZES,
    usual={"hull": "dredger_hull", "house": "dredger_cabin", "house_front": lambda L: Dredge(L, 6, 1.5, .9).front, "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"dredger_hull": 1}, "house": {"dredger_cabin": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}},
    slim=(2.5, 3.6), flat=(5.2, 8.2), free=.24, vessel="BARGE", knots=4, weight=2, offered=True, scheme="WHITE", whole=(200000, 80000, 8000),
    about="Digs a harbour or a canal deeper: a cutter on a ladder at the bow, two spuds aft, a floating pipe behind her."))
