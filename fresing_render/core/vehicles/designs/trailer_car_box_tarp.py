"""Box with a high tarpaulin, two axles (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_box_tarp", "Box with a high tarpaulin, two axles", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "small_box", "axle": "beside",
    "tyre": "155/80R13", "axles": 2, "length": 2.75, "ahead": 1.3, "floor": 0.58, "width": 1.4, "body_height": 0.4, "body_top": "high"},
    weight=1, colour="RAL 7016", offered=False,
    about="A longer box under a tarpaulin on bows.")
