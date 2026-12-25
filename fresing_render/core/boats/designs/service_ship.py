"""Ship that serves wind parks and platforms (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "service_ship", "Offshore service ship", "offshore", (50, 135, 85), ((50, 13, 5.8, 4.6), (70, 17, 7, 5.0), (89, 19.7, 8, 5.6), (120, 23, 9.8, 6.8)),
    usual={"hull_bow": "back", "hull_stern": "pods", "hull_full": .68, "hull_fore": lambda L: .38 * L, "hull_fore_high": 2.8, "hull_tunnels": 2, "house": "sleek", "house_at": "fore", "house_floors": 5, "funnel": "none", "deck": "open", "load": "none", "drive": "thrusters", "drive_count": 2,
           "cranes": [["folding_crane", {"stand": "starboard"}]], "ends": ["windlass"], "top": ["mast", "domes"]},
    often={"hull": {"one": 1}, "hull_bow": {"back": 3, "bulb": 1, "straight": 1}, "house": {"sleek": 1}, "house_at": {"fore": 1}, "deck": {"open": 1}, "load": {"none": 1, "cargo": 2, "containers": .6}, "drive": {"thrusters": 2, "pods": 1}, "funnel": {"none": 2, "pair": 1}},
    sets={"stands": (([], 1), (["gangway"], 1)), "cranes": (([["folding_crane", {"stand": "starboard"}]], 3), ([], 1)), "top": ((["mast", "domes"], 1), (["mast", "helideck"], 1), (["mast", "lifeboats"], 1))},
    slim=(3.6, 5.4), flat=(2.6, 4.2), free=.18, vessel="PSV", knots=12, weight=2, scheme="ORANGE", about="A high house at the bow, a low working deck behind it; some have a bridge to walk over to a platform."))
