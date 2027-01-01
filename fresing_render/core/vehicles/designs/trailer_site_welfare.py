"""Welfare unit (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_site_welfare", "Welfare unit", "trailer_site", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "hut", "axle": "torsion",
    "tyre": "195/55R10", "axles": 2, "length": 3.8, "ahead": 1.5, "floor": 0.56, "width": 2.3, "body_height": 2.25, "body_use": "welfare",
    "body_look": "smooth"},
    weight=1, colour="RAL 6018", offered=False,
    about="A hut with its own power, a wash place and a table.")
