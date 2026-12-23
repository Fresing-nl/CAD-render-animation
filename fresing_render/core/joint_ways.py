"""The free way of a joint in words and as its limits (task 0852j) – no Blender.

``core/free_way`` says how far a slide or a turn goes each way until two parts meet. This module puts that beside a joint:

* ``Side`` – one way: how far (m / rad, ``inf`` = nothing in the way) and why it ends there: "TABLE meets COLUMN", "the end
  of LINEAR RAIL X" (a slide ends where what it slides on ends, when that comes first) or, for a guessed sliding door,
  its own width.
* ``Ways`` – both ways: the words of a row (``text``), the limits (``limits``), with a gap left when asked.
* ``of_finding`` – the ways of the finder's slides and turns (``core/auto_joints.Finding``).

A cutter may go into its workpiece (``through``): a mill's Z does not end on its stock. What gives way – hoses, cables,
drag chains, ropes, way covers, bellows (``gives_way``, by its name) – is left out: it does not end a way.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace

import numpy as np

from . import auto_joints as AJ
from . import free_way as FW

GAP = 0.005                             # m: what "Leave 5 mm" leaves
WIDE = 10.0                             # m: the limit of a slide with nothing in the way at all
GUIDE = 1.2                             # a guide is at least this much longer than what slides along it
HELD_M, HELD_RAD = 0.002, math.radians(2.0)     # less than this both ways together: it stands in something, no way to speak of
WORKPIECE = re.compile(r"(?<![A-Z])(STOCK|WORK ?PIECE|BLANK|BILLET|RAW PART|WERKSTUK|RUWDEEL|WERKST(?:UE|Ü|U)CK|ROHTEIL|ROHLING"
                       r"|FINISHED PART|FERTIGTEIL"
                       r")"
                       r"(?![A-Z])")


@dataclass
class Side:
    """How far it goes one way. ``why``: "" (a contact), "guide" (the end of what it slides on), "width" (a door's own
    width), "stroke" (a cylinder is all the way in or out). ``mover`` / ``hit``: the names of the two parts (guide: ``hit`` =
    the guide; stroke: the cylinder). ``size``: metres per unit of the joint's value (a model scaled after the joint was made)."""
    way: float = math.inf
    mover: str = ""
    hit: str = ""
    why: str = ""
    radius: float = 0.0
    size: float = 1.0

    @property
    def open(self) -> bool:
        return math.isinf(self.way)

    def left(self, kind: str, gap: float) -> float:
        """The way with ``gap`` (m) left before the two parts meet (the end of a guide needs none)."""
        if self.open or not gap or self.why:
            return self.way
        return max(0.0, self.way - (gap / self.size if kind == FW.SLIDE else gap / max(self.radius, 0.001)))

    def words(self) -> str:
        if self.why == "guide":
            return f"the end of {self.hit}"
        if self.why == "stroke":
            return f"the stroke of {self.hit}"
        if self.why == "width":
            return "its own width"
        return f"{self.mover} meets {self.hit}" if self.hit else "nothing in the way"


