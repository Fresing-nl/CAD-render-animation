"""What the yard is made of (task 0900a; no Blender): kinds with their choices, a model with its pieces, and what moves, by name and number.

Metres, degrees and tonnes. **z = 0 is the yard's ground** (the quay's or the jetty's top), the water stands at ``-quay``; the water lies towards −x, a boat's bow
points to +x. ``tasks/0900/YARD-API.md`` is the note for those who use it."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


class YardError(ValueError):
    """What does not go; the message is a sentence for the user."""


@dataclass(frozen=True)
class Field:
    """One choice: ``options`` = ((id, label), …), or numbers from ``lo`` to ``hi`` in ``step``s. The first option / ``start`` is a new one's;
    ``start`` None = worked out from the boat."""
    id: str
    label: str
    options: tuple = ()
    lo: float = 0.0
    hi: float = 0.0
    step: float = 0.0
    unit: str = ""
    start: object = None

    def problem(self, v) -> str:
        if self.options:
            return "" if v in [o[0] for o in self.options] else f"{self.label}: one of {', '.join(o[1] for o in self.options)}."
        if v is None:
            return ""
        ok = isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and self.lo - 1e-9 <= v <= self.hi + 1e-9
        return "" if ok else f"{self.label}: {self.lo:g} to {self.hi:g} {self.unit}".rstrip() + "."


QUAY = Field("quay", "Ground above the water", lo=.3, hi=8, step=.1, unit="m")
GROUND = Field("ground", "Quay and ground round it", (("on", "With it"), ("off", "Without")))


@dataclass(frozen=True)
class Kind:
    id: str
    title: str
    group: str                              # "small" (boats) or "ship"
    make: object                            # make(b: Bench, boat: Boat, s: dict) -> None
    fields: tuple = ()
    most: float = 0.0                       # the heaviest boat it is made for, tonnes
    longest: float = 0.0                    # … and the longest, metres
    about: str = ""
    quay: object = 1.0                      # how high its ground usually lies over the water, or a function (boat, choices) that says it

    shortest: float = 0.0                   # … and the shortest
    fin: bool = True                        # does a yacht on her short deep keel go on it?
    flat: float = 0.0                       # how much of her half beam must be flat bottom amidships

    def field(self, name):
        return next((f for f in (*self.fields, QUAY, GROUND) if f.id == name), None)


@dataclass(frozen=True)
class Control:
    """What one sets: a number with a name. ``speed`` = units a second as real ones go; ``rest`` = where the boat stands dry on it."""
    id: str
    title: str
    lo: float
    hi: float
    rest: float
    unit: str = "m"
    speed: float = 0.0


@dataclass(frozen=True)
class Motion:
    """A part follows a control: ``slide`` along ``axis`` or ``turn`` about the line through ``at``. Its amount (metres, degrees) = ``per`` x the
    control's value, or read from ``table`` ((value, amount), …). ``on``: the part it rides on. Everything is drawn where the amount is 0."""
    node: str
    control: str
    how: str = "slide"
    axis: tuple = (0, 0, 1)
    at: tuple = (0, 0, 0)
    per: float = 1.0
    on: str = ""
    table: tuple = ()

    def amount(self, v: float) -> float:
        if self.table:
            return float(np.interp(v, [p[0] for p in self.table], [p[1] for p in self.table]))
        return self.per * v

    def matrix(self, v: float) -> np.ndarray:
        a, k = self.amount(v), np.asarray(self.axis, float)
        k = k / np.linalg.norm(k)
        M = np.eye(4)
        if self.how == "slide":
            M[:3, 3] = k * a
            return M
        M[:3, :3] = rotation(k, a)
        c = np.asarray(self.at, float)
        M[:3, 3] = c - M[:3, :3] @ c
        return M


@dataclass(frozen=True)
class Rope:
    """A rope, straight from ``a`` on part ``on_a`` to ``b`` on part ``on_b`` ("" = stands still): drawn again at every pose."""
    name: str
    a: tuple
    b: tuple
    on_a: str = ""
    on_b: str = ""
    r: float = .008
    mat: str = "rope_wire"


@dataclass
class Rest:
    """Where the boat stands: ``at`` = her own zero in the yard, ``pitch`` = bow up (degrees), on part ``on``. ``water`` = the control that is the
    water's height round her, "" = the sea's."""
    at: tuple = (0, 0, 0)
    pitch: float = 0.0
    on: str = ""
    water: str = ""
    turn: float = 0.0
    roll: float = 0.0                       # her port side down (degrees): launched sideways


