"""Open canoe, 4.9 m (task 0892f): ``ship_parts/boat_sports.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_sports import CANOE

DESIGN = start(Type(
    "canoe", "Open canoe", "small", (4.2, 6, 4.9), ((4.2, 0.85, 0.35, 0.115), CANOE.size, (6, 0.96, 0.41, 0.13)),
    usual={"hull": "canoe_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"canoe_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}}, sets={},
    slim=(4.4, 7.0), flat=(5.5, 9.5), free=0.45, vessel="RIB", knots=3, weight=2, scheme="GREEN", whole=(80000, 32000, 3000),
    about="Pointed at both ends, cedar ribs inside, for two."))
