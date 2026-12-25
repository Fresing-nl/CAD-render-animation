"""The load itself is the trailer: its front lies on the truck, its rear on a dolly with a motor that steers by itself. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_long_dolly", "Dolly that steers itself, the load between", "semi_long", {
    "edge": (), "frame": "pole_dolly", "front": "on_fifth", "body": "saddles", "load": "pole", "load_length": 30.0,
    "load_thick": 1.4, "axles": 4, "permit": "yes", "axle": "low_arm", "tyre": "235/75R17.5x2", "stand": "none",
    "steering": "bogie", "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 1021", offered=False,
    about="The load itself is the trailer: its front lies on the truck, its rear on a dolly with a motor that steers by itself.")
