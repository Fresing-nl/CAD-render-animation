"""Parts that hold each other in a ring, in 3D: swashplates, platforms on cylinders, delta robots, steering (task 0857d).
No Blender. (Flat mechanisms with one input are ``linkages.py``.)

The machine is a tree of ordinary **joints** (turn, slide, stacked on each other), all 0 in the CAD pose. What the tree
does not know is a **tie**: a rod with a ball at both ends, a ball, a pin, a slot. The values of some joints are **given**
(sliders, poses, steps, motors); those marked ``free`` are **worked out** so that every tie stays closed.

    lp = Loops([Joint("Crank", "turn", "", (0, 0, 0), (1, 0, 0)),
                Joint("Rocker", "turn", "", (.2, .2, 0), (0, 0, 1), free=True)],
               [Rod("Link", "Crank", (0, 0, .1), "Rocker", (.1, .43, 0))])
    lp.solve({"Crank": 0.5})            -> {name: value} of everything; ``Unreachable`` keeps the last good place
    lp.film({"Crank": [...]}).at(500)   -> the same for one frame of an animation, whichever frame was asked before

Lengths are metres, angles radians, points and directions as drawn in the CAD pose. The hand-over note with every call:
``tasks/0857/LOOPS-API.md``.

How it is solved
----------------
The ties are split into the smallest groups that can be worked out one after another (``_groups``: on a swashplate every
pitch link with its blade is a group of one). A group is closed by Newton's method, starting from the moment before.

**It never jumps to another way of assembling.** The way to the values asked for is walked in steps, and a step counts only
when (1) Newton's second correction is much smaller than its first, (2) the group's matrix has changed by less than
``CHANGE`` of itself (a function whose slope changes by less than itself takes every value only once, so there is one
answer within the step, and it is the one that continues the motion), (3) the group is not closer than ``DEAD`` to a dead
point, where two ways of assembling meet, and (4) nothing in the group has moved by more than ``STRIDE`` of its distance to that
dead point: the matrices at both ends look alike when a step goes right over one. Otherwise the step is halved. When no step is small enough the walk ends there,
and what is in the way is said in words (``_refuse``): a rod that is too short or too long and by how much, a worked-out
joint at its limit, or a dead point."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

TURN_STEP = math.radians(10.0)    # the largest step of a given turn ...
SLIDE_STEP = 0.05                 # ... and of a given slide or length, as a share of the mechanism's size
MIN_STEP = 1e-4                   # a step this share of the largest one still fails: the end of the way (0.001 degree)
DEAD = 0.02                       # the sine of the angle at which a tie still holds: 1.1 degrees before a dead point
CHANGE = 0.6                      # how much a group's matrix may change in one step (1 = two answers become possible)
STRIDE = 0.5                      # how far a step may go, as a share of the distance to the nearest dead point
SHRINK = 0.3                      # Newton's second correction against its first
TOL, TOL_MAX = 1e-11, 1e-9        # closed: this share of the size, never more than this many metres
FARTHEST = 5000                   # steps in one go: 139 turns; asked for more, it is said
SEEN = 1e-6                       # metres: a gap smaller than this is no gap (0.001 mm)
_FIT = "\0fit"                    # the hidden given value that closes a drawing which does not quite close: 1 -> 0


class SetupError(ValueError):
    """The joints and ties do not make a mechanism. ``why``: "names", "loose", "too much", "dead", "open" or "far";
    ``names``: the joints or ties it is about."""

    def __init__(self, text, why="names", names=()):
        super().__init__(text)
        self.why, self.names = why, list(names)


class Unreachable(Exception):
    """The values asked for cannot be reached. ``why``: "short" / "long" (a rod, by ``missing`` metres), "open" (a ball, pin
    or slot stays ``missing`` metres open), "limit" (a worked-out joint, ``missing`` metres or radians past its limit) or
    "dead" (a dead point on the way). ``name``: the tie or joint; ``share``: how far of the way it came, 0 ... 1;
    ``values``: the last good place."""

    def __init__(self, text, why, name, missing, share, values):
        super().__init__(text)
        self.why, self.name, self.missing, self.share, self.values = why, name, missing, share, values


class MustWalk(Exception):
    """``Film.jump``: the frames before this one decide the answer; ask ``Film.at``, which works them out. ``frames``: how
    many."""

    def __init__(self, text, frames):
        super().__init__(text)
        self.frames = frames


@dataclass(frozen=True)
class Joint:
    """``o``: a point on the axis (a slide: any point), ``d``: the axis. ``on``: the joint it rides on, "" = the base.
    ``lo`` / ``hi`` are looked at for a worked-out joint only."""
    name: str
    kind: str                     # "turn" | "slide"
    on: str
    o: tuple
    d: tuple
    free: bool = False
    lo: float = -math.inf
    hi: float = math.inf


@dataclass(frozen=True)
class Rod:
    """Two points (``pa`` of the part ``a``, ``pb`` of ``b``) a length apart. ``length``: None = as drawn.
    ``reach``: "fixed" = a rod; "given" = a cylinder whose stroke you give, "free" = one whose stroke is worked out: the
    value named after the rod, in metres, 0 = ``length``; ``lo`` / ``hi`` = the stroke a "free" one has."""
    name: str
    a: str
    pa: tuple
    b: str
    pb: tuple
    length: float | None = None
    reach: str = "fixed"
    lo: float = -math.inf
    hi: float = math.inf


@dataclass(frozen=True)
class Ball:
    """The point ``pa`` of ``a`` and ``pb`` of ``b`` are one point (``pb`` None = the same as drawn)."""
    name: str
    a: str
    pa: tuple
    b: str
    pb: tuple | None = None


@dataclass(frozen=True)
class OnLine:
    """The point ``pa`` of ``a`` stays on the line through ``pb`` along ``d`` of ``b``: a ball in a tube, a pin in a track –
    and the **pin of a flat ring** (``d`` = along the pin: a ball would hold a third way that nothing needs)."""
    name: str
    a: str
    pa: tuple
    b: str
    d: tuple
    pb: tuple | None = None


@dataclass(frozen=True)
class OnPlane:
    """The point ``pa`` of ``a`` stays in the plane through ``pb`` square to ``normal`` of ``b``: a pin in a slot."""
    name: str
    a: str
    pa: tuple
    b: str
    normal: tuple
    pb: tuple | None = None


# ---------------------------------------------------------------------------
# small vectors: plain numbers (NumPy costs 1 - 20 microseconds a call on three numbers)
# ---------------------------------------------------------------------------
# A place is 12 numbers: the turn R row by row, then the shift t; a point x is now at R x + t.

STILL = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _at(M, p):
    x, y, z = p
    return (M[0] * x + M[1] * y + M[2] * z + M[9], M[3] * x + M[4] * y + M[5] * z + M[10],
            M[6] * x + M[7] * y + M[8] * z + M[11])


def _dir(M, d):
    x, y, z = d
    return (M[0] * x + M[1] * y + M[2] * z, M[3] * x + M[4] * y + M[5] * z, M[6] * x + M[7] * y + M[8] * z)


def _turned(M, d, o, v):
    """(the place of what turns by v about (o, d) on M, where o is now)."""
    x, y, z = d
    c, s = math.cos(v), math.sin(v)
    k = 1.0 - c
    a, b, e = c + x * x * k, x * y * k - z * s, x * z * k + y * s
    f, g, h = y * x * k + z * s, c + y * y * k, y * z * k - x * s
    p, q, r = z * x * k - y * s, z * y * k + x * s, c + z * z * k
    m0, m1, m2, m3, m4, m5, m6, m7, m8 = M[:9]
    n0, n1, n2 = m0 * a + m1 * f + m2 * p, m0 * b + m1 * g + m2 * q, m0 * e + m1 * h + m2 * r
    n3, n4, n5 = m3 * a + m4 * f + m5 * p, m3 * b + m4 * g + m5 * q, m3 * e + m4 * h + m5 * r
    n6, n7, n8 = m6 * a + m7 * f + m8 * p, m6 * b + m7 * g + m8 * q, m6 * e + m7 * h + m8 * r
    w = _at(M, o)
    x, y, z = o
    return (n0, n1, n2, n3, n4, n5, n6, n7, n8, w[0] - n0 * x - n1 * y - n2 * z, w[1] - n3 * x - n4 * y - n5 * z,
            w[2] - n6 * x - n7 * y - n8 * z), w


def _number(x, what):
    try:
        x = float(x)
    except (TypeError, ValueError, OverflowError):
        x = math.nan
    if math.isnan(x):
        raise SetupError(f"{what} is not a number")
    return x


def _numbers(p, what):
    try:
        q = tuple(float(c) for c in p)
    except (TypeError, ValueError):
        q = ()
    if len(q) != 3 or not all(abs(c) < 1e12 for c in q):
        raise SetupError(f"{what} is not a point: {p!r}")
    return q


def _unit(d, what):
    d = _numbers(d, what)
    n = max(abs(c) for c in d)
    if n == 0.0:
        raise SetupError(f"{what} has no direction")
    d = tuple(c / n for c in d)
    n = math.sqrt(_dot(d, d))
    return tuple(c / n for c in d)


def _sides(d):
    """Two directions square to d and to each other."""
    k = min(range(3), key=lambda i: abs(d[i]))
    u = _unit(_cross(tuple(1.0 if i == k else 0.0 for i in range(3)), d), "")
    return u, _cross(d, u)


def _list(names, most=3):
    names = [f"'{n}'" for n in names]
    if len(names) > most:
        names[most - 1:] = [f"{len(names) - most + 1} more"]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def millimetres(m):
    """0.0124 -> "12.4 mm" (more digits for less than a tenth)."""
    m = abs(m) * 1000.0
    return f"{m:.1f} mm" if m >= 0.1 else f"{m:.3f} mm"


# ---------------------------------------------------------------------------
# the mechanism
# ---------------------------------------------------------------------------

@dataclass
class _Tie:
    """A tie made ready: ``E`` = the directions (of b) in which it holds, None = a rod."""
    name: str
    a: str
    b: str
    pa: tuple
    pb: tuple
    n: int
    E: tuple | None = None
    gap: tuple = ()               # how far it is open as drawn, along E (a rod: drawn - wanted length)
    length: float = 0.0
    own: str = ""                 # the value that makes it longer
    cols: list = field(default_factory=list)      # (column in its group, joint, is a slide, on the side of a: 1, b: -1)
    own_col: int = -1


@dataclass
class _Group:
    free: list
    ties: list
    put: list                     # the joints whose place hangs on this group and that its ties need, in order
    before: list                  # the joints to place before it (they hang on given joints and earlier groups only)
    turns: list                   # per value: does it turn?
    size: float                   # how big it is: its ties and the axes of its values
    tol: float                    # metres: closed
    scale: list                   # what a correction is measured against: 1 for a turn, the size for a slide
    moves: list                   # (name, does it turn): every other value that changes one of its ties
    rod: float                    # its shortest rod


@dataclass
class _Now:
    """A closed place: every value, where every part is, and each group's matrix with its inverse."""
    v: dict
    P: dict
    A: list
    inv: list
    arm: list
    good: list                    # per group: 1 / size of the inverse: the sine of the angle it holds at


