"""The fin of a sailing yacht goes down between the beams, so that boat and trailer stay low enough for the road. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_boat_sail", "Boat trailer with a keel well", "semi_boat", {
    "frame": "boat_well", "front": "boat_neck", "axle": "arm", "tyre": "445/45R19.5", "lamps": "apart", "guards": "none", "frame_paint": "body", "steering": "self", 
    "body": "boat_arms", "permit": "yes", "load": "boat_sail", "load_length": 10.5, "load_colour": "dark"},
    weight=1, colour="RAL 7016", offered=False,
    about="The fin of a sailing yacht goes down between the beams, so that boat and trailer stay low enough for the road.")
