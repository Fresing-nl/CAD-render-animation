"""Two clamps hold the flanges, the tower itself is all there is between them. (task 0884n)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_wind_tower", "Piece of a tower between two adapters", "semi_wind", {
    "frame": "wind_ends", "front": "wind_jeep", "axle": "swing", "tyre": "215/75R17.5x2", "permit": "yes", "guards": "none", "lamps": "small", "stand": "none", "frame_paint": "body",
    "body": "wind_adapters", "load": "wind_tower", "load_length": 28.0, "rear": ("beacons_rear",)},
    weight=1, colour="RAL 3020", offered=False,
    about="Two clamps hold the flanges, the tower itself is all there is between them.")
