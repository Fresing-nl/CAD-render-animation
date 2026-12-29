"""The film of a cable run (task 0879b): an hour of work shown in short pieces, and time that races on between them.

No Blender. The run (``cable_run.Run``) is planned once at its true speeds (``drive_plan``: a few rows a second are enough);
this module says at which moment of it every picture of the film is:

``Take``       a piece of the film: from metre ``s0`` to ``s1`` in ``seconds``, seen by a camera (``VIEWS``).
``takes_of``   the pieces a run gets by itself: one in every section, one at every turn on the spot, one at the end.
``doing``      the run's metre and the tool's depth at every row of the planned drive.
``schedule``   picture -> second of the run. Inside a piece driving, turning and lowering each get the time in which they can be seen
               (true minutes of lowering beside seconds of turning would show the turn in a blink); between two pieces the time races, but never by more
               than ``HOP`` metres, ``TURN`` radians or ``DIP`` metres of depth a picture – so the ground and the cables are
               worked out for the whole way and lie there when the next piece begins.
``retimed``    the planned drive on the film's own clock, ``at`` = its rows between two of its own.
``eyes``       where the camera of a piece stands and what it looks at.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, fields, replace

import numpy as np

from . import units_text as ut
from .cable_run import RunError, _num, _stretches

HOP = 1.0                         # m a picture between two pieces …
TURN = math.radians(5.0)          # … or this much of a turn …
DIP = 0.4                         # … or this many metres the tool goes up or down
RUN_IN, FINE = 6.0, 4.0              # the last metres before a piece, and how many times finer its steps are there
PACE = 2.0                        # m of the line that a second of film shows by itself,
SPIN = math.radians(30.0)         # … how far it turns on the spot in one
DOWN = 1.6                        # … and how many metres the tool goes down or up
EASE = 0.5                        # s: it starts and stops this softly
SHORT, LONG = 3.0, 10.0           # s: a piece by itself is no shorter and no longer
VIEWS = {"SIDE": "Beside it", "BACK": "Behind it", "FRONT": "Before it", "TOP": "From above", "SLOT": "Along the slot",
         "FAR": "From far away", "PIT": "Into the pit", "ENDS": "Where the cables end"}
# from the machine, in its sizes (length ahead, width to the left, height) and what it looks at (the same way)
_EYE = {"SIDE": ((-0.15, 2.1, 1.1), (-0.15, 0.0, 0.25)), "BACK": ((-2.3, 0.9, 1.3), (0.1, 0.0, 0.25)),
        "FRONT": ((2.1, -1.0, 0.8), (-0.1, 0.0, 0.35)), "TOP": ((-0.7, 0.6, 4.2), (-0.35, 0.0, 0.0)),
        "SLOT": ((-2.4, 0.12, 0.75), (-0.3, 0.0, 0.05)), "FAR": ((-1.2, 6.0, 3.2), (-0.2, 0.0, 0.0))}


@dataclass
class Take:
    """A piece of the film: the line from ``s0`` to ``s1`` metres, turns and stops on it too, in ``seconds``."""
    s0: float
    s1: float
    seconds: float
    view: str = "SIDE"

    def __post_init__(self):
        self.s0 = _num(self.s0, "A piece of the film starts at a number of metres.")
        self.s1 = _num(self.s1, "A piece of the film ends at a number of metres.")
        if self.s1 < self.s0:
            self.s0, self.s1 = self.s1, self.s0
        self.seconds = _num(self.seconds, "A piece of the film needs a length above 0 seconds.", above=0.0)
        if self.view not in VIEWS:
            raise RunError("A piece of the film is seen " + ", ".join(v.lower() for v in VIEWS.values()) + ".")


def _seconds(run, s0: float, s1: float) -> float:
    """How long a piece is by itself: its metres and what the machine does standing on them."""
    sec = (s1 - s0) / PACE
    for kind, a, b in _stretches(run):
        if kind != "drive" and s0 - 1e-6 <= run.s[a] <= s1 + 1e-6:
            sec += abs(b) / (SPIN if kind == "turn" else DOWN) + 0.5 * EASE
    return round(min(max(sec, SHORT), LONG), 1)


def takes_of(run, before: float = 4.0, most: float = 14.0) -> list:
    """The pieces by themselves, in order and never over each other. ``before`` = m a section's piece starts before it."""
    L = run.length
    got = []                                        # (s0, s1, view, how much it matters)
    secs = [q for q in run.route.sections if q.start < L - 1.0]
    starts = [q.start for q in secs]
    for i, a in enumerate(starts):
        if i and secs[i].eases is not None:         # (put in by a turn on the spot: that has a piece of its own)
            continue
        b = starts[i + 1] if i + 1 < len(starts) else L
        if b - a < 2.0:
            continue
        s0 = max(a - (before if i else 0.0), 0.0)
        got.append([s0, min(s0 + most, b), ("SIDE", "FRONT", "SLOT", "BACK")[i % 4], 1])
    for k in run.route.marks:
        s = float(run.point_s[k])
        got.append([max(s - 5.0, 0.0), min(s + 5.0, L), "TOP", 2])
    if not run.route.marks:                         # no turn on the spot: the widest sweep is seen from above
        s, h = np.asarray(run.s, float), np.unwrap(np.asarray(run.heading, float))
        i = np.searchsorted(s, s + 30.0).clip(0, len(s) - 1)
        k = int(np.argmax(np.abs(h[i] - h)))
        if abs(h[i[k]] - h[k]) > math.radians(10.0):
            mid = 0.5 * (s[k] + s[i[k]])
            got.append([max(mid - 12.0, 0.0), min(mid + 12.0, L), "TOP", 2])
    got.append([max(L - most, 0.0), L, "FAR", 0])
    got.sort(key=lambda q: (-q[3], q[0]))
    keep = []
    for q in got:
        for p in keep:                              # what matters more keeps its place: the other one gives way or goes
            if q[0] < p[1] and p[0] < q[1]:
                left, right = p[0] - q[0], q[1] - p[1]
                if left >= right:
                    q[1] = min(q[1], p[0])
                else:
                    q[0] = max(q[0], p[1])
        if q[1] - q[0] >= 2.0 or not keep:
            keep.append(q)
    keep.sort()
    return [Take(round(a, 1), round(b, 1), _seconds(run, a, b), view) for a, b, view, _n in keep]


