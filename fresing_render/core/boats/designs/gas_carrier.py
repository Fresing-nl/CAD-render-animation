"""Gas carrier (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "gas_carrier", "Gas carrier", "cargo", (95, 300, 290), ((95, 16, 7.8, 5.5), (180, 30, 18.2, 10.5), (230, 36.6, 22, 11.8), (289, 45.6, 26.2, 11.5), (295, 48, 26.5, 11.7)),
    usual={"hull_bow": "bulb", "hull_full": .74, "hull_middle": .3, "hull_fore": lambda L: max(8.5 + .055 * L, .06 * L), "hull_fore_high": 2.0, "house": "tower", "house_at": "aft", "house_floors": lambda L: 3 + L / 45, "funnel": "single", "deck": "domes", "load": "none", "drive": "screws", "drive_count": 2, "cranes": [],
           "ends": ["windlass", "foremast", "mooring", "freefall"], "top": ["mast", "domes"]},
    often={"hull": {"one": 1}, "house": {"tower": 1}, "house_at": {"aft": 1}, "deck": {"domes": 1}, "load": {"none": 1}, "drive": {"screws": 2, "pods": 1}, "funnel": {"single": 1}}, slim=(5.5, 7), flat=(2.4, 4.6), free=.3, vessel="CLV", knots=19, scheme="GREEN",
    about="Cold gas in big tanks: half-round domes, or one long trunk over the deck."))
