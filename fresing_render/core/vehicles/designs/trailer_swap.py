"""A swap body that the driver sets down on its own four legs. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_swap", "Drawbar trailer with a swap body", "trailer_drawbar", {
    "frame": "container_straight", "body": "bare", "load": "swap", "coupling": "bar", "stand": "support", "front": "level", "length": 7.45, "axles": 2, "floor": 1.18, "tyre": "385/55R22.5", "lamps": "round"},
    weight=1, colour="RAL 5010", offered=False,
    about="A swap body that the driver sets down on its own four legs.")
