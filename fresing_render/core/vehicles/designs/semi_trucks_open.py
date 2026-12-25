"""Two wheel troughs between the neck and the ramps; it pulls out for a coach of 12 m. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_trucks_open", "Semi-trailer for trucks and buses", "semi_trucks", {
    "frame": "trough", "front": "step", "tyre": "235/75R17.5x2", "guards": "none", "lamps": "small", "frame_paint": "body", "body": "open", "load": "truck", "rear": ("ramps",), "length": 13.5, "axles": 3, "permit": "yes", "steering": "self", "legs_at": 2.2, "ahead": 1.5},
    weight=1, colour="RAL 6024", offered=False,
    about="Two wheel troughs between the neck and the ramps; it pulls out for a coach of 12 m.")
