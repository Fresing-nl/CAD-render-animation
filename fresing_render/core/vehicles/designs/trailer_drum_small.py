"""One line of wheels, a frame open at the rear: town cables from a drum of 2.8 m. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_drum_small", "Trailer for a cable drum of 2.8 m", "trailer_drawbar", {
    "edge": (), "frame": "drum_frame", "coupling": "drum_bar", "front": "drum_front", "body": "bare", "load": "one_drum",
    "load_across": 2.8, "load_wide": 1.4, "load_full": "half", "axles": 1, "permit": "yes", "axle": "drum_axle",
    "tyre": "235/75R17.5x2", "stand": "drum_leg", "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 1023", offered=False,
    about="One line of wheels, a frame open at the rear: town cables from a drum of 2.8 m.")
