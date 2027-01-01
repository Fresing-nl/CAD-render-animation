"""The root on a small dolly, the far end on one that steers itself: the blade is all there is between them. (task 0884n)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_wind_dollies", "Blade between two dollies", "semi_wind", {
    "frame": "wind_dollies", "front": "wind_jeep", "axle": "swing", "tyre": "235/75R17.5x2", "permit": "yes", "guards": "none", "lamps": "small", "stand": "none", "frame_paint": "body",
    "body": "wind_root_tip", "load": "wind_blade", "load_length": 74.0, "axles": 5, "rear": ("beacons_rear",)},
    weight=1, colour="RAL 2004", offered=False,
    about="The root on a small dolly, the far end on one that steers itself: the blade is all there is between them.")
