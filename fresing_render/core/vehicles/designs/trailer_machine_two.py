"""A low bed with ramps behind a site truck: an excavator drives on by itself. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_machine_two", "Machine trailer, turning front axle", "trailer_machine", {
    "coupling": "drawbar", "frame": "machine", "front": "level", "tyre": "235/75R17.5x2", "guards": "none", "lamps": "small", "frame_paint": "body", "body": "open", "load": "excavator", "load_tonnes": 14.0, "rear": ("ramps",), "edge": ("rings",), "length": 10.2, "axles": 2, "axles_front": 1, "stand": "none", "permit": "yes"},
    weight=1, colour="RAL 1007", offered=False,
    about="A low bed with ramps behind a site truck: an excavator drives on by itself.")
