"""Closed rings (task 0857f), the part without Blender: which joints the app works out, which rings are one, and the keys
of an animation. The solver itself is ``loops.py`` (task 0857d).

``rings(ties)``                      ties that share a joint make one ring (one ``Loops``); two machines stay apart
``choose(joints, ties, wanted, …)``  which joints are worked out: the user keeps as many of the joints wanted most as he can
``track(lp, given, frames)``         the times and values of the keys: every frame, and more where a straight line between two
                                     frames would open a tie by more than ``OPEN`` (0.2 mm)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from .loops import _FIT, Ball, Film, Joint, Loops, OnLine, OnPlane, Rod, SetupError, Unreachable, _list

HOLDS = (0.05, 0.01, 1e-4)        # how well what is worked out must hold, tried in turn (the sine of the worst angle)
OPEN = 2e-4                       # m: between two frames a tie may open this far
MOST = 32                         # keys per frame at most: a rotor at some turns a frame needs them, nothing else does
FLAT = math.radians(0.05)         # axes this parallel are one direction


@dataclass
class Tied:
    """A tie with the joints under its two ends (from the base outwards)."""
    tie: object
    a: tuple                      # the names of the joints that carry its first end
    b: tuple

    @property
    def between(self) -> list:
        """The joints that move one end against the other."""
        return [n for n in self.a if n not in self.b] + [n for n in self.b if n not in self.a]


def rings(ties) -> list:
    """[[index of a tie, …]]: ties that share a joint that matters to both."""
    out = []                      # [(set of joints, [indices])]
    for i, t in enumerate(ties):
        names, mine = set(t.between), [i]
        rest = []
        for s, ix in out:
            if s & names:
                names |= s
                mine = ix + mine
            else:
                rest.append((s, ix))
        out = rest + [(names, mine)]
    return sorted(sorted(ix) for _s, ix in out)


def chain(ties) -> tuple:
    """The joints of one ring, each after the one it rides on, without those that carry the whole of it."""
    order = []
    for t in ties:
        for c in (t.a, t.b):
            order += [n for n in c if n not in order]
    whole = {n for n in order if all(n in t.a and n in t.b for t in ties)}
    return tuple(n for n in order if n not in whole)


def flat_along(joints, d) -> bool:
    """Do these joints move things only square to ``d``? Then a pin along ``d`` stays a pin, and a ball is one too."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    for j in joints:
        e = np.asarray(j.d, float) / np.linalg.norm(j.d)
        c = abs(float(d @ e))
        if (j.kind == "turn" and c < math.cos(FLAT)) or (j.kind == "slide" and c > math.sin(FLAT)):
            return False
    return True


def held(tie, between, along=None):
    """The tie as the solver needs it. A ball or a pin in a flat ring holds two ways (``OnLine``), else three (``Ball``): a
    pin that would have to lean is a ball. ``along``: the pin's own direction (None: a ball)."""
    turns = [j for j in between if j.kind == "turn"]
    for d in ([along] if along is not None else []) + [j.d for j in turns[:1]]:
        if flat_along(between, d):
            return OnLine(tie.name, tie.a, tie.pa, tie.b, tuple(d))
    if not turns and between:                                     # nothing turns: slides alone span a line or a plane
        S = np.array([np.asarray(j.d, float) / np.linalg.norm(j.d) for j in between])
        _u, s, v = np.linalg.svd(S)
        if len(between) < 3 or s[-1] < 1e-6:
            flat = v[-1]
            return OnLine(tie.name, tie.a, tie.pa, tie.b, tuple(flat)) if len(between) > 1 else \
                OnPlane(tie.name, tie.a, tie.pa, tie.b, tuple(between[0].d))
    return Ball(tie.name, tie.a, tie.pa, tie.b)


def _ways(tie):
    if isinstance(tie, Rod):
        e = np.asarray(tie.pa, float) - np.asarray(tie.pb, float)
        n = float(np.linalg.norm(e))
        return [e / n] if n > 0 else [np.array((1.0, 0.0, 0.0))]
    if isinstance(tie, OnPlane):
        return [np.asarray(tie.normal, float) / np.linalg.norm(tie.normal)]
    if isinstance(tie, OnLine):
        d = np.asarray(tie.d, float) / np.linalg.norm(tie.d)
        u = np.cross(d, np.eye(3)[int(np.abs(d).argmin())])
        u /= np.linalg.norm(u)
        return [u, np.cross(d, u)]
    return list(np.eye(3))


