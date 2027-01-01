"""Its neck comes off, so machines drive on from the front; the bed lies 0.40 m above the road and pulls out by 6 m. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_low_neck", "Deep loader that pulls out", "semi_low", {
    "edge": (), "frame": "deep_pull", "front": "goose_off", "body": "open", "bed": 7.5, "floor": 0.4,
    "width": 2.75, "axles": 3, "spacing": 1.36, "permit": "yes", "axle": "low_arm", "tyre": "235/75R17.5x2",
    "stand": "ram", "steering": "led", "neck": 3.4, "legs_at": 2.42, "frame_paint": "body", "guards": "none",
    "lamps": "small"},
    weight=.4, colour="RAL 1028", offered=False,
    about="Its neck comes off, so machines drive on from the front; the bed lies 0.40 m above the road and pulls out by 6 m.")
