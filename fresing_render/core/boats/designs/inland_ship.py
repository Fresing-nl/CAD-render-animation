"""Inland ship (task 0890a the first, plain; task 0890d the look); her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "inland_ship", "Inland ship", "cargo", (38, 135, 110), ((38.5, 5.05, 2.6, 2.2), (67, 8.2, 3.0, 2.5), (85, 9.5, 3.4, 2.9), (110, 11.4, 3.65, 3.1), (135, 17.1, 5.2, 4.2)),
    usual={"hull": "river", "hull_bow": "spoon", "hull_stern": "cruiser", "hull_full": lambda L: .90 if L > 50 else .87, "hull_middle": .76, "hull_fore": lambda L: max(5.5, round(.088 * L * 2) / 2), "hull_fore_high": lambda L: .9 if L > 60 else .6, "hull_tunnels": 1, "house": "river_house", "house_at": "aft", "house_back": lambda L: round(-.415 * L, 1) if L < 46 else None,
           "funnel": "none", "deck": "river_hold", "load": "none", "drive": "screws", "drive_count": 1, "cranes": [], "ends": ["river_foredeck", "river_sterndeck"], "top": []},
    often={"hull": {"river": 1}, "house": {"river_house": 1}, "house_at": {"aft": 1}, "deck": {"river_hold": 3, "river_tanks": 1}, "load": {"none": 1}, "drive": {"screws": 1}, "funnel": {"none": 1}},
    sets={"ends": ((["river_foredeck", "river_sterndeck"], 1),), "top": (([], 1),)},
    version=2, slim=(7.2, 11), flat=(2, 4.6), free=.06, vessel="BARGE", knots=9, scheme="BLACK", about="Long, low and narrow: made for rivers, locks and low bridges."))
