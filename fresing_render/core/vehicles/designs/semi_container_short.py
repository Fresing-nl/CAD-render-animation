"""Short, straight and high, two axles with twin wheels: one heavy 20 ft box (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_container_short", "Container chassis, 20 ft", "semi_container", {
    "frame": "container_straight", "body": "bare", "load": "c20", "frame_paint": "body", "length": 7.61, "floor": 1.35, "ahead": 0.86, "width": 2.5, "axles": 2,
    "spacing": 1.36, "overhang": 1.44, "tyre": "295/80R22.5x2", "guards": "wide", "stand": "wheel", "legs_at": 1.75, "left": (("side_guard", {"bars": "3"}),),
    "right": (("side_guard", {"bars": "3"}),), "under": (("air_tanks", {"number": "1"}),), "lamps": "old"},
    weight=1, colour="RAL 2002",
    about="Short, straight and high, two axles with twin wheels: one heavy 20 ft box.")
