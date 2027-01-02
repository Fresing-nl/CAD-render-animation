"""How tightly a machine may turn while it lays cables along one line (task 0879a). No Blender; metres, radians, NumPy.

A tracked machine steers by its track speeds and can turn on the spot. Its digging tool cannot: a long blade in a narrow slot.
``smallest_turn`` = the tightest bend the tool goes round at a depth, from its shape. ``work_out(route, machine, things)`` -> ``Run``:
the driven line, the slot and the cables beside it, every place that is too tight (``findings``), the track speeds. ``mend`` rounds
what is too tight, or lets the tool come up, the machine turn on the spot and the tool go down again.
Hand-over note: ``tasks/0879/RUN-API.md``. **It looks at shapes. It is no calculation of forces, grip or strength.**

**The rule behind it.** Machine coordinates: x ahead, y left, z up, 0 = the ground under the tracks, the origin = the point the machine
turns about; that point follows the line. A cutting edge ``a`` metres behind it leaves the slot's two walls; whatever comes after it
in the same slot, up to ``b`` metres behind, swings out by (b² - a²) / 2R in a bend of radius R. It fits while that is less than the
room beside it. Sliced at several depths, because a slanted tool stands elsewhere at every depth; while the depth changes in a bend, ``a``
is read from the tool as it stood when it dug there (``to=``). ``work_out`` does not use the rule:
it drives the tool along the whole line and compares it with the walls that were cut before, so a short bend, an S and a bend at the
start come out as they are. The ground is taken as flat in this: metres of depth count from under the tracks."""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import drive as D
from . import units_text as ut
from .drive_car import Tracked, TrackedSpec
from .soil import SOILS

NOTE = "It looks at shapes. It is no calculation of forces, grip or strength."
KINDS = {"In the water": "Wet sand", "Beach": "Dry sand", "Dune gap": "Dry sand", "Inland": "Clay"}      # and the soil each starts with
TOUCH = 0.002                   # m: less than this in the wall is touching it
SLOPE = 0.10                    # the tool changes its depth by this much per metre driven
BREAKS = 0.03                   # m: … and in or out of the ground while it drives begins or ends with this much
MOST = 16000                    # places a line is worked out at (at least 5 cm, at most 25 cm apart)
UNDUG = 0.25                    # m: a part this much deeper than the slot was dug is said
OPEN_PLAY = 0.25                # m: a cable on open ground rounds a kink of its line by this much
SAME_PLACE = 2.0                # m: a place this near to one that was too tight before is the same
BESIDE = 25.0                   # m: no bend is rounded further away from the line than this
_ENDS = (0.02, 0.98)            # shares of the depth that are always looked at


class RunError(ValueError):
    """What was asked for cannot be: the text is a sentence for the user."""


def _num(v, words, lo=None, above=None) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        raise RunError(words) from None
    if not math.isfinite(f) or (lo is not None and f < lo) or (above is not None and f <= above):
        raise RunError(words)
    return f


def _pts(p, what: str, least: int) -> np.ndarray:
    try:
        q = np.asarray(p, float)
        q = q.reshape(len(q), -1)[:, :2]
    except (TypeError, ValueError, OverflowError):
        q = np.zeros((0, 2))
    if len(q) < least or q.shape[1] != 2 or not np.isfinite(q).all():
        raise RunError(f"{what} needs at least {least} points (two numbers each).")
    return q


def _place(p, words: str, sizes) -> tuple:
    try:
        q = tuple(p)
    except TypeError:
        raise RunError(words) from None
    if len(q) not in sizes:
        raise RunError(words)
    return tuple(_num(v, words) for v in q)


# ---------------------------------------------------------------------------------------------------------
# the machine
# ---------------------------------------------------------------------------------------------------------

@dataclass
class Blade:
    """One part of the tool that goes into the ground: ``outline`` (n, 2) = its side view, x and z in machine coordinates (any shape),
    ``thickness`` across. ``cuts`` = the width of the slot its edge digs (None: it digs nothing and follows in the slot);
    ``edge`` = which side digs: "front" (towards the machine's front), "back" or "both"."""
    name: str
    outline: object
    thickness: float
    y: float = 0.0
    cuts: float | None = None
    edge: str = "front"

    def __post_init__(self):
        self.outline = _pts(self.outline, f"The side view of the {self.name}", 3)
        self.thickness = _num(self.thickness, f"The {self.name} needs a thickness above 0.", above=0.0)
        self.y = _num(self.y, f"Where the {self.name} sits is not a number.")
        if self.cuts is not None:
            self.cuts = _num(self.cuts, f"The slot the {self.name} digs needs a width above 0.", above=0.0)
            if self.cuts < self.thickness - 1e-9:
                raise RunError(f"The {self.name} is {ut.mm(self.thickness)} thick and digs a slot of only {ut.mm(self.cuts)}.")
        if self.edge not in ("front", "back", "both"):
            raise RunError("A tool digs with its front edge, its back edge or both.")


def blade_from(points, name: str, **more) -> Blade:
    """A ``Blade`` from a part's own points (n, 3) in machine coordinates: its side view (the hull round it) and its thickness."""
    p = np.asarray(points, float).reshape(-1, 3)
    if len(p) < 4 or not np.isfinite(p).all():
        raise RunError(f"The {name} has no shape.")
    lo, hi = p[:, 1].min(), p[:, 1].max()
    q = np.unique(np.round(p[:, [0, 2]], 6), axis=0)
    hull = []
    for run in (q, q[::-1]):                                # Andrew's chain, below and above
        part = []
        for r in run:
            while len(part) > 1 and ((part[-1][0] - part[-2][0]) * (r[1] - part[-2][1])
                                     - (part[-1][1] - part[-2][1]) * (r[0] - part[-2][0])) <= 0:
                part.pop()
            part.append(r)
        hull += part[:-1]
    return Blade(name, hull, **{"thickness": hi - lo, "y": 0.5 * (lo + hi), **more})


@dataclass
class Tool:
    """The blades, as they are drawn, and how they go down: straight (``pin`` None) or about a pin (x, z) across the machine.
    ``mouth`` = (x, y) or (x, y, z) where the cables come out into the slot, drawn as the blades are. ``most`` = m, the deepest
    it goes. A tool whose parts move otherwise: a class of its own with ``at(depth)`` -> (blades, (x, y) of the mouth) and ``most``."""
    blades: list
    mouth: tuple | None = None
    pin: tuple | None = None
    most: float | None = None

    def __post_init__(self):
        self.blades = list(self.blades or ())
        if not self.blades:
            raise RunError("The tool has no part that goes into the ground.")
        if self.mouth is not None:
            self.mouth = _place(self.mouth, "Where the cables come out is not a place (x, y).", (2, 3))
        if self.pin is not None:
            self.pin = _place(self.pin, "The pin of the tool is not a place (x, z).", (2,))
        if self.most is not None:
            self.most = _num(self.most, "How deep the tool goes is a number above 0.", above=0.0)

    def _turned(self, q, a):
        d = np.asarray(q, float) - self.pin
        c, s = math.cos(a), math.sin(a)
        return np.stack([d[..., 0] * c - d[..., 1] * s, d[..., 0] * s + d[..., 1] * c], axis=-1) + self.pin

    def _angle(self, depth: float) -> float:
        every = np.concatenate([b.outline for b in self.blades])
        side = 1.0 if every[:, 0].mean() <= self.pin[0] else -1.0           # which way about lets it down
        a = side * np.linspace(-0.5 * math.pi, 0.5 * math.pi, 361)
        low = np.array([self._turned(every, v)[:, 1].min() for v in a])
        k = int(np.argmin(low))
        if low[k] > -depth + 1e-9:
            raise RunError(f"The tool goes {ut.m(max(-low[k], 0.0))} deep at most, not {ut.m(depth)}.")
        up = np.flatnonzero(low[:k + 1] > -depth)
        if not len(up):
            return float(a[0])
        i = int(up[-1])
        p, q = float(a[i]), float(a[min(i + 1, k)])
        for _ in range(40):
            m = 0.5 * (p + q)
            p, q = (m, q) if self._turned(every, m)[:, 1].min() > -depth else (p, m)
        return q

    def at(self, depth: float):
        """(the blades, (x, y) of the mouth or None) with the tool's deepest point ``depth`` below the ground."""
        if self.most is not None and depth > self.most + 1e-9:
            raise RunError(f"The tool goes {ut.m(self.most)} deep at most, not {ut.m(depth)}.")
        m = self.mouth
        if self.pin is None:
            down = -depth - min(float(b.outline[:, 1].min()) for b in self.blades)
            return [replace(b, outline=b.outline + (0.0, down)) for b in self.blades], None if m is None else m[:2]
        a = self._angle(depth)
        if m is not None:
            z = m[2] if len(m) == 3 else min(float(b.outline[:, 1].min()) for b in self.blades)
            m = (float(self._turned((m[0], z), a)[0]), m[1])
        return [replace(b, outline=self._turned(b.outline, a)) for b in self.blades], m


@dataclass
class Cable:
    bend: float                             # m: the smallest bend radius it can take
    name: str = "cable"
    thickness: float = 0.1
    side: float = 0.0                       # m to the left of the mouth's middle
    lies_ahead: bool = True                 # it lies on the ground before the machine, along the driven line

    def __post_init__(self):
        self.bend = _num(self.bend, f"The {self.name} needs a smallest bend of 0 or more.", 0.0)
        self.thickness = _num(self.thickness, f"The {self.name} needs a thickness of 0 or more.", 0.0)
        self.side = _num(self.side, f"Where the {self.name} lies is not a number.")


@dataclass
class Outline:
    """What swings round: ``points`` (n, 2) from above in machine coordinates. ``under`` = m from the ground to its underside."""
    name: str
    points: object
    under: float = 0.0

    def __post_init__(self):
        self.points = _pts(self.points, f"The outline of the {self.name}", 3)
        self.under = _num(self.under, f"How high the {self.name} is above the ground is not a number.")


def box(front: float, back: float, half: float) -> list:
    """An outline from ``front`` to ``-back``, ``half`` to both sides."""
    return [(front, half), (-back, half), (-back, -half), (front, -half)]


def reach(x: float, y: float, radius: float, start: float = -math.pi, end: float = math.pi) -> list:
    """The outline of a crane at (x, y) that slews from ``start`` to ``end`` (0 = ahead, + = left)."""
    a = np.linspace(start, end, max(int(abs(end - start) / 0.15), 4) + 1)
    p = [(x + radius * math.cos(v), y + radius * math.sin(v)) for v in a]
    return p[:-1] if end - start > 2.0 * math.pi - 1e-6 else [(x, y), *p]


@dataclass
class Machine:
    """``tracks`` = a ``drive_car.Tracked`` (or its ``TrackedSpec``): the distance between the tracks and their top speed. ``smallest`` = m, the
    tightest bend it drives anyway; ``against`` = its tracks can run against each other, so it turns on the spot."""
    tracks: object
    tool: object
    cables: list = field(default_factory=list)
    outlines: list = field(default_factory=list)
    smallest: float = 0.0
    against: bool = True
    lifts: float = 2.0 / 60.0               # m/s: how fast the tool goes up and down

    def __post_init__(self):
        spec = self.tracks if isinstance(self.tracks, TrackedSpec) else getattr(self.tracks, "spec", None)
        if not isinstance(spec, TrackedSpec):
            raise RunError("The machine needs its tracks: how far apart they are and how fast they run.")
        _num(spec.gauge, "The tracks need a distance above 0 between them.", above=0.0)
        _num(spec.top, "The tracks need a top speed above 0.", above=0.0)
        _num(spec.acc, "How fast the tracks speed up is a number above 0.", above=0.0)
        if not isinstance(self.tracks, Tracked):
            self.tracks = Tracked(spec)
        if not callable(getattr(self.tool, "at", None)):
            raise RunError("The machine needs the tool that goes into the ground.")
        self.smallest = _num(self.smallest, "The machine's smallest turn is a number, 0 or more.", 0.0)
        self.lifts = _num(self.lifts, "How fast the tool goes up and down is a number above 0.", above=0.0)
        self.cables, self.outlines = list(self.cables or ()), list(self.outlines or ())

    @property
    def turn_up(self) -> float:
        """The tightest bend with the tool up (m); 0 = on the spot."""
        return self.smallest if self.against else max(self.smallest, 0.5 * self.tracks.gauge)


# ---------------------------------------------------------------------------------------------------------
# the tool at a depth
# ---------------------------------------------------------------------------------------------------------

@dataclass
class _Slice:
    """The tool at one depth in the direction of travel: per blade and level (B, K) where it starts and ends, metres ahead of the
    turning point (nan: not there); per blade its two sides (left, right), the sides of its slot, and where it digs."""
    front: np.ndarray
    rear: np.ndarray
    left: np.ndarray
    right: np.ndarray
    cuts: np.ndarray                        # (B, 2) left and right side of the slot it digs; nan: digs nothing
    mouth: tuple | None


def _cross(poly, z):
    """Where a side view starts and ends at the heights z (K,): (front, rear), nan where it is not."""
    a, b, z = poly, np.roll(poly, -1, axis=0), np.asarray(z, float)[:, None]
    hit = (a[:, 1] - z) * (b[:, 1] - z) <= 0.0
    dz = b[:, 1] - a[:, 1]
    flat = np.abs(dz) < 1e-12
    x = a[:, 0] + (z - a[:, 1]) / np.where(flat, 1.0, dz) * np.where(flat, 0.0, b[:, 0] - a[:, 0])
    other = np.where(flat, b[:, 0], x)
    front, rear = np.where(hit, np.maximum(x, other), -np.inf).max(axis=1), np.where(hit, np.minimum(x, other), np.inf).min(axis=1)
    there = hit.any(axis=1)
    return np.where(there, front, math.nan), np.where(there, rear, math.nan)


