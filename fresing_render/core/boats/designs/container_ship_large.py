"""Large container ship (task 0890d): her bridge stands far forward and her funnel aft, boxes between and behind them; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "container_ship_large", "Large container ship", "cargo", (290, 400, 366), ((299.9, 48.2, 24.8, 15), (366, 51.2, 30.2, 15.5), (400, 61.5, 33, 16)),
    usual={"hull": "cargo", "hull_bow": "bulb", "hull_full": .66, "hull_middle": .20, "hull_fore": lambda L: round((12 + .05 * L) * 2) / 2, "hull_fore_high": lambda L: round(2.4 + .010 * L, 1), "hull_big": "none",
           "house": "cargo_house", "house_panes": "large", "house_at": "middle", "house_back": lambda L: round(.13 * L, 1), "house_long": 13.0, "house_floors": lambda L: round(4 + L / 48), "house_boats": "sides", "funnel": "cargo_funnel", "funnel_sign": "waves", "funnel_pipes": "up", "funnel_at": "aft", "funnel_back": lambda L: round(-.285 * L, 1), "deck": "lash_deck", "load": "stowed",
           "drive": "screws", "drive_count": 1, "cranes": [], "ends": ["cargo_foredeck", "breakwater", "cargo_winches"], "top": ["mast", "domes"]},
    often={"hull": {"cargo": 1}, "house": {"cargo_house": 1}, "house_at": {"middle": 1}, "funnel_at": {"aft": 1}, "deck": {"lash_deck": 1}, "load": {"stowed": 8, "none": 1}, "drive": {"screws": 1}, "funnel": {"cargo_funnel": 1}}, sets={"top": ((["mast", "domes"], 1),)},
    version=2, slim=(5.4, 8), flat=(2.6, 4.8), free=.2, vessel="CLV", knots=21, weight=2, scheme="RED", about="The longest ships there are: the bridge far forward, the funnel aft, containers everywhere else."))
