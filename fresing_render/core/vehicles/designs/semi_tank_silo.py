"""A tall round vessel with three funnels, blow-out pipe, a catwalk on top: cement, flour, plastic grains (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tank_silo", "Silo for powder", "semi_tank", {
    "frame": "tank", "body": "tank_silo", "length": 10.68, "floor": 1.22, "ahead": 1.13, "axles": 3, "overhang": 1.18, "guards": "each", "legs_at": 2.8,
    "left": (("side_guard", {"bars": "3"}),), "right": (("side_guard", {"bars": "3"}),), "lamps": "round"},
    weight=1.5, colour="RAL 7035",
    about="A tall round vessel with three funnels, blow-out pipe, a catwalk on top: cement, flour, plastic grains.")
