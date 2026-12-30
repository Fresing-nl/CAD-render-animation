"""Ready-made camera moves (task 0854a, from study 0675): Orbit, Loop, Push in / Pull out, Crane up / down, Hero, Slide,
Top-down; task 0854e: Fly-over, Follow, Focus pull. No Blender here.

A move is a small set of ``Choices`` plus what it looks at (a ``Subject``: its box and the ground it stands on).
``make(choices, model, part, aspect)`` works out the rest and gives a ``Move``: ``at(t)`` = the camera at one moment,
``sample(fps)`` = every picture. The same choices give the same move, bit for bit; nothing is stored but the choices.

**How a move is placed.** Every kind is one exact formula ``path(k, u)``: where the camera is and what it looks at, at
share ``u`` (0 … 1) of the way, for a distance ``k``. ``_closest`` finds the smallest ``k`` at which the whole way keeps
every corner of the subject in the picture and the camera out of its box. So a machine of 0.2 m and a ship of 130 m,
wide or tall, are framed alike in any picture shape. An arc is a true arc: one distance, no breathing.

**The ground rule.** ``ground_of`` = the floor, the quay or the water, never the model's lowest point when one of those
is known (a ship's keel is under water). No move goes below ``Subject.low``. "Eye" is a person's eye above that ground.

**Three moves of task 0854e look at more than one still box.** Fly-over lets the machine pass under the camera on purpose
(all of it at the start, its far end at the end). Follow stands still here (``make``); ``follow(move, track, fps)`` takes
it along with where the part goes. Focus pull looks for the place from which a near and a far part (``other``) are both in
the picture, one well behind the other; ``Frames.sharp`` is the sharp distance.

**What cannot be done** is said in ``Move.notes`` (plain words), never hidden.

``swing(a, b, …)`` is "Move to" as an arc: from one camera to another round what they look at, so the model does not
grow half way (a straight line from the top to the side makes it 1.4 times as large).

Metres, degrees in the choices, seconds. z is up; the front of a model is -Y. A camera looks along its own -Z, +Y is the
top of its picture (as Blender). All sums are done round the subject's middle, so a machine far from the world's origin
gets the same move. Hand-over note: tasks/0854/MOVES-API.md.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from . import camera_path

SENSOR = 36.0               # mm, the app's cameras: across the picture's long side
EYE = 1.7                   # m, a person's eye above the ground
LOWEST = 0.3                # m, no camera lower than this above the ground (less beside a small thing)
STEEPEST = 35.0             # degrees: a person on the ground steps back rather than look up or down steeper
UP = np.array([0.0, 0.0, 1.0])


# ---------------------------------------------------------------------------
# the choices, in the words of the panel
# ---------------------------------------------------------------------------

# the options that may also be a number between its words (task 0854e, the panel's sliders): least and most, in the option's
# own values: degrees, times the size, shares, seconds, times as long
LIMITS = {"height": (0.0, 80.0), "distance": (1.02, 3.0), "closeness": (0.1, 1.0), "rise": (0.1, 5.0), "travel": (0.1, 0.95),
          "pace": (0.25, 5.0), "lag": (0.05, 3.0), "when": (0.17, 0.83)}


@dataclass(frozen=True)
class Option:
    """One choice of a move: ``items`` = (id, label, tooltip, value)."""
    key: str
    label: str
    items: tuple
    default: str

    def value(self, ident):
        if isinstance(ident, (int, float)) and self.key in LIMITS:      # a number of the user's own (a slider)
            lo, hi = LIMITS[self.key]
            return min(max(float(ident), lo), hi)
        for i in self.items:
            if i[0] == ident:
                return i[3]
        raise ValueError(f"{self.label}: '{ident}' is not one of {', '.join(i[0] for i in self.items)}")


OPTIONS = {o.key: o for o in (
    Option("height", "Height", (
        ("EYE", "Person's eye", "As a person sees it who stands on the ground", None),
        ("MIDDLE", "Middle", "A little above it", 20.0),
        ("HIGH", "High", "Looks down on it", 38.0)), "MIDDLE"),
    Option("distance", "Distance", (
        ("CLOSE", "Close", "Fills the picture", 1.03),
        ("NORMAL", "Normal", "A little room round it", 1.10),
        ("ROOMY", "Roomy", "Much room round it", 1.35)), "NORMAL"),
    Option("way", "Way", (
        ("RIGHT", "To the right", "The camera travels to its right", 1.0),
        ("LEFT", "To the left", "The camera travels to its left", -1.0)), "RIGHT"),
    Option("closeness", "How close", (
        ("LITTLE", "A little", "Goes a small part of the way", 0.4),
        ("HALF", "Half way", "Goes well towards it", 0.7),
        ("CLOSE", "Close-up", "Goes all the way to a close-up", 1.0)), "HALF"),
    Option("rise", "How high", (
        ("LITTLE", "A little", "Just above its top", 0.25),
        ("ABOVE", "Above the top", "As far above its top as it is high", 1.0),
        ("DRONE", "Drone", "Far above it", 2.5)), "ABOVE"),
    Option("travel", "How far", (
        ("HALF", "Half", "Half a picture's width", 0.5),
        ("MOST", "Most", "Most of a picture's width", 0.8),
        ("WHOLE", "Whole", "Nearly a whole picture's width", 0.95)), "MOST"),
    Option("look", "Look", (
        ("MODEL", "At the model", "Turns to keep looking at its middle", True),
        ("AHEAD", "Straight ahead", "Does not turn: the model passes by", False)), "MODEL"),
    Option("ends", "Side view", (
        ("FRONT", "Front", "The front of it", -90.0),
        ("SIDE", "Right side", "The right side of it", 0.0),
        ("CORNER", "Corner", "The front and the right side", -60.0)), "CORNER"),
    Option("pace", "Pace", (
        ("QUICK", "Quick", "Shorter", 0.7),
        ("NORMAL", "Normal", "Big things go a little slower than small ones", 1.0),
        ("CALM", "Calm", "Longer", 1.5)), "NORMAL"),
    # task 0854e
    Option("flight", "Flight", (
        ("DOWN", "High to low", "Starts high and comes down while it flies over", (3.0, 1.8)),
        ("LEVEL", "Level", "Stays at one height", (2.2, 2.2))), "DOWN"),
    Option("where", "Goes along", (
        ("SIDE", "On one side", "Stays on the side it starts on and does not turn with the part", False),
        ("BEHIND", "Behind it", "Is drawn along behind the part, as a trailer is: for a vehicle that drives", True)), "SIDE"),
    Option("lag", "Lag", (
        ("LITTLE", "A little", "Nearly as if it hangs on the part", 0.25),
        ("SOFT", "Soft", "A little late, and it catches up softly", 0.6),
        ("LOOSE", "Loose", "Clearly late: the part runs ahead in the picture", 1.2)), "SOFT"),
    Option("when", "Turns sharp", (
        ("EARLY", "Early", "A quarter of the way through the step", 0.25),
        ("MIDDLE", "In the middle", "Half way through the step", 0.5),
        ("LATE", "Late", "Three quarters of the way through the step", 0.75)), "MIDDLE"),
)}


@dataclass(frozen=True)
class Kind:
    """One ready-made move. ``options``: the choices it has (keys of ``OPTIONS``; "turn" is a number of degrees)."""
    id: str
    label: str
    about: str
    options: tuple
    lens: float                     # mm
    seconds: float                  # for a thing of 3 m at the Normal pace
    part: bool = False              # may go round / to a part instead of the whole model
    turn: float = 0.0
    turns: tuple = ()               # the turns the panel offers


KINDS = {k.id: k for k in (
    Kind("ORBIT", "Orbit", "Goes round the model or a part at one height and one distance",
         ("turn", "height", "distance", "way", "pace"), 40.0, 6.0, part=True, turn=180.0, turns=(90.0, 180.0, 360.0)),
    Kind("LOOP", "Loop", "Goes all the way round at an even speed and starts again without a jump",
         ("height", "distance", "way", "pace"), 40.0, 12.0, part=True, turn=360.0),
    Kind("PUSH_IN", "Push in", "From the whole model towards a part",
         ("closeness", "pace"), 40.0, 5.0, part=True),
    Kind("PULL_OUT", "Pull out", "From a part back to the whole model",
         ("closeness", "pace"), 40.0, 5.0, part=True),
    Kind("CRANE_UP", "Crane up", "Rises from a person's eye to above the model",
         ("rise", "pace"), 35.0, 6.0),
    Kind("CRANE_DOWN", "Crane down", "Sinks from above the model to a person's eye",
         ("rise", "pace"), 35.0, 6.0),
    Kind("HERO", "Hero", "Low and close with a wide lens: the machine towers over you",
         ("turn", "way", "pace"), 24.0, 6.0, turn=60.0, turns=(40.0, 60.0, 90.0)),
    Kind("SLIDE", "Slide", "Slides past the model on a straight track",
         ("travel", "look", "way", "pace"), 40.0, 6.0),
    Kind("TOP_DOWN", "Top-down", "From straight above down to the side in one arc",
         ("ends", "distance", "pace"), 40.0, 6.0),
    Kind("TOP_UP", "Side to top", "From the side up to straight above in one arc",
         ("ends", "distance", "pace"), 40.0, 6.0),
    # task 0854e (new ones at the end: a saved step keeps the number)
    Kind("FLY_OVER", "Fly-over", "Flies over the model from one end to the other, along its long side",
         ("flight", "pace"), 28.0, 7.0),
    Kind("FOLLOW", "Follow", "Goes along with a part that moves, a little late, and catches up softly",
         ("where", "height", "distance", "lag", "pace"), 40.0, 6.0, part=True),
    Kind("FOCUS_PULL", "Focus pull", "Sharp on a near part, then on a far one, while the camera hardly moves",
         ("when", "pace"), 85.0, 5.0, part=True),
)}


@dataclass(frozen=True)
class Choices:
    """What the user picks – all that has to be stored. A choice its kind does not have is not looked at. An option in
    ``LIMITS`` may be a number instead of one of its words."""
    kind: str = "ORBIT"
    turn: float | None = None           # degrees; None = the kind's own
    height: str = "MIDDLE"
    distance: str = "NORMAL"
    way: str = "RIGHT"
    closeness: str = "HALF"
    rise: str = "ABOVE"
    travel: str = "MOST"
    look: str = "MODEL"
    ends: str = "CORNER"
    pace: str = "NORMAL"
    flight: str = "DOWN"
    where: str = "SIDE"
    lag: str = "SOFT"
    when: str = "MIDDLE"
    side: float | None = None           # degrees from +X, anticlockwise from above: where the camera stands (None = own)
    lens: float | None = None           # mm (None = the kind's own)
    seconds: float | None = None        # None = the pace rule
    motion: str = "SMOOTH"              # a step's Motion: SMOOTH · EASE_IN · EASE_OUT · LINEAR · MACHINE (a Loop is always even)
    ramp: float = 1.5                   # s to get up to speed and to stop
    shake: str = "NONE"                 # NONE or one of SHAKES
    strength: float = 1.0
    seed: int = 1
    shake_speed: float = 1.0            # 2 = twice as quick


# ---------------------------------------------------------------------------
# what a move looks at
# ---------------------------------------------------------------------------

def ground_of(lowest: float, highest: float, floor: float | None = None, water: float | None = None) -> float:
    """The height a camera must stay above: the floor (the quay, the deck, the terrain) or the water, whichever is
    higher. One that lies above the whole model does not count (a cable on the seabed is filmed under water); with
    neither, the model's lowest point."""
    known = [float(z) for z in (floor, water) if z is not None and z < highest]
    return max(known) if known else float(lowest)


