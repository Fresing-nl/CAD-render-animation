"""Pilot boat, 14 to 22 m (task 0892c): brings a pilot to a ship under way. A low house with a trunk in front of it, broad side decks, rubber all round and
slanting rubbers on the bow. Hull ``ship_parts/boat_fast_hull.py``, house ``boat_fast_house.py``."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "pilot_boat", "Pilot boat", "small", (14, 22, 19.4), ((15.7, 4.7, 1.90, .85), (19.4, 4.8, 2.18, 1.0), (22.0, 5.4, 2.40, 1.10)),
    usual={"hull": "fast_upright_bow", "hull_bow": "slanted", "house": "fast_pilot_house", "house_back": lambda L: -L / 2 + .2557 * L, "funnel": "none", "deck": "none", "drive": "jets", "load": "none"},
    often={"hull": {"fast_upright_bow": 1}, "house": {"fast_pilot_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"jets": 2, "open_shafts": 1}, "load": {"none": 1}},
    slim=(3.0, 4.6), flat=(3.6, 7.0), free=.38, vessel="RIB", knots=28, weight=2, offered=False, scheme="BLUE", whole=(200000, 80000, 8000),
    about="Brings a pilot to a ship under way: a low house, broad side decks with a rail to hold, rubber all round."))
