"""Steel pipes of 12 m in two layers on wooden battens, wedged and strapped. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_long_pipes", "Flat trailer with pipes", "semi_long", {
    "edge": (), "frame": "long_flat", "body": "open", "length": 15.0, "axles": 3, "spacing": 1.36,
    "load": "heavy_pipes", "load_length": 12.0, "load_thick": 0.6, "load_width": 2.4, "load_layers": "2", "front_edge": ("headboard",),
    "axle": "beam", "tyre": "385/65R22.5", "stand": "square", "steering": "led", "frame_paint": "body", "guards": "none",
    "lamps": "small"},
    weight=.4, colour="RAL 7016", offered=False,
    about="Steel pipes of 12 m in two layers on wooden battens, wedged and strapped.")
