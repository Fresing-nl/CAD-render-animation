"""Toilet trailer (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_site_toilet", "Toilet trailer", "trailer_site", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "hut", "axle": "torsion",
    "tyre": "195/55R10", "axles": 1, "length": 3.0, "ahead": 1.4, "floor": 0.56, "width": 2.1, "body_height": 2.2, "body_use": "toilet",
    "body_look": "smooth", "body_shutters": "no"},
    weight=1, colour="RAL 9010", offered=False,
    about="Toilets on wheels.")
