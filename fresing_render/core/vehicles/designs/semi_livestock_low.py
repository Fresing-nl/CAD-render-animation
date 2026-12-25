"""Four decks for pigs on a bed that steps down behind the neck. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_livestock_low", "Four decks, stepped down", "semi_livestock", {
    "frame": "step", "front": "step", "frame_slope": "wall", "tyre": "235/75R17.5x2", "guards": "none", "steering": "led", "steered": 2,
    "lamps": "small", "axles": 3, "spacing": 1.31, "body": "livestock", "body_decks": "4", "body_skin": "painted", "body_height": 3.06, "length": 13.47,
    "floor": 0.92, "ahead": 1.5, "neck": 2.62, "neck_z": 1.36, "overhang": 1.45, "legs_at": 2.2, "left": ("side_guard",), "right": ("side_guard",)},
    weight=1, colour="RAL 3003", offered=False, about="Four decks for pigs on a bed that steps down behind the neck.")
