"""Light tower (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_site_light", "Light tower", "trailer_site", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "light_tower", "axle": "beside",
    "tyre": "155/80R13", "axles": 1, "length": 1.8, "ahead": 1.15, "floor": 0.46, "width": 1.5, "body_height": 1.85},
    weight=1, colour="RAL 1003", offered=False,
    about="A mast that slides up to 7 m, four legs, LED lamps.")
