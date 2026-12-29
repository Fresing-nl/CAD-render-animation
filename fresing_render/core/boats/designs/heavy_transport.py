"""Ship that goes under water to take huge loads on her deck (task 0890a the first, plain; task 0890b the look): her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "heavy_transport", "Heavy transport ship", "heavy", (140, 290, 217), ((147.2, 36, 9, 6.4), (159.2, 45.5, 9, 6.1), (181.2, 40, 12, 9.0), (216.75, 43, 13, 9.7), (224.8, 63, 13.3, 10.2), (275, 70, 15.5, 10.9)),
    usual={"hull": "heavy", "hull_bow": "bulb", "hull_stern": "slope", "hull_full": .74, "hull_middle": .45, "hull_fore": lambda L: .18 * L, "hull_fore_high": lambda L: 17.2 * (L / 217) ** .8, "house": "bow_house", "house_at": "fore", "house_floors": 5,
           "funnel": "none", "deck": "laydown", "load": "none", "drive": "finned", "drive_count": 2, "stands": ["casing", "heavy_stores"], "ends": ["heavy_foredeck"], "top": ["heavy_mast"]},
    often={"hull": {"heavy": 1}, "house": {"bow_house": 1}, "house_at": {"fore": 1}, "deck": {"laydown": 1}, "load": {"none": 2, "jacket": 2, "block": 2, "cargo": 1}, "drive": {"finned": 1}, "funnel": {"none": 1}},
    sets={"stands": ((["casing", "heavy_stores"], 3), (["casing"], 2), (["casing", "casing_fore"], 1)), "ends": ((["heavy_foredeck"], 1),), "top": ((["heavy_mast"], 1),)},
    version=2, slim=(3.3, 6), flat=(3.2, 8.5), vessel="JACKUP", scheme="BLUE", about="A long empty deck between a tall house at the bow and towers at the stern."))
