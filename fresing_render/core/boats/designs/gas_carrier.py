"""Gas carrier (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "gas_carrier", "Gas carrier", "cargo", (95, 300, 290), ((95, 16, 7.8, 5.5), (180, 30, 18.2, 10.5), (230, 36.6, 22, 11.8), (289, 45.6, 26.2, 11.5), (295, 48, 26.5, 11.7)),
    usual={"hull": "cargo", "hull_bow": "bulb", "hull_full": .74, "hull_middle": .3, "hull_fore": lambda L: round((13 + .045 * L) * 2) / 2, "hull_fore_high": lambda L: round(1.9 + .004 * L, 1), "hull_big": "three",
           "house": "cargo_house", "house_at": "aft", "house_panes": "large", "house_words": "yes", "house_floors": lambda L: round(3 + L / 48), "house_boats": "none", "funnel": "cargo_funnel", "funnel_sign": "waves", "funnel_pipes": "bent", "funnel_at": "house", "deck": "ship_gas", "load": "none",
           "drive": "screws", "drive_count": 2, "cranes": lambda L: [["hose_crane", {"stand": q, "high": round(7.5 + .034 * L, 1), "reach": round(5 + .04 * L, 1)}] for q in ("port", "starboard")], "ends": ["cargo_foredeck", "cargo_winches", "cargo_boat"], "top": ["mast", "domes"]},
    often={"hull": {"cargo": 1}, "house": {"cargo_house": 1}, "house_at": {"aft": 1}, "funnel_at": {"house": 1}, "deck": {"ship_gas": 1}, "load": {"none": 1}, "drive": {"screws": 1}, "funnel": {"cargo_funnel": 1}},
    version=2, slim=(5.5, 7), flat=(2.4, 4.6), free=.3, vessel="CLV", knots=19, scheme="GREEN",
    about="Cold gas in big tanks: half-round domes, or one long trunk over the deck."))
