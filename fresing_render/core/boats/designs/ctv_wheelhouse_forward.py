"""Wheelhouse forward, deck aft (task 0837c1; since 0890a put together from parts: ``ship_parts/boat_wheelhouse_forward.py``)."""
from ..ship_frame import Type, start
from ..ship_parts.boat_wheelhouse_forward import PLAN

DESIGN = start(Type(
    "ctv_wheelhouse_forward", "Wheelhouse forward, deck aft", "ctv", (15, 25, PLAN.size[0]), (PLAN.size,),
    usual={"hull": "short_foredeck", "house": "low_house", "house_front": lambda L: PLAN.moved(5.1, L), "funnel": "none", "deck": "none", "drive": "shafts", "load": "none", "cranes": lambda L: (["small_crane", {"stand": "starboard", "big": 0.72, "x": -3.2}],) if L > 17 else ()},
    often={"load": {"none": 2, "boxes": 1.5, "gear": 1}}, sets={"cranes": (((), 2), ((["small_crane", {"stand": "starboard", "big": 0.72, "x": -3.2}],), 3))},
    slim=(2.1, 3.3), flat=(5.5, 10), free=.2, vessel="CTV", knots=20, weight=2, scheme="RED",
    about="The small, older kind: everybody in one low house near the bow, the gear on an open deck behind it."))
