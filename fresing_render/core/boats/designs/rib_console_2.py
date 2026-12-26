"""RIB with a console, 9 m (task 0892c): a rubber tube round a deep V hull, everybody astride a seat. Put together from ``ship_parts/boat_rubber.py``."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "rib_console_2", "RIB with a console, hard top", "small", (7, 12, 9.1), ((7.0, 2.55, .82, .44), (9.1, 3.0, .92, .50), (12.0, 3.5, 1.06, .60)),
    usual={"hull": "rib_open", "house": "rib_console_seats", "house_front": lambda L: .30 * L - .72, "funnel": "none", "deck": "none", "drive": "rib_outboards", "load": "none", "cranes": (), "stands": (), "ends": ()},
    often={"hull": {"rib_open": 1}, "house": {"rib_console_seats": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"rib_outboards": 3, "rib_jets": 1}, "load": {"none": 1}},
    sets={"ends": (((), 2), (("rib_arch",), 1)), "cranes": (((), 1),), "stands": (((), 1),)},
    slim=(2.5, 3.8), flat=(4.5, 7), free=.35, vessel="RIB", knots=32, weight=3, offered=False, scheme="ORANGE", whole=(120000, 45000, 5000),
    about="The fast one beside every working ship: a rubber tube round a deep V hull, a console under a hard top, everybody astride a seat."))
