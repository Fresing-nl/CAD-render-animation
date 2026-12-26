"""A floating garage with a ramp over the quarter (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "car_carrier", "Car carrier", "carrier", (100, 270, 200), ((128.8, 18.8, 17.5, 6.2), (148, 25, 25.2, 7.9), (199.95, 32.3, 34.0, 9.0), (228, 37, 36, 9.8), (265, 39, 37, 10.5)),
    usual={"hull_bow": "bulb", "hull_stern": "transom", "hull_full": .60, "hull_middle": .12, "hull_tunnels": 1, "house": "across", "house_at": "fore", "house_floors": 3, "house_bridge": "closed", "house_wide": lambda L: min(.11 * L, 28.5), "house_long": lambda L: .07 * L,
           "funnel": "single", "funnel_at": "aft", "funnel_legs": 3, "deck": "open", "load": "none", "drive": "screws", "drive_count": 1, "stands": ["quarter_ramp"], "top": ["mast", "domes"]},
    often={"hull": {"one": 1}, "house": {"across": 2, "tower": 1, "sleek": 1}, "house_at": {"fore": 1}, "deck": {"open": 1}, "load": {"none": 1}, "drive": {"screws": 1}, "funnel": {"single": 1}},
    sets={"top": ((["mast", "domes"], 1), (["mast"], 1), (["mast", "lifeboats"], 1))}, slim=(5.2, 7.6), flat=(2.6, 4.6), free=.45, vessel="CLV", knots=19, scheme="WHITE", about="A tall closed box with twelve decks of cars inside and a big folding ramp."))
