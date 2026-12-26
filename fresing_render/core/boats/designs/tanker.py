"""Tanker (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "tanker", "Tanker", "cargo", (80, 335, 183), ((85, 13.5, 6.8, 5.6), (144, 23, 12.5, 8.8), (183, 32.2, 19.1, 13.3), (249, 44, 21, 14.9), (274, 48, 23.2, 16), (333, 60, 30, 21.5)),
    usual={"hull_bow": "bulb", "hull_full": .82, "hull_middle": .45, "hull_fore": lambda L: max(8.5 + .055 * L, .06 * L), "hull_fore_high": 2.5, "house": "tower", "house_at": "aft", "funnel": "single", "deck": "tanks", "load": "none", "drive": "screws", "drive_count": 1, "cranes": [["folding_crane", {"stand": "port"}]],
           "ends": ["windlass", "foremast", "mooring", "freefall"], "top": ["mast", "domes"]},
    often={"hull": {"one": 1}, "house": {"tower": 1}, "house_at": {"aft": 1}, "deck": {"tanks": 1}, "load": {"none": 1}, "drive": {"screws": 1}, "funnel": {"single": 1}}, slim=(5.2, 7.2), flat=(1.9, 3.4), free=.13, vessel="CLV", knots=14, weight=2, scheme="BLACK",
    about="Pipes along the middle of a flat deck, and a crossing of pipes halfway to load through."))
