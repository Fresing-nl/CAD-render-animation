"""Patrol vessel, 30 to 45 m (task 0892c): a leaning bow, a long low house with the wheelhouse on it, a tall mast; without any service's signs, unarmed."""
from ..ship_frame import Type, start

BOAT = ["rescue_davit", {"side": "starboard"}]
DESIGN = start(Type(
    "patrol_vessel", "Patrol vessel", "small", (30, 45, 42.8), ((30.0, 6.0, 3.10, 1.55), (42.8, 7.1, 3.80, 2.0), (45.0, 7.4, 3.95, 2.1)),
    usual={"hull": "fast_leaning_bow", "hull_stripe": "yes", "stands": lambda L: (BOAT,) if L >= 38.5 else (), "house": "fast_cutter_house", "house_back": lambda L: -L / 2 + .245 * L, "funnel": "none", "deck": "none", "drive": "open_shafts", "load": "none"},
    often={"hull": {"fast_leaning_bow": 1}, "house": {"fast_cutter_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"open_shafts": 1}, "load": {"none": 1}},
    sets={"stands": (((), 1), ((BOAT,), 4))},
    slim=(4.6, 6.6), flat=(3.0, 5.0), free=.40, vessel="CTV", knots=26, weight=2, scheme="WHITE", offered=False, whole=(200000, 80000, 8000),
    about="Stays out for days along the coast: a leaning bow, a long low house with the wheelhouse on it, a tall mast."))
