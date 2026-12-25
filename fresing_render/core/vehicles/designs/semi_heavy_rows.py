"""Two rows of ten lines each, 6 m wide, on a drawbar: transformers and machines of 250 tonnes and more. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_heavy_rows", "Heavy modules, two rows side by side", "semi_heavy", {
    "edge": (), "frame": "module_rows", "coupling": "module_bar", "front": "bar_front", "body": "open", "frame_side": "two",
    "width": 6.0, "axles": 10, "permit": "yes", "load": "heavy_transformer", "load_length": 10.0, "load_width": 4.4,
    "load_height": 4.5, "axle": "swing", "tyre": "215/75R17.5x2", "stand": "none", "steering": "lines", "spacing": 1.5,
    "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 1003", offered=False,
    about="Two rows of ten lines each, 6 m wide, on a drawbar: transformers and machines of 250 tonnes and more.")
