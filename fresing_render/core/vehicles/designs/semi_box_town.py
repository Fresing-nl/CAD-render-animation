"""11 m with one axle: gets round the corners of a town; a roller door and a tail lift. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_box_town", "Box for town, one axle", "semi_box", {
    "frame": "ladder", "body": "box", "body_rear": "roller", "body_walls": "smooth", "length": 11.02, "ahead": 1.35, "axles": 1,
    "rear": ("tail_lift",), "body_height": 2.6, "legs_at": 2.4, "left": ("side_guard",), "right": ("side_guard",)},
    weight=0.8, colour="RAL 9010", offered=False, about="11 m with one axle: gets round the corners of a town; a roller door and a tail lift.")
