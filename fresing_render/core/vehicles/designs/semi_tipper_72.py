"""The shortest of four lengths: two axles, for sand and stone where there is little room. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tipper_72", "Tipper, half round, 7.2 m", "semi_tipper", {
    "frame": "tipper", "body": "tipper_round", "length": 7.2, "axles": 2, "lamps": "round"},
    weight=1, colour="RAL 2011", offered=False,
    about="The shortest of four lengths: two axles, for sand and stone where there is little room.")
