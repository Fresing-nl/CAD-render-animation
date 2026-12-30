"""Living quarters on two pontoons (task 0890c): she lies beside a platform and hundreds of its people sleep on her; a house over half the deck, a bridge across, cranes, lifeboats in rows on both sides; sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

UP = {"lifted": 62, "tower": "no"}                                     # (their booms are parked upright: below them lie the bridge and the stores)
TWO = [["post_crane", {"stand": "port", **UP}], ["post_crane", {"stand": "starboard", **UP}]]
EDGE = [["boat_row", {"side": "port", "boats": 3}], ["boat_row", {"side": "starboard", "boats": 3}], ["platform_gangway", {"side": "port"}], ["rigging", {"side": "starboard", "much": "short"}]]
SLIDES = [[k, {**v, "way": "slides"}] if k == "boat_row" else [k, v] for k, v in EDGE]      # the other way: boats that slide off the deck's edge
DESIGN = start(Type(
    "living_platform", "Living quarters on pontoons", "platform", (92, 125, 106), ((93.5, 66, 35.2, 8.6), (106, 70, 37, 9.2), (118, 78, 39, 9.8)),
    usual={"hull": "semi", "hull_columns": "4", "hull_stout": 1.0, "hull_box": lambda L: round(.86 * L, 1), "hull_run": lambda L: round(.16 * L, 1), "house": "semi_house", "house_at": "fore", "house_floors": 9, "house_long": lambda L: round(.34 * L, 1), "house_wide": lambda L: round(.44 * L, 1),
           "funnel": "none", "deck": "laydown", "load": "supplies", "drive": "thrusters", "drive_count": 6, "cranes": TWO, "ends": ["bow_helideck"], "top": ["domes"], "stands": EDGE},
    often={"hull": {"semi": 1}, "house": {"semi_house": 1}, "house_at": {"fore": 1}, "deck": {"laydown": 1}, "load": {"supplies": 3, "none": 1}, "drive": {"thrusters": 1}, "funnel": {"none": 1}},
    sets={"cranes": ((TWO, 3), (TWO[:1], 1)), "ends": ((["bow_helideck"], 1),), "top": ((["domes"], 1),), "stands": ((EDGE, 2), (SLIDES, 1))}, sunk=((93.5, 17), (106, 18.5), (118, 20)), limits={"beam": (54, 92), "depth": (30, 46), "draught": (7, 26)},
    keeps=("hull", "house", "deck"), slim=(1.15, 2.0), flat=(2.6, 9.5), free=.30, vessel="JACKUP", knots=8, whole=(500000, 80000, 8000), scheme="WHITE", about="A hotel at sea: she lies still beside a platform on her two pontoons, and hundreds of its people sleep on her and walk across the bridge to work."))