def _slice(machine: Machine, depth: float, levels, backwards: bool) -> _Slice:
    """``levels`` = metres below the ground; one below the tool's tip is read at the tip."""
    blades, mouth = machine.tool.at(depth)
    sign = -1.0 if backwards else 1.0
    n = len(blades)
    front, rear = np.full((n, len(levels)), math.nan), np.full((n, len(levels)), math.nan)
    left, right, cuts = np.zeros(n), np.zeros(n), np.full((n, 2), math.nan)
    for j, b in enumerate(blades):
        f, r = _cross(b.outline, -np.minimum(levels, _ENDS[1] * depth))
        front[j], rear[j] = (f, r) if sign > 0 else (-r, -f)
        y = sign * b.y
        left[j], right[j] = y + 0.5 * b.thickness, y - 0.5 * b.thickness
        if b.cuts is not None and b.edge in ("both", "back" if backwards else "front"):
            cuts[j] = y + 0.5 * b.cuts, y - 0.5 * b.cuts
    return _Slice(front, rear, left, right, cuts, None if mouth is None else (sign * mouth[0], sign * mouth[1]))


@dataclass(frozen=True)
class Turn:
    """The tightest bend: to the ``left`` and to the ``right`` (m; inf = straight on only), ``radius`` = the larger of the two, which part
    decides it (``part``) and how deep (``level``, m). ``room`` = m beside it in the slot; ``words`` = a sentence; ``each`` = (left, right) of
    every part of the tool, in the tool's order."""
    left: float
    right: float
    part: str = ""
    level: float = 0.0
    room: float = 0.0
    words: str = ""
    each: tuple = ()

    @property
    def radius(self) -> float:
        return max(self.left, self.right)


def _swing(a, b):
    """How far a point ``b`` ahead of the turning point can come beside the way of one ``a`` ahead, times the bend's radius: whatever
    bends no tighter than that follow each other."""
    return np.where(a * b >= 0.0, 0.5 * np.abs(a * a - b * b), 0.5 * (a * a + b * b))


def _rule(edge: _Slice, rest: _Slice, gives: float):
    """The radius every part needs, and the room it has: (2, B, K) each – a bend to the left, to the right. ``edge`` = the tool as it stood when the
    slot was dug there, ``rest`` = as it stands when it follows (the same at one depth)."""
    nb, nk = rest.front.shape
    best, room = np.full((2, nb, nk), np.inf), np.zeros((2, nb, nk))
    found = np.zeros((nb, nk), bool)
    for j in range(nb):
        for c in range(nb):
            if math.isnan(edge.cuts[c, 0]):
                continue
            a, b = edge.front[c], rest.rear[j]
            ok = ~np.isnan(a) & ~np.isnan(b) & (np.nan_to_num(a) > np.nan_to_num(b) - 1e-9)
            if not ok.any():
                continue
            found[j] |= ok
            a, b = np.where(ok, a, 0.0), np.where(ok, b, 0.0)
            K = _swing(a, b)
            out = np.where(np.abs(b) >= np.abs(a), 1, -1)     # it swings to the outside of the bend, or to the inside
            for w, way in enumerate((1, -1)):                 # a bend to the left, to the right (mirrored)
                need, have = np.zeros(nk), np.zeros(nk)
                for side in (1, -1):
                    # outside of a left bend = the right side; mirrored for the other bend
                    i = 1 if side * way > 0 else 0
                    wall, own = edge.cuts[c, i], (rest.left, rest.right)[i][j]
                    p = abs(wall - own) + gives if (wall - own) * (1 if i == 0 else -1) >= -1e-9 else 0.0
                    take = ((a * b < 0.0) | (out == side)) & (K > 1e-9)
                    r = K / p + 0.5 * (wall + own) * way if p > 1e-9 else np.full(nk, np.inf)
                    need = np.where(take, np.maximum(need, r), need)
                    have = np.where(take, p, have)
                better = ok & (need < best[w, j])
                best[w, j], room[w, j] = np.where(better, need, best[w, j]), np.where(better, have, room[w, j])
    return np.where(found, best, 0.0), room


def smallest_turn(machine: Machine, depth: float, gives: float = 0.0, backwards: bool = False, to: float | None = None) -> Turn:
    """The tightest bend with the tool ``depth`` metres in the ground, however the bends follow each other. ``gives`` = metres each
    wall lets itself be pushed aside. 0 = the tool is up. ``to`` = while it drives the depth changes from ``depth`` to this one: the
    tool then stands otherwise than when it dug the slot behind it, and may need a wider bend than at any one depth."""
    depth = _num(depth, "The depth is a number, 0 or more.", 0.0)
    gives = _num(gives, "How far the slot's walls give way is a number, 0 or more.", 0.0)
    if depth <= 0.0:
        r = machine.turn_up
        return Turn(r, r, words="With the tool up it turns on the spot." if r <= 0.0 else f"With the tool up it turns in {ut.m(r)}.")
    to = depth if to is None else _num(to, "The depth is a number above 0.", above=0.0)
    deep = np.linspace(depth, to, int(math.ceil(abs(to - depth) / 0.25)) + 1) if abs(to - depth) > 1e-6 else np.array([depth])
    levels = np.unique(np.r_[np.linspace(*_ENDS, 41) * deep.max(), np.outer(deep, _ENDS).ravel()])
    slices = [_slice(machine, float(d), levels, backwards) for d in deep]
    names = [b.name for b in machine.tool.at(float(deep.max()))[0]]
    nb = len(names)
    need = [[machine.smallest] * nb, [machine.smallest] * nb]
    worst = [(machine.smallest, "", 0.0, 0.0)] * 2
    step = abs(to - depth) / max(len(deep) - 1, 1)
    for n, rest in enumerate(slices):
        for m in range(n, -1, -1):                            # it stood at that depth when it dug here
            far = float(np.nanmax(slices[m].front) - np.nanmin(rest.rear)) if not (np.isnan(slices[m].front).all() or np.isnan(rest.rear).all()) else 0.0
            if (n - m - 1) * step > SLOPE * far:
                break
            r, room = _rule(slices[m], rest, gives)
            for w in (0, 1):
                k = r[w].argmax(axis=1)
                for j in range(nb):
                    v = float(r[w, j, k[j]])
                    need[w][j] = max(need[w][j], v)
                    if v > worst[w][0]:
                        worst[w] = (v, names[j], float(min(levels[k[j]], _ENDS[1] * deep[n])), float(room[w, j, k[j]]))
    r, part, z, room = worst[0 if worst[0][0] >= worst[1][0] else 1]
    at = f"{ut.m(depth)} deep" if len(deep) == 1 else _changing(depth, to)
    if not part:
        words = f"{at} it turns as with the tool up."
    elif math.isinf(r):
        words = f"{at} it can only go straight on: the {part} has no room in the slot."
    else:
        words = f"{at} it needs bends of {ut.m(r)} or more: the {part} has {ut.mm(room)} of room on each side in the slot."
    return Turn(float(worst[0][0]), float(worst[1][0]), part, z, room, words[0].upper() + words[1:], tuple(zip(*need)))


def _changing(a: float, b: float) -> str:
    return f"while the tool {'comes up' if b < a else 'goes down'} from {ut.m(a)} to {ut.m(b)}"


def problems(machine: Machine, depth: float, backwards: bool = False) -> list:
    """What cannot work at this depth on any line, in words."""
    depth = _num(depth, "The depth is a number, 0 or more.", 0.0)
    if depth <= 0.0:
        return []
    levels = np.linspace(*_ENDS, 25) * depth
    s = _slice(machine, depth, levels, backwards)
    names = [b.name for b in machine.tool.at(depth)[0]]
    out = []
    dug = np.where(np.isnan(s.cuts[:, :1]), np.nan, s.front)
    some = ~np.isnan(dug)
    edge = np.where(some.any(axis=0), np.where(some, dug, -np.inf).max(axis=0), -np.inf)
    for j, name in enumerate(names):
        there = ~np.isnan(s.front[j])
        ahead = np.where(there, s.front[j], np.nan) - edge
        if not (ahead > 0.01).any():
            continue
        if backwards and not some.any():
            out.append("Backwards the tool goes first, into ground that nothing has dug: drive forwards here, or lift the tool.")
        elif not some.any():
            out.append(f"Nothing digs a slot for the {name}: say which part digs.")
        elif np.isinf(ahead[there]).any() and np.isinf(ahead[there][-1]):
            deep = levels[some.any(axis=0)].max() if some.any() else 0.0
            out.append(f"The {name} goes {ut.m(levels[there].max() - deep)} deeper than the slot is dug.")
        else:
            out.append(f"The {name} goes {ut.m(float(ahead[np.isfinite(ahead)].max(initial=0.0)))} ahead of the part that digs.")
    blades, mouth = machine.tool.at(depth)
    dig = [b for b in blades if b.cuts is not None]
    high = max(float(b.outline[:, 1].max()) for b in dig or blades)
    if high < -1e-6:
        out.append(f"{ut.m(depth)} deep the {'part that digs' if dig else 'tool'} ends {ut.m(-high)} under the ground: it is drawn too short for this depth.")
    if dig:
        lead = max(dig, key=lambda b: b.outline[:, 0].max() * (-1.0 if backwards else 1.0))
        for c in machine.cables:
            y = c.side + (0.0 if mouth is None else mouth[1]) - lead.y
            if abs(y) + 0.5 * c.thickness > 0.5 * lead.cuts + 1e-6:
                out.append(f"The {c.name} does not fit in the slot: the slot is {ut.m(lead.cuts, 2)} wide, the cable {ut.m(c.thickness, 2)} "
                           f"thick and {ut.m(abs(y), 2)} beside its middle.")
    return list(dict.fromkeys(out))


# ---------------------------------------------------------------------------------------------------------
# the line
# ---------------------------------------------------------------------------------------------------------

@dataclass
class Section:
    """From ``start`` (m along the line) to the next section. ``speed`` in m/s (None: as fast as the tracks run); ``gives`` = m the slot's
    walls give way here (0: not at all). ``eases`` = m the tool goes up or down per metre driven where the section begins, into the ground and out of
    it too (None: ``SLOPE``, and in or out standing still)."""
    start: float = 0.0
    name: str = "Beach"
    depth: float = 0.0
    speed: float | None = None
    soil: str | None = None                 # one of ``soil.SOILS`` (None: what goes with the name, else dry sand)
    gives: float = 0.0
    eases: float | None = None

    def __post_init__(self):
        self.start = _num(self.start, "A section starts at a number of metres, 0 or more.", 0.0)
        self.depth = _num(self.depth, f"The depth in the section {self.name} is a number, 0 or more.", 0.0)
        self.gives = _num(self.gives, "How far the slot's walls give way is a number, 0 or more.", 0.0)
        if self.speed is not None:
            self.speed = _num(self.speed, f"The speed in the section {self.name} is a number above 0.", above=0.0)
        if self.eases is not None:
            self.eases = _num(self.eases, "How quickly the tool goes up and down as it drives is a number above 0.", above=0.0)
        if self.soil is None:
            self.soil = KINDS.get(self.name, "Dry sand")
        if self.soil not in SOILS:
            raise RunError(f"There is no soil {self.soil!r}: " + ", ".join(SOILS) + ".")


@dataclass
class Route:
    """The drawn line: ``points`` (n, 2), joined as the Drive joins them (``drive.Curve``). ``marks`` = the points (numbers from 0) where the tool
    comes up, the machine turns on the spot and the tool goes down again. ``backwards`` = the machine drives it tail first.
    ``own`` = which points the user set (None: all); ``mend`` adds others."""
    points: object
    sections: list = field(default_factory=list)
    marks: tuple = ()
    backwards: bool = False
    own: object = None

    def __post_init__(self):
        try:
            p, where = D.clean_points(self.points, with_map=True)
        except ValueError as e:
            raise RunError(str(e)) from None
        n = len(where)
        own = np.ones(n, bool) if self.own is None else np.asarray(self.own, bool).reshape(-1)
        if len(own) != n:
            raise RunError("For every point of the line it must be known who set it.")
        self.own = np.bincount(where, weights=own, minlength=len(p)) > 0
        self.points = p
        marks = set()
        for i in self.marks or ():
            if isinstance(i, bool) or not isinstance(i, (int, np.integer)) or not 0 <= i < n:
                raise RunError("The line has no such point to turn at.")
            marks.add(int(where[i]))
        self.marks = tuple(sorted(marks - {0, len(p) - 1}))
        s = sorted(self.sections or (), key=lambda q: q.start) or [Section(name="Beach")]
        self.sections = [replace(s[0], start=0.0), *s[1:]]
        self.backwards = bool(self.backwards)

    def legs(self) -> list:
        """The points of every stretch between two marks: (first, last)."""
        c = [0, *self.marks, len(self.points) - 1]
        return list(zip(c[:-1], c[1:]))


@dataclass
class Thing:
    """What the machine must not swing over: a fence, a dune foot, an older cable. ``points`` (n, 2); ``closed`` = an area; ``width`` across;
    ``height`` above the ground (None: not known); ``buried`` = m below the ground (None: it is not) – only the tool can hit it
    then; ``keep`` = m to stay away from it."""
    name: str
    points: object
    closed: bool = False
    width: float = 0.0
    height: float | None = None
    buried: float | None = None
    keep: float = 0.0

    def __post_init__(self):
        self.points = _pts(self.points, f"The {self.name}", 3 if self.closed else 1)
        self.width = _num(self.width, f"The {self.name} needs a width of 0 or more.", 0.0)
        self.keep = _num(self.keep, f"How far to stay away from the {self.name} is a number, 0 or more.", 0.0)
        words = f"The {self.name} needs a height or depth of 0 or more."
        self.height = None if self.height is None else _num(self.height, words, 0.0)
        self.buried = None if self.buried is None else _num(self.buried, words, 0.0)

    def segments(self):
        p = self.points
        if len(p) == 1:
            return p, p
        q = np.roll(p, -1, axis=0) if self.closed else p[1:]
        return (p if self.closed else p[:-1]), q


