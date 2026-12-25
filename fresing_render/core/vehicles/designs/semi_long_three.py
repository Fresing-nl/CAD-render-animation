"""13.6 m on the road empty, up to 44 m pulled out: beams, columns, long pipes. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_long_three", "Flat trailer that pulls out three times", "semi_long", {
    "edge": (), "frame": "long_flat", "body": "open", "length": 13.6, "frame_tubes": "3", "axles": 4,
    "spacing": 1.81, "tyre": "385/65R22.5", "pulled": 27.0, "permit": "yes", "axle": "beam", "stand": "square",
    "steering": "led", "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 5015", offered=False,
    about="13.6 m on the road empty, up to 44 m pulled out: beams, columns, long pipes.")
