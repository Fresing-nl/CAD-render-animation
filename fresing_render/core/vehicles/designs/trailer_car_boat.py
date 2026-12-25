"""Boat trailer, one axle (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_boat", "Boat trailer, one axle", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "boat", "stand": "jockey", "lamps": "small", "body": "bare", "axle": "beside",
    "tyre": "155/80R13", "axles": 1, "length": 4.3, "ahead": 1.2, "floor": 0.5, "width": 1.5},
    weight=1, colour="RAL 9006", offered=False,
    about="For a boat of 4 to 5 m, on bunks.")
