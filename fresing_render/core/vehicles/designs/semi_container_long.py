"""A gooseneck chassis with low tyres: one 20, 40 or 45 ft container, also a high one within 4.00 m (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_container_long", "Container chassis, 20 to 45 ft", "semi_container", {
    "frame": "container", "body": "bare", "load": "c40", "frame_paint": "body", "length": 13.7, "floor": 1.09, "ahead": 1.7, "coupling_z": 1.08, "axles": 3,
    "overhang": 2.33, "tyre": "385/55R22.5", "guards": "each", "legs_at": 2.95, "steering": "self", "steered": 1, "left": ("tool_box", "side_guard"),
    "right": ("side_guard",), "under": ("air_tanks",), "lamps": "strip"},
    weight=3, colour="RAL 5010",
    about="A gooseneck chassis with low tyres: one 20, 40 or 45 ft container, also a high one within 4.00 m.")
