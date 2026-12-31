"""0890e4 · A walking pontoon and a separate, unpowered receiving hopper."""
from ..backhoe import SIZES
from ..ship_frame import Type, start

DESIGN = start(Type(
    "backhoe_dredger", "Backhoe dredger", "offshore", (35.87, 72, 48), SIZES,
    usual={"hull": "walking_pontoon", "ends": [["backhoe", {}]], "house": "none", "deck": "none", "drive": "none",
           "load": "none", "funnel": "none", "stands": [], "top": [], "cranes": [], "hull_scoop": 12},
    slim=(2.6, 4.2), flat=(4, 14), free=.18, vessel="BARGE", knots=5, scheme="BLACK_BLUE",
    about="A backhoe on three legs loads a barge alongside. The rear leg walks the pontoon to its next cut."))