class Subject:
    """What a move is placed round: the box ``lo`` … ``hi`` (world, m) and the ``ground`` it stands on (``ground_of``;
    None = its lowest point). ``points`` (n x 3): the corners of its parts' boxes, for a tighter picture of a thing that
    leaves much of its own box empty (a crane); without them the box's eight corners."""

    def __init__(self, lo, hi, ground: float | None = None, points=None):
        lo, hi = np.asarray(lo, dtype=float).reshape(3), np.asarray(hi, dtype=float).reshape(3)
        if points is not None and len(points):
            pts = np.asarray(points, dtype=float).reshape(-1, 3)
            lo, hi = np.minimum(lo, pts.min(axis=0)), np.maximum(hi, pts.max(axis=0))
        else:
            pts = None
        if not (np.isfinite(lo).all() and np.isfinite(hi).all()) or (hi < lo).any():
            raise ValueError("a camera move needs something to look at: its size could not be read")
        self.lo, self.hi = lo, hi
        self.centre = (lo + hi) / 2
        self.half = np.maximum((hi - lo) / 2, 0.0)
        if self.half.max() < 1e-4:                       # a point: something of 1 cm
            self.half = np.full(3, 0.005)
        self.size = self.half * 2
        self.radius = float(np.linalg.norm(self.half))
        self.ground = float(lo[2] if ground is None else ground)
        self.above = max(0.02 * self.radius, float(self.centre[2] + self.half[2] - self.ground))
        s = np.array([[x, y, z] for x in (-1.0, 1.0) for y in (-1.0, 1.0) for z in (-1.0, 1.0)])
        self.corners = s * self.half
        self.points = self.corners if pts is None or len(pts) < 4 else pts - self.centre       # round its own middle
        self.first = self.points                         # the few points a distance is first looked for with
        if len(self.points) > 64:
            d = np.array([[x, y, z] for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], float)
            self.first = self.points[np.unique(np.argmax(self.points @ d.T, axis=0))]

    @property
    def length(self) -> float:
        """Its largest side: what the pace goes by."""
        return float(self.size.max())

    @property
    def eye(self) -> float:
        """World z of a person's eye on its ground; lower beside a thing smaller than about a metre."""
        return self.ground + min(EYE, 2.0 * self.radius)

    @property
    def low(self) -> float:
        """World z no camera goes under."""
        return self.ground + min(LOWEST, 0.3 * self.radius)


def facing(model: Subject, part: Subject) -> float:
    """The side (degrees, ``Choices.side``) of the model's corner the part lies nearest to: from there the least of the
    model stands in the way. For the moment a move to a part is ADDED: store the number, so the move does not change
    sides when the model does."""
    d = (part.centre - model.centre) / model.half.clip(1e-9)
    x = 1.0 if d[0] > -0.1 else -1.0
    y = 1.0 if d[1] > 0.1 else -1.0
    return {(1.0, -1.0): -50.0, (-1.0, -1.0): -130.0, (1.0, 1.0): 50.0, (-1.0, 1.0): 130.0}[(x, y)]


def side_of(pos, middle) -> float:
    """The side (degrees, ``Choices.side``) a camera at ``pos`` stands on: a move that goes on from where it is."""
    return math.degrees(math.atan2(float(pos[1]) - float(middle[1]), float(pos[0]) - float(middle[0])))


def seconds_for(length: float, base: float, pace: str = "NORMAL") -> float:
    """How long a move takes: ``base`` s for a thing of up to 3 m, 25 % more per ten times the size (big things look
    like toys when the camera goes round them as quickly as round a small one)."""
    k = 1.0 + 0.25 * max(0.0, math.log10(max(length, 1e-6) / 3.0))
    return round(base * k * OPTIONS["pace"].value(pace), 1)


# ---------------------------------------------------------------------------
# the picture
# ---------------------------------------------------------------------------

def half_tans(lens: float, aspect: float) -> tuple[float, float]:
    """tan of half the field of view across and up (the sensor lies along the picture's long side)."""
    t = SENSOR / (2.0 * lens)
    return (t, t / aspect) if aspect >= 1.0 else (t * aspect, t)


def _cross(a, b) -> np.ndarray:
    """Row by row (``np.cross`` takes five times as long for a few rows)."""
    return np.stack((a[:, 1] * b[:, 2] - a[:, 2] * b[:, 1], a[:, 2] * b[:, 0] - a[:, 0] * b[:, 2],
                     a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]), axis=1)


def _length(v) -> np.ndarray:
    return np.sqrt(v[:, 0] ** 2 + v[:, 1] ** 2 + v[:, 2] ** 2)


def _axes(pos, aim, up):
    """(right, up, forward, distance) of cameras at ``pos`` looking at ``aim``, ``up`` = roughly the picture's top."""
    f = aim - pos
    d = _length(f)
    f = f / d[:, None]
    r = _cross(f, up)
    r = r / _length(r)[:, None]
    return r, _cross(r, f), f, d


