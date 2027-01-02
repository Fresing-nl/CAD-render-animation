"""Patrol boat, 14 to 28 m (task 0892c): a house in the middle with a long trunk in front, a high side; without any service's signs. Hull ``ship_parts/boat_fast_hull.py``, house ``boat_fast_house.py``."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "patrol_boat", "Patrol boat", "small", (14, 28, 22.4), ((14.5, 4.2, 1.95, .85), (22.4, 5.9, 2.75, 1.25), (28.0, 6.6, 3.2, 1.5)),
    usual={"hull": "fast_upright_bow", "hull_stripe": "yes", "house": "fast_patrol_house", "drive": "open_shafts", "house_back": lambda L: -L / 2 + .3013 * L, "funnel": "none", "deck": "none", "load": "none"},
    often={"hull": {"fast_upright_bow": 1}, "house": {"fast_patrol_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"open_shafts": 2, "jets": 1}, "load": {"none": 1}},
    slim=(3.2, 4.8), flat=(3.6, 6.5), free=.38, vessel="CTV", knots=28, weight=2, scheme="WHITE", offered=False, whole=(200000, 80000, 8000),
    about="Keeps watch along the coast: a house in the middle with a long low trunk in front, rails all round."))
