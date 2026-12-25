"""Ship that goes under water to take huge loads on her deck (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "heavy_transport", "Heavy transport ship", "heavy", (140, 290, 217), ((147.2, 36, 9, 6.4), (159.2, 45.5, 9, 6.1), (181.2, 40, 12, 9.0), (216.75, 43, 13, 9.7), (224.8, 63, 13.3, 10.2), (275, 70, 15.5, 10.9)),
    usual={"hull_bow": "bulb", "hull_stern": "transom", "hull_full": .74, "hull_middle": .45, "hull_fore": lambda L: .18 * L, "hull_fore_high": 8.0, "house": "across", "house_at": "fore", "house_floors": 5, "house_bridge": "closed",
           "house_long": lambda L: .055 * L + 2, "funnel": "none", "deck": "open", "load": "none", "drive": "screws", "drive_count": 2, "stands": ["tower"], "ends": ["windlass", "foremast"], "top": ["mast", "domes"]},
    often={"hull": {"one": 1}, "house": {"across": 3, "tower": 1}, "house_at": {"fore": 3, "side": 1}, "deck": {"open": 1}, "load": {"none": 2, "block": 3, "cargo": 1}, "drive": {"screws": 2, "pods": 1}, "funnel": {"none": 2, "pair": 1}},
    sets={"stands": ((["tower"], 3), (["tower", "deck_house"], 1)), "top": ((["mast", "domes"], 2), (["mast", "lifeboats"], 1), (["mast", "helideck"], 1))},
    slim=(3.3, 6), flat=(3.2, 8.5), vessel="JACKUP", scheme="RED", about="A long empty deck between a tall house at the bow and towers at the stern."))
