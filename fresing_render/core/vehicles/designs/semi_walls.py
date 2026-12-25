"""Factory-made walls stand upright on a rack in an open well, held by arms from both sides. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_walls", "Inloader for concrete walls", "semi_upright", {
    "frame": "inloader", "body": "inloader_open", "load": "concrete", "lamps": "apart", "axle": "arm", "tyre": "385/55R22.5", "axles": 3},
    weight=1, colour="RAL 1018", offered=False,
    about="Factory-made walls stand upright on a rack in an open well, held by arms from both sides.")
