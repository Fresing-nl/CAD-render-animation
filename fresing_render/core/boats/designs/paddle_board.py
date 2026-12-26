"""Paddle board, 3.2 m (task 0892f): ``ship_parts/boat_sports.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_sports import BOARD

DESIGN = start(Type(
    "paddle_board", "Paddle board", "small", (2.8, 4.3, 3.2), ((2.8, 0.8, 0.1, 0.05), BOARD.size, (4.3, 0.78, 0.12, 0.06)),
    usual={"hull": "paddle_board_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"paddle_board_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}}, sets={},
    slim=(3.2, 6.0), flat=(10, 20), free=0.3, vessel="RIB", knots=2, weight=2, scheme="BLUE", whole=(50000, 20000, 2500),
    about="One stands on it and paddles."))
