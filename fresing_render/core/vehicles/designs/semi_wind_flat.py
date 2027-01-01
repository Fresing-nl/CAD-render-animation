"""A flat bed that pulls out up to five times under a rotor blade; its rear wheels steer. (task 0884n)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_wind_flat", "Blade on a flat bed that pulls out", "semi_wind", {
    "frame": "wind_flat", "front": "wind_low", "axle": "swing", "tyre": "235/75R17.5x2", "permit": "yes", "guards": "none", "lamps": "small", "stand": "prop", "frame_paint": "body",
    "body": "wind_cradles", "load": "wind_blade", "load_length": 62.0, "edge": ("flags",), "rear": ("beacons_rear",)},
    weight=1, colour="RAL 5015", offered=False,
    about="A flat bed that pulls out up to five times under a rotor blade; its rear wheels steer.")
