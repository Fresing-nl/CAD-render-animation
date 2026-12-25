"""Landing craft with a bow door (task 0837c1; since 0890a put together from parts: ``ship_parts/boat_landing_craft.py``)."""
from ..ship_frame import Type, start
from ..ship_parts.boat_landing_craft import PLAN

DESIGN = start(Type(
    "landing_craft", "Landing craft with a bow door", "small", (8.5, 17, PLAN.size[0]), (PLAN.size,),
    usual={"hull": "bow_door", "house": "small_wheelhouse", "house_back": lambda L: PLAN.moved(-4.65, L), "funnel": "none", "deck": "none", "drive": "jets", "load": "none", "cranes": ()},
    often={"load": {"none": 2, "boxes": 1.5, "gear": 1}}, sets={},
    slim=(2.3, 3.9), flat=(4.5, 9), free=.2, vessel="RIB", knots=20, weight=2, scheme="GREEN",
    about="Runs her bow on a beach, lets the door down and a small vehicle drives off."))