@dataclass
class Finding:
    """One place on the line. ``kind``: "tool" (a part of the tool in the slot's wall), "cable", "machine" (it cannot drive this), "over" (it swings
    over a thing), "digs" (the tool digs through a thing), "crosses" (through its own cables), "undug" (deeper than the slot).
    ``s0`` – ``s1`` = metres along the line, ``s`` = the worst, ``at`` = the place there. ``radius`` / ``needs`` = the bend there and the one it
    needs; ``by`` = metres it is too much (over a thing: how deep it lies inside the outline). ``fault`` False = worth knowing, not wrong."""
    kind: str
    name: str
    s0: float
    s1: float
    s: float
    words: str
    at: tuple = (0.0, 0.0)
    radius: float = math.inf
    needs: float = 0.0
    by: float = 0.0
    fault: bool = True

    @property
    def summary(self) -> str:
        if self.kind == "width":
            return "Slot too narrow"
        if self.kind == "crosses":
            return "Crosses earlier cables"
        if self.tight:
            return "Bend too tight"
        return "Does not fit here"

    @property
    def tight(self) -> bool:
        """A place ``mend`` can do something about."""
        return self.fault and self.kind in ("tool", "cable", "machine")


@dataclass
class Span:
    """One stretch with the tool in the ground, from where it goes down to where it comes up. All per driven place ``s`` (n,): ``slot`` (n, 2)
    = the middle of the slot's bottom where it is dug at that moment, ``slot_top`` = the same at the ground, ``walls`` (n, 2, 2) left and
    right at the bottom, ``cables`` (n, 2) = where they come out of the guide. ``slot_beside``, ``cables_beside`` = metres to the left of the
    driven line. ``pit`` (2, 2) = the middle of the hole it stands in at the start, from its rear to where it digs."""
    s: np.ndarray
    depth: np.ndarray
    slot: np.ndarray
    slot_top: np.ndarray
    walls: np.ndarray
    cables: np.ndarray
    slot_beside: np.ndarray
    cables_beside: np.ndarray
    pit: np.ndarray


@dataclass
class Gap:
    """Between two spans the tool is up: ``slot`` and ``cable`` = metres that are missing in the ground, ``turn`` = how far it turns on the
    spot there (rad, + = left)."""
    s0: float
    s1: float
    slot: float
    cable: float
    turn: float
    words: str
    start: float                        # uncut stretch on the line (s0 and s1 are the machine's positions)
    end: float


@dataclass
class Speeds:
    """The track speeds over the time, in **m/min** (+ = forwards, seen from the machine): for a graph or a label. ``doing``: "drive", "turn", "down",
    "up". ``s`` = metres along the line."""
    t: np.ndarray
    s: np.ndarray
    left: np.ndarray
    right: np.ndarray
    doing: np.ndarray

    def at(self, t):
        """(left, right) at the time t (s)."""
        return np.interp(t, self.t, self.left), np.interp(t, self.t, self.right)


@dataclass
class Run:
    """What ``work_out`` gives. Per place along the line: ``s``, ``xy``, ``way`` = the direction it goes, ``heading`` = the machine's, ``bend`` (1/m, + = left),
    ``depth``, ``leg``, ``section``. At a mark there are two rows with the same ``s``."""
    route: Route
    machine: Machine
    s: np.ndarray
    xy: np.ndarray
    way: np.ndarray
    bend: np.ndarray
    depth: np.ndarray
    gives: np.ndarray
    leg: np.ndarray
    section: np.ndarray
    point_s: np.ndarray                     # metres along at every point of the route
    spans: list = field(default_factory=list)
    gaps: list = field(default_factory=list)
    findings: list = field(default_factory=list)
    notes: list = field(default_factory=lambda: [NOTE])

    @property
    def heading(self) -> np.ndarray:
        return self.way + (math.pi if self.route.backwards else 0.0)

    @property
    def length(self) -> float:
        return float(self.s[-1])

    @property
    def faults(self) -> list:
        return [f for f in self.findings if f.fault]

    def place(self, s: float):
        """((x, y), the machine's heading) at s metres."""
        return ((float(np.interp(s, self.s, self.xy[:, 0])), float(np.interp(s, self.s, self.xy[:, 1]))),
                float(np.interp(s, self.s, self.heading)))

    def speeds(self) -> Speeds:
        return _speeds(self)

    def drive(self, kind: str = "tracked", preset: str = "") -> D.Drive:
        """The run as the Drive tool keeps it: a piece per stretch, the turns on the spot, the waits while the tool goes up and down."""
        return _drive(self, kind, preset)


def _depths(route: Route, knots, length: float):
    """(s, depth) corners of the tool's depth, and where it goes into the ground or comes out of it while the machine stands."""
    first = route.sections[0]
    s, d, now = [0.0], [first.depth], first.depth
    if first.eases is not None and first.depth > BREAKS:    # it drives off with the tool up
        end = min(route.sections[1].start if len(route.sections) > 1 else length, length)
        far = min((first.depth - BREAKS) / first.eases, end)
        now = BREAKS + far * first.eases
        s, d = [0.0, far], [BREAKS, now]
    for i, q in enumerate(route.sections[1:], 1):
        end = min(route.sections[i + 1].start if i + 1 < len(route.sections) else length, length)
        a = q.start
        if a >= length - 1e-9 or end <= a:
            continue
        s.append(a)
        d.append(now)
        if q.eases is not None and q.depth != now:          # while it drives, in and out too
            to = q.depth or min(BREAKS, now)
            if now <= 0.0:
                now = min(BREAKS, q.depth)
                s.append(a)
                d.append(now)
            far = min(abs(to - now) / q.eases, end - a)
            now += math.copysign(far * q.eases, to - now)
            s.append(a + far)
            d.append(now)
            if q.depth <= 0.0:
                now = 0.0
                s.append(a + far)
                d.append(now)
        elif (now > 0.0) != (q.depth > 0.0):                # in or out: standing still
            now = q.depth
            s.append(a)
            d.append(now)
        elif q.depth != now:
            far = min(abs(q.depth - now) / SLOPE, end - a)
            now += math.copysign(far * SLOPE, q.depth - now)
            s.append(a + far)
            d.append(now)
    s.append(length)
    d.append(now)
    return np.array(s), np.array(d)


def _laid(route: Route, machine: Machine) -> Run:
    """The driven line and the depth along it."""
    cv, start = [], [0.0]
    point_s = np.zeros(len(route.points))
    for a, b in route.legs():
        try:
            c = D.Curve(route.points[a:b + 1])
        except ValueError as e:
            raise RunError(f"{str(e).rstrip('.')}. The tool can come up and the machine turn on the spot there: set a mark at that point.") from None
        cv.append(c)
        point_s[a:b + 1] = start[-1] + c.knot_s
        start.append(start[-1] + c.length)
    length = start[-1]
    step = min(max(length / MOST, 0.05), 0.25)
    ks, kd = _depths(route, None, length)
    stops = [float(ks[i]) for i in range(1, len(ks)) if ks[i] == ks[i - 1] and (kd[i] > 0) != (kd[i - 1] > 0)]
    at = [q.start for q in route.sections]
    rows = {k: [] for k in ("s", "xy", "way", "bend", "depth", "leg", "section")}
    last = None
    for i, c in enumerate(cv):
        # where the tool goes down or comes up the line gets two rows too
        cut = [0.0, *(q - start[i] for q in stops if start[i] + 1e-6 < q < start[i + 1] - 1e-6), c.length]
        for a, b in zip(cut[:-1], cut[1:]):
            n = max(int(math.ceil((b - a) / step)), 4)
            q = np.linspace(a, b, n + 1)
            way = c.heading(q)
            if last is not None:
                way = way + (D.nearest_turn(way[0], last) - way[0])
            last = way[-1]
            mid = 0.5 * (start[i] + a + start[i] + b)
            sec = np.searchsorted(at, np.clip(start[i] + q, start[i] + a + 1e-7, start[i] + b - 1e-7), side="right") - 1
            # the depth just inside this stretch
            j = np.searchsorted(ks, mid)
            up = np.interp(mid, [ks[j - 1], ks[min(j, len(ks) - 1)]], [kd[j - 1], kd[min(j, len(kd) - 1)]]) <= 0.0
            inside = np.clip(start[i] + q, start[i] + a + 1e-9, start[i] + b - 1e-9)
            deep = np.zeros(n + 1) if up else np.interp(inside, *_without_steps(ks, kd, start[i] + a, start[i] + b))
            for k, v in zip(rows, (start[i] + q, c.point(q), way, c.curvature(q), deep, np.full(n + 1, i), sec)):
                rows[k].append(v)
    out = {k: np.concatenate(v) for k, v in rows.items()}
    gives = np.array([q.gives for q in route.sections])[out["section"]]
    return Run(route, machine, gives=gives, point_s=point_s, **out)


def _without_steps(ks, kd, a, b):
    """The corners of the depth between a and b (where it only slopes)."""
    keep = (ks > a - 1e-9) & (ks < b + 1e-9)
    s, d = ks[keep], kd[keep]
    go = d > 0.0
    if go.any():
        s, d = s[go], d[go]
    if not len(s):
        j = int(np.searchsorted(ks, 0.5 * (a + b)))
        return np.array([a]), np.array([kd[j - 1]])
    if s[0] > a + 1e-6:                                     # the corner before this stretch
        j = int(np.searchsorted(ks, a - 1e-9)) - 1
        s, d = np.r_[ks[j], s], np.r_[kd[j], d]
    if s[-1] < b - 1e-6:
        j = min(int(np.searchsorted(ks, b + 1e-9)), len(ks) - 1)
        s, d = np.r_[s, ks[j]], np.r_[d, kd[j]]
    return s, d


# ---------------------------------------------------------------------------------------------------------
# the tool in its slot
# ---------------------------------------------------------------------------------------------------------

class _Way:
    """The way of one point of the machine: (n, 2) at places ``ds`` apart."""

    def __init__(self, xy, ds):
        self.xy, self.ds = xy, ds
        self.d = np.gradient(xy, axis=0) / ds

    def _read(self, i):
        j = np.clip(i.astype(int), 0, len(self.xy) - 2)
        w = (i - j)[..., None]
        return self.xy[j] * (1.0 - w) + self.xy[j + 1] * w, self.d[j] * (1.0 - w) + self.d[j + 1] * w

    def beside(self, p, i, most):
        """(metres to the left of the way, where on it) for places ``p``, looked for from row ``i`` on, never past row ``most``."""
        i = np.clip(i, 0.0, most)
        for _ in range(3):
            q, d = self._read(i)
            step = ((p - q) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-6) / self.ds
            i = np.clip(i + np.clip(step, -40.0, 40.0), 0.0, most)
        q, d = self._read(i)
        e = p - q
        return (d[..., 0] * e[..., 1] - d[..., 1] * e[..., 0]) / np.maximum(np.sqrt((d * d).sum(-1)), 1e-9), i


def _points(xy, way, u, v):
    """The places of a point (u ahead, v left; numbers or one per row) of the machine along its way."""
    c, s = np.cos(way), np.sin(way)
    return np.stack([xy[:, 0] + c * u - s * v, xy[:, 1] + s * u + c * v], axis=-1)


def _span_rows(run: Run) -> list:
    """The rows of every stretch with the tool down: (first, last + 1)."""
    out, d = [], run.depth > 0.0
    n = len(run.s)
    new = np.r_[True, np.diff(run.s) <= 1e-9, True]         # a new leg, or the tool goes down or comes up: two rows at one place
    cut = np.flatnonzero(new)
    for a, b in zip(cut[:-1], cut[1:]):
        if b - a > 1 and d[a:b].all():
            out.append((int(a), int(b)))
    assert not out or out[-1][1] <= n
    return out


def _levels(machine, depth, gives, backwards, cache, to=None):
    key = round(depth, 4), round(gives, 4), None if to is None else round(to, 4)
    if key not in cache:
        cache[key] = smallest_turn(machine, key[0], key[1], backwards, key[2])
    return cache[key]


def _takes(run, a: int, b: int, cache):
    """(what the tool needs on the rows a … b, how deep in words); None where it is up."""
    d, g = run.depth[a:b], run.gives[a:b]
    down = d > 0.0
    if not down.any():
        return None, ""
    lo, hi, g, back = float(d[down].min()), float(d[down].max()), float(g[down].min()), run.route.backwards
    way = np.diff(d[down])
    turns = [(_levels(run.machine, p, g, back, cache, q), _changing(p, q)) for p, q, some in
             ((lo, hi, (way > 1e-9).any()), (hi, lo, (way < -1e-9).any())) if some and hi - lo > 1e-3]
    if not turns:
        return _levels(run.machine, hi, g, back, cache), f"{ut.m(hi)} deep"
    t, words = max(turns, key=lambda q: q[0].radius)
    each = tuple(tuple(max(v) for v in zip(*q)) for q in zip(*(u.each for u, _w in turns)))
    return replace(t, left=max(u.left for u, _w in turns), right=max(u.right for u, _w in turns), each=each), words


