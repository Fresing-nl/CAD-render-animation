"""Find joints, part 1 (task 0751, study 0590): rigid bodies and joints from the contacts – no Blender, NumPy only.

``find(parts)`` looks at a FLAT list of placed parts (``core/auto_contacts.Part``) and PROPOSES what moves:

1. the contacts (``auto_contacts.contacts``);
2. what each pair's contacts still let move: fixed, rests on, slide, turn, slide-and-turn (a bare shaft in a bore),
   roll (a roller on a flat);
3. rigid bodies: fasteners (by name, ``core/fasteners``) glue what they touch, a bolt with its washer and nut is one
   thing, pins join one of their two sides, a roller joins the part it turns in, parts that nothing can move apart
   or that rest on each other are one – never across a pair that slides or turns;
4. the base (the biggest body) and a walk from it: every joint gets its moving side (the body beyond it and all
   that rides on it) and the joint it rides on;
5. joints that close a loop: a slide between two pinned ends is a hydraulic / pneumatic **cylinder** (its stages too),
   other loops a **mechanism** (scissor, four-bar, slider-crank, other).

It only proposes (``Proposal``: kind, axis, the parts that move, what they move against, why in plain words and what
speaks against it). Nothing is made: the button and the list are task 0754, names and bought parts task 0753. The
interface: ``tasks/0751/AUTO-JOINTS-API.md``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import auto_contacts as AC
from .auto_contacts import Contact, Part  # noqa: F401  (part of this module's interface)

SLIDE, TURN, CYLINDER, MECHANISM = "slide", "turn", "cylinder", "mechanism"
KINDS = (SLIDE, TURN, CYLINDER, MECHANISM)
# the mechanism kinds of blender/linkages.KINDS
SCISSOR, FOURBAR, SLIDER, OTHER = "SCISSOR", "FOURBAR", "SLIDER", "OTHER"


@dataclass
class Body:
    """Parts that move as one (indices into the part list). ``volume``: m³; ``base``: the body everything else is
    measured from (the biggest of its group)."""
    index: int
    parts: tuple
    volume: float
    base: bool = False


@dataclass
class Cylinder:
    """What ``blender/cylinders.create`` needs: barrel parts, rod parts, the stages between them (telescopic, barrel
    side first), the two pins as (origin, direction) world metres, and the parts each pin sits in (``barrel_carrier`` /
    ``rod_carrier``: the parts of the body on the other side of the pin; empty = the base)."""
    barrel: tuple
    rod: tuple
    stages: tuple
    barrel_pin: tuple
    rod_pin: tuple
    barrel_carrier: tuple
    rod_carrier: tuple


@dataclass
class Mechanism:
    """What ``blender/linkages.create`` needs: ``kind`` (SCISSOR / FOURBAR / SLIDER / OTHER, its ``KINDS``), the
    ``links`` (each a tuple of part indices, the base not among them), the ``base`` parts and the ``drive`` link (the
    index into ``links`` of the first link that turns on the base, -1 none)."""
    kind: str
    links: tuple
    base: tuple
    drive: int = -1


@dataclass
class Proposal:
    """One proposed joint, cylinder or mechanism. World coordinates, metres.

    ``id``: "J1", "J2" … in the order to make them (each after the one it ``rides_on``); cylinders "C1" …,
    mechanisms "M1" …. ``kind``: slide | turn | cylinder | mechanism. ``origin`` / ``direction``: the axis (a slide:
    a point in the middle of its contact; a cylinder: its barrel pin and the slide's direction; a mechanism: the input
    joint's axis). ``moving``: the parts that move (the moving body and everything riding on it); ``against``: the
    parts of the body it moves against. ``rides_on``: the id of the joint below it ("" = it stands on the base).
    ``why`` and ``doubts``: plain words – what was seen, and what speaks against it ("" = nothing). ``source``:
    "shape" (this task) or "name" (task 0753). ``part_of``: the cylinder / mechanism that makes this joint itself
    ("" = none: it is made as a joint). ``members``: a cylinder's / mechanism's joints. ``alternatives``: ids of other
    proposals for the same place (two candidates side by side, study 0749). ``bodies``: (moving body, other body)."""
    id: str
    kind: str
    origin: np.ndarray
    direction: np.ndarray
    moving: tuple
    against: tuple
    rides_on: str = ""
    why: str = ""
    doubts: str = ""
    source: str = "shape"
    part_of: str = ""
    members: tuple = ()
    alternatives: tuple = ()
    bodies: tuple = (-1, -1)
    cylinder: Cylinder | None = None
    mechanism: Mechanism | None = None


@dataclass
class Finding:
    """``find``'s answer: the parts looked at (``chosen`` = indices, all when none were chosen), the contacts, the
    bodies, the proposals in the order to make them, timings (s) and notes in plain words."""
    parts: list
    chosen: tuple
    contacts: list
    bodies: list
    proposals: list
    times: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)

    def joints(self) -> list:
        """The slide and turn proposals (members of cylinders and mechanisms included)."""
        return [p for p in self.proposals if p.kind in (SLIDE, TURN)]

    def get(self, pid: str):
        return next((p for p in self.proposals if p.id == pid), None)


def find(parts: list, chosen=None) -> Finding:
    """Propose the joints of ``parts``. ``chosen``: indices of the parts to look at (the selection) – then only those
    and the parts they touch are read; None = all."""
    raise NotImplementedError
