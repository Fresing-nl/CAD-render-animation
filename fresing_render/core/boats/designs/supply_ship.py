"""Supply ship with an upright bow, 80 m (task 0892e): ``ship_parts/supply.py``, ``supply_house.py``."""
from ..ship_frame import Type, start
from ..ship_parts.supply import Axe

SIZES = ((71.0, 15.4, 6.90, 5.50), (80.1, 16.2, 7.50, 6.15), (89.8, 19.0, 8.00, 6.30))
DESIGN = start(Type(
    "supply_ship", "Supply ship, upright bow", "offshore", (70, 92, 80.1), SIZES,
    usual={"hull": "supply_axe_hull", "house": "supply_axe_bridge", "house_front": lambda L: Axe(L, 16, 7, 5).front, "funnel": "none", "deck": "none", "drive": "ship_pods", "load": "none", "cranes": ()},
    often={"hull": {"supply_axe_hull": 1}, "house": {"supply_axe_bridge": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"ship_pods": 1}, "load": {"none": 1}},
    slim=(4.4, 5.3), flat=(2.5, 3.2), free=.14, vessel="PSV", knots=13.5, weight=2, offered=True, scheme="ORANGE", whole=(200000, 80000, 8000),
    about="Brings boxes, pipes and tanks to platforms: the house right forward, a long low deck behind it."))