def _in_slot(run: Run, a: int, b: int, cache: dict, only_tight=False):
    """One span: (Span, findings of the tool and of what is deeper than the slot)."""
    m, back = run.machine, run.route.backwards
    s, depth, gives = run.s[a:b], run.depth[a:b], run.gives[a:b]
    ds = (s[-1] - s[0]) / (len(s) - 1)
    corners = np.unique(np.round(np.r_[depth.min(), depth.max(), [q.depth for q in run.route.sections]], 6))
    corners = corners[(corners >= depth.min() - 1e-6) & (corners <= depth.max() + 1e-6)]
    grid = np.unique(np.concatenate([corners, np.arange(depth.min(), depth.max(), 0.25)]))
    levels = []
    for d in corners:
        levels += [_ENDS[0] * d, _ENDS[1] * d]
        t = _levels(m, float(d), float(gives.max()), back, cache)
        if t.part:
            levels.append(t.level)
    levels = np.unique(np.round(levels, 3))
    slices = [_slice(m, float(d), levels, back) for d in grid]
    tips = [_slice(m, float(d), [_ENDS[1] * d, _ENDS[0] * d], back) for d in grid]
    names = [q.name for q in m.tool.at(float(grid[-1]))[0]]
    nb = len(names)
    rear = min((float(np.nanmin(q.rear)) for q in slices if not np.isnan(q.rear).all()), default=0.0)
    ahead = max((float(np.nanmax(q.front)) for q in slices if not np.isnan(q.front).all()), default=0.0)
    # the hole it stands in at the start: as if it had come straight on
    k = int(math.ceil((ahead - rear + 2.0) / ds))
    e = np.array([math.cos(run.way[a]), math.sin(run.way[a])])
    xy = np.concatenate([run.xy[a] - np.arange(k, 0, -1)[:, None] * ds * e, run.xy[a:b]])
    way = np.concatenate([np.full(k, run.way[a]), run.way[a:b]])
    deep = np.concatenate([np.full(k, depth[0]), depth])
    n = len(xy)

    def over(values):
        """A value per grid depth -> per row."""
        v = np.array(values, float)
        return np.full(n, v[0]) if np.ptp(v) == 0 or len(v) == 1 else np.interp(deep, grid, v)

    digs = [c for c in range(nb) if not np.isnan(slices[-1].cuts[c, 0])]
    # what is looked at: a place every 25 cm or so
    every = max(int(0.25 / ds), 1)
    look = np.unique(np.r_[np.arange(k, n, every), n - 1])
    bend = np.abs(np.concatenate([np.zeros(k), run.bend[a:b]]))
    reachm = int(math.ceil((ahead - rear) / ds)) + 2
    # A guide wider than the slot cannot be helped by rounding a bend. Check even the
    # straight, level stretches skipped by the more expensive swept-wall test below.
    found = []
    straight = {}
    for j, name in enumerate(names):
        offsets = []
        for sl in slices:
            available = [c for c in digs if np.any(sl.front[c] >= sl.rear[j] - 1e-6)]
            offsets.append(min((max(sl.left[j] - sl.cuts[c, 0], sl.cuts[c, 1] - sl.right[j])
                                for c in available), default=0.0))
        by = over(offsets)[k:] - gives
        straight[j] = by > TOUCH
        for p, q in _runs(straight[j], np.arange(b - a), s, 0.0):
            i = p + int(np.argmax(by[p:q]))
            found.append(Finding("width", name, float(s[p]), float(s[q - 1]), float(s[i]),
                                 f"From {ut.about(s[p])} to {ut.about(s[q - 1])} the slot is too narrow even on a straight. "
                                 f"The {name} reaches {ut.mm(by[i])} into the wall. Widen the slot or move the {name}.",
                                 tuple(map(float, run.xy[a + i])), by=float(by[i])))
    # … but not where no bend within the tool's length comes near the smallest one and the depth stays
    safe = max(_levels(m, float(d), float(gives.min()), back, cache).radius for d in grid)
    wind = np.lib.stride_tricks.sliding_window_view
    tightest = wind(np.r_[np.zeros(reachm), bend], reachm + 1).max(axis=1)[look]
    slope = wind(np.r_[np.full(reachm, deep[0]), deep], reachm + 1)[look]
    look = look[(tightest > (1e-7 if math.isinf(safe) else 1.0 / (1.15 * max(safe, 1e-3)))) | (slope.max(axis=1) > slope.min(axis=1))]
    g = np.concatenate([np.full(k, gives[0]), gives])[look]
    worst = np.zeros((nb, len(look)))
    undug = np.zeros((nb, len(look)))
    if len(look):
        for lv in range(len(levels)):
            edges = {c: over([q.front[c, lv] for q in slices]) for c in digs}
            walls = {c: [_Way(_points(xy, way, edges[c], slices[-1].cuts[c, i]), ds) for i in (0, 1)]
                     for c in digs if not np.isnan(edges[c]).any()}
            for j in range(nb):
                f, r = over([q.front[j, lv] for q in slices])[look], over([q.rear[j, lv] for q in slices])[look]
                there = (levels[lv] <= deep[look] + 1e-6) & ~np.isnan(f)
                if not there.any():
                    continue
                f, r = np.where(there, f, 0.0), np.where(there, r, 0.0)
                for w in (0.0, 0.25, 0.5, 0.75, 1.0) if f.max() - r.min() > 0.02 else (0.0,):
                    x = f + (r - f) * w
                    best = np.full((2, len(look)), np.inf)
                    dug = np.full(len(look), -np.inf)
                    for c, wl in walls.items():
                        behind = x <= edges[c][look] + 1e-3
                        for i, side in ((0, slices[-1].left[j]), (1, slices[-1].right[j])):
                            p = _points(xy[look], way[look], x, side)
                            off, at = wl[i].beside(p, look - (edges[c][look] - x) / ds, look.astype(float))
                            best[i] = np.where(behind, np.minimum(best[i], off if i == 0 else -off), best[i])
                            if w == 1.0:
                                dug = np.where(behind, np.maximum(dug, np.interp(at, np.arange(n), deep)), dug)
                    into = np.where(np.isinf(best), 0.0, best).max(axis=0) - g
                    worst[j] = np.maximum(worst[j], np.where(there, into, 0.0))
                    if w == 1.0:
                        undug[j] = np.maximum(undug[j], np.where(there & np.isfinite(dug), levels[lv] - dug, 0.0))
    rows = look - k + a
    for j, name in enumerate(names):
        for p, q in _runs((worst[j] > TOUCH) & ~straight[j][look - k], rows, run.s, 3.0):
            found.append(_tool_words(run, j, name, rows, worst[j], p, q, reachm, a, cache))
        for p, q in _runs(undug[j] > UNDUG, rows, run.s, 3.0):
            i = p + int(np.argmax(undug[j][p:q]))
            by = float(undug[j][i])
            found.append(Finding("undug", name, float(run.s[rows[p]]), float(run.s[rows[q - 1]]), float(run.s[rows[i]]),
                                 f"At {ut.about(run.s[rows[i]])} the tool goes down while it drives: the {name} stands {ut.m(by)} deeper than the "
                                 "slot is dug behind the part that digs. It must be able to give way upwards there.",
                                 tuple(map(float, run.xy[rows[i]])), by=by, fault=False))
    if only_tight:
        return None, found
    # the slot and the cables, by the first part that digs (else the first part)
    tipf = [np.where(np.isnan(q.front[digs or list(range(nb))]), -np.inf, q.front[digs or list(range(nb))]) for q in tips]
    lead = (digs or list(range(nb)))[int(np.argmax(tipf[-1][:, 0]))]
    y = np.array(slices[-1].cuts[lead]) if digs else np.array([slices[-1].left[lead], slices[-1].right[lead]])
    low, top = (over([_known(q.front[lead, i], q.front[:, i]) for q in tips]) for i in (0, 1))
    rearmost = min((float(np.nanmin(q.rear)) for q in tips[:1] if not np.isnan(q.rear).all()), default=rear)
    mouth = [q.mouth or (rearmost, 0.0) for q in tips]
    mx, my = over([q[0] for q in mouth]), over([q[1] for q in mouth])
    own = _Way(xy, ds)
    here = np.arange(k, n)
    # past its end the driven line goes straight on (a tool ahead of the turning point)
    mid = float(y.mean())
    slot, cab = _points(xy, way, low, mid), _points(xy, way, mx, my)
    side = [own.beside(p[k:], here + u[k:] / ds, float(n - 1))[0] for p, u in ((slot, low), (cab, mx))]
    wl = np.stack([_points(xy, way, low, v)[k:] for v in y], axis=1)
    pit = _points(np.repeat(run.xy[a:a + 1], 2, 0), np.repeat(run.way[a:a + 1], 2), np.array([rearmost, low[k]]), mid)
    return Span(s, depth, slot[k:], _points(xy, way, top, mid)[k:], wl, cab[k:], side[0], side[1], pit), found


def _known(v, others):
    return float(v) if not math.isnan(v) else float(np.nanmax(others)) if not np.isnan(others).all() else 0.0


def _runs(bad, rows, s, join: float) -> list:
    """The stretches of ``bad`` (first, last + 1), two that lie within ``join`` metres as one."""
    e = np.flatnonzero(np.diff(np.r_[0, np.asarray(bad, np.int8), 0]))
    out = []
    for p, q in zip(e[::2], e[1::2]):
        if out and s[rows[p]] - s[rows[out[-1][1] - 1]] < join:
            out[-1][1] = int(q)
        else:
            out.append([int(p), int(q)])
    return out


def _tool_words(run, part: int, name, rows, worst, p, q, reachm, first, cache) -> Finding:
    i = p + int(np.argmax(worst[p:q]))
    by = float(worst[i])
    r0, r1 = max(rows[p] - reachm, first), rows[q - 1] + 1
    t, deep = _takes(run, r0, r1, cache)
    bend = run.bend[r0:r1]
    takes = np.where(bend > 0.0, *t.each[part])
    if np.max(np.abs(bend)) < 1e-9:
        j = rows[i]
        return Finding("width", name, float(run.s[rows[p]]), float(run.s[rows[q - 1]]), float(run.s[j]),
                       f"At {ut.about(run.s[j])} the straight slot is too narrow. The {name} reaches {ut.mm(by)} into the wall. "
                       "Widen the slot or move the guide.", tuple(map(float, run.xy[j])), by=by)
    share = np.multiply(np.abs(bend), takes, out=np.zeros_like(bend), where=np.abs(bend) >= 1e-9)
    k = int(np.argmax(np.abs(bend) if np.isinf(share).any() or not share.any() else share))
    j, radius, needs = r0 + k, float(1.0 / abs(bend[k])), float(takes[k])
    tight = np.flatnonzero(share > 1.0)
    a, b = (r0 + tight[0], r0 + tight[-1]) if len(tight) else (rows[p], rows[q - 1])
    more = f"{ut.m(needs)} or more" if math.isfinite(needs) else "a straight line"
    return Finding("tool", name, float(run.s[a]), float(run.s[b]), float(run.s[j]),
                   f"At {ut.about(run.s[j])} the bend is {ut.m(radius)}; {deep} the {name} needs {more}. "
                   f"It would stand {ut.mm(by)} in the slot's wall. Round it or lift the tool here.", tuple(map(float, run.xy[j])), radius, needs, by)


# ---------------------------------------------------------------------------------------------------------
# the cables, and the machine itself
# ---------------------------------------------------------------------------------------------------------

def _tight_cable(xy, s, bend: float, play: float):
    """(tighter than ``bend``? per row, the radius there): over the length in which the cable can round a kink within ``play``."""
    if bend <= 0.0 or len(xy) < 3:
        return np.zeros(len(xy), bool), np.full(len(xy), np.inf)
    d = np.diff(xy, axis=0)
    ell = np.hypot(d[:, 0], d[:, 1])
    m = np.r_[0.0, np.cumsum(ell)]
    goes = ell > 1e-9                                   # (where the tool goes up or down the same place stands twice: no way there)
    if goes.sum() < 2:
        return np.zeros(len(xy), bool), np.full(len(xy), np.inf)
    way = np.unwrap(np.arctan2(d[goes, 1], d[goes, 0]))
    mid = (0.5 * (m[1:] + m[:-1]))[goes]
    window = max(math.sqrt(8.0 * bend * play), 1e-3)
    lo, hi = np.interp(m - 0.5 * window, mid, way), np.interp(m + 0.5 * window, mid, way)
    turn = np.abs(hi - lo)
    r = window / np.maximum(turn, 1e-12)
    return r < bend * (1.0 - 1e-3), r


def _cables_and_machine(run: Run, spans, cache) -> list:
    m, out = run.machine, []
    legs = [np.flatnonzero(run.leg == i) for i in range(int(run.leg.max()) + 1)]

    def say(kind, name, rows, r, bad, needs, words):
        for p, q in _runs(bad, rows, run.s, 1.0):
            i = p + int(np.argmin(r[p:q]))
            row = rows[i]
            out.append(Finding(kind, name, float(run.s[rows[p]]), float(run.s[rows[q - 1]]), float(run.s[row]),
                               words(float(run.s[row]), float(r[i])), tuple(map(float, run.xy[row])), float(r[i]), needs))

    if m.turn_up > 0.0:
        for rows in legs:
            r = 1.0 / np.maximum(np.abs(run.bend[rows]), 1e-12)
            say("machine", "machine", rows, r, r < m.turn_up * (1.0 - 1e-3), m.turn_up,
                lambda s, r: f"At {ut.about(s)} the bend is {ut.m(r)}; the machine turns in {ut.m(m.turn_up)} at the tightest.")
    if not m.against:
        for i in run.route.marks:
            s = float(run.point_s[i])
            out.append(Finding("machine", "machine", s, s, s, f"At {ut.about(s)} it would have to turn on the spot; this machine cannot.",
                               tuple(map(float, run.route.points[i])), 0.0, m.turn_up))
    for c in m.cables:
        # (a cable to the inside of the bend runs round a smaller circle: its own line is looked at)
        side = -c.side if run.route.backwards else c.side
        if c.lies_ahead:
            for rows in legs:
                line = run.xy[rows] + side * np.stack([-np.sin(run.way[rows]), np.cos(run.way[rows])], axis=1)
                bad, r = _tight_cable(line, run.s[rows], c.bend, OPEN_PLAY)
                say("cable", c.name, rows, r, bad, c.bend + abs(c.side),
                    lambda s, r: f"At {ut.about(s)} the {c.name} lies before the machine in a bend of {ut.m(r)}; it takes {ut.m(c.bend)}.")
        for (a, b), sp in spans:
            wide = np.hypot(*(sp.walls[0, 0] - sp.walls[0, 1]))
            w = run.way[a:b]
            line = sp.cables + side * np.stack([-np.sin(w), np.cos(w)], axis=1)
            bad, r = _tight_cable(line, sp.s, c.bend, max(0.5 * (wide - c.thickness), 0.01))
            say("cable", c.name, np.arange(a, b), r, bad, c.bend + abs(c.side),
                lambda s, r: f"At {ut.about(s)} the {c.name} lies in the slot in a bend of {ut.m(r)}; it takes {ut.m(c.bend)}.")
    return out


