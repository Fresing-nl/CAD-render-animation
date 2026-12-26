"""Find joints… (task 0754): what the window and the arrows show of the finder's proposals – no Blender.

``core/auto_joints.find`` gives a ``Finding``; this module turns it into the **rows** of the tick list (one per joint,
cylinder or mechanism that Make can make: a cylinder's or mechanism's own joints are made by it and get no row), keeps
the **ticks**, says which proposals are **already in the model** (same kind, same axis, mostly the same parts), gives the
**arrows** as line pieces (a slide a straight double arrow, a turn a ring with an arrow head round its axis) and the
**review record** of a made thing (task 0776's store, run "by the app").

Units: metres, world coordinates of the CAD pose.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import auto_joints as AJ
from .words import plural

HELPER = "app:find joints"              # the review run's helper (core/review_store.HELPERS "app:")
ASK = "Find joints…"
FUNCTION = "joints.find"                # the function list's id
SHAPES_TOO = "the shapes say so too"      # core/auto_joints.py's words where names and shapes give the same joint
TICKED, DOUBT, OFF = "ticked", "doubt", "off"       # a row's state: the arrow's and the row's colour
LIMITS_NOTE = ("Make sets how far each one goes as its Min and Max, from the shapes and a cylinder's stroke. A stop that is "
               "not drawn is not known")
LOOSE_NOTE = ("They go with the part nearest to them. Wrong? After Make select the part and press Add or Remove in the "
              "joint's Set-up")
LOOSE_SHOWN = 8                         # so many of the parts that touch nothing are listed
BALL = "ball"                           # a row whose shapes prove a ball in its socket (task 0857c)
WORDS = {BALL: "Ball", AJ.SLIDE: "Slide", AJ.TURN: "Turn", AJ.CYLINDER: "Cylinder", AJ.MECHANISM: "Mechanism"}
MECH_WORDS = {AJ.SCISSOR: "scissor lift", AJ.FOURBAR: "four-bar linkage", AJ.SLIDER: "slider-crank",
              AJ.OTHER: "linkage"}
SAME_ANGLE = math.cos(math.radians(0.5))
SAME_LINE = 0.001                       # m: two turns on one axis line
SAME_PARTS = 0.5                        # share of the parts both move, of all that either moves


@dataclass
class Row:
    """One line of the tick list."""
    id: str
    kind: str
    name: str                           # what moves, by its CAD name
    count: int                          # how many parts move
    why: str
    doubts: str
    rides_on: str = ""
    source: str = "shape"
    alternatives: tuple = ()
    ticked: bool = True
    partly: bool = False                # a joint of the project already moves part of it (task 0835i)

    @property
    def state(self) -> str:
        return OFF if not self.ticked else (DOUBT if self.doubts else TICKED)

    def title(self) -> str:
        return f"{self.id}  {WORDS.get(self.kind, self.kind)}: {self.name}"

    def about(self) -> str:
        s = plural(self.count, "part")
        if self.rides_on:
            s += f", rides on {self.rides_on}"
        return s


@dataclass
class LooseRow:
    """Parts that touch nothing, as a line of the window. ``near``: the part they were put with, ``gap`` m from them (nan:
    not measured); ``moves``: that part moves with one of the proposals."""
    id: str
    parts: tuple
    near: str
    gap: float
    moves: bool
    name: str

    def title(self) -> str:
        return self.name + (f" (+ {len(self.parts) - 1} more)" if len(self.parts) > 1 else "")

    def about(self) -> str:
        off = "" if self.gap != self.gap else f", {max(self.gap * 1000, 0.1):.1f} mm away" if self.gap < 1 else \
            f", {self.gap:.1f} m away"
        return f"{'moves along with' if self.moves else 'stands still, next to'} {self.near}{off}"


def loose_title(rows: list) -> str:
    """"6 parts touch nothing"."""
    n = sum(len(r.parts) for r in rows)
    return f"{plural(n, 'part')} {'touches' if n == 1 else 'touch'} nothing"


def shown(finding, skip=()) -> list:
    """The proposals that get a row: not the ones a cylinder / mechanism makes itself, not those in ``skip``."""
    return [p for p in finding.proposals if not p.part_of and p.id not in skip]


def rows_of(finding, name_of, skip=(), partly_=None) -> list:
    """The tick list, in the order to make them. ``name_of(proposal)`` = the moving side's name. A joint seen in the
    shapes (also by its name) starts ticked; one that comes from a name only does not (the user ticks it, study 0590 pick 2); of
    alternatives for one place only the first ticked one stays. ``partly_`` (``partly``'s answer): what a joint of the
    project already moves part of says so and starts not ticked."""
    out: list = []
    partly_ = partly_ or {}
    for p in shown(finding, skip):
        rides = p.rides_on
        owner = finding.get(rides) if rides else None
        if owner is not None and owner.part_of:             # the joint below belongs to a cylinder / mechanism
            rides = owner.part_of
        why = p.why or MECH_WORDS.get(p.mechanism.kind if p.mechanism is not None else "", "")
        doubts = "; ".join(t for t in (partly_.get(p.id, ("", ""))[1], p.doubts) if t)
        row = Row(p.id, p.kind, name_of(p), len(p.moving), why, doubts, rides, p.source, tuple(p.alternatives),
                  ticked=p.id not in partly_ and (p.source == "shape" or SHAPES_TOO in why), partly=p.id in partly_)
        if row.ticked and any(r.ticked or r.partly for r in out if linked(r, row)):
            row.ticked = False
        out.append(row)
    return out


def linked(a: Row, b: Row) -> bool:
    """Two rows for the same place (either names the other)."""
    return a.id != b.id and (b.id in a.alternatives or a.id in b.alternatives)


def tick(rows: list, rid: str, on: bool | None = None) -> bool:
    """Tick / untick one row (``on`` None: the other way); ticking takes the tick off its alternatives."""
    row = next((r for r in rows if r.id == rid), None)
    if row is None:
        return False
    row.ticked = (not row.ticked) if on is None else bool(on)
    if row.ticked:
        for r in rows:
            if linked(r, row):
                r.ticked = False
    return True


def tick_all(rows: list, on: bool) -> None:
    """All rows (of alternatives: the first; not what a joint of the project already moves part of), or none."""
    for r in rows:
        r.ticked = False
    if on:
        for r in rows:
            if not r.partly and not any((o.ticked or o.partly) and linked(o, r) for o in rows):
                r.ticked = True


def summary(rows: list) -> str:
    """"5 found, 4 ticked, 1 with a doubt"."""
    n = sum(1 for r in rows if r.ticked)
    d = sum(1 for r in rows if r.doubts)
    return f"{len(rows)} found, {n} ticked" + (f", {d} with a doubt" if d else "")


# ------------------------------------------------------------------------------------------------ a selection

def selection_moves(finding) -> None:
    """Looked at a selection: the selected parts are what moves. The finder takes the biggest body it read as the one
    that stands, and with a selection that is often the selection itself. A joint of its own (nothing rides on it, no
    cylinder or mechanism holds it) whose selected parts all stand is turned round."""
    chosen = set(finding.chosen)
    if len(chosen) >= len(finding.parts):
        return
    ps = finding.proposals
    below = {p.rides_on for p in ps} | {i for p in ps for i in p.members}
    for k, p in enumerate(ps):
        if (p.kind in (AJ.SLIDE, AJ.TURN) and not p.rides_on and not p.part_of and p.id not in below
                and chosen & set(p.against) and not chosen & set(p.moving)):
            ps[k] = replace(p, moving=p.against, against=p.moving, bodies=p.bodies[::-1])


# ------------------------------------------------------------------------------------------------ already there

@dataclass
class There:
    """A joint of the project in the CAD pose: its kind, axis and the parts it moves (indices into the parts read)."""
    name: str
    kind: str
    origin: np.ndarray
    direction: np.ndarray
    parts: set = field(default_factory=set)


def same_axis(kind: str, o1, d1, o2, d2) -> bool:
    """The same movement: parallel; for a turn also on one line."""
    d1, d2 = np.asarray(d1, float), np.asarray(d2, float)
    d1, d2 = d1 / np.linalg.norm(d1), d2 / np.linalg.norm(d2)
    if abs(float(d1 @ d2)) < SAME_ANGLE:
        return False
    if kind != AJ.TURN:
        return True
    w = np.asarray(o2, float) - np.asarray(o1, float)
    far = 4e-7 * float(np.abs(o1).max())            # a joint's place is a 32-bit number: ~0.5 mm at 5 km
    return float(np.linalg.norm(w - d1 * float(w @ d1))) <= SAME_LINE + far


def _alike(a: set, b: set) -> bool:
    return bool(a) and bool(b) and len(a & b) > SAME_PARTS * len(a | b)


def already(finding, joints: list, cylinders: list = (), mechanisms: list = ()) -> dict:
    """{proposal id: the name of what is there already}. ``joints``: ``There``; ``cylinders``: (name, barrel parts, rod
    parts); ``mechanisms``: (name, link parts). A joint made on the other side (the frame moves instead of the part)
    counts as the same one."""
    out: dict = {}
    for p in finding.proposals:
        if p.kind == AJ.CYLINDER and p.cylinder is not None:
            c = p.cylinder
            for name, barrel, rod in cylinders:
                if (set(c.barrel) & barrel and set(c.rod) & rod) or (set(c.barrel) & rod and set(c.rod) & barrel):
                    out[p.id] = name
        elif p.kind == AJ.MECHANISM and p.mechanism is not None:
            mine = {i for ln in p.mechanism.links for i in ln}
            for name, parts in mechanisms:
                if len(mine & parts) * 2 > min(len(mine), len(parts)):
                    out[p.id] = name
        elif p.kind in (AJ.SLIDE, AJ.TURN):
            own = {i for b in p.bodies[:1] if 0 <= b < len(finding.bodies) for i in finding.bodies[b].parts}
            for j in joints:
                if j.kind == BALL and (_alike(set(p.moving), j.parts) or _alike(own, j.parts)):
                    out[p.id] = j.name                       # task 0857c: a ball in its socket turns every way: no other row
                    break
                if j.kind != p.kind or not same_axis(p.kind, p.origin, p.direction, j.origin, j.direction):
                    continue
                if (_alike(set(p.moving), j.parts) or _alike(own, j.parts)
                        or _alike(set(p.against), j.parts)):
                    out[p.id] = j.name
                    break
    for p in finding.proposals:                              # a cylinder's / mechanism's own joints go with it
        if p.part_of in out:
            out[p.id] = out[p.part_of]
    return out


def partly(finding, joints: list, there: dict) -> dict:
    """{proposal id: (joint's name, words)}: what a joint of the project already moves part of – the same movement (kind and
    axis), some of the moving body's parts, none of the body it moves against (a joint that moves both only carries
    them). ``there``: ``already``'s answer. A cylinder / mechanism counts when one of its own joints does."""
    out: dict = {}

    def say(p, j):
        n = len(set(p.moving) & j.parts)
        out.setdefault(p.id, (j.name, f"'{j.name}' already moves part of it ({n} of {plural(len(p.moving), 'part')}): "
                                      "made too, the two add up"))
    for p in finding.proposals:
        if p.kind not in (AJ.SLIDE, AJ.TURN):
            continue
        own = set(finding.bodies[p.bodies[0]].parts) if 0 <= p.bodies[0] < len(finding.bodies) else set(p.moving)
        for j in joints:
            if j.kind != p.kind or not same_axis(p.kind, p.origin, p.direction, j.origin, j.direction):
                continue
            if there.get(p.id) != j.name and (not own & j.parts or set(p.against) & j.parts):
                continue
            if p.id not in there:
                say(p, j)
            owner = finding.get(p.part_of) if p.part_of else None
            if owner is not None and owner.id not in there and set(owner.moving) & j.parts:
                say(owner, j)
    return out


def up_direction(p, centre) -> np.ndarray:
    """The proposal's axis turned so that a plus value lifts what moves (a turn about a lying axis: its middle goes
    up; a slide that stands: up); any other axis as it was found."""
    d = np.asarray(p.direction, float)
    if p.kind == AJ.TURN and abs(d[2]) < 0.7:
        v = np.cross(d, np.asarray(centre, float) - np.asarray(p.origin, float))
        if v[2] < -1e-6:
            return -d
    elif p.kind == AJ.SLIDE and d[2] < -0.3:
        return -d
    return d


# ------------------------------------------------------------------------------------------------ arrows

def _square(d) -> tuple:
    a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.8 else np.array([0, 1.0, 0])
    u = np.cross(d, a)
    u /= np.linalg.norm(u)
    return u, np.cross(d, u)


def slide_lines(o, d, size: float) -> np.ndarray:
    """A straight arrow with a head at both ends, along the slide: (2n, 3) line ends."""
    o, d = np.asarray(o, float), np.asarray(d, float)
    u, v = _square(d)
    a, b = o - d * size, o + d * size
    out = [a, b]
    h = size * 0.22
    for end, s in ((a, 1.0), (b, -1.0)):
        for w in (u, -u, v, -v):
            out += [end, end + d * (s * h) + w * (h * 0.5)]
    return np.array(out)


def turn_lines(o, d, size: float, steps: int = 40) -> np.ndarray:
    """The axis as a short line and three quarters of a ring round it with a head at its end: (2n, 3) line ends."""
    o, d = np.asarray(o, float), np.asarray(d, float)
    u, v = _square(d)
    r = size * 0.55
    t = np.linspace(0.0, 1.5 * math.pi, steps)
    ring = o + r * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v)
    out = [o - d * size * 0.8, o + d * size * 0.8]
    for k in range(steps - 1):
        out += [ring[k], ring[k + 1]]
    end = ring[-1]
    along = -math.sin(t[-1]) * u + math.cos(t[-1]) * v       # the way a plus angle turns (right-hand rule)
    radial = math.cos(t[-1]) * u + math.sin(t[-1]) * v
    h = size * 0.22
    for w in (radial, -radial, d, -d):
        out += [end, end - along * h + w * (h * 0.5)]
    return np.array(out)


def arrows(finding, rid: str, size: float, direction=None) -> np.ndarray:
    """The line pieces of a row: its own axis, or those of the joints its cylinder / mechanism makes."""
    p = finding.get(rid)
    if p is None:
        return np.zeros((0, 3))
    todo = [p] if p.kind in (AJ.SLIDE, AJ.TURN) else [m for m in map(finding.get, p.members) if m is not None]
    if not todo:
        return slide_lines(p.origin, p.direction, size)
    out = []
    for m in todo:
        d = direction if (m is p and direction is not None) else m.direction
        s = size if m is p else size * 0.6
        out.append((slide_lines if m.kind == AJ.SLIDE else turn_lines)(m.origin, d, s))
    return np.concatenate(out)


# ------------------------------------------------------------------------------------------------ the review record

def how(p, direction=None) -> dict:
    """What was proposed, as plain values: the kind, the axis (world metres in the CAD pose)."""
    d = p.direction if direction is None else direction
    out = {"kind": p.kind, "origin": [round(float(x), 6) for x in p.origin],
           "direction": [round(float(x), 6) for x in d], "from": p.source, "row": p.id}
    if p.mechanism is not None:
        out["mechanism"] = p.mechanism.kind
    return out
