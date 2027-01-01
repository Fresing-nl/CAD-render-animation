"""Closed box, two axles, ramp and side door (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_closed_long", "Closed box, two axles, ramp and side door", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "car_closed", "axle": "beside",
    "tyre": "195/70R14", "axles": 2, "length": 4.0, "ahead": 1.45, "floor": 0.56, "width": 1.6, "body_height": 1.95, "body_rear": "ramp",
    "body_side": "yes"},
    weight=1, colour="RAL 7035", offered=False,
    about="A longer closed box: a ramp behind and a door in the side.")
