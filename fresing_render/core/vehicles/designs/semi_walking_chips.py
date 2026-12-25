"""Wood chips up to the rim; three groups of planks push them out at the rear. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_walking_chips", "Walking floor, bare aluminium", "semi_walking", {
    "frame": "ladder", "body": "walking", "body_load": "full", "length": 13.6, "axles": 3, "left": ("side_guard",), "right": ("side_guard",)},
    weight=1.5, colour="RAL 9006", offered=False, about="Wood chips up to the rim; three groups of planks push them out at the rear.")
