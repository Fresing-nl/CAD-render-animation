"""A floating garage with a ramp over the quarter (task 0890a the first, plain; task 0890b the look); her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "car_carrier", "Car carrier", "carrier", (100, 270, 200), ((128.8, 18.8, 21.5, 6.2), (148, 25, 25.2, 7.9), (199.95, 37, 34.55, 8.35), (228, 37.5, 36, 9.6), (265, 39, 37, 10.5)),
    usual={"hull": "carrier", "hull_bow": "bulb", "hull_stern": "transom", "hull_full": .60, "hull_middle": .20, "hull_tunnels": 1, "house": "car_bridge", "house_at": "fore", "house_front": lambda L: .352 * L,
           "funnel": "none", "deck": "car_top", "load": "none", "drive": "screws", "drive_count": 1, "stands": ["car_casing"], "top": ["heavy_mast"]},
    often={"hull": {"carrier": 1}, "house": {"car_bridge": 1}, "house_at": {"fore": 1}, "deck": {"car_top": 1}, "load": {"none": 1}, "drive": {"screws": 1}, "funnel": {"none": 1}},
    sets={"top": ((["heavy_mast"], 1),), "stands": ((["car_casing"], 1),)}, version=2, slim=(5.2, 7.6), flat=(2.6, 4.8), free=.45, vessel="CLV", knots=19, scheme="RED_CREAM", about="A tall closed box with twelve decks of cars inside and a big folding ramp."))
