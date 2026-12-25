"""Curtains, axles in the middle (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_centre_curtain", "Curtains, axles in the middle", "trailer_drawbar", {
    "coupling": "bar", "front": "level", "frame": "ladder", "body": "curtain", "length": 7.7, "ahead": 2.25, "axles": 2, "spacing": 1.81,
    "stand": "support", "lamps": "strip"},
    weight=1, colour="RAL 5005", offered=False,
    about="The usual one behind a truck: 7.7 m, curtains.")
