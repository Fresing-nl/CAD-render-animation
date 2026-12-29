"""Tanker (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "tanker", "Tanker", "cargo", (80, 335, 183), ((85, 13.5, 6.8, 5.6), (144, 23, 12.5, 8.8), (183, 32.2, 19.1, 13.3), (249, 44, 21, 14.9), (274, 48, 23.2, 16), (333, 60, 30, 21.5)),
    usual={"hull": "cargo", "hull_bow": "bulb", "hull_full": .82, "hull_middle": .45, "hull_fore": lambda L: round((12 + .045 * L) * 2) / 2, "hull_fore_high": lambda L: round(1.9 + .004 * L, 1), "hull_big": "none",
           "house": "cargo_house", "house_at": "aft", "house_panes": "large", "house_words": "yes", "house_floors": lambda L: round(2.6 + L / 90), "house_boats": "none", "funnel": "cargo_funnel", "funnel_sign": "ring", "funnel_pipes": "up", "funnel_at": "house", "deck": "ship_tanks", "load": "none", "drive": "screws", "drive_count": 1,
           "cranes": ["hose_crane"], "ends": ["cargo_foredeck", "cargo_winches", "cargo_boat"], "top": ["mast", "domes"]},
    often={"hull": {"cargo": 1}, "house": {"cargo_house": 1}, "house_at": {"aft": 1}, "funnel_at": {"house": 1}, "deck": {"ship_tanks": 1}, "load": {"none": 1}, "drive": {"screws": 1}, "funnel": {"cargo_funnel": 1}},
    version=2, slim=(5.2, 7.2), flat=(1.9, 3.4), free=.13, vessel="CLV", knots=14, weight=2, scheme="BLACK",
    about="Pipes along the middle of a flat deck, and a crossing of pipes halfway to load through."))
