"""Car trailer (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_carrier", "Car trailer", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "car_tracks", "axle": "beside",
    "tyre": "195/55R10", "axles": 2, "length": 4.5, "ahead": 1.5, "floor": 0.5, "width": 1.9},
    weight=1, colour="RAL 9006", offered=False,
    about="Two tracks, a winch, ramps kept under the bed.")
