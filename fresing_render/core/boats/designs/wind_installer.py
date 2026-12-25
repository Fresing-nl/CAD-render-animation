"""Ship on legs that puts up wind turbines (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "wind_installer", "Wind turbine installer", "offshore", (80, 175, 140), ((90, 34, 7.2, 4.8), (132, 39, 9, 5.8), (147, 50, 11, 6.5), (162, 60, 14.6, 7)),
    usual={"hull_bow": "straight", "hull_stern": "slope", "hull_full": .84, "hull_middle": .7, "hull_tunnels": 3, "house": "sleek", "house_at": "fore", "house_floors": 6, "house_long": lambda L: .13 * L, "funnel": "none", "deck": "open", "load": "wind", "drive": "thrusters", "drive_count": 4, "stands": ["legs"],
           "cranes": [["big_crane", {"stand": "starboard"}]], "ends": [], "top": lambda L: ["mast", "helideck"] if L > 103 else ["mast"]},
    often={"hull": {"one": 1}, "house": {"sleek": 3, "tower": 1}, "house_at": {"fore": 1}, "deck": {"open": 1}, "load": {"wind": 4, "none": 1, "cargo": 1}, "drive": {"thrusters": 1}, "funnel": {"none": 1}},
    sets={"stands": (([["legs", {"count": "4"}]], 2), ([["legs", {"count": "6"}]], 1), ([["legs", {"kind": "lattice"}]], 1)), "cranes": (([["big_crane", {"stand": "starboard"}]], 2), ([["big_crane", {"stand": "port"}]], 1))}, slim=(2.3, 3.6), flat=(5, 10.5), free=.3, vessel="JACKUP", knots=9,
    scheme="WHITE", about="She stands on the sea bed on her own legs while her crane puts up a turbine."))
