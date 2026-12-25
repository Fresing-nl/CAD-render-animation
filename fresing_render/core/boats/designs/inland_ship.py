"""Inland ship (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "inland_ship", "Inland ship", "cargo", (38, 135, 110), ((38.5, 5.05, 2.6, 2.2), (67, 8.2, 3.0, 2.5), (85, 9.5, 3.4, 2.9), (110, 11.4, 3.65, 3.2), (135, 17.1, 5.2, 4.3)),
    usual={"hull_bow": "spoon", "hull_stern": "cruiser", "hull_full": lambda L: .90 if L > 50 else .85, "hull_middle": .76, "hull_fore": lambda L: .07 * L, "hull_fore_high": .9, "hull_tunnels": 1, "house": "low", "house_at": "aft", "house_floors": 2, "funnel": "none", "deck": "hatches", "deck_holds": 1, "deck_across": lambda L: .08 * L,
           "deck_high": 1.2, "load": "none", "drive": "screws", "drive_count": 1, "cranes": [], "ends": ["windlass"], "top": ["mast"]},
    often={"hull": {"one": 1}, "house": {"low": 1}, "house_at": {"aft": 1}, "deck": {"hatches": 3, "tanks": 1, "open": .5}, "load": {"none": 2, "containers": 1, "cargo": .4}, "drive": {"screws": 1}, "funnel": {"none": 1}}, slim=(7.2, 11), flat=(2, 4.6), free=.06, vessel="BARGE", knots=9,
    scheme="BLACK", about="Long, low and narrow: made for rivers, locks and low bridges."))
