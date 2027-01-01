"""Long bunks along the bottom: the boat slides on from the water and off again. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_boat_rib", "Trailer for inflatables and lifeboats", "trailer_boat", {
    "coupling": "bar", "frame": "boat_slip", "front": "level", "axle": "arm", "tyre": "445/45R19.5", "lamps": "apart", "guards": "none", "frame_paint": "body", "stand": "support", 
    "body": "boat_bunks", "load": "boat_rib", "load_length": 7.5, "load_width": 2.55, "length": 7.6, "axles": 2, "frame_skin": "galv"},
    weight=1, colour="RAL 2004", offered=False,
    about="Long bunks along the bottom: the boat slides on from the water and off again.")
