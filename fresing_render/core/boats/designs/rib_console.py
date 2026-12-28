"""RIB with a console (task 0837c1; since 0890a put together from parts: ``ship_parts/boat_rib.py``)."""
from ..ship_frame import Type, start
from ..ship_parts.boat_rib import PLAN

DESIGN = start(Type(
    "rib_console", "RIB with a console", "small", (7.2, 12, PLAN.size[0]), (PLAN.size,),
    usual={"hull": "rubber_tube", "house": "console", "house_front": lambda L: PLAN.moved(0.82, L), "funnel": "none", "deck": "none", "drive": "outboards", "load": "none", "cranes": (), "ends": ("roll_bar",)},
    often={"load": {"none": 2, "gear": 1}}, sets={},
    slim=(3, 5.2), flat=(3, 6), free=.2, vessel="RIB", knots=32, weight=3, scheme="ORANGE",
    about="The fast one beside every working ship: a rubber tube round a deep V hull, everybody astride a seat."))
