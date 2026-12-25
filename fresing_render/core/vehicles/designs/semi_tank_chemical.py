"""Stainless steel in one or three rooms, its valves in a cabinet at the rear. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tank_chemical", "Tank for chemicals, 34,000 l", "semi_tank", {
    "frame": "tank", "body": "tank_chemical", "body_rooms": 3, "length": 13.4, "ahead": 1.45, "axles": 3, "lamps": "round"},
    weight=1.5, colour="RAL 5005", offered=False,
    about="Stainless steel in one or three rooms, its valves in a cabinet at the rear.")
