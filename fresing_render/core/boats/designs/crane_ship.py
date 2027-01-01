"""Ship with one very big crane (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "crane_ship", "Crane ship", "offshore", (110, 230, 180), ((126, 30, 9.5, 6.2), (183, 47, 18.2, 11), (211, 46, 17, 10.5), (216.3, 49, 16.8, 11)),
    usual={"hull_bow": "bulb", "hull_stern": "pods", "hull_full": .73, "hull_tunnels": 3, "house": "sleek", "house_at": "fore", "house_floors": 6, "house_long": lambda L: .13 * L, "funnel": "none", "deck": "open", "load": "none", "drive": "thrusters", "drive_count": 2, "cranes": [["big_crane", {"stand": "starboard"}]],
           "ends": [], "top": ["mast", "helideck"]},
    often={"hull": {"one": 1}, "house": {"sleek": 3, "tower": 1}, "house_at": {"fore": 1}, "deck": {"open": 1}, "load": {"none": 2, "cargo": 1, "wind": 1}, "drive": {"thrusters": 2, "pods": 1}, "funnel": {"none": 1}}, slim=(3.6, 5.4), flat=(3.2, 5.4), free=.25, vessel="CLV", knots=13, scheme="ORANGE",
    about="One hull, a broad deck and a crane that lifts thousands of tonnes."))
