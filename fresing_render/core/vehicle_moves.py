"""What a vehicle of the library can do with its moving parts (tasks 0884j, 0888f; no Blender).

``joints(sp, meta)`` -> the joints of a vehicle in parts, a base before what rides on it: one per hinge of its shapes (``kit.Door``), and what a
kind adds (a bus: it kneels, its halves bend). ``moves(sp, meta, …)`` -> what it does with them, each a ``Move``: a name, seconds, and which joints
go how far in which part of it. ``blender/vehicle_moves.py`` makes joints and lead motions of them; nothing runs while a film plays.

A kind that wants more than "every hinge by itself" has a module here: ``KINDS[kind] = module`` with ``joints(sp, meta)`` and ``moves(sp, meta,
place)`` (``vehicles/bus_moves.py``). ``Place`` = what stands around it: how high the kerb is, how high the mast's rails hang.
"""
from __future__ import annotations

import importlib
import math
from dataclasses import dataclass, field

KINDS = {"bus": "vehicles.bus_moves"}


@dataclass
class Joint:
    """One joint, in the vehicle's own frame (x forward, y left, z up, metres). ``node`` = its name here; ``carries`` = the nodes it moves
    itself; ``far`` = its value at the end of the move (radians or metres). ``follows`` = the joint it turns with, ``ratio`` times as far.
    ``when`` = the share of a move in which it goes. ``reach`` = (lowest, highest) value."""
    node: str
    label: str
    kind: str                           # "ROTATE" | "SLIDE"
    at: tuple
    axis: tuple
    far: float
    carries: tuple = ()
    on: str = ""
    follows: str = ""
    ratio: float = 0.0
    when: tuple = (0.0, 1.0)
    reach: tuple = ()


@dataclass
class Way:
    """What one joint does in a move: from ``v0`` to ``v1`` (radians or metres) between ``a`` and ``b`` percent of it."""
    node: str
    v0: float
    v1: float
    a: float = 0.0
    b: float = 100.0
    easing: str = "SMOOTH"


@dataclass
class Move:
    id: str
    label: str
    seconds: float
    ways: list = field(default_factory=list)
    about: str = ""
    warnings: list = field(default_factory=list)
    parts: tuple = ()                   # ((another move's id, from %, to %), …): a move made of others


@dataclass(frozen=True)
class Place:
    kerb: float = .15                   # metres the pavement lies above the road
    contact: float = 4.50               # metres the mast's rails hang above the road
    sunk: float = 0.0                  # metres its roof stands lower when the arm goes up (it kneels)
    mast: bool = False                 # rails were found above the arm


def hinge(node: str, d: dict, label: str = "", doors: dict | None = None) -> Joint:
    """A hinge of the shapes as a joint. One that turns back on the part it sits on, at the same time (a leaf on its arm), follows it."""
    how, far = d["how"], d["far"]
    on, when = d.get("on") or "", tuple(d.get("when") or (0.0, 1.0))
    if how == "slide":
        n = math.sqrt(sum(c * c for c in far))
        kind, axis, far = "SLIDE", tuple(c / n for c in far), n
    else:                                                               # ("y": + lifts what lies ahead of it)
        kind, axis, far = "ROTATE", {"z": (0.0, 0.0, 1.0), "x": (1.0, 0.0, 0.0), "y": (0.0, -1.0, 0.0)}[how], math.radians(far)
    up = (doors or {}).get(on)
    with_it = up is not None and how != "slide" and up["how"] == how and tuple(up.get("when") or (0.0, 1.0)) == when and not on.startswith("body")
    slack = .02 if kind == "ROTATE" else .005
    return Joint(node, label or words(node), kind, tuple(d["pivot"]), axis, far, (node,), on, on if with_it else "", far / math.radians(up["far"]) if with_it else 0.0, when,
                 (min(0.0, far) - slack * (far < 0), max(0.0, far) + slack * (far > 0)))


def words(node: str) -> str:
    return node.replace("_", " ").strip().capitalize()


def way(j: Joint, a: float = 0.0, b: float = 100.0, v0: float = 0.0, v1: float | None = None) -> Way:
    """The joint's own part of a move that runs from ``a`` to ``b`` percent."""
    p, q = (a + (b - a) * w for w in j.when)
    return Way(j.node, v0, j.far if v1 is None else v1, p, q)


def back(ways: list) -> list:
    """The same the other way round."""
    return [Way(w.node, w.v1, w.v0, 100.0 - w.b, 100.0 - w.a, w.easing) for w in reversed(ways)]


def _module(sp: dict):
    name = KINDS.get(sp.get("kind", ""))
    return importlib.import_module(f".{name}", __package__) if name else None


def joints(sp: dict, meta: dict) -> list:
    m = _module(sp)
    if m is not None:
        return m.joints(sp, meta)
    doors = meta["doors"]
    return in_order([hinge(n, d, "", doors) for n, d in doors.items()])


def in_order(js: list) -> list:
    """A joint after the one it rides on, after the one it turns with, and after every joint that carries more and its own nodes too."""
    left, out, seen = list(js), [], set()
    names = {j.node for j in js}
    needs = {j.node: {n for n in (j.on, j.follows) if n in names} | {q.node for q in js if len(q.carries) > len(j.carries) and set(q.carries) & set(j.carries)} for j in js}
    while left:
        now = [j for j in left if needs[j.node] <= seen]
        if not now:
            raise ValueError(f"the hinges of '{left[0].node}' hang on each other")
        out += now
        seen |= {j.node for j in now}
        left = [j for j in left if j.node not in seen]
    return out


def moves(sp: dict, meta: dict, place: Place = Place()) -> list:
    """Every kind without a module of its own: each hinge that sits on the vehicle itself, with what goes along with it."""
    m = _module(sp)
    if m is not None:
        return m.moves(sp, meta, place)
    js = joints(sp, meta)
    return [Move(j.node, j.label, 3.0, [way(j)], f"Opens {j.label.lower()} and shuts it again") for j in js if not j.follows]
