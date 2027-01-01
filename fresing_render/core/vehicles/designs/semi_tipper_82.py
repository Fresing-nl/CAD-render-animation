"""The usual length for sand, gravel and asphalt. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tipper_82", "Tipper, half round, 8.2 m", "semi_tipper", {
    "frame": "tipper", "body": "tipper_round", "length": 8.2, "axles": 3, "lamps": "round"},
    weight=2, colour="RAL 6018", offered=False,
    about="The usual length for sand, gravel and asphalt.")