def _need(path, k: float, u, points, tans):
    """(per camera of the way: the distance it needs to have all ``points`` in the picture, as a share of the distance
    it has – <= 1 = all in –, the distance each point asks for (points x cameras), the places). ``points`` lie round
    the subject's middle, as the path does."""
    pos, aim, up = path(k, u)
    r, v, f, d = _axes(pos, aim, up)
    near = (aim * f).sum(axis=1) - points @ f.T                              # towards the camera, from the aim
    x = np.abs(points @ r.T - (aim * r).sum(axis=1)) / tans[0] + near
    y = np.abs(points @ v.T - (aim * v).sum(axis=1)) / tans[1] + near
    every = np.maximum(x, y)
    return every.max(axis=0) / d, every, pos


STEPS = 49                          # cameras looked at along a way to place it (a whole turn: every 7.5 degrees)
_U = np.linspace(0.0, 1.0, STEPS)


def _outside(pos, half, room: float) -> bool:
    """Is every camera outside the box (its half sizes, round the middle) with ``room`` to spare?"""
    return bool((np.abs(pos) > half + room).any(axis=1).all())


def _closest(path, T: Subject, tans, least: float = 0.0, u=_U) -> float:
    """The smallest distance ``k`` at which the whole way has ``T`` in the picture and stays out of its box."""
    room = 0.05 * T.radius
    points = T.first
    k = max(least, 1.5 * T.radius)

    def judge(k):
        rho, _all, pos = _need(path, k, u, points, tans)
        rho = float(rho.max())
        return rho if _outside(pos, T.half, room) else max(rho, 1.05)

    for _round in range(12):
        # rho falls as k grows: first k x rho (right at once for a way that only scales), then secant steps on the
        # logarithms, always between a k that is too near and one that is far enough
        near, far, last = None, None, None
        for _ in range(80):
            rho = judge(k)
            if rho <= 1.0:
                far = k
                if rho >= 1.0 - 1e-9 or k <= least:
                    break
            else:
                near = k
            if near is not None and far is not None and far - near <= 1e-12 * far:
                break
            here = (math.log(k), math.log(max(rho, 1e-9)))
            step = here[0] + here[1]
            if last is not None and here[0] != last[0]:
                slope = (here[1] - last[1]) / (here[0] - last[0])
                if slope < -1e-3:
                    step = here[0] - here[1] / slope
            last = here
            new = math.exp(min(step, here[0] + 3.0))
            new = max(new * (1.0 + 1e-12), least)
            if near is not None and far is not None and not near < new < far:
                new = math.sqrt(near * far)
            k = new
        k = far if far is not None else k
        if points is T.points:
            return k
        # many points: the few it was looked for with, plus those that stick out at the distance found
        rho, every, _pos = _need(path, k, u, T.points, tans)
        if rho.max() <= 1.0 + 1e-9:
            return k
        points = np.unique(np.concatenate([points, T.points[np.unique(every.argmax(axis=0))]]), axis=0)
    return k * float(rho.max()) * 1.001


# ---------------------------------------------------------------------------
# shake: a small turn, so it looks the same at 3 m and at 130 m
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Shake:
    label: str
    turn: float                     # degrees, the most it turns up / down and sideways
    hz: tuple                       # how quick


SHAKES = {
    "HANDHELD": Shake("Hand-held", 0.35, (0.31, 0.53, 1.1)),
    "WALK": Shake("Walking", 0.45, (0.27, 0.9, 1.8)),
    "VEHICLE": Shake("Vehicle", 0.25, (0.7, 3.1, 7.3)),
    "DECK": Shake("On deck", 0.6, (0.09, 0.13, 0.21)),
}
ROLL = 0.6                          # it leans this share of the turn
FADE = 0.6                          # s the shake takes to come and to go: no jump at a cut to a still camera


def shake_at(kind: str, t, seconds: float, strength: float = 1.0, seed: int = 1, loop: bool = False,
             speed: float = 1.0) -> np.ndarray:
    """The shake at the moments ``t`` (s): n x 3 radians – up / down, sideways, lean. The same ``seed`` gives the same
    shake at every Build. It is nothing at both ends; in a ``loop`` it runs on without a jump instead. ``speed``: 2 = twice as quick."""
    if kind not in SHAKES:
        raise ValueError(f"Shake: '{kind}' is not one of NONE, {', '.join(SHAKES)}")
    s = SHAKES[kind]
    t = np.asarray(t, dtype=float).reshape(-1)
    seconds = max(float(seconds), 1e-6)
    dice = random.Random(int(seed))
    out = np.zeros((len(t), 3))
    for axis in range(3):
        total = 0.0
        for hz in s.hz:
            hz = hz * speed
            weight, phase = 0.6 + 0.4 * dice.random(), 2.0 * math.pi * dice.random()
            if loop:                                     # whole waves in one round
                hz = max(1, round(hz * seconds)) / seconds
            out[:, axis] += weight * np.sin(2.0 * math.pi * hz * t + phase)
            total += weight
        out[:, axis] *= math.radians(s.turn) * strength * (ROLL if axis == 2 else 1.0) / total
    if not loop:
        fade = min(FADE, seconds / 2.0)
        f = np.clip(np.minimum(t, seconds - t) / fade, 0.0, 1.0)
        out *= (f * f * (3.0 - 2.0 * f))[:, None]
    return out


# ---------------------------------------------------------------------------
# a move
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Note:
    """Something the move cannot do, or does otherwise than its name says; ``text`` = for the panel."""
    code: str
    text: str


@dataclass
class Frames:
    """The camera at n moments. ``right``, ``up``, ``forward`` are unit vectors; ``focus`` = m to what it looks at."""
    t: np.ndarray
    pos: np.ndarray
    aim: np.ndarray
    right: np.ndarray
    up: np.ndarray
    forward: np.ndarray
    lens: np.ndarray
    focus: np.ndarray
    sharp: np.ndarray | None = None         # m along the view to what is sharp (a Focus pull; None: what it looks at)

    def __len__(self):
        return len(self.t)

    def matrices(self) -> np.ndarray:
        """n x 4 x 4 camera matrices (Blender's camera: it looks along its own -Z)."""
        m = np.zeros((len(self.t), 4, 4))
        m[:, :3, 0], m[:, :3, 1], m[:, :3, 2], m[:, :3, 3] = self.right, self.up, -self.forward, self.pos
        m[:, 3, 3] = 1.0
        return m


@dataclass
class Move:
    """A placed move. ``subject`` = what stays in the picture (the part, or the model), ``distance`` = what was found."""
    choices: Choices
    label: str
    subject: Subject
    path: Callable                      # u (array) -> pos, aim, up, round ``origin``
    origin: np.ndarray
    lens_at: Callable                   # u (array) -> mm
    seconds: float
    aspect: float
    distance: float
    closed: bool = False
    notes: tuple = field(default_factory=tuple)
    pull: "Pull | None" = None          # a Focus pull's two parts
    low: float = -math.inf              # world z no camera goes under

    def share(self, t: float) -> float:
        """The share of the way done ``t`` seconds after the start, with the step's slow start and stop."""
        p = float(t) / self.seconds
        if self.closed:
            return p % 1.0 if not 0.0 <= p <= 1.0 else p
        up, down = camera_path.ramp_shares(self.choices.motion, self.choices.ramp, self.seconds)
        return camera_path.ramped(p, up, down)

    def poses(self, t) -> Frames:
        """The camera at the moments ``t`` (s from the start; before it and after the end it stands still, a loop runs
        on)."""
        t = np.asarray(t, dtype=float).reshape(-1)
        u = np.array([self.share(x) for x in t])
        pos, aim, up = self.path(u)
        r, v, f, d = _axes(pos, aim, up)
        c = self.choices
        if c.shake != "NONE" and c.strength > 0.0:
            a = shake_at(c.shake, t, self.seconds, c.strength, c.seed, self.closed, c.shake_speed)
            r, v, f = _turned(r, v, f, a)
            aim = pos + f * d[:, None]
        out = Frames(t, pos + self.origin, aim + self.origin, r, v, f, self.lens_at(u), d)
        if self.pull is not None:
            out.sharp = self.pull.sharp(t / self.seconds, out.pos, out.forward)
        return out

    def at(self, t: float) -> Frames:
        """The camera at one moment (``Frames`` of one)."""
        return self.poses((t,))

    def times(self, fps: float) -> np.ndarray:
        """The moments of its pictures. A loop leaves out the last one: it is the first of the next round."""
        n = max(1, int(round(self.seconds * fps)))
        return np.arange(n if self.closed else n + 1) * (self.seconds / n)

    def sample(self, fps: float = 25.0) -> Frames:
        return self.poses(self.times(fps))

    def places(self, n: int) -> tuple[np.ndarray, np.ndarray]:
        """``n`` places evenly along the way and the way it heads at each (unit vectors): for a curve to edit. A loop
        does not repeat its first."""
        u = np.linspace(0.0, 1.0, n, endpoint=not self.closed)
        h = 1e-5
        a, b = (u - h, u + h) if self.closed else (np.maximum(u - h, 0.0), np.minimum(u + h, 1.0))
        way = self.path(b)[0] - self.path(a)[0]
        return self.path(u)[0] + self.origin, way / np.maximum(_length(way), 1e-30)[:, None]

    def reach(self, subject: Subject | None = None, n: int = 97, first: bool = False) -> np.ndarray:
        """How far ``subject`` (its own, when None) reaches in the picture at ``n`` shares of the way: 1.0 = just at
        the edge, more = out of it (without the shake). ``first``: only its outermost points (quick)."""
        s = subject or self.subject
        u = np.linspace(0.0, 1.0, n)
        pos, aim, up = self.path(u)
        r, v, f, _d = _axes(pos, aim, up)
        pts = (s.first if first else s.points) + (s.centre - self.origin)
        depth = pts @ f.T - (pos * f).sum(axis=1)
        x = np.abs(pts @ r.T - (pos * r).sum(axis=1))
        y = np.abs(pts @ v.T - (pos * v).sum(axis=1))
        lens = self.lens_at(u)
        tx, ty = half_tans(1.0, self.aspect)
        ok = depth > 1e-9
        depth = np.where(ok, depth, 1.0)
        out = np.maximum(x / depth * lens / tx, y / depth * lens / ty)
        return np.where(ok, out, np.inf).max(axis=0)


