"""Crew boat with one hull and her wheelhouse forward, 15 to 24 m (task 0892c): a broad cabin with single windows, the roof drawn out
over the deck behind it, a foam bow to step over from. Hull ``ship_parts/boat_fast_hull.py``, house ``boat_fast_house.py``."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "ctv_wheelhouse_forward_2", "Wheelhouse forward, foam bow", "ctv", (15, 24, 16.4), ((16.0, 4.8, 1.88, .80), (19.4, 5.2, 2.18, 1.0), (24.0, 5.9, 2.75, 1.25)),
    usual={"hull": "fast_upright_bow", "hull_bow": "landing", "house": "fast_crew_house", "drive": "jets", "house_back": lambda L: -L / 2 + 0.284 * L, "funnel": "none", "deck": "none", "load": "none"},
    often={"hull": {"fast_upright_bow": 1}, "house": {"fast_crew_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"jets": 2, "open_shafts": 1}, "load": {"none": 1}},
    slim=(3.0, 4.6), flat=(3.6, 7.0), free=.38, vessel="CTV", knots=27, weight=2, scheme="WHITE", offered=False, whole=(200000, 80000, 8000),
    about="Everybody in one broad cabin forward, the roof drawn out over the deck behind it, a foam bow to step over from."))
