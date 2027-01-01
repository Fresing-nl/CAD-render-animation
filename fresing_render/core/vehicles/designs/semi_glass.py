"""The trailer lowers, drives backwards round a rack of glass and lifts it: no crane, no forklift. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_glass", "Inloader for glass", "semi_upright", {
    "frame": "inloader", "body": "inloader_closed", "load": "glass", "lamps": "apart", "axle": "arm", "tyre": "385/55R22.5", "axles": 3},
    weight=1, colour="RAL 9003", offered=False,
    about="The trailer lowers, drives backwards round a rack of glass and lifts it: no crane, no forklift.")