# ---------------------------------------------------------------------------------------------------------
# what it swings over, what it digs through
# ---------------------------------------------------------------------------------------------------------

def _in_poly(p, poly):
    """Which of the places p (n, 2) lie inside."""
    a, b = poly, np.roll(poly, -1, axis=0)
    y = p[:, 1:2]
    up = (a[:, 1] > y) != (b[:, 1] > y)
    dy = np.where(b[:, 1] == a[:, 1], 1.0, b[:, 1] - a[:, 1])
    x = a[:, 0] + (y - a[:, 1]) / dy * (b[:, 0] - a[:, 0])
    return (np.where(up, p[:, 0:1] < x, False).sum(axis=1) % 2) == 1


def _to_seg(p, a, b):
    """Metres from places p (…, 2) to the pieces a – b (…, 2)."""
    d = b - a
    w = np.clip(((p - a) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-18), 0.0, 1.0)
    return np.linalg.norm(p - a - w[..., None] * d, axis=-1)


def _touches(a, b, poly):
    """Which of the pieces a – b (n, 2) cross an outline or lie in it."""
    e0, e1 = poly, np.roll(poly, -1, axis=0)
    A, B = a[:, None], b[:, None]

    def side(p, q, r):
        return (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])
    hit = ((side(A, B, e0) * side(A, B, e1) < 0) & (side(e0, e1, A) * side(e0, e1, B) < 0)).any(axis=1)
    return hit | _in_poly(a, poly) | _in_poly(b, poly)


def _apart(a, b, poly):
    """Metres between pieces a – b (n, 2) and an outline they do not touch."""
    e0, e1 = poly, np.roll(poly, -1, axis=0)
    A, B = a[:, None], b[:, None]
    return np.minimum(np.minimum(_to_seg(A, e0, e1), _to_seg(B, e0, e1)), np.minimum(_to_seg(e0, A, B), _to_seg(e1, A, B))).min(axis=1)


def _in_side(p, poly):
    """How deep places lie in an outline (0: outside)."""
    return np.where(_in_poly(p, poly), _to_seg(p[:, None], poly, np.roll(poly, -1, axis=0)).min(axis=1), 0.0)


def _near(P, a, b, r: float):
    """(i, j, metres) of all places P less than r from the pieces a – b. The places follow each other along a line."""
    cut = np.arange(0, len(P), 32)
    many = np.diff(np.r_[cut, len(P)])
    c = np.add.reduceat(P, cut, axis=0) / many[:, None]
    wide = np.maximum.reduceat(np.hypot(*(P - np.repeat(c, many, axis=0)).T), cut)
    ci, j = np.nonzero(_to_seg(c[:, None], a, b) <= r + wide[:, None])
    n = many[ci]
    i = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + np.repeat(cut[ci], n)
    j = np.repeat(j, n)
    d = _to_seg(P[i], a[j], b[j])
    keep = d <= r
    return i[keep], j[keep], d[keep]


def _parts(f, n: int, *arrays, many: int = 20000):
    """``f`` over long arrays, a piece at a time."""
    return np.concatenate([f(*(v[k:k + many] for v in arrays)) for k in range(0, n, many)]) if n else np.zeros(0)


def _corner(outline, p) -> str:
    q = outline.points[int(np.argmin(np.hypot(*(outline.points - p).T)))]
    lo, hi = outline.points.min(axis=0), outline.points.max(axis=0)
    c, h = 0.5 * (lo + hi), 0.5 * (hi - lo)
    x = "front" if q[0] - c[0] > 0.3 * h[0] else "rear" if q[0] - c[0] < -0.3 * h[0] else ""
    y = "left" if q[1] - c[1] > 0.3 * h[1] else "right" if q[1] - c[1] < -0.3 * h[1] else ""
    return " ".join(v for v in (x, y) if v)


def _stands(run: Run, far: float):
    """Where the machine stands, closely enough for something ``far`` metres from its middle: (s, xy, heading), turns on the spot too."""
    out = []
    for leg in range(int(run.leg[-1]) + 1):
        rows = np.flatnonzero(run.leg == leg)
        s, h = run.s[rows], run.heading[rows]
        m = np.r_[0.0, np.cumsum(np.diff(s) + far * np.abs(np.diff(h)))]
        q = np.linspace(0.0, m[-1], max(int(math.ceil(m[-1] / 0.2)), 1) + 1)
        out.append((np.interp(q, m, s), np.stack([np.interp(q, m, run.xy[rows, k]) for k in (0, 1)], axis=1), np.interp(q, m, h)))
        if rows[-1] + 1 < len(run.s):
            a, b = _turn_at(run, int(rows[-1]))
            n = max(int(math.ceil(abs(b - a) * far / 0.1)), 1)
            out.append((np.full(n + 1, s[-1]), np.repeat(run.xy[rows[-1:]], n + 1, 0), np.linspace(a, b, n + 1)))
    return tuple(np.concatenate(v) for v in zip(*out))


def _deepest(la, lb, poly, far: float):
    """(how deep the pieces lie in the outline, where), looked for along them."""
    v = lb - la
    ell = np.maximum((v * v).sum(axis=1), 1e-12)
    mid, wide = -(la * v).sum(axis=1) / ell, far / np.sqrt(ell)
    lo, hi = np.clip(mid - wide, 0.0, 1.0), np.clip(mid + wide, 0.0, 1.0)
    z = (la + v * (lo + (hi - lo) * np.linspace(0.0, 1.0, 81)[:, None])[..., None]).reshape(-1, 2)
    d = _in_side(z, poly)
    i = int(np.argmax(d))
    return float(d[i]), z[i]


def _swings(run: Run, things) -> list:
    m, out = run.machine, []
    things = [th for th in things if th.buried is None]
    if not things or not m.outlines:
        return out
    s, xy, h = _stands(run, max(float(np.hypot(*ol.points.T).max()) for ol in m.outlines))
    cs, sn, rows = np.cos(h), np.sin(h), np.arange(len(s))
    low, high = xy.min(axis=0), xy.max(axis=0)
    for th in things:
        a, b = th.segments()
        near = 0.5 * th.width + th.keep
        for ol in m.outlines:
            far = float(np.hypot(*ol.points.T).max()) + near
            if (th.points.max(axis=0) < low - far).any() or (th.points.min(axis=0) > high + far).any():
                continue
            i, j, _d = _near(xy, a, b, far)
            o = np.argsort(i, kind="stable")
            i, j = i[o], j[o]

            def local(p):
                d = p - xy[i]
                return np.stack([d[:, 0] * cs[i] + d[:, 1] * sn[i], d[:, 1] * cs[i] - d[:, 0] * sn[i]], axis=1)
            la, lb = local(a[j]), local(b[j])
            hit, deep = np.zeros(len(s), bool), np.zeros(len(s))
            on = _parts(lambda p, q: _touches(p, q, ol.points), len(i), la, lb).astype(bool)
            hit[i[on]] = True
            if on.any():                                    # how far in, roughly: the place of the piece nearest to the outline's middle
                p, v, c = la[on], lb[on] - la[on], 0.5 * (ol.points.min(axis=0) + ol.points.max(axis=0))
                w = np.clip(((c - p) * v).sum(axis=1) / np.maximum((v * v).sum(axis=1), 1e-12), 0.0, 1.0)
                np.maximum.at(deep, i[on], near + _parts(lambda z: _in_side(z, ol.points), len(p), p + v * w[:, None]))
            if near > 0.0:
                off = np.flatnonzero(~on & ~hit[i])
                d = _parts(lambda p, q: _apart(p, q, ol.points), len(off), la[off], lb[off])
                off, d = off[d < near], d[d < near]
                np.maximum.at(deep, i[off], near - d)
                hit[i[off]] = True
            if th.closed:                                   # it stands wholly inside
                z = ol.points[0]
                q = np.stack([xy[:, 0] + cs * z[0] - sn * z[1], xy[:, 1] + sn * z[0] + cs * z[1]], axis=1)
                inside = ~hit & _parts(lambda v: _in_poly(v, th.points), len(q), q, many=4096).astype(bool)
                hit |= inside
                deep[inside] = near + 0.5 * float(np.ptp(ol.points, axis=0).min())
            for p, q in _runs(hit, rows, s, 1.0):
                best, where = -1.0, np.zeros(2)
                ask = np.unique(np.r_[p + np.argsort(-deep[p:q], kind="stable")[:24], np.linspace(p, q - 1, 12).astype(int)])
                for k in ask:                               # and exactly where it is deepest
                    of = np.arange(np.searchsorted(i, k), np.searchsorted(i, k, side="right"))
                    by, z = float(deep[k]), None
                    if on[of].any():
                        got, z = _deepest(la[of][on[of]], lb[of][on[of]], ol.points, far)
                        by = max(by, got + near)
                    elif len(of):
                        n = int(np.argmin(_apart(la[of], lb[of], ol.points)))
                        z = 0.5 * (la[of][n] + lb[of][n])
                    if by > best:
                        best, where, at = by, z, int(k)
                room = None if th.height is None else ol.under - th.height
                fine = room is not None and room > 0.0
                corner = "" if where is None else _corner(ol, where)
                words = (f"From {ut.about(s[p])} to {ut.about(s[q - 1])} the {ol.name}{f' ({corner})' if corner else ''} "
                         f"{'swings over' if best > th.keep or not th.keep else 'comes too near'} the {th.name}"
                         + (f", {ut.m(room)} above it." if fine else "."))
                out.append(Finding("over", th.name, float(s[p]), float(s[q - 1]), float(s[at]), words, tuple(map(float, xy[at])),
                                   by=best, fault=not fine))
    return out


def _digs(run: Run, spans, things) -> list:
    """The tool through a thing in or on the ground."""
    out, dug = [], []
    for _r, sp in spans:
        wide = 0.5 * float(np.hypot(*(sp.walls[0, 0] - sp.walls[0, 1])))
        pit = sp.pit[0] + np.linspace(0.0, 1.0, 20)[:, None] * (sp.pit[1] - sp.pit[0])
        every = max(int(0.1 / max(float(sp.s[1] - sp.s[0]), 1e-6)), 1)
        for line, s, d in ((pit, np.full(20, sp.s[0]), np.full(20, sp.depth[0])), (sp.slot[::every], sp.s[::every], sp.depth[::every]),
                           (sp.slot_top[::every], sp.s[::every], sp.depth[::every])):
            dug.append((wide, line, s, d, line.min(axis=0), line.max(axis=0)))
    for th in things:
        a, b = th.segments()
        mine = []
        for wide, line, s, d, low, high in dug:
            r = wide + 0.5 * th.width + th.keep
            if (th.points.max(axis=0) < low - r).any() or (th.points.min(axis=0) > high + r).any():
                continue
            far = np.full(len(line), np.inf)
            i, _j, e = _near(line, a, b, r)
            np.minimum.at(far, i, e)
            hit = far < r
            if th.closed:
                hit |= _parts(lambda v: _in_poly(v, th.points), len(line), line, many=4096).astype(bool)
            hit &= d > (th.buried or 0.0)
            for p, q in _runs(hit, np.arange(len(s)), s, 1.0):
                i = p + int(np.argmin(far[p:q]))
                if not any(f.s0 - 5.0 < s[i] < f.s1 + 5.0 for f in mine):
                    mine.append(Finding("digs", th.name, float(s[p]), float(s[q - 1]), float(s[i]),
                                        f"At {ut.about(s[i])} the tool digs through the {th.name}.", tuple(map(float, line[i]))))
        out += mine
    return out


def _pairs(P, Q, r: float):
    """(i, j) of all places of P and Q less than r apart."""
    q = np.floor(Q / r).astype(np.int64)
    p = np.floor(P / r).astype(np.int64)
    lo = np.minimum(p.min(axis=0), q.min(axis=0)) - 2
    wide = int(max(p[:, 1].max(), q[:, 1].max()) - lo[1] + 4)
    kq = (q[:, 0] - lo[0]) * wide + q[:, 1] - lo[1]
    o = np.argsort(kq, kind="stable")
    kq = kq[o]
    I, J = [], []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            kp = (p[:, 0] - lo[0] + dx) * wide + p[:, 1] - lo[1] + dy
            a, b = np.searchsorted(kq, kp), np.searchsorted(kq, kp, side="right")
            n = b - a
            i = np.repeat(np.arange(len(P)), n)
            j = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + np.repeat(a, n)
            I.append(i)
            J.append(o[j])
    i, j = np.concatenate(I), np.concatenate(J)
    near = np.hypot(*(P[i] - Q[j]).T) < r
    return i[near], j[near]


