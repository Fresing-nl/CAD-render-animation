"""Two drums of 3.6 m, their shaft along the trailer, on a narrow beam between eight lines. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_drum_beam", "Heavy modules with two cable drums", "semi_heavy", {
    "edge": (), "frame": "between", "coupling": "king_pin", "front": "heavy", "body": "open", "frame_kind": "drum",
    "bed": 13.0, "floor": 0.72, "axles_front": 3, "axles": 5, "permit": "yes", "load": "cable_drums",
    "load_count": "2", "load_across": 3.6, "load_wide": 2.6, "load_lies": "along", "load_build": "steel", "axle": "swing",
    "tyre": "215/75R17.5x2", "stand": "prop", "steering": "lines", "spacing": 1.5, "neck": 3.9, "frame_paint": "body",
    "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 5002", offered=False,
    about="Two drums of 3.6 m, their shaft along the trailer, on a narrow beam between eight lines.")
