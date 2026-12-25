"""Generator (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_site_generator", "Generator", "trailer_site", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "generator", "axle": "beside",
    "tyre": "195/70R14", "axles": 2, "length": 3.0, "ahead": 1.35, "floor": 0.56, "width": 1.35, "body_height": 1.35},
    weight=1, colour="RAL 1003", offered=False,
    about="A quiet generator in its box, doors on both sides.")
