"""A bridge beam of 32 m on two turning beams, five lines under its rear end. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_long_beam", "Long trailer with a concrete beam", "semi_long", {
    "edge": (), "frame": "pole_dolly", "front": "on_fifth", "body": "saddles", "load": "concrete_beam", "load_length": 32.0,
    "load_high": 1.8, "axles": 5, "permit": "yes", "axle": "low_arm", "tyre": "235/75R17.5x2", "stand": "none",
    "steering": "bogie", "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 9010", offered=False,
    about="A bridge beam of 32 m on two turning beams, five lines under its rear end.")