@dataclass
class Ways:
    """Both ways of a joint from where it stands; ``minus`` against its arrow, ``plus`` along it."""
    kind: str
    minus: Side = field(default_factory=Side)
    plus: Side = field(default_factory=Side)

    def sized(self, k: float) -> "Ways":
        """The same ways of a slide in units of ``k`` metres."""
        if self.kind != FW.SLIDE or k == 1.0:
            return self
        return replace(self, **{n: replace(s, way=s.way / k, size=s.size * k)
                                for n, s in (("minus", self.minus), ("plus", self.plus))})

    def within(self, lo: float, hi: float, name: str, at: float = 0.0) -> "Ways":
        """Not past what the cylinder ``name`` can reach: ``lo`` … ``hi`` in the joint's values; it stands at ``at``."""
        ends = [Side(max(0.0, v), hit=name, why="stroke") for v in (at - lo, hi - at)]
        return replace(self, minus=min(self.minus, ends[0], key=lambda s: s.way), plus=min(self.plus, ends[1], key=lambda s: s.way))

    def flipped(self) -> "Ways":
        return replace(self, minus=self.plus, plus=self.minus)

    @property
    def free(self) -> bool:
        """Nothing in the way at all: a turn goes all the way round."""
        return self.minus.open and self.plus.open

    @property
    def held(self) -> bool:
        """It can hardly move: the parts stand in each other's way where they are."""
        return self.minus.way + self.plus.way < (HELD_M if self.kind == FW.SLIDE else HELD_RAD)

    def limits(self, gap: float = 0.0, at: float = 0.0, now: tuple | None = None) -> tuple | None:
        """(lowest, highest) value of the joint, whose value now is ``at``; None: no limits to set (free, or held). ``now``:
        the limits it has: a side with nothing in the way keeps its own."""
        if self.free or self.held:
            return None
        wide = WIDE if self.kind == FW.SLIDE else FW.FULL
        now = now or (at - wide, at + wide)
        return (min(now[0], at) if self.minus.open else at - self.minus.left(self.kind, gap),
                max(now[1], at) if self.plus.open else at + self.plus.left(self.kind, gap))

    def text(self, gap: float = 0.0, at: float = 0.0) -> str:
        """In the joint's own values (it stands at ``at`` now): "−20.0 mm (END MILL D10 meets STOCK) … +592.0 mm (SPINDLE MOTOR meets ENCLOSURE)"."""
        if self.free:
            return "nothing in the way, all the way round" if self.kind == FW.TURN else "nothing in the way"
        if self.held:
            s = min((self.minus, self.plus), key=lambda s: s.way)
            return f"cannot move: {s.words()} where they stand"
        return f"{self._one(self.minus, -1, gap, at)} … {self._one(self.plus, 1, gap, at)}"

    def _one(self, s: Side, way: int, gap: float, at: float) -> str:
        if s.open:
            return f"{'−' if way < 0 else '+'} nothing in the way"
        v = at + way * s.left(self.kind, gap)
        return f"{amount(v, self.kind, way)} ({s.words()})"


def amount(v: float, kind: str, way: int) -> str:
    """"+592.0 mm" / "−21.3°", the end of the way in this direction (rounded back: never farther than it goes)."""
    n = (math.degrees(v) if kind == FW.TURN else v * 1000.0) * 10 * way
    n = way * math.floor(n + 0.01)
    sign = "" if n == 0 else "+" if n > 0 else "−"
    return f"{sign}{abs(n) / 10:.1f}{'°' if kind == FW.TURN else ' mm'}"


def side(end, moving_names, still_names) -> Side:
    """A ``free_way.End`` with the names of its parts."""
    if end.open:
        return Side()
    return Side(end.way, moving_names[end.mover], still_names[end.hit], "", end.radius)


HOLDS = {"DRUM", "SHEAVE", "PULLEY", "WHEEL", "ROLLER", "GUIDE", "BRACKET", "FLANGE", "HOUSING", "CLAMP", "VICE", "VISE", "RACK",
         "STAND", "TABLE", "FRAME", "PLATE", "MOUNT", "SUPPORT", "HOLDER", "WINCH", "ANCHOR", "SOCKET", "BLOCK", "TRAY", "BOX", "FIXTURE",
         "PALLET", "CONVEYOR", "CHUCK", "BASE", "STOP", "RAIL", "COLUMN", "CARRIER", "TROMMEL", "SCHIJF", "BEUGEL", "FLENS", "HUIS",
         "HOUDER", "KLEM", "TAFEL", "STEUN", "GELEIDING", "LIER", "REK", "SEILTROMMEL", "KABELTROMMEL", "ROLLE", "SCHEIBE", "HALTER",
         "FLANSCH", "GEHAEUSE", "GEHÄUSE", "HALTERUNG", "KLEMME", "TISCH", "FUEHRUNG", "FÜHRUNG", "WINDE", "GESTELL"}


