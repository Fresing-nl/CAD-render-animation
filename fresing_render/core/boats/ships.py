"""Big ships (task 0890a): the kinds. Each design is a type of ship put together from modules (``ship_frame.py``), so a kind has no choices of its own."""
from .spec import Kind

KINDS = (
    Kind("heavy", "Heavy transport", "big", (), .8),
    Kind("cargo", "Cargo ship", "big", (), 2),
    Kind("carrier", "Car carrier and ferry", "big", (), .8),
    Kind("offshore", "Offshore ship", "big", (), 1.2),
    Kind("platform", "Platform with columns", "big", (), .4),
)
