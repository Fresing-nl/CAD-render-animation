"""The whole cover on hoops pushes together to the front or the rear: a crane reaches the bed from three sides. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_curtain_cover", "Cover that slides together", "semi_curtain", {
    "frame": "ladder", "body": "cover", "body_load": "sheets", "length": 13.6, "axles": 3, "left": ("side_guard",), "right": ("side_guard",)},
    weight=1, colour="RAL 3020", offered=False, about="The whole cover on hoops pushes together to the front or the rear: a crane reaches the bed from three sides.")
