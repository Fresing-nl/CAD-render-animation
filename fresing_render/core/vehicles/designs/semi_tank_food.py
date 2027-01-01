"""Bare stainless steel, kept warm or cool by a thick skin: milk, juice, chocolate. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tank_food", "Tank for food, 30,000 l", "semi_tank", {
    "frame": "tank", "body": "tank_food", "length": 11.9, "axles": 3, "lamps": "round"},
    weight=1.5, colour="RAL 9010", offered=False,
    about="Bare stainless steel, kept warm or cool by a thick skin: milk, juice, chocolate.")