def shaken(matrices, a) -> np.ndarray:
    """Camera matrices (n x 4 x 4) turned by the small angles ``a`` of ``shake_at``; the places stay (task 0854e: the shake
    on any camera step)."""
    m = np.array(matrices, dtype=float)
    r, v, f = _turned(m[:, :3, 0], m[:, :3, 1], -m[:, :3, 2], np.asarray(a, dtype=float))
    m[:, :3, 0], m[:, :3, 1], m[:, :3, 2] = r, v, -f
    return m


def _turned(r, v, f, a):
    """Camera axes turned by the small angles ``a`` (n x 3: up, sideways, lean), exactly."""
    c, s = np.cos(a), np.sin(a)
    f, v = f * c[:, :1] + v * s[:, :1], v * c[:, :1] - f * s[:, :1]
    f, r = f * c[:, 1:2] + r * s[:, 1:2], r * c[:, 1:2] - f * s[:, 1:2]
    r, v = r * c[:, 2:] + v * s[:, 2:], v * c[:, 2:] - r * s[:, 2:]
    return r, v, f


def _ups(n: int) -> np.ndarray:
    return np.broadcast_to(UP, (n, 3))


def _direction(az, el) -> np.ndarray:
    """Unit vectors from the target towards the camera (degrees), n x 3."""
    a, e = np.radians(az), np.radians(el)
    a, e = np.broadcast_arrays(np.atleast_1d(a), np.atleast_1d(e))
    return np.stack((np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)), axis=1)


def _metres(x: float) -> str:
    return f"{x:.{0 if x >= 10 else 1 if x >= 1 else 2}f} m"


STEEP = 0.99                        # sin of the steepest look down the ground rule makes (82 degrees)


def _over(el: float, low: float, k: float) -> float:
    """The height angle ``el`` (degrees), steeper where a camera ``k`` away would come lower than ``low``."""
    return max(el, math.degrees(math.asin(min(STEEP, max(-STEEP, low / k)))))


def _along(way):
    """The way flown from its end to its start."""
    def back(u):
        return way(1.0 - u)
    return back


# --- the kinds: each gives (path(u), what was found, notes) round the middle of ``T`` --------------------------------

def _orbit(c, S, T, tans, turn, side):
    sgn = OPTIONS["way"].value(c.way)
    low = S.low - T.centre[2]
    notes = []
    if c.height == "EYE":
        z = S.eye - T.centre[2]
        # (a part high up: a person steps back until it can be seen without breaking their neck)
        least = abs(z) / math.tan(math.radians(STEEPEST))

        def path(k, u):
            a = np.radians(side + sgn * turn * u)
            return np.stack((k * np.cos(a), k * np.sin(a), np.full(len(u), z)), axis=1), np.zeros((len(u), 3)), _ups(len(u))
    else:
        el = OPTIONS["height"].value(c.height)
        least = max(0.0, low) / STEEP

        def path(k, u):
            return _direction(side + sgn * turn * u, _over(el, low, k)) * k, np.zeros((len(u), 3)), _ups(len(u))
    k = _closest(path, T, tans, least)
    if c.height == "EYE" and k <= least * (1.0 + 1e-9):
        size = float(_need(path, k, _U, T.first, tans)[0].max())
        if size < 0.8:
            where = f"{_metres(abs(z))} {'above' if z < 0 else 'below'}"
            notes.append(Note("FAR", f"Its middle lies {where} a person's eye, so it is small in the picture. Pick the "
                                     "height Middle for a closer look."))
    return (lambda u: path(k, u)), k, notes


def _push(c, S, T, half, el, side):
    """From the whole model to the part ``T`` (round T's middle), or – no part – from roomy to close."""
    close = OPTIONS["closeness"].value(c.closeness)
    notes = []
    one = np.zeros(1)

    def stand(subject, margin):
        """Where the camera stands to have ``subject`` in the picture with ``margin`` round it."""
        low = S.low - subject.centre[2]

        def path(k, u):
            return _direction(side, _over(el, low, k)) * k, np.zeros((1, 3)), _ups(1)
        k = _closest(path, subject, (half[0] / margin, half[1] / margin), max(0.0, low) / STEEP, u=one)
        return path(k, one)[0][0], k
    if T is S:
        a, _k = stand(S, 1.04 + 0.8 * close)
        b, k = stand(S, 1.04)
        return (lambda u: (a + (b - a) * u[:, None], np.zeros((len(u), 3)), _ups(len(u)))), k, notes
    a, k0 = stand(S, 1.10)
    b, k = stand(T, 1.8)
    if k > 0.75 * k0:
        b, k = stand(T, 1.10)
        if k > 0.9 * k0:
            notes.append(Note("SAME_SIZE", "The part is nearly as large as the whole model, so the camera hardly moves. "
                                           "Pick a smaller part."))
    a = a + (S.centre - T.centre)
    from_ = S.centre - T.centre

    def path(u):
        s = close * u
        # the aim is always a little further on its way than the camera: the part never leaves the picture
        return a + (b - a) * s[:, None], from_ * ((1.0 - s) ** 1.5)[:, None], _ups(len(u))
    return path, k, notes


def _crane(c, S, tans, side):
    rise = OPTIONS["rise"].value(c.rise)
    flat = _direction(side, 0.0)[0]
    z0 = S.eye - S.centre[2]
    # (from its top – or from the eye, beside a thing lower than that: up is always up)
    z1 = max(S.half[2], z0) + rise * max(S.above, 0.25 * S.length)
    lift = 0.2 * S.half[2]

    def path(k, u):
        pos = flat * (k * (1.0 - 0.15 * u))[:, None]
        pos[:, 2] = z0 + (z1 - z0) * u
        aim = np.zeros((len(u), 3))
        aim[:, 2] = lift * (1.0 - 2.0 * u)
        return pos, aim, _ups(len(u))
    k = _closest(path, S, tans, 0.2 * S.radius)
    return (lambda u: path(k, u)), k, []


def _hero(c, S, tans, turn, side):
    sgn = OPTIONS["way"].value(c.way)
    z = S.eye - S.centre[2]
    lift = 0.2 * S.half[2]

    def path(k, u):
        a = np.radians(side + sgn * turn * u)
        aim = np.zeros((len(u), 3))
        aim[:, 2] = lift
        return np.stack((k * np.cos(a), k * np.sin(a), np.full(len(u), z)), axis=1), aim, _ups(len(u))
    k = _closest(path, S, tans, 0.2 * S.radius)
    return (lambda u: path(k, u)), k, []


