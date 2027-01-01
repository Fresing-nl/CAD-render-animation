"""Holds a blade by its root alone, raises it up to 60 degrees and turns it: over houses and round tight bends. (task 0884n)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_wind_lifter", "Blade lifter", "semi_wind", {
    "frame": "modules", "front": "heavy", "neck": 3.9, "axle": "swing", "tyre": "215/75R17.5x2", "permit": "yes", "guards": "none", "lamps": "small", "stand": "prop", "frame_paint": "body",
    "body": "wind_lifter", "load": "wind_blade", "load_length": 74.0, "axles": 10, "axles_front": 0, "steering": "lines", "neck_things": ("beacons_neck",), "rear": ("beacons_rear",)},
    weight=0.6, colour="RAL 1028", offered=False,
    about="Holds a blade by its root alone, raises it up to 60 degrees and turns it: over houses and round tight bends.")
