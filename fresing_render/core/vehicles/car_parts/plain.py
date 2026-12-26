"""The plain parts that fit a car as they fit a van, one per slot (task 0903a: ``cab_parts/_plain.py``)."""
from ..cab_parts._plain import VANS

MODULES = tuple(p for p in VANS if p.slot in ("grille", "mirrors", "handles", "plateholder"))
