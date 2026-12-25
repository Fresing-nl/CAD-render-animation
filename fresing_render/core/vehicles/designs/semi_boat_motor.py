"""Two beams, the keel on blocks between them, arms with pads that fit themselves to the hull: motor yachts to about 14 m. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_boat_motor", "Boat trailer for motor yachts", "semi_boat", {
    "frame": "boat_low", "front": "boat_neck", "axle": "arm", "tyre": "445/45R19.5", "lamps": "apart", "guards": "none", "frame_paint": "body", "steering": "self", 
    "body": "boat_arms", "permit": "yes", "load": "boat_motor", "load_length": 10.5, "length": 12.0},
    weight=1, colour="RAL 5003", offered=False,
    about="Two beams, the keel on blocks between them, arms with pads that fit themselves to the hull: motor yachts to about 14 m.")
