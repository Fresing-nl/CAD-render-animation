"""Steel work boat, 16.8 m (task 0892b): she tows, pushes and lifts in a harbour. Put together from ``ship_parts/boat_steel_work.py`` and
``boat_work_gear.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_steel_work import HOUSE

CRANE = ["work_crane", {"stand": "starboard", "big": .74, "turn": 105}]
DESIGN = start(Type(
    "work_boat_2", "Wheelhouse forward, towing hook aft", "small", (16, 20, 16.76), ((16.0, 5.75, 2.50, 1.93), (16.76, 5.94, 2.54, 1.96), (20.0, 7.0, 2.75, 2.15)),
    usual={"hull": "steel_work_hull", "house": "steel_wheelhouse", "house_front": lambda L: HOUSE[1] + (L - 16.76) - L / 2, "funnel": "none", "deck": "none", "drive": "ring_props", "load": "none", "cranes": (CRANE,)},
    often={"hull": {"steel_work_hull": 1}, "house": {"steel_wheelhouse": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"ring_props": 1}, "load": {"none": 1}},
    sets={"cranes": (((), 1), ((CRANE,), 3))},
    slim=(2.4, 2.86), flat=(2.6, 3.4), free=.15, vessel="MULTICAT", knots=11, weight=2, offered=True, scheme="BLACK", whole=(200000, 80000, 8000),
    about="She tows, pushes and lifts: a bulwark all round, a towing hook and a crane on the deck aft, the wheelhouse ahead of the middle."))
