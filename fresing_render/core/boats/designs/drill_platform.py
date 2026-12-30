"""Drilling platform on two pontoons (task 0890c): four or six columns, the tower in the middle over an opening through the deck, pipes before and behind it, the crew's house over the bow; sizes: tasks/0890/REF-ships.md."""
from ..ship_frame import Type, start

TWO = [["post_crane", {"stand": "port"}], ["post_crane", {"stand": "starboard"}]]
EDGE = [["boat_row", {"side": "port"}], ["boat_row", {"side": "starboard"}], ["burner", {"side": "port"}], ["burner", {"side": "starboard"}]]
DESIGN = start(Type(
    "drill_platform", "Drilling platform on pontoons", "platform", (92, 135, 112), ((100, 68, 37.5, 9.0), (112, 78, 41.5, 10.0), (122, 82, 43, 10.4)),
    usual={"hull": "semi", "hull_columns": "4", "hull_stout": 1.0, "hull_box": lambda L: round(.80 * L, 1), "hull_run": lambda L: round(.155 * L, 1), "house": "semi_house", "house_at": "fore", "house_floors": 6, "funnel": "none", "deck": "drill", "load": "none", "drive": "thrusters", "drive_count": 8, "cranes": TWO, "ends": ["bow_helideck"], "top": ["domes"], "stands": EDGE},
    often={"hull": {"semi": 1}, "house": {"semi_house": 1}, "house_at": {"fore": 1}, "deck": {"drill": 1}, "load": {"none": 1}, "drive": {"thrusters": 1}, "funnel": {"none": 1}},
    sets={"cranes": ((TWO, 3), (TWO[:1], 1)), "ends": ((["bow_helideck"], 1),), "top": ((["domes"], 1),), "stands": ((EDGE, 3), (EDGE[:3], 1))}, sunk=((100, 19.5), (112, 23), (122, 23.5)), limits={"beam": (56, 96), "depth": (32, 48), "draught": (7, 28)},
    keeps=("hull", "house", "deck"), slim=(1.15, 2.0), flat=(2.6, 9.5), free=.30, vessel="JACKUP", knots=7, whole=(500000, 80000, 8000), scheme="ORANGE", about="She floats on two pontoons deep under the water and drills through an opening in her deck: the tower holds the pipe that goes down to the sea bed."))
