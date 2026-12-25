"""Two cranes slide to the container's ends and put it on the ground beside the trailer, or on another one. (task 0884f)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_container_side", "Side loader with its own cranes", "semi_container", {
    "frame": "side_loader", "body": "side_cranes", "load": "c40", "axles": 3, "guards": "each", "lamps": "round"},
    weight=0.5, colour="RAL 2004", offered=False,
    about="Two cranes slide to the container's ends and put it on the ground beside the trailer, or on another one.")
