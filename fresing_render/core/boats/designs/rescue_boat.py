"""Rescue boat, 14 to 22 m (task 0892c): a thick foam collar all round that sweeps up to the bow, a house whose front glass leans back, a low deck aft. Hull ``ship_parts/boat_fast_hull.py``, house ``boat_fast_house.py``."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "rescue_boat", "Rescue boat", "small", (14, 22, 19.4), ((15.7, 5.1, 1.95, .85), (19.4, 5.7, 2.25, 1.0), (22.0, 6.2, 2.5, 1.12)),
    usual={"hull": "fast_upright_bow", "hull_fender": "collar", "hull_stripe": "yes", "house": "fast_rescue_house", "drive": "jets", "house_back": lambda L: -L / 2 + 0.2732 * L, "funnel": "none", "deck": "none", "load": "none"},
    often={"hull": {"fast_upright_bow": 1}, "house": {"fast_rescue_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"jets": 1}, "load": {"none": 1}},
    slim=(2.8, 4.2), flat=(4.0, 7.5), free=.38, vessel="RIB", knots=30, weight=2, scheme="ORANGE", offered=False, whole=(200000, 80000, 8000),
    about="Goes out in any weather: a thick foam collar all round, a house that sheds the water, a low deck aft to take people on."))
