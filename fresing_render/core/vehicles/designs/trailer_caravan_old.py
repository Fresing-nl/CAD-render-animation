"""Caravan, a round older one (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_caravan_old", "Caravan, a round older one", "trailer_caravan", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "caravan", "axle": "inside",
    "tyre": "155/80R13", "axles": 1, "length": 3.7, "ahead": 1.2, "floor": 0.42, "width": 2.05, "body_height": 1.9, "body_shape": "round",
    "body_look": "ribbed"},
    weight=1, colour="RAL 1015", offered=False,
    about="Small and round, sheet with pressed lines.")
