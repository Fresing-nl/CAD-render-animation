"""Ship that carries sand (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "hopper_dredger", "Sand carrier", "offshore", (70, 225, 120), ((92.1, 19, 7.25, 6.2), (128, 22, 10, 7.6), (155, 31, 12.8, 9.6), (201, 28, 15, 11.5)),
    usual={"hull_bow": "bulb", "hull_full": .82, "hull_middle": .45, "hull_fore": lambda L: .16 * L, "hull_fore_high": 2.6, "house": "tower", "house_at": "fore", "house_floors": 4, "funnel": "pair", "funnel_at": "aft", "deck": "hatches", "deck_holds": 1, "deck_cover": "side", "load": "none", "drive": "screws", "drive_count": 2,
           "cranes": [["folding_crane", {"stand": "starboard"}]], "ends": ["windlass", "foremast"], "top": ["mast"]},
    often={"hull": {"one": 1}, "house": {"tower": 1}, "house_at": {"fore": 2, "aft": 1}, "deck": {"hatches": 1}, "load": {"none": 1}, "drive": {"screws": 1}, "funnel": {"pair": 2, "single": 1}}, slim=(4.4, 7.6), flat=(2.2, 3.8), free=.11, vessel="CLV", knots=13, scheme="BLUE",
    about="A broad hull round one long hold for sand."))
