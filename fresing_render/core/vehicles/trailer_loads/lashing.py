"""How a load is tied down: straps, chains, a net, a cover, boards (task 0884k). What goes where: ``core/vehicles/loads.py``."""
from __future__ import annotations

from .. import loads
from ..trailer_chassis._kit import Bench
from ..trailer_frame import Shape


def lashing(v):
    s = Bench(v)
    loads.draw(s, v.ties)
    return s.ready()


MODULE = Shape("lashing", "Lashing", lashing, asks=("ties",))
