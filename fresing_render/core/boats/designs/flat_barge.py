"""Flat barge, 63 m (task 0892e): ``ship_parts/flat_barge.py``."""
from ..ship_frame import Type, start

SIZES = ((23.0, 8.0, 2.0, 1.10), (41.4, 16.5, 3.50, 1.85), (63.0, 16.5, 3.50, 1.95), (86.0, 23.5, 4.50, 2.60))
DESIGN = start(Type(
    "flat_barge", "Flat barge", "workcraft", (22, 86, 41.4), SIZES,
    usual={"hull": "flat_barge_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"flat_barge_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}},
    slim=(2.2, 4.3), flat=(5.5, 12), free=.2, vessel="BARGE", knots=5, weight=2, offered=True, scheme="BLACK", whole=(200000, 80000, 8000),
    about="A towed deck for anything heavy: as she is, with ramps to drive on and off, or with walls for stone and sand."))
