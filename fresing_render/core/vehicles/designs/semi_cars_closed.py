"""Hard walls and a rear gate to drive in over: sports cars, prototypes, cars for a show. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_cars_closed", "Closed car transporter", "semi_cars", {
    "frame": "car_low", "front": "boat_neck", "axle": "arm", "tyre": "445/45R19.5", "lamps": "apart", "guards": "none", "frame_paint": "dark", "body": "car_box", "load": "none", "body_load": "low", "length": 13.6, "ahead": 1.65, "steering": "self", "axles": 2, "stand": "wheel"},
    weight=1, colour="RAL 9005", offered=False,
    about="Hard walls and a rear gate to drive in over: sports cars, prototypes, cars for a show.")
