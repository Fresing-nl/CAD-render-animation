"""The largest that goes behind a truck: up to about 30 t. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_machine_four", "Machine trailer, two and three axles", "trailer_machine", {
    "coupling": "drawbar", "frame": "machine", "front": "level", "tyre": "235/75R17.5x2", "guards": "none", "lamps": "small", "frame_paint": "body", "body": "open", "load": "excavator", "load_tonnes": 22.0, "rear": ("ramps",), "edge": ("rings",), "length": 11.66, "axles": 3, "axles_front": 2, "stand": "none", "permit": "yes"},
    weight=1, colour="RAL 3020", offered=False,
    about="The largest that goes behind a truck: up to about 30 t.")