def matrix(joints, ties) -> np.ndarray:
    """How each way a tie holds changes with each joint, as drawn: rows = ways, columns = ``joints``; 1 = square on."""
    col = {j.name: k for k, j in enumerate(joints)}
    rows, lever = [], np.zeros(len(joints))
    seen = np.zeros(len(joints))
    for t in ties:
        E = _ways(t.tie)
        pb = t.tie.pb if isinstance(t.tie, Rod) else t.tie.pa
        block = np.zeros((len(E), len(joints)))
        for side, names, other, p in ((1.0, t.a, t.b, t.tie.pa), (-1.0, t.b, t.a, pb)):
            for n in names:
                if n in other or n not in col:
                    continue
                j = joints[col[n]]
                d = np.asarray(j.d, float) / np.linalg.norm(j.d)
                m = d if j.kind == "slide" else np.cross(d, np.asarray(p, float) - np.asarray(j.o, float))
                lever[col[n]] += float(m @ m)
                seen[col[n]] += 1
                block[:, col[n]] = [side * float(u @ m) for u in E]
        rows.append(block)
    A = np.vstack(rows)
    lever = np.sqrt(lever / np.maximum(seen, 1))
    big = lever.max() if len(lever) else 0.0
    return A / np.where(lever > 1e-9 * max(big, 1e-12), lever, np.inf)


def _hold(A) -> float:
    """The weakest way of the rows of ``A``: 0 = something nothing moves."""
    if A.shape[1] < A.shape[0]:
        return 0.0
    return float(np.linalg.svd(A, compute_uv=False)[-1])


def choose(joints, ties, wanted, must=()) -> list:
    """The names of the joints to be worked out. ``joints``: ``loops.Joint`` (``free`` is not read), one ring's; ``ties``:
    ``Tied``; ``wanted``: names, the joint the user most wants to keep first (names left out come last); ``must``: names that
    can never be worked out: {name: what it follows, in words with quotes, "" = it is followed}. ``SetupError`` in words when nothing fits."""
    names = [j.name for j in joints]
    moved = {n for t in ties for n in t.between}
    for t in ties:
        if not t.between:
            raise SetupError(f"'{t.tie.name}' joins two parts that do not move against each other: add the joint that moves "
                             "one of them first", "too much", [t.tie.name])
    order = [n for n in wanted if n in names and n not in must] + [n for n in names if n not in wanted and n not in must]
    A = matrix(joints, ties)
    at = {n: k for k, n in enumerate(names)}
    can = [n for n in order if n in moved]
    first = None
    for hold in HOLDS:
        free = list(can)
        if _hold(A[:, [at[n] for n in free]]) < hold:
            continue
        for n in can:                                          # the most wanted first: can it be the user's?
            left = [m for m in free if m != n]
            if _hold(A[:, [at[m] for m in left]]) >= hold:
                free = left
        free = [n for n in names if n in free]
        try:
            loops_of(joints, ties, free)
            return free
        except SetupError as exc:
            first = first or exc
    if first is not None:
        raise first
    if must and _hold(A) >= HOLDS[-1]:
        hard = [n for n in names if n in must and n in moved]
        lead = dict(must) if isinstance(must, dict) else {}
        why = ", and ".join(f"'{n}' follows " + (lead[n] or "another joint" if lead else "another joint")
                           for n in must if lead.get(n) or not lead)
        raise SetupError(f"The ring cannot work out {_list(hard)}, because {why}, and nothing else can keep it closed: let "
                         "the follower move by itself, or add a joint", "too much", hard)
    # nothing fits: the solver says why, asked with the most that can be worked out
    free, rank = [], 0
    for n in reversed(can):
        s = np.linalg.svd(A[:, [at[m] for m in free + [n]]], compute_uv=False)
        r = int((s > 1e-6).sum())
        if r > rank:
            free, rank = free + [n], r
    try:
        loops_of(joints, ties, free)
    except SetupError as exc:
        raise exc from None
    raise SetupError(f"{_list([t.tie.name for t in ties])} cannot be closed", "too much", [t.tie.name for t in ties])


def loops_of(joints, ties, free) -> Loops:
    """The solver of one ring with these joints worked out (their own limits are kept only then)."""
    free = set(free)
    return Loops([replace(j, free=j.name in free) if j.name in free else
                  Joint(j.name, j.kind, j.on, j.o, j.d) for j in joints], [t.tie for t in ties])


