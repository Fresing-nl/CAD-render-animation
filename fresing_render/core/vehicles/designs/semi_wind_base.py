"""The lowest, heaviest piece of a tower with its door, low between two groups of axles. (task 0884n)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_wind_base", "Foot of a tower in a deep bed", "semi_wind", {
    "frame": "bridge", "front": "heavy", "neck": 3.9, "body": "open", "load": "wind_tower_low", "load_length": 12.6, "load_low": 4.3, "load_high": 4.3, "load_door": "yes", "bed": 15.4, "floor": .52, "axles": 7, "axles_front": 3, "axle": "swing", "tyre": "215/75R17.5x2", "permit": "yes", "guards": "none", "lamps": "small", "stand": "prop", "frame_paint": "body", "steering": "lines",
    "rear": ("beacons_rear",)},
    weight=0.6, colour="RAL 6029", offered=False,
    about="The lowest, heaviest piece of a tower with its door, low between two groups of axles.")
