"""Rowing boat, 4.2 m (task 0892f): ``ship_parts/boat_open_boats.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_open_boats import ROW

DESIGN = start(Type(
    "rowing_boat", "Rowing boat", "small", (3.4, 5.5, 4.2), ((3.4, 1.38, 0.55, 0.15), ROW.size, (5.5, 1.75, 0.7, 0.2)),
    usual={"hull": "rowing_boat_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"rowing_boat_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}}, sets={},
    slim=(2.2, 3.6), flat=(6, 12), free=0.45, vessel="RIB", knots=2, weight=2, scheme="GREEN", whole=(80000, 32000, 3500),
    about="Overlapping planks, three thwarts, two oars."))
