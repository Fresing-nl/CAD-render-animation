"""Closed box, one axle (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_closed", "Closed box, one axle", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "car_closed", "axle": "beside",
    "tyre": "155/80R13", "axles": 1, "length": 2.52, "ahead": 1.3, "floor": 0.54, "width": 1.34, "body_height": 1.585},
    weight=1, colour="RAL 9010", offered=False,
    about="A closed box with two doors behind.")
