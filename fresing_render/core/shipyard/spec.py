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
    share: tuple = ()                       # (another control, ((value, share), …)): how much of it counts – what stands on the barge goes up and down with it

    def amount(self, v: float) -> float:
        if self.table:
            return float(np.interp(v, [p[0] for p in self.table], [p[1] for p in self.table]))
        return self.per * v

    def matrix(self, v: float, share: float = 1.0) -> np.ndarray:
        a, k = self.amount(v) * share, np.asarray(self.axis, float)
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
    long: float = 0.0                       # a hose or a slack line of this length hangs down between its ends …
    piece: tuple = (0, 1)                   # … and is made of straight pieces: which one, of how many

    def ends(self, a, b):
        if self.piece[1] == 1:
            return a, b
        t = np.linspace(0, 1, self.piece[1] + 1)
        line = lambda s: a + np.outer(t, b - a) - np.outer(4 * s * t * (1 - t), (0, 0, 1))                       # noqa: E731
        length = lambda s: np.linalg.norm(np.diff(line(s), axis=0), axis=1).sum()                               # noqa: E731
        lo, hi = 0.0, self.long
        for _n in range(18):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if length(m) < self.long else (lo, m)
        P = line(lo)
        return P[self.piece[0]], P[self.piece[0] + 1]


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
    holds: list = field(default_factory=list)          # (x, y) in her own numbers: where something holds her from below
    gear: frozenset = frozenset()                      # pieces that are loose things: carried off before the water comes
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
            out[m.node] = (out[m.node] if m.node in out else out[m.on]) @ m.matrix(v[m.control], float(np.interp(v[m.share[0]], [p[0] for p in m.share[1]], [p[1] for p in m.share[1]])) if m.share else 1.0)
        for _i, node, _m in self.places:
            out.setdefault(node, np.eye(4))
        return out

    def cleared(self, values: dict | None = None) -> tuple:
        """({numbers of ``people``}, {numbers of ``places``}) that are not there at these numbers: nobody stays, and no loose gear, where the water comes."""
        P, sea, lock = self.pose(values), self.water, self.level(values)

        def wet(node, M):
            p = P.get(node, np.eye(4)) @ M[:, 3]
            return p[2] < (lock if self.rest.water and node in self.inside else sea) - .02
        return {i for i, (_p, node, M, *_o) in enumerate(self.people) if wet(node, M)}, {i for i, (key, node, M) in enumerate(self.places) if key in self.gear and wet(node, M)}

    def level(self, values: dict | None = None) -> float:
        """The water's height round the boat."""
        return self.values(values)[self.rest.water] if self.rest.water else self.water

    def boat_at(self, values: dict | None = None) -> tuple:
        """(4 x 4 of the boat, does she float?). She stands on what carries her; on a slope she comes level about the last support that still holds
        her, then lifts straight up, so nothing she stood on goes through her. A picture's rule, not a launching calculation."""
        r = self.rest
        lean = rotation((0, 0, 1), r.turn) @ rotation((0, 1, 0), -r.pitch) @ rotation((1, 0, 0), -r.roll)
        P = self.pose(values)[r.on or ""]
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = P[:3, :3] @ lean, P[:3, :3] @ np.asarray(r.at, float) + P[:3, 3]
        w, R1 = self.level(values), M[:3, :3].copy()
        ahead = math.degrees(math.atan2(R1[1, 0], R1[0, 0]))
        Rot = R1 @ rotation((0, 0, 1), ahead).T
        angle = math.degrees(math.acos(min(1.0, max(-1.0, (np.trace(Rot) - 1) / 2))))
        if angle < .01:                                                            # she stands level: the water lifts her off
            up = w - self.boat.z - M[2, 3]
            M[2, 3] += max(0.0, up)
            return M, bool(up >= -1e-9)
        axis = np.array([Rot[2, 1] - Rot[1, 2], Rot[0, 2] - Rot[2, 0], Rot[1, 0] - Rot[0, 1]])
        turned = lambda f: rotation(axis, angle * f) @ rotation((0, 0, 1), ahead)                                                 # noqa: E731
        held = [(M @ [x, y, z, 1])[:3] for x, y in self.holds if (z := self.boat.height(x, y)) is not None]

        def stands(R):
            """How high her zero is when she lies on her supports at this attitude."""
            z = M[2, 3]
            for _n in range(3):
                Q = (np.array(held) - (*M[:2, 3], z)) @ R if held else np.zeros((0, 3))
                gap = [q[2] - h for q in Q if (h := self.boat.height(q[0], q[1])) is not None]
                z += max(gap, default=0.0) / max(.2, R[2, 2])
            return z
        reach = abs(R1[2, 0]) * self.boat.length * .3 + abs(R1[2, 1]) * self.boat.beam * .5
        first = (M @ [0, 0, self.boat.z, 1])[2] - reach                            # the water's height where she begins to lift …
        if w <= first:
            return M, False
        last = max(stands(turned(0)) + self.boat.z, first + 1e-6)                  # … and where she swims
        f = min(1.0, max(0.0, (last - w) / (last - first)))
        M[:3, :3] = turned(f)
        M[2, 3] = max(stands(M[:3, :3]), w - self.boat.z) if f <= 0 else stands(M[:3, :3])
        return M, bool(f <= 0)

    def afloat(self) -> dict:
        """The one number that has her swim, all else at rest; {} = she stays dry on this one."""
        return next(({k: v} for k, c in self.controls.items() for v in (c.lo, c.hi) if self.boat_at({k: v})[1]), {})

    def rope_ends(self, values: dict | None = None) -> list:
        p = self.pose(values)
        return [r.ends((p[r.on_a] @ [*r.a, 1])[:3], (p[r.on_b] @ [*r.b, 1])[:3]) for r in self.ropes]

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
