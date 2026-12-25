"""A dolly: a fifth wheel on a drawbar (task 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_dolly", "Dolly for a semi-trailer", "trailer_link", {
    "coupling": "bar", "front": "level", "frame": "dolly", "body": "bare", "length": 2.82, "ahead": 2.6, "axles": 2, "overhang": 0.92, "stand": "support",
    "long_set": "yes", "lamps": "small"},
    weight=1, colour="RAL 7021", offered=False,
    about="A fifth wheel on a drawbar: a truck pulls a semi-trailer with it, up to 25.25 m.")
