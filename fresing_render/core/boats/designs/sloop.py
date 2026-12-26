"""Sloop, 6.5 m (task 0892f): ``ship_parts/boat_open_boats.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_open_boats import SLOOP

DESIGN = start(Type(
    "sloop", "Sloop with a bench all round", "small", (5.5, 9, 6.5), ((5.5, 2.2, 1.05, 0.46), SLOOP.size, (9, 2.95, 1.32, 0.6)),
    usual={"hull": "sloop_hull", "house": "none", "funnel": "none", "deck": "none", "drive": "none", "load": "none", "cranes": ()},
    often={"hull": {"sloop_hull": 1}, "house": {"none": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"none": 1}, "load": {"none": 1}}, sets={},
    slim=(2.2, 3.8), flat=(3.6, 6.4), free=0.35, vessel="RIB", knots=6, weight=2, scheme="BLUE", whole=(100000, 40000, 4000),
    about="A heavy open boat for an evening on the water: teak, cushions, a rope fender, a sprayhood when it rains."))
