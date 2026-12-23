"""Trailers behind whatever drives: a semi-trailer, one on a drawbar, one or two behind each other (task 0846b).

No Blender. ``behind(model, track, trailers)`` = the track of every part of the train, worked out from the leader's; ``Follower`` = the
same step by step while somebody drives (0846d). ``tasks/0846/CORE-API.md``, "How each kind drives".

A trailer's axles only ever roll along its own heading (a tractrix, as ``drive_plan.towed``); here in small steps along the arc the
leader drove, with a largest angle at every hitch: past it the trailer jams against what pulls it. Reversing pushes it, so it
folds unless it is steered against – ``Behind.notes`` says when and after how many metres.

A trailer is one or two **units**: its body, and before it the turning front axle when it hangs on a drawbar. A unit has a
``chassis``, so ``drive_car.wheels(unit, its track)`` gives its wheels. Frame of a unit: x ahead, y left, x = 0 its hitch.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import drive as D
from .drive_car import Axle, Chassis
from .drive_plan import Track

STEP = 0.05                       # m of the leader's way (and of a hitch's) per small step
LEAST_FOLD, MOST_FOLD = math.radians(5.0), math.radians(120.0)


@dataclass(frozen=True)
class Trailer:
    """``kind`` "semi" (rests on a fifth wheel), "drawbar" (a turning front axle on a bar) or "centre" (its axles in the middle, a stiff
    bar). ``axles`` = metres behind the kingpin, the coupling or – drawbar – the front axle, so x is negative; ``bar`` = from the hook
    to the front axle. ``fold``, ``bar_fold`` = the largest angle to what pulls it."""
    title: str
    kind: str
    axles: tuple
    front: float                    # m, body ahead of x = 0 (behind it: negative)
    rear: float                     # m, body behind the last axle
    width: float = 2.55
    fold: float = math.radians(85.0)
    bar: float = 0.0
    front_axle: Axle | None = None
    bar_fold: float = math.radians(70.0)
    hook: float | None = None       # x of its own hook for the next one (None: at the body's rear end)
    fifth: float | None = None      # x of a fifth wheel of its own, for a second semi-trailer

    def __post_init__(self):
        if self.kind not in ("semi", "drawbar", "centre"):
            raise ValueError("A trailer is a semi-trailer, one on a drawbar or one with its axles in the middle.")
        if not self.axles:
            raise ValueError("A trailer needs at least one axle.")
        if -Chassis(tuple(self.axles)).line <= 0.0:
            raise ValueError("A trailer's axles lie behind the place it hangs on.")
        if self.kind == "drawbar" and (self.bar <= 0.0 or self.front_axle is None):
            raise ValueError("A trailer on a drawbar needs a bar and a front axle.")
        for q in (self.fold, self.bar_fold):
            if not LEAST_FOLD <= q <= MOST_FOLD:
                raise ValueError("A trailer folds between 5° and 120°.")


class Unit:
    """One part of the train that keeps its own heading. ``reference`` (x from its hitch) is the point its track belongs to."""

    kind, crab_max, rate = "trailer", 0.0, 0.0

    def __init__(self, name: str, chassis: Chassis, fold: float, front: float, rear: float, width: float, hook: float,
                 fifth: float | None = None):
        self.name, self.chassis, self.fold, self.width = name, chassis, fold, width
        self.line = chassis.line
        self.pull = -self.line                                    # from its hitch to the middle of its axles
        self.reference = (self.line, 0.0, 0.0)
        self.ends = (front - self.line, self.line - (min(a.x for a in chassis.axles) - rear))
        self.length = self.ends[0] + self.ends[1]
        self._hook, self._fifth = hook, fifth

    def outline(self) -> list:
        a, b, w = self.ends[0], -self.ends[1], self.width / 2
        return [(a, w), (b, w), (b, -w), (a, -w)]

    def hitch(self, semi: bool = False) -> tuple:
        if semi and self._fifth is None:
            raise ValueError(f"{self.name} has no fifth wheel: a second semi-trailer needs one, or take a trailer on a drawbar.")
        return ((self._fifth if semi else self._hook) - self.line, 0.0)


def units(trailer: Trailer) -> list:
    """Its units from front to rear."""
    last = min(a.x for a in trailer.axles) - trailer.rear
    hook = last if trailer.hook is None else trailer.hook
    body = Unit(trailer.title, Chassis(tuple(replace(a, steer=0.0) for a in trailer.axles)), trailer.fold, trailer.front,
                trailer.rear, trailer.width, hook, trailer.fifth)
    if trailer.kind != "drawbar":
        return [body]
    a = replace(trailer.front_axle, x=-trailer.bar, steer=0.0)
    dolly = Unit(f"{trailer.title}, front axle", Chassis((a,)), trailer.bar_fold, 0.0, a.r, a.track, -trailer.bar)
    return [dolly, body]


def _train(model, trailers) -> tuple:
    """(units, where each hangs on the one before: (ahead, left) of that one's reference point, what each belongs to)."""
    if isinstance(trailers, Trailer):
        trailers = (trailers,)
    trailers = list(trailers)
    if not 1 <= len(trailers) <= 2 or not all(isinstance(q, Trailer) for q in trailers):
        raise ValueError("One or two trailers hang behind each other.")
    out, at, of, before = [], [], [], model
    for i, q in enumerate(trailers):
        for unit in units(q):
            at.append(before.hitch(q.kind == "semi"))
            out.append(unit)
            of.append(i)
            before = unit
    return out, at, of


def standing(model, trailers, bend: float) -> list | None:
    """The angle at every hitch (rad, a unit's heading less that of the one before; a bend to the left: +… −) once the train goes
    round a steady circle, ``bend`` = 1/m of the leader. None: the circle is tighter than the train can follow."""
    us, at, _of = _train(model, trailers)
    return _standing(us, at, bend)


def _standing(us, at, bend: float) -> list | None:
    if abs(bend) < 1e-9:
        return [0.0] * len(us)
    R, out = 1.0 / bend, []
    for u, (hx, hy) in zip(us, at):
        d2 = hx * hx + (R - hy) ** 2                              # the hitch -> the middle of the circle
        if d2 <= u.pull ** 2:
            return None
        R1 = math.copysign(math.sqrt(d2 - u.pull ** 2), R)
        out.append(D.wrap(math.atan2(R - hy, -hx) - math.atan2(R1, -u.pull)))
        R = R1
    return out


def tightest(model, trailers) -> float:
    """The tightest circle of the leader (m, radius) that the whole train follows without folding too far."""
    us, at, _of = _train(model, trailers)

    def fits(b):
        q = _standing(us, at, b)
        return q is not None and all(abs(a) <= u.fold for a, u in zip(q, us))
    lo, hi = 0.0, 1.0 / max(model.limits(0.0).r_min, 0.1)
    if fits(hi):
        return 1.0 / hi
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if fits(mid) else (lo, mid)
    return 1.0 / lo


class Follower:
    """The train behind a leader, one place at a time. ``step(x, y, heading)`` = where the leader (its reference point) is now;
    ``places`` = (x, y, heading) of every unit, ``angles`` = at every hitch, ``jammed`` = which are at their end, ``lost`` = the first
    hitch stands further than steering can bring back while reversing: only going ahead straightens it."""

    def __init__(self, model, trailers, x: float, y: float, heading: float, angles=None):
        self.units, self.at, self.of = _train(model, trailers)
        n = len(self.units)
        angles = [0.0] * n if angles is None else [D.number(a, "How a trailer stands is an angle.") for a in angles]
        if len(angles) != n:
            raise ValueError(f"This train has {n} hitches: give an angle for each.")
        self._pull = [u.pull for u in self.units]
        self._fold = [u.fold for u in self.units]
        b = max(model.limits(0.0).r_min, 0.0)
        most = _standing(self.units, self.at, 1.0 / b) if b > 1e-3 else None
        self.back_most = min(abs(most[0]), self._fold[0]) if most else self._fold[0]
        self.x, self.y, self.heading = float(x), float(y), float(heading)
        self.h, self.places = [], []
        h = self.heading
        for a, f in zip(angles, self._fold):
            h += max(-f, min(f, D.wrap(a)))
            self.h.append(h)
        self.jammed = [False] * n
        self._put()

    def _put(self) -> None:
        x, y, c, s = self.x, self.y, math.cos(self.heading), math.sin(self.heading)
        out = []
        for (hx, hy), L, h in zip(self.at, self._pull, self.h):
            X, Y = x + c * hx - s * hy, y + s * hx + c * hy
            c, s = math.cos(h), math.sin(h)
            x, y = X - L * c, Y - L * s
            out.append((x, y, h))
        self.places = out

    @property
    def angles(self) -> list:
        before, out = self.heading, []
        for h in self.h:
            out.append(h - before)
            before = h
        return out

    @property
    def lost(self) -> bool:
        return abs(self.angles[0]) > self.back_most + 1e-6

    def state(self) -> tuple:
        """For "go back 5 s": hand it to ``restore``."""
        return self.x, self.y, self.heading, tuple(self.h), tuple(self.jammed)

    def restore(self, state: tuple) -> None:
        self.x, self.y, self.heading, h, j = state
        self.h, self.jammed = list(h), list(j)
        self._put()

    def step(self, x: float, y: float, heading: float) -> list:
        """On to the leader's next place, along the arc between the two. Returns ``places``."""
        dx, dy, dh = x - self.x, y - self.y, heading - self.heading
        far = math.hypot(dx, dy)
        n = max(1, math.ceil((far + abs(dh) * abs(self.at[0][0])) / STEP), math.ceil(abs(dh) / 0.02))
        way, half = math.atan2(dy, dx), 0.5 * dh
        full = math.sin(half)
        x0, y0, h0 = self.x, self.y, self.heading
        self.jammed = [False] * len(self.h)
        for i in range(1, n + 1):
            f = i / n
            if i == n:
                self.x, self.y, self.heading = x, y, heading
            else:
                part = far * (math.sin(f * half) / full if abs(full) > 1e-9 else f)
                a = way - half + f * half
                self.x, self.y, self.heading = x0 + part * math.cos(a), y0 + part * math.sin(a), h0 + f * dh
            self._small()
        return self.places

    def _small(self) -> None:
        x, y, before = self.x, self.y, self.heading
        c, s = math.cos(before), math.sin(before)
        out = []
        for i, ((hx, hy), L, most) in enumerate(zip(self.at, self._pull, self._fold)):
            X, Y = x + c * hx - s * hy, y + s * hx + c * hy
            ox, oy, h = self.places[i]
            ox, oy = ox + L * math.cos(h), oy + L * math.sin(h)   # where its hitch was
            dx, dy = X - ox, Y - oy
            d = math.hypot(dx, dy)
            if d > 1e-12:                                         # tan of half the angle shrinks by exp(-d / L)
                way = math.atan2(dy, dx)
                q = 0.5 * D.wrap(h - way)
                h += D.wrap(way + 2.0 * math.atan2(math.sin(q) * math.exp(-d / L), math.cos(q)) - h)
            if abs(h - before) > most:
                h = before + math.copysign(most, h - before)
                self.jammed[i] = True
            c, s = math.cos(h), math.sin(h)
            x, y, before = X - L * c, Y - L * s, h
            self.h[i] = h
            out.append((x, y, h))
        self.places = out


@dataclass
class Behind:
    """``units`` and their ``tracks`` (each of its own reference point), ``angles`` (frames x hitches, rad), ``folds`` = the first time each
    jams: (seconds, metres backwards till then, which hitch); ``notes`` for the panel."""
    units: list
    tracks: list
    angles: np.ndarray
    folds: list = field(default_factory=list)
    notes: list = field(default_factory=list)


def behind(model, track: Track, trailers, angles=None) -> Behind:
    """Every part of one or two ``trailers`` behind ``track`` (a plan of ``model``). ``angles`` = how it stands at first (None: in line)."""
    us, _at, of = _train(model, trailers)
    names = [q.title for q in ((trailers,) if isinstance(trailers, Trailer) else trailers)]
    n = len(track)
    if n == 0:
        return Behind(us, [replace(track, notes=[]) for _ in us], np.zeros((0, len(us))))
    X, Y, H, U, T = (np.asarray(q, float).tolist() for q in (track.x, track.y, track.heading, track.u, track.t))
    f = Follower(model, trailers, X[0], Y[0], H[0], angles)
    rows, ang, folds, seen, astern, lost = [f.places], [f.angles], [], set(), 0.0, None
    for i in range(1, n):
        way = math.hypot(X[i] - X[i - 1], Y[i] - Y[i - 1])
        back = U[i] + U[i - 1] < 0.0
        astern = astern + way if back else 0.0 if way > 1e-6 else astern
        rows.append(f.step(X[i], Y[i], H[i]))
        ang.append(f.angles)
        for k, j in enumerate(f.jammed):
            if j and k not in seen:
                seen.add(k)
                folds.append((T[i], astern, k))
        if lost is None and back and way > 1e-6 and f.lost and not f.jammed[0]:
            lost = (T[i], astern)
    a = np.array(rows)                                            # frames x units x (x, y, heading)
    dt = 1.0 / track.fps
    z = np.zeros(n)
    out = []
    for k in range(len(us)):
        x, y, h = a[:, k].T
        vx, vy = (np.gradient(x, dt), np.gradient(y, dt)) if n > 1 else (z, z)
        c, s = np.cos(h), np.sin(h)
        out.append(replace(track, x=x, y=y, heading=h, u=vx * c + vy * s, v=vy * c - vx * s,
                           r=np.gradient(h, dt) if n > 1 else z.copy(), notes=[],
                           **{q: z.copy() for q in ("go", "steer", "side", "spin", "ap_go", "ap_steer", "ap_side", "ap_spin", "off",
                                                    "flow_x", "flow_y")}))
    return Behind(us, out, np.array(ang), folds, _notes(us, of, names, folds, lost))


def _notes(us, of, names, folds, lost) -> list:
    out, told = [], set()
    for t, back, k in folds:
        if of[k] in told:
            continue
        told.add(of[k])
        what = f"At {t:.1f} s {'the trailer' if len(names) == 1 else f'trailer {of[k] + 1}'} folds too far (more than {math.degrees(us[k].fold):.0f}°)"
        out.append(f"{what}, {D.length_text(back)} into reversing: drive ahead before that, or steer against it earlier." if back > 0.0
                   else f"{what}: the bend is too tight for it, make it wider.")
    if lost is not None:
        out.append(f"From {lost[0]:.1f} s ({D.length_text(lost[1])} into reversing) steering cannot straighten the trailer any more: drive ahead "
                   f"a little there.")
    return out


# =====================================================================================================================
# the trailers of the list (which sizes are published and which our own choice: CORE-API.md)
# =====================================================================================================================

def _group(*xs, track=2.04, r=0.52, twin=False) -> tuple:
    return tuple(Axle(-x, track, r=r, twin=twin) for x in xs)


TRAILERS = {q.title: q for q in (
    Trailer("Semi-trailer", "semi", _group(6.39, 7.70, 9.01), 1.60, 2.99),
    Trailer("Short semi-trailer with a fifth wheel", "semi", _group(5.40, 6.71), 1.20, 0.60, fifth=-6.20),
    Trailer("Trailer on a drawbar", "drawbar", _group(4.60, track=1.85, r=0.45, twin=True), 1.20, 1.60,
            bar=2.40, front_axle=Axle(0.0, 1.85, r=0.45, twin=True)),
    Trailer("Trailer, axles in the middle", "centre", _group(5.34, 6.65, r=0.45), -1.80, 2.70, fold=math.radians(60.0)),
    Trailer("Car trailer", "centre", _group(3.20, track=1.60, r=0.31), -1.20, 1.25, width=1.75, fold=math.radians(70.0)),
)}
