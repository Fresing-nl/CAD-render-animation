"""What opens on a bus, and what is seen behind it (task 0888b; no Blender). How a type says what opens on it: ``tasks/0888/BUS-API.md``.

A part of the bus says in ``opens`` what can be opened on it: ``Opens("motor", {"motor_cover": "Motor cover"}, "motor_room", room)``. From that come,
without another line anywhere: the choice "Motor cover open, 0 – 100 %" on the page (``WHAT``), a hinge of its own in a vehicle in parts, and the
piece ``motor_room`` behind the cover – only where somebody can see it: a shut bus is as light as before. The flaps are drawn with ``bus_kit.cover`` (a side)
and ``bus_kit.End.flap`` (front, rear).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

# what can stand open: id -> what the user reads (in this order on the page)
WHAT = {"motor": "Motor cover open", "flaps": "Flaps along the sill open", "luggage": "Luggage flaps open", "roof": "Covers on the roof open", "filler": "Charging or filling flap open", "front": "Front flap open",
        "window": "Driver's window open"}


@dataclass(frozen=True)
class Opens:
    """``nodes`` = {the part that moves: its plain name}; ``behind`` = the shape that draws what is seen there ("" = nothing), ``room(v)`` = where: [(x0, x1, y0, y1, z0, z1), …]
    in the module's own coordinates, x0 < x1, as it stands on the bus (a rear reaches to -x)."""
    id: str
    nodes: dict
    behind: str = ""
    room: Callable = lambda v: ()
    when: Callable = lambda v: True         # does this one have it?
    bare: Callable = lambda v: False        # it has no cover: what is there is always seen
    nth: Callable = None                    # a number the shape behind it gets (packs); None = the how manieth of its kind on this bus


def fact(i: str) -> str:
    return "open_" + i


FACTS = {fact(i): f"how far it stands open, 0 … 1: {t[0].lower() + t[1:-5]}" for i, t in WHAT.items()}