# ---------------------------------------------------------------------------
# an animation
# ---------------------------------------------------------------------------

def gap(lp, values) -> float:
    """How far the ring's worst tie is open (m) with every value given – also values the solver did not work out."""
    v = {n: 0.0 for n in lp.given + lp.free}
    v.update(values)
    v[_FIT] = 0.0
    P = lp._places(v)
    return max((lp._open(t, v, P)[1] for t in lp._ties), default=0.0)


class _From(Film):
    """A film that starts where the ring stands now, not as drawn: many rings can be put together two ways."""

    def __init__(self, loops, given, start):
        super().__init__(loops, given)
        self.start = start

    def _last(self):
        return self._done[-1] if self._done else self.start


def _film(lp, given, start):
    """The film from ``start`` (every value; None: as drawn). When its first frame cannot be reached from there, from the
    drawing."""
    if start is not None:
        try:
            lp.put(start)
        except (Unreachable, SetupError):
            pass
        else:
            film = _From(lp, given, lp._now)
            film.at(0)
            if not film.stops:
                return film
    film = lp.film(given)
    if start is None:
        return film
    film.at(0)
    return film


@dataclass
class Track:
    times: list                                   # frames, some between two whole ones
    rows: dict                                    # worked-out joint -> its value at each of them
    stops: list = field(default_factory=list)     # [(time, Unreachable)]
    open: float = 0.0                             # the worst gap found halfway between two keys (m)
    apart: float = 0.0                            # the worst gap where the ring cannot follow the user's joints (m)


def track(lp, given: dict, last: int, tick=None, tol: float = OPEN, start: dict | None = None) -> Track:
    """The keys of the worked-out joints for frames 1 … ``last``. ``given``: {name: function of a frame -> its value};
    ``tick(share)`` is called now and then; ``start``: the ring's values before the film (``_film``). Where a
    straight line between two keys would open a tie by more than ``tol``, the stretch gets keys between its frames."""
    names = [n for n in lp.given if n in given]
    known: dict = {}

    def value(n, t):
        k = (n, t)
        if k not in known:
            known[k] = float(given[n](t))
        return known[k]
    cuts = {f: 1 for f in range(1, last)}         # keys per frame, per stretch
    out = None
    for turn in range(4):
        times = []
        for f in range(1, last):
            times += [f + k / cuts[f] for k in range(cuts[f])]
        times.append(float(last))
        film = _film(lp, {n: [value(n, t) for t in times] for n in names}, start)
        got = []
        for k in range(len(times)):
            got.append(film.at(k))
            if tick is not None and k % 50 == 0:
                tick(k / len(times))
        stuck = {s.frame for s in film.stops}
        out = Track(times, {n: [v[n] for v in got] for n in lp.free}, [(times[s.frame], s.error) for s in film.stops])
        out.apart = max((gap(lp, {**{n: got[k][n] for n in lp.given + lp.free}, **{n: value(n, times[k]) for n in names}})
                         for k in stuck), default=0.0)
        more = False
        for k in range(len(times) - 1):
            a, b = got[k], got[k + 1]
            if k in stuck or k + 1 in stuck:
                continue
            g = 0.0
            for q in (0.25, 0.5, 0.75):              # (a cam's or a stop's corner lies anywhere between two keys)
                now = {n: value(n, times[k] + q * (times[k + 1] - times[k])) for n in names}
                if a == b and all(now[n] == a[n] for n in names):
                    continue
                g = max(g, gap(lp, {**{n: a[n] + q * (b[n] - a[n]) for n in lp.given + lp.free}, **now}))
            out.open = max(out.open, g)
            f = int(times[k])
            if g > tol and cuts[f] < MOST:        # (half the stretch opens a quarter as far)
                need = cuts[f] * 2 ** math.ceil(math.log2(max(2.0, math.sqrt(g / (0.6 * tol)))))
                cuts[f], more = min(MOST, max(cuts[f], int(need))), True
        if not more:
            break
    return out


def thin(times, values) -> list:
    """[(frame, value)] without the keys in the middle of a stretch where nothing moves."""
    n = len(times)
    return [(times[k], values[k]) for k in range(n) if k in (0, n - 1) or not (
        abs(values[k] - values[k - 1]) < 1e-12 and abs(values[k + 1] - values[k]) < 1e-12)]
