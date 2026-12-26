"""Fast rescue boat, 7 m (task 0892c): the open boat that hangs ready in a davit. Put together from ``ship_parts/boat_rubber.py``."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "fast_rescue_boat", "Fast rescue boat", "small", (6, 8.5, 7.2), ((6.0, 2.35, 1.12, .46), (7.2, 2.7, 1.26, .51), (8.5, 3.1, 1.34, .56)),
    usual={"hull": "rescue_open_hull", "house": "rescue_console", "house_front": lambda L: .5 * L - 2.64, "funnel": "none", "deck": "none", "drive": "rib_jets", "load": "none", "cranes": (), "stands": (), "ends": ("rescue_frame",)},
    often={"hull": {"rescue_open_hull": 1}, "house": {"rescue_console": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"rib_jets": 3, "rib_outboards": 1}, "load": {"none": 1}},
    sets={"ends": ((("rescue_frame",), 1), ((["rescue_frame", {"upright": "bag"}],), 1)), "cranes": (((), 1),), "stands": (((), 1),)},
    slim=(2.2, 3.2), flat=(4.2, 6.6), free=.40, vessel="RIB", knots=30, weight=2, offered=False, scheme="ORANGE", whole=(120000, 45000, 5000),
    about="The open boat that hangs ready in a davit: thick rubber all round, seats astride, a frame aft that turns her upright again."))
