"""A low drawbar trailer with its axles in the middle, behind a truck that carries logs too. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_timber", "Timber trailer behind a truck", "trailer_drawbar", {
    "frame": "bunks", "body": "bunks", "load": "logs", "coupling": "bar", "stand": "support", "front": "level", "length": 7.6, "floor": 1.0, "axles": 2, "lamps": "round"},
    weight=1, colour="RAL 6005", offered=False,
    about="A low drawbar trailer with its axles in the middle, behind a truck that carries logs too.")