def _holds(name: str) -> bool:
    """The name's last word is a solid thing that only holds or guides the other: "WIRE ROPE DRUM", "WORKPIECE CLAMP"."""
    words = re.findall(r"[^\W\d_]{3,}", str(name).upper())
    return bool(words) and words[-1] in HOLDS


def is_cutter(name: str) -> bool:
    from . import auto_names
    return auto_names.role(name) == "tool" and not _holds(name)


def is_workpiece(name: str) -> bool:
    return bool(WORKPIECE.search(str(name).upper().replace("_", " "))) and not _holds(name)


GIVES = re.compile(r"WAY ?COVER|BAANAFDEKKING|TELES[CK]O[A-Z]* ?(?:COVER|ABDECK|AFDEK)|BELLOWS(?! ?(?:CUP|COUPLING|SEAL))|FALTENBALG|"
                   r"VOUWBALG|HARMONICA|WIRE ROPE|HOIST ROPE|HOIST WIRE|STAALKABEL|HIJSKABEL|DRAHTSEIL|HUBSEIL")


def gives_way(name: str) -> bool:
    """A part that bends, folds or is moved by the app itself: it does not stand in a joint's way."""
    from . import part_types
    return not _holds(name) and (bool(GIVES.search(str(name).upper().replace("_", " "))) or
                                 part_types.own_type(str(name)) in ("hose", "cable", "cable_chain"))


def through(moving_names, still_names) -> set:
    """The pairs that may go through each other: a cutter and a workpiece, by their names."""
    out: set = set()
    for a, b, turn in ((moving_names, still_names, False), (still_names, moving_names, True)):
        blocks = [k for k, n in enumerate(b) if is_workpiece(n)]
        if blocks:
            cutters = [k for k, n in enumerate(a) if is_cutter(n)]
            out |= {(k, c) if turn else (c, k) for c in cutters for k in blocks}
    return out


# ------------------------------------------------------------------------------------------------ the end of a guide

def guide_ends(spans, pairs) -> tuple:
    """How far a slide goes until it leaves what it slides on. ``spans(part)`` = (from, to) of a part along the slide (m);
    ``pairs``: (moving part, still part) that guide each other. -> ((way, guide), (way, guide)) for minus and plus; inf
    when nothing guides it. The shorter of a pair slides along the longer one (``GUIDE`` times as long, else neither is a
    guide: a drawer in its box) and stays on it whole."""
    best = [(math.inf, -1), (math.inf, -1)]
    for a, b in pairs:
        (a0, a1), (b0, b1) = spans(a), spans(b)
        if max(a1 - a0, b1 - b0) < GUIDE * min(a1 - a0, b1 - b0):
            continue
        if b1 - b0 >= a1 - a0:
            minus, plus, guide = a0 - b0, b1 - a1, b
        else:
            minus, plus, guide = a1 - b1, b0 - a0, a
        if minus < -1e-4 or plus < -1e-4:
            continue                                             # (it does not lie on it whole: no guide to go by)
        for k, v in enumerate((minus, plus)):
            if v < best[k][0]:
                best[k] = (max(0.0, v), guide)
    return tuple(best)


def guiding(contacts, direction, moving: set, against: set) -> list:
    """The (moving, still) part pairs that guide a slide: those that by themselves leave nothing but that slide (a block on its
    rail, a rod in its bore); when there are none, those that lie against each other along it (a trolley on a beam)."""
    d = np.asarray(direction, np.float64)
    by: dict = {}
    for c in contacts:
        a, b = (c.a, c.b) if c.a in moving else (c.b, c.a)
        if a in moving and b in against:
            by.setdefault((a, b), []).append(c)
    held, lies = [], []
    for k, cs in by.items():
        m = AJ.motion(cs)
        if m.cls in ("slide", "cyl") and abs(float(np.asarray(m.d) @ d)) > 0.999:
            held.append(k)
        elif all(abs(float(np.asarray(c.direction) @ d)) < 0.02 if c.kind == "flat" else
                 abs(float(np.asarray(c.direction) @ d)) > 0.999 for c in cs):
            lies.append(k)
    return held or lies


