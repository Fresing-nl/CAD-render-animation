"""Caravan, two axles (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_caravan_long", "Caravan, two axles", "trailer_caravan", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "caravan", "axle": "inside",
    "tyre": "195/70R14", "axles": 2, "length": 7.4, "ahead": 1.4, "floor": 0.42, "width": 2.45, "body_height": 2.05, "body_shape": "square"},
    weight=1, colour="RAL 9003", offered=False,
    about="The long one, 7.5 m.")
