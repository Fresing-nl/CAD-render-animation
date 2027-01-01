"""Boat trailer, two axles (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_boat_long", "Boat trailer, two axles", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "boat", "stand": "jockey", "lamps": "small", "body": "bare", "axle": "beside",
    "tyre": "195/70R14", "axles": 2, "length": 6.6, "ahead": 1.4, "floor": 0.56, "width": 1.8, "frame_rest": "rollers"},
    weight=1, colour="RAL 9006", offered=False,
    about="For a boat up to 8 m, on rollers.")
