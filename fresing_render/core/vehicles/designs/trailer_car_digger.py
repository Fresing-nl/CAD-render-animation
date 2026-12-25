"""Trailer for a small excavator (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_car_digger", "Trailer for a small excavator", "trailer_car", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "digger_bed", "axle": "beside",
    "tyre": "195/70R14", "axles": 2, "length": 3.66, "ahead": 1.5, "floor": 0.42, "width": 1.84, "body_height": 0.2, "load": "digger"},
    weight=1, colour="RAL 2009", offered=False,
    about="A low steel bed, a ramp behind, a rest for the bucket.")