def wrong(takes, length: float) -> str:
    """What is wrong with the pieces as they are typed, in words ("" = nothing): the panel says it before Build does."""
    got = sorted(takes, key=lambda t: (t.s0, t.s1))
    for t in got:
        if min(t.s1, length) - max(t.s0, 0.0) < 0.1:
            return (f"A piece of the film starts at {ut.about(t.s0)}, past the end of the line ({ut.about(length)}): it is left out."
                    if t.s0 > length - 0.1 else f"The piece of the film at {ut.about(t.s0)} has no length: it is left out.")
    for a, b in zip(got[:-1], got[1:]):
        if b.s0 < a.s1 - 0.05:
            return (f"Two pieces of the film show the same metres ({ut.about(b.s0)} – {ut.about(b.s1)}): change one, or remove it."
                    if b.s1 <= a.s1 + 0.1 else f"Two pieces of the film overlap: the second one starts at {ut.about(a.s1)}, where the first one ends.")
    return ""


def checked(takes, length: float) -> list:
    """The pieces in the order of the line, inside it, none over another. RunError in words."""
    out = []
    for t in sorted(takes, key=lambda t: (t.s0, t.s1)):
        t = replace(t, s0=min(max(t.s0, 0.0), length), s1=min(max(t.s1, 0.0), length))
        if t.s1 - t.s0 < 0.1:
            continue
        if out and t.s0 < out[-1].s1 - 1e-6:
            if t.s1 <= out[-1].s1 + 0.1:
                raise RunError(f"Two pieces of the film show the same metres ({ut.about(t.s0)} – {ut.about(t.s1)}).")
            t = replace(t, s0=out[-1].s1)
        out.append(t)
    if not out:
        raise RunError("The film has no piece: add one.")
    return out


