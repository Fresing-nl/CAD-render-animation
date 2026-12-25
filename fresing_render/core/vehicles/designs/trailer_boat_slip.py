"""Hot-dip galvanised, goes into the water whole; two posts show where it is. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_boat_slip", "Slipway trailer", "trailer_boat", {
    "coupling": "bar", "frame": "boat_slip", "front": "level", "axle": "arm", "tyre": "445/45R19.5", "lamps": "apart", "guards": "none", "frame_paint": "body", "stand": "support", 
    "body": "boat_arms", "load": "boat_work", "load_length": 8.5, "length": 8.0, "body_look": "screw", "body_guides": "yes", "frame_skin": "galv", "load_colour": "trailer", "permit": "yes"},
    weight=1, colour="RAL 5010", offered=False,
    about="Hot-dip galvanised, goes into the water whole; two posts show where it is.")
