"""Caravan, one axle (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_caravan", "Caravan, one axle", "trailer_caravan", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "caravan", "axle": "inside",
    "tyre": "195/70R14", "axles": 1, "length": 5.2, "ahead": 1.3, "floor": 0.42, "width": 2.3, "body_height": 2.05, "body_look": "band"},
    weight=2, colour="RAL 9010", offered=False,
    about="A caravan for four, sloped at the front.")
