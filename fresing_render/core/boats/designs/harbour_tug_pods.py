"""Harbour tug with two pods, 23 m (task 0892d): ``ship_parts/tug_pods.py``."""
from ..ship_frame import Type, start
from ..ship_parts.tug_pods import Tug

SIZES = ((18.25, 10.23, 3.75, 2.85), (22.8, 12.0, 4.4, 3.3), (32.7, 12.82, 5.35, 4.2))
FRONT = lambda L: Tug(L, 12, 4.4, 3.3).front                                                          # noqa: E731
DESIGN = start(Type(
    "harbour_tug_pods", "Harbour tug, two pods", "tug", (18, 33, 22.8), SIZES,
    usual={"hull": "tug_round_hull", "house": "tug_bridge", "house_front": FRONT, "funnel": "none", "deck": "none", "drive": "tug_pods", "load": "none", "cranes": ()},
    often={"hull": {"tug_round_hull": 1}, "house": {"tug_bridge": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"tug_pods": 1}, "load": {"none": 1}},
    sets={"cranes": (((), 2), ((["work_crane", {"stand": "port"}],), 1))},
    slim=(1.6, 2.7), flat=(2.6, 4.2), free=.18, vessel="TUG", knots=9, weight=3, offered=True, scheme="BLACK", whole=(200000, 80000, 8000),
    about="Short, round and strong: two pods under her stern turn her on the spot, she pushes and pulls with her bow."))
