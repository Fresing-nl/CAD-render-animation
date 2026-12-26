"""Behind a step the deck lies at 0.92 m, on small twin wheels: 9.35 m for tall machines (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_flat_step", "Flat bed with a low deck", "semi_flat", {
    "frame": "step", "front": "step", "frame_slope": "wall", "body": "open", "frame_paint": "body", "length": 13.47, "floor": 0.92, "ahead": 1.5, "neck": 2.62,
    "neck_z": 1.36, "axles": 3, "spacing": 1.31, "overhang": 1.45, "tyre": "235/75R17.5x2", "guards": "none", "legs_at": 2.2, "steering": "led", "steered": 2,
    "left": ("tool_box", ("side_guard", {"bars": "1"})), "right": (("side_guard", {"bars": "1"}),), "front_things": (("headboard", {"high": 0.62}),), "edge": ("rings",),
    "lamps": "small"},
    weight=1, colour="RAL 1007",
    about="Behind a step the deck lies at 0.92 m, on small twin wheels: 9.35 m for tall machines.")
