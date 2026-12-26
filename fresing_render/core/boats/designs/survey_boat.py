"""Survey boat, 15 to 28 m (task 0892c): measures the sea bed. A wheelhouse with a long work room behind it, a clear deck aft, a sonar on a pole at her side. Hull ``ship_parts/boat_fast_hull.py``, house ``boat_fast_house.py``."""
from ..ship_frame import Type, start

POLE = ["sonar_pole", {"side": "starboard"}]
CRANE = lambda L: ["folding_crane", {"stand": "port", "x": round(-L / 2 + 2.5 + .28 * (L - 15.7), 1)}]                       # noqa: E731  (behind her house, whatever her length)
DESIGN = start(Type(
    "survey_boat", "Survey boat", "small", (15, 28, 18.0), ((15.7, 4.7, 2.05, 1.0), (18.0, 5.3, 2.35, 1.12), (28.0, 7.4, 3.4, 1.65)),
    usual={"hull": "fast_upright_bow", "hull_people": "one", "house": "fast_survey_house", "drive": "open_shafts", "house_back": lambda L: -L / 2 + 0.27 * L, "funnel": "none", "deck": "none", "load": "none", "stands": (POLE,), "cranes": lambda L: (CRANE(L),)},
    often={"hull": {"fast_upright_bow": 1}, "house": {"fast_survey_house": 1}, "deck": {"none": 1}, "funnel": {"none": 1}, "drive": {"open_shafts": 2, "jets": 1}, "load": {"none": 1}},
    sets={"stands": (((), 1), ((POLE,), 3))},
    slim=(3.0, 4.4), flat=(3.4, 6.0), free=.36, vessel="CTV", knots=16, weight=2, scheme="WHITE", offered=False, whole=(200000, 80000, 8000),
    about="Measures the sea bed: a work room full of screens behind the wheelhouse, a clear deck aft, a sonar on a pole at her side."))
