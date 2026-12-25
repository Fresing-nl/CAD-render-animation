"""Ship for trailers and cars that drive on over the stern (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "roro", "Roll-on ship", "carrier", (70, 240, 170), ((90, 16, 6.5, 5.0), (142, 23, 8.6, 6.0), (193, 26, 9.4, 7.0), (237, 33, 11, 7.8)),
    usual={"hull_bow": "bulb", "hull_full": .62, "hull_middle": .15, "house": "across", "house_at": "fore", "house_floors": lambda L: 3 + L / 40, "house_bridge": "closed", "funnel": "pair", "funnel_at": "aft", "deck": "cars", "deck_high": lambda L: 3 + .04 * L, "load": "none", "drive": "screws", "drive_count": 2,
           "ends": ["windlass", "stern_ramp"], "top": ["mast", "domes", "lifeboats"]},
    often={"hull": {"one": 1}, "house": {"across": 3, "tower": 1}, "house_at": {"fore": 3, "aft": .4}, "deck": {"cars": 2, "open": 1}, "load": {"none": 1, "cars": 1, "containers": .5}, "drive": {"screws": 3, "pods": 1}, "funnel": {"pair": 2, "single": 1}},
    slim=(5, 8.2), flat=(2.6, 4.9), vessel="CLV", knots=20, scheme="BLUE", about="Trailers drive on over a ramp in the stern; some stand under a roof, some in the open."))
