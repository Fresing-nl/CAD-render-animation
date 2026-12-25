"""Motorcycle trailer (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_bikes", "Motorcycle trailer", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "bike_rails", "axle": "beside",
    "tyre": "155/80R13", "axles": 1, "length": 2.3, "ahead": 1.35, "floor": 0.44, "width": 1.5},
    weight=1, colour="RAL 3020", offered=False,
    about="Two rails with hoops for the front wheels.")
