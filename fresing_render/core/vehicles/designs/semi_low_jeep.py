"""Two lines before the deep bed and five behind it: a transformer or a big digger of 60 to 80 tonnes. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_low_jeep", "Deep loader with a bogie before the bed", "semi_low", {
    "edge": (), "frame": "deep_pull", "front": "heavy", "body": "open", "bed": 7.5, "floor": 0.4,
    "width": 2.75, "axles_front": 2, "axles": 5, "spacing": 1.36, "permit": "yes", "load": "heavy_transformer",
    "load_length": 6.0, "load_height": 3.2, "axle": "low_arm", "tyre": "235/75R17.5x2", "stand": "none", "steering": "led",
    "neck": 3.9, "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 3000", offered=False,
    about="Two lines before the deep bed and five behind it: a transformer or a big digger of 60 to 80 tonnes.")