def _crosses(run: Run, spans) -> list:
    """Where it digs through the cables it has laid itself."""
    if not spans or not run.machine.cables:
        return []
    wide = 0.5 * float(np.hypot(*(spans[0][1].walls[0, 0] - spans[0][1].walls[0, 1])))
    back = -1.0 if run.route.backwards else 1.0
    cables = [(back * c.side, 0.5 * c.thickness) for c in run.machine.cables]
    thick, side = max(t for _y, t in cables), max(abs(y) for y, _t in cables)
    dig, ds, dn, lay, ls, ln, dd, ld, lw = [], [], [], [], [], [], [], [], []
    for n, ((r0, r1), sp) in enumerate(spans):
        every = max(int(0.2 / max(float(sp.s[1] - sp.s[0]), 1e-6)), 1)
        k = max(int(np.hypot(*(sp.pit[1] - sp.pit[0])) / 0.2), 1) + 1
        dig += [sp.pit[0] + np.linspace(0.0, 1.0, k)[:, None] * (sp.pit[1] - sp.pit[0]), sp.slot[::every]]
        ds += [np.full(k, sp.s[0]), sp.s[::every]]
        dn += [np.full(k + len(sp.s[::every]), n)]
        dd += [np.full(k, sp.depth[0]), sp.depth[::every]]
        lay.append(sp.cables[::every])
        ls.append(sp.s[::every])
        ln.append(np.full(len(lay[-1]), n))
        ld.append(sp.depth[::every])
        lw.append(run.way[r0:r1][::every])
    pit = np.concatenate([np.r_[np.ones(len(v), bool)] if n % 2 == 0 else np.zeros(len(v), bool) for n, v in enumerate(dig)])
    dig, ds, dn, lay, ls, ln, dd, ld, lw = (np.concatenate(v) for v in (dig, ds, dn, lay, ls, ln, dd, ld, lw))
    r = max(wide + thick + side, 0.2)
    i, j = _pairs(dig, lay, r)
    behind = np.hypot(*(spans[0][1].slot[0] - spans[0][1].cables[0]))
    apart = max(4.0 * r, 2.0 * r + behind)
    ok = ((ln[j] < dn[i]) | ((ln[j] == dn[i]) & (ds[i] - ls[j] > apart)))
    i, j = i[ok], j[ok]
    # every cable where it lies, not only their middle
    off = np.full(len(i), np.inf)
    for y, t in cables:
        off = np.minimum(off, np.hypot(dig[i, 0] - lay[j, 0] + y * np.sin(lw[j]), dig[i, 1] - lay[j, 1] - y * np.cos(lw[j])) - t)
    ok = off < wide
    i, j, off = i[ok], j[ok], off[ok]
    if not len(i):
        return []
    out, o = [], np.argsort(ds[i], kind="stable")
    i, j, off = i[o], j[o], off[o]
    # a new place where the digging or the laid cable jumps on
    cut = np.r_[0, np.flatnonzero((np.diff(ds[i]) > 3.0) | (np.abs(np.diff(ls[j])) > 10.0 * r)) + 1, len(i)]
    for a, b in zip(cut[:-1], cut[1:]):
        down = np.flatnonzero(pit[i[a:b]])                  # where the tool goes into the ground
        k = a + (int(down[np.argmin(off[a + down])]) if len(down) else int(np.argmin(off[a:b])))
        s, older = float(ds[i[k]]), float(ls[j[k]])
        if any(abs(f.s - s) < 5.0 and abs(f.by - older) < 10.0 * r for f in out):
            continue
        where = "comes down on" if len(down) else "digs through"
        fine = bool((dd[i[a:b]] < ld[j[a:b]] - 2.0 * thick - 0.1).all())     # the slot ends above the cables
        out.append(Finding("crosses", "own cables", float(ds[i[a]]), float(ds[i[b - 1]]), s,
                           f"At {ut.about(s)} the tool {'digs over' if fine else where} the cables it laid at {ut.about(older)}"
                           + (f", {ut.m(ld[j[k]] - dd[i[k]])} above them." if fine else ". Move the return line clear of the earlier cables."),
                           tuple(map(float, dig[i[k]])), by=older, fault=not fine))
    return out


# ---------------------------------------------------------------------------------------------------------
# the shortest way that bends no tighter than r
# ---------------------------------------------------------------------------------------------------------

_WORDS = ("LSL", "RSR", "LSR", "RSL", "RLR", "LRL")


def _mod(a):
    a = np.mod(a, 2.0 * math.pi)
    return np.where(a > 2.0 * math.pi - 1e-7, 0.0, a)


def _shortest(p, h, q, g, r: float):
    """The shortest way from the places p looking h to the places q looking g with no bend tighter than r (Dubins):
    (which of ``_WORDS``, its three pieces (…, 3) in units of r). All arrays go together."""
    d = np.asarray(q, float) - np.asarray(p, float)
    D_, th = np.hypot(d[..., 0], d[..., 1]) / r, np.arctan2(d[..., 1], d[..., 0])
    a, b = _mod(h - th), _mod(g - th)
    sa, sb, ca, cb, cab = np.sin(a), np.sin(b), np.cos(a), np.cos(b), np.cos(a - b)
    parts = []
    for way in _WORDS:
        if way in ("LSL", "RSR"):
            m = 1.0 if way == "LSL" else -1.0
            pp = 2.0 + D_ * D_ - 2.0 * cab + m * 2.0 * D_ * (sa - sb)
            u = np.arctan2(m * (cb - ca), D_ + m * (sa - sb))
            t, v = _mod(m * (u - a)), _mod(m * (b - u))
            mid, bad = np.sqrt(np.maximum(pp, 0.0)), pp < -1e-9
        elif way in ("LSR", "RSL"):
            m = 1.0 if way == "LSR" else -1.0
            pp = -2.0 + D_ * D_ + 2.0 * cab + m * 2.0 * D_ * (sa + sb)
            mid, bad = np.sqrt(np.maximum(pp, 0.0)), pp < -1e-9
            u = np.arctan2(-m * (ca + cb), D_ + m * (sa + sb)) - np.arctan2(-m * 2.0, mid)
            t, v = _mod(m * (u - a)), _mod(m * (u - b))
        else:
            m = 1.0 if way == "RLR" else -1.0
            c = (6.0 - D_ * D_ + 2.0 * cab + m * 2.0 * D_ * (sa - sb)) / 8.0
            bad = np.abs(c) > 1.0
            mid = _mod(2.0 * math.pi - np.arccos(np.clip(c, -1.0, 1.0)))
            t = _mod(m * a - np.arctan2(ca - cb, D_ - m * (sa - sb)) * (1.0 if m > 0 else 1.0) + 0.5 * mid)
            v = _mod(m * (a - b) - t + mid)
        x = np.stack(np.broadcast_arrays(t, mid, v), axis=-1)
        parts.append(np.where(np.asarray(bad)[..., None], np.inf, x))
    parts = np.stack(parts)
    k = np.argmin(parts.sum(axis=-1), axis=0)
    return k, np.take_along_axis(parts, k[None, ..., None], axis=0)[0]


def _drawn(p, h, k, part, r: float, step: float):
    """The way as places with their directions: corners of its pieces and a place every ``step`` radians in its bends."""
    out, x, y = [], float(p[0]), float(p[1])
    for w, ell in zip(_WORDS[int(k)], part):
        if ell < 1e-6:
            continue
        n = max(int(math.ceil(ell / step - 1e-9)), 1) if w != "S" else 1
        turn = {"L": 1.0, "R": -1.0, "S": 0.0}[w]
        x0, y0, h0 = x, y, h
        for i in range(1, n + 1):
            e = ell * i / n
            if turn:
                x = x0 + turn * r * (math.sin(h0 + turn * e) - math.sin(h0))
                y = y0 - turn * r * (math.cos(h0 + turn * e) - math.cos(h0))
                h = h0 + turn * e
            else:
                x, y = x0 + r * e * math.cos(h0), y0 + r * e * math.sin(h0)
            out.append((x, y, h))
    return out


def _through(places, headings, r: float):
    """The shortest way through ``places`` with no bend tighter than r; ``headings`` = the direction there, None = free. Returns (points
    after the first, length, turned in all, the largest turn in one bend), and which of the points are the places."""
    ask = [np.array([h]) if h is not None else np.linspace(-math.pi, math.pi, 72, endpoint=False) for h in headings]
    P = np.asarray(places, float)
    for turn in range(3):
        cost, back = [np.zeros(len(ask[0]))], []
        for i in range(len(P) - 1):
            a, b = np.meshgrid(ask[i], ask[i + 1], indexing="ij")
            k, part = _shortest(np.broadcast_to(P[i], (*a.shape, 2)), a, np.broadcast_to(P[i + 1], (*a.shape, 2)), b, r)
            bent = part[..., 0] + part[..., 2] + np.where(k >= 4, part[..., 1], 0.0)
            c = cost[-1][:, None] + r * part.sum(axis=-1) + 0.15 * r * bent
            back.append(np.argmin(c, axis=0))
            cost.append(c.min(axis=0))
        j = int(np.argmin(cost[-1]))
        pick = [j]
        for b in back[::-1]:
            pick.append(int(b[pick[-1]]))
        best = [float(v[i]) for v, i in zip(ask, pick[::-1])]
        if turn < 2:
            wide = math.radians(5.0 if turn == 0 else 0.6)
            ask = [np.array([h]) if h is not None else v + np.linspace(-wide, wide, 21) for h, v in zip(headings, best)]
    pts, at, length, turned, most = [], [], 0.0, 0.0, 0.0
    h = best[0]
    for i in range(len(P) - 1):
        k, part = _shortest(P[i], np.float64(h), P[i + 1], np.float64(best[i + 1]), r)
        w = _WORDS[int(k)]
        bends = [float(e) for q, e in zip(w, part) if q != "S"]
        length += r * float(part.sum())
        turned += sum(bends)
        most = max(most, *bends)
        got = _drawn(P[i], h, k, part, r, 0.02)
        if got:
            got[-1] = (*map(float, P[i + 1]), got[-1][2])
            pts += got
        at.append(len(pts) - 1)
        h = best[i + 1]
    return pts, at, length, turned, most, best


# ---------------------------------------------------------------------------------------------------------
# the whole line
# ---------------------------------------------------------------------------------------------------------

def _turn_at(run: Run, j: int):
    """The headings before and after a turn on the spot: row j and the next one (the short way round)."""
    a = float(run.heading[j])
    return a, a + float(D.wrap(run.heading[min(j + 1, len(run.s) - 1)] - a))


def _gaps(run: Run, spans, cache) -> list:
    out = []
    bend = max((c.bend for c in run.machine.cables), default=0.0)
    for ((_a, b), p), ((c, _d), q) in zip(spans[:-1], spans[1:]):
        s0, s1 = float(p.s[-1]), float(q.s[0])
        turn = sum(float(D.wrap(run.heading[j + 1] - run.heading[j])) for j in range(b - 1, c)
                   if j + 1 < len(run.s) and run.leg[j + 1] != run.leg[j])
        e0 = np.array([math.cos(run.way[b - 1]), math.sin(run.way[b - 1])])
        e1 = np.array([math.cos(run.way[c]), math.sin(run.way[c])])
        left = float((run.xy[b - 1] - p.slot[-1]) @ e0)     # from where the slot ends to the machine's turning point
        come = float((q.pit[0] - run.xy[c]) @ e1)           # from there to the new hole
        slot = max(left, 0.0) + max(come, 0.0) if s1 - s0 < 1e-6 else max(s1 - s0 + left + come, 0.0)
        if np.hypot(*(q.cables[0] - p.cables[-1])) < 1e-6 and abs(turn) < 1e-6:
            cable = 0.0
        else:
            r = max(bend, 0.01)
            _k, part = _shortest(p.cables[-1], np.float64(run.way[b - 1]), q.cables[0], np.float64(run.way[c]), r)
            cable = max(r * float(part.sum()), s1 - s0)
        turned = f", the machine turns {ut.deg(abs(math.degrees(turn)))} to the {'left' if turn > 0 else 'right'} on the spot" if abs(turn) > 1e-4 else ""
        up = f"At {ut.about(s0)} the tool comes up" if s1 - s0 < 1e-6 else f"From {ut.about(s0)} to {ut.about(s1)} the tool is up"
        start = s0 - (max(left, 0.0) if s1 - s0 < 1e-6 else left)
        end = start + slot
        where = f" from {ut.m(start)} to {ut.m(end)}" if slot > 0 else ""
        out.append(Gap(s0, s1, slot, cable, turn, f"{up}{turned}: {ut.m(slot)} of slot are missing{where}, and at least {ut.m(cable)} of "
                       f"{'cable' if len(run.machine.cables) < 2 else 'every cable'} lie open.", start, end))
    return out


def _check(run: Run, cache):
    """(its stretches with the tool down, what is too tight for the tool, the cables and the machine)."""
    spans, found = [], []
    for a, b in _span_rows(run):
        sp, f = _in_slot(run, a, b, cache)
        spans.append(((a, b), sp))
        found += f
    return spans, found + _cables_and_machine(run, spans, cache)


def work_out(route: Route, machine: Machine, things=(), _tight_only=False) -> Run:
    """The whole line, checked. ``RunError`` = refused, in words."""
    run = _laid(route, machine)
    cache: dict = {}
    spans, found = _check(run, cache)
    seen = set()
    for q in route.sections:                                # what is wrong with the tool at this depth on any line
        if q.depth > 0.0 and q.start < run.length and round(q.depth, 6) not in seen:
            seen.add(round(q.depth, 6))
            for text in problems(machine, q.depth, route.backwards):
                xy, _h = run.place(q.start)
                found.append(Finding("undug", "tool", q.start, run.length, q.start, text, xy))
    run.spans = [sp for _r, sp in spans]
    run.gaps = _gaps(run, spans, cache)
    if not _tight_only:
        things = list(things or ())
        found += _swings(run, things) + _digs(run, spans, things) + _crosses(run, spans)
    run.findings = sorted(found, key=lambda f: (f.s0, not f.fault))
    return run


# ---------------------------------------------------------------------------------------------------------
# mending
# ---------------------------------------------------------------------------------------------------------

