"""The wheels stand in wells in the floor, so the bed is only 0.71 m above the road: tall machines on wheels. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_low_wheels", "Low loader with its wheels in the floor", "semi_low", {
    "edge": (), "frame": "low_wheels", "front": "step", "body": "open", "width": 2.55, "axles": 3,
    "spacing": 1.36, "rear": ("ramps_wide",), "permit": "yes", "axle": "low_arm", "tyre": "235/75R17.5x2", "stand": "square",
    "steering": "led", "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 5010", offered=False,
    about="The wheels stand in wells in the floor, so the bed is only 0.71 m above the road: tall machines on wheels.")
