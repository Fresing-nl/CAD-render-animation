"""Daughter craft, 11 m (task 0892c): the boat a standby ship puts down with her davit. Put together from ``ship_parts/boat_rubber_cabin.py``."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "daughter_craft", "Daughter craft", "ctv", (9.5, 12.5, 11), ((9.5, 3.2, 1.58, .72), (11.0, 3.6, 1.73, .78), (12.5, 3.95, 1.86, .84)),
    usual={"hull": "daughter_hull", "house": "daughter_cabin", "house_front": lambda L: .5 * L - 3.22, "funnel": "none", "deck": "none", "drive": "rib_jets", "drive_count": 2, "load": "none", "cranes": (), "stands": (), "ends": ()},
    often={"hull": {"daughter_hull": 1}, "house": {"daughter_cabin": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"rib_jets": 1}, "load": {"none": 1}},
    sets={"ends": (((), 1),), "cranes": (((), 1),), "stands": (((), 1),)},
    slim=(2.6, 3.6), flat=(3.8, 5.6), free=.40, vessel="RIB", knots=30, weight=2, offered=False, scheme="ORANGE", whole=(120000, 45000, 5000),
    about="The boat a standby ship puts down with her davit: a dozen people inside, a place at each side to take somebody from the water."))