@dataclass
class Mended:
    """``route`` = the new line, ``run`` = it worked out, ``done`` = what was changed and ``left`` = what could not be, in words."""
    route: Route
    run: Run
    done: list = field(default_factory=list)
    left: list = field(default_factory=list)


def _carried(old: Run, new: Route, machine: Machine) -> Route:
    """The sections at the same places on the new line."""
    if len(old.route.sections) < 2:
        return replace(new, sections=old.route.sections)
    lie = _laid(replace(new, sections=[old.route.sections[0]]), machine)
    out, low = [old.route.sections[0]], 0.0
    for q in old.route.sections[1:]:
        if q.start >= old.length:
            out.append(replace(q, start=max(q.start - old.length + lie.length, low)))
            continue
        p = np.array(old.place(q.start)[0])
        off = np.hypot(*(lie.xy - p).T) + 0.2 * np.abs(lie.s - q.start * lie.length / old.length)    # (a line that crosses itself)
        off[lie.s < low] = np.inf
        low = float(lie.s[int(np.argmin(off))])
        out.append(replace(q, start=low))
    return replace(new, sections=out)


# how much wider than needed a bend is drawn, and how far apart its points lie (as a share of its radius): where an arc begins the curve through
# the points bends a little tighter than the arc, over a length that gets shorter with the points
_TRIES = ((1.04, 0.05), (1.07, 0.04), (1.1, 0.04), (1.14, 0.04), (1.19, 0.04), (1.25, 0.04))
_OLD = 0.15                     # the same share for the bends of the line that stay


def _rounded(run: Run, f: Finding, need: float, keep: bool, most: float, n: int, room, cache):
    """As ``_bent``, drawn finer and a little wider until the Drive's own curve bends no tighter than ``need`` there; ``n`` = how often it was tried
    before. What cannot be is refused before anything is changed. Its last value, when it fits: the new line laid out."""
    for wider, fine in _TRIES[n - 1:]:
        new, _beside, since, till = out = _bent(run, f, need * wider, keep, most, fine, room)
        if isinstance(new, str):
            return out
        lie = _laid(_carried(run, new, run.machine), run.machine)
        till += lie.length - run.length
        rows = np.flatnonzero((lie.s >= since - 30.0) & (lie.s <= till + 30.0))
        cut = slice(int(rows[0]), int(rows[-1]) + 1)
        near = replace(lie, **{q: getattr(lie, q)[cut] for q in ("s", "xy", "way", "bend", "depth", "gives", "leg", "section")})
        # in the new bend, and beside it where the old line did not bend that much
        still = [q for q in _check(near, cache)[1] if q.tight and q.kind != "machine" and since - 15.0 < q.s < till + 15.0]
        beside = [q.s for q in still]
        was = [v if v < since else v - lie.length + run.length for v in beside if not since < v < till]
        if len(was) == len(beside) and all(np.abs(run.bend[np.abs(run.s - v) < 2.0]).max(initial=0.0) * need > 1.0 for v in was):
            return *out, lie
        # the wider bend may reach to where the tool goes deeper and needs more
        need = max([need, *(q.needs for q in still if q.kind == "tool" and since < q.s < till and math.isfinite(q.needs))])
    return "it stays too tight there", None, 0.0, 0.0


