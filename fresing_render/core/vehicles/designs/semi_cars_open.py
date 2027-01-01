"""Two decks in pieces that tilt for the cars on them, one car over the neck: up to seven. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("semi_cars_open", "Car transporter on two decks", "semi_cars", {
    "frame": "car_low", "front": "boat_neck", "axle": "arm", "tyre": "445/45R19.5", "lamps": "apart", "guards": "none", "frame_paint": "body", "body": "car_decks", "load": "none", "length": 13.6, "ahead": 1.65, "steering": "self", "axles": 2, "stand": "wheel"},
    weight=1, colour="RAL 5010", offered=False,
    about="Two decks in pieces that tilt for the cars on them, one car over the neck: up to seven.")
