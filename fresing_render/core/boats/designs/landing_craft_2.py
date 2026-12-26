"""Landing craft, 14 to 37 m (task 0892c): a flat work boat for beaches and slips with a ramp at the bow, a deck for vehicles and cargo, a high wheelhouse
aft at one side. Put together from ``ship_parts/boat_landing.py`` and ``boat_work_gear.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_landing import ASTERN, house_long, shares

CRANE = ["work_crane", {"stand": "starboard"}]
DESIGN = start(Type(
    "landing_craft_2", "Landing craft with a bow ramp", "small", (14, 37, 21.8), ((14.0, 4.8, 1.90, 1.00), (16.0, 5.2, 2.00, 1.05), (21.8, 7.9, 2.48, 1.55), (37.0, 8.8, 2.75, 1.70)),
    usual={"hull": "beach_ramp_hull", "house": "side_wheelhouse", "house_front": lambda L: ASTERN * shares(L)[0] + house_long(L) - L / 2, "funnel": "none", "deck": "none", "drive": "shafts", "load": "deck_vans",
           "cranes": lambda L: (CRANE,) if L > 18 else (), "stands": ()},
    often={"hull": {"beach_ramp_hull": 1}, "house": {"side_wheelhouse": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"shafts": 1}, "load": {"none": 1, "deck_vans": 2, "work_container": 2, "boxes": 1, "gear": 1}},
    sets={"cranes": (((), 1), ((CRANE,), 2)), "stands": (((), 3), (("crate_row",), 1))},
    slim=(2.4, 5.0), flat=(3.5, 7.0), free=.25, vessel="PSV", knots=10, weight=2, offered=False, scheme="BLUE", whole=(200000, 80000, 8000),
    about="A flat boat that runs up a beach: a ramp at the bow, room for vehicles, crates and a container, the wheelhouse high up aft."))