def _slide(c, S, tans, half, side):
    share = OPTIONS["travel"].value(c.travel) * OPTIONS["way"].value(c.way)
    turns = OPTIONS["look"].value(c.look)
    d = _direction(side, 10.0)[0]
    right = np.array([-math.sin(math.radians(side)), math.cos(math.radians(side)), 0.0])
    low = S.low - S.centre[2]

    def path(k, u):
        off = right * ((2.0 * u - 1.0) * share * half[0] * k)[:, None]
        p = d * k
        p[2] = max(p[2], low)
        return p + off, np.zeros((len(u), 3)) if turns else off, _ups(len(u))
    k = _closest(path, S, tans, u=_U if turns else np.array([0.5]))
    notes = [] if turns else [Note("PASSES", "Looking straight ahead, the model passes by: its ends leave the picture, "
                                             "its middle stays in. Pick Look: At the model to keep all of it.")]
    return (lambda u: path(k, u)), k, notes


def _top(c, S, tans, side):
    low = S.low - S.centre[2]

    def path(k, u):
        el = 90.0 + (_over(10.0, low, k) - 90.0) * u
        d = _direction(side, el)
        a, e = math.radians(side), np.radians(el)
        # the picture's top, exact also straight above: the plan already lies the way the side view will
        up = np.stack((-np.sin(e) * math.cos(a), -np.sin(e) * math.sin(a), np.cos(e)), axis=1)
        return d * k, np.zeros((len(u), 3)), up
    k = _closest(path, S, tans, max(0.0, low) / STEEP)
    return (lambda u: path(k, u)), k, []


# --- task 0854e: over it, along with it, from one part to another ---------------------------------------------------------

LONG = 1.25                 # a model this many times as long as wide is flown over along its long side


def long_side(model: Subject) -> float:
    """The side (degrees) a Fly-over comes in from by itself: the left end of a long model, or its front end."""
    x, y = model.size[0], model.size[1]
    return -90.0 if y > LONG * x else 180.0


def _fly_over(c, S, half, side):
    """In from one end, over the top, to above the other end; it looks ahead and down at the model. At the start all of
    the model is in the picture, at the end its far end; what it flies over passes under the picture."""
    high, low_end = OPTIONS["flight"].value(c.flight)
    way = -_direction(side, 0.0)[0]
    across = np.array([-way[1], way[0], 0.0])
    reach = float(np.abs(S.corners @ way).max())                       # half its length along the flight
    wide = float(np.abs(S.corners @ across).max())
    # room over the top: enough to see its width pass by
    room = 0.35 * max(2.0 * wide, 0.7 * reach, S.above)
    top = S.half[2]
    floor = S.low - S.centre[2]
    z0, z1 = max(top + high * room, floor), max(top + low_end * room, floor)
    along = S.points @ way
    far = S.points[along > 0.6 * along.max()] if along.max() > 0 else S.points
    end = way * (0.85 * reach)
    end[2] = 0.7 * float(far[:, 2].max())                              # near the top of its far end
    lead = min((z1 - end[2]) / math.tan(math.radians(62.0)), 0.6 * reach)
    b = way * (0.85 * reach - lead)
    b[2] = z1

    def start(k, u):
        n = len(u)
        a = -way * k
        a[2] = z0
        return np.broadcast_to(a, (n, 3)), np.zeros((n, 3)), _ups(n)
    k = _closest(start, S, (half[0] / 1.05, half[1] / 1.05), max(1.05 * reach, z0), u=np.zeros(1))
    a = start(k, np.zeros(1))[0][0]

    def path(u):
        # (what it looks at runs ahead evenly: always in front of the camera, so the picture never turns over)
        return a + (b - a) * u[:, None], end * u[:, None], _ups(len(u))
    return path, k, [Note("OVER", "It flies over the model: all of it is in the picture at the start, its far end at the "
                                  "end. What it has passed leaves the picture.")]


ROOM = 2.0                  # a Follow stands this many times as far as the part just fits: the part may run ahead


def _follow(c, S, T, tans, side):
    """Where a Follow stands: as an Orbit that does not turn, further off, and out of the model's other parts when that
    is not far."""
    tans = tuple(x / ROOM for x in tans)
    path, k, notes = _orbit(c, S, T, tans, 0.0, side)
    if T is not S:
        one = np.zeros(1)
        back = path(one)[0][0]
        back = back / np.linalg.norm(back)
        o = T.centre - S.centre                                        # how far to the outside of the model's box
        with np.errstate(divide="ignore", invalid="ignore"):
            out = np.where(np.abs(back) > 1e-9, (np.sign(back) * S.half - o) / back, np.inf)
        out = float(out.min()) + 0.1 * T.radius
        if k < out <= 2.5 * k and np.all(np.abs(o) <= S.half):
            low = S.low - T.centre[2]
            z = S.eye - T.centre[2] if c.height == "EYE" else None
            far = back * out
            if z is not None:                                          # (a person's eye stays at its height)
                flat = back * [1.0, 1.0, 0.0]
                far = flat / max(np.linalg.norm(flat), 1e-9) * math.sqrt(max(out * out - z * z, k * k - z * z))
                far[2] = z
            far[2] = max(far[2], low)
            k = float(np.linalg.norm(far))

            def path(u):
                return np.broadcast_to(far, (len(u), 3)), np.zeros((len(u), 3)), _ups(len(u))
    return path, k, notes


@dataclass
class Pull:
    """A Focus pull's sharp distance: from the middle of ``near`` to the middle of ``far`` (world, m; one place, or one
    for every moment asked for), round the share ``when`` of the step, over the share ``wide``. ``fstop``: the lens
    opening that shows it."""
    near: np.ndarray
    far: np.ndarray
    when: float
    wide: float
    fstop: float

    def turn(self, p) -> np.ndarray:
        """0 = the near part is sharp … 1 = the far one, at the shares ``p`` of the step's time."""
        x = np.clip((np.asarray(p, dtype=float) - self.when) / self.wide + 0.5, 0.0, 1.0)
        return x * x * (3.0 - 2.0 * x)

    def sharp(self, p, pos, forward) -> np.ndarray:
        a = np.maximum(((self.near - pos) * forward).sum(axis=1), 1e-3)
        b = np.maximum(((self.far - pos) * forward).sum(axis=1), 1e-3)
        s = self.turn(p)
        return 1.0 / ((1.0 - s) / a + s / b)              # (evenly in 1 / distance, as a focus ring turns)


BLUR = 0.025                # the part that is not sharp: a point of it is drawn this share of the picture wide
WIDEST = 0.004              # f-stop: no lens has it, but a picture that is worked out may (a ship needs it)
CREEP = 0.04                # the camera comes this share of its distance nearer: a still picture looks dead


def opening(lens: float, one: float, other: float, share: float = BLUR) -> float:
    """The f-stop at which a point ``other`` m away is drawn ``share`` of the picture wide while ``one`` m is sharp (thin
    lens; the smaller of both ways round)."""
    f = lens / 1000.0
    lo, hi = sorted((max(one, 1.01 * f), max(other, 1.01 * f)))
    return f * f * (hi - lo) / (hi * max(lo - f, 1e-6) * share * SENSOR / 1000.0) if hi > lo else 0.0


def blur_of(lens: float, fstop: float, one: float, other: float) -> float:
    """The share of the picture a point ``other`` m away is drawn wide while ``one`` m is sharp."""
    f = lens / 1000.0
    return f * f * abs(other - one) / (max(fstop, 1e-9) * max(other, 1e-9) * max(one - f, 1e-6)) / (SENSOR / 1000.0)


