"""Tugs and the craft that work in harbours (task 0892d): the kinds. Each design is a type put together from modules (``ship_frame.py``), so a kind has no choices of its own."""
from .spec import Kind

KINDS = (
    Kind("tug", "Tug", "harbour", (), 1),
    Kind("workcraft", "Harbour and work craft", "harbour", (), 1),
)
