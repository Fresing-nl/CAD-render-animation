"""Bulk carrier (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "bulk_carrier", "Bulk carrier", "cargo", (90, 300, 180), ((90, 14.5, 7.4, 5.9), (171, 27, 14, 9.7), (190, 32.2, 17.8, 12.6), (229, 32.2, 20, 14.4), (292, 45, 24.7, 18.2)),
    usual={"hull": "cargo", "hull_bow": "bulb", "hull_full": .84, "hull_middle": .5, "hull_fore": lambda L: round((12 + .045 * L) * 2) / 2, "hull_fore_high": lambda L: round(1.9 + .004 * L, 1), "hull_big": "two",
           "house": "cargo_house", "house_at": "aft", "house_panes": "large", "house_floors": 4, "house_boats": "none", "funnel": "cargo_funnel", "funnel_sign": "bars", "funnel_pipes": "up", "funnel_at": "house", "deck": "cargo_hatches", "deck_way": "side", "deck_holds": lambda L: round(1 + L / 48), "load": "none", "drive": "screws", "drive_count": 1,
           "cranes": lambda L: ["cargo_crane"] * (3 if L < 175 else 4) if 130 < L < 215 else [], "ends": ["cargo_foredeck", "cargo_winches", "cargo_boat"], "top": ["mast", "domes"]},
    often={"hull": {"cargo": 1}, "house": {"cargo_house": 1}, "house_at": {"aft": 1}, "funnel_at": {"house": 1}, "deck": {"cargo_hatches": 1}, "load": {"none": 1}, "drive": {"screws": 1}, "funnel": {"cargo_funnel": 1}}, sets={"top": ((["mast", "domes"], 1), (["mast"], 1))},
    version=2, slim=(5.3, 7.6), flat=(1.9, 3.2), free=.15, vessel="CLV", knots=14, weight=2, scheme="RED", about="Big hatches one behind the other, often with cranes between them."))
