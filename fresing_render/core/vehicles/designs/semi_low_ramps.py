"""A deck of 9.3 m at 0.86 m over the wheels, two ramps: machines on tracks and wheels drive on by themselves (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_low_ramps", "Low loader with ramps", "semi_low", {
    "frame": "step", "front": "step", "frame_slope": "slope", "body": "open", "frame_paint": "body", "length": 13.5, "floor": 0.86, "ahead": 1.5, "neck": 2.7,
    "neck_z": 1.33, "axles": 3, "spacing": 1.36, "overhang": 1.73, "tyre": "235/75R17.5x2", "guards": "none", "legs_at": 2.3, "steering": "self", "steered": 1,
    "permit": "yes", "left": ("tool_box", ("side_guard", {"bars": "1"})), "right": (("side_guard", {"bars": "1"}),), "neck_things": ("power_unit",), "rear": ("ramps",),
    "edge": ("rings",), "lamps": "small"},
    weight=2, colour="RAL 1028",
    about="A deck of 9.3 m at 0.86 m over the wheels, two ramps: machines on tracks and wheels drive on by themselves.")
