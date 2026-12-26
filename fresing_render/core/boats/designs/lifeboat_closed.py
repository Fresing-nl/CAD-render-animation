"""Closed lifeboat, 8.6 m (task 0892c): the orange egg in the davits. Put together from ``ship_parts/boat_lifeboats.py``."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "lifeboat_closed", "Closed lifeboat", "small", (5, 15, 8.6), ((5.0, 2.2, 1.45, .84), (6.5, 2.75, 1.50, .88), (8.6, 3.0, 1.57, .95), (12.0, 4.5, 1.90, 1.08), (15.0, 5.4, 2.20, 1.25)),
    usual={"hull": "lifeboat_closed_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "lifeboat_screw", "load": "none", "cranes": (), "stands": (), "ends": ()},
    often={"hull": {"lifeboat_closed_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"lifeboat_screw": 1}, "load": {"none": 1}},
    sets={"ends": (((), 1),), "cranes": (((), 1),), "stands": (((), 1),)},
    slim=(2.0, 3.2), flat=(2.4, 4.8), free=.30, vessel="RIB", knots=6, weight=2, offered=False, scheme="ORANGE", whole=(120000, 45000, 5000),
    about="The orange egg in the davits: closed all round, doors in her sides, the helmsman's little house of glass aft, a hook at each end."))