def _focus_pull(c, S, N, F, lens, half):
    """The place that shows the near part ``N`` large and the far one ``F`` well behind it, beside it in the picture (round
    N's middle): the best of the directions round N."""
    gap = F.centre - N.centre
    apart = float(np.linalg.norm(gap))
    az0 = math.degrees(math.atan2(-gap[1], -gap[0])) if math.hypot(gap[0], gap[1]) > 0.02 * apart else facing(S, N)
    turn = np.concatenate([np.arange(4.0, 60.0, 4.0), np.arange(60.0, 181.0, 15.0)])
    # (your own side: exactly from there – for when something else stands in the way, which it cannot know)
    turn = np.array([c.side]) if c.side is not None else az0 + np.concatenate([-turn, turn])
    az, el = np.meshgrid(turn, [3.0, 8.0, 14.0, 22.0, 32.0, 44.0, 56.0], indexing="ij")
    az, el = az.ravel(), el.ravel()
    back = _direction(az, el)
    n = len(back)
    r, v, f, _d = _axes(back, np.zeros((n, 3)), _ups(n))

    def fit(points, room):
        """The distance from N's middle at which ``points`` (round it) fill 1 / room of the picture, per direction."""
        x = np.maximum(np.abs(points @ r.T) / half[0], np.abs(points @ v.T) / half[1])
        return (room * x + points @ back.T).max(axis=0)
    d = np.maximum(fit(N.first, 3.0), 1.5 * N.radius)
    low = S.low - N.centre[2]
    best, out = None, None
    for far_off in (1.0, 1.5, 2.2, 3.2, 5.0, 8.0):               # (step back until both are in)
        k = d * far_off
        pos = back * k[:, None]
        pos[:, 2] = np.maximum(pos[:, 2], low)
        to_far = gap - pos
        aim = np.zeros((n, 3))
        # it looks between the two: half way in the picture
        a, b = -pos / _length(pos)[:, None], to_far / np.maximum(_length(to_far), 1e-9)[:, None]
        mid = a + b
        good = (a * b).sum(axis=1) > 0.3
        mid[~good] = a[~good]
        aim = pos + mid / np.maximum(_length(mid), 1e-9)[:, None] * _length(pos)[:, None]
        R, V, G, _k = _axes(pos, aim, _ups(n))

        def seen(points):
            """(how far they reach in the picture, the nearest one's depth, the picture's sides they take)"""
            z = points @ G.T - (pos * G).sum(axis=1)
            ok = z > 1e-6
            zz = np.where(ok, z, 1.0)
            x = (points @ R.T - (pos * R).sum(axis=1)) / zz / half[0]
            y = (points @ V.T - (pos * V).sum(axis=1)) / zz / half[1]
            return np.where(ok.all(axis=0), np.maximum(np.abs(x), np.abs(y)).max(axis=0), np.inf), z.min(axis=0), x, y
        rn, zn, xn, yn = seen(N.first)
        rf, zf, xf, yf = seen(F.first + gap)
        cf = seen(gap[None])
        cn = seen(np.zeros((1, 3)))
        near_z, far_z = cn[1], cf[1]
        deep = np.where((near_z > 0) & (far_z > near_z), 1.0 - near_z / np.maximum(far_z, 1e-9), 0.0)
        # the far part's middle beside the near part, not behind it
        mx, my = cf[2][0], cf[3][0]
        inside = (np.minimum(mx - xn.min(axis=0), xn.max(axis=0) - mx) > -0.03) & \
                 (np.minimum(my - yn.min(axis=0), yn.max(axis=0) - my) > -0.03)
        hides = inside | ((xf.min(axis=0) >= xn.min(axis=0)) & (xf.max(axis=0) <= xn.max(axis=0)) &
                          (yf.min(axis=0) >= yn.min(axis=0)) & (yf.max(axis=0) <= yn.max(axis=0)))
        size = np.maximum(xf.max(axis=0) - xf.min(axis=0), yf.max(axis=0) - yf.min(axis=0)) / 2.0
        clear = (np.abs(pos + N.centre - S.centre) > S.half).any(axis=1)
        inbox = (np.abs(pos) < N.half * 1.05).all(axis=1) | (np.abs(pos - gap) < F.half * 1.05).all(axis=1)
        must = (rn <= 0.92) & (np.maximum(np.abs(mx), np.abs(my)) <= 0.8) & ~inbox & (far_z > near_z)
        score = 2.0 * np.minimum(deep, 0.6) - 2.0 * np.maximum(1.0 - deep / 0.15, 0.0) + 0.5 * np.minimum(size, 0.4) + 0.4 * clear - 1.5 * hides \
            - 0.6 * np.maximum(rf - 1.0, 0.0).clip(0.0, 1.0) - 0.004 * np.abs(el - 10.0) - 0.12 * math.log(far_off) \
            + 0.3 * np.minimum(rn, 0.4)
        score = np.where(must, score, -np.inf)
        i = int(np.argmax(score))
        if np.isfinite(score[i]) and (best is None or score[i] > best + 1e-9):
            best, out = float(score[i]), (pos[i].copy(), aim[i].copy(), bool(hides[i]), float(size[i]))
    notes = []
    if out is None:                                              # (one part round the other, or far too large)
        path, k, _n = _orbit(Choices(height="MIDDLE"), S, S, tuple(x / 1.05 for x in half), 0.0, az0)
        at = path(np.zeros(1))[0][0] + S.centre - N.centre
        out = (at, S.centre - N.centre, False, 1.0)
        notes.append(Note("NO_PULL", "No place shows one part well behind the other. Pick two parts that stand further "
                                     "apart."))
    pos, aim, hides, size = out
    fwd = (aim - pos) / np.linalg.norm(aim - pos)
    near_z, far_z = float(-pos @ fwd), float((gap - pos) @ fwd)
    stop = max(WIDEST, opening(lens, near_z, far_z)) if min(near_z, far_z) > 0 else 1.0
    if not notes:
        if min(blur_of(lens, stop, near_z, far_z), blur_of(lens, stop, far_z, near_z)) < 0.4 * BLUR:
            notes.append(Note("NO_PULL", "From here the change of sharpness can hardly be seen. Pick a smaller near part, or a "
                                         "far part that stands further behind it."))
        elif hides:
            notes.append(Note("HIDES", "The near part stands in front of the far one. Pick a far part beside it."))
        elif size < 0.02:
            notes.append(Note("FAR_SMALL", "The far part is very small in the picture. Pick a larger one, or one closer by."))
    step = fwd * (CREEP * near_z)

    def path(u):
        return pos + step * u[:, None], aim + step * u[:, None], _ups(len(u))
    return path, float(np.linalg.norm(pos)), notes, stop


def ends_of(S: Subject) -> tuple[Subject, Subject]:
    """The front and the back of the model as two parts: what a Focus pull shows until two parts are picked."""
    out = []
    for s in (-1.0, 1.0):
        mid = S.centre + [s * 0.35 * S.half[0], s * 0.85 * S.half[1], 0.0]
        out.append(Subject(mid - 0.15 * S.half, mid + 0.15 * S.half, S.ground))
    return tuple(out)


def make(choices: Choices, model: Subject, part: Subject | None = None, aspect: float = 16.0 / 9.0,
         other: Subject | None = None) -> Move:
    """The move ``choices`` makes on ``model`` (or round / to ``part``) in a picture ``aspect`` wide for its height.
    ``other``: the far part of a Focus pull (``part`` = the near one).
    Raises ValueError in plain words for a choice that is not there."""
    c = choices
    if c.kind not in KINDS:
        raise ValueError(f"Camera move: '{c.kind}' is not one of {', '.join(KINDS)}")
    if not aspect > 0.0 or not math.isfinite(aspect):
        raise ValueError("a camera move needs the picture's shape")
    if c.motion not in ("SMOOTH", "EASE_IN", "EASE_OUT", "LINEAR", "MACHINE"):
        raise ValueError(f"Motion: '{c.motion}' is not one of SMOOTH, EASE_IN, EASE_OUT, LINEAR, MACHINE")
    kind = KINDS[c.kind]
    for key in kind.options:
        if key in OPTIONS:
            OPTIONS[key].value(getattr(c, key))
    S = model
    T = part if part is not None and kind.part else S
    lens = float(c.lens or kind.lens)
    half = half_tans(lens, aspect)
    shaky = 0.0
    if c.shake != "NONE":
        if c.shake not in SHAKES:
            raise ValueError(f"Shake: '{c.shake}' is not one of NONE, {', '.join(SHAKES)}")
        # room for the shake: what it turns the picture's edge by
        shaky = 1.5 * math.radians(SHAKES[c.shake].turn) * max(0.0, c.strength)
    margin = {"CRANE_UP": 1.06, "CRANE_DOWN": 1.06, "SLIDE": 1.05}.get(c.kind, 1.03)
    if "distance" in kind.options:
        margin = OPTIONS["distance"].value(c.distance)
    half = tuple(math.tan(max(0.2 * math.atan(x), math.atan(x) - shaky)) for x in half)
    tans = (half[0] / margin, half[1] / margin)
    turn = 360.0 if c.kind == "LOOP" else min(360.0, abs(float(kind.turn if c.turn is None else c.turn)))
    own = {"ORBIT": -60.0, "LOOP": -60.0, "PUSH_IN": -50.0, "PULL_OUT": -50.0, "CRANE_UP": -40.0, "CRANE_DOWN": -40.0,
           "HERO": -80.0, "SLIDE": -90.0, "FOLLOW": -50.0}
    side = c.side if c.side is not None else own.get(c.kind, 0.0)
    if c.kind in ("TOP_DOWN", "TOP_UP") and c.side is None:
        side = OPTIONS["ends"].value(c.ends)
    if c.kind == "FLY_OVER" and c.side is None:
        side = long_side(S)
    pull = None
    base, size = kind.seconds, S.length
    if c.kind in ("ORBIT", "LOOP"):
        path, k, notes = _orbit(c, S, T, tans, turn, side)
        size = T.length
        if c.kind == "ORBIT":
            base *= max(0.5, turn / 180.0)
    elif c.kind in ("PUSH_IN", "PULL_OUT"):
        path, k, notes = _push(c, S, T, half, 22.0, side)
    elif c.kind in ("CRANE_UP", "CRANE_DOWN"):
        path, k, notes = _crane(c, S, tans, side)
    elif c.kind == "HERO":
        path, k, notes = _hero(c, S, tans, turn, side)
    elif c.kind == "SLIDE":
        path, k, notes = _slide(c, S, tans, half, side)
    elif c.kind == "FLY_OVER":
        path, k, notes = _fly_over(c, S, half, side)
    elif c.kind == "FOLLOW":
        path, k, notes = _follow(c, S, T, tans, side)
        if part is None:
            notes = notes + [Note("PICK", "Pick the part the camera goes along with: until then it stands still.")]
    elif c.kind == "FOCUS_PULL":
        near, far = (part, other) if part is not None and other is not None else ends_of(S)
        T = near
        path, k, notes, stop = _focus_pull(c, S, near, far, lens, half)
        pull = Pull(near.centre, far.centre, OPTIONS["when"].value(c.when), 0.34, stop)
        if part is None or other is None:
            notes = [Note("PICK", "Pick the near part and the far part. Until then it goes from the front of the model to its "
                                  "back.")]
    else:
        path, k, notes = _top(c, S, tans, side)
    if c.kind in ("PULL_OUT", "CRANE_DOWN", "TOP_UP"):
        path = _along(path)
    seconds = float(c.seconds) if c.seconds else seconds_for(size, base, c.pace)
    move = Move(c, kind.label, T, path, T.centre, (lambda u: np.full(len(u), lens)), max(seconds, 1e-3), aspect, k,
                closed=c.kind == "LOOP", pull=pull, low=S.low)
    move.notes = tuple(notes + _notes(move, S, T))
    return move


