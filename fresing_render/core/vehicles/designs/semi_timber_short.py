"""Bunks with steel stakes for logs of 2 to 6 m, up to four piles one behind the other. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_timber_short", "Timber trailer for short wood", "semi_timber", {
    "frame": "bunks", "body": "bunks", "load": "logs", "length": 13.6, "axles": 3, "lamps": "round"},
    weight=1, colour="RAL 6005", offered=False,
    about="Bunks with steel stakes for logs of 2 to 6 m, up to four piles one behind the other.")
