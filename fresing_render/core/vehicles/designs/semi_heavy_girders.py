"""A transformer of 200 tonnes and more stands low between two steel girders, on two groups of ten lines. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_heavy_girders", "Two girders with the load between them", "semi_heavy", {
    "edge": (), "frame": "girders", "coupling": "module_bar", "front": "bar_front", "body": "open", "bed": 11.0,
    "axles_front": 10, "axles": 10, "permit": "yes", "load": "heavy_transformer", "load_length": 10.0, "load_width": 3.8,
    "load_height": 4.4, "axle": "swing", "tyre": "215/75R17.5x2", "stand": "none", "steering": "lines", "spacing": 1.5,
    "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 1007", offered=False,
    about="A transformer of 200 tonnes and more stands low between two steel girders, on two groups of ten lines.")
