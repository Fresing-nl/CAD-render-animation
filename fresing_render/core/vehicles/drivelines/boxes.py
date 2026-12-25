"""The gearboxes as modules, and the electric motors that stand in their place (task 0896a). The shapes: ``gears.py``, ``electric.py``."""
from __future__ import annotations

from ..truck_drive import Gearbox
from . import electric, gears

ASKS = ("tilt", "rail", "open", "condition", "colour", "pump", "transfer", "lever")
MODULES = (*(Gearbox(i, gears.LABEL[i], gears.gearbox(i), weight=0, asks=ASKS, mass=gears.MASS[i], length=L) for i, L in gears.LENGTH.items()),
           Gearbox("motor", "Motor with its gears", electric.motor, weight=0, asks=("rail", "open", "condition", "colour"), mass=.42, length=electric.MOTOR, low=electric.LOW, electric=True),
           Gearbox("axle_motors", "Motors at the axle", electric.axle_motors, weight=0, asks=("open", "condition", "colour"), mass=.46, electric=True))
