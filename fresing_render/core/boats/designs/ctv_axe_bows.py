"""Axe bows, house amidships (task 0837c1; since 0890a put together from parts: ``ship_parts/boat_axe_bows.py``)."""
from ..ship_frame import Type, start
from ..ship_parts.boat_axe_bows import PLAN

DESIGN = start(Type(
    "ctv_axe_bows", "Axe bows, house amidships", "ctv", (20.5, 34, PLAN.size[0]), (PLAN.size,),
    usual={"hull": "axe_bows", "house": "cabin_on_feet", "house_front": lambda L: PLAN.moved(4.1, L), "funnel": "none", "deck": "none", "drive": "jets", "load": "none", "cranes": (["small_crane", {"stand": "port", "big": 0.94, "x": -7.0}],)},
    often={"load": {"none": 2, "boxes": 1.5, "gear": 1}}, sets={"cranes": (((), 2), ((["small_crane", {"stand": "port", "big": 0.94, "x": -7.0}],), 3))},
    slim=(2.1, 3.2), flat=(4, 8.5), free=.2, vessel="CTV", knots=24, weight=2, scheme="WHITE",
    about="Two deep knife bows that cut through the waves; the house stands on rubber feet between a deck fore and a deck aft."))
