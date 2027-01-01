"""Steel coils stand in a well of 7.23 m; the cloth roof slides open for a crane. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_curtain_coil", "Curtains, with a well for coils", "semi_curtain", {
    "frame": "coil", "frame_lids": "off", "body": "curtain", "body_load": "coils", "body_roof": "slide", "body_cloth": "old", "length": 13.6,
    "axles": 3, "left": ("side_guard",), "right": ("side_guard",)},
    weight=1, colour="RAL 5005", offered=False, about="Steel coils stand in a well of 7.23 m; the cloth roof slides open for a crane.")
