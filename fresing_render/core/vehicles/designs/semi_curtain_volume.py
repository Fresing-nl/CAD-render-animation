"""A thin bed on low tyres: about 2.85 m high inside under 4.00 m, the roof lifts for loading. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_curtain_volume", "Curtains, high volume", "semi_curtain", {
    "frame": "ladder_low", "tyre": "445/45R19.5", "body": "curtain", "body_roof": "lift", "body_cloth": "clean", "length": 13.6, "floor": 1.06, "ahead": 1.6,
    "coupling_z": 0.99, "body_height": 2.94, "axles": 3, "left": ("side_guard",), "right": ("side_guard",)},
    weight=1.5, colour="RAL 5012", offered=False, about="A thin bed on low tyres: about 2.85 m high inside under 4.00 m, the roof lifts for loading.")
