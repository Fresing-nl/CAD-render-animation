"""A lying silo with one funnel at the rear; tipped, plastic grains or flour run out by themselves. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tipper_silo", "Silo that tips, 60 m3", "semi_tipper", {
    "frame": "tipper", "body": "tipper_silo", "length": 12.2, "axles": 3, "floor": 1.22, "tyre": "385/55R22.5", "lamps": "round"},
    weight=0.7, colour="RAL 9010", offered=False,
    about="A lying silo with one funnel at the rear; tipped, plastic grains or flour run out by themselves.")
