"""Two decks behind the neck, 4.88 m high: as in Great Britain, where no law says 4 m. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_box_double", "Two decks, 4.88 m high", "semi_box", {
    "frame": "step", "front": "step", "frame_slope": "wall", "tyre": "235/75R17.5x2", "guards": "none", "steering": "led", "steered": 2,
    "lamps": "small", "axles": 3, "spacing": 1.31, "body": "box_step", "body_decks": "2", "body_tall": "yes", "body_walls": "posts", "length": 13.47,
    "floor": 0.92, "ahead": 1.5, "neck": 2.62, "neck_z": 1.36, "body_height": 3.96, "overhang": 1.45, "legs_at": 2.2, "left": ("side_guard",),
    "right": ("side_guard",)},
    weight=0.4, colour="RAL 6005", offered=False, about="Two decks behind the neck, 4.88 m high: as in Great Britain, where no law says 4 m.")
