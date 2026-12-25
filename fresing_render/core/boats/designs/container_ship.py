"""Container ship (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "container_ship", "Container ship", "cargo", (120, 400, 300), ((140, 22, 11, 8.0), (172, 30, 16.8, 9.5), (222, 32.2, 18.9, 12), (299.9, 48.2, 24.8, 15), (366, 51, 30.2, 15.5), (400, 61.5, 33, 16)),
    usual={"hull_bow": "bulb", "hull_full": .66, "hull_middle": .18, "hull_fore": lambda L: max(8.5 + .055 * L, .07 * L), "hull_fore_high": 3.0, "house": "across", "house_at": lambda L: "aft", "house_x": None, "house_floors": lambda L: 4.4 + L / 55, "house_bridge": "closed", "funnel": "single", "deck": "cells", "load": "containers",
           "drive": "screws", "drive_count": 1, "ends": ["windlass", "foremast", "mooring"], "top": ["mast", "domes", "lifeboats"]},
    often={"hull": {"one": 1}, "house": {"across": 1}, "house_at": {"aft": 2, "middle": 1}, "deck": {"cells": 1}, "load": {"containers": 8, "none": 1}, "drive": {"screws": 1}, "funnel": {"single": 1}}, slim=(5.4, 8), flat=(2.3, 4.8), free=.2,
    vessel="CLV", knots=21, weight=2, scheme="BLUE", about="Containers stacked over the whole ship, only as high as the bridge can still see the water."))
