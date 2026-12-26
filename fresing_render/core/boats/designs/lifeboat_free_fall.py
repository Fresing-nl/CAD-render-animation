"""Free-fall lifeboat, 8 m (task 0892c): she slides off a ramp over the stern. Put together from ``ship_parts/boat_lifeboats.py``."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "lifeboat_free_fall", "Free-fall lifeboat", "small", (6.5, 12, 8), ((6.5, 2.5, 1.26, .78), (8.0, 2.8, 1.34, .84), (12.0, 3.6, 1.62, 1.02)),
    usual={"hull": "lifeboat_free_fall_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "lifeboat_screw", "load": "none", "cranes": (), "stands": (), "ends": ()},
    often={"hull": {"lifeboat_free_fall_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"lifeboat_screw": 1}, "load": {"none": 1}},
    sets={"ends": (((), 1),), "cranes": (((), 1),), "stands": (((), 1),)},
    slim=(2.4, 3.6), flat=(2.8, 4.4), free=.30, vessel="RIB", knots=6, weight=2, offered=False, scheme="ORANGE", whole=(120000, 45000, 5000),
    about="Pointed like a dart: she slides off a ramp over the stern with everybody inside; the helmsman looks out over the roof."))
