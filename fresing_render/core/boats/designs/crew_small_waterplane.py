"""Crew boat on two torpedoes, 22 to 28 m (task 0892c): thin struts carry her over the waves, a platform between the bows to step over to a turbine, a
foredeck for cargo, a white cabin with the wheelhouse on top. Put together from ``ship_parts/boat_small_waterplane.py`` and ``boat_work_gear.py``."""
from ..ship_frame import Type, start
from ..ship_parts.boat_small_waterplane import GROWS, HOUSE, LENGTH

CRANE = ["work_crane", {"stand": "starboard"}]
DESIGN = start(Type(
    "crew_small_waterplane", "Crew boat on two torpedoes with thin struts", "ctv", (22, 28, 25.0), ((22.0, 9.8, 5.45, 2.60), (25.0, 10.6, 5.60, 2.70), (28.0, 11.4, 5.75, 2.80)),
    usual={"hull": "two_torpedoes", "house": "cabin_under_bridge", "house_front": lambda L: HOUSE[1] + GROWS * (L - LENGTH) - L / 2, "funnel": "none", "deck": "none", "drive": "tail_propellers", "load": "none", "cranes": (CRANE,), "stands": ()},
    often={"hull": {"two_torpedoes": 1}, "house": {"cabin_under_bridge": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"tail_propellers": 1}, "load": {"none": 3, "work_container": 1}},
    sets={"cranes": (((), 1), ((CRANE,), 3)), "stands": (((), 2), (("crate_row",), 1))},
    slim=(2.0, 2.8), flat=(3.4, 4.4), free=.40, vessel="CTV", knots=18, weight=1, offered=False, scheme="BLUE", whole=(200000, 80000, 8000),
    about="What carries her lies deep under the waves: she hardly moves in a sea that keeps other crew boats in the harbour."))