# ---------------------------------------------------------------------------------------------------------
# the run on its own clock
# ---------------------------------------------------------------------------------------------------------

@dataclass
class Clock:
    """Per row of the planned drive: ``t`` (s), ``s`` (m along the run), ``depth`` of the tool (m), ``what`` = "drive", "turn", "down", "up"."""
    t: np.ndarray
    s: np.ndarray
    depth: np.ndarray
    what: np.ndarray


def doing(run, track) -> Clock:
    """The run's metre and depth at every row of ``track`` (= ``run.drive()`` planned): its pieces and their waiting times are the
    run's own stretches, one after the other."""
    n = len(track)
    s, depth, what = np.zeros(n), np.zeros(n), np.full(n, "drive", dtype="<U5")
    t = np.asarray(track.t, float) - float(track.t[0])
    todo, piece = _stretches(run), 0
    ends = [*track.starts[1:], float(t[-1]) + 1e-6]
    wait, at = [], 0.0
    lifts = run.machine.lifts

    def waiting(t0, rows, s_now):
        nonlocal at
        for kind, d in wait:
            m = rows & (t >= t0 - 1e-9)
            f = np.clip((t[m] - t0) * lifts / max(d, 1e-9), 0.0, 1.0)
            depth[m] = d * (1.0 - f) if kind == "up" else d * f
            what[m], s[m] = kind if d > 0.05 else "drive", s_now        # (it breaks the ground as it drives on: no stop in the film)
            t0 += d / lifts
        wait.clear()
        return t0

    for kind, a, b in todo:
        if kind in ("up", "down"):
            wait.append((kind, b))
            continue
        rows = track.piece == piece
        t0 = waiting(track.starts[piece], rows, at if kind == "turn" else float(run.s[a]))
        m = rows & (t >= t0 - 1e-9)
        if kind == "turn":
            s[m], depth[m], what[m] = float(run.s[a]), 0.0, "turn"
        else:
            way = track.s[m]
            long = max(float(way[-1] - way[0]), 1e-9) if len(way) else 1.0
            s0, s1 = float(run.s[a]), float(run.s[b - 1])
            whole = ends[piece] - t0
            if len(way) and whole > 0 and t[m][-1] < ends[piece] - 2.0 / track.fps:
                long = max(long, s1 - s0)
            s[m] = s0 + (way - way[0] if len(way) else way) * (s1 - s0) / long
            depth[m] = np.interp(s[m], run.s[a:b], run.depth[a:b])
            at = s1
        piece += 1
    if wait:                                        # the last piece only waits
        waiting(track.starts[piece] if piece < len(track.starts) else float(t[-1]), track.piece >= piece, at)
    return Clock(t, np.maximum.accumulate(s), depth, what)


# ---------------------------------------------------------------------------------------------------------
# the film's clock
# ---------------------------------------------------------------------------------------------------------

@dataclass
class Schedule:
    """``at`` = the run's second in every picture (from 0). ``pieces`` = (first, last picture) of every take, both shown; what lies between is
    worked out, not shown. ``take`` = which take each picture belongs to (-1: between two)."""
    at: np.ndarray
    take: np.ndarray
    pieces: list = field(default_factory=list)

    def __len__(self):
        return len(self.at)


def _when(clock: Clock, take: Take) -> tuple:
    """(first, last second) of a take: everything it does from its first to its last metre, standing still there included."""
    i = int(np.searchsorted(clock.s, take.s0 - 1e-6, side="left"))
    j = int(np.searchsorted(clock.s, take.s1 + 1e-6, side="right")) - 1
    i = min(i, len(clock.s) - 1)
    return float(clock.t[i]), float(clock.t[max(j, i)])


