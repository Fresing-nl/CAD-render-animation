"""A box on two decks for town, the lower one between the wheels (task 0884e)."""
from ..trailer_frame import start

DESIGN = start("semi_box_low", "Box on two decks, low between the wheels", "semi_box", {"frame": "sunk", "front": "sunk", "axle": "stub", "tyre": "385/55R22.5", "body": "box_low", "body_side": "right", "length": 13.25, "floor": .30, "ahead": 1.35, "axles": 2, "steering": "led", "steered": 2, "guards": "none", "lamps": "small",
    "width": 2.55, "stand": "square"}, weight=.6, colour="RAL 7016", offered=False, about="Two decks of 1.81 m under 4.00 m: the lower one lies between the wheels, a platform at the rear lifts to both.")
