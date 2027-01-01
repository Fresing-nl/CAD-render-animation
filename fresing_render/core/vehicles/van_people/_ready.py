"""Vans for people put together already (task 0887g): what 0887h offers as ready-made ones. Every one is only choices – each can be changed afterwards.

``ready()`` -> ``Ready``s; ``choices(r, design)`` = what ``spec.new("van", **…)`` takes for that van type, or a ``ValueError`` in words when the type has no such length or roof.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Ready:
    id: str
    label: str
    size: str                           # small | medium | large: which van types it is meant for
    lengths: tuple                      # the lengths it fits, best first
    pick: dict = field(default_factory=dict)


GLAZED = {"form": "glazed", "wall": "none"}


def _r(i, label, size, lengths, **pick):
    return Ready(i, label, size, lengths, {**GLAZED, **pick})


READY = (
    _r("taxi", "Taxi", "small", ("l2", "l1"), floor=["seats"], in_front=["driver"], on_roof=["taxi_sign"], van_glass="tinted"),
    _r("taxi_large", "Taxi for eight", "medium", ("l1", "l2"), floor=[["minibus", {"rows": 2}]], in_front=["driver"], on_roof=["taxi_sign"], outside=["entry_step"], van_glass="tinted"),
    _r("shuttle", "Hotel shuttle", "medium", ("l2",), floor=["luggage", ["minibus", {"rows": 2, "people": "half"}]], in_front=["driver"], outside=["entry_step"], van_glass="tinted"),
    _r("wheelchair_small", "Small van for a wheelchair", "small", ("l2",), floor=["ramp", "wheelchair"], in_front=["driver"], van_glass="tinted"),
    _r("camper", "Camper with a lifting roof", "medium", ("l2",), roof="low", floor=["seats"], left=[["kitchen", {"wood": "cabinet"}]], in_front=["driver"], on_roof=["lifting_roof"], outside=["awning"], van_glass="dark"),
    _r("camper_high", "Camper with a high roof", "medium", ("l2",), roof="low", floor=["seats"], left=["kitchen"], in_front=["driver"], on_roof=["high_top"], outside=["awning"], van_glass="dark"),
    _r("airport", "Airport shuttle", "large", ("l4", "l5", "l3"), roof="high", drive="twin", floor=["luggage", ["minibus", {"style": "coach", "people": "half"}]], in_front=["driver"], outside=["entry_step"], on_roof=["cooler"], van_glass="tinted"),
    _r("minibus", "Minibus", "large", ("l3", "l4"), roof="high", drive="twin", floor=[["minibus", {"people": "half"}]], in_front=["driver"], outside=["entry_step"], van_vents="slide", van_glass="tinted"),
    _r("minibus_long", "Minibus with 22 seats", "large", ("l5",), roof="high", drive="twin", floor=[["minibus", {"style": "coach", "people": "half"}]], in_front=["driver"], outside=["entry_step"], on_roof=["cooler"], van_vents="slide", van_glass="tinted"),
    _r("school", "School bus", "large", ("l4", "l5", "l3"), roof="high", drive="twin", floor=[["minibus", {"style": "bench", "people": "children"}]], in_front=["driver"], outside=["entry_step"], on_roof=["school_front", "school_rear"], van_vents="slide"),
    _r("wheelchair_lift", "Van for wheelchairs, with a lift", "large", ("l3", "l4"), roof="high", floor=["lift_in", "wheelchair", ["seats", {}]], in_front=["driver"], outside=["entry_step"], van_glass="tinted"),
    _r("ambulance", "Ambulance", "large", ("l3",), roof="high", floor=["stretcher"], left=["attendant", "cabinets"], in_front=["driver"], outside=["entry_step"], on_roof=["blue_bar", "blue_rear"], at_front=["blue_front"], van_glass="dark"),
    _r("patient", "Van for patients, lying", "medium", ("l2",), floor=["stretcher"], right=["attendant"], in_front=["driver"], van_glass="dark"),
    _r("camper_large", "Large camper", "large", ("l4", "l5"), roof="high", floor=["bed", "table"], left=["kitchen", "wardrobe"], right=["washroom"], in_front=["driver"], outside=["awning", "entry_step"], on_roof=["roof_window"], van_glass="dark"),
    Ready("crew", "Crew van", "large", ("l3", "l4"), {"form": "crew", "in_front": ["driver", "beside", "second"]}),
    Ready("crew_medium", "Crew van, medium", "medium", ("l2", "l1"), {"form": "crew", "in_front": ["driver", "second"]}),
)


def ready(size: str = "") -> tuple:
    return tuple(r for r in READY if not size or r.size == size)


def choices(r: Ready, design: str) -> dict:
    """What to hand to ``spec.new("van", …)`` for the van type ``design`` ("van_large")."""
    from .. import van_frame as F
    t = F.module("van", design.removeprefix("van_"))
    form = r.pick["form"]
    have = {s.id for s in t.steps if not getattr(s, "forms", ()) or form in s.forms}
    length = next((q for q in r.lengths if q in have), None)
    if length is None or form not in t.forms:
        raise ValueError(f"{t.label} is not made as {r.label[0].lower() + r.label[1:]}")
    out = {**r.pick, "design": design, "length": length}
    if out.get("roof") and out["roof"] not in t.roofs:
        raise ValueError(f"{t.label} has no {out['roof'].replace('_', ' ')} roof for {r.label[0].lower() + r.label[1:]}")
    if out.get("drive") and out["drive"] not in t.drives:
        out.pop("drive")
    return out
