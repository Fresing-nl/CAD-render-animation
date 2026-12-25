"""The machine house of a wind turbine, 70 t, on ten lines of heavy modules. (task 0884n)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_wind_nacelle", "Machine house on modules", "semi_wind", {
    "frame": "modules", "front": "heavy", "neck": 3.9, "body": "open", "load": "nacelle", "axles": 10, "axles_front": 0, "axle": "swing", "tyre": "215/75R17.5x2", "permit": "yes", "guards": "none", "lamps": "small", "stand": "prop", "frame_paint": "body", "steering": "lines",
    "neck_things": ("beacons_neck",), "rear": ("beacons_rear",)},
    weight=0.7, colour="RAL 5012", offered=False,
    about="The machine house of a wind turbine, 70 t, on ten lines of heavy modules.")
