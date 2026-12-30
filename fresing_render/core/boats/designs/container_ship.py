"""Container ship (task 0890a a first plain one; task 0890d the look): the feeder and the older large one, house and funnel aft; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "container_ship", "Container ship", "cargo", (120, 300, 172), ((140, 22, 11, 8.0), (172, 30, 16.8, 9.5), (222, 32.2, 18.9, 12), (294, 32.2, 21.8, 13.5)),
    usual={"hull": "cargo", "hull_bow": "bulb", "hull_full": .66, "hull_middle": .20, "hull_fore": lambda L: round((12 + .05 * L) * 2) / 2, "hull_fore_high": lambda L: round(2.4 + .010 * L, 1), "hull_big": "one",
           "house": "cargo_house", "house_panes": "large", "house_at": "aft", "house_floors": lambda L: round(4 + L / 48), "house_boats": "none", "funnel": "cargo_funnel", "funnel_sign": "arrow", "funnel_pipes": "up", "funnel_at": "house", "deck": "lash_deck", "load": "stowed", "drive": "screws", "drive_count": 1, "cranes": [],
           "ends": ["cargo_foredeck", "breakwater", "cargo_winches", "cargo_boat"], "top": ["mast", "domes"]},
    often={"hull": {"cargo": 1}, "house": {"cargo_house": 1}, "house_at": {"aft": 1}, "funnel_at": {"house": 1}, "deck": {"lash_deck": 1}, "load": {"stowed": 8, "none": 1}, "drive": {"screws": 1}, "funnel": {"cargo_funnel": 1}}, sets={"top": ((["mast", "domes"], 1),)},
    version=2, slim=(5.4, 9.3), flat=(2.3, 4.8), free=.2, vessel="CLV", knots=19, weight=2, scheme="BLUE", about="Containers stacked over the whole ship, only as high as the bridge can still see the water."))
