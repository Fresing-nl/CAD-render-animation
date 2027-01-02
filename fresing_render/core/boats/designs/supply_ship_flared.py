"""Supply ship with a flared bow, 61 m (task 0892e): ``ship_parts/supply.py``, ``supply_house.py``."""
from ..ship_frame import Type, start
from ..ship_parts.supply import Flared

SIZES = ((54.9, 14.0, 6.00, 4.30), (61.0, 14.6, 6.30, 4.70), (73.0, 16.0, 7.00, 5.40))
DESIGN = start(Type(
    "supply_ship_flared", "Supply ship, flared bow", "offshore", (53, 75, 61.0), SIZES,
    usual={"hull": "supply_flared_hull", "house": "supply_flared_house", "house_front": lambda L: Flared(L, 16, 7, 5).X(46.4), "funnel": "none", "deck": "none", "drive": "ship_pods", "load": "none", "cranes": ()},
    often={"hull": {"supply_flared_hull": 1}, "house": {"supply_flared_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"ship_pods": 1}, "load": {"none": 1}},
    slim=(3.8, 4.7), flat=(2.7, 3.5), free=.14, vessel="PSV", knots=12.5, weight=2, offered=True, scheme="BLUE", whole=(200000, 80000, 8000),
    about="The older look: a white house set back behind an open fore deck."))
