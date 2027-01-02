"""Supply ship whose bow leans back, 84 m (task 0892e): ``ship_parts/supply.py``, ``supply_house.py``."""
from ..ship_frame import Type, start
from ..ship_parts.supply import Back

SIZES = ((74.0, 16.0, 7.20, 5.60), (83.6, 18.0, 8.00, 6.20), (93.0, 20.0, 8.60, 6.70))
DESIGN = start(Type(
    "supply_ship_back", "Supply ship, bow that leans back", "offshore", (72, 95, 83.6), SIZES,
    usual={"hull": "supply_back_hull", "house": "supply_back_bridge", "house_front": lambda L: Back(L, 16, 7, 5).front, "funnel": "none", "deck": "none", "drive": "ship_pods", "load": "none", "cranes": ()},
    often={"hull": {"supply_back_hull": 1}, "house": {"supply_back_bridge": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"ship_pods": 1}, "load": {"none": 1}},
    slim=(4.4, 5.3), flat=(2.5, 3.3), free=.14, vessel="PSV", knots=14, weight=2, offered=True, scheme="SKY_BLUE", whole=(200000, 80000, 8000),
    about="Her bow leans back over the house, so she goes through a wave instead of on it."))
