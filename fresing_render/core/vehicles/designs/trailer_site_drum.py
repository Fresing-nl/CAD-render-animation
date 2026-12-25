"""Cable drum trailer (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_site_drum", "Cable drum trailer", "trailer_site", {
    "coupling": "ball", "front": "level", "frame": "light_frame", "stand": "jockey", "lamps": "small", "body": "drum_carrier", "axle": "beside",
    "tyre": "195/70R14", "axles": 2, "length": 2.6, "ahead": 1.6, "floor": 0.5, "width": 1.88, "body_across": 1.8},
    weight=1, colour="RAL 2004", offered=False,
    about="Two arms swing the drum up off the road.")
