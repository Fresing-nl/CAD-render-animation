"""Small cargo ship (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "general_cargo", "Coaster", "cargo", (60, 150, 90), ((63, 10, 5, 4), (86.6, 13.6, 7.25, 5.6), (89.98, 14.4, 7.3, 5.6), (118, 15.9, 8.4, 6.2), (145, 19.3, 10.95, 7.9)),
    usual={"hull": "cargo", "hull_bow": "bulb", "hull_full": .78, "hull_middle": .45, "hull_fore": lambda L: round((8 + .055 * L) * 2) / 2, "hull_fore_high": 2.4, "hull_big": "none",
           "house": "cargo_house", "house_at": "aft", "house_panes": "large", "house_floors": lambda L: round(1.6 + L / 60), "house_boats": "none", "funnel": "cargo_funnel", "funnel_sign": "bars", "funnel_pipes": "bent", "funnel_at": "house", "deck": "cargo_hatches", "deck_way": "fold", "deck_holds": lambda L: round(.55 + L / 90), "deck_across": lambda L: .115 * L,
           "load": "none", "drive": "screws", "drive_count": 1, "cranes": lambda L: [["cargo_crane", {"stand": "port", "lift": 80}]] * 2 if L > 110 else [], "ends": ["cargo_foredeck", "cargo_winches", "cargo_boat"], "top": ["mast"]},
    often={"hull": {"cargo": 1}, "house": {"cargo_house": 1}, "house_at": {"aft": 1}, "funnel_at": {"house": 1}, "deck": {"cargo_hatches": 1}, "load": {"none": 3, "stowed": 1, "cargo": 1, "wind": .5}, "drive": {"screws": 1}, "funnel": {"cargo_funnel": 1}}, sets={"top": ((["mast"], 1),)},
    version=2, slim=(5.3, 8), flat=(2, 3.4), free=.12, vessel="PSV", knots=12.5, weight=2, scheme="GREEN", about="The small carrier of every harbour: one or two long hatches and the house aft."))
