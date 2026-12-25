"""A link trailer: its fifth wheel carries the next one (task 0884a)."""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_link_box", "Link trailer with a box", "trailer_link", {
    "frame": "link", "body": "box", "length": 11.47, "ahead": 1.14, "axles": 2, "overhang": 0.92, "legs_at": 2.4, "long_set": "yes", "lamps": "strip"},
    weight=1, colour="RAL 5010", offered=False,
    about="A box of 7.8 m before the wheels, a fifth wheel over them for a second semi-trailer, up to 25.25 m.")
