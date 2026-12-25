"""Semi-trailers: one kind per job, with the choices every design of it has (task 0836d1). The shapes: ``designs/semi_*.py`` on the tools of
``trailer_parts.py`` (chassis, wheels, lamps, legs) and ``trailer_bodies.py`` (curtain, box, container, tanks).

(Not called ``trailers.py``: that name is ``vehicles.trailers(sp)``, the function.) All of them couple by a king pin (``hitch`` of each design). The field ids are shared: ``legs`` = the landing legs.
"""
from __future__ import annotations

from .spec import Field, Kind, Option

LEGS = Field("legs", "Landing legs", (Option("down", "Down, parked alone", 1), Option("up", "Up, behind a truck", 1)))


def pose(sp: dict) -> dict:
    """Landing legs up, body tipped, ramps down = the other end of their ``Door``; at rest a trailer stands on its legs, ready to load."""
    return {n: 1.0 for n, there in (("legs", "up"), ("tip", "up"), ("ramps", "down")) if sp.get(n) == there}


def _kind(i, title, weight, *fields, zones=False):
    return Kind(i, title, "trailer", (*fields, LEGS), weight=weight, zones=lambda sp: zones, waist=lambda sp: 1.6, pose=pose)


KINDS = (
    _kind("semi_curtain", "Curtain-side semi-trailer", 6, zones=True),
    _kind("semi_box", "Box semi-trailer", 3, zones=True),
    _kind("semi_reefer", "Refrigerated semi-trailer", 3, zones=True),
    _kind("semi_flat", "Flat-bed semi-trailer", 1.5),
    _kind("semi_container", "Container semi-trailer", 2.5, Field("load", "Container", (
        Option("none", "None", 2), Option("c20", "20 ft", 2), Option("c40", "40 ft", 4), Option("c45", "45 ft, high", 2))), zones=True),
    _kind("semi_tipper", "Tipping semi-trailer", 2.5, Field("tip", "Body", (Option("down", "Down", 1), Option("up", "Tipped", 0))), zones=True),
    _kind("semi_tank", "Tank semi-trailer", 1.5, zones=True),
    _kind("semi_low", "Low loader", 1, Field("ramps", "Ramps", (Option("up", "Up", 1), Option("down", "Down", 0)))),
    _kind("semi_long", "Extendable semi-trailer", .6, Field("length", "Length", (Option("closed", "Pushed together", 2), Option("out", "Pulled out", 1)))),
    _kind("semi_heavy", "Modular heavy-load trailer", .3),
)
