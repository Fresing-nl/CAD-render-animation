"""Bulk carrier (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "bulk_carrier", "Bulk carrier", "cargo", (90, 300, 180), ((90, 14.5, 7.4, 5.9), (171, 27, 14, 9.7), (190, 32.2, 17.8, 12.6), (229, 32.2, 20, 14.4), (292, 45, 24.7, 18.2)),
    usual={"hull_bow": "bulb", "hull_full": .84, "hull_middle": .5, "hull_fore": lambda L: max(8.5 + .055 * L, .055 * L), "hull_fore_high": 2.5, "house": "tower", "house_at": "aft", "funnel": "single", "deck": "hatches", "deck_cover": "side", "deck_holds": lambda L: 1 + L / 45, "deck_across": lambda L: .075 * L, "load": "none",
           "drive": "screws", "drive_count": 1, "cranes": lambda L: ["deck_crane"] * (3 if L < 181 else 4) if 150 < L < 210 else [], "ends": ["windlass", "foremast", "mooring", "freefall"], "top": ["mast", "domes"]},
    often={"hull": {"one": 1}, "house": {"tower": 1}, "house_at": {"aft": 1}, "deck": {"hatches": 1}, "load": {"none": 1}, "drive": {"screws": 1}, "funnel": {"single": 1}}, sets={"top": ((["mast", "domes"], 1), (["mast"], 1))},
    slim=(5.3, 7.6), flat=(1.9, 3.2), free=.15, vessel="CLV", knots=14, weight=2, scheme="RED", about="Big hatches one behind the other, often with cranes between them."))
