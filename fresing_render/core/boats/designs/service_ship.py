"""Ship that serves wind parks and platforms (task 0890a a first plain one, 0890e1 the look); her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

WALK = ["work_gangway", {"side": "port"}]
OVER = ["work_gangway", {"side": "port", "turn": 90, "rise": 4, "out": 60, "crutch": "no"}]
BOAT, KIT, LAND = ["work_boat", {"side": "starboard"}], ["work_kit", {"side": "starboard", "mix": "1"}], "boat_landing"
CRANE = [["knuckle_crane", {"stand": "starboard"}]]
DESIGN = start(Type(
    "service_ship", "Offshore service ship", "offshore", (50, 135, 85), ((50, 13, 5.8, 4.6), (70, 17, 7, 5.0), (89, 19.7, 8, 5.6), (120, 23, 9.8, 6.8)),
    usual={"hull": "work", "hull_bow": "back", "hull_stern": "slope", "hull_full": .70, "hull_middle": .35, "hull_fore": lambda L: round((.40 + .08 * min(1.0, max(0.0, (L - 72) / 8))) * L + max(0.0, 72 - L) * .17, 1), "hull_fore_high": lambda L: 2.8, "hull_tunnels": 2, "house": "work_sleek", "house_at": "fore", "house_floors": lambda L: 4 if L < 62 else 5 if L < 100 else 6, "funnel": "none",
           "deck": "laydown", "load": "none", "drive": "azimuths", "drive_count": 2, "stands": lambda L: [WALK, BOAT, KIT, LAND] if L >= 78 else [WALK, LAND] if L >= 58 else [LAND], "cranes": CRANE, "ends": ["work_winches"], "top": lambda L: ["work_mast"] if L >= 55 else ["mast"]},
    often={"hull": {"work": 1}, "hull_bow": {"back": 3, "bulb": 1, "straight": 1}, "house": {"work_sleek": 1}, "house_at": {"fore": 1}, "deck": {"laydown": 1}, "load": {"none": 1, "cargo": 1, "containers": 1}, "drive": {"azimuths": 1}, "funnel": {"none": 1}},
    sets={"stands": (([WALK, BOAT, KIT, LAND], 3), ([OVER, LAND], 1), ([KIT, LAND], 1)), "cranes": ((CRANE, 3), ([], 1)), "top": ((["work_mast"], 1),), "ends": ((["work_winches"], 1),)},
    version=2, slim=(3.6, 5.4), flat=(2.6, 4.2), free=.18, vessel="PSV", knots=12, weight=2, scheme="ORANGE", about="A house that goes with her bow, a walkway on a tower to step over to a turbine, a low working deck behind."))
