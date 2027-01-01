"""The hub the blades are bolted to, low enough to pass under bridges. (task 0884n)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_wind_hub", "Hub on a deep loader", "semi_wind", {
    "frame": "well", "front": "goose", "body": "open", "load": "hub", "load_shell": "yes", "bed": 7.55, "floor": 0.375, "ahead": 1.15, "neck": 3.45, "width": 2.74, "axles": 4, "spacing": 1.36, "tyre": "235/75R17.5x2",
    "guards": "none", "stand": "ram", "legs_at": 2.50, "steering": "led", "permit": "yes", "edge": ("rings",), "lamps": "small", "frame_paint": "body", "rear": ("beacons_rear",)},
    weight=0.7, colour="RAL 3020", offered=False,
    about="The hub the blades are bolted to, low enough to pass under bridges.")
