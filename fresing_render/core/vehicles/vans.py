"""Vans: the choices every design has (task 0836b; 0836e1 makes the designs, ``designs/van_*.py``)."""
from __future__ import annotations

from .spec import Field, Kind, Option

KINDS = (Kind(
    "van", "Van", "van",
    (Field("doors", "Doors", (Option("closed", "Closed", 1), Option("driver", "Driver's door open", 0), Option("slide", "Sliding door open", 0),
                              Option("rear", "Rear doors open", 0), Option("work", "Sliding and rear doors open", 0))),
     Field("load", "Load", (Option("none", "Empty", 1), Option("pallets", "Pallets with cartons", 0))),
     Field("extra", "Extras", (Option("none", "None", 14), Option("beacons", "Light bar on the roof", 1)))),
    weight=2.0),)