def _notes(move: Move, S: Subject, T: Subject) -> list:
    out = []
    low_kinds = ("HERO", "CRANE_UP", "CRANE_DOWN")
    if S.eye - S.ground < EYE - 1e-9 and (move.choices.kind in low_kinds or
                                          (move.choices.kind in ("ORBIT", "LOOP") and move.choices.height == "EYE")):
        out.append(Note("SMALL", f"This is smaller than a person, so the camera stands {_metres(S.eye - S.ground)} above "
                                 "the ground instead of at a person's eye."))
    pos = move.path(_U)[0] + move.origin
    if T is not S:
        if T.hi[2] <= S.ground:
            out.append(Note("UNDER", "The part lies under the ground or the water: it may not be seen."))
        if not _outside(pos - S.centre, S.half, 0.0):
            out.append(Note("AMONG", "The camera comes in among the model's other parts: look whether one stands in the "
                                     "way, or start from another side."))
    passes = (move.choices.kind == "SLIDE" and move.choices.look == "AHEAD") or \
        move.choices.kind in ("FLY_OVER", "FOCUS_PULL")                              # (says so itself)
    if not passes and float(move.reach(n=STEPS, first=True).max()) > 1.0 + 1e-6:
        out.append(Note("LEAVES", "It does not stay in the picture the whole way."))
    return out


# ---------------------------------------------------------------------------
# Follow: along with a part that moves (task 0854e)
# ---------------------------------------------------------------------------

SEAT, LOOK = 0.25, 0.2      # the camera lags at most this share of its distance; the part leaves the picture's middle by at
#                             most this share of the half picture
BAR = 0.25                   # the shortest bar a camera is drawn on behind a part, as a share of its distance
MOVES = 1e-6                # m: less is standing still


def _late(track, dt: float, lag: float) -> np.ndarray:
    """``track`` (n x 3) a little late and without its jerks: a spring that never swings over. A part that moves already at
    the first moment is not caught up with: the lag is there from the start."""
    if lag <= 0.0 or len(track) < 2:
        return track.copy()
    w = 2.0 / lag                                        # at an even speed it runs ``lag`` seconds behind
    e = math.exp(-w * dt)
    out = np.empty_like(track)
    for axis in range(3):
        line = track[:, axis].tolist()
        v = (line[1] - line[0]) / dt
        x = line[0] - v * lag
        got = [x]
        for to in line[1:]:
            # towards where the part is now, with the part's own speed taken along over the picture
            off = x - to
            tmp = (v + w * off) * dt
            v = (v - w * tmp) * e
            x = to + (off + tmp) * e
            got.append(x)
        out[:, axis] = got
    return out


def _trailing(track, dt: float, lag: float, most: float) -> np.ndarray:
    """``track`` a little late, never further than ``most`` from it: a part too quick for that gets less lag over the
    whole step (cutting the way short instead stops the camera dead when the part stops)."""
    for _ in range(12):
        out = _late(track, dt, lag)
        off = float(np.sqrt(((out - track) ** 2).sum(axis=1)).max())
        if off <= most or lag <= dt:
            break
        lag *= max(0.1, 0.98 * most / off)
    return track + (out - track) * min(1.0, most / max(off, 1e-12))


def _drawn(track, back, d: float) -> np.ndarray:
    """The flat directions (n x 2) from a part to the camera it draws along behind it on a bar of ``d`` m."""
    out = np.empty((len(track), 2))
    x, y = track[0, 0] + back[0] * d, track[0, 1] + back[1] * d
    for i, (px, py) in enumerate(track[:, :2].tolist()):
        dx, dy = x - px, y - py
        n = math.hypot(dx, dy) or 1.0
        dx, dy = dx / n, dy / n
        x, y = px + dx * d, py + dy * d
        out[i] = dx, dy
    return out


def heads(track, far: float):
    """The flat way (unit, 2) a part first goes – looked at over ``far`` m of its way –, or None when it does not."""
    off = track[:, :2] - track[0, :2]
    n = np.hypot(off[:, 0], off[:, 1])
    if n.max() <= MOVES:
        return None
    i = int(np.argmax(n >= min(far, n.max())))
    return off[i] / n[i]


def follow(move: Move, track, fps: float, ground: Callable | None = None, still: bool = False) -> Frames:
    """The Follow ``move`` taken along with its part: ``track`` (n x 3) = the part's middle at every picture. The camera is
    ``lag`` seconds late at an even speed and catches up softly; it looks at the part, a little late too, so the part runs
    ahead in the picture but never out of it. It never comes lower than ``ground(x, y)`` (n heights; None: than the move's
    own ground). ``still``: without the move's shake."""
    c = move.choices
    track = np.asarray(track, dtype=float).reshape(-1, 3)
    n = len(track)
    t = np.arange(n) / fps
    zero = np.zeros(1)
    pos0, aim0, _up = move.path(zero)
    seat = pos0[0] - aim0[0]                                          # from the part to the camera
    d = float(np.linalg.norm(seat))
    lag = OPTIONS["lag"].value(c.lag)
    dt = 1.0 / fps
    lens = move.lens_at(np.zeros(n))
    half = min(half_tans(float(lens[0]), move.aspect))
    slow = _trailing(track, dt, lag, SEAT * d)
    aim = _trailing(track, dt, 0.35 * lag, LOOK * d * half)
    flat = float(math.hypot(seat[0], seat[1]))
    way = heads(slow, 0.25 * d) if OPTIONS["where"].value(c.where) else None
    if way is not None and flat > 1e-6:
        out = np.empty_like(track)
        # drawn on a bar: a small swing hardly turns it; the further the part goes, the shorter the bar, so it stays behind a
        # vehicle through its bends
        gone = float(np.hypot(*np.diff(slow[:, :2], axis=0).T).sum())
        out[:, :2] = _drawn(slow, -way, flat * min(1.0, max(BAR, 0.6 * flat / max(gone, 1e-9)))) * flat
        out[:, 2] = seat[2]
        pos = slow + out
    else:
        pos = slow + seat
    if c.height == "EYE":                                             # (a person walks along: at one height)
        pos[:, 2] = track[0, 2] + seat[2]
    low = move.low if ground is None else np.maximum(np.asarray(ground(pos[:, 0], pos[:, 1]), dtype=float), move.low)
    lift = np.maximum(low - pos[:, 2], 0.0)
    if lift.max() > 0.0:                                              # up in time, softly: the highest need near by
        w = max(1, int(round(0.8 * fps)))
        wide = np.lib.stride_tricks.sliding_window_view(np.pad(lift, 2 * w, mode="edge"), 2 * w + 1).max(axis=1)
        soft = np.hanning(2 * w + 3)[1:-1]
        pos[:, 2] += np.convolve(wide, soft / soft.sum(), mode="valid")
    r, v, f, dist = _axes(pos, aim, _ups(n))
    if c.shake != "NONE" and c.strength > 0.0 and not still:
        r, v, f = _turned(r, v, f, shake_at(c.shake, t, max(n - 1, 1) / fps, c.strength, c.seed, speed=c.shake_speed))
        aim = pos + f * dist[:, None]
    return Frames(t, pos, aim, r, v, f, lens, dist)