def _shown(clock: Clock, heading, t0: float, t1: float, n: int):
    """The run's second in each of ``n`` pictures of one take: every thing it does one after the other, each softly started and stopped where the
    take holds its start or its end."""
    i, j = int(np.searchsorted(clock.t, t0 - 1e-9)), int(np.searchsorted(clock.t, t1 + 1e-9, side="right"))
    t = clock.t[i:j]
    if len(t) < 3 or n < 3:
        return np.linspace(t0, t1, n)
    ds, dh, dz = (np.abs(np.diff(v[i:j])) for v in (clock.s, np.asarray(heading, float), clock.depth))
    amount = np.r_[0.0, np.cumsum(np.maximum(np.maximum(ds / PACE, dh / SPIN), dz / DOWN) + 1e-7)]
    cut = np.r_[0, np.flatnonzero(clock.what[i + 1:j] != clock.what[i:j - 1]) + 1, len(t) - 1]
    film, reach, now = [0.0], [0.0], 0.0
    for q, (a, b) in enumerate(zip(cut[:-1], cut[1:])):
        A = float(amount[b] - amount[a])
        if A <= 1e-6 * (b - a + 1):
            continue
        soft = (q > 0 or i == 0) + (q < len(cut) - 2 or j == len(clock.t))
        ramp = min(EASE, A / 2 if soft == 2 else A)
        first, last = (ramp if q > 0 or i == 0 else 0.0), (ramp if q < len(cut) - 2 or j == len(clock.t) else 0.0)
        T = A + 0.5 * (first + last)                         # at full speed one second of film is one of ``amount``
        x = np.linspace(0.0, T, max(int(T * 50), 8))
        y = x.copy()
        if first:
            y = np.where(x < first, 0.5 * x * x / first, x - 0.5 * first)
        if last:
            y = np.where(x > T - last, A - 0.5 * (T - x) ** 2 / last, y)
        film.extend(now + x[1:])
        reach.extend(amount[a] + np.minimum(y[1:], A))
        now += T
    if now <= 0.0:
        return np.linspace(t0, t1, n)
    got = np.interp(np.linspace(0.0, now, n), film, reach)
    return np.interp(got, amount, t)


def schedule(clock: Clock, heading, takes, fps: float) -> Schedule:
    """The film: the takes in their seconds, the way between them as quickly as the ground can be worked out."""
    takes = checked(takes, float(clock.s[-1]))
    h = np.asarray(heading, float)
    work = np.abs(np.diff(clock.s)) / HOP + np.abs(np.diff(h)) / TURN + np.abs(np.diff(clock.depth)) / DIP
    done = np.r_[0.0, np.cumsum(work + 1e-9)]
    at, which, pieces = [], [], []
    now = 0.0

    def race(t1):
        nonlocal now
        a, b = np.interp([now, t1], clock.t, done)
        slow = min(RUN_IN, b - a)                    # the last of it in small steps: soil that falls back a metre at a time lies in heaps
        n = int(math.ceil((b - a - slow) + slow * FINE - 1e-6))
        if t1 - now < 1e-6 or n < 1:
            return
        u = np.interp(np.linspace(0.0, 1.0, n + 1), [0.0, (b - a - slow) / (b - a - slow + slow * FINE), 1.0], [a, b - slow, b])
        at.extend(np.interp(u[1:-1] if at else u[:-1], done, clock.t))
        which.extend([-1] * (n - 1 if which else n))

    for i, take in enumerate(takes):
        t0, t1 = _when(clock, take)
        t0 = max(t0, now)
        race(t0)
        n = max(int(round(take.seconds * fps)), 2)
        first = len(at) + 1
        at.extend(_shown(clock, h, t0, max(t1, t0), n))
        which.extend([i] * n)
        pieces.append((first, len(at)))
        now = max(t1, t0)
    return Schedule(np.maximum.accumulate(np.array(at)), np.array(which), pieces)


