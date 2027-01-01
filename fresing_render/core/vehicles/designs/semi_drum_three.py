"""Three cable drums, each in a cradle with rollers: any of them turns on the trailer. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_drum_three", "Low loader with three cable drums", "semi_low", {
    "edge": (), "frame": "low_wheels", "front": "step", "body": "open", "length": 16.0, "width": 2.55,
    "axles": 4, "spacing": 1.36, "load": "cable_drums", "load_count": "3", "load_across": 2.6, "load_wide": 1.4,
    "permit": "yes", "axle": "low_arm", "tyre": "235/75R17.5x2", "stand": "square", "steering": "led", "frame_paint": "body",
    "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 6010", offered=False,
    about="Three cable drums, each in a cradle with rollers: any of them turns on the trailer.")
