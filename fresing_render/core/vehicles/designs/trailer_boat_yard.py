"""A U that is open at the rear: it sinks, drives under a boat, its arms close and it lifts it. Behind a tractor on the yard. (task 0884h)"""
from __future__ import annotations

from ..trailer_frame import start

DESIGN = start("trailer_boat_yard", "Yard trailer, goes up and down", "trailer_boat", {
    "coupling": "yard_bar", "frame": "boat_yard", "front": "level", "axle": "lifted", "tyre": "445/45R19.5", "lamps": "apart", "guards": "none", "frame_paint": "body", "stand": "support", "body": "boat_yard", "permit": "yes", 
    "load_length": 11.0, "load": "boat_motor", "load_look": "fly"},
    weight=1, colour="RAL 1003", offered=False,
    about="A U that is open at the rear: it sinks, drives under a boat, its arms close and it lifts it. Behind a tractor on the yard.")
