"""Painted walls, a cover that rolls to the side. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_walking_painted", "Walking floor, painted", "semi_walking", {
    "frame": "ladder", "body": "walking", "body_skin": "painted", "body_goods": "grain", "length": 13.6, "axles": 3, "left": ("side_guard",),
    "right": ("side_guard",)},
    weight=1, colour="RAL 6018", offered=False, about="Painted walls, a cover that rolls to the side.")
