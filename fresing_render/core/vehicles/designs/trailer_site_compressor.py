"""Compressor (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_site_compressor", "Compressor", "trailer_site", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "compressor", "axle": "beside",
    "tyre": "155/80R13", "axles": 1, "length": 2.1, "ahead": 1.2, "floor": 0.4, "width": 1.23, "body_height": 0.86},
    weight=1, colour="RAL 1028", offered=False,
    about="Its whole hood lifts up; taps for the hoses behind.")
