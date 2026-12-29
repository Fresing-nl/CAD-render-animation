"""Long foredeck, house aft (task 0837c1; since 0890a put together from parts: ``ship_parts/boat_long_foredeck.py``)."""
from ..ship_frame import Type, start
from ..ship_parts.boat_long_foredeck import PLAN

DESIGN = start(Type(
    "ctv_long_foredeck", "Long foredeck, house aft", "ctv", (20.5, 32, PLAN.size[0]), (PLAN.size,),
    usual={"hull": "long_foredeck", "house": "cabin_wheelhouse_on_top", "house_front": lambda L: PLAN.moved(1.55, L), "funnel": "none", "deck": "none", "drive": "jets", "load": "none", "cranes": (["small_crane", {"stand": "starboard", "big": 0.92, "x": 3.0}],)},
    often={"load": {"none": 2, "boxes": 1.5, "gear": 1}}, sets={"cranes": (((), 2), ((["small_crane", {"stand": "starboard", "big": 0.92, "x": 3.0}],), 3))},
    slim=(2.2, 3.3), flat=(4.5, 9.5), free=.2, vessel="CTV", knots=24, weight=3, scheme="BLUE",
    about="The usual one: technicians and gear on a long foredeck, the wheelhouse on top of the cabin behind it."))