@dataclass
class Model:
    """One yard piece's shape. ``pieces`` {id: [Part]} are drawn once and stand at ``places`` [(id, part's node, 4 x 4)]."""
    pieces: dict
    places: list
    controls: dict
    motions: list
    ropes: list
    rest: Rest
    water: float
    sea: list                               # outlines (x, y) of the water, the first the outside, the rest what stays dry
    notes: list                             # sentences: what one must know
    facts: dict                             # what was worked out: hoists, blocks, capacity …
    boat: object = None
    spec: dict = field(default_factory=dict)
    grown: dict = field(default_factory=dict)          # part -> up to which height it is grown over, as it is drawn; the ground: a hand above the water
    berths: list = field(default_factory=list)         # 4 x 4 each: where other boats of her kind stand (racks, side berths)
    people: list = field(default_factory=list)         # (pose, part, 4 x 4, outfit, look): who works here
    rides: list = field(default_factory=list)          # (choices of ``core/vehicles``, part, 4 x 4): vehicles that belong to it
    inside: tuple = ()                                 # the parts that stand in the dock's own water (``rest.water``), not the sea's

    def values(self, values: dict | None = None) -> dict:
        out = {k: c.rest for k, c in self.controls.items()}
        for k, v in (values or {}).items():
            if k not in self.controls:
                raise YardError(f"There is nothing here called “{k}”. It has: {', '.join(self.controls) or 'nothing that moves'}.")
            c = self.controls[k]
            out[k] = min(max(float(v), c.lo), c.hi)
        return out

    def pose(self, values: dict | None = None) -> dict:
        """{node: 4 x 4} of every part at these numbers; a part that is not named stands still."""
        v, out = self.values(values), {"": np.eye(4), "body": np.eye(4), "ground": np.eye(4)}
        for m in self.motions:                                                     # in order: what is ridden on comes first
            out[m.node] = (out[m.node] if m.node in out else out[m.on]) @ m.matrix(v[m.control])
        for _i, node, _m in self.places:
            out.setdefault(node, np.eye(4))
        return out

    def level(self, values: dict | None = None) -> float:
        """The water's height round the boat."""
        return self.values(values)[self.rest.water] if self.rest.water else self.water

    def boat_at(self, values: dict | None = None) -> tuple:
        """(4 x 4 of the boat, does she float?). She stands on what carries her until the water lifts her. A picture's rule – she comes level over the last
        bit of a slope –, not a launching calculation."""
        r = self.rest
        M = np.eye(4)
        lean = lambda f: rotation((0, 0, 1), r.turn) @ rotation((0, 1, 0), -r.pitch * f) @ rotation((1, 0, 0), -r.roll * f)      # noqa: E731
        M[:3, :3] = lean(1.0)
        M[:3, 3] = r.at
        M = self.pose(values)[r.on or ""] @ M
        w = self.level(values)
        deep = w - (M @ [0, 0, self.boat.z, 1])[2]                                 # how far her own waterline lies under water
        reach = abs(math.sin(math.radians(r.pitch))) * self.boat.length * .3 + abs(math.sin(math.radians(r.roll))) * self.boat.beam * .5
        if deep >= -reach and (r.pitch or r.roll):
            f = min(1.0, max(0.0, -deep / max(reach, 1e-9)))
            at = M[:3, 3].copy()
            M[:3, :3] = lean(f)
            M[:3, 3] = at
        if deep >= 0:
            M[2, 3] = w - self.boat.z
        return M, bool(deep >= 0)

    def afloat(self) -> dict:
        """The one number that has her swim, all else at rest; {} = she stays dry on this one."""
        return next(({k: v} for k, c in self.controls.items() for v in (c.lo, c.hi) if self.boat_at({k: v})[1]), {})

    def rope_ends(self, values: dict | None = None) -> list:
        p = self.pose(values)
        return [((p[r.on_a] @ [*r.a, 1])[:3], (p[r.on_b] @ [*r.b, 1])[:3]) for r in self.ropes]

    def triangles(self, all_places=False) -> int:
        if all_places:
            return sum(len(p.T) for i, _n, _m in self.places for p in self.pieces[i])
        return sum(len(p.T) for ps in self.pieces.values() for p in ps)


def rotation(axis, degrees: float) -> np.ndarray:
    k = np.asarray(axis, float)
    k = k / np.linalg.norm(k)
    a = math.radians(degrees)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def place(at=(0, 0, 0), turn=0.0, R=None, flip=False, stretch=(1, 1, 1)) -> np.ndarray:
    """A 4 x 4: ``turn`` degrees about the upright; ``flip`` = the mirrored twin (y -> −y first)."""
    M = np.eye(4)
    M[:3, :3] = (rotation((0, 0, 1), turn) if R is None else np.asarray(R, float)) @ np.diag(np.asarray(stretch, float) * (1, -1 if flip else 1, 1))
    M[:3, 3] = at
    return M
