"""Short with a 40 ft container behind it, 1.52 m longer for one of 45 ft; also 2 x 20 ft. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_container_pull", "Container chassis, pulls out from 40 to 45 ft", "semi_container", {
    "frame": "container_pull", "body": "bare", "load": "c45", "floor": 1.09, "axles": 3, "ahead": 1.75, "steering": "self", "steered": 1, "guards": "each", "lamps": "strip"},
    weight=2, colour="RAL 3020", offered=False,
    about="Short with a 40 ft container behind it, 1.52 m longer for one of 45 ft; also 2 x 20 ft.")
