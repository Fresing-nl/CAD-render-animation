"""Trailers behind whatever drives: a semi-trailer, one on a drawbar, one or two behind each other (task 0846b), and trailers that
steer (task 0884b: ``Steering``).

No Blender. ``behind(model, track, trailers)`` = the track of every part of the train, worked out from the leader's; ``Follower`` = the
same step by step while somebody drives (0846d). ``tasks/0846/CORE-API.md``, "How each kind drives".

The axles of a trailer that does not steer only ever roll along its own heading (a tractrix, as ``drive_plan.towed``); here in small
steps along the arc the leader drove, with a largest angle at every hitch: past it the trailer jams against what pulls it. Reversing pushes it, so it
folds unless it is steered against – ``Behind.notes`` says when and after how many metres.

A trailer is one or two **units**: its body, and before it the turning front axle when it hangs on a drawbar. A unit has a
``chassis``, so ``drive_car.wheels(unit, its track)`` gives its wheels. Frame of a unit: x ahead, y left, x = 0 its hitch.

**Steering.** The axles of a trailer that steers are set so that all its wheels roll about one point: it lies beside the trailer's
*line* (x0), and an axle at x stands at atan((x - x0) k), ``k`` = the bend that belongs to the angle at the hitch (``_led``). So a ratio
per axle, ``(x0 - x) / -x0`` of the angle at the king pin while that is small, says it all; k stops where the first wheel reaches
its end. Where the axles do not agree (steered by hand, at their end, one that follows by itself), the trailer goes the way their middle
goes and the others slide a little – as in life. ``core/drive_swept.py`` = the room a train needs, ``core/drive_back.py`` = reversing.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import drive as D
from .drive_car import STEEPEST, Axle, Chassis
from .drive_plan import Track

STEP = 0.05                       # m of the leader's way (and of a hitch's) per small step
LEAST_FOLD, MOST_FOLD = math.radians(5.0), math.radians(120.0)
CASTOR = 0.5                      # rad per metre rolled: how fast an axle that follows by itself swings round
KINDS = {"stiff": "Stiff axles", "self": "Follows by itself", "led": "Led by the king pin", "bogie": "Turning bogie",
         "lines": "Every line steers", "hand": "By hand"}


@dataclass(frozen=True)
class Steering:
    """How a trailer's axles steer. Which ones: those whose ``Axle.steer`` (the furthest a wheel turns) is above 0; "bogie": the whole
    group turns under the load, up to ``turn``, about ``pivot``.

    - "self": like a castor going ahead; locked straight in reverse and faster than ``lock_speed`` (m/s).
    - "led": by the angle at the hitch – the king pin, or on a drawbar trailer its front axle. "bogie": the same for the group.
    - "lines": every line, about one point; ``crab`` = the furthest all of them can stand the same way (0: not made for it).
    - "hand": only by hand. ``by_hand`` = the other kinds can be steered by hand on top (not "self").

    ``line`` = x of the line it turns about. None: the middle of its stiff axles; none is stiff: "lines" the middle of all, the
    others where the last axle takes ``share`` of the angle at the king pin."""
    kind: str
    share: float = 0.5
    line: float | None = None
    lock_speed: float = 40.0 / 3.6
    by_hand: bool = False
    crab: float = 0.0
    pivot: float | None = None
    turn: float = math.radians(60.0)

    def __post_init__(self):
        if not isinstance(self.kind, str) or self.kind not in KINDS:
            raise ValueError("A trailer's axles are stiff, follow by themselves, are led by the king pin, turn as a bogie, steer line by line "
                             "or are steered by hand.")
        for v in (self.share, self.lock_speed, self.crab, self.turn, *(q for q in (self.line, self.pivot) if q is not None)):
            D.number(v, "What a trailer's steering is made of are numbers.")
        if not 0.0 < self.share <= 2.0:
            raise ValueError("The last axle takes between nothing and twice the angle at the king pin.")
        if self.lock_speed <= 0.0:
            raise ValueError("The speed above which the axle is locked is above 0.")
        if not 0.0 < self.turn <= STEEPEST:
            raise ValueError(f"A bogie turns between 0° and {math.degrees(STEEPEST):.0f}°.")
        if not 0.0 <= self.crab <= math.radians(60.0):
            raise ValueError("Crab steering goes up to 60°.")
        if self.crab and self.kind != "lines":
            raise ValueError("Only a trailer on which every line steers can crab.")

    @property
    def handed(self) -> bool:
        return self.kind == "hand" or (self.by_hand and self.kind != "self")


@dataclass(frozen=True)
class Trailer:
    """``kind`` "semi" (rests on a fifth wheel), "drawbar" (a turning front axle on a bar), "centre" (its axles in the middle, a stiff
    bar) or "bar" (heavy modules: a bar without wheels, hinged at x = 0, that steers the lines). ``axles`` = metres behind the kingpin,
    the coupling, the hinge or – drawbar – the front axle, so x is negative; ``bar`` = from the hook to the front axle or the hinge.
    ``fold``, ``bar_fold`` = the largest angle to what pulls it. ``steering`` None = stiff axles. ``dolly`` = it only carries the front of
    the semi-trailer behind it (needs ``fifth``) and does not count as a trailer."""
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
    steering: Steering | None = None
    dolly: bool = False

    def __post_init__(self):
        if self.kind not in ("semi", "drawbar", "centre", "bar"):
            raise ValueError("A trailer is a semi-trailer, one on a drawbar or one with its axles in the middle.")
        if not self.axles:
            raise ValueError("A trailer needs at least one axle.")
        if -Chassis(tuple(self.axles)).line <= 0.0:
            raise ValueError("A trailer's axles lie behind the place it hangs on.")
        if self.dolly and self.fifth is None:
            raise ValueError("A dolly needs a fifth wheel for the trailer it carries.")
        for v in (self.front, self.rear, self.width, self.fold, self.bar, self.bar_fold, *(q for q in (self.hook, self.fifth) if q is not None)):
            D.number(v, "The sizes of a trailer are numbers.")
        how = self.steers
        if how != "stiff":
            _check_steering(self)
        if self.kind == "bar" and (self.bar <= 0.0 or how not in ("lines", "led") or not all(a.steer > 0.0 for a in self.axles)):
            raise ValueError("A bar without wheels steers the trailer: it needs a length, and every axle has to steer.")
        if self.kind == "drawbar" and (self.bar <= 0.0 or self.front_axle is None):
            raise ValueError("A trailer on a drawbar needs a bar and a front axle.")
        for q in (self.fold, self.bar_fold):
            if not LEAST_FOLD <= q <= MOST_FOLD:
                raise ValueError("A trailer folds between 5° and 120°.")

    @property
    def steers(self) -> str:
        """Its kind of steering ("stiff" when it has none)."""
        return "stiff" if self.steering is None else self.steering.kind


def _middle(xs) -> float:
    return sum(xs) / len(xs)


def _line_of(q: Trailer) -> float:
    """x of the line a trailer that steers turns about."""
    st = q.steering
    if st.line is not None:
        return st.line
    xs = [a.x for a in q.axles]
    if st.kind == "lines":
        return _middle(xs)
    stiff = [] if st.kind == "bogie" else [a.x for a in q.axles if a.steer <= 0.0]
    if stiff:
        return _middle(stiff)
    last = _pivot(q) if st.kind == "bogie" else min(xs)
    return last / (1.0 + st.share)


def _pivot(q: Trailer) -> float:
    return _middle([a.x for a in q.axles]) if q.steering.pivot is None else q.steering.pivot


def _check_steering(q: Trailer) -> None:
    st, n = q.steering, sum(a.steer > 0.0 for a in q.axles)
    if st.kind == "self" and not 0 < n < len(q.axles):
        raise ValueError("An axle that follows by itself needs a stiff one beside it, and a steering angle of its own.")
    if st.kind in ("led", "hand") and n == 0:
        raise ValueError("No axle of this trailer steers: give at least one a steering angle.")
    if st.kind == "lines" and n < len(q.axles):
        raise ValueError("Every line steers: give each a steering angle.")
    if st.kind == "bogie" and abs(_pivot(q) - _middle([a.x for a in q.axles])) > 0.5:
        raise ValueError("A bogie turns about the middle of its axles.")
    stiff = [a.x for a in q.axles if a.steer <= 0.0]
    if st.kind != "bogie" and stiff and abs(_line_of(q) - _middle(stiff)) > 0.05:
        raise ValueError("A trailer turns about the middle of its stiff axles: leave the line out, or let every axle steer.")
    if _line_of(q) >= -1e-6:
        raise ValueError("The line a trailer turns about lies behind the place it hangs on.")
    if st.kind != "bogie" and max(abs(a.x - _line_of(q)) for a in q.axles if a.steer > 0.0) < 0.05:
        raise ValueError("An axle that steers lies away from the line the trailer turns about.")
    if st.kind == "bogie" and abs(_pivot(q) - _line_of(q)) < 0.05:
        raise ValueError("A bogie that steers lies away from the line the trailer turns about.")
    if st.crab and max(_chassis(q).bends(st.crab)) <= 0.0:
        raise ValueError("The wheels do not turn far enough for that crab angle.")


def _chassis(q: Trailer) -> Chassis:
    """The axles that decide where a trailer that steers goes: its own; of a turning bogie one in its middle."""
    st = q.steering
    if st.kind == "bogie":
        return Chassis((Axle(_pivot(q), 0.0, st.turn),), _line_of(q))
    return Chassis(tuple(q.axles), _line_of(q))


def ratios(q: Trailer) -> list:
    """What each axle takes of the angle at the king pin while that is small: [(number of the axle, share)], + = against it, as
    the rods or the cylinders have to be made. A turning bogie: [(0, share)]."""
    if q.steers in ("stiff", "self", "hand"):
        return []
    x0 = _line_of(q)
    return [(0 if q.steers == "bogie" else i + 1, (x0 - a.x) / -x0) for i, a in enumerate(_chassis(q).axles) if a.steer > 0.0]


class _Law:
    """How the axles of one unit stand and where that takes it. ``x``, ``X`` = each axle from the hitch and from its line."""

    def __init__(self, q: Trailer):
        st = q.steering
        self.kind, self.st, self.chassis, self.x0 = st.kind, st, _chassis(q), _line_of(q)
        self.x = [a.x for a in self.chassis.axles]
        self.on = [a.steer > 0.0 for a in self.chassis.axles]
        self.X = [x - self.x0 if s else 0.0 for x, s in zip(self.x, self.on)]
        self.mean, self.meanX = _middle(self.x), _middle(self.X)
        self.free = [x for x, s in zip(self.x, self.on) if not s]                 # "self": the stiff ones
        self.most = [math.tan(a.steer) for a in self.chassis.axles]
        self.bends = self.chassis.bends()
        self.last = min((X for X, s in zip(self.X, self.on) if s), key=lambda v: v)
        self.last = self.last if abs(self.last) > 0.05 else max(self.X, key=abs)

    def limits(self, crab: float) -> tuple:
        return self.chassis.bends(crab) if crab else self.bends

    def bend(self, beta: float, e: float, hand: float, crab: float) -> tuple:
        """(the bend its axles are set for, whether they stand at their end) at ``beta`` = the angle of what pulls it, seen from it."""
        k = 0.0 if self.kind == "hand" else self.led(beta, e)
        if hand:
            k += math.tan(hand) / self.last
        lo, hi = self.limits(crab)
        return (max(lo, min(hi, k)), k > hi * 1.02 + 1e-9 or k < lo * 1.02 - 1e-9)

    def led(self, beta: float, e: float) -> float:
        return _led(beta, -self.x0, e)

    def tans(self, k: float, crab: float) -> list:
        if not crab:
            return [k * X for X in self.X]
        t, c = math.tan(crab), math.cos(crab)
        return [t + k * X / c if s else 0.0 for X, s in zip(self.X, self.on)]


def _led(beta: float, L: float, e: float) -> float:
    """The bend (1/m, + = left) a trailer goes round with ``beta`` between what pulls it and itself, when nothing slides: ``L`` = from its
    hitch to its line, ``e`` = its hitch ahead of the point of the puller that does not slide."""
    s, d = math.sin(beta), L * math.cos(beta) - e
    return s / d if d > 1e-6 else math.copysign(1e6, s)


class Unit:
    """One part of the train that keeps its own heading. ``reference`` (x from its hitch) is the point its track belongs to."""

    kind, crab_max, rate = "trailer", 0.0, 0.0

    law = None                        # how it steers (None: stiff axles, or none)
    on = "chain"                      # "chain" = pulled along; "bogie" = turns under the unit before it; "bar" = a bar without wheels
    stands = None                     # frames x axles: how every axle stands (rad, + = left), once ``behind`` worked it out

    def __init__(self, name: str, chassis: Chassis | None, fold: float, front: float, rear: float, width: float, hook: float,
                 fifth: float | None = None, law: _Law | None = None, line: float | None = None, last: float | None = None):
        self.name, self.chassis, self.fold, self.width = name, chassis, fold, width
        self.line = chassis.line if line is None else line
        if law is not None:
            self.law = law
        self.pull = -self.line                                    # from its hitch to the middle of its axles
        self.reference = (self.line, 0.0, 0.0)
        self.ends = (front - self.line, self.line - ((min(a.x for a in chassis.axles) if last is None else last) - rear))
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
    if trailer.steers != "stiff":
        return _steered_units(trailer, hook)
    body = Unit(trailer.title, Chassis(tuple(replace(a, steer=0.0) for a in trailer.axles)), trailer.fold, trailer.front,
                trailer.rear, trailer.width, hook, trailer.fifth)
    if trailer.kind != "drawbar":
        return [body]
    return [_front(trailer), body]


def _front(trailer: Trailer) -> Unit:
    a = replace(trailer.front_axle, x=-trailer.bar, steer=0.0)
    return Unit(f"{trailer.title}, front axle", Chassis((a,)), trailer.bar_fold, 0.0, a.r, a.track, -trailer.bar)


def _steered_units(q: Trailer, hook: float) -> list:
    law, out = _Law(q), []
    if q.kind == "drawbar":
        out.append(_front(q))
    elif q.kind == "bar":
        bar = Unit(f"{q.title}, bar", None, q.fold, 0.0, 0.0, 0.2, -q.bar, line=-q.bar, last=-q.bar)
        bar.on = "bar"
        out.append(bar)
    last = min(a.x for a in q.axles)
    bogie = law.kind == "bogie"
    out.append(Unit(q.title, None if bogie else law.chassis, q.fold, q.front, q.rear, q.width, hook, q.fifth, law, law.x0, last))
    if bogie:                                                     # its frame: x = 0 the pivot
        at = law.x[0]
        ax = tuple(replace(a, x=a.x - at, steer=0.0) for a in q.axles)
        wide = max(a.track for a in ax)
        b = Unit(f"{q.title}, bogie", Chassis(ax, 0.0), q.steering.turn, max(a.x + a.r for a in ax), max(a.r for a in ax), wide, 0.0,
                 line=0.0)
        b.on = "bogie"
        out.append(b)
    return out


def _train(model, trailers) -> tuple:
    """(units, where each hangs on the one before: (ahead, left) of that one's reference point, what each belongs to). A turning
    bogie hangs under its load, the next trailer on the load, not on the bogie."""
    trailers = [trailers] if isinstance(trailers, Trailer) else _rows(trailers, "One or two trailers hang behind each other.")
    if not all(isinstance(q, Trailer) for q in trailers) or not 1 <= sum(not q.dolly for q in trailers) <= 2:
        raise ValueError("One or two trailers hang behind each other.")
    for q, then in zip(trailers, trailers[1:] + [None]):
        if q.dolly and (then is None or then.dolly or then.kind != "semi"):
            raise ValueError("A dolly carries the front of a semi-trailer: put one behind it.")
    out, at, of, before = [], [], [], model
    for i, q in enumerate(trailers):
        for unit in units(q):
            at.append((unit_pivot(before), 0.0) if unit.on == "bogie" else before.hitch(q.kind == "semi"))
            if unit.law is not None and unit.law.kind in ("led", "lines", "bogie") and unit.pull - at[-1][0] < 0.15 * unit.pull:
                raise ValueError("The place it hangs on lies further ahead of the wheels that pull it than this trailer is long: axles led by the "
                                 "king pin cannot follow that. Give it a longer trailer, or stiff axles.")
            out.append(unit)
            of.append(i)
            if unit.on != "bogie":
                before = unit
    return out, at, of


def _rows(v, words: str) -> list:
    """``v`` as a list, or a ValueError that says ``words``."""
    if isinstance(v, (str, bytes)):
        raise ValueError(words)
    try:
        return list(v)
    except TypeError:
        raise ValueError(words) from None


def unit_pivot(load: Unit) -> float:
    """Metres from a load's reference point ahead to the pivot of the bogie under it."""
    return load.law.x[0] - load.line


def standing(model, trailers, bend: float) -> list | None:
    """The angle at every hitch (rad, a unit's heading less that of the one before; a bend to the left: +… −; of a turning bogie its angle
    to the load) once the train goes round a steady circle, ``bend`` = 1/m of the leader, nothing steered by hand. None: the
    circle is tighter than the train can follow."""
    us, at, _of = _train(model, trailers)
    return _standing(us, at, D.number(bend, "A bend is a number, 1 / its radius."))


def _standing(us, at, bend: float, back: bool = False) -> list | None:
    """``back``: with the axles that follow by themselves locked."""
    if abs(bend) < 1e-9:
        return [0.0] * len(us)
    a, b, out = 0.0, 1.0 / bend, []                               # the middle of the circle from the reference point of the one before
    k = 0
    while k < len(us):
        u, (hx, hy) = us[k], at[k]
        if u.on == "bar":
            q = _standing_bar(u, us[k + 1], a - hx, b - hy)
            if q is None:
                return None
            (one, two), (cx, cy) = q
            out += [one, two]
            u, k = us[k + 1], k + 2
        else:
            c = _centre(u, hx, a - hx, b - hy, math.copysign(1.0, bend), back)
            if c is None:
                return None
            cx, cy = c
            out.append(D.wrap(math.atan2(b - hy, a - hx) - math.atan2(cy, cx)))
            k += 1
            if k < len(us) and us[k].on == "bogie":               # it stands the way its pivot goes
                out.append(math.atan((u.law.x[0] - cx) / cy))
                k += 1
        a, b = cx - u.line, cy
    return out


def _centre(u: Unit, e: float, ax: float, ay: float, sign: float, back: bool) -> tuple | None:
    """The middle of the circle in the frame of a unit (x = 0 its hitch); (ax, ay) = the same from its hitch in the frame of what pulls it."""
    d2 = ax ** 2 + ay ** 2

    def on(x, m=0.0):                                             # the axles whose middle is x stand at atan(m) in the middle
        far = math.sqrt(d2 * (1.0 + m * m))
        if far <= abs(x):
            return None
        q = math.atan(m) + sign * math.acos(x / far)
        return math.sqrt(d2) * math.cos(q), math.sqrt(d2) * math.sin(q)
    law = u.law
    if law is None or law.kind == "hand" or (law.kind == "self" and back):
        x = -u.pull if law is None else law.mean
        return None if d2 <= x * x else (x, math.copysign(math.sqrt(d2 - x * x), sign))
    if law.kind == "self":
        held = {}                                                 # axles at their end drag along
        for _ in range(len(law.x) + 1):
            n = len(law.free) + len(held)
            c = on((sum(law.free) + sum(law.x[i] for i in held)) / n, sum(held.values()) / n)
            if c is None or c[1] * sign <= 0.0:
                return None
            new = {i: math.copysign(law.most[i], (x - c[0]) / c[1]) for i, x in enumerate(law.x)
                   if law.on[i] and abs((x - c[0]) / c[1]) > law.most[i]}
            if new.keys() <= held.keys():
                return c
            held.update(new)
        return c
    lo, hi = law.bends
    if d2 > law.x0 ** 2:
        cy = math.copysign(math.sqrt(d2 - law.x0 ** 2), sign)
        if lo <= 1.0 / cy <= hi:
            return law.x0, cy
    k = hi if sign > 0 else lo                                    # at their end: only where the hitch does ask for as much
    c = on(law.mean, k * law.meanX)
    if c is None or c[1] * sign <= 0.0:
        return None
    beta = D.wrap(math.atan2(c[1], c[0]) - math.atan2(ay, ax))
    return c if beta * sign > 0.0 and law.led(beta, e) * sign >= k * sign * (1.0 - 1e-9) else None


def _standing_bar(bar: Unit, body: Unit, a: float, b: float) -> tuple | None:
    """A trailer steered by its bar on a circle whose middle lies at (a, b) from the hook: ((angle of the bar, of the body), the middle seen
    from the hinge)."""
    law, far = body.law, math.hypot(a, b)
    sign = math.copysign(1.0, b)

    def at(g):                                                    # the bar at g to the body -> the hook's distance from the middle
        k = sign * abs(law.bend(sign * g, 0.0, 0.0, 0.0)[0])
        cy = 1.0 / k if abs(k) > 1e-12 else sign * 1e12
        hx, hy = bar.pull * math.cos(g), sign * bar.pull * math.sin(g)
        return math.hypot(law.x0 - hx, cy - hy), cy, hx, hy
    lo, hi = 0.0, min(body.fold, math.radians(89.0))
    if at(hi)[0] > far:
        return None
    for _ in range(60):
        g = 0.5 * (lo + hi)
        lo, hi = (g, hi) if at(g)[0] > far else (lo, g)
    _d, cy, hx, hy = at(hi)
    h = math.atan2(b, a) - math.atan2(cy - hy, law.x0 - hx)       # the body's heading, seen from what pulls it
    return (D.wrap(h + sign * hi), -sign * hi), (law.x0, cy)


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
    ``places`` = (x, y, heading) of every unit, ``angles`` = at every hitch, ``stands`` = how every axle of a unit that steers stands (rad,
    + = left; None: it does not), ``jammed`` = which are at their end, ``at_end`` = whose axles are, ``lost`` = the first hitch stands
    further than steering can bring back while reversing: only going ahead straightens it."""

    def __init__(self, model, trailers, x: float, y: float, heading: float, angles=None):
        self.units, self.at, self.of = _train(model, trailers)
        n = len(self.units)
        angles = [0.0] * n if angles is None else [D.number(a, "How a trailer stands is an angle.")
                                                   for a in _rows(angles, "How a train stands is a list of angles, one for each hitch.")]
        if len(angles) != n:
            raise ValueError(f"This train has {n} hitches: give an angle for each.")
        self._pull = [u.pull for u in self.units]
        self._ahead = [hx for hx, _hy in self.at]                 # each hitch ahead of the point of the puller that does not slide
        for i, u in enumerate(self.units[:-1]):
            if u.law is not None and u.law.kind == "hand" and self.units[i + 1].on == "chain":
                self._ahead[i + 1] += u.line - u.law.mean
        self._fold = [u.fold for u in self.units]
        b = max(model.limits(0.0).r_min, 0.0)
        most = _standing(self.units, self.at, 1.0 / b, True) if b > 1e-3 else None
        self.back_most = min(abs(most[0]), self._fold[0]) if most else self._fold[0]
        self.x, self.y, self.heading = (D.number(v, "Where the vehicle stands are numbers.") for v in (x, y, heading))
        self.h, self.places = [], []
        self.hand = [(0.0, 0.0)] * (self.of[-1] + 1)
        h = self.heading
        for u, a, f in zip(self.units, angles, self._fold):
            q = h + max(-f, min(f, D.wrap(a)))
            self.h.append(q)
            h = h if u.on == "bogie" else q
        self.jammed, self.at_end = [False] * n, [False] * n
        self.stands = [None if u.law is None else [0.0] * len(u.law.x) for u in self.units]
        self._steers = any(q is not None for q in self.stands)
        self.fast, self.locked = 0.0, False
        self._set()
        self._put()

    def _set(self) -> None:
        """The axles that are led stand as the angles at the hitches say."""
        if not self._steers:
            return
        before = self.heading
        for i, u in enumerate(self.units):
            if u.on == "bogie":
                self.h[i] = self.h[i - 1] + self.stands[i - 1][0]
                continue
            if u.law is not None and u.law.kind != "self":
                self._stand(i, u.law, before - self.h[i], 0.0 if i and self.units[i - 1].on == "bar" else self._ahead[i])
            before = self.h[i]

    def _put(self) -> None:
        x, y, c, s = self.x, self.y, math.cos(self.heading), math.sin(self.heading)
        out = []
        for u, (hx, hy), L, h in zip(self.units, self.at, self._pull, self.h):
            X, Y = x + c * hx - s * hy, y + s * hx + c * hy
            if u.on == "bogie":
                out.append((X, Y, h))
                continue
            c, s = math.cos(h), math.sin(h)
            x, y = X - L * c, Y - L * s
            out.append((x, y, h))
        self.places = out

    @property
    def angles(self) -> list:
        before, out = self.heading, []
        for u, h in zip(self.units, self.h):
            out.append(h - before)
            before = before if u.on == "bogie" else h
        return out

    @property
    def lost(self) -> bool:
        return abs(self.angles[0]) > self.back_most + 1e-6

    def state(self) -> tuple:
        """For "go back 5 s": hand it to ``restore``."""
        return (self.x, self.y, self.heading, tuple(self.h), tuple(self.jammed), tuple(self.hand), tuple(self.at_end),
                tuple(None if q is None else tuple(q) for q in self.stands))

    def restore(self, state: tuple) -> None:
        self.x, self.y, self.heading, h, j, hand, end, stands = state
        self.h, self.jammed, self.hand, self.at_end = list(h), list(j), list(hand), list(end)
        self.stands = [None if q is None else list(q) for q in stands]
        self._put()

    def step(self, x: float, y: float, heading: float, speed: float = 0.0, hand=None) -> list:
        """On to the leader's next place, along the arc between the two. Returns ``places``. ``speed`` (m/s) matters to axles that follow by
        themselves; ``hand`` = per trailer how its rear is steered by hand now: None, an angle (how its last axle would stand,
        + = left) or (angle, crab angle)."""
        dx, dy, dh = x - self.x, y - self.y, heading - self.heading
        far = math.hypot(dx, dy)
        if not math.isfinite(far + dh + speed):
            raise ValueError("Where the vehicle goes and how fast are numbers.")
        n = max(1, math.ceil((far + abs(dh) * abs(self.at[0][0])) / STEP), math.ceil(abs(dh) / 0.02))
        way, half = math.atan2(dy, dx), 0.5 * dh
        full = math.sin(half)
        x0, y0, h0 = self.x, self.y, self.heading
        self.jammed = [False] * len(self.h)
        was = self.hand
        to = was if hand is None else self._hands(hand)
        self.fast = speed
        for i in range(1, n + 1):
            f = i / n
            h_was = self.heading
            if i == n:
                self.x, self.y, self.heading = x, y, heading
            else:
                part = far * (math.sin(f * half) / full if abs(full) > 1e-9 else f)
                a = way - half + f * half
                self.x, self.y, self.heading = x0 + part * math.cos(a), y0 + part * math.sin(a), h0 + f * dh
            if to is not was:
                self.hand = to if i == n else [(p + (r - p) * f, q + (t - q) * f) for (p, q), (r, t) in zip(was, to)]
            self._small(h_was)
        return self.places

    def _hands(self, hand) -> list:
        hand = _rows(hand, "Give for each trailer how it is steered by hand, or None.")
        if len(hand) != len(self.hand):
            raise ValueError(f"Give for each of the {len(self.hand)} trailers how it is steered by hand, or None.")
        out, laws = [], {self.of[i]: u for i, u in enumerate(self.units) if u.law is not None}
        for i, q in enumerate(hand):
            q = (0.0, 0.0) if q is None else tuple(q) if isinstance(q, (tuple, list, np.ndarray)) else (q, 0.0)
            if len(q) != 2:
                raise ValueError("Steering by hand is an angle, or an angle and a crab angle.")
            steer, crab = q
            steer, crab = (D.number(v, "Steering by hand is an angle.") for v in (steer, crab))
            if steer or crab:
                law = laws[i].law if i in laws else None
                if law is None or (steer and not law.st.handed):
                    raise ValueError("This trailer cannot be steered by hand: give it axles that can.")
                if abs(crab) > law.st.crab + 1e-9:
                    raise ValueError("This trailer is not made to crab." if not law.st.crab else
                                     f"This trailer crabs up to {math.degrees(law.st.crab):.0f}°.")
                steer = max(-STEEPEST, min(STEEPEST, steer))
            out.append((steer, crab))
        return out

    def _small(self, h_was: float) -> None:
        """One small step; ``h_was`` = the leader's heading before it."""
        x, y, before = self.x, self.y, self.heading
        c, s = math.cos(before), math.sin(before)
        out, bar = [], None
        for i, ((hx, hy), L, most) in enumerate(zip(self.at, self._pull, self._fold)):
            u = self.units[i]
            X, Y = x + c * hx - s * hy, y + s * hx + c * hy
            ox, oy, h = self.places[i]
            if u.on == "bogie":
                self.h[i] = h = before + self.stands[i - 1][0]
                out.append((X, Y, h))
                continue
            if u.on == "bar":                                     # it goes where its trailer lets it
                bar = i, X, Y, before
                out.append(None)
                continue
            was = h
            if bar is not None:
                j, X, Y, pulls = bar
                hb, h, x, y = self._barred(j, i, X, Y, pulls)
                self.h[j], out[j] = hb, (X - self._pull[j] * math.cos(hb), Y - self._pull[j] * math.sin(hb), hb)
                c, s, before, bar = math.cos(h), math.sin(h), h, None
                self.h[i] = h
                out.append((x, y, h))
                h_was = was
                continue
            ox, oy = ox + L * math.cos(h), oy + L * math.sin(h)   # where its hitch was
            dx, dy = X - ox, Y - oy
            d = math.hypot(dx, dy)
            if u.law is not None:
                h = self._steered(i, u.law, h, d, math.atan2(dy, dx), h_was, before, self._ahead[i])
            elif d > 1e-12:                                       # tan of half the angle shrinks by exp(-d / L)
                way = math.atan2(dy, dx)
                q = 0.5 * D.wrap(h - way)
                h += D.wrap(way + 2.0 * math.atan2(math.sin(q) * math.exp(-d / L), math.cos(q)) - h)
            if abs(h - before) > most:
                h = before + math.copysign(most, h - before)
                self.jammed[i] = True
            if u.law is not None and u.law.kind != "self":
                self._stand(i, u.law, before - h, self._ahead[i])
            c, s = math.cos(h), math.sin(h)
            x, y, before = X - L * c, Y - L * s, h
            self.h[i] = h
            h_was = was
            out.append((x, y, h))
        self.places = out

    def _steered(self, i, law, h, d, way, h_was, before, e) -> float:
        """The heading of a trailer that steers once its hitch went ``d`` in the direction ``way``. With its axles' middle at x and their
        mean tangent tan(a), its heading goes round as that of a stiff one whose heading is h + a and whose length is
        -x cos(a): solved exactly for the angles half-way."""
        hand, crab = self.hand[self.of[i]]
        if law.kind == "self":
            if d > 1e-12:
                x, m = self._follows(i, law, D.wrap(way - h), d)
                h = _towards(h, way, d, -x, math.atan(m))
            return h
        if d > 1e-12:
            k = law.bend(h_was - h, e, hand, crab)[0]
            m = _middle(law.tans(k, crab))
            mid = _towards(h, way, 0.5 * d, -law.mean, math.atan(m))
            k = law.bend(0.5 * (h_was + before) - mid, e, hand, crab)[0]
            h = _towards(h, way, d, -law.mean, math.atan(_middle(law.tans(k, crab))))
        return h

    def _stand(self, i, law, beta, e) -> None:
        hand, crab = self.hand[self.of[i]]
        k, self.at_end[i] = law.bend(beta, e, hand, crab)
        self.stands[i] = [math.atan(t) for t in law.tans(k, crab)]

    def _follows(self, i, law, q, d) -> tuple:
        """An axle that follows by itself, its hitch going ``d`` at the angle ``q`` to the trailer: (the middle of the axles that hold, their mean
        tangent). Going ahead it takes no part until it is at its end; locked it holds, once it has swung back to straight."""
        stands, vx, vy = self.stands[i], math.cos(q), math.sin(q)
        locked = self.locked or vx < 0.0 or self.fast > law.st.lock_speed
        self.at_end[i] = False
        held = {} if not locked else {j: math.tan(stands[j]) for j, o in enumerate(law.on) if o}
        for _ in range(len(law.x) + 1):
            n = len(law.free) + len(held)
            x, m = (sum(law.free) + sum(law.x[j] for j in held)) / n, sum(held.values()) / n
            if locked:
                break
            r = (vx * m - vy) / x                                 # its turn per metre of the hitch's way
            to = {j: vy + r * law.x[j] for j, o in enumerate(law.on) if o}
            new = {j: math.copysign(law.most[j], t) for j, t in to.items() if j not in held and abs(t) > law.most[j] * max(vx, 1e-9)}
            if not new:
                break
            held.update(new)
        for j, o in enumerate(law.on):
            if o:
                goal = 0.0 if locked else math.atan(held[j]) if j in held else math.atan2(to[j], max(vx, 1e-9))
                stands[j] += max(-CASTOR * d, min(CASTOR * d, goal - stands[j]))
        if not locked and held:
            self.at_end[i] = max(abs(math.atan2(to[j], max(vx, 1e-9))) - math.atan(law.most[j]) for j in held) > math.radians(1.0)
        return x, m

    def _barred(self, j, i, X, Y, pulls) -> tuple:
        """Heavy modules on a bar without wheels: the hook is now at (X, Y). The lines say where the trailer can go, the bar's length how
        far. (heading of the bar, of the trailer, its place)."""
        law, B = self.units[i].law, self._pull[j]
        ax, ay, h = self.places[i]
        px, py, X, Y = 0.0, 0.0, X - ax, Y - ay                   # from where it stands: the same far away
        hand, crab = self.hand[self.of[i]]
        front, cc, sc = -law.x0, math.cos(crab), math.sin(crab)

        def moved(ds, k):                                         # its line goes ds along the arc
            a = k * ds
            w = h + crab + 0.5 * a
            f = ds * (math.sin(0.5 * a) / (0.5 * a) if abs(a) > 1e-9 else 1.0)
            x, y = px + f * math.cos(w), py + f * math.sin(w)
            return x, y, h + a, x + front * math.cos(h + a), y + front * math.sin(h + a)
        k = law.bend(self.h[j] - h, 0.0, hand, crab)[0]
        ds, ok = 0.0, False
        for pas in range(2):                                      # with the bend half-way in the second
            for _ in range(8):
                x, y, a, hx, hy = moved(ds, k)
                ex, ey = X - hx, Y - hy
                far = math.hypot(ex, ey)
                g = (ex * math.cos(a) + ey * math.sin(a)) / max(far, 1e-9) * cc + \
                    (-ex * math.sin(a) + ey * math.cos(a)) / max(far, 1e-9) * (sc + k * front)
                if abs(far - B) < 1e-10:
                    ok = True
                    break
                if g < 0.05:
                    ok = False
                    break
                ds += (far - B) / g
            if not ok:
                break
            if pas == 0:
                x, y, a, hx, hy = moved(0.5 * ds, k)
                hb = math.atan2(Y - moved(ds, k)[4], X - moved(ds, k)[3])
                k = law.bend(0.5 * (self.h[j] + D.nearest_turn(hb, self.h[j])) - a, 0.0, hand, crab)[0]
        if not ok:                                                # it stands across: dragged by its hinge
            x, y, a, hx, hy = px, py, h, px + front * math.cos(h), py + front * math.sin(h)
        hb = D.nearest_turn(math.atan2(Y - hy, X - hx), self.h[j])
        most, end = self._fold[i], self._fold[j]
        if not ok or abs(hb - a) > most or abs(hb - pulls) > end:
            self.jammed[i] = not ok or abs(hb - a) > most
            self.jammed[j] = abs(hb - pulls) > end
            hb = pulls + max(-end, min(end, hb - pulls))
            a = hb + max(-most, min(most, a - hb))
            hx, hy = X - B * math.cos(hb), Y - B * math.sin(hb)
            x, y = hx - front * math.cos(a), hy - front * math.sin(a)
        self._stand(i, law, hb - a, 0.0)
        return hb, a, ax + x, ay + y


def _towards(h: float, way: float, d: float, L: float, a: float) -> float:
    q = 0.5 * D.wrap(h + a - way)
    return h + D.wrap(way - a + 2.0 * math.atan2(math.sin(q) * math.exp(-d / (L * math.cos(a))), math.cos(q)) - h)


@dataclass(frozen=True)
class Hand:
    """How a trailer's rear is steered by hand along the way: ``steer`` = how its last axle (the bogie) would stand if nothing else steered it,
    rad, + = its wheels to the left; ``crab`` = the angle all lines stand at together. Straight between the keys ``at``: seconds
    (``by`` "time") or metres the leader has gone, ahead and back both counting ("way")."""
    at: tuple
    steer: tuple = ()
    crab: tuple = ()
    by: str = "way"

    def __post_init__(self):
        words = "Steering by hand is a list of numbers."
        for v in (w for q in (self.at, self.steer, self.crab) for w in _rows(q, words)):
            D.number(v, words)
        if self.by not in ("way", "time"):
            raise ValueError("Steering by hand goes by the way or by the time.")
        if not len(self.at) or any(len(q) not in (0, len(self.at)) for q in (self.steer, self.crab)) or \
                any(b < a for a, b in zip(self.at, self.at[1:])):
            raise ValueError("Steering by hand needs keys one after the other, with an angle for each.")

    def rows(self, way, t) -> list:
        x = way if self.by == "way" else t
        a, b = (np.interp(x, self.at, q) if len(q) else np.zeros(len(x)) for q in (self.steer, self.crab))
        return list(zip(a.tolist(), b.tolist()))


@dataclass
class Behind:
    """``units`` and their ``tracks`` (each of its own reference point), ``angles`` (frames x hitches, rad), ``folds`` = the first time each
    jams: (seconds, metres backwards till then, which hitch); ``notes`` for the panel. ``of`` = which trailer each unit belongs to;
    ``ends`` = (seconds, unit) when the axles of a trailer first stand at their end and slide."""
    units: list
    tracks: list
    angles: np.ndarray
    folds: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    of: list = field(default_factory=list)
    ends: list = field(default_factory=list)


def behind(model, track: Track, trailers, angles=None, hand=None, lands=None) -> Behind:
    """Every part of one or two ``trailers`` behind ``track`` (a plan of ``model``). ``angles`` = how it stands at first (None: in line).
    ``hand`` = per trailer a ``Hand`` or None.

    ``lands`` = [(seconds, angles at the hitches), …]: how it is known to stand at the end of a stretch in reverse (``drive_back``, or
    ``Follower.angles`` while somebody drove). Pushed, a trailer runs away from any difference, a millionfold over 50 m with a short one: a
    thousandth of a millimetre in the track decides whether it lands or folds. Worked out from its end that same stretch is as steady
    as driving ahead."""
    us, _at, of = _train(model, trailers)
    listed = [trailers] if isinstance(trailers, Trailer) else list(trailers)
    if hand is not None:
        hand = [hand] if isinstance(hand, Hand) else _rows(hand, "Give for each trailer how it is steered by hand, or None.")
        if len(hand) != len(listed) or not all(q is None or isinstance(q, Hand) for q in hand):
            raise ValueError(f"Give for each of the {len(listed)} trailers how it is steered by hand, or None.")
    n = len(track)
    if n == 0:
        for u in us:
            u.stands = None if u.law is None else np.zeros((0, len(u.law.x)))
        return Behind(us, [replace(track, notes=[]) for _ in us], np.zeros((0, len(us))), of=of)
    X, Y, H, U, T = (np.asarray(q, float).tolist() for q in (track.x, track.y, track.heading, track.u, track.t))
    f = Follower(model, trailers, X[0], Y[0], H[0], angles)
    by_hand = None
    if hand is not None and any(q is not None for q in hand):
        gone = np.r_[0.0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]
        by_hand = list(zip(*([None] * n if q is None else q.rows(gone, np.asarray(T)) for q in hand)))
        f.step(X[0], Y[0], H[0], hand=by_hand[0])
        f._put()
    rows, ang, folds, seen, astern, lost = [f.places], [f.angles], [], set(), 0.0, None
    stands, ends, bad = [[list(q) if q is not None else None for q in f.stands]], [], None
    landing, more = _stretches(track, lands, us)
    upto = 0
    for i in range(1, n):
        if i - 1 in landing and i > upto:                         # this stretch is known by its end
            end, how = landing[i - 1]
            got = _landed(model, trailers, f, (X, Y, H), i - 1, end, how, by_hand)
            if got is None:
                more.append(f"From {T[i - 1]:.1f} s it does not come to where it was reversed to: the drive before it was changed. Work the reversing "
                            f"out again.")
            else:
                for st in got:
                    f.restore(st)
                    rows.append(f.places)
                    ang.append(f.angles)
                    stands.append(f.stands)
                upto = end
        if i <= upto:
            continue
        way = math.hypot(X[i] - X[i - 1], Y[i] - Y[i - 1])
        back = U[i] + U[i - 1] < 0.0
        astern = astern + way if back else 0.0 if way > 1e-6 else astern
        if bad is None and back and way > 1e-6:
            bad = _unlocked(f, T[i])
        rows.append(f.step(X[i], Y[i], H[i], way * track.fps, None if by_hand is None else by_hand[i]))
        ang.append(f.angles)
        if f._steers:
            stands.append([list(q) if q is not None else None for q in f.stands])
            for k, j in enumerate(f.at_end):
                if j and way > 1e-6 and k not in [q[1] for q in ends]:
                    ends.append((T[i], k))
        for k, j in enumerate(f.jammed):
            if j and k not in seen:
                seen.add(k)
                folds.append((T[i], astern, k))
        if lost is None and back and way > 1e-6 and f.lost and not f.jammed[0]:
            lost = (T[i], astern)
        if not back and way > 1e-6 and bad is not None and bad[2] is None:
            bad = (*bad[:2], T[i])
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
        if us[k].law is not None:
            us[k].stands = np.array([q[k] for q in stands])
    notes = _notes(us, of, listed, folds, lost, model)
    if bad is not None:
        notes.append(f"At {bad[0]:.1f} s it reverses while an axle that follows by itself stands at {math.degrees(bad[1]):.0f}°: it is locked "
                     f"straight there, let it run straight ahead a little first.")
    for t, k in ends:
        if of[k] not in [of[q[2]] for q in folds]:
            most = us[k].law.st.turn if us[k].law.kind == "bogie" else max(q.steer for q in us[k].law.chassis.axles)
            notes.append(f"From {t:.1f} s {_called(listed, of[k])}'s steered axles stand at their end ({math.degrees(most):.0f}°): in that bend "
                         f"they slide a little.")
    return Behind(us, out, np.array(ang), folds, notes + more, of, ends)


def _stretches(track, lands, us) -> tuple:
    """({first frame of a stretch in reverse: (its last frame, the angles there)}, [what could not be used])."""
    out, notes, words = {}, [], "Where a trailer lands is a time and the angles at its hitches."
    along = np.diff(track.x) * np.cos(track.heading[1:]) + np.diff(track.y) * np.sin(track.heading[1:])
    going = np.hypot(np.diff(track.x), np.diff(track.y)) > 1e-6
    for q in _rows(() if lands is None else lands, words):
        q = _rows(q, words)
        if len(q) != 2:
            raise ValueError(words)
        t, how = D.number(q[0], "When a trailer lands is a time."), [D.number(a, "How a trailer stands is an angle.") for a in _rows(q[1], words)]
        if len(how) != len(us):
            raise ValueError(f"This train has {len(us)} hitches: give an angle for each.")
        for a, u in zip(how, us):
            if abs(D.wrap(a)) > u.fold + 1e-6:
                raise ValueError(f"A trailer cannot land at {math.degrees(abs(D.wrap(a))):.0f}° to what pulls it: it folds up to "
                                 f"{math.degrees(u.fold):.0f}°.")
        end = min(int(np.searchsorted(track.t, t - 1e-6)), len(track) - 1)
        if end and going[end - 1] and along[end - 1] > 0.0:       # it lands between two frames, by this one it goes ahead again
            end -= 1
        ahead = np.nonzero((along[:end] > 0.0) & going[:end])[0]
        start = int(ahead[-1]) + 1 if len(ahead) else 0
        if end > start:
            out[start] = (end, how)
        else:
            notes.append(f"At {t:.1f} s it should have been reversed to its place, but it does not go back there: the drive was changed. Work the "
                         f"reversing out again.")
    return out, notes


def _landed(model, trailers, f: Follower, places, a: int, b: int, how, by_hand) -> list | None:
    """The states of the train at the frames a + 1 … b, worked out from b; None: from where it stands at a it does not come there."""
    X, Y, H = places
    g = Follower(model, trailers, X[b], Y[b], H[b], how)
    g.locked = True
    if by_hand is not None:
        g.step(X[b], Y[b], H[b], hand=by_hand[b])
    out = [(g.angles, g.state())]
    for i in range(b - 1, a - 1, -1):
        g.step(X[i], Y[i], H[i], hand=None if by_hand is None else by_hand[i])
        if any(g.jammed):
            return None
        out.append((g.angles, g.state()))
    out.reverse()
    off = [D.wrap(p - q) for p, q in zip(f.angles, out[0][0])]
    if max(abs(q) for q in off) > math.radians(3.0):
        return None
    done, way, L, last = [], 0.0, 1.5 * max(g._pull), f.stands
    for i, (angles, st) in enumerate(out[1:], a + 1):             # what is left of the difference is let go over the first metres
        d = math.hypot(X[i] - X[i - 1], Y[i] - Y[i - 1])
        way += d
        w = max(1.0 - way / L, 0.0)
        w = w * w * (3.0 - 2.0 * w)
        g.restore(st)
        h = g.heading
        for k, (u, p, q) in enumerate(zip(g.units, angles, off)):
            g.h[k] = h + p + q * w
            h = h if u.on == "bogie" else g.h[k]
        for k, u in enumerate(g.units):                           # an axle that followed swings back to straight
            if u.law is not None and u.law.kind == "self":
                g.stands[k] = [v - max(-CASTOR * d, min(CASTOR * d, v)) for v in last[k]]
        g._set()
        g._put()
        last = g.stands
        done.append(g.state())
    return done


def _unlocked(f: Follower, t: float):
    worst = max((abs(a) for u, q in zip(f.units, f.stands) if u.law is not None and u.law.kind == "self" for a in q), default=0.0)
    return (t, worst, None) if worst > math.radians(3.0) else None


def _called(listed, i: int) -> str:
    if listed[i].dolly:
        return "the dolly"
    real = [k for k, q in enumerate(listed) if not q.dolly]
    return "the trailer" if len(real) == 1 else f"trailer {real.index(i) + 1}"


def _notes(us, of, listed, folds, lost, model) -> list:
    out, told = [], set()
    for t, back, k in folds:
        if of[k] in told:
            continue
        told.add(of[k])
        what = f"At {t:.1f} s {_called(listed, of[k])} folds too far (more than {math.degrees(us[k].fold):.0f}°)"
        out.append(f"{what}, {D.length_text(back)} into reversing: drive ahead before that, or steer against it earlier." if back > 0.0
                   else f"{what}: the bend is too tight for it, make it wider{_helps(model, listed, of[k])}.")
    if lost is not None:
        out.append(f"From {lost[0]:.1f} s ({D.length_text(lost[1])} into reversing) steering cannot straighten the trailer any more: drive ahead "
                   f"a little there.")
    return out


def _helps(model, listed, i: int) -> str:
    """How tight this train can follow, and what would help."""
    now, lim = tightest(model, listed), model.limits(0.0).r_min
    out = f" (it follows round {D.length_text(math.ceil(now * 10) / 10)} radius)" if now > lim * 1.001 else ""
    q = listed[i]
    if q.steers in ("stiff", "self") and q.kind != "bar":
        try:
            then = tightest(model, [steered(q) if k == i else p for k, p in enumerate(listed)])
        except ValueError:                                        # not on this one
            return out
        if then < now - 0.1:
            out += f"; with axles led by the king pin it would go round {D.length_text(math.ceil(then * 10) / 10)}"
    return out


def steered(q: Trailer, kind: str = "led", most: float = math.radians(45.0), **more) -> Trailer:
    """The same trailer with all its axles steering ("self": the last one only, up to 20°; "hand", "bogie", "lines" as they are)."""
    if kind == "stiff":
        return replace(q, steering=None)
    last = min(a.x for a in q.axles)
    axles = tuple(replace(a, steer=0.0 if kind == "bogie" else most if kind != "self" else min(most, math.radians(20.0)) if a.x == last
                          else 0.0) for a in q.axles)
    return replace(q, axles=axles, steering=Steering(kind, **more))


# =====================================================================================================================
# the trailers of the list (which sizes are published and which our own choice: CORE-API.md)
# =====================================================================================================================

def _group(*xs, track=2.04, r=0.52, twin=False, steer=0.0) -> tuple:
    return tuple(Axle(-x, track, steer, r=r, twin=twin) for x in xs)


_HEAVY, _LINES = dict(track=1.80, r=0.40, twin=True), math.radians(50.0)

TRAILERS = {q.title: q for q in (
    Trailer("Semi-trailer", "semi", _group(6.39, 7.70, 9.01), 1.60, 2.99),
    Trailer("Short semi-trailer with a fifth wheel", "semi", _group(5.40, 6.71), 1.20, 0.60, fifth=-6.20),
    Trailer("Trailer on a drawbar", "drawbar", _group(4.60, track=1.85, r=0.45, twin=True), 1.20, 1.60,
            bar=2.40, front_axle=Axle(0.0, 1.85, r=0.45, twin=True)),
    Trailer("Trailer, axles in the middle", "centre", _group(5.34, 6.65, r=0.45), -1.80, 2.70, fold=math.radians(60.0)),
    Trailer("Car trailer", "centre", _group(3.20, track=1.60, r=0.31), -1.20, 1.25, width=1.75, fold=math.radians(70.0)),
    # --- trailers that steer (task 0884b)
    steered(Trailer("Semi-trailer, last axle follows", "semi", _group(6.39, 7.70, 9.01), 1.60, 2.99), "self"),
    steered(Trailer("Semi-trailer, axles led", "semi", _group(6.39, 7.70, 9.01), 1.60, 2.99), "led", math.radians(43.0), by_hand=True),
    steered(Trailer("Long load on a turning bogie", "semi", _group(24.0, 25.31, 26.62, 27.93, r=0.42), 2.00, 8.00), "bogie", share=0.6,
            by_hand=True),
    Trailer("Heavy modules on a bar", "bar", _group(*(1.0 + 1.5 * i for i in range(10)), steer=_LINES, **_HEAVY), 0.20, 0.80, width=3.00,
            bar=4.00, fold=math.radians(60.0), steering=Steering("lines", by_hand=True, crab=math.radians(20.0))),
    Trailer("Heavy semi-trailer, every line steers", "semi", _group(*(9.0 + 1.5 * i for i in range(6)), steer=_LINES, **_HEAVY), 1.60, 0.80,
            width=3.00, steering=Steering("lines", by_hand=True, crab=math.radians(20.0))),
    Trailer("Jeep dolly", "semi", _group(3.90, 5.26), 0.60, 0.70, fifth=-4.30, dolly=True),
    Trailer("Dolly on a stiff bar", "centre", _group(4.40, 5.71), -3.40, 0.60, fold=math.radians(60.0), fifth=-4.90, dolly=True),
)}
