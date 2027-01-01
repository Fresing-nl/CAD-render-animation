"""A bed 0.84 m above the road that pulls out, four lines of small wheels and between them a well for a digger's arm. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_low_wells", "Low loader with a well for a digger's arm", "semi_low", {
    "edge": (), "frame": "low_well", "front": "step", "frame_boom": "well", "body": "open", "width": 2.75,
    "axles": 4, "spacing": 1.36, "rear": ("ramps_wide",), "steering": "led", "permit": "yes", "axle": "low_arm",
    "tyre": "235/75R17.5x2", "stand": "square", "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 2004", offered=False,
    about="A bed 0.84 m above the road that pulls out, four lines of small wheels and between them a well for a digger's arm.")
