"""Launch, 8 m (task 0892f): ``ship_parts/boat_yachts.py``."""
from ..ship_frame import Type, start
from ..ship_parts._craft import front
from ..ship_parts.boat_yachts import HARBOUR_LAUNCH

DESIGN = start(Type(
    "harbour_launch", "Launch with a small wheelhouse", "small", (7, 10, 8.0), ((7, 2.55, 1.25, .56), HARBOUR_LAUNCH.size, (10, 3.2, 1.55, .72)),
    usual={"hull": "launch_hull", "house": "launch_house", "house_front": front(HARBOUR_LAUNCH, 5.35), "funnel": "none", "deck": "none", "drive": "craft_screws", "drive_shaft": 5.0, "load": "none", "cranes": ()},
    often={"hull": {"launch_hull": 1}, "house": {"launch_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"craft_screws": 1}, "load": {"none": 1}}, sets={},
    slim=(2.5, 3.5), flat=(3.6, 5.6), free=.35, vessel="RIB", knots=16, weight=2, scheme="BLUE", whole=(130000, 50000, 5000),
    about="Brings people and small things across a harbour: a rubber all round her, a wheelhouse for two."))
