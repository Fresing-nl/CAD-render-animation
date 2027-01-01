"""What drives a bus (task 0888a): tonnes against a diesel, where its energy can be, what it brings onto the roof (REF-buses.md, part 5)."""
from ..bus_frame import Power

MODULES = (
    Power("diesel", "Diesel", weight=6),
    Power("hybrid", "Diesel hybrid", weight=2, mass=.35, brings=("battery_small",), places=("roof", "rear")),
    Power("gas", "Gas", weight=2, mass=.10, brings=("gas_bottles",), places=("roof",), not_for=("double", "old")),
    Power("battery", "Battery", weight=5, mass=lambda v: -.45 + (0.0 if v.energy_at == "roof" else 2.6), asks=("energy_at",), brings=("batteries",), places=("roof", "rear", "floor"), law=2.0, not_for=("old",)),
    Power("hydrogen", "Hydrogen", weight=.6, mass=.55, brings=("hydrogen_bottles",), places=("roof",), law=2.0, not_for=("double", "old", "coach")),
)