def _bent(run: Run, f: Finding, r: float, keep: bool, most: float, fine: float, room):
    """The route with the bend at ``f`` no tighter than r, or a sentence why not; how far beside the old line it lies; from where to where it is another line. ``room`` = from where to where (m) it may be changed. ``fine`` = how
    far apart its new points lie, as a share of r."""
    route = run.route
    leg = int(run.leg[int(np.argmin(np.hypot(*(run.xy - f.at).T) + np.abs(run.s - f.s)))])
    i0, i1 = route.legs()[leg]
    rows = np.flatnonzero(run.leg == leg)
    s, bend = run.s[rows], np.abs(run.bend[rows])
    lo, hi = float(s[0]), float(s[-1])
    a, b = _stretch(run, rows, f, r)
    ps = run.point_s.copy()
    ps[i0] = lo                                             # (a mark belongs to two legs)
    grow = 0.02 * r
    while True:
        sa, sb = max(a - grow, lo, min(room[0], a)), min(b + grow, hi, max(room[1], b))
        ends = sa <= lo + 1e-9, sb >= hi - 1e-9
        mid = [i for i in range(i0 + 1, i1) if keep and route.own[i] and sa + 1e-3 < ps[i] < sb - 1e-3]
        pa, pb = (np.array([np.interp(v, s, run.xy[rows, 0]), np.interp(v, s, run.xy[rows, 1])]) for v in (sa, sb))
        ha, hb = (None if e else float(np.interp(v, s, run.way[rows])) for v, e in zip((sa, sb), ends))
        pts, at, length, turned, one, best = _through([pa, *route.points[mid], pb], [ha, *[None] * len(mid), hb], r)
        w = (s >= sa) & (s <= sb)
        was = float(np.trapezoid(bend[w], s[w])) if w.sum() > 1 else 0.0
        good = (turned <= 3.0 * was + 0.2 and length <= 1.15 * (sb - sa) + 0.02 * r) if mid \
            else (turned <= was + 0.05 and length <= (sb - sa) + 0.02 * r)
        if good and one < 1.1 * math.pi:
            break
        if (ends[0] or sa <= room[0]) and (ends[1] or sb >= room[1]) and not all(ends):
            return "the bend beside it, which stays as it is, is too near", None, sa, sb
        if all(ends):
            return "there is not enough room for it between the points" if mid or keep else "the line is too short for it there", None, sa, sb
        grow = grow * 1.12 + 0.01 * r
    new = np.array([p[:2] for p in pts])
    old = run.xy[rows][w]
    dense = np.concatenate([[pa], new])
    # (the bends between the new points: the arcs lie at most 0.5 % of r outside the chords)
    beside = float(_to_seg(old[::max(len(old) // 400, 1), None], dense[:-1], dense[1:]).min(axis=1).max()) if len(old) else 0.0
    if beside > most:
        return f"the line would lie {ut.about(beside)} beside yours", beside, sa, sb
    # the leg as it is to be: the old line, the new bend, the old line; and how much the old line bends
    kappa = np.concatenate([bend[s < sa - 1e-6], np.zeros(len(dense)), bend[s > sb + 1e-6]])
    line = np.concatenate([run.xy[rows][s < sa - 1e-6], dense, run.xy[rows][s > sb + 1e-6]])
    n0 = int((s < sa - 1e-6).sum())
    m = np.r_[0.0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    fixed = {float(np.interp(ps[i], s, np.arange(len(s)))): i for i in range(i0, i1 + 1) if ends[0] is False and ps[i] < sa - 1e-3}
    fixed = {float(np.interp(k, np.arange(n0), m[:n0])): i for k, i in fixed.items()} if n0 else {}
    fixed[0.0] = i0
    for j, i in zip(at[:-1], mid):
        fixed[float(m[n0 + 1 + j])] = i
    tail = m[-1] - hi
    for i in range(i0 + 1, i1):
        if ps[i] > sb + 1e-3:
            fixed[float(ps[i] + tail)] = i
    fixed[float(m[-1])] = i1
    P, own, num = _even(line, m, fixed, (float(m[min(n0, len(m) - 1)]), float(m[min(n0 + len(dense) - 1, len(m) - 1)])), fine, r, kappa, route)
    first, last = [tuple(p) for p in route.points[:i0]], [tuple(p) for p in route.points[i1 + 1:]]
    where = {**{i: i for i in range(i0)}, **{i: k + i0 for i, k in num.items()},
             **{i: i - i1 + i0 + len(P) - 1 for i in range(i1 + 1, len(route.points))}}
    return Route(first + P + last, route.sections, tuple(where[i] for i in route.marks), route.backwards,
                 [*route.own[:i0], *own, *route.own[i1 + 1:]]), beside, sa, sb


def _even(line, m, fixed: dict, bend, fine: float, r: float, kappa, route):
    """Points for the line (n, 2; m = metres along it, ``kappa`` = how much it bends where it is the old one) from which the Drive's curve
    draws the same line: ``fine`` x the bend's radius apart in the new bend, ``_OLD`` x in every old one, further apart away from them,
    never one span much longer than the next (the curve would draw that one straight)."""
    h, grow = fine * r, 0.6
    at = sorted(fixed)
    old = _OLD / np.maximum(kappa, 1e-6)
    k = np.searchsorted(at, m)                               # … and no wider than 1.5 x the points that are there already
    old = np.minimum(old, 1.5 * np.diff(np.r_[-1e9, at, 1e9])[k]) if len(at) > 2 else old
    old = np.minimum(np.minimum.accumulate(old - grow * m) + grow * m, np.minimum.accumulate((old + grow * m)[::-1])[::-1] - grow * m)
    P, own, num = [], [], {}
    for k, a in enumerate(at):
        i = fixed[a]
        num[i] = len(P)
        P.append(tuple(map(float, route.points[i])))
        own.append(bool(route.own[i]))
        if k + 1 == len(at):
            break
        b = at[k + 1]
        q = np.linspace(a, b, max(int((b - a) / h * 20), 50))
        wide = np.minimum(h + grow * np.maximum(np.maximum(bend[0] - q, q - bend[1]), 0.0), np.maximum(np.interp(q, m, old), 0.002 * r))
        many = np.r_[0.0, np.cumsum(0.5 * (1.0 / wide[1:] + 1.0 / wide[:-1]) * np.diff(q))]
        n = int(round(many[-1]))
        for v in np.interp(np.arange(1, n) * many[-1] / max(n, 1), many, q):
            P.append((float(np.interp(v, m, line[:, 0])), float(np.interp(v, m, line[:, 1]))))
            own.append(False)
    return P, own, num


def _stretch(run: Run, rows, f: Finding, r: float):
    """(from, to) of the whole bend tighter than r at a finding."""
    s, bend = run.s[rows], np.abs(run.bend[rows])
    a, b = max(min(f.s0, f.s), float(s[0])), min(max(f.s1, f.s), float(s[-1]))
    i, j = int(np.searchsorted(s, a)), min(int(np.searchsorted(s, b)), len(s) - 1)
    while i > 0 and bend[i - 1] * r > 1.0:
        i -= 1
    while j < len(s) - 1 and bend[j + 1] * r > 1.0:
        j += 1
    return min(a, float(s[i])), max(b, float(s[j]))


def _lifted(run: Run, f: Finding, r: float, keep: bool):
    """The route with a mark at ``f``."""
    route = run.route
    leg = int(run.leg[int(np.argmin(np.hypot(*(run.xy - f.at).T) + np.abs(run.s - f.s)))])
    i0, i1 = route.legs()[leg]
    rows = np.flatnonzero(run.leg == leg)
    s = run.s[rows]
    lo, hi = float(s[0]), float(s[-1])
    a, b = _stretch(run, rows, f, r)
    ps = run.point_s
    inside = [i for i in range(i0 + 1, i1) if a - 0.5 <= ps[i] <= b + 0.5]
    mine = [i for i in inside if route.own[i]]
    if len(inside) == 1 or (keep and mine):
        i = min(mine if keep and mine else inside, key=lambda q: abs(ps[q] - f.s))
        return replace(route, marks=(*route.marks, i))

    def pose(v):
        return np.array([np.interp(v, s, run.xy[rows, 0]), np.interp(v, s, run.xy[rows, 1])]), float(np.interp(v, s, run.way[rows]))
    while True:
        (pa, ha), (pb, hb) = pose(a), pose(b)
        turn = float(np.interp(b, s, run.way[rows]) - np.interp(a, s, run.way[rows]))
        if abs(turn) <= math.radians(150.0) or b - a < 0.5:
            break
        b = a + 0.5 * (b - a)                               # a long bend: one corner for half of it, the rest comes next
    ea, eb = np.array([math.cos(ha), math.sin(ha)]), np.array([math.cos(hb), math.sin(hb)])
    det = ea[0] * eb[1] - ea[1] * eb[0]
    corner = 0.5 * (pa + pb)
    if abs(det) > 1e-3:
        d = pb - pa
        t, u = (d[0] * eb[1] - d[1] * eb[0]) / det, (ea[0] * d[1] - ea[1] * d[0]) / det
        if t > 0.0 and u > 0.0 and t + u < 4.0 * (b - a) + 1.0:
            corner = pa + t * ea
    before = [i for i in range(len(route.points)) if i <= i0 or (i < i1 and ps[i] < a - 1e-3)]
    after = [i for i in range(len(route.points)) if i >= i1 or (i > i0 and ps[i] > b + 1e-3)]
    P, own, num = [], [], {}

    def put(p, mine_, i=None):
        P.append((float(p[0]), float(p[1])))
        own.append(bool(mine_))
        if i is not None:
            num[i] = len(P) - 1
    gone = 0.2
    for i in before:
        put(route.points[i], route.own[i], i)
    if a > max(ps[before[-1]], lo) + gone and np.hypot(*(corner - pa)) > gone:
        put(pa, False)
    put(corner, False)
    mark = len(P) - 1
    if b < (ps[after[0]] if ps[after[0]] > b else hi) - gone and np.hypot(*(corner - pb)) > gone:
        put(pb, False)
    for i in after:
        put(route.points[i], route.own[i], i)
    return Route(P, route.sections, (*(num[i] for i in route.marks), mark), route.backwards, own)


def _needed(run: Run, f: Finding, cache) -> float:
    """The radius everything takes at a place."""
    m = run.machine
    if f.kind == "tool" and math.isinf(f.needs):
        return math.inf
    r = max([m.turn_up, f.needs if math.isfinite(f.needs) else 0.0, *(c.bend + abs(c.side) for c in m.cables if c.lies_ahead)])
    w = np.flatnonzero((run.s >= f.s0 - 1.0) & (run.s <= f.s1 + 1.0))
    t, _words = _takes(run, int(w[0]), int(w[-1]) + 1, cache) if len(w) else (None, "")
    return r if t is None or math.isinf(t.radius) else max(r, t.radius)


def mend(route: Route, machine: Machine, things=(), how: str = "round", keep_points: bool = False, at: float | None = None,
         beside: float = BESIDE) -> Mended:
    """Every place that is too tight, mended: ``how`` "round" (the bend is made wider until everything fits) or "lift" (tool up, turn on
    the spot, tool down). ``keep_points``: the line still goes through every point the user set. ``at`` = only the place nearest to
    these metres. ``beside`` = m a rounded bend may lie beside the old line; more is refused and said. What it swings over is not
    mended: look at ``run.findings`` afterwards."""
    if how not in ("round", "lift"):
        raise RunError("A bend is rounded, or the tool is lifted there.")
    if how == "lift" and not machine.against:
        raise RunError("This machine cannot turn on the spot: round the bend instead.")
    if at is not None:
        at = _num(at, "The place to mend is a number of metres along the line.")
    beside = _num(beside, "How far a bend may lie beside the line is a number, 0 or more.", 0.0)
    cache: dict = {}
    first = run = work_out(route, machine, _tight_only=True)
    done, left, tightest = set(), [], []
    # the places that are too tight, as they are at the start: what is still too tight later belongs to the nearest of them
    groups = []
    for f in sorted((f for f in run.findings if f.tight), key=lambda f: f.s0):
        if groups and f.s0 <= groups[-1][1] + 1.0:
            groups[-1][1] = max(groups[-1][1], f.s1)
            tightest[-1] = min(tightest[-1], f, key=lambda q: q.radius)
        else:
            groups.append([f.s0, f.s1])
            tightest.append(f)
    if not groups:
        return Mended(route, work_out(route, machine, things), [], ["Nothing is too tight on this line."] if at is not None else [])
    lie = [run.xy[(run.s >= a - 0.3) & (run.s <= b + 0.3)][::5] for a, b in groups]
    closed = set()
    if at is not None:
        one = min(range(len(groups)), key=lambda i: max(groups[i][0] - at, at - groups[i][1], 0.0))
        closed = set(range(len(groups))) - {one}
    tried = [0] * len(groups)

    def off(f):
        return [float(np.hypot(*(p - f.at).T).min()) for p in lie]

    def belongs(f):
        d = off(f)
        g = int(np.argmin(d))
        mine = [i for i in range(len(groups)) if i not in closed and tried[i]]
        # not where it was too tight before: a bend that was mended has to do with it
        return min(mine, key=lambda i: d[i]) if g in closed and d[g] > SAME_PLACE and mine else g
    for _ in range(60):
        jobs = []
        for f in run.findings:
            if not f.tight or (g := belongs(f)) in closed:
                continue
            if jobs and f.s0 <= jobs[-1][1].s1 + 1.0:       # what lies in one bend belongs together
                q = jobs[-1][1]
                jobs[-1][1] = replace(q, s0=min(f.s0, q.s0), s1=max(f.s1, q.s1), needs=max(f.needs, q.needs),
                                      kind="tool" if "tool" in (f.kind, q.kind) else f.kind)
            else:
                jobs.append([g, f])
        if not jobs:
            break
        # from the end of the line to its start: what lies before a changed place stays where it was; what it reaches waits for the next round
        now, upto, refused, once = run, math.inf, [], set()
        stay = [f for f in run.findings if f.tight and belongs(f) in closed]
        for g, f in reversed(jobs):
            if f.s1 + 1.0 > upto:
                continue
            tried[g] += g not in once
            once.add(g)
            r, n, new, since, laid = _needed(run, f, cache), tried[g], "it stays too tight there", 0.0, ()
            if how == "lift":
                if n < 30:
                    new, since = _lifted(now, f, r, keep_points), f.s0 - 1.0
            elif math.isinf(r):
                new = "the tool can only go straight on at this depth"
            elif n <= len(_TRIES):
                room = (max((q.s1 for q in stay if q.s1 < f.s0), default=-math.inf),
                        min((q.s0 + (now.length - run.length if q.s0 > upto else 0.0) for q in stay if q.s0 > f.s1), default=math.inf))
                new, _far, since, _till, *laid = _rounded(now, f, r, keep_points, beside, n, room, cache)
            if isinstance(new, str):
                other = "" if how == "lift" else " Lift the tool and turn on the spot there, dig less deep, or move the points."
                what = "mended" if how == "lift" else f"rounded to {ut.m(r)}" if math.isfinite(r) else "rounded"
                refused.append((g, f, f"At {ut.about(f.s)} it could not be {what}: {new}.{other}"))
                continue
            done.add(g)
            now, upto = laid[0] if laid else _laid(_carried(now, new, machine), machine), since
        if now is not run:                                   # what was refused may fit now that the bends beside it are wider
            for g, _f, _w in refused:
                tried[g] = 0 if g not in done else tried[g]
            run = work_out(now.route, machine, _tight_only=True)
            continue
        closed |= {g for g, _f, _w in refused}
        left += [(f, w) for _g, f, w in refused]
    final = work_out(run.route, machine, things)
    for f in final.faults:                                  # nothing is too tight that was not before without a word
        if f.tight and min(off(f)) > SAME_PLACE and not any(math.dist(f.at, q.at) < 5.0 or q.s0 - 2.0 < f.s < q.s1 + 2.0 for q, _w in left):
            left.append((f, f"At {ut.about(f.s)} it is too tight now, and was not before: {f.words}"))
    left = [w for _f, w in sorted(left, key=lambda q: q[0].s)]
    words = []
    for f in (tightest[g] for g in sorted(done - closed) if how == "round"):
        k = int(np.hypot(*(final.xy - f.at).T).argmin())
        there = np.abs(final.s - final.s[k]) <= max(0.5 * (f.s1 - f.s0), 2.0)
        now = 1.0 / max(float(np.abs(final.bend[there]).max()), 1e-9)
        if now > f.radius:
            words.append(f"At {ut.about(f.s)} the bend is {ut.about(now)} wide now instead of {ut.m(f.radius)}; the line lies {ut.m(math.dist(final.xy[k], f.at))} beside it there.")
    if how == "lift":
        words = [g.words for g in final.gaps if abs(g.turn) > 1e-4 and not any(abs(g.s0 - q.s0) < 1e-6 for q in first.gaps)]
    if done or how == "lift":
        d = final.length - first.length
        if abs(d) > 0.05:
            words.append(f"The line is {ut.m(abs(d))} {'longer' if d > 0 else 'shorter'}.")
    return Mended(final.route, final, words, left)


# ---------------------------------------------------------------------------------------------------------
# the track speeds
# ---------------------------------------------------------------------------------------------------------

def _speed_rows(run: Run, a: int, b: int):
    """How fast it goes on the rows a … b (it stands at both ends): (m/s, seconds from a)."""
    tr = run.machine.tracks
    s, bend = run.s[a:b], run.bend[a:b]
    want = np.array([q.speed if q.speed is not None else np.inf for q in run.route.sections])[run.section[a:b]]
    v = np.minimum(want, tr.bend_speed(bend))
    acc = max(float(tr.spec.acc), 1e-3)
    w = 0.5 * v * v
    w[0] = w[-1] = 0.0
    w = np.minimum(np.minimum.accumulate(w - acc * s) + acc * s, np.minimum.accumulate((w + acc * s)[::-1])[::-1] - acc * s)
    v = np.sqrt(np.maximum(2.0 * w, 0.0))
    dt = 2.0 * np.diff(s) / np.maximum(v[1:] + v[:-1], 1e-9)
    return v, np.r_[0.0, np.cumsum(dt)]


def _turn_time(run: Run, turn: float):
    """(seconds, yaw rate at its height, seconds until it is there) of a turn on the spot."""
    tr = run.machine.tracks
    top = min(tr.spin, 2.0 * tr.spec.top / tr.gauge)
    acc = max(float(tr.spec.acc), 1e-3) / (0.5 * tr.gauge)
    top = min(top, math.sqrt(abs(turn) * acc))
    up = top / acc
    return abs(turn) / max(top, 1e-9) + up, top, up


def _stretches(run: Run) -> list:
    """What it does one after the other: ("drive", a, b), ("up" | "down", row, metres), ("turn", row, radians)."""
    cut = np.r_[0, np.flatnonzero(np.diff(run.s) <= 1e-9) + 1, len(run.s)]
    out = [("down", 0, float(run.depth[0]))] if run.depth[0] > 0.0 else []
    for i, (a, b) in enumerate(zip(cut[:-1], cut[1:])):
        out.append(("drive", int(a), int(b)))
        if run.depth[b - 1] > 0.0:
            out.append(("up", int(b - 1), float(run.depth[b - 1])))
        if b < len(run.s):
            h0, h1 = _turn_at(run, b - 1)
            if run.leg[b] != run.leg[b - 1] and abs(h1 - h0) > 1e-9:
                out.append(("turn", int(b - 1), h1 - h0))
            if run.depth[b] > 0.0:
                out.append(("down", int(b), float(run.depth[b])))
    return out


def _speeds(run: Run) -> Speeds:
    half, back = 0.5 * run.machine.tracks.gauge, -1.0 if run.route.backwards else 1.0
    rows, now = [], 0.0

    def add(t, s, left, right, what):
        nonlocal now
        t = np.asarray(t, float)
        rows.append((now + t, np.broadcast_to(s, t.shape), 60.0 * np.asarray(left, float) * np.ones(t.shape),
                     60.0 * np.asarray(right, float) * np.ones(t.shape), np.full(t.shape, what)))
        now += float(t[-1])
    for what, a, b in _stretches(run):
        if what == "drive":
            v, t = _speed_rows(run, a, b)
            r = v * run.bend[a:b]
            add(t, run.s[a:b], back * v - r * half, back * v + r * half, what)
        elif what == "turn":
            total, top, up = _turn_time(run, b)
            r = math.copysign(top, b) * np.array([0.0, 1.0, 1.0, 0.0])
            add([0.0, up, total - up, total], run.s[a], -r * half, r * half, what)
        else:
            add([0.0, b / run.machine.lifts], run.s[a], 0.0, 0.0, what)
    return Speeds(*(np.concatenate(c) for c in zip(*rows)))


def _drive(run: Run, kind: str, preset: str) -> D.Drive:
    route, back = run.route, run.route.backwards
    pieces, wait = [], 0.0
    legs = route.legs()
    for what, a, b in _stretches(run):
        if what == "drive":
            i0, i1 = legs[int(run.leg[a])]
            s0, s1 = float(run.s[a]), float(run.s[b - 1])
            ps = run.point_s[i0:i1 + 1].copy()
            ps[0] = run.s[np.flatnonzero(run.leg == run.leg[a])[0]]
            ps[-1] = run.s[np.flatnonzero(run.leg == run.leg[a])[-1]]
            whole = abs(ps[0] - s0) < 1e-6, abs(ps[-1] - s1) < 1e-6
            ends = [None if w else (math.cos(run.way[r]), math.sin(run.way[r])) for w, r in zip(whole, (a, b - 1))]
            pts, at = (route.points[i0:i1 + 1], ps) if all(whole) else _same_line(run, a, b, ends)
            v, _t = _speed_rows(run, a, b)
            # the speed's own corners: as few keys as keep v² within 1 %
            keys = _few(run.s[a:b], v * v, 0.01 * max(float((v * v).max()), 1e-9))
            k = np.stack([np.interp(run.s[a:b][keys], at, np.arange(len(at))), v[keys]], axis=1)
            k[1:-1, 1] = np.maximum(k[1:-1, 1], 1e-3)
            pieces.append(D.Piece(points=pts, start_dir=ends[0], end_dir=ends[1], reverse=back, wait=wait, speed_keys=k,
                                  extra={"run": [s0, s1]}))
            wait = 0.0
        elif what == "turn":
            total, top, up = _turn_time(run, b)
            t = np.array([0.0, up, total - up, total])
            h = math.copysign(top, b) * np.array([0.0, 0.5 * up, total - 1.5 * up, total - up])
            pieces.append(D.Piece(kind="spin", seconds=total, heading_keys=np.stack([t, h], axis=1), wait=wait))
            wait = 0.0
        else:
            wait += b / run.machine.lifts
    if wait > 0.0:
        pieces.append(D.Piece(kind="wait", seconds=wait))
    d = D.Drive(kind, preset, pieces, heading=float(run.heading[0]))
    D.check(d)
    return d


def _same_line(run: Run, a: int, b: int, ends):
    """(points, their metres) from which the Drive's curve draws a part of a leg as the whole leg was drawn: its few points alone give another line."""
    s, xy = run.s[a:b], run.xy[a:b]
    length = float(s[-1] - s[0])
    for apart in (16.0, 8.0, 4.0, 2.0, 1.0, 0.5, 0.0):
        n = max(int(math.ceil(length / apart)), 1) + 1 if apart else len(s)
        k = np.unique(np.linspace(0, len(s) - 1, min(n, len(s))).round().astype(int))
        try:
            c = D.Curve(xy[k], *ends)
        except ValueError:
            continue
        if np.hypot(*(c.point((s - s[0]) * c.length / max(length, 1e-9)) - xy).T).max() < 0.005:
            break
    return xy[k], s[k]


def _few(x, y, tol: float) -> np.ndarray:
    """Which rows keep the line x, y within ``tol`` (its ends always)."""
    keep, stack = {0, len(x) - 1}, [(0, len(x) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        off = np.abs(y[a:b + 1] - np.interp(x[a:b + 1], [x[a], x[b]], [y[a], y[b]]))
        i = a + int(np.argmax(off))
        if off[i - a] > tol:
            keep.add(i)
            stack += [(a, i), (i, b)]
    return np.array(sorted(keep))
