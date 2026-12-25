"""A flat bed with aluminium boards that fold down field by field: building materials, steel, machines. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_flat_boards", "Flat bed with drop boards", "semi_flat", {
    "frame": "ladder", "body": "boards", "body_height": .60, "length": 13.6, "ahead": 1.6, "axles": 3, "lamps": "strip"},
    weight=1, colour="RAL 5010", offered=False,
    about="A flat bed with aluminium boards that fold down field by field: building materials, steel, machines.")
