"""Two lines in front, five behind, a bed of 7 m at 0.52 m between them: the tallest and heaviest single pieces (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_heavy_bridge", "Heavy modules with a deep bed", "semi_heavy", {
    "frame": "bridge", "front": "heavy", "axle": "swing", "body": "open", "frame_paint": "body", "bed": 9.6, "floor": 0.52, "ahead": 1.1, "neck": 3.35, "width": 3.0,
    "axles": 5, "axles_front": 2, "spacing": 1.5, "tyre": "215/75R17.5x2", "guards": "none", "stand": "prop", "legs_at": 3.0, "steering": "lines", "permit": "yes",
    "edge": ("rings",), "lamps": "small"},
    weight=1, colour="RAL 5012",
    about="Two lines in front, five behind, a bed of 7 m at 0.52 m between them: the tallest and heaviest single pieces.")
