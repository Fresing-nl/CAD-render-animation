"""Tracks lie on boards beside a strong middle beam, the digger's arm in the well between the wheels. (task 0884g)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_low_digger", "Deep loader for diggers, open at the sides", "semi_low", {
    "edge": (), "frame": "deep_pull", "front": "goose_off", "body": "open", "frame_kind": "digger", "frame_boom": "well",
    "bed": 7.0, "floor": 0.45, "width": 3.0, "axles": 4, "spacing": 1.36, "permit": "yes",
    "axle": "low_arm", "tyre": "235/75R17.5x2", "stand": "ram", "steering": "led", "neck": 3.4, "legs_at": 2.42,
    "frame_paint": "body", "guards": "none", "lamps": "small"},
    weight=.4, colour="RAL 6018", offered=False,
    about="Tracks lie on boards beside a strong middle beam, the digger's arm in the well between the wheels.")
