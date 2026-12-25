"""Two arms lift the drum by its shaft; it turns on the trailer while the cable is pulled off. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_drum_big", "Trailer for one big cable drum", "trailer_drawbar", {
    "edge": (), "frame": "drum_frame", "coupling": "drum_bar", "front": "drum_front", "body": "bare", "load": "one_drum",
    "load_across": 4.2, "load_wide": 2.0, "axles": 2, "permit": "yes", "axle": "drum_axle", "tyre": "235/75R17.5x2",
    "stand": "drum_leg", "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 2004", offered=False,
    about="Two arms lift the drum by its shaft; it turns on the trailer while the cable is pulled off.")
