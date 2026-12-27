"""Floating crane on pontoons and columns (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "crane_platform", "Crane platform", "platform", (100, 225, 165), ((137, 81, 39, 13), (165, 88, 43.5, 12), (201.6, 88.4, 49.5, 12), (220, 102, 49.5, 12)),
    usual={"hull": "pontoons", "hull_columns": "6", "house": "tower", "house_at": "fore", "house_floors": 6, "house_long": 16, "house_wide": 40, "house_bridge": "none", "funnel": "none", "deck": "open", "load": "none", "drive": "thrusters", "drive_count": 6,
           "cranes": [["big_crane", {"stand": "starboard", "x": None, "reach": 110, "lift": 6000}]], "ends": [], "top": ["mast", "helideck"]},
    often={"hull": {"pontoons": 1}, "house": {"tower": 1}, "house_at": {"fore": 1}, "deck": {"open": 1}, "load": {"none": 2, "cargo": 1, "block": .5}, "drive": {"thrusters": 1}, "funnel": {"none": 1}},
    sets={"cranes": (([["big_crane", {"stand": "starboard", "lift": 6000}]], 1), ([["big_crane", {"stand": "starboard", "lift": 5000}], ["big_crane", {"stand": "port", "lift": 5000}]], 1))},
    slim=(1.4, 2.6), flat=(4, 9.5), free=.45, vessel="JACKUP", knots=6, scheme="ORANGE", about="Two pontoons under water carry columns and a deck as large as a field: waves hardly move her."))
