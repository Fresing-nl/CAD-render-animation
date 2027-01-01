"""Drawbar trailer with its axles in the middle (task 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_centre_box", "Box, axles in the middle", "trailer_drawbar", {
    "coupling": "bar", "front": "level", "frame": "ladder", "body": "box", "length": 7.7, "ahead": 2.25, "axles": 2, "spacing": 1.81, "stand": "support",
    "lamps": "strip"},
    weight=1, colour="RAL 5010", offered=False,
    about="Two axles in the middle, a stiff drawbar: behind a truck with a box.")
