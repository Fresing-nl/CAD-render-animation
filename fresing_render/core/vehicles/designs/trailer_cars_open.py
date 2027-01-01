"""The second half of a road train for cars: two decks, three or four cars, behind the car transporter truck. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_cars_open", "Car transporter behind a truck", "trailer_cars", {
    "coupling": "bar", "frame": "car_bar", "front": "level", "axle": "arm", "tyre": "445/45R19.5", "lamps": "apart", "guards": "none", "frame_paint": "body", "body": "car_decks", "load": "none", "length": 8.4, "axles": 2, "stand": "support"},
    weight=1, colour="RAL 3020", offered=False,
    about="The second half of a road train for cars: two decks, three or four cars, behind the car transporter truck.")
