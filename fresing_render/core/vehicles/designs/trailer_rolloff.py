"""Rails with a roll-off container (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_rolloff", "Rails with a roll-off container", "trailer_drawbar", {
    "coupling": "bar", "front": "level", "frame": "rolloff", "body": "roll_container", "length": 6.7, "ahead": 2.0, "axles": 2, "spacing": 1.81,
    "stand": "support", "lamps": "round", "body_height": 1.6},
    weight=1, colour="RAL 2011", offered=False,
    about="The truck's hook pushes its second container onto it.")
