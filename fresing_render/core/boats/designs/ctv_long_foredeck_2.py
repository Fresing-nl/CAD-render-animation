"""Crew transfer vessel, 25 m (task 0892b): technicians and gear on a long foredeck, a platform at the bow to step over from, the wheelhouse of glass on
top of the cabin aft. Put together from ``ship_parts/boat_crew_foredeck.py`` and ``boat_work_gear.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_crew_foredeck import FRONT

CRANE = ["work_crane", {"stand": "port"}]
DESIGN = start(Type(
    "ctv_long_foredeck_2", "Long foredeck, house aft", "ctv", (20, 28, 25.2), ((20.0, 8.5, 3.84, 1.50), (25.2, 10.2, 3.84, 1.50), (28.0, 10.8, 3.84, 1.50)),
    usual={"hull": "crew_foredeck", "house": "crew_wheelhouse_on_top", "house_front": lambda L: FRONT - L / 2, "funnel": "none", "deck": "none", "drive": "open_shafts", "load": "none", "cranes": (CRANE,), "stands": ("crate_row",)},
    often={"hull": {"crew_foredeck": 1}, "house": {"crew_wheelhouse_on_top": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"open_shafts": 3, "jets": 1}, "load": {"none": 3, "work_container": 1}},
    sets={"cranes": (((), 1), ((CRANE,), 3), ((CRANE, ["work_crane", {"stand": "starboard"}]), .5)), "stands": (((), 1), (("crate_row",), 2))},
    slim=(2.1, 2.9), flat=(4.8, 8.0), free=.45, vessel="CTV", knots=24, weight=3, offered=True, scheme="BLUE", whole=(200000, 80000, 8000),
    about="Technicians and gear on a long foredeck, a raised platform at the bow to step over from, the wheelhouse on top of the cabin aft."))
