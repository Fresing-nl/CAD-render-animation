"""Road works, board with an arrow (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_site_arrow", "Road works, board with an arrow", "trailer_site", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "arrow_board", "axle": "beside",
    "tyre": "155/80R13", "axles": 1, "length": 1.8, "ahead": 1.2, "floor": 0.46, "width": 1.6, "body_height": 1.85},
    weight=1, colour="RAL 2011", offered=False,
    about="A board with lamps that says which way to pass.")