# ------------------------------------------------------------------------------------------------ the finder's proposals

def of_finding(f, skip=(), stop=None, tell=None) -> dict:
    """{proposal id: ``Ways``} of the slides and turns that are made as joints (not those of ``skip``, nor a cylinder's or
    a mechanism's own). The parts of a cylinder or a mechanism found beside it are left out: they give way, the app moves
    them. ``stop()`` may raise ``Enough``: what is worked out by then is given back. ``tell(done, of)``."""
    todo = [p for p in f.proposals if p.kind in (AJ.SLIDE, AJ.TURN) and not p.part_of and p.id not in skip]
    out: dict = {}
    if not todo:
        return out
    from .clash_pairs import MeshStore
    store = MeshStore()
    placed = [None] * len(f.parts)
    give = set()
    for p in f.proposals:
        if p.cylinder is not None:
            give |= {*p.cylinder.barrel, *p.cylinder.rod, *(i for st in p.cylinder.stages for i in st)}
        elif p.mechanism is not None:
            give |= {i for ln in p.mechanism.links for i in ln}
    names = [q.name for q in f.parts]
    bends = {n: gives_way(n) for n in set(names)}
    give |= {i for i, n in enumerate(names) if bends[n]}
    for i, q in enumerate(f.parts):
        if i not in give and q.shape is not None and len(q.shape.points) and len(q.shape.tris):
            placed[i] = FW.add(store, f"s{id(q.shape)}", q.shape.points, q.shape.tris, q.matrix)
    every = [i for i, x in enumerate(placed) if x is not None]
    try:
        for k, p in enumerate(todo):
            if tell is not None:
                tell(k, len(todo))
            mine = set(p.moving)
            a, b = [i for i in every if i in mine], [i for i in every if i not in mine]
            if not a:
                continue
            na, nb = [names[i] for i in a], [names[i] for i in b]
            w = FW.free_way(FW.SLIDE if p.kind == AJ.SLIDE else FW.TURN, p.origin, p.direction, [placed[i] for i in a],
                            [placed[i] for i in b], store, stop, skip=through(na, nb))
            out[p.id] = with_guides(Ways(w.kind, side(w.minus, na, nb), side(w.plus, na, nb)), f.parts, p.direction,
                                    guiding(f.contacts, p.direction, mine, set(p.against)),
                                    p.moving if p.source == "guess" else ())
    except Enough:
        pass
    return out


class Enough(Exception):
    """Raised by ``stop`` to keep what is worked out so far."""


def with_guides(w: Ways, parts, direction, pairs, own=()) -> Ways:
    """A slide also ends where its guide ends, when that comes first. ``parts``: ``auto_contacts.Part``s, ``pairs``: from
    ``guiding``; ``own``: the parts of a guessed door – where nothing stops it, it goes its own width."""
    if w.kind != FW.SLIDE:
        return w
    d = np.asarray(direction, np.float64)
    memo: dict = {}

    def span(i):
        if i not in memo:
            M = np.asarray(parts[i].matrix, np.float64)
            x = np.asarray(parts[i].shape.points, np.float64) @ (M[:3, :3].T @ d) + float(M[:3, 3] @ d)
            memo[i] = (float(x.min()), float(x.max()))
        return memo[i]
    if own:
        wide = max(span(i)[1] for i in own) - min(span(i)[0] for i in own)
        ends = [Side(wide, why="width"), Side(wide, why="width")]
        return replace(w, minus=ends[0] if w.minus.open else w.minus, plus=ends[1] if w.plus.open else w.plus)
    ends = [Side(v, hit=parts[k].name, why="guide") if k >= 0 else Side() for v, k in guide_ends(span, pairs)]
    return replace(w, minus=min(w.minus, ends[0], key=lambda s: s.way), plus=min(w.plus, ends[1], key=lambda s: s.way))
