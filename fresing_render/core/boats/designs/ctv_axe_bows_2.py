"""Crew transfer catamaran with two axe bows, 24 to 34 m (task 0892c): slender hulls that go deepest at the bow, a wide flush foredeck, the cabin with its
dark band of windows aft of it. Put together from ``ship_parts/boat_axe_twin.py`` and ``boat_work_gear.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_axe_twin import FRONT, GROWS, LENGTH

CRANE = ["work_crane", {"stand": "starboard"}]
DESIGN = start(Type(
    "ctv_axe_bows_2", "Two axe bows, wide flush foredeck", "ctv", (24, 34, 26.8), ((24.0, 9.8, 5.70, 2.15), (26.8, 10.5, 5.77, 2.20), (32.0, 10.5, 5.77, 2.25), (34.0, 11.0, 5.85, 2.30)),
    usual={"hull": "two_axe_stems", "house": "long_glass_cabin", "house_front": lambda L: FRONT + GROWS * (L - LENGTH) - L / 2, "funnel": "none", "deck": "none", "drive": "open_shafts", "load": "none", "cranes": (CRANE,), "stands": ("crate_row",)},
    often={"hull": {"two_axe_stems": 1}, "house": {"long_glass_cabin": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"open_shafts": 1}, "load": {"none": 3, "work_container": 1}},
    sets={"cranes": (((), 1), ((CRANE,), 3), ((["work_crane", {"stand": "port"}],), 1)), "stands": (((), 1), (("crate_row",), 1))},
    slim=(2.1, 3.3), flat=(3.6, 6.0), free=.40, vessel="CTV", knots=25, weight=2, offered=False, scheme="BLUE", whole=(200000, 80000, 8000),
    about="Two slender hulls that cut through the waves, a wide flush deck for cargo in front, the cabin with its dark band of windows aft."))
