"""A long aluminium box, about 48 m3: grain, wood chips, scrap. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_tipper_105", "Tipper, box, 10.5 m", "semi_tipper", {
    "frame": "tipper", "body": "tipper_box", "body_height": 1.95, "length": 10.5, "axles": 3, "lamps": "strip"},
    weight=1.5, colour="RAL 5015", offered=False,
    about="A long aluminium box, about 48 m3: grain, wood chips, scrap.")
