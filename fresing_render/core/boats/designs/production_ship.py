"""Ship that lies over an oil field for years (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "production_ship", "Production ship", "offshore", (180, 330, 285), ((190, 34, 18, 12), (258, 46, 26.6, 19), (285, 58, 29, 19.5), (312, 58, 31, 22.5)),
    usual={"hull_bow": "straight", "hull_full": .86, "hull_middle": .62, "house": "tower", "house_at": "aft", "house_floors": 6, "funnel": "none", "deck": "open", "load": "block", "load_high": 26, "load_long": lambda L: .52 * L, "drive": "none", "cranes": [["deck_crane", {"stand": "port"}], ["deck_crane", {"stand": "starboard"}]],
           "ends": ["windlass", "foremast"], "top": ["mast", "helideck", "lifeboats"]},
    often={"hull": {"one": 1}, "house": {"tower": 1}, "house_at": {"aft": 1, "fore": 1}, "deck": {"open": 1}, "load": {"block": 1}, "drive": {"none": 2, "screws": 1}, "funnel": {"none": 1}}, slim=(4.4, 6.2), flat=(1.9, 3.6), free=.18, vessel="CLV", knots=6, scheme="RED",
    about="A whole plant stands on her deck; she stays in one place."))