# ---------------------------------------------------------------------------
# "Move to" as an arc
# ---------------------------------------------------------------------------

def _stand(matrix, middle):
    """A camera matrix as (what it looks at, side, height, lean, distance): the way ``swing`` goes between them."""
    m = np.asarray(matrix, dtype=float)
    pos, back, right = m[:3, 3], m[:3, 2], m[:3, 0]
    back, right = back / np.linalg.norm(back), right / np.linalg.norm(right)
    d = float((pos - middle) @ back)                                   # how far the middle lies in front of it
    if d <= 0.05 * float(np.linalg.norm(pos - middle)):
        d = float(np.linalg.norm(pos - middle))
    d = max(d, 1e-6)
    el = math.atan2(back[2], math.hypot(back[0], back[1]))
    if math.hypot(back[0], back[1]) < 0.02:                            # straight above / below: the picture says the side
        az = math.atan2(-right[0], right[1])
    else:
        az = math.atan2(back[1], back[0])
    r0 = np.array([-math.sin(az), math.cos(az), 0.0])
    u0 = np.cross(back, r0)
    return pos - back * d, az, el, math.atan2(float(right @ u0), float(right @ r0)), d


def _wider(path, u, hump, points, lens, aspect: float):
    """How much further off the cameras of an arc have to stand for ``points`` to stay in the picture: a function of the
    share of the way (1 at both ends, no jump), or None when they are in anyway."""
    l0, l1 = math.log(lens[0]), math.log(lens[1])
    e = np.array([0.0, 1.0])
    tx, ty = half_tans(1.0, aspect)

    def need(u, edge):
        """The distance each camera needs, as a share of the one it has (> 1: further off)."""
        pos, aim, up = path(u)
        r, v, f, d = _axes(pos, aim, up)
        mm = np.exp(l0 + (l1 - l0) * u)
        near = (aim * f).sum(axis=1) - points @ f.T
        x = np.abs(points @ r.T - (aim * r).sum(axis=1)) * mm / (tx * edge) + near
        y = np.abs(points @ v.T - (aim * v).sum(axis=1)) * mm / (ty * edge) + near
        return np.maximum(x, y).max(axis=0) / d
    # the picture's edge – or, where an end shows less than all of it, what that end shows
    lo, hi = np.full(2, 0.05), np.full(2, 50.0)
    if (need(e, hi) > 1.0).any():
        return None                                                    # (it stands in the model, or looks past it)
    for _ in range(40):
        mid = np.sqrt(lo * hi)
        out = need(e, mid) > 1.0
        lo, hi = np.where(out, mid, lo), np.where(out, hi, mid)
    ends = np.log(np.maximum(hi, 0.97))
    more = need(u, np.exp(ends[0] + (ends[1] - ends[0]) * u)) - 1.0
    if more.max() <= 1e-9:
        return None
    # the hump that needs the least: round (no jump in speed) unless a flatter one does with much less
    k2, k1 = float((more / hump).max()), float((more / np.sqrt(hump)).max())
    if k2 <= 1.5 * k1:
        return lambda u: 1.0 + k2 * 1.002 * np.sin(np.pi * u) ** 2
    return lambda u: 1.0 + k1 * 1.002 * np.abs(np.sin(np.pi * u))


def swing(a, b, middle, lens=(50.0, 50.0), box: Subject | None = None, seconds: float = 3.0, motion: str = "SMOOTH",
          ramp: float = 1.5, aspect: float = 16.0 / 9.0) -> Move:
    """"Move to" as an arc: from the camera matrix ``a`` to ``b`` (4 x 4, world) round ``middle`` (the model's), with
    ``lens`` = the two focal lengths. What they look at, the side, the height, the lean and – evenly – the size of the
    model in the picture go from one to the other; it starts and ends exactly on the two cameras. ``box``: the model;
    the arc widens where it would cut through it or under its ground, and (task 0854e) where a corner of it would leave the
    picture – a camera that shows only a piece of it at an end shows no less on the way."""
    middle = np.asarray(middle, dtype=float)
    (p0, az0, el0, ro0, d0), (p1, az1, el1, ro1, d1) = (_stand(m, middle) for m in (a, b))

    def short(x):
        return (x + math.pi) % (2.0 * math.pi) - math.pi
    daz, dro = short(az1 - az0), short(ro1 - ro0)
    p0, p1 = p0 - middle, p1 - middle
    grow = [0.0, 0.0]                                                  # wider half way, higher half way

    def way(u):
        az, el, ro = az0 + daz * u, el0 + (el1 - el0) * u, ro0 + dro * u
        back = np.stack((np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)), axis=1)
        r0 = np.stack((-np.sin(az), np.cos(az), np.zeros(len(u))), axis=1)
        up0 = _cross(back, r0)
        up = up0 * np.cos(ro)[:, None] - r0 * np.sin(ro)[:, None]
        aim = p0 + (p1 - p0) * u[:, None]
        # (the size in the picture = lens / distance: both on logarithms, so it never grows past its two ends)
        d = np.exp(math.log(d0) + (math.log(d1) - math.log(d0)) * u)
        return back, up, aim, d

    def path(u):
        back, up, aim, d = way(u)
        hump = np.sin(np.pi * u) ** 2                                  # nothing at both ends, and no jump in speed
        pos = aim + back * (d * (1.0 + grow[0] * hump))[:, None]
        pos[:, 2] += grow[1] * hump
        return pos, aim, up
    notes = []
    if box is not None:
        u = np.linspace(0.0, 1.0, 129)[1:-1]
        hump = np.sin(np.pi * u) ** 2
        off = box.centre - middle
        half = box.half * 1.03 + 0.02 * box.radius
        ends = path(np.array([0.0, 1.0]))[0] - off
        if (np.abs(ends) > box.half).any(axis=1).all():                # (a camera inside the model is there on purpose)
            back, _up, aim, d = way(u)
            o = aim - off
            with np.errstate(divide="ignore", invalid="ignore"):
                x, y = (-half - o) / back, (half - o) / back
            still = np.abs(back) < 1e-12
            inside = np.abs(o) <= half
            enter = np.where(still, np.where(inside, -np.inf, np.inf), np.minimum(x, y)).max(axis=1)
            leave = np.where(still, np.where(inside, np.inf, -np.inf), np.maximum(x, y)).min(axis=1)
            hit = (enter < d) & (d < leave)
            if hit.any():
                grow[0] = float(((leave[hit] / d[hit] - 1.0) / hump[hit]).max())
                if grow[0] > 2.0:
                    grow[0] = 0.0
                    notes.append(Note("THROUGH", "The way between these two cameras goes through the model. Put a camera "
                                                 "in between."))
        pos = path(u)[0]
        floor = min(box.low - middle[2], float(path(np.array([0.0, 1.0]))[0][:, 2].min()))
        under = (floor - pos[:, 2]) / hump
        if under.max() > 0.0:
            grow[1] = float(under.max())
        # task 0854e: all of it in the picture on the way (from above to the end of a long machine it grew out of it)
        wider = _wider(path, u, hump, box.points + off, lens, aspect)
        if wider is not None:
            plain = path

            def path(u):
                pos, aim, up = plain(u)
                return aim + (pos - aim) * wider(u)[:, None], aim, up
    l0, l1 = math.log(lens[0]), math.log(lens[1])
    T = box or Subject(middle, middle)
    return Move(Choices(kind="SWING", motion=motion, ramp=ramp), "Move to", T, path, middle,
                (lambda u: np.exp(l0 + (l1 - l0) * u)), max(float(seconds), 1e-3), aspect, d1, notes=tuple(notes))
