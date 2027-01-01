"""The largest of the ships that go under water to take a load (task 0890b): her deck runs from end to end, her house stands on one edge of it, so that what she
carries may be longer than she is. Her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "heavy_transport_open", "Heavy transport ship, open at both ends", "heavy", (220, 300, 275), ((224.8, 63, 13.3, 10.2), (275, 70, 15.5, 10.9)),
    usual={"hull": "heavy", "hull_bow": "bulb", "hull_stern": "slope", "hull_full": .74, "hull_middle": .45, "hull_fore": 0, "house": "side_house", "house_at": "side", "funnel": "none", "deck": "laydown", "load": "none", "drive": "finned", "drive_count": 2,
           "stands": ["casing", "casing_fore"], "ends": [], "top": ["heavy_mast"]},
    often={"hull": {"heavy": 1}, "house": {"side_house": 1}, "house_at": {"side": 1}, "deck": {"laydown": 1}, "load": {"none": 2, "jacket": 2, "block": 2}, "drive": {"finned": 1}, "funnel": {"none": 1}},
    sets={"stands": ((["casing", "casing_fore"], 1),), "ends": (([], 1),), "top": ((["heavy_mast"], 1),)},
    slim=(3.3, 5), flat=(3.2, 8.5), vessel="JACKUP", weight=.5, scheme="BLUE", about="A deck without anything at bow or stern: the house stands at the side, four towers at the corners."))
