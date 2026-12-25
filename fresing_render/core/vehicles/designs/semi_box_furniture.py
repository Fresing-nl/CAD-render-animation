"""A low bed behind the neck, doors in both sides, room under the same roof for what is big and light. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_box_furniture", "For furniture, stepped down", "semi_box", {
    "frame": "step", "front": "step", "frame_slope": "wall", "tyre": "235/75R17.5x2", "guards": "none", "steering": "led", "steered": 2,
    "lamps": "small", "axles": 3, "spacing": 1.31, "body": "box_step", "body_walls": "smooth", "body_side": "both", "length": 13.47, "floor": 0.88,
    "ahead": 1.5, "neck": 2.62, "neck_z": 1.36, "overhang": 1.45, "legs_at": 2.2, "left": ("side_guard",), "right": ("side_guard",)},
    weight=0.7, colour="RAL 1018", offered=False, about="A low bed behind the neck, doors in both sides, room under the same roof for what is big and light.")
