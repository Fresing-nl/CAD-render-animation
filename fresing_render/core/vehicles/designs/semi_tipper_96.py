"""A light aluminium box for grain, soil and light bulk. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tipper_96", "Tipper, box, 9.6 m", "semi_tipper", {
    "frame": "tipper", "body": "tipper_box", "body_height": 1.75, "length": 9.6, "axles": 3, "lamps": "strip"},
    weight=1.5, colour="RAL 9006", offered=False,
    about="A light aluminium box for grain, soil and light bulk.")
