"""Pusher, 30 m (task 0892d): ``ship_parts/pusher.py``."""
from ..ship_frame import Type, start
from ..ship_parts.pusher import Push

SIZES = ((19.3, 9.1, 2.55, 1.55), (29.5, 11.4, 2.80, 1.70), (40.0, 15.0, 3.00, 1.80))
DESIGN = start(Type(
    "pusher", "Pusher", "tug", (18, 41, 29.5), SIZES,
    usual={"hull": "pusher_hull", "house": "pusher_house", "house_front": lambda L: Push(L, 11, 2.8, 1.7).front, "funnel": "none", "deck": "none", "drive": "harbour_screws", "drive_count": lambda L: 3 if L > 34.4 else 2, "load": "none", "cranes": ()},
    often={"hull": {"pusher_hull": 1}, "house": {"pusher_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"harbour_screws": 1}, "load": {"none": 1}},
    slim=(1.9, 3.1), flat=(5.2, 9.0), free=.22, vessel="TUG", knots=9, weight=2, offered=True, scheme="RED_CREAM", whole=(200000, 80000, 8000),
    about="Pushes barges on rivers: square, two tall knees at the bow, a wheelhouse that rises to look over them."))
