"""Pulls out as far as the yacht asks: 13.6 m empty, up to about 20 m. With a permit. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_boat_long", "Boat trailer that pulls out, for large yachts", "semi_boat", {
    "frame": "boat_low", "front": "boat_neck", "axle": "arm", "tyre": "445/45R19.5", "lamps": "apart", "guards": "none", "frame_paint": "body", "steering": "self", 
    "body": "boat_arms", "load": "boat_motor", "load_length": 15.5, "load_look": "cabin", "load_cover": "on", "permit": "yes", "axles": 3},
    weight=1, colour="RAL 3003", offered=False,
    about="Pulls out as far as the yacht asks: 13.6 m empty, up to about 20 m. With a permit.")
