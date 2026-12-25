"""A long level wooden bed at 1.26 m, headboard, stakes and lashing rings: steel, timber, machines in crates (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_flat_long", "Flat bed with stakes", "semi_flat", {
    "frame": "ladder", "body": "open", "frame_paint": "body", "length": 13.6, "floor": 1.26, "ahead": 1.6, "axles": 3, "overhang": 3.08, "guards": "each",
    "legs_at": 2.5, "left": ("tool_box", "side_guard"), "right": ("side_guard",), "under": ("spare_wheel", "air_tanks"),
    "front_things": (("headboard", {"high": 1.25}),), "edge": ("stakes", "rings"), "lamps": "round"},
    weight=2, colour="RAL 3003",
    about="A long level wooden bed at 1.26 m, headboard, stakes and lashing rings: steel, timber, machines in crates.")