class Loops:
    def __init__(self, joints, ties):
        """``SetupError`` in words: a name that is not there, something nothing holds, too much that holds, a drawing at a dead
        point, a drawing that cannot be closed."""
        self.joints = {}
        for j in joints:
            if not j.name or j.name in self.joints:
                raise SetupError(f"Two joints are called '{j.name}'" if j.name else "A joint has no name", names=[j.name])
            if j.kind not in ("turn", "slide"):
                raise SetupError(f"'{j.name}' is a '{j.kind}': a joint turns or slides", names=[j.name])
            self.joints[j.name] = j
        ties = list(ties)
        self._rods = {t.name: t for t in ties if isinstance(t, Rod)}
        self.order = self._stacked()
        self._prepare(ties)
        self.given = [n for n in self.order if not self.joints[n].free] + \
            [t.name for t in ties if isinstance(t, Rod) and t.reach == "given"]
        self.free = [n for n in self.order if self.joints[n].free] + \
            [t.name for t in ties if isinstance(t, Rod) and t.reach == "free"]
        self._limits = {n: (o.lo, o.hi) for n in self.free for o in [self.joints.get(n) or self._rods[n]]
                        if o.lo != -math.inf or o.hi != math.inf}
        for n, (lo, hi) in self._limits.items():
            lo, hi = self._limits[n] = _number(lo, f"A limit of '{n}'"), _number(hi, f"A limit of '{n}'")
            if not lo <= 0.0 <= hi:
                raise SetupError(f"'{n}' is outside its limits as drawn", "open", [n])
        self._groups()
        self._start = self._drawn()
        self._now = self._start

    # -- set-up ----------------------------------------------------------------------------------------------------------
    def _stacked(self):
        """The joints, each after the one it rides on (in the order they came where that leaves a choice)."""
        self._chain, order, left = {"": ()}, [], list(self.joints)
        while left:
            ready = [n for n in left if self.joints[n].on in self._chain]
            if not ready:
                n = left[0]
                on = self.joints[n].on
                raise SetupError(f"'{n}' rides on '{on}', " + ("which rides on it: a circle" if on in self.joints else
                                                                "which is not there"), names=[n])
            for n in ready:
                self._chain[n] = self._chain[self.joints[n].on] + (n,)
                order.append(n)
                left.remove(n)
        return order

    def _prepare(self, ties):
        seen = set(self.joints)
        raw = []
        for t in ties:
            if not t.name or t.name in seen:
                raise SetupError(f"Two things are called '{t.name}'" if t.name else "A rod or ball has no name", names=[t.name])
            seen.add(t.name)
            for p in (t.a, t.b):
                if p not in self._chain:
                    raise SetupError(f"'{t.name}' is fixed to '{p}', which is not there", names=[t.name])
            if t.a == t.b:
                raise SetupError(f"'{t.name}' has both ends on the same part", names=[t.name])
            pa = _numbers(t.pa, f"An end of '{t.name}'")
            raw.append((t, pa, pa if t.pb is None else _numbers(t.pb, f"An end of '{t.name}'")))
        # Every sum is done round the middle of the ties: a machine drawn a kilometre from the origin loses nothing.
        pts = np.array([p for _t, a, b in raw for p in (a, b)] or [(0.0, 0.0, 0.0)])
        lo, hi = pts.min(0), pts.max(0)
        self._mid = mid = tuple(float(c) for c in lo + (hi - lo) / 2.0)
        self._o, self._d = {}, {}
        far = {True: 0.0, False: 0.0}
        for n in self.order:
            j = self.joints[n]
            d = self._d[n] = _unit(j.d, f"The axis of '{n}'")
            o = _sub(_numbers(j.o, f"The axis of '{n}'"), mid)
            k = _dot(o, d)                                     # the point of the axis nearest to the middle
            o = self._o[n] = tuple(o[i] - k * d[i] for i in range(3))
            far[j.free] = max(far[j.free], math.sqrt(_dot(o, o)))
        # How big it is: the ties and the axes of what they work out (a ring closed by one pin has only its axes).
        self.size = max(float(np.linalg.norm(hi - lo)), far[True]) or far[False] or 1.0
        self._far = max(self.size, far[False])
        self._ties = []
        for t, pa, pb in raw:
            pa, pb = _sub(pa, mid), _sub(pb, mid)
            e = _sub(pa, pb)
            if isinstance(t, Rod):
                drawn = math.sqrt(_dot(e, e))
                L = drawn if t.length is None else _number(t.length, f"The length of '{t.name}'")
                if t.reach not in ("fixed", "given", "free"):
                    raise SetupError(f"'{t.name}': reach is fixed, given or free, not '{t.reach}'", names=[t.name])
                if not (math.isfinite(L) and L > 1e-9 * self.size and drawn > 1e-9 * self.size):
                    raise SetupError(f"'{t.name}' has no length: make it a ball", names=[t.name])
                k = _Tie(t.name, t.a, t.b, pa, pb, 1, None, (drawn - L,), L, "" if t.reach == "fixed" else t.name)
            else:
                if isinstance(t, OnPlane):
                    E = (_unit(t.normal, f"The slot of '{t.name}'"),)
                elif isinstance(t, OnLine):
                    E = _sides(_unit(t.d, f"The line of '{t.name}'"))
                else:
                    E = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
                k = _Tie(t.name, t.a, t.b, pa, pb, len(E), E, tuple(_dot(e, u) for u in E))
            self._ties.append(k)

    def _free_of(self, t):
        """The worked-out values that change a tie: joints below one of its ends only, its own length."""
        a, b = self._chain[t.a], self._chain[t.b]
        out = [n for n in a if n not in b and self.joints[n].free] + [n for n in b if n not in a and self.joints[n].free]
        return out + ([t.own] if t.own and self._rods[t.own].reach == "free" else [])

    def _groups(self):
        """Every equation gets a value of its own (a matching); values that need each other make a group."""
        rows = [i for i, t in enumerate(self._ties) for _k in range(t.n)]
        need = [self._free_of(t) for t in self._ties]
        owner = {}

        def give(r, seen):
            for n in need[rows[r]]:
                if n not in seen:
                    seen.add(n)
                    if n not in owner or give(owner[n], seen):
                        owner[n] = r
                        return True
            return False

        spare = [r for r in range(len(rows)) if not give(r, set())]
        loose = [n for n in self.free if n not in owner]
        if loose:
            raise SetupError(f"Nothing says where {_list(loose)} must be: a rod, ball or slot is missing, or move it yourself",
                             "loose", loose)
        if spare:
            ties, todo = set(), {rows[r] for r in spare}       # everything that holds the same values
            while todo:
                ties |= todo
                todo = {rows[owner[n]] for i in todo for n in need[i] if n in owner} - ties
            names = [t.name for i, t in enumerate(self._ties) if i in ties]
            flat = any(self._ties[i].n == 3 for i in ties)
            raise SetupError(f"Too much holds it: {_list(names)} would lock it. Take one away or let one more joint be worked "
                             "out" + (" (in a flat ring a ball is a pin: it holds two ways, not three)" if flat else ""),
                             "too much", names)
        tie_of = {n: rows[r] for n, r in owner.items()}
        sees = {i: {tie_of[n] for n in need[i]} for i in range(len(self._ties))}
        reach = {}
        for i in sees:
            got, todo = {i}, [i]
            while todo:
                more = sees[todo.pop()] - got
                got |= more
                todo += more
            reach[i] = got
        self._group, placed, done = [], set(), set()
        settled = set(self.order) - set(self.free)

        def hangs(of):                                         # those of these joints that can be placed now
            out = [n for n in self.order if n in of and n not in placed and all(m in settled for m in self._chain[n])]
            placed.update(out)
            return out

        for i in sorted(reach, key=lambda i: (len(reach[i]), i)):
            if i in done:
                continue
            ties = [j for j in sorted(reach[i]) if i in reach[j]]
            done.update(ties)
            free = [n for n in self.free if tie_of[n] in ties]
            ties = [self._ties[j] for j in ties]
            its = {n for t in ties for p in (t.a, t.b) for n in self._chain[p]}
            before = hangs(its)
            settled |= set(free)
            put = hangs(its)
            for t in ties:
                a, b = self._chain[t.a], self._chain[t.b]
                for c, n in enumerate(free):
                    if n == t.own:
                        t.own_col = c
                    elif (n in a) != (n in b):
                        t.cols.append((c, n, self.joints[n].kind == "slide", 1.0 if n in a else -1.0))
            turns = {n for n in free if self._turns(n)}
            pts = np.array([p for t in ties for p in (t.pa, t.pb)] + [self._o[n] for n in free if n in turns])
            size = float(np.linalg.norm(pts.max(0) - pts.min(0))) or self.size
            moves = {n for t in ties for n in set(self._chain[t.a]) ^ set(self._chain[t.b])} | {t.own for t in ties if t.own}
            self._group.append(_Group(
                free, ties, put, before, [n in turns for n in free], size,
                max(min(TOL * size, TOL_MAX), 2e-15 * self._far), [1.0 if n in turns else size for n in free],
                [(n, self._turns(n)) for n in self.given + self.free if n in moves and n not in free],
                min([t.length for t in ties if t.E is None], default=math.inf)))
        # A joint that carries both ends of every tie, or none, changes nothing: the solver leaves it at 0 (a ship may sail
        # any way), and it never holds up a jump. The others: how far a value may go in one step.
        self._stride = {}
        for g in self._group:
            for n, turn in g.moves:
                self._stride[n] = TURN_STEP if turn else min(self._stride.get(n, math.inf), SLIDE_STEP * g.size)
        self._used = [n for n in self.given if n in self._stride]
        self._moving = {n for g in self._group for n in g.free} | set(self._stride)

    def _turns(self, n):
        return n in self.joints and self.joints[n].kind == "turn"

    def _drawn(self):
        """The CAD pose, closed. A drawing that does not quite close (a ball 0.02 mm beside its socket, a rod of another length)
        is closed on the way, as any other motion is walked."""
        v = {n: 0.0 for n in self.given + self.free}
        v[_FIT] = 1.0
        now = _Now(v, self._places(v), [], [], [], [])
        for g in self._group:
            _r, A, arm = self._system(g, v, now.P)
            inv, good = self._inverse(A, arm)
            if good < DEAD:
                self._refuse_drawn(g, v)
            now.A.append(A)
            now.inv.append(inv)
            now.arm.append(arm)
            now.good.append(good)
        self.open_as_drawn = {t.name: math.sqrt(sum(x * x for x in t.gap)) for t in self._ties}
        gap = max(self.open_as_drawn.values(), default=0.0)
        if gap <= min((g.tol for g in self._group), default=0.0):
            now.v[_FIT] = 0.0
            return now
        end, share, _why = self._walk(now, {_FIT: 0.0})
        if share < 1.0:
            v = dict(now.v)
            v[_FIT] = 0.0
            t, _s, miss = self._miss(end, v) or max(((t, 0.0, self.open_as_drawn[t.name]) for t in self._ties),
                                                    key=lambda x: x[2])
            raise SetupError(f"The drawing does not close: '{t.name}' is {millimetres(miss)} off", "open", [t.name])
        return end

    def _refuse_drawn(self, g, v):
        """Dead as drawn only, or wherever it stands? Look at it a little further on, turned at random (always the same)."""
        rng = np.random.default_rng(857)
        best, worst = 0.0, None
        for _ in range(6):
            w = {n: x if n == _FIT else x + 0.3 * float(rng.uniform(-1, 1)) * (
                1.0 if n in self.joints and self.joints[n].kind == "turn" else self.size) for n, x in v.items()}
            for n in self._rods:                               # (a length may not turn over)
                if n in w:
                    w[n] = max(w[n], -0.3 * self._rods_length(n))
            _r, A, arm = self._system(g, w, self._places(w))
            good = self._inverse(A, arm)[1]
            if good > best:
                best = good
            if worst is None:
                worst = (A, arm)
        names = [t.name for t in g.ties]
        if best > 1e-6:
            raise SetupError(f"{_list(names)} stand{'s' if len(names) == 1 else ''} at a dead point as drawn: it could go either "
                             "way from there. Draw it a little further on", "dead", names)
        A, arm = worst
        A, arm = np.atleast_2d(A), np.atleast_1d(arm)
        S = A / np.where(arm > 0.0, arm, 1.0)
        u = np.abs(np.linalg.svd(S)[2][-1])
        loose = [n for n, x in zip(g.free, u) if x > 0.3 * u.max()]
        raise SetupError(f"Nothing says where {_list(loose)} must be: moving it changes no rod, ball or slot", "loose", loose)

    def _rods_length(self, n):
        return next(t.length for t in self._ties if t.name == n)

    # -- places and equations ------------------------------------------------------------------------------------------
    def _put(self, P, n, v, all_of_them=False):
        """Place the joint n at its value in v: P[n] = where what hangs on it is; ``P[n, 0]`` = its axis now (a point, a
        direction). A joint that changes no tie stays at 0 for the solver (``all_of_them``: not)."""
        v = v[n] if all_of_them or n in self._moving else 0.0
        j = self.joints[n]
        M = P[j.on]
        d, o = self._d[n], self._o[n]
        w = _dir(M, d)
        if j.kind == "slide":
            P[n] = M[:9] + (M[9] + w[0] * v, M[10] + w[1] * v, M[11] + w[2] * v)
            P[n, 0] = (None, w)
        else:
            P[n], at = _turned(M, d, o, v)
            P[n, 0] = (at, w)

    def _places(self, v):
        P = {"": STILL}
        for n in self.order:
            self._put(P, n, v)
        return P

    def _system(self, g, v, P, real=False):
        """(how far each tie of the group is open, how that changes with each of its values, how far a value moves the ties'
        ends: its lever). A rod is open by (d² - L²) / 2L, smooth also where its ends meet; ``real``: by d - L."""
        n = len(g.free)
        r, A, arm, seen, fit = [], [], [0.0] * n, [0] * n, v[_FIT]
        for t in g.ties:
            Mb = P[t.b]
            xa, xb = _at(P[t.a], t.pa), _at(Mb, t.pb)
            e = _sub(xa, xb)
            if t.E is None:
                L = t.length + fit * t.gap[0] + (v[t.own] if t.own else 0.0)
                if L < 1e-9 * self.size:
                    L = 1e-9 * self.size
                ee = _dot(e, e)
                k = max(math.sqrt(ee), 1e-9 * self.size) if real else L
                r.append(k - L if real else (ee - L * L) / (2.0 * L))
                E = ((e[0] / k, e[1] / k, e[2] / k),)
            else:
                E = [_dir(Mb, u) for u in t.E]
                r += [_dot(u, e) - fit * x for u, x in zip(E, t.gap)]
                xb = xa                                        # what the line or plane of b carries past the point
            rows = [[0.0] * n for _u in E]
            for c, name, slide, side in t.cols:
                at, d = P[name, 0]
                m = d if slide else _cross(d, _sub(xa if side > 0 else xb, at))
                arm[c] += _dot(m, m)
                seen[c] += 1
                for row, u in zip(rows, E):
                    row[c] = side * _dot(u, m)
            if t.own_col >= 0:
                rows[0][t.own_col] = -1.0 if real else -(ee + L * L) / (2.0 * L * L)
                arm[t.own_col] += 1.0
                seen[t.own_col] += 1
            A += rows
        if n == 1:
            return r, A[0][0], math.sqrt(arm[0])
        return np.array(r), np.array(A), np.sqrt(np.array(arm) / seen)

    def _inverse(self, A, arm):
        """(the inverse with every value measured by its lever, how well the group holds: 1 = square on, 0 = a dead point)."""
        if isinstance(A, float):
            if arm < 1e-9 * self.size or A == 0.0:
                return 0.0, 0.0
            return arm / A, abs(A) / arm
        if arm.min() < 1e-9 * min(1.0, self.size):
            return None, 0.0
        try:
            inv = np.linalg.inv(A / arm)
        except np.linalg.LinAlgError:
            return None, 0.0
        x = inv.ravel()
        good = 1.0 / math.sqrt(float(x @ x))
        return (inv, good) if good > 0.0 else (None, 0.0)

    # -- moving --------------------------------------------------------------------------------------------------------------
    def _step(self, now, v, limits=True):
        """The place for the given values in ``v``, close to ``now``; or (group, why) of what is in the way."""
        new = dict(v)
        P = {"": STILL}
        out = _Now(new, P, [], [], [], [])
        for k, g in enumerate(self._group):
            for n in g.before:
                self._put(P, n, new)
            for n in g.free:
                new[n] = now.v[n]
            for n in g.put:
                self._put(P, n, new)
            one = len(g.free) == 1
            r, A, arm = self._system(g, new, P)
            first = 0.0
            for it in range(12):
                inv, good = self._inverse(A, arm)
                if good < 1e-6:
                    return k, "dead"
                if one:
                    dx = (-inv * r[0] / arm,)
                    big = abs(dx[0]) / g.scale[0]
                else:
                    dx = (-(inv @ r) / arm).tolist()
                    big = max(abs(x) / s for x, s in zip(dx, g.scale))
                if it == 0:
                    first = big
                if big > (0.5 if it == 0 else SHRINK * first + 1e-9):
                    return k, "dead"
                for n, x in zip(g.free, dx):
                    new[n] += x
                for n in g.put:
                    self._put(P, n, new)
                r, A, arm = self._system(g, new, P)
                if (abs(r[0]) if one else float(np.abs(r).max())) < g.tol:
                    break
            else:
                return k, "dead"
            inv, good = self._inverse(A, arm)
            if good < DEAD:
                return k, "dead"
            # Measured from the end that holds better: coming back from a dead point is no danger.
            if one:
                change = A / now.arm[k] * now.inv[k]
                change = abs((1.0 / change if good > now.good[k] and change else change) - 1.0)
            else:
                D = inv @ (now.A[k] / arm) if good > now.good[k] else now.inv[k] @ (A / now.arm[k])
                D.flat[::len(D) + 1] -= 1.0
                D = D.ravel()
                change = math.sqrt(float(D @ D))
            if change > CHANGE:
                return k, "dead"
            # What the ends cannot tell: the way between them. A slide turns a rod, or a lever, by its share of the length.
            short = g.rod
            for c, turn in enumerate(g.turns):
                if turn:
                    short = min(short, arm if one else arm[c])
            most = STRIDE * min(good, now.good[k])
            for n, turn in (*g.moves, *zip(g.free, g.turns)):
                if abs(new[n] - now.v[n]) > (most if turn else most * short):
                    return k, "dead"
            if limits:
                for n in g.free:
                    if n in self._limits:
                        lo, hi = self._limits[n]
                        if not lo - 1e-9 <= new[n] <= hi + 1e-9:
                            return k, "limit"
            out.A.append(A)
            out.inv.append(inv)
            out.arm.append(arm)
            out.good.append(good)
        return out

    def _walk(self, now, want, limits=True):
        """Straight from ``now`` to the given values ``want``: (the last good place, the share of the way, what was in the
        way)."""
        start = now.v
        way = [(n, start[n], float(x) - start[n], float(x)) for n, x in want.items() if float(x) != start[n]]
        far = 0.0
        for n, _a, x, _b in way:
            if n == _FIT:
                far = max(far, abs(x) * max(self.open_as_drawn.values()) / (0.2 * SLIDE_STEP * self.size))
            elif n in self._stride:
                far = max(far, abs(x) / self._stride[n])
        if not way:
            return now, 1.0, None
        most = 1.0 / max(1.0, far)
        least = MIN_STEP * most
        at, h, why = 0.0, most, None
        while at < 1.0:
            to = at + h
            if to > 1.0 - 0.5 * least:
                to = 1.0
            v = dict(now.v)
            for n, a, x, b in way:
                v[n] = b if to == 1.0 else a + x * to
            got = self._step(now, v, limits)
            if isinstance(got, tuple):
                why = got
                h = (to - at) / 2.0
                if h < least:
                    return now, at, why
                continue
            now, at = got, to
            h = min(2.0 * h, most)
        return now, 1.0, None

    def _asked(self, want):
        out = {}
        for n, x in want.items():
            if n not in self._now.v or n == _FIT:
                raise SetupError(f"There is no joint called '{n}'", names=[n])
            if n in self.free:
                raise SetupError(f"'{n}' is worked out: move another joint", names=[n])
            x = _number(x, f"The value of '{n}'")
            if math.isinf(x):
                raise SetupError(f"The value of '{n}' is endless", names=[n])
            if n in self._rods and self._rods_length(n) + x <= 1e-9 * self.size:
                raise SetupError(f"'{n}' would have no length left", names=[n])
            out[n] = x
        return out

    def solve(self, want: dict) -> dict:
        """Take the named given values from where they are now straight to ``want``; the rest follows. -> every value.
        ``Unreachable``: it stands at the last good place on the way (``values``)."""
        want = self._asked(want)
        for n, x in want.items():
            self._too_far(n, self._now.v[n], x)
        self._now = self._go(self._now, want)
        return self.values()

    def _too_far(self, n, a, b):
        if n in self._stride and abs(b - a) > FARTHEST * self._stride[n]:
            raise SetupError(f"'{n}' is asked to go too far in one go: from {a:g} to {b:g}", "far", [n])

    def _go(self, now, want):
        end, share, why = self._walk(now, want)
        if share < 1.0:
            self._now = end
            raise self._refuse(now, end, want, share, why)
        return end

    def reset(self) -> dict:
        """Back to the drawing."""
        self._now = self._start
        return self.values()

    def put(self, values: dict) -> dict:
        """Stand at values worked out before (a saved project): every one of ``values()``. ``Unreachable`` when they do not close
        (the machine has changed since): then ``reset()`` and ``solve``."""
        if set(values) != set(self._start.v) - {_FIT}:
            raise SetupError("These are not the values of this mechanism",
                             names=sorted(set(values) ^ (set(self._start.v) - {_FIT})))
        v = {n: _number(x, f"The value of '{n}'") for n, x in values.items()}
        v[_FIT] = 0.0
        tie, off, sane = "", 0.0, all(abs(x) < 1e12 for x in v.values())
        P = self._places(v) if sane else None
        for g in self._group if sane else ():                  # (a project may have rounded them to 32 bits)
            for t in g.ties:
                x = self._open(t, v, P)[1]
                if x > max(off, 1e-4 * g.size):
                    tie, off = t.name, x
        if sane and not tie:
            here = _Now(v, P, [], [], [], [])
            for g in self._group:
                _r, A, arm = self._system(g, v, P)
                inv, good = self._inverse(A, arm)
                if good < DEAD:
                    break
                here.A.append(A)
                here.inv.append(inv)
                here.arm.append(arm)
                here.good.append(good)
            else:
                got = self._step(here, v)
                if not isinstance(got, tuple):
                    self._now = got
                    return self.values()
        raise Unreachable("The saved place does not fit this machine any more" + (
            f": '{tie}' is {millimetres(off)} off" if tie else ""), "open", tie, off, 0.0, self.values())

    # -- words -------------------------------------------------------------------------------------------------------------
    def _refuse(self, now, end, want, share, why):
        """What to say, and by how much it does not fit, at the place asked for."""
        k, kind = why
        v = dict(end.v)
        v.update(want)
        values = self._out(end)
        stops = f"it stops at {math.floor(100.0 * share + 1e-9):.0f} % of the way"
        if kind == "limit":
            far, got, _w = self._walk(end, want, limits=False)
            over = {}
            for n, (lo, hi) in self._limits.items():
                x = far.v[n]
                if x > hi or x < lo:
                    over[n] = x - hi if x > hi else x - lo
            if got == 1.0 and over:
                n = max(over, key=lambda n: abs(over[n]))
                x = over[n]
                if n in self.joints and self.joints[n].kind == "turn":
                    text = f"'{n}' would have to turn {math.degrees(abs(x)):.1f}° past its limit: {stops}"
                elif n in self._rods:
                    text = f"'{n}' would have to be {millimetres(x)} {'longer' if x > 0 else 'shorter'} than it can: {stops}"
                else:
                    text = f"'{n}' would have to slide {millimetres(x)} past its limit: {stops}"
                return Unreachable(text, "limit", n, abs(x), share, values)
        miss = self._miss(end, v)
        if miss:
            t, short, x = miss
            if t.E is not None:
                return Unreachable(f"'{t.name}' stays {millimetres(x)} open: {stops}", "open", t.name, x, share, values)
            how = "short" if short > 0 else "long"
            return Unreachable(f"'{t.name}' is {millimetres(x)} too {how} to get there: {stops}", how, t.name, x, share, values)
        g = self._group[k]
        if kind == "limit":
            n = min((n for n in g.free if n in self._limits),
                    key=lambda n: min(abs(end.v[n] - x) for x in self._limits[n]))
            return Unreachable(f"'{n}' is at its limit: {stops}", "limit", n, 0.0, share, values)
        tie, joint = self._culprits(g, end)
        if joint == tie:
            return Unreachable(f"'{tie}' would have no length left: {stops}", "dead", tie, 0.0, share, values)
        return Unreachable(f"'{tie}' comes to a dead point, where '{joint}' could go either way: {stops}", "dead", tie, 0.0,
                           share, values)

    def _culprits(self, g, now):
        """The tie and the value that a group near a dead point turns on (the matrix's weakest direction)."""
        if len(g.free) == 1:
            return g.ties[0].name, g.free[0]
        _r, A, arm = self._system(g, now.v, now.P)
        U, _s, V = np.linalg.svd(A / arm)
        rows = [t.name for t in g.ties for _k in range(t.n)]
        return rows[int(np.abs(U[:, -1]).argmax())], g.free[int(np.abs(V[-1]).argmax())]

    def _miss(self, end, v):
        """As close as the ties come at the given values ``v``: (the tie most open, > 0 = a rod too short, metres), of the first
        group that cannot close; None = everything closes there."""
        goal, now = v, dict(end.v)
        first = dict(now)
        for s in range(1, 9):                                  # (in parts: the answer near the last good place)
            for n in goal:
                if n not in self.free:
                    now[n] = first[n] + (goal[n] - first[n]) * s / 8.0
            for g in self._group:
                if not self._closest(g, now) and s < 8:
                    break                                      # (what comes after an open tie says nothing)
        P = self._places(now)
        for g in self._group:
            worst = max(((t, *self._open(t, now, P)) for t in g.ties), key=lambda x: x[2])
            if worst[2] > min(SEEN, 1e-4 * self.size):
                return worst
        return None

    def _closest(self, g, v):
        """Least squares (damped) on one group; changes ``v``. -> does it close?"""
        lam = 1e-3
        P = self._places(v)
        r, A, arm = (np.atleast_1d(np.asarray(x, float)) for x in self._system(g, v, P, True))
        for _ in range(60):
            S = A.reshape(len(r), -1) / np.maximum(arm, 1e-9 * min(1.0, self.size))
            grad = S.T @ r
            if np.abs(grad).max() < 1e-12 * self.size:
                break
            dx = np.linalg.solve(S.T @ S + lam * np.eye(len(grad)), -grad) / np.maximum(arm, 1e-9 * min(1.0, self.size))
            w = dict(v)
            for n, x, s in zip(g.free, dx, g.scale):
                w[n] += float(min(max(x, -0.5 * s), 0.5 * s))
            P = self._places(w)
            r2, A2, arm2 = (np.atleast_1d(np.asarray(x, float)) for x in self._system(g, w, P, True))
            if r2 @ r2 < r @ r:
                gain = float(r @ r - r2 @ r2)
                v.update(w)
                r, A, arm, lam = r2, A2, arm2, max(lam / 5.0, 1e-9)
                if gain < 1e-9 * float(r @ r) or float(r @ r) < g.tol ** 2:
                    break
            else:
                lam *= 8.0
                if lam > 1e9:
                    break
        return float(np.abs(r).max()) < 1e-3 * min(SEEN, 1e-4 * self.size)

    def _open(self, t, v, P):
        """(> 0 = a rod too short for the place, how far the tie is open in metres)."""
        e = _sub(_at(P[t.a], t.pa), _at(P[t.b], t.pb))
        if t.E is None:
            x = math.sqrt(_dot(e, e)) - t.length - v[_FIT] * t.gap[0] - (v[t.own] if t.own else 0.0)
            return x, abs(x)
        E = [_dir(P[t.b], u) for u in t.E]
        return 0.0, math.sqrt(sum((_dot(u, e) - v[_FIT] * x) ** 2 for u, x in zip(E, t.gap)))

    # -- looking -----------------------------------------------------------------------------------------------------------
    @staticmethod
    def _out(now):
        return {n: x for n, x in now.v.items() if n != _FIT}

    def values(self) -> dict:
        """Every value as it stands: joints, and the stroke of the cylinders."""
        return self._out(self._now)

    def places(self) -> dict:
        """{joint: (R 3 x 3, t)}: a point drawn at x on what hangs on that joint is now at R x + t."""
        mid, out, P = np.array(self._mid), {}, {"": STILL}
        for n in ["", *self.order]:
            if n:
                self._put(P, n, self._now.v, True)
            M = P[n]
            R = np.array(M[:9]).reshape(3, 3)
            out[n] = (R, np.array(M[9:]) + mid - R @ mid)
        return out

    def errors(self) -> dict:
        """{tie: how far it is open now, m} – from the places, not from the solver's own sums."""
        return {t.name: self._open(t, self._now.v, self._now.P)[1] for t in self._ties}

    def margin(self) -> float:
        """How far the nearest dead point is: 1 = every tie holds square on, 0.02 - 0.05 = it stops here."""
        return min((x * math.sqrt(len(g.free)) for x, g in zip(self._now.good, self._group)), default=1.0)

    def film(self, given: dict) -> "Film":
        """The mechanism over an animation: {given name: its value on every frame, or one number}; the rest as drawn."""
        return Film(self, given)


