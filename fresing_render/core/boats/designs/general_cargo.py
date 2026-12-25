"""Small cargo ship (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "general_cargo", "Coaster", "cargo", (60, 150, 90), ((63, 10, 5, 4), (86.6, 13.6, 7.25, 5.6), (89.98, 14.4, 7.3, 5.6), (118, 15.9, 8.4, 6.2), (145, 19.3, 10.95, 7.9)),
    usual={"hull_bow": "bulb", "hull_full": .78, "hull_middle": .45, "hull_fore": lambda L: max(8.5 + .055 * L, .09 * L), "hull_fore_high": 2.4, "house": "tower", "house_at": "aft", "house_floors": 4, "funnel": "single", "deck": "hatches", "deck_holds": lambda L: 1 + L / 80, "deck_across": lambda L: .115 * L, "load": "none", "drive": "screws",
           "drive_count": 1, "cranes": [], "ends": ["windlass", "foremast", "mooring"], "top": ["mast"]},
    often={"hull": {"one": 1}, "house": {"tower": 1}, "house_at": {"aft": 3, "fore": 1}, "deck": {"hatches": 5, "open": 1}, "load": {"none": 3, "containers": 1, "cargo": 1, "wind": .5}, "drive": {"screws": 1}, "funnel": {"single": 1}},
    sets={"cranes": (([], 3), (["deck_crane", "deck_crane"], 1), ([["deck_crane", {"stand": "port"}], ["deck_crane", {"stand": "port"}]], 1)), "top": ((["mast"], 1), (["mast", "lifeboats"], 1))},
    slim=(5.3, 8), flat=(2, 3.4), free=.12, vessel="PSV", knots=12.5, weight=2, scheme="GREEN", about="The small carrier of every harbour: one or two long hatches and the house aft."))