def retimed(track, at, fps: float):
    """``track`` at the seconds ``at`` as a drive of its own, a row per picture. Speeds are those of the film (what is seen), so what
    asks them – wheels, waves – fits the picture."""
    t = np.asarray(track.t, float) - float(track.t[0])
    at = np.asarray(at, float)
    out = {}
    for f in fields(track):
        v = getattr(track, f.name)
        if not isinstance(v, np.ndarray):
            continue
        if f.name == "piece":
            out[f.name] = v[np.minimum(np.searchsorted(t, at + 1e-9, side="right") - 1, len(t) - 1)]
        elif f.name == "s":                         # metres along the piece jump back at every new one
            i = np.minimum(np.maximum(np.searchsorted(t, at, side="right") - 1, 0), max(len(t) - 2, 0))
            j = np.minimum(i + 1, len(t) - 1)
            g = np.clip((at - t[i]) / np.maximum(t[j] - t[i], 1e-9), 0.0, 1.0)
            out[f.name] = np.where(track.piece[i] == track.piece[j], v[i] + (v[j] - v[i]) * g, np.where(g > 0.5, v[j], v[i]))
        else:
            out[f.name] = np.interp(at, t, np.unwrap(v) if f.name == "heading" else v)
    n = len(at)
    out["t"] = np.arange(n) / fps
    rate = np.gradient(at) * fps if n > 1 else np.ones(n)
    for k in ("u", "v", "r"):
        out[k] = out[k] * rate
    starts = [int(np.argmax(out["piece"] >= i)) / fps if (out["piece"] >= i).any() else (n - 1) / fps
              for i in range(len(track.starts))]
    return replace(track, **out, starts=starts, fps=fps)


# ---------------------------------------------------------------------------------------------------------
# the camera
# ---------------------------------------------------------------------------------------------------------

