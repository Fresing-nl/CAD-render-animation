"""Horse trailer (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_horses", "Horse trailer", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "horse", "axle": "beside",
    "tyre": "195/70R14", "axles": 2, "length": 3.16, "ahead": 1.35, "floor": 0.5, "width": 1.67, "body_height": 2.18},
    weight=1, colour="RAL 5011", offered=False,
    about="Two stalls, a ramp behind, a door in front.")
