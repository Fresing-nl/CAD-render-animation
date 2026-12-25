"""Engines, gearboxes and electric drives by themselves, as they stand in a workshop or on a pallet (task 0896a)."""
from __future__ import annotations

from ..drivelines_alone import make, size
from ..spec import Design

DESIGN = Design("driveline_usual", "Engine or gearbox by itself", "driveline", size, make, offered=False, about="The engines, gearboxes and electric drives of the trucks, on a stand, a pallet or in the hook")
