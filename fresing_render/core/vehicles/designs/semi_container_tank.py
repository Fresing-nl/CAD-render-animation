"""A short straight frame with a 20 ft tank container: food, chemicals, everything that flows. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_container_tank", "Short chassis with a tank container", "semi_container", {
    "frame": "container_straight", "body": "bare", "load": "tank20", "axles": 3, "lamps": "round"},
    weight=1, colour="RAL 5002", offered=False,
    about="A short straight frame with a 20 ft tank container: food, chemicals, everything that flows.")
