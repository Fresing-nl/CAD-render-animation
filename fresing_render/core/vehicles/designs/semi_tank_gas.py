"""A thick round vessel with a shade over it against the sun: propane, butane. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tank_gas", "Tank for gas under pressure", "semi_tank", {
    "frame": "tank", "body": "tank_gas", "length": 12.7, "axles": 3, "lamps": "round"},
    weight=0.7, colour="RAL 9010", offered=False,
    about="A thick round vessel with a shade over it against the sun: propane, butane.")
