"""Ship with cranes for heavy pieces (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "heavy_lift", "Heavy lift ship", "heavy", (100, 220, 157), ((116, 20.5, 10.4, 7.0), (138, 21, 11, 8.0), (157, 27.8, 14.3, 9.5), (173, 26, 14.6, 9.5), (216, 43, 13, 8.5)),
    usual={"hull_bow": "bulb", "hull_full": .70, "hull_fore": lambda L: .10 * L, "hull_fore_high": 3.0, "house": "tower", "house_at": "fore", "house_long": 14, "funnel": "single", "funnel_at": "aft", "deck": "hatches", "deck_holds": 2,
           "deck_across": lambda L: .62 * (L * .17), "load": "none", "drive": "screws", "drive_count": 1, "cranes": [["mast_crane", {"stand": "port"}], ["mast_crane", {"stand": "port"}]], "ends": ["windlass", "foremast", "mooring"], "top": ["mast", "domes"]},
    often={"hull": {"one": 1}, "house": {"tower": 3, "sleek": 1, "across": 1}, "house_at": {"fore": 2, "aft": 1}, "deck": {"hatches": 3, "open": 1}, "load": {"none": 1, "cargo": 3, "block": .6, "wind": 1}, "drive": {"screws": 1}, "funnel": {"single": 3, "pair": 1}},
    sets={"cranes": (([["mast_crane", {"stand": "port"}], ["mast_crane", {"stand": "port"}]], 3), ([["mast_crane", {"stand": "starboard"}], ["mast_crane", {"stand": "starboard"}], ["mast_crane", {"stand": "starboard"}]], 1), ([["mast_crane", {"stand": "port", "lift": 900}]], 1)),
          "top": ((["mast", "domes"], 2), (["mast", "lifeboats"], 1))},
    slim=(4.5, 7), flat=(2.2, 5.5), vessel="CLV", knots=15, scheme="BLUE", about="Two mast cranes along one side that lift hundreds of tonnes over the whole deck."))
