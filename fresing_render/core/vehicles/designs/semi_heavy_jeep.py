"""It goes between the truck and a heavy trailer and takes part of its front. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_heavy_jeep", "Jeep dolly with two axles", "semi_heavy", {
    "edge": (), "frame": "jeep", "body": "bare", "axles": 2, "permit": "yes", "axle": "low_arm",
    "tyre": "235/75R17.5x2", "stand": "none", "front": "jeep_front", "steering": "led", "frame_paint": "body", "guards": "none",
    "lamps": "small"},
    weight=.4, colour="RAL 9005", offered=False,
    about="It goes between the truck and a heavy trailer and takes part of its front.")
