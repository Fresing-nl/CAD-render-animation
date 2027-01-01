"""A flat bed with a trough of steel along its middle for steel coils; covers make it flat for other loads. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_flat_coil", "Flat bed with a coil well", "semi_flat", {
    "frame": "coil_deep", "body": "open", "load": "coils", "load_number": 2, "length": 13.6, "ahead": 1.6, "axles": 3, "edge": ("stakes",), "lamps": "round"},
    weight=1, colour="RAL 7016", offered=False,
    about="A flat bed with a trough of steel along its middle for steel coils; covers make it flat for other loads.")
