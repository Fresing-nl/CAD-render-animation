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

Parts that touch nothing go with the part nearest to them (``core/loose_parts``) and are listed (``Finding.loose``); two of
them that look like a pair of sliding doors are proposed as a **guess** (``source`` "guess").

It only proposes (``Proposal``: kind, axis, the parts that move, what they move against, why in plain words and what
speaks against it). Nothing is made: the button and the list are task 0754, names and bought parts task 0753. The
interface: ``tasks/0751/AUTO-JOINTS-API.md``.
"""

from __future__ import annotations

import heapq
import re
from dataclasses import dataclass, field, replace

import numpy as np

from . import auto_contacts as AC
from . import loose_parts as LP
from .auto_contacts import Contact, Part  # noqa: F401  (part of this module's interface)

SLIDE, TURN, CYLINDER, MECHANISM = "slide", "turn", "cylinder", "mechanism"
KINDS = (SLIDE, TURN, CYLINDER, MECHANISM)
# the mechanism kinds of blender/linkages.KINDS
SCISSOR, FOURBAR, SLIDER, OTHER = "SCISSOR", "FOURBAR", "SLIDER", "OTHER"


@dataclass
class Body:
    """Parts that move as one (indices into the part list). ``volume``: m³; ``base``: the body everything else is
    measured from (a named base, otherwise the biggest of its group)."""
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
    "shape" (this task), "name" (task 0753) or "guess" (task 0852j: nothing but how they stand says it). ``part_of``: the cylinder / mechanism that makes this joint itself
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
    loose: list = field(default_factory=list)       # core/loose_parts.Loose: parts that touch nothing, and what they went with

    def joints(self) -> list:
        """The slide and turn proposals (members of cylinders and mechanisms included)."""
        return [p for p in self.proposals if p.kind in (SLIDE, TURN)]

    def get(self, pid: str):
        return next((p for p in self.proposals if p.id == pid), None)


# ------------------------------------------------------------------------------------------------ what a pair lets move

MM = 0.001
AXIS_TOL = 2 * AC.AXIS_OFF * MM     # two round contacts on one line (m)
PIN_TOL = 0.015                     # a cylinder's pin passes this close to its slide's line (m)


@dataclass
class Motion:
    """What a set of contacts lets move: fixed | plane (rests on) | slide | turn | cyl (slide and turn on one axis) |
    roll (a roller on a flat: a slide across the roller) | free. ``d``: the direction (a plane's normal);
    ``o``: a point on the axis (turn, cyl)."""
    cls: str
    d: np.ndarray | None = None
    o: np.ndarray | None = None
    area: float = 0.0


def _roller_axis(lc) -> np.ndarray:
    """A point on a line contact's roller axis (its point lies on the flat, the axis one radius out)."""
    return lc.point + lc.normal * (lc.radius + 0.5 * lc.gap)


def _on_line(d1, o1, d2, o2, tol=AXIS_TOL) -> bool:
    if abs(float(d1 @ d2)) < AC.PAR:
        return False
    w = o2 - o1
    return float(np.linalg.norm(w - (w @ d1) * d1)) <= tol


def motion(cs: list) -> Motion:
    """What the contacts ``cs`` between two parts (or bodies) still let move."""
    if not cs:
        return Motion("free")
    flats = [c for c in cs if c.kind == "flat"]
    rounds = [c for c in cs if c.kind == "round"]
    lines = [c for c in cs if c.kind == "line"]
    area = float(sum(c.area for c in cs))
    N = np.array([c.direction for c in flats] + [c.normal for c in lines], np.float64).reshape(-1, 3)
    if rounds:
        d0, o0 = rounds[0].direction, rounds[0].point
        if not all(_on_line(d0, o0, c.direction, c.point) for c in rounds):
            if all(abs(float(c.direction @ d0)) > AC.PAR for c in rounds) and \
                    (not len(N) or np.all(np.abs(N @ d0) < AC.PERP)):
                return Motion("slide", d0, None, area)          # two parallel shafts: only along them
            return Motion("fixed", area=area)
        slide = not len(N) or bool(np.all(np.abs(N @ d0) < AC.PERP))
        turn = not len(N) or bool(np.all(np.abs(N @ d0) > 1 - AC.PERP))
        if lines:
            turn = False
        if slide and turn:
            return Motion("cyl", d0, o0, area)
        if slide:
            return Motion("slide", d0, None, area)
        if turn:
            return Motion("turn", d0, o0, area)
        return Motion("fixed", area=area)
    if lines:
        d0 = lines[0].direction
        if all(abs(float(c.direction @ d0)) > AC.PAR for c in lines):
            roll = np.cross(lines[0].normal, d0)
            roll /= max(float(np.linalg.norm(roll)), 1e-12)
            if np.all(np.abs(N @ roll) < AC.PERP):
                return Motion("roll", roll, None, area)
        return Motion("fixed", area=area)
    s = np.linalg.svd(N, compute_uv=False)
    rank = int(np.sum(s > 0.05 * max(1.0, s[0])))
    if rank == 1:
        return Motion("plane", N[0], None, area)
    if rank == 2:
        _, _, vt = np.linalg.svd(N)
        # a guide holds the part from both sides across the slide (two faces facing each other) with a clearance;
        # a part pressed into an inside corner, or clamped round a beam with no clearance, is fixed
        facing = bool(np.any(N @ N.T < -AC.PAR))
        clear = any(not c.touching for c in flats)
        if facing and clear:
            d = vt[-1] / np.linalg.norm(vt[-1])
            return Motion("slide", d, None, area)
    return Motion("fixed", area=area)


KIN = ("slide", "turn", "cyl")


# ------------------------------------------------------------------------------------------------ bodies

class _Bodies:
    """Union of parts into rigid bodies, with pairs that must never be joined (a slide or a turn between them)."""

    def __init__(self, vol):
        self.p = list(range(len(vol)))
        self.vol = {i: float(v) for i, v in enumerate(vol)}
        self.cannot: dict = {}

    def find(self, a):
        p = self.p
        while p[a] != a:
            p[a] = p[p[a]]
            a = p[a]
        return a

    def forbid(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return
        self.cannot.setdefault(a, set()).add(b)
        self.cannot.setdefault(b, set()).add(a)

    def join(self, a, b, force=False) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return True
        ca, cb = self.cannot.get(ra, set()), self.cannot.get(rb, set())
        if not force and rb in ca:
            return False
        if (self.vol[ra], -ra) < (self.vol[rb], -rb):        # the bigger one stays the root (ties: the lower index)
            ra, rb, ca, cb = rb, ra, cb, ca
        self.p[rb] = ra
        self.vol[ra] += self.vol.pop(rb)
        for x in cb:                                         # rb's partners now name ra
            s_ = self.cannot[x]
            s_.discard(rb)
            if x != ra:
                s_.add(ra)
        if cb:
            ca = self.cannot.setdefault(ra, ca)
            ca |= {x for x in cb if x != ra}
            ca.discard(rb)
            ca.discard(ra)
        self.cannot.pop(rb, None)
        return True


def _rest(U: _Bodies, rel: dict, bmotion, clear_too: bool) -> None:
    """Join bodies that rest on or are fixed to each other, biggest contact first. ``rel``: body pairs (roots, a < b)
    -> their contacts. Pairs that slide or turn are forbidden from joining as they are judged."""
    nb: dict = {}
    for (x, y), cs in rel.items():
        nb.setdefault(x, {})[y] = cs
        nb.setdefault(y, {})[x] = cs
    heap: list = []

    def judge(x, y):
        k = (x, y) if x < y else (y, x)
        cs = nb[x][y]
        m = bmotion(k, cs)
        if m.cls in KIN or m.cls == "roll":
            U.forbid(*k)
            return
        if m.cls not in ("fixed", "plane"):
            return
        if not clear_too and not any(c.touching for c in cs):
            return
        heapq.heappush(heap, (-round(m.area * 1e8), k, len(cs)))

    for k in sorted(rel):
        judge(*k)
    while heap:
        _a, (x, y), ln = heapq.heappop(heap)
        if U.find(x) != x or U.find(y) != y or len(nb[x].get(y, ())) != ln:
            continue                                     # one of them has joined since: judged again under its root
        if not U.join(x, y):
            continue
        r = U.find(x)
        o = y if r == x else x
        mine = nb.setdefault(r, {})
        mine.pop(o, None)
        grew = []
        for z, cs in nb.pop(o, {}).items():
            if z == r:
                continue
            del nb[z][o]
            both = mine.get(z, []) + cs
            mine[z] = both
            nb[z][r] = both
            grew.append(z)
        for z in sorted(grew):                           # the other pairs of r keep their contacts and their verdict
            judge(r, z)


def _mm(x) -> str:
    v = float(x) * 1000.0
    return f"{v:.0f}" if abs(v) >= 100 else f"{v:.1f}".rstrip("0").rstrip(".") if abs(v - round(v)) < 1e-6 \
        else f"{v:.1f}"


def _why(kind, m: Motion, cs: list, how: str) -> tuple[str, str]:
    """(why, doubts) in plain words."""
    rounds = [c for c in cs if c.kind == "round"]
    lines = [c for c in cs if c.kind == "line"]
    flats = [c for c in cs if c.kind == "flat"]
    doubts = []
    if how == "roll":
        c = max(lines, key=lambda c: c.length)
        why = f"a roller Ø{_mm(2 * c.radius)} turning on its pin rolls on a flat face, {_mm(c.length)} mm long"
        if not any(c.touching for c in lines):
            doubts.append(f"the roller stands {_mm(min(c.gap for c in lines))} mm off the flat")
        return why, "; ".join(doubts)
    if rounds:
        c = max(rounds, key=lambda c: c.length)
        if how == "stage":
            why = (f"a stage Ø{_mm(2 * c.radius)} in the next one's bore, on the line of a piston's slide: a telescopic "
                   "cylinder")
            doubts.append("nothing but the line it is on says it slides")
            return why, "; ".join(doubts)
        if how == "pinned":
            why = (f"a rod Ø{_mm(2 * c.radius)} in a bore Ø{_mm(2 * c.hole_radius)} whose end sits on a pin across it: "
                   "the pin stops the turn, it slides")
            doubts.append("it could also turn about its own axis if the pin allows it")
            return why, "; ".join(doubts)
        if how == "piston":
            rs = sorted({round(x.radius, 5) for x in rounds})
            why = (f"a rod and a piston on one axis (Ø{_mm(2 * rs[0])} and Ø{_mm(2 * rs[-1])}) in a bore: "
                   "it slides like a cylinder")
        else:
            why = (f"a shaft Ø{_mm(2 * c.radius)} in a bore Ø{_mm(2 * c.hole_radius)}, {_mm(sum(x.length for x in rounds))}"
                   " mm long")
            if kind == TURN and flats:
                why += ", held along its axis by flat faces"
        if kind == TURN and how == "cyl":
            doubts.append("nothing stops it sliding along its axis either: it may be a slide")
        if all(x.touching for x in rounds) and all(x.gap <= 0 for x in rounds) and kind == TURN:
            doubts.append("the shaft fills its bore exactly: it may be pressed in")
        return why, "; ".join(doubts)
    if flats:
        clear = [c.gap for c in flats if not c.touching]
        why = "held by flat faces on both sides across it, free along it"
        if clear:
            why += f" ({_mm(min(clear))} mm clearance)"
        return why, ""
    return "", ""


def find(parts: list, chosen=None) -> Finding:
    """Propose the joints of ``parts``. ``chosen``: indices of the parts to look at (the selection) – then only those
    and the parts they touch are read; None = all."""
    import time
    from . import fasteners

    t0 = time.perf_counter()
    times: dict = {}
    notes: list = []
    n_all = len(parts)
    # the same answer whatever the order of the list: work in the order of the keys
    order = sorted(range(n_all), key=lambda i: (str(parts[i].key), i))
    keep = []
    for i in order:
        F = AC.faces_of(parts[i].shape)
        if len(F.tri):
            keep.append(i)
    work = [parts[i] for i in keep]                 # internal index -> part
    back = keep                                     # internal index -> index in ``parts``
    n = len(work)
    if n == 0:
        return Finding(parts, tuple(), [], [], [], {"total": time.perf_counter() - t0}, notes)
    lo, hi = AC.boxes(work)
    W = AC.World(work)
    chosen_int = None
    if chosen is not None:
        pos_of = {orig: k for k, orig in enumerate(back)}
        chosen_int = sorted({pos_of[i] for i in chosen if i in pos_of})
        first = AC.near_pairs(lo, hi, AC.NEAR, chosen_int)
        touch = set(chosen_int)
        for a, b in first:
            if AC.pair_contacts(a, b, W.get(a), W.get(b)):
                touch.update((a, b))
        sub = sorted(touch)
        if len(sub) < n:                            # look only at the chosen parts and what touches them
            inner = find([work[k] for k in sub], [sub.index(k) for k in chosen_int])
            return _renumber(inner, parts, [back[k] for k in sub], chosen=tuple(sorted(back[k] for k in chosen_int)),
                             t0=t0)
    pairs = AC.near_pairs(lo, hi, AC.NEAR)
    times["pairs"] = time.perf_counter() - t0
    t1 = time.perf_counter()
    C: dict = {}
    for a, b in pairs:
        cs = AC.pair_contacts(a, b, W.get(a), W.get(b))
        if cs:
            C[(a, b)] = cs
    W.cache.clear()
    times["contacts"] = time.perf_counter() - t1
    t2 = time.perf_counter()

    fast = [fasteners.parse(p.name) is not None for p in work]
    vol = np.array([AC.faces_of(p.shape).volume * AC.scale_of(p.matrix) ** 3 for p in work])
    U = _Bodies(vol)

    # 1. fasteners glue what they touch; a bolt, its washer and its nut are one thing. A part whose name says it is a
    #    bought part drawn as one solid (a hinge, a slewing bearing …, ``core/auto_names``) is bolted to both of its
    #    sides: its fasteners glue only the side they hold (step 2c splits it)
    from . import auto_names
    rl = [None if fast[i] else auto_names.role(p.name) for i, p in enumerate(work)]
    held = [r_ in auto_names.BOUGHT for r_ in rl]
    for k, cs in C.items():
        if (fast[k[0]] or fast[k[1]]) and not (held[k[0]] or held[k[1]]) and any(c.touching for c in cs):
            U.join(*k, force=True)
    # a roller: a line contact on a flat, and a bore (or shaft) on the same axis round something else; other line
    # contacts (a bolt beside a face, a bar lying on a plate) are no roller and are left out
    rollers: dict = {}
    for k, cs in C.items():
        for c in cs:
            if c.kind == "line" and not (fast[k[0]] or fast[k[1]]):
                r, flat = (k[0], k[1]) if c.shaft == k[0] else (k[1], k[0])
                rollers.setdefault(r, []).append((flat, c))
    roller_ok: set = set()
    for r, ls in rollers.items():
        for k, cs in C.items():
            if r not in k:
                continue
            other = k[1] if k[0] == r else k[0]
            if fast[other]:
                continue
            for c in cs:
                if c.kind == "round" and any(other != f and _on_line(c.direction, c.point, lc.direction, _roller_axis(lc),
                                                                    0.25 * lc.radius) for f, lc in ls):
                    roller_ok.add(r)
    for k in list(C):
        cs = [c for c in C[k] if c.kind != "line" or c.shaft in roller_ok]
        if cs:
            C[k] = cs
        else:
            del C[k]
    M_ = {k: motion(cs) for k, cs in C.items()}
    for k, m in M_.items():
        if not (fast[k[0]] or fast[k[1]]) and m.cls in KIN:
            U.forbid(*k)
    for r in sorted(roller_ok):
        for f, _lc in rollers[r]:
            U.forbid(r, f)
    for k, cs in C.items():
        if fast[k[0]] or fast[k[1]]:
            continue
        if motion([c for c in cs if c.touching]).cls == "fixed" and not auto_names.pair_rule(rl[k[0]], rl[k[1]]):
            U.join(*k)                                          # (a carriage fitted on its rail with no play moves)
    for k in C:
        if fast[k[0]] and fast[k[1]]:
            U.join(*k, force=True)
    # a body of fasteners only (a bolt with its nut in clearance holes) holds what it passes through
    by_part: dict = {}
    for k, cs in C.items():
        a_ = sum(c.area for c in cs)
        by_part.setdefault(k[0], []).append((k[1], a_))
        by_part.setdefault(k[1], []).append((k[0], a_))
    groups: dict = {}
    for i in range(n):
        groups.setdefault(U.find(i), []).append(i)
    for r, mem in sorted(groups.items()):
        if not all(fast[i] for i in mem):
            continue
        best, ba = None, 0.0
        for i in mem:
            for o, a_ in sorted(by_part.get(i, ())):
                if not fast[o] and a_ > ba:
                    best, ba = o, a_
        if best is not None:
            U.join(r, best, force=True)

    keys = sorted(C)
    ka = np.array([k[0] for k in keys], np.int64)
    kb = np.array([k[1] for k in keys], np.int64)
    mcache: dict = {}

    def relations():
        """Body pairs -> their contacts (body roots, a < b)."""
        roots = np.array([U.find(i) for i in range(n)], np.int64)
        ra, rb = roots[ka], roots[kb]
        rel: dict = {}
        for j in np.nonzero(ra != rb)[0]:
            x, y = int(ra[j]), int(rb[j])
            key = (x, y) if x < y else (y, x)
            rel.setdefault(key, []).extend(C[keys[j]])
        return rel

    def bmotion(k, cs):
        """motion() of a body pair, kept while its contacts stay the same (contacts only grow when bodies join)."""
        key = (k, len(cs))
        hit = mcache.get(key)
        if hit is None:
            hit = mcache[key] = motion(cs)
        return hit

    # 2. pins: a body whose contacts are all round, on one line, with two or more bodies -> the one it overlaps most
    #    (not a shaft or a rod whose name pairs it with what it sits in: step 2c reads those)
    paired = sorted({i for k in C if auto_names.pair_rule(rl[k[0]], rl[k[1]]) for i in k})
    for _ in range(2):
        proots = {U.find(i) for i in paired}
        rel = relations()
        by: dict = {}
        for k, cs in rel.items():
            by.setdefault(k[0], []).append((k[1], cs))
            by.setdefault(k[1], []).append((k[0], cs))
        for r in sorted(by):
            nb = by[r]
            if U.find(r) != r or len(nb) < 2 or r in proots:
                continue
            allc = [c for _, cs in nb for c in cs]
            if any(c.kind != "round" for c in allc):
                continue
            d0, o0 = allc[0].direction, allc[0].point
            if not all(_on_line(d0, o0, c.direction, c.point) for c in allc):
                continue
            # a pin is the shaft in every one of its contacts (a telescopic stage is a shaft in one, a bore in the next)
            if any(U.find(c.shaft) != r for c in allc):
                continue
            best = max(nb, key=lambda x: (round(sum(c.length for c in x[1]) * 1e4), U.vol[U.find(x[0])], -x[0]))[0]
            U.join(r, best, force=True)
    # 2b. a roller joins the part it turns in (its own spin is no joint to make)
    for r in sorted(roller_ok):
        rr = U.find(r)
        lines = [lc for _f, lc in rollers[r]]
        flats = {U.find(f) for f, _ in rollers[r]}
        axles = set()
        for k, cs in relations().items():
            if rr not in k:
                continue
            other = k[1] if k[0] == rr else k[0]
            if other in flats:
                continue
            if any(c.kind == "round" and any(_on_line(c.direction, c.point, lc.direction, _roller_axis(lc), 0.25 * lc.radius)
                                             for lc in lines) for c in cs):
                axles.add(other)
        if axles:
            U.join(rr, max(axles, key=lambda a: (U.vol[a], -a)), force=True)
    # 2c. names (task 0753, ``core/auto_names``): a carriage on its rail, a rod in its barrel, a hinge or a slewing
    #     bearing drawn as one solid … – nothing is joined across what the names say moves; tools are clamped
    NP = auto_names.plan(work, C, fast, U.find, vol, motion, KIN)
    for t_, h_ in NP.clamp:
        U.join(t_, h_, force=True)
    for ln in NP.links:
        if ln.bought < 0:
            U.forbid(ln.fixed, ln.moving)
            continue
        for x in ln.sides[0] + ln.sides[1]:
            U.forbid(ln.bought, x)
        for x in ln.sides[0]:
            for y in ln.sides[1]:
                U.forbid(x, y)
    notes.extend(NP.notes)
    # 2d. two parts that touch only each other, like a pair of sliding doors: a guess (task 0852j)
    near = LP.Near(work, lo * MM, hi * MM)             # (AC works in mm)
    doors = LP.door_pairs(near, C, vol, lambda i: fast[i] or held[i])
    for pr in doors:
        for x in pr.halves[0]:
            for y in pr.halves[1]:
                U.forbid(x, y)
    in_doors = {i for pr in doors for half in pr.halves for i in half}
    # 3. bodies resting on each other (one flat contact) or fixed by close fits: biggest contact first (a pair held
    #    only by clearances is judged last: once the touching parts are together, the two rails of a slide hold it
    #    from both sides, while one rail alone would look like a corner)
    #    A body that joined is judged again at once with its new contacts, before anything smaller (a carriage between
    #    two rails was merged with the bed when it was judged before the second rail had joined the bed). A queue
    #    keeps the biggest contact first; only the pairs of a body that grew are judged again.
    for clear_too in (False, True, False):
        _rest(U, relations(), bmotion, clear_too)

    links = auto_names.settle(NP, work, U, lambda r_: U.vol[U.find(r_)])

    def edges_now():
        roots = sorted({U.find(i) for i in range(n)})
        idx = {r: k for k, r in enumerate(roots)}
        bodies = [[] for _ in roots]
        for i in range(n):
            bodies[idx[U.find(i)]].append(i)
        E = []
        for k, cs in sorted(relations().items()):
            a, b = idx[k[0]], idx[k[1]]
            m = bmotion(k, cs)
            rounds = [c for c in cs if c.kind == "round"]
            sh = idx.get(U.find(rounds[0].shaft)) if rounds else None
            pt = _middle(cs)
            if m.cls == "cyl":
                rs = sorted(c.radius for c in rounds)
                radii = [r_ for i_, r_ in enumerate(rs) if i_ == 0 or r_ - rs[i_ - 1] > 1.0 * MM]
                if len(radii) >= 2:
                    E.append(_Edge(a, b, SLIDE, m.d, pt, cs, "piston", sh, 2))
                else:
                    E.append(_Edge(a, b, TURN, m.d, m.o, cs, "cyl", sh, 1))
            elif m.cls == "slide":
                E.append(_Edge(a, b, SLIDE, m.d, pt, cs, "guide" if not rounds else "rods", sh, 0))
            elif m.cls == "turn":
                E.append(_Edge(a, b, TURN, m.d, m.o, cs, "turn", sh, 1))
            elif m.cls == "roll":
                E.append(_Edge(a, b, SLIDE, m.d, pt, cs, "roll", None, 0))
        E = _pinned_slides(E)
        for ln in links:                                 # what the names see (task 0753)
            a, b = idx[U.find(ln.fixed)], idx[U.find(ln.moving)]
            if a == b:
                continue
            e = _Edge(a, b, ln.kind, ln.direction, ln.origin, [], "name", None, 1, ln.why, ln.doubts)
            if any(s_.how == "name" and {s_.a, s_.b} == {a, b} for s_ in E):
                continue                                 # a second hinge on the same door
            same = [k_ for k_, s_ in enumerate(E) if s_.how != "name" and {s_.a, s_.b} == {a, b}]
            if same:
                s_ = E[same[0]]
                if s_.kind == e.kind and abs(float(_unit(s_.d) @ _unit(e.d))) > AC.PAR and \
                        (e.kind == SLIDE or _on_line(_unit(s_.d), np.asarray(s_.o, float), _unit(e.d), e.o, 5 * MM)):
                    s_.named = (ln.why, ln.doubts)       # the shapes see it too: the name decides what they left open
                    continue
                e.alt = same[0]                          # two candidates for one place
            E.append(e)
        for pr in doors:
            on = idx[U.find(pr.beside)]
            for half, sign in zip(pr.halves, (-1.0, 1.0)):
                b = idx[U.find(half[0])]
                if b == on or any({s_.a, s_.b} == {on, b} for s_ in E):
                    continue
                mid = 0.5 * (near.lo[list(half)].min(0) + near.hi[list(half)].max(0))
                what = f"in front of an opening in '{work[pr.beside].name}'" if pr.opening else \
                    f"beside '{work[pr.beside].name}'"
                E.append(_Edge(on, b, SLIDE, pr.direction * sign, mid, [], "guess", None, 1,
                               f"a guess: two parts that touch only each other, one the mirror of the other, {what} – like "
                               "a pair of sliding doors", "nothing holds them in the model: they could also turn on hinges, "
                                                          "or stand still"))
        return roots, bodies, E

    # 4. a turn about the axis of a cylinder's slide is its thread (a rod eye on its rod): one body
    for _ in range(3):
        roots, bodies, E = edges_now()
        slides = [e for e in E if e.rank == 2 and e.shaft is not None]
        done = False
        for e in E:
            if e.rank != 1 or e.how != "cyl" or e.shaft is None:
                continue
            for s_ in slides:
                shared = {s_.a, s_.b} & {e.a, e.b}
                if shared and s_.shaft in shared and e.shaft == s_.shaft and _on_line(e.d, e.o, s_.d, s_.o, 2 * MM):
                    U.join(roots[e.a], roots[e.b], force=True)
                    done = True
                    break
            if done:
                break
        if not done:
            break
    # 5. bodies that touch nothing: the nearest body
    roots, bodies, E = edges_now()
    touched = set()
    for k in relations():
        touched.update(k)
    for ln in links:
        if U.find(ln.fixed) != U.find(ln.moving):
            touched.update((U.find(ln.fixed), U.find(ln.moving)))
    for i in in_doors:
        touched.add(U.find(i))
    left = [r for r in roots if r not in touched]
    if left and in_doors and len(left) == len(roots) - len({U.find(i) for i in in_doors}):
        left.remove(max(left, key=lambda r: U.vol[U.find(r)]))              # only the doors move: this is what stands
    loose = LP.put(near, U, left, _movers(roots, edges_now()[2], U), in_doors) if left and len(roots) > 1 else []
    if loose:
        k = sum(len(x.parts) for x in loose)
        notes.append(f"{k} part{'s' if k != 1 else ''} touch{'' if k != 1 else 'es'} nothing: put with the nearest part")
    roots, bodies, edges = edges_now()
    times["bodies"] = time.perf_counter() - t2
    t3 = time.perf_counter()
    out = _proposals(work, bodies, edges, vol)
    times["joints"] = time.perf_counter() - t3
    contacts = [c for k in sorted(C) for c in C[k]]
    res = Finding(work, tuple(range(n)), contacts, out[0], out[1], times, notes, loose)
    res = _renumber(res, parts, back, chosen=tuple(range(n_all)) if chosen is None else None, t0=t0)
    return res


def _movers(roots, edges, U) -> set:
    """The bodies (roots) that move against another one: of every group of bodies held together by joints all but the
    biggest."""
    part = list(range(len(roots)))

    def top(k):
        while part[k] != k:
            k = part[k]
        return k
    for e in edges:
        part[top(e.a)] = top(e.b)
    groups: dict = {}
    for e in edges:
        for k in (e.a, e.b):
            groups.setdefault(top(k), set()).add(k)
    return {roots[k] for g in groups.values() for k in g - {max(g, key=lambda k: (U.vol[roots[k]], -k))}}


def _pinned_slides(E: list) -> list:
    """A shaft in a bore that could both slide and turn ("cyl") is a slide when (a) it continues a piston's slide on
    the same line (a telescopic stage: the shared body holds this one's bore and is the shaft of the other), or (b) one
    of its two bodies sits on a pin across its axis (a cylinder's rod, a slider-crank's piston: the pin stops the turn)."""
    out = list(E)
    for k, e in enumerate(E):
        if e.how != "cyl":
            continue
        d = _unit(e.d)
        o = np.asarray(e.o, np.float64)
        why = ""
        for s_ in E:
            if s_ is e or s_.how != "piston" or s_.shaft is None or not _on_line(d, o, s_.d, s_.o, 5 * MM):
                continue
            shared = {s_.a, s_.b} & {e.a, e.b}
            if shared and s_.shaft in shared and e.shaft is not None and e.shaft not in shared:
                why = "stage"
                break
        if not why:
            for p in E:
                if p is e or p.kind != TURN or p.how == "cyl" or not ({p.a, p.b} & {e.a, e.b}):
                    continue
                if abs(float(_unit(p.d) @ d)) > 0.05:
                    continue
                n_ = np.cross(_unit(p.d), d)
                if abs(float((np.asarray(p.o) - o) @ n_)) / max(float(np.linalg.norm(n_)), 1e-12) <= PIN_TOL:
                    why = "pinned"
                    break
        if why:
            out[k] = _Edge(e.a, e.b, SLIDE, e.d, e.o, e.cs, why, e.shaft, 2 if why == "stage" else 1)
    return out


@dataclass
class _Edge:
    a: int
    b: int
    kind: str
    d: np.ndarray
    o: np.ndarray
    cs: list
    how: str
    shaft: int | None
    rank: int
    why: str = ""                   # a name's edge (task 0753): its own words
    doubts: str = ""
    alt: int = -1                   # a name's edge beside a shape's edge for the same two bodies: its index
    named: tuple = ()               # a shape's edge a name says too: the name's (why, doubts)


def _middle(cs) -> np.ndarray:
    w = np.array([max(c.area, 1e-12) for c in cs])
    P = np.array([c.point for c in cs])
    return (P * w[:, None]).sum(0) / w.sum()


def _unit(d) -> np.ndarray:
    d = np.asarray(d, np.float64)
    return d / max(float(np.linalg.norm(d)), 1e-12)


def _canon(d) -> np.ndarray:
    """A direction with its sign fixed (the largest component positive): the same answer for a mirrored copy."""
    d = _unit(d)
    k = int(np.argmax(np.abs(d)))
    return -d if d[k] < 0 else d


def _proposals(work, bodies, edges, vol):
    """Bodies -> base, walk, joints, cylinders, mechanisms (internal part indices). A name's edge beside a shape's
    edge (``_Edge.alt``) is given after the joints, for the same parts, and the two name each other."""
    alts = [e for e in edges if e.alt >= 0]
    keep_i = [k for k, e in enumerate(edges) if e.alt < 0]
    new_i = {k: n_ for n_, k in enumerate(keep_i)}
    edges = [edges[k] for k in keep_i]
    B, P_ = _proposals_main(work, bodies, edges, vol)
    if not alts:
        return B, P_
    joints_ = [p for p in P_ if p.kind in (SLIDE, TURN)]
    rest = [p for p in P_ if p.kind not in (SLIDE, TURN)]
    for e in alts:
        s_ = edges[new_i[e.alt]] if e.alt in new_i else None
        mate = next((p for p in joints_ if s_ is not None and set(p.bodies) == {s_.a, s_.b}), None)
        if mate is None:
            continue
        pid = f"J{len(joints_) + 1}"
        o = np.asarray(e.o, np.float64)
        d = _canon(e.d)
        joints_.append(Proposal(pid, e.kind, o, d, mate.moving, mate.against, mate.rides_on, e.why,
                                "; ".join(t for t in (e.doubts, f"the shapes say otherwise: {mate.id}") if t),
                                source="name", alternatives=(mate.id,), bodies=mate.bodies))
        mate.alternatives = tuple(mate.alternatives) + (pid,)
    return B, joints_ + rest


def _evidence(work, e):
    """Only names at the actual contact count. A distant rail on a large frame proves nothing."""
    from . import auto_names

    names = sorted({work[i].name for c in e.cs for i in (c.a, c.b)})
    if e.how == "guide":
        for name in names:
            if auto_names.role(name) in ("rail", "carriage"):
                return f"guided by the faces at '{name}'", ""
        return "", "no guide or carriage is identified here. Check that the part can slide before ticking it"
    if e.kind == TURN and e.cs and not any(c.kind == "round" and c.gap > 0.001 * MM for c in e.cs):
        for name in names:
            if auto_names.role(name) in ("hinge", "bearing", "slew", "swivel") or re.search(
                    r"(?i)\b(pin|pivot|wheel|roller|hinge|crank)\b", name.replace("_", " ")):
                return f"the name '{name}' suggests a pivot", ""
        return "", "no clear play in the bore. Check for a tight fit before ticking it"
    return "", ""


def _proposals_main(work, bodies, edges, vol):
    bvol = np.array([vol[b].sum() for b in bodies])
    nb = len(bodies)
    adj: dict = {}
    for e_i, e in enumerate(edges):
        adj.setdefault(e.a, []).append((e.b, e_i))
        adj.setdefault(e.b, []).append((e.a, e_i))
    seen, parent, order, root_of = set(), {}, [], {}
    # A folding arm can outweigh the pedestal it turns on. Avoid treating "arm base pin" as ground.
    ground = {k for k, body in enumerate(bodies) if any(re.fullmatch(
        r"(?:fixed |ground )?(?:base|base plate|bed|pedestal|chassis|foundation|ground)(?:[ ._-]*[0-9]+)?",
        work[i].name.strip(), re.I) for i in body)}
    for start in sorted(range(nb), key=lambda k: (k not in ground, -bvol[k], k)):
        if start in seen:
            continue
        seen.add(start)
        order.append(start)
        root_of[start] = start
        queue = [start]
        while queue:
            x = queue.pop(0)
            for y, e_i in sorted(adj.get(x, []), key=lambda t_: (-bvol[t_[0]], t_[0], t_[1])):
                if y not in seen:
                    seen.add(y)
                    parent[y] = (x, e_i)
                    root_of[y] = root_of[x]
                    order.append(y)
                    queue.append(y)
    pos = {b: k for k, b in enumerate(order)}
    children: dict = {}
    for y, (x, _) in parent.items():
        children.setdefault(x, []).append(y)

    def subtree(y):
        out, st = [], [y]
        while st:
            z = st.pop()
            out.extend(bodies[z])
            st.extend(children.get(z, []))
        return sorted(out)

    B = [Body(k, tuple(bodies[k]), float(bvol[k]) * 1e-9, root_of.get(k) == k) for k in range(nb)]
    tree = {e_i: y for y, (_x, e_i) in parent.items()}
    # joints: the walk's edges in walk order, then the edges that close a loop
    props: list = []
    by_edge: dict = {}
    for y in order:
        if y not in parent:
            continue
        x, e_i = parent[y]
        by_edge[e_i] = len(props)
        props.append((e_i, x, y, False))
    for e_i, e in enumerate(edges):
        if e_i not in tree:
            a, b = (e.a, e.b) if pos[e.a] < pos[e.b] else (e.b, e.a)
            by_edge[e_i] = len(props)
            props.append((e_i, a, b, True))
    P: list = []
    for k, (e_i, x, y, loop) in enumerate(props):
        e = edges[e_i]
        why, doubts = _why(e.kind, None, e.cs, e.how) if e.how not in ("name", "guess") else (e.why, e.doubts)
        named = e.how == "name" or bool(e.named)
        support, check = ("", "") if named else _evidence(work, e)
        if support:
            why += f" ({support})"
        if check:
            doubts = "; ".join(filter(None, (doubts, check)))
        if e.named:                                     # the shapes and the name agree: the name's words first
            why = f"{e.named[0]}; the shapes say so too ({why})"
            doubts = "; ".join(t for t in (e.named[1], doubts) if t)
        d = _canon(e.d)
        o = np.asarray(e.o, np.float64)
        if e.kind == TURN and e.cs:                     # a point on the axis near the contact's middle
            mid = _middle(e.cs)
            o = o + ((mid - o) @ d) * d
        rides = ""
        if not loop and x in parent:
            rides = f"J{by_edge[parent[x][1]] + 1}"
        if loop:
            doubts = "; ".join(t for t in (doubts, "it closes a loop: the parts are moved by the others") if t)
        P.append(Proposal(f"J{k + 1}", e.kind, o, d, tuple(bodies[y] if loop else subtree(y)), tuple(bodies[x]),
                          rides, why, doubts, source="guess" if check or e.how == "guess" else "name" if named else "shape", bodies=(y, x)))
    jid = {e_i: P[by_edge[e_i]].id for e_i in by_edge}
    # cylinders: a chain of slides on one line whose two ends sit on pins across it
    cyls = _cylinders(edges, bodies, bvol, jid, P)
    in_cyl = {m for c in cyls for m in c.members}
    mechs = _mechanisms(edges, bodies, bvol, jid, P, in_cyl, order, root_of)
    for c in cyls + mechs:
        for m in c.members:
            p = next(q for q in P if q.id == m)
            if not p.part_of:
                p.part_of = c.id
    return B, P + cyls + mechs


def _cylinders(edges, bodies, bvol, jid, P) -> list:
    sl = [e_i for e_i, e in enumerate(edges) if e.kind == SLIDE and e.how in ("piston", "stage", "pinned", "rods")
          and any(c.kind == "round" for c in e.cs)]
    out = []
    used = set()
    for s0 in sl:
        if s0 in used:
            continue
        chain = {s0}
        grew = True
        while grew:
            grew = False
            for s1 in sl:
                if s1 in chain:
                    continue
                e1 = edges[s1]
                if any({e1.a, e1.b} & {edges[c].a, edges[c].b} and
                       _on_line(e1.d, e1.o, edges[c].d, edges[c].o, 5 * MM) for c in chain):
                    chain.add(s1)
                    grew = True
        bset: dict = {}
        for c in chain:
            for b in (edges[c].a, edges[c].b):
                bset[b] = bset.get(b, 0) + 1
        ends = [b for b, k in bset.items() if k == 1]
        if len(ends) != 2 or any(k > 2 for k in bset.values()):
            continue
        d = _unit(edges[s0].d)
        o = np.asarray(edges[s0].o, np.float64)

        def pin(b):
            best = None
            for e_i, e in enumerate(edges):
                if e_i in chain or e.kind != TURN or b not in (e.a, e.b):
                    continue
                other = e.b if e.a == b else e.a
                if other in bset or abs(float(_unit(e.d) @ d)) > 0.05:
                    continue
                # the pin's line passes the slide's line
                n_ = np.cross(_unit(e.d), d)
                dist = abs(float((np.asarray(e.o) - o) @ n_)) / max(float(np.linalg.norm(n_)), 1e-12)
                if dist <= PIN_TOL and (best is None or dist < best[0]):
                    best = (dist, e_i, other)
            return best

        pa, pb = pin(ends[0]), pin(ends[1])
        if pa is None or pb is None:
            continue
        # the barrel holds the bore: the rod's end is the shaft of its slide
        rod_end = None
        for c in chain:
            e = edges[c]
            if e.shaft in ends:
                rod_end = e.shaft
        if rod_end is None:
            rod_end = min(ends, key=lambda b: (bvol[b], b))
        barrel = ends[0] if rod_end == ends[1] else ends[1]
        (pin_b, pin_r) = (pa, pb) if barrel == ends[0] else (pb, pa)
        # stages: the bodies between, from the barrel
        stages, cur, prev = [], barrel, None
        while True:
            nxt = None
            for c in chain:
                e = edges[c]
                if cur in (e.a, e.b):
                    o_ = e.b if e.a == cur else e.a
                    if o_ != prev:
                        nxt = o_
            if nxt is None or nxt == rod_end:
                break
            stages.append(nxt)
            prev, cur = cur, nxt
        used |= chain
        members = tuple(sorted([jid[c] for c in chain] + [jid[pin_b[1]], jid[pin_r[1]]],
                               key=lambda s_: int(s_[1:])))
        eb, er = edges[pin_b[1]], edges[pin_r[1]]
        ob = np.asarray(eb.o, np.float64)
        orr = np.asarray(er.o, np.float64)
        cyl = Cylinder(tuple(bodies[barrel]), tuple(bodies[rod_end]), tuple(tuple(bodies[s_]) for s_ in stages),
                       (ob, _canon(eb.d)), (orr, _canon(er.d)), tuple(bodies[pin_b[2]]), tuple(bodies[pin_r[2]]))
        stroke = float(np.linalg.norm(orr - ob))
        rr = min((c.radius for e_i in chain for c in edges[e_i].cs if c.kind == "round"), default=0.0)
        why = (f"a rod Ø{_mm(2 * rr)} slides in a barrel, both ends on pins across it ({_mm(stroke)} mm apart)"
               + (f", {len(stages)} stage{'s' if len(stages) != 1 else ''} between" if stages else ""))
        out.append(Proposal(f"C{len(out) + 1}", CYLINDER, ob, _canon(edges[s0].d),
                            tuple(sorted(bodies[barrel] + bodies[rod_end] + [i for s_ in stages for i in bodies[s_]])),
                            tuple(sorted(bodies[pin_b[2]])), "", why, "", members=members,
                            bodies=(rod_end, barrel), cylinder=cyl))
    return out


def _mechanisms(edges, bodies, bvol, jid, P, in_cyl, order, root_of) -> list:
    keep = [e_i for e_i in range(len(edges)) if jid[e_i] not in in_cyl]
    # a spanning forest of the remaining joints in the walk's order; every other joint closes a loop
    pos = {b: k for k, b in enumerate(order)}
    par: dict = {}
    adj: dict = {}
    for e_i in keep:
        e = edges[e_i]
        adj.setdefault(e.a, []).append((e.b, e_i))
        adj.setdefault(e.b, []).append((e.a, e_i))
    seen = set()
    tree_e = set()
    for s0 in order:
        if s0 in seen:
            continue
        seen.add(s0)
        q = [s0]
        while q:
            x = q.pop(0)
            for y, e_i in sorted(adj.get(x, []), key=lambda t: (pos[t[0]], t[1])):
                if y not in seen:
                    seen.add(y)
                    par[y] = (x, e_i)
                    tree_e.add(e_i)
                    q.append(y)

    def up(z):
        path = [z]
        while z in par:
            z = par[z][0]
            path.append(z)
        return path

    cycles = []
    for e_i in keep:
        if e_i in tree_e:
            continue
        e = edges[e_i]
        pa, pb = up(e.a), up(e.b)
        common = next((z for z in pa if z in pb), None)
        if common is None:
            continue
        bs = pa[:pa.index(common) + 1] + pb[:pb.index(common)]
        es = {par[z][1] for z in pa[:pa.index(common)]} | {par[z][1] for z in pb[:pb.index(common)]} | {e_i}
        cycles.append((set(bs), es, common))
    # loops that share a joint or a moving body are one mechanism
    groups: list = []
    for bs, es, top in cycles:
        merged = [g for g in groups if g[1] & es or (g[0] - {g[2]}) & (bs - {top})]
        g = (set(bs), set(es), top)
        for m in merged:
            groups.remove(m)
            g[0].update(m[0])
            g[1].update(m[1])
            g = (g[0], g[1], min((g[2], m[2]), key=lambda b: pos[b]))
        groups.append(g)
    out = []
    for bs, es, top in sorted(groups, key=lambda g: min(pos[b] for b in g[0])):
        base = min(bs, key=lambda b: pos[b])
        links = sorted(bs - {base}, key=lambda b: pos[b])
        kinds = [edges[e_i].kind for e_i in es]
        if len(bs) == 4 and len(es) == 4 and kinds.count(SLIDE) == 0:
            kind = FOURBAR
        elif len(bs) == 4 and len(es) == 4 and kinds.count(SLIDE) == 1:
            kind = SLIDER
        elif len(bs) >= 6 and kinds.count(TURN) >= 4 and kinds.count(SLIDE) >= 1:
            kind = SCISSOR
        else:
            kind = OTHER
        drive = -1
        for k, b in enumerate(links):
            if any(edges[e_i].kind == TURN and {edges[e_i].a, edges[e_i].b} == {b, base} for e_i in es):
                drive = k
                break
        de = next((edges[e_i] for e_i in sorted(es) if drive >= 0 and
                   {edges[e_i].a, edges[e_i].b} == {links[drive], base}), edges[min(es)])
        mid = np.asarray(de.o, np.float64)
        members = tuple(sorted((jid[e_i] for e_i in es), key=lambda s_: int(s_[1:])))
        label = {FOURBAR: "four-bar", SLIDER: "slider-crank", SCISSOR: "scissor", OTHER: "linkage"}[kind]
        why = (f"{len(links)} parts linked in a closed loop of {len(es)} joints ({kinds.count(TURN)} turning, "
               f"{kinds.count(SLIDE)} sliding): a {label}")
        out.append(Proposal(f"M{len(out) + 1}", MECHANISM, mid, _canon(de.d),
                            tuple(sorted(i for b in links for i in bodies[b])), tuple(bodies[base]), "", why, "",
                            members=members, bodies=(links[drive] if drive >= 0 else links[0], base),
                            mechanism=Mechanism(kind, tuple(tuple(bodies[b]) for b in links), tuple(bodies[base]),
                                                drive)))
    return out


def _renumber(res: Finding, parts, back, chosen=None, t0=None) -> Finding:
    """Internal part indices -> indices into ``parts``."""
    import time

    def m(t):
        return tuple(sorted(back[i] for i in t))
    contacts = []
    for c in res.contacts:
        a, b = back[c.a], back[c.b]
        sh = back[c.shaft] if c.shaft >= 0 else -1
        if a > b:                                       # keep a < b; a flat contact's normal is a's
            a, b = b, a
            c = AC.Contact(a, b, c.kind, c.touching, -c.direction if c.kind == "flat" else c.direction, c.point,
                           c.area, c.gap, c.radius, c.hole_radius, sh, c.length, c.normal)
        else:
            c = AC.Contact(a, b, c.kind, c.touching, c.direction, c.point, c.area, c.gap, c.radius, c.hole_radius,
                           sh, c.length, c.normal)
        contacts.append(c)
    bodies = [Body(b.index, m(b.parts), b.volume, b.base) for b in res.bodies]
    props = []
    for p in res.proposals:
        cyl = p.cylinder
        if cyl is not None:
            cyl = Cylinder(m(cyl.barrel), m(cyl.rod), tuple(m(s_) for s_ in cyl.stages), cyl.barrel_pin, cyl.rod_pin,
                           m(cyl.barrel_carrier), m(cyl.rod_carrier))
        mech = p.mechanism
        if mech is not None:
            mech = Mechanism(mech.kind, tuple(m(ln) for ln in mech.links), m(mech.base), mech.drive)
        props.append(Proposal(p.id, p.kind, p.origin, p.direction, m(p.moving), m(p.against), p.rides_on, p.why,
                              p.doubts, p.source, p.part_of, p.members, p.alternatives, p.bodies, cyl, mech))
    chosen_t = chosen if chosen is not None else m(res.chosen)
    if chosen is not None and len(chosen) < len(parts):
        wanted = set(chosen)
        props = _only_chosen(props, bodies, wanted)
    times = dict(res.times)
    if t0 is not None:
        times["total"] = time.perf_counter() - t0
    loose = [LP.Loose(m(x.parts), back[x.near], x.gap, x.along) for x in res.loose]
    if chosen is not None:
        loose = [x for x in loose if set(x.parts) & set(chosen)]
    return Finding(parts, chosen_t, contacts, bodies, props, times, list(res.notes), loose)


def along(M, d) -> np.ndarray:
    """A direction carried by ``M``."""
    return _unit(np.asarray(M, np.float64)[:3, :3] @ np.asarray(d, np.float64))


def moved(p: Proposal, M) -> Proposal:
    """``p`` carried by ``M`` (4 x 4, a place and a turn): its axis, pins and all – the parts stay the same ones."""
    M = np.asarray(M, np.float64)

    def at(o):
        return M[:3, :3] @ np.asarray(o, np.float64) + M[:3, 3]
    cyl = p.cylinder
    if cyl is not None:
        cyl = replace(cyl, barrel_pin=(at(cyl.barrel_pin[0]), along(M, cyl.barrel_pin[1])),
                      rod_pin=(at(cyl.rod_pin[0]), along(M, cyl.rod_pin[1])))
    return replace(p, origin=at(p.origin), direction=along(M, p.direction), cylinder=cyl)


def placed(f: Finding, M) -> Finding:
    """An answer found in a model's own coordinates, where the model stands: everything carried by ``M``."""
    M = np.asarray(M, np.float64)
    R, T = M[:3, :3], M[:3, 3]
    cs = [replace(c, point=R @ c.point + T, direction=along(M, c.direction),
                  normal=None if c.normal is None else along(M, c.normal)) for c in f.contacts]
    parts = [Part(p.key, p.name, p.shape, M @ np.asarray(p.matrix, np.float64)) for p in f.parts]
    return replace(f, parts=parts, contacts=cs, proposals=[moved(p, M) for p in f.proposals])


def _only_chosen(props, bodies, wanted) -> list:
    """Only the proposals with a chosen part on one side (and the cylinders / mechanisms of those)."""
    keep = []
    for p in props:
        if p.kind in (SLIDE, TURN):
            mv, ot = p.bodies
            if wanted & set(bodies[mv].parts) or wanted & set(bodies[ot].parts):
                keep.append(p)
    ids = {p.id for p in keep}
    for p in props:
        if p.kind in (CYLINDER, MECHANISM) and ids & set(p.members):
            keep.append(p)
    ids = {p.id for p in keep}
    for p in keep:
        if p.rides_on and p.rides_on not in ids:
            p.doubts = "; ".join(t for t in (p.doubts, f"it rides on {p.rides_on}, outside the chosen parts") if t)
    return keep
