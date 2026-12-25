"""Large, bridge on top (task 0837c1; since 0890a put together from parts: ``ship_parts/boat_large.py``)."""
from ..ship_frame import Type, start
from ..ship_parts.boat_large import PLAN

DESIGN = start(Type(
    "ctv_large", "Large, bridge on top", "ctv", (24, 40, PLAN.size[0]), (PLAN.size,),
    usual={"hull": "reverse_bows", "house": "two_storeys_wings", "house_front": lambda L: PLAN.moved(1.9, L), "funnel": "none", "deck": "none", "drive": "jets", "load": "none", "cranes": (["small_crane", {"stand": "starboard", "big": 1.12, "x": 3.3}],)},
    often={"load": {"none": 2, "boxes": 1.5, "gear": 1}}, sets={"cranes": (((), 2), ((["small_crane", {"stand": "starboard", "big": 1.12, "x": 3.3}],), 3))},
    slim=(2.2, 3.4), flat=(5, 10), free=.2, vessel="CTV", knots=24, weight=2, scheme="GREEN",
    about="The big one for far-off wind farms: two storeys, a bridge with wings, reverse bows and room for two containers."))
