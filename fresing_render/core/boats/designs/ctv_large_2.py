"""Large crew vessel, 34 to 74 m (task 0892c): an upright deep bow, a high fore part full of seats, the wheelhouse of glass on top, a long working deck."""
import numpy as np

from ..ship_frame import Type, start

CRANE = ["folding_crane", {"stand": "port"}]
DESIGN = start(Type(
    "ctv_large_2", "Large, bridge on top", "ctv", (34, 74, 44), ((34.2, 7.3, 4.10, 2.35), (53.2, 9.8, 5.40, 3.40), (73.6, 11.2, 6.30, 4.20)),
    usual={"hull": "fast_large", "house": "fast_bridge_house", "house_back": lambda L: -L / 2 + float(np.interp(L, (34, 53, 60, 74), (.4356, .555, .30, .285))) * L, "funnel": "none", "deck": "none", "drive": "jets", "load": "supply_cargo", "cranes": (CRANE,)},
    often={"hull": {"fast_large": 1}, "house": {"fast_bridge_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"jets": 1, "open_shafts": 1}, "load": {"supply_cargo": 2, "none": 1}},
    sets={"cranes": (((), 1), ((CRANE,), 2))},
    slim=(4.2, 7.0), flat=(2.4, 5.0), free=.40, vessel="CTV", knots=26, weight=2, scheme="BLUE", offered=False, whole=(200000, 80000, 8000),
    about="Takes a hundred people and their cargo far out: seats in the high fore part, the wheelhouse on top, a long low working deck aft."))
