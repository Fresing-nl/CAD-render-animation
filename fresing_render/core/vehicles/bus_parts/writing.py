"""What is written on a bus: the lamps of its sign, its number in paint (task 0888b; the letters: ``bus_letters.py``)."""
from ..bus_frame import Shape


def sign(v):
    from ..bus_letters import lit
    return lit(v)


def number(v):
    from ..bus_letters import painted
    return painted(v)


MODULES = (Shape("sign", "Sign", sign, asks=("words", "plane", "wide", "pitch", "lamp", "sign_colour")), Shape("number", "Number", number, asks=("words", "plane", "high")))
