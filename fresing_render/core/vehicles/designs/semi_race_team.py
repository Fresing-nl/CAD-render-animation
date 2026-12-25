"""Cars above, a workshop below, an office over the neck; one side slides out, an awning on the other. (task 0884e)"""
from ..trailer_frame import start

DESIGN = start("semi_race_team", "Cars, workshop and office", "semi_race", {
    "frame": "step", "front": "step", "frame_slope": "wall", "tyre": "235/75R17.5x2", "guards": "none", "steering": "led", "steered": 2,
    "lamps": "small", "axles": 3, "spacing": 1.31, "body": "race", "length": 13.40, "left": (("lockers", {"length": 2.4}),), "right": ("lockers",), "floor": 0.92, "ahead": 1.5, "neck": 3.0, "neck_z": 1.36,
    "overhang": 1.45, "legs_at": 2.3},
    weight=1, colour="RAL 3020", offered=False, about="Cars above, a workshop below, an office over the neck; one side slides out, an awning on the other.")
