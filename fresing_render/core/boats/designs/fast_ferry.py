"""Fast ship on two hulls (task 0890a): a first plain one; her sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

DESIGN = start(Type(
    "fast_ferry", "Two-hulled ferry", "carrier", (35, 130, 85), ((38, 11, 3.9, 1.6), (72, 17.5, 6.0, 2.6), (85, 21, 6.8, 3.0), (112, 30.5, 8.5, 4.0)),
    usual={"hull": "two", "hull_bow": "axe", "house": "sleek", "house_at": "fore", "house_floors": 3, "house_long": lambda L: .5 * L, "funnel": "none", "deck": "open", "load": "none", "drive": "jets", "drive_count": 2, "cranes": [], "ends": [], "top": ["mast", "domes"]},
    often={"hull": {"two": 1}, "house": {"sleek": 1}, "house_at": {"fore": 1, "middle": 1}, "deck": {"open": 1}, "load": {"none": 2, "cars": 1}, "drive": {"jets": 1}, "funnel": {"none": 1}}, slim=(3.2, 4.8), flat=(5.5, 9.5), free=.3, vessel="CTV", knots=34, scheme="WHITE",
    about="Two sharp hulls under one broad deck, pushed by water jets."))