@dataclass
class Stop:
    """A frame the mechanism cannot follow: it waits at the last good place."""
    frame: int
    error: Unreachable


class Film:
    """Every frame walked from the one before, the first one from the drawing: a frame's answer never depends on which frames
    were asked for before, nor on where the mechanism's sliders stand. Frames count from 0.

    ``at(k)`` works out what is still missing up to k. ``jump(k)`` goes there straight away when that is certain to be the
    same, and raises ``MustWalk`` when it is not. ``stops``: the frames (worked out so far) that cannot be reached."""

    def __init__(self, loops, given):
        self.loops, self.stops = loops, []
        rows = {}
        for n, x in given.items():
            try:
                x = np.asarray(x, float)
            except (TypeError, ValueError):
                raise SetupError(f"The values of '{n}' are not numbers", names=[n]) from None
            if x.ndim > 1:
                raise SetupError(f"'{n}' needs one value a frame", names=[n])
            rows[n] = x
        counts = {len(x) for x in rows.values() if x.ndim}
        if len(counts) > 1:
            raise SetupError("The joints have different numbers of frames")
        self.frames = counts.pop() if counts else 1
        for n, x in rows.items():
            ends = (float(x.min()), float(x.max())) if x.size else ()
            for y in ends:                                     # (a NaN is its own smallest value)
                loops._asked({n: y})
        self._want = {n: np.broadcast_to(x, (self.frames,)).tolist() for n, x in rows.items()}
        self._done = []
        for n, x in self._want.items():                        # (the first frame is walked to from the drawing)
            if x and n in loops._stride:
                k = int(np.abs(np.diff(x, prepend=0.0)).argmax())
                loops._too_far(n, x[k - 1] if k else 0.0, x[k])

    def _frame(self, k):
        if not 0 <= k < self.frames:
            raise IndexError(f"frame {k} of {self.frames}")
        return {n: x[k] for n, x in self._want.items()}

    def _last(self):
        return self._done[-1] if self._done else self.loops._start

    def at(self, k: int) -> dict:
        """Every value on frame k. A frame out of reach has the last good place, and is in ``stops``."""
        self._frame(k)
        lp = self.loops
        while len(self._done) <= k:
            i = len(self._done)
            now, want = self._last(), self._frame(i)
            end, share, why = lp._walk(now, want)
            if share < 1.0:
                self.stops.append(Stop(i, lp._refuse(now, end, want, share, why)))
            self._done.append(end)
        return lp._out(self._done[k])

    def jump(self, k: int) -> dict:
        """The same as ``at(k)`` without the frames between – only when the given values move along ONE line from the last
        frame worked out to k (one motor running, or several in step): there is one way to go on along a line, back and forth.
        Otherwise the way round matters: ``MustWalk``."""
        self._frame(k)
        if k < len(self._done):
            return self.loops._out(self._done[k])
        if not self._done:
            self.at(0)
        i = len(self._done) - 1
        left = f"the {k - i} frames before frame {k} must be worked out first"
        now = self._done[i]
        names = [n for n in self.loops._used if n in self._want]
        here = [now.v[n] for n in names]
        way = np.array([self._want[n][i:k + 1] for n in names]).reshape(len(names), k - i + 1)
        if names and np.abs(way[:, 0] - here).max() > 0.0:
            raise MustWalk(f"Frame {i} is out of reach: {left}", k - i)
        way = way - way[:, :1]
        if len(names) > 1:
            long = way[:, int((way * way).sum(0).argmax())]
            n = float(np.linalg.norm(long))
            if n > 0.0:
                off = way - np.outer(long / n, (long / n) @ way)
                if np.abs(off).max() > 1e-12 * n:
                    raise MustWalk(f"More than one joint moves: {left}", k - i)
        try:
            for n in names:
                self.loops._too_far(n, now.v[n], self._want[n][k])
        except SetupError:
            raise MustWalk(f"It is far to go: {left}", k - i) from None
        end, share, _why = self.loops._walk(now, self._frame(k))
        if share < 1.0:
            raise MustWalk(f"The straight way is blocked: {left}", k - i)
        return self.loops._out(end)
