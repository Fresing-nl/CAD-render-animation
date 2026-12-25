"""Bale trailer (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_farm_bales", "Bale trailer", "trailer_farm", {
    "coupling": "bar", "front": "level", "frame": "farm", "body": "bale_bed", "length": 9.9, "ahead": 1.6, "axle": "leaf", "axles": 2,
    "floor": 1.1, "width": 2.48, "body_height": 1.5, "tyre": "385/65R22.5", "load": "bales"},
    weight=1, colour="RAL 3002", offered=False,
    about="A flat bed 9.9 m long, a rack at each end.")
