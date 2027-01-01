"""Three decks on a level bed, a ramp at the rear, a roof that lifts for air. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_livestock_three", "Three decks, bare aluminium", "semi_livestock", {
    "frame": "ladder", "body": "livestock", "length": 13.6, "axles": 3, "left": ("side_guard",), "right": ("side_guard",)},
    weight=1.5, colour="RAL 9006", offered=False, about="Three decks on a level bed, a ramp at the rear, a roof that lifts for air.")