def _soft(a, n: int):
    """A running mean over ``n`` pictures to each side, its ends kept in place."""
    a = np.asarray(a, float)
    n = min(n, (len(a) - 1) // 2)
    if n < 1:
        return a
    p = np.concatenate([2 * a[:1] - a[n:0:-1], a, 2 * a[-1:] - a[-2:-n - 2:-1]])
    c = np.cumsum(np.concatenate([np.zeros((1, *a.shape[1:])), p]), axis=0)
    return (c[2 * n + 1:] - c[:-2 * n - 1]) / (2 * n + 1)


def over_pit(pit, way: int = 1, q=0.0) -> tuple:
    """(eye (n, 3), what it looks at) over the near end of ``pit`` = (x, y, z of the ground, heading, length); the machine left it along its
    heading (``way`` 1) or against it (-1). ``q`` from -0.5 to 0.5 through the take."""
    q = np.atleast_1d(np.asarray(q, float))
    c, s = way * math.cos(pit[3]), way * math.sin(pit[3])
    back, side, up = 0.5 * pit[4] + 12.0, 8.0 + 1.2 * q, 9.0 - 0.6 * q
    return (np.stack([pit[0] - back * c - side * s, pit[1] - back * s + side * c, pit[2] + up], axis=1),
            np.array([pit[0] + 0.2 * pit[4] * c, pit[1] + 0.2 * pit[4] * s, pit[2]]))


def at_ends(mouth, q=0.0) -> tuple:
    """(eye (n, 3), what it looks at) in the open pit where the cables end: ``mouth`` = (x, y, z of the ground, heading, depth) of the guide's way out as
    the machine stops there. It looks from over the pit's floor at the guide's foot in the upright end, the cables' ends before it."""
    q = np.atleast_1d(np.asarray(q, float))
    c, s = math.cos(mouth[3]), math.sin(mouth[3])
    back, side = 5.6 + 0.8 * q, 2.0
    return (np.stack([mouth[0] - back * c - side * s, mouth[1] - back * s + side * c, np.full(len(q), mouth[2] + 0.5 * mouth[4] + 0.5)], axis=1),
            np.array([mouth[0] - 0.9 * c, mouth[1] - 0.9 * s, mouth[2] - 0.7 * mouth[4]]))


def eyes(sched: Schedule, places, heading, takes, size, ground=None, fps: float = 25.0, pit=None, ends=None) -> tuple:
    """(eye, look) (n, 3) per picture: every take has a camera that goes along with the machine and drifts a little, always on the side from
    which it started. ``size`` = (length, width, height); ``ground(x, y)`` keeps it 1 m and more over the ground. ``pit`` = (x, y, z of
    the ground, heading, length): what "Into the pit" looks at; ``ends`` as ``at_ends`` takes it. Between the takes it goes along
    as the next one starts."""
    P, h = np.asarray(places, float), np.asarray(heading, float)
    n = len(sched)
    eye, look = np.zeros((n, 3)), np.zeros((n, 3))
    size = np.maximum(np.asarray(size, float), 0.5)
    around = np.array([max(size[0], size[1])] * 2 + [size[2]])
    near = 1.0 if around[0] < 30.0 else 0.8
    for (a, b), take in zip(sched.pieces, checked(takes, math.inf)):
        k = slice(a - 1, b)
        m = b - a + 1
        p = _soft(P[k], int(0.6 * fps))
        h0 = float(np.mean(h[k]))                   # one way of looking a take: the machine turns, the camera does not
        c, s = math.cos(h0), math.sin(h0)
        q = np.linspace(-0.5, 0.5, m)
        if take.view == "PIT" and pit is not None:      # it stands over the pit's near end; the machine is beyond it
            away = float(np.mean((P[k][:, 0] - pit[0]) * math.cos(pit[3]) + (P[k][:, 1] - pit[1]) * math.sin(pit[3])))
            eye[k], look[k] = over_pit(pit, 1 if away >= 0 else -1, q)
            continue
        if take.view == "ENDS" and ends is not None:
            eye[k], look[k] = at_ends(ends, q)
            continue
        out, to = (np.array(v) * around for v in _EYE.get(take.view, _EYE["BACK"]))
        out[:2] *= near
        turn = 0.22 * q                             # it goes round by 12° in a take
        ox, oy = out[0] * np.cos(turn) - out[1] * np.sin(turn), out[0] * np.sin(turn) + out[1] * np.cos(turn)
        eye[k] = p + np.stack([ox * c - oy * s, ox * s + oy * c, np.full(m, out[2])], axis=1)
        look[k] = p + np.array([to[0] * c - to[1] * s, to[0] * s + to[1] * c, to[2]])
        if ground is not None:
            g = np.asarray(ground(eye[k][:, 0], eye[k][:, 1]), float)
            low = _soft(np.maximum(g + 1.2 - eye[k][:, 2], 0.0), int(0.4 * fps))
            eye[k, 2] += np.maximum(low, np.maximum(g + 1.0 - eye[k][:, 2], 0.0))
    # between two takes, and after the last, it goes along with the machine as the next one begins (the last one ends)
    done = np.flatnonzero(sched.take >= 0)
    gap = np.flatnonzero(sched.take < 0)
    if len(done) and len(gap):
        nxt = done[np.minimum(np.searchsorted(done, gap), len(done) - 1)]
        eye[gap], look[gap] = eye[nxt] + P[gap] - P[nxt], look[nxt] + P[gap] - P[nxt]
        if ground is not None:
            eye[gap, 2] = np.maximum(eye[gap, 2], np.asarray(ground(eye[gap, 0], eye[gap, 1]), float) + 1.0)
    return eye, look
