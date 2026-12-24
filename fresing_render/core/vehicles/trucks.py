"""Trucks: the choices every design has (task 0836b; 0836c1 makes the designs, ``designs/truck_*.py``, 0836c2 the bodies)."""
from __future__ import annotations

from .spec import Field, Kind, Option, Rule

KINDS = (Kind(
    "truck", "Truck", "truck",
    (Field("body", "Body", (Option("tractor", "Tractor for a semi-trailer", 5), Option("box", "Box", 3))),
     Field("cab", "Cab", (Option("sleeper", "Sleeper cab", 5), Option("day", "Day cab", 3), Option("distribution", "Low distribution cab", 2), Option("high", "High-roof sleeper cab", 4))),
     Field("extra", "Extras", (Option("none", "None", 9), Option("beacons", "Beacons", 1))),
     Field("doors", "Doors", (Option("closed", "Closed", 1), Option("driver", "Driver's door open", 0)))),
    rules=(Rule({"body": "tractor"}, {"cab": "distribution"}, "The low cab is for trucks in town, not for a semi-trailer"),),
    zones=lambda sp: sp["body"] != "tractor"),)
