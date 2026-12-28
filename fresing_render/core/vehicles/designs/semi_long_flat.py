"""A flat bed of 13.6 m that pulls out to 21.6 m: long beams, pipes, frames. The last axle steers (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_long_flat", "Extendable flat bed", "semi_long", {
    "frame": "extend", "body": "open", "frame_paint": "body", "length": 13.6, "floor": 1.27, "ahead": 1.6, "axles": 3, "overhang": 2.03, "rim": "alu", "guards": "wide",
    "legs_at": 2.55, "steering": "self", "steered": 1, "pulled": 8.0, "left": ("tool_box", "side_guard"), "right": ("side_guard",),
    "front_things": (("headboard", {"high": 1.0}),), "edge": ("rings",), "lamps": "strip"},
    weight=2, colour="RAL 5005",
    about="A flat bed of 13.6 m that pulls out to 21.6 m: long beams, pipes, frames. The last axle steers.")
