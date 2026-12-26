"""Cars: the choices every car has (task 0836e3; the cars are ``car_types/*.py``, put together by ``car_frame.py``)."""
from __future__ import annotations

from .spec import Field, Kind, Option

KINDS = (Kind("car", "Car", "car", (Field("doors", "Doors", (Option("closed", "Closed", 1), Option("driver", "Driver's door open", 0), Option("all", "All doors open", 0), Option("tailgate", "Tailgate or boot open", 0))),), weight=8.0),)
