"""Steel work boat (task 0837c1; since 0890a put together from parts: ``ship_parts/boat_work_boat.py``)."""
from ..ship_frame import Type, start
from ..ship_parts.boat_work_boat import PLAN

DESIGN = start(Type(
    "work_boat", "Steel work boat", "small", (12.5, 20, PLAN.size[0]), (PLAN.size,),
    usual={"hull": "steel_work_boat", "house": "work_wheelhouse", "house_front": lambda L: PLAN.moved(4.05, L), "funnel": "none", "deck": "none", "drive": "shafts", "load": "none", "cranes": (["small_crane", {"stand": "starboard", "big": 0.92, "x": -1.5}],), "drive_ring": "nozzle"},
    often={"load": {"none": 2, "boxes": 1.5, "gear": 1}}, sets={},
    slim=(2.4, 3.6), flat=(2.8, 4.6), free=.2, vessel="MULTICAT", knots=8, weight=2, scheme="BLACK",
    about="The slow, strong one: a crane, a towing post and old tyres all round."))
