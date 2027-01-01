"""Two turning beams on a telescopic boom, 13.7 m to 25.7 m, all wheels steer: masts, tubes, blades (task 0836d1, a start since 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_long_pole", "Extendable pole trailer", "semi_long", {
    "frame": "pole", "front": "platform", "frame_tubes": "2", "body": "bolsters", "frame_paint": "body", "length": 13.65, "ahead": 1.45, "neck": 2.6, "neck_z": 1.36,
    "axles": 3, "spacing": 1.36, "overhang": 1.03, "tyre": "235/75R17.5x2", "guards": "none", "legs_at": 2.15, "steering": "bogie", "permit": "yes", "pulled": 12.0,
    "lamps": "small"},
    weight=1, colour="RAL 6029",
    about="Two turning beams on a telescopic boom, 13.7 m to 25.7 m, all wheels steer: masts, tubes, blades.")
