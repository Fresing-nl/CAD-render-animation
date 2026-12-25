"""Its rear frame slides out for longer logs. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_timber_pull", "Timber trailer that pulls out", "semi_timber", {
    "frame": "bunks", "body": "bunks", "load": "logs", "load_cut": "6", "body_bays": 2, "length": 11.5, "pull": 2.5, "axles": 3, "lamps": "strip", "permit": "yes"},
    weight=0.5, colour="RAL 3003", offered=False,
    about="Its rear frame slides out for longer logs.")
