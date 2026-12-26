"""Pickups and SUVs: the choices every design has (task 0836e2; the designs are ``designs/pickup_*.py`` and ``suv_*.py``)."""
from __future__ import annotations

from .spec import Field, Kind, Option

KINDS = (
    Kind("pickup", "Pickup", "car",
         (Field("bed", "Bed", (Option("open", "Open", 5), Option("cover", "Flat cover", 3), Option("box", "Tool box and rack", 2))),), weight=1.0),
    Kind("suv", "SUV", "car", (Field("extra", "Extras", (Option("none", "None", 8), Option("rack", "Roof rack", 1))),), weight=2.0),
)
