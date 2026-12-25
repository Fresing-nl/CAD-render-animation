"""Farm tipper (task 0884i). Real sizes: tasks/0884/REF-trailers.md."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_farm_tipper", "Farm tipper", "trailer_farm", {
    "coupling": "bar", "front": "level", "frame": "farm", "body": "farm_tipper", "length": 6.5, "ahead": 1.6, "axle": "leaf", "axles": 2,
    "floor": 1.25, "width": 2.4, "body_height": 1.5, "tyre": "560/60R22.5", "body_filled": "soil"},
    weight=1, colour="RAL 6010", offered=False,
    about="Tips to the rear, two axles.")
