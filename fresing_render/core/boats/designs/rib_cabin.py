"""RIB with a cabin, 10.6 m (task 0892c): the rubber boat for a long way in bad weather. Put together from ``ship_parts/boat_rubber_cabin.py``."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "rib_cabin", "RIB with a cabin", "ctv", (9, 12, 10.6), ((9.0, 2.95, 1.12, .60), (10.6, 3.3, 1.24, .66), (12.0, 3.55, 1.32, .72)),
    usual={"hull": "rib_decked", "house": "rib_cabin_house", "house_front": lambda L: .5 * L - 3.28, "funnel": "none", "deck": "none", "drive": "rib_outboards", "load": "none", "cranes": (), "stands": (), "ends": ()},
    often={"hull": {"rib_decked": 1}, "house": {"rib_cabin_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"rib_outboards": 3, "rib_jets": 1}, "load": {"none": 1}},
    sets={"ends": (((), 1),), "cranes": (((), 1),), "stands": (((), 1),)},
    slim=(2.6, 3.8), flat=(4.2, 6), free=.40, vessel="RIB", knots=36, weight=2, offered=False, scheme="WHITE", whole=(120000, 45000, 5000),
    about="The rubber boat for a long way in bad weather: a cabin with glass all round, seats inside, a small cockpit aft."))
