"""Cable-pulling winch (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_site_winch", "Cable-pulling winch", "trailer_site", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "cable_winch", "axle": "beside",
    "tyre": "195/70R14", "axles": 1, "length": 2.5, "ahead": 1.4, "floor": 0.48, "width": 1.45},
    weight=1, colour="RAL 1007", offered=False,
    about="A winch that pulls cables into their ducts, held by two shields.")
