"""A vehicle on its wheels (task 0847a, study 0598 V1): wheels, steering and suspension as plain joints – no Blender.

**One text for one vehicle – the spec** (a plain dict, kept as JSON): the vehicle's frame, its axles, per side the wheel,
the knuckle and the suspension's parts and points, the steering wheel, the coupling. ``vehicle_find.py`` proposes it from
a model's shapes; a library vehicle (task 0836) brings it ready. The format is described in ``tasks/0847/RIG-API.md``.

**The plan.** ``plan(spec)`` turns the spec into a list of ``Joint``s: which parts, on which other joint, about or along
which axis, and the **table** by which it follows one of the leaders. Only three kinds of joints are leaders – values a
user, a lead motion, an animation step or a drive (0846c) sets:

* ``steer``            the angle of a bicycle's front wheel, + = left: tan(steer) = |L| x the curve's 1/R. Every steered
                       wheel gets its own angle from it (Ackermann, about the line of the axles that do not steer);
* ``<axle><side>.roll``    the wheel's turn, + = forward: metres rolled / tyre radius;
* ``<axle><side>.travel``  metres the wheel centre stands higher against the body than in the CAD.

Everything else (arms, uprights, dampers, tie rods, rack, track rod, steering wheel) follows them by tables, so the app
needs no Python while it plays. The tables of the planar suspensions come from the app's mechanism solver
(``core/linkages.py``), as study 0306's ``tasks/0598/proto/kin.py`` (a test holds them equal).

Vehicle frame: x forward, y left, z up, metres; z = 0 the ground, x = 0 the front axle, y = 0 the middle.
Sides: "L", "R", or "M" for a single wheel in the middle.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import linkages as LK
from . import units_text as ut

FORMAT = 1
NONE, SIMPLE, WISHBONE, STRUT, TRAILING, RIGID = "NONE", "SIMPLE", "DOUBLE_WISHBONE", "STRUT", "TRAILING_ARM", "RIGID"
KINDS = (NONE, SIMPLE, WISHBONE, STRUT, TRAILING, RIGID)
WORDS = {NONE: "None", SIMPLE: "Up and down", WISHBONE: "Double wishbone", STRUT: "Strut", TRAILING: "Trailing arm",
         RIGID: "Rigid axle"}
SIDES = {"L": 1.0, "R": -1.0, "M": 1.0}
SIDE_WORDS = {"L": "left", "R": "right", "M": ""}
# the parts a kind moves besides wheel and knuckle: (role, words, needed)
ROLES = {
    NONE: (), SIMPLE: (),
    WISHBONE: (("lower_arm", "lower arm", True), ("upper_arm", "upper arm", True)),
    STRUT: (("lower_arm", "lower arm", True), ("damper_high", "strut's rod", False)),
    TRAILING: (("arm", "trailing arm", True),),
    RIGID: (),
}
MORE_ROLES = (("damper_low", "damper's lower part"), ("damper_high", "damper's upper part"), ("spring", "spring"),
              ("tie_rod", "tie rod"), ("ram_barrel", "steering cylinder"), ("ram_rod", "steering cylinder's rod"))
NEED = {WISHBONE: ("lca_in_f", "lca_in_r", "lca_out", "uca_in_f", "uca_in_r", "uca_out"),
        STRUT: ("lca_in_f", "lca_in_r", "lca_out", "strut_top"), TRAILING: ("arm_pivot",)}
POINT_WORDS = {
    "lca_in_f": "the lower arm's round holes on the body", "lca_in_r": "the lower arm's round holes on the body",
    "lca_out": "the lower arm's outer joint", "uca_in_f": "the upper arm's round holes on the body",
    "uca_in_r": "the upper arm's round holes on the body", "uca_out": "the upper arm's outer joint",
    "strut_top": "the strut's top", "arm_pivot": "the arm's round hole on the body"}

ROWS = 37                       # keys of a suspension table (the study's)
CAB_MIRROR = math.radians(3.0)     # how far a mirror may shake
STEER_ROWS = 41                 # keys of a steering table
SKEW_ARMS = 10.0                # degrees: two wishbones' pivots may point this far apart (the mechanism is flat)
SKEW_ALONG = 25.0               # … and a wishbone's pivot off the vehicle's length
SKEW_TRAILING = 30.0            # … and a trailing arm's off its width
MAX_STEER = math.radians(35.0)
RATIO = 15.0                    # turns of the steering wheel per turn of the wheels (a car's usual 14 – 18)
X, Y, Z = np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])


class NoFit(ValueError):
    """A suspension kind does not fit the parts: the text says why, in words."""


# ---------------------------------------------------------------------------------------------------- small helpers

def unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v * 0.0


def angle_between(a, b) -> float:
    """Degrees between two lines (their directions' signs do not count)."""
    return math.degrees(math.acos(min(1.0, abs(float(unit(a) @ unit(b))))))


def turn(axis, angle: float) -> np.ndarray:
    """3 x 3: right-handed turn about ``axis``."""
    a = unit(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(angle) * K + (1 - math.cos(angle)) * (K @ K)


def turn_about(p, axis, angle: float) -> np.ndarray:
    """4 x 4: turn about the line through ``p`` along ``axis``."""
    M = np.eye(4)
    M[:3, :3] = turn(axis, angle)
    M[:3, 3] = np.asarray(p, float) - M[:3, :3] @ np.asarray(p, float)
    return M


def shift(d) -> np.ndarray:
    M = np.eye(4)
    M[:3, 3] = d
    return M


def key(axle: int, side: str = "", what: str = "") -> str:
    """The name of a joint inside a vehicle: ``key(0, "L", "roll")`` = "1L.roll"."""
    return f"{axle + 1}{side}" + (f".{what}" if what else "")


def axle_name(spec: dict, i: int) -> str:
    n = str(spec["axles"][i].get("name") or "")
    if n:
        return n
    last = len(spec["axles"]) - 1
    return "Front" if i == 0 else "Rear" if i == last else f"Axle {i + 1}"


def wheel_words(spec: dict, i: int, side: str) -> str:
    """"Front left", "Rear right", "Front" (a single wheel)."""
    return f"{axle_name(spec, i)} {SIDE_WORDS[side]}".strip()


def sides_of(axle: dict) -> list:
    return [s for s in ("L", "R", "M") if s in axle.get("sides", {})]


def stations(spec: dict) -> list:
    """[(axle number, side, its data)], front to back, left first."""
    return [(i, s, a["sides"][s]) for i, a in enumerate(spec["axles"]) for s in sides_of(a)]


def centre(side: dict) -> np.ndarray:
    return np.asarray(side["wheel"]["at"], float)


def radius(side: dict) -> float:
    return float(side["wheel"]["r"])


def axle_x(axle: dict) -> float:
    return float(np.mean([centre(axle["sides"][s])[0] for s in sides_of(axle)]))


# ---------------------------------------------------------------------------------------------------- steering

def steered(spec: dict) -> list:
    return [i for i, a in enumerate(spec["axles"]) if a.get("steered") and sides_of(a)]


def turn_line(spec: dict) -> float:
    """x of the line the vehicle turns about: the middle of the axles that do not steer; all steer: of all, or where the
    text's ``turns_about`` says (a trailer led by its king pin, task 0884c)."""
    st = set(steered(spec))
    xs = [axle_x(a) for i, a in enumerate(spec["axles"]) if i not in st and sides_of(a)]
    if not xs and st and spec.get("turns_about") is not None:
        return float(spec["turns_about"])
    return float(np.mean(xs or [axle_x(a) for a in spec["axles"] if sides_of(a)] or [0.0]))


def steer_base(spec: dict) -> float:
    """|L|: from the turning line to the steered axle furthest from it (m); 0 = this vehicle does not steer."""
    xc = turn_line(spec)
    return max((abs(axle_x(spec["axles"][i]) - xc) for i in steered(spec)), default=0.0)


def crab_most(spec: dict) -> float:
    """The largest crab angle (rad; task 0847b): every wheel the same way, so the vehicle goes slantwise without turning.
    0 = it cannot: only a vehicle that steers with every axle can."""
    on = [i for i, a in enumerate(spec["axles"]) if sides_of(a)]
    return abs(float(spec.get("crab") or 0.0)) if len(on) > 1 and steered(spec) == on else 0.0


def curve_of(spec: dict, steer: float) -> float:
    """1 / R of the way of the turning line's middle, + = left."""
    L = steer_base(spec)
    return math.tan(steer) / L if L > 1e-6 else 0.0


def steer_of(spec: dict, curve: float) -> float:
    """The Steer joint's value for a way's 1 / R – what a drive writes."""
    return math.atan(curve * steer_base(spec))


def heading(spec: dict, at, curve: float) -> float:
    """The direction a wheel at ``at`` must roll in on a curve (rad, + = left)."""
    return math.atan2(curve * (float(at[0]) - turn_line(spec)), 1.0 - curve * float(at[1]))


def largest_steer(spec: dict) -> float:
    """The Steer value at which the innermost steered wheel stands at the vehicle's largest angle."""
    most = float(spec.get("max_steer") or MAX_STEER)
    st = steered(spec)
    at = [(spec["axles"][i], s) for i, s, _d in stations(spec) if i in st]
    if not at or steer_base(spec) < 1e-6:
        return 0.0

    def worst(v):
        c = curve_of(spec, v)
        return max(abs(wheel_turn(spec, a, s, sg * c)[1]) for a, s in at for sg in (1.0, -1.0))
    lo, hi = 0.0, min(most, math.radians(80.0))
    if worst(hi) <= most:
        return hi
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if worst(mid) <= most else (lo, mid)
    return lo


def knuckle_angle(pin, wheel_axis, want: float) -> float:
    """The turn about the (leaning) king pin that makes the wheel roll in direction ``want`` (from where it rolls as
    the CAD has it): the turned axis must be square to that direction, which gives two answers – the one nearer."""
    pin, a0 = unit(pin), unit(wheel_axis)
    h = want + math.atan2(-a0[0], a0[1])
    u = np.array([math.cos(h), math.sin(h), 0.0])
    c = float(pin @ a0) * float(pin @ u)
    a, b = float(a0 @ u) - c, float(np.cross(pin, a0) @ u)
    n = math.hypot(a, b)
    if n < 1e-9 or abs(c) > n:
        return want
    mid, off = math.atan2(b, a), math.acos(-c / n)
    near = lambda v: want + math.remainder(v - want, 2 * math.pi)       # noqa: E731
    return min(near(mid + off), near(mid - off), key=lambda v: abs(v - want))


def wheel_turn(spec: dict, axle: dict, side: str, curve: float) -> tuple:
    """(turn about the king pin, rolling direction, the wheel's centre then) of a steered wheel on a curve. The centre
    swings round the king pin as the wheel steers, and the direction is asked where it then stands."""
    d = axle["sides"][side]
    w, (p, pin), ax = centre(d), king_pin(axle, side), roll_axis(d)
    c0, phi, h = np.append(w, 1.0), 0.0, 0.0
    for _ in range(40):
        h = heading(spec, w, curve)
        now = knuckle_angle(pin, ax, h)
        w = (turn_about(p, pin, now) @ c0)[:3]
        if abs(now - phi) < 1e-10:
            break
        phi = now
    return now, h, w


def king_pin(axle: dict, side: str) -> tuple:
    """(a point, the direction upwards) of the line a wheel is steered about."""
    d = axle["sides"][side]
    pt, kind = d.get("points", {}), axle.get("suspension", NONE)
    if kind == WISHBONE and "lca_out" in pt and "uca_out" in pt:
        p, q = pt["lca_out"], pt["uca_out"]
    elif kind == STRUT and "lca_out" in pt and "strut_top" in pt:
        p, q = pt["lca_out"], pt["strut_top"]
    elif "kingpin" in pt:
        p = np.asarray(pt["kingpin"], float)
        q = pt.get("kingpin_top", p + Z)
    else:
        p = centre(d)
        q = p + Z
    p, v = np.asarray(p, float), unit(np.asarray(q, float) - np.asarray(p, float))
    return p, (v if v[2] >= 0 else -v)


# ---------------------------------------------------------------------------------------------------- suspension tables

def mechanism(kind: str, p: dict):
    """(linkage, the wheel's link, its links' names) of a flat suspension; ``p``: 2D points by name (the study's
    ``proto/kin.py``; the strut is its MACPHERSON)."""
    if kind == TRAILING:
        return LK.Linkage(["Body", "Arm"], pins=[LK.Pin(0, 1, p["arm_pivot"])], input=("pin", 0)), 1
    low = LK.Pin(0, 1, p["lca_in"]), LK.Pin(1, 2, p["lca_out"])
    if kind == WISHBONE:
        return LK.Linkage(["Body", "Lower arm", "Upright", "Upper arm"],
                          pins=[*low, LK.Pin(2, 3, p["uca_out"]), LK.Pin(3, 0, p["uca_in"])], input=("pin", 0)), 2
    top, o = p["strut_top"], p["lca_out"]
    return LK.Linkage(["Body", "Lower arm", "Upright", "Strut rod"], pins=[*low, LK.Pin(3, 0, top)],
                      slides=[LK.Slide(2, 3, top, (top[0] - o[0], top[1] - o[1]))], input=("pin", 0)), 2


def poses(kind: str, p: dict, travel, up=(0.0, 1.0), n: int = ROWS) -> tuple:
    """(travels, [links' poses per travel]): the mechanism at ``n`` wheel heights from ``travel[0]`` to ``travel[1]``
    and at 0. The solver walks from the CAD pose out to both ends. Where it cannot follow any more the rows end there:
    the caller compares with what it asked for. Raises ``NoFit`` when it cannot move at all."""
    try:
        lk, wl = mechanism(kind, p)
    except (LK.SetupError, ValueError) as exc:
        raise NoFit(str(exc)) from exc
    wheel = p["wheel"]
    meas = LK.Height(wl, wheel, wheel, up)
    want = np.unique(np.concatenate([np.linspace(travel[0], travel[1], n), [0.0]]))
    want = want[np.concatenate([[True], np.diff(want) > 1e-9])]
    rows = {}
    for part in (want[want >= -1e-12], want[want < -1e-12][::-1]):
        s = LK.Solver(lk)
        s.reset()
        s.solve(0.0)
        for t in part:
            if abs(t) > 1e-12:
                try:
                    s.value_for(meas, float(t))
                except LK.Unreachable:
                    break
            rows[0.0 if abs(t) <= 1e-12 else float(t)] = [tuple(q) for q in s.poses]
    ts = sorted(rows)
    if len(ts) < 2:
        raise NoFit("the mechanism cannot move the wheel up or down from here")
    return np.array(ts), [rows[t] for t in ts]


class Plane:
    """The plane a suspension moves in: normal ``n`` (a turn about it takes the first direction into the second)."""

    def __init__(self, n, out):
        self.n = unit(n)
        out = np.asarray(out, float)
        self.e1 = unit(out - self.n * (out @ self.n))
        self.e2 = np.cross(self.n, self.e1)

    def at(self, p) -> tuple:
        p = np.asarray(p, float)
        return float(p @ self.e1), float(p @ self.e2)

    @property
    def up(self) -> tuple:
        return float(self.e1[2]), float(self.e2[2])


def plane_of(kind: str, side: str, pt: dict) -> Plane:
    """The plane of a wheel's suspension from its points; raises ``NoFit`` in words."""
    for k in NEED.get(kind, ()):
        if k not in pt:
            raise NoFit(f"{POINT_WORDS[k]} was not found")
    s = SIDES[side]
    if kind == TRAILING:
        d = np.asarray(pt.get("arm_axis", Y), float)
        if angle_between(d, Y) > SKEW_TRAILING:
            raise NoFit(f"the arm's hole points {angle_between(d, Y):.0f}° away from the vehicle's width: this is not a "
                        "trailing arm")
        return Plane(-d if d[1] > 0 else d, X)

    def along(a, b):
        v = np.asarray(pt[a], float) - np.asarray(pt[b], float)
        return v if np.linalg.norm(v) > 1e-6 else np.asarray(pt.get(a[:3] + "_axis", X), float)
    d = along("lca_in_f", "lca_in_r")
    if angle_between(d, X) > SKEW_ALONG:
        raise NoFit(f"the lower arm's holes point {angle_between(d, X):.0f}° away from the vehicle's length")
    if kind == WISHBONE:
        u = along("uca_in_f", "uca_in_r")
        if angle_between(d, u) > SKEW_ARMS:
            raise NoFit(f"the two arms' holes point {angle_between(d, u):.0f}° away from each other: they cannot move in "
                        "one plane")
    return Plane(d * s if d[0] > 0 else -d * s, Y * s)


def flat_points(kind: str, side: str, d: dict, plane: Plane) -> dict:
    pt = d["points"]
    out = {"wheel": plane.at(centre(d))}
    mid = lambda a, b: (np.asarray(pt[a], float) + np.asarray(pt[b], float)) / 2     # noqa: E731
    if kind == TRAILING:
        out["arm_pivot"] = plane.at(pt["arm_pivot"])
        return out
    out["lca_in"], out["lca_out"] = plane.at(mid("lca_in_f", "lca_in_r")), plane.at(pt["lca_out"])
    if kind == WISHBONE:
        out["uca_in"], out["uca_out"] = plane.at(mid("uca_in_f", "uca_in_r")), plane.at(pt["uca_out"])
    else:
        out["strut_top"] = plane.at(pt["strut_top"])
    return out


@dataclass
class Moves:
    """One wheel's suspension worked out: per travel each link's turn, and the numbers a user compares with the CAD."""
    plane: Plane
    travel: np.ndarray
    links: list                         # per row the poses (theta, x, y) of body, arm, upright, …
    asked: tuple = (0.0, 0.0)

    def angle(self, link: int) -> np.ndarray:
        return np.array([p[link][0] for p in self.links])

    def points(self, link: int, p) -> np.ndarray:
        """(rows, 2): where a point of a link stands in the plane."""
        q = self.plane.at(p)
        return np.array([LK.place(r[link], q) for r in self.links])

    @property
    def short(self) -> bool:
        return self.travel[0] > self.asked[0] + 1e-6 or self.travel[-1] < self.asked[1] - 1e-6


_KEPT: dict = {}


def moves(axle: dict, side: str) -> Moves:
    """The suspension of one wheel (kept: a panel asks at every redraw). Raises ``NoFit``."""
    kind, d = axle["suspension"], axle["sides"][side]
    tr = travel_of(axle, side)
    k = (kind, side, tuple(tr), tuple(d["wheel"]["at"]),
         tuple(sorted((n, tuple(v)) for n, v in d.get("points", {}).items() if n in NEED.get(kind, ()) or "axis" in n)))
    hit = _KEPT.get(k)
    if hit is None:
        if len(_KEPT) > 64:
            _KEPT.clear()
        try:
            plane = plane_of(kind, side, d.get("points", {}))
            ts, links = poses(kind, flat_points(kind, side, d, plane), tr, plane.up)
            hit = Moves(plane, ts, links, tuple(tr))
        except NoFit as exc:
            hit = str(exc)
        _KEPT[k] = hit
    if isinstance(hit, str):
        raise NoFit(hit)
    return hit


def travel_of(axle: dict, side: str) -> tuple:
    """(down, up) of the wheel against the body in metres, down negative."""
    t = axle.get("travel")
    if t:
        return -abs(float(t[0])), abs(float(t[1]))
    r = 0.25 * radius(axle["sides"][side])
    return -r, r


# ---------------------------------------------------------------------------------------------------- the plan

@dataclass
class Joint:
    """One joint to make. ``base``: another joint's key ("" = the body). ``leader``: the key it follows through
    (``xs``, ``ys``), "" = moved by itself. Points and directions in the vehicle frame."""
    key: str
    kind: str                           # "ROTATE" | "SLIDE"
    at: np.ndarray
    axis: np.ndarray
    parts: list = field(default_factory=list)
    base: str = ""
    leader: str = ""
    xs: np.ndarray | None = None
    ys: np.ndarray | None = None
    limits: tuple | None = None
    name: str = ""
    ratio: float = 0.0                  # follows by this ratio instead of a table (the steering wheel; rad per metre of a travel)
    second: str = ""                    # … and also this leader, by ``ratio2``: what it gives is added
    ratio2: float = 0.0
    on: str = ""                        # a part that carries it (a door: its mirror) – that part goes with ``base`` or by hand

    def value(self, values: dict) -> float:
        if not self.leader:
            return float(values.get(self.key, 0.0))
        x = float(values.get(self.leader, 0.0))
        more = self.ratio2 * float(values.get(self.second, 0.0)) if self.second else 0.0
        return self.ratio * x + more if self.xs is None else float(np.interp(x, self.xs, self.ys))


def _angles(a: np.ndarray) -> np.ndarray:
    return np.unwrap(a)


def _steer_rows(spec: dict) -> np.ndarray:
    m = largest_steer(spec)
    return np.linspace(-m, m, STEER_ROWS) if m > 1e-6 else np.zeros(0)


def roll_axis(d: dict) -> np.ndarray:
    a = unit(d["wheel"].get("axis", Y))
    return a if a[1] >= 0 else -a


def plan(spec: dict) -> list:
    """Every joint of the vehicle, a base before what rides on it. Raises ``NoFit`` naming the wheel."""
    out: list = []
    xs = _steer_rows(spec)
    st = steered(spec) if len(xs) else []
    if st:
        i = max(st, key=lambda k: abs(axle_x(spec["axles"][k]) - turn_line(spec)))
        m = float(xs[-1])
        out.append(Joint("steer", "ROTATE", np.array([axle_x(spec["axles"][i]), 0.0, 0.0]), Z, limits=(-m, m),
                         name="Steer"))
        c = crab_most(spec)
        if c > 1e-6:
            out.append(Joint("crab", "ROTATE", np.array([turn_line(spec), 0.0, 0.0]), Z, limits=(-c, c), name="Crab"))
    for i, axle in enumerate(spec["axles"]):
        try:
            _axle(spec, i, axle, out, xs if i in st else None)
        except NoFit as exc:
            raise NoFit(f"{axle_name(spec, i)} axle, {WORDS[axle['suspension']]}: {exc}") from exc
    for i, axle in enumerate(spec["axles"]):
        if axle.get("suspension") == RIGID and sides_of(axle):
            _hung(spec, i, axle, out)
    pl = spec.get("plate") or {}
    if pl.get("parts"):
        most = float(pl.get("most") or math.radians(15.0))
        out.append(Joint("plate", "ROTATE", np.asarray(pl["at"], float), Y, list(pl["parts"]), limits=(-most, most), name="Fifth wheel plate"))
    sw = spec.get("steering_wheel") or {}
    if sw.get("parts") and st:
        a = unit(sw["axis"])
        out.append(Joint("steering_wheel", "ROTATE", np.asarray(sw["at"], float), a, list(sw["parts"]), "", "steer",
                         ratio=float(sw.get("ratio") or RATIO), name="Steering wheel"))
    if st and spec.get("rack", {}).get("parts"):
        _rack(spec, st, out, xs)
    for i in st:                                                        # a machine with a rod on each axle it steers with (task 0891d)
        parts = (spec["axles"][i].get("rack") or {}).get("parts")
        if parts:
            out.append(Joint(key(i, "", "rack"), "SLIDE", np.array([axle_x(spec["axles"][i]), 0.0, 0.0]), Y, list(parts), "", "steer", xs,
                             _rack_rows(spec, i, spec["axles"][i], xs), name=f"{axle_name(spec, i)} steering rod"))
    return _cab_parts(spec, _trailer_parts(spec, out))


def _cab_parts(spec, out: list) -> list:
    """A truck's cab on its springs (task 0886): up, nod, lean and tilt, one on the other, all moved by themselves; its hatch and mirrors on it.
    + = up, nose down, left side up; tilt and hatch from 0 (closed)."""
    c = spec.get("cab") or {}
    if not c.get("parts"):
        return out
    mid, ahead = np.asarray(c["at"], float), np.asarray(c["pivot"], float)
    lo, hi = c["up"]
    out += [Joint("cab.up", "SLIDE", mid, Z, limits=(float(lo), float(hi)), name="Cab up"),
            Joint("cab.nod", "ROTATE", mid, Y, base="cab.up", limits=(-float(c["nod"]), float(c["nod"])), name="Cab nod"),
            Joint("cab.lean", "ROTATE", mid, X, base="cab.nod", limits=(-float(c["lean"]), float(c["lean"])), name="Cab lean"),
            Joint("cab.tilt", "ROTATE", ahead, Y, list(c["parts"]), "cab.lean", limits=(0.0, float(c["tilt"])), name="Cab tilt")]
    h = c.get("hatch") or {}
    if h.get("parts"):
        out.append(Joint("cab.hatch", "ROTATE", np.asarray(h["at"], float), -Y, list(h["parts"]), "cab.tilt", limits=(0.0, float(h["far"])), name="Cab front hatch"))
    for s, m in sorted((c.get("mirrors") or {}).items()):
        out.append(Joint(f"cab.mirror.{s}", "ROTATE", np.asarray(m["at"], float), Y, list(m["parts"]), "cab.tilt", limits=(-CAB_MIRROR, CAB_MIRROR),
                         name=f"Mirror {s}", on=str(m.get("on") or "")))
    for j in out:
        if j.key == "steering_wheel":
            j.base = "cab.tilt"
    out.sort(key=lambda j: j.key == "steering_wheel")                  # (a base before what rides on it)
    return out


def _trailer_parts(spec, out: list) -> list:
    """What only a trailer has (task 0884c): the ``dolly`` that turns with the drawbar and carries the axles it names, and the
    landing ``legs`` that go up along ``way`` (``now`` = 1: they are drawn up)."""
    d, legs = spec.get("dolly") or {}, spec.get("legs") or {}
    if d.get("parts"):
        most = float(d.get("most") or math.radians(70.0))
        mine = {i for i in d.get("axles", ()) if 0 <= i < len(spec["axles"])}
        for j in out:
            n = re.match(r"\d+", j.key)
            if not j.base and n and int(n.group()) - 1 in mine:
                j.base = "dolly"
        out.insert(0, Joint("dolly", "ROTATE", np.asarray(d["at"], float), Z, list(d["parts"]), limits=(-most, most), name="Drawbar"))
    if legs.get("parts"):
        way, now = np.asarray(legs["way"], float), float(legs.get("now") or 0.0)
        long = float(np.linalg.norm(way))
        out.append(Joint("legs", "SLIDE", np.asarray(legs["at"], float), unit(way), list(legs["parts"]),
                         limits=(-now * long, (1.0 - now) * long), name="Landing legs"))
    return out


def _phi(spec, axle, side, xs) -> np.ndarray:
    ways = np.array([wheel_turn(spec, axle, side, curve_of(spec, float(v)))[0] for v in xs])
    return _by_its_rods(spec, axle, side, xs, ways) if (axle.get("rack") or {}).get("linked") else ways


def _by_its_rods(spec, axle, side, xs, own) -> np.ndarray:
    """A machine whose two wheels hang on one rod (task 0891d): the wheel inside the bend goes as the ground wants, the other one as the rod and its tie rod let it."""
    other = "R" if side == "L" else "L"
    if any(not {"tie_in", "tie_out"} <= set(axle["sides"].get(s, {}).get("points", {})) for s in "LR"):
        return own
    ways = np.array([wheel_turn(spec, axle, other, curve_of(spec, float(v)))[0] for v in xs])
    out = own.copy()
    for k in np.nonzero(np.abs(ways) > np.abs(own))[0]:
        u = _shift_at(axle, other, ways[k])
        lo, hi = 0.0, 1.3 * ways[k]
        if (_shift_at(axle, side, lo) - u) * (_shift_at(axle, side, hi) - u) > 0:
            continue
        up = _shift_at(axle, side, hi) > _shift_at(axle, side, lo)
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if (_shift_at(axle, side, mid) < u) == up else (lo, mid)
        out[k] = (lo + hi) / 2
    return out


def _shift_at(axle, s, f) -> float:
    """How far the rod across the axle stands to the left when this side's wheel is turned by ``f`` and its tie rod keeps its length."""
    pt = axle["sides"][s]["points"]
    p, pin = king_pin(axle, s)
    a, o = np.asarray(pt["tie_in"], float), np.asarray(pt["tie_out"], float)
    q = (turn_about(p, pin, f) @ np.append(o, 1.0))[:3]
    return q[1] - a[1] - (1.0 if o[1] >= a[1] else -1.0) * math.sqrt(max(0.0, float((o - a) @ (o - a)) - (q[0] - a[0]) ** 2 - (q[2] - a[2]) ** 2))


def _axle(spec, i, axle, out, xs) -> None:
    kind = axle.get("suspension", NONE)
    if kind not in KINDS:
        raise NoFit(f"'{kind}' is not a kind of suspension")
    sides = sides_of(axle)
    if not sides:
        return
    name = axle_name(spec, i)
    beam = axle.get("beam") or {}
    if kind == RIGID and set(sides) != {"L", "R"}:
        raise NoFit("a rigid axle needs a wheel on both sides")
    if kind == RIGID and not beam.get("parts"):
        raise NoFit("the axle itself was not found: click it and press Use clicked")
    for s in sides:                                                     # the leaders first
        if kind != NONE:
            lo, hi = travel_of(axle, s)
            if kind in NEED:
                m = moves(axle, s)
                lo, hi = float(m.travel[0]), float(m.travel[-1])
            simple = kind == SIMPLE
            d = axle["sides"][s]
            out.append(Joint(key(i, s, "travel"), "SLIDE", centre(d), Z, limits=(lo, hi),
                             parts=(_corner(d, bool(xs is not None)) if simple else []),
                             name=f"{wheel_words(spec, i, s)} up / down"))
    carried = {}                                                        # side -> the joint the knuckle rides on
    if kind == RIGID:
        L, R = centre(axle["sides"]["L"]), centre(axle["sides"]["R"])
        T = float(L[1] - R[1])
        for a, (s, at, ax) in enumerate((("L", R, X), ("R", L, -X))):
            t = np.linspace(*travel_of(axle, s), ROWS)
            parts = []
            if a:
                parts = list(beam["parts"]) + list(beam.get("springs") or [])
                for q in sides:
                    d = axle["sides"][q]
                    parts += list(d.get("damper_low") or [])
                    if xs is None:
                        parts += list(d.get("knuckle") or [])
            out.append(Joint(key(i, "", "axle" + ("" if a else ".tilt")), "ROTATE", at, ax, parts,
                             "" if not a else key(i, "", "axle.tilt"), key(i, s, "travel"), t,
                             np.arcsin(np.clip(t / T, -1, 1)), name=f"{name} axle" + ("" if a else " tilt")))
        carried = {s: key(i, "", "axle") for s in sides}
        for s in sides:
            _damper_on_beam(spec, i, axle, s, out)
    for s in sides:
        d = axle["sides"][s]
        if kind == SIMPLE:
            carried[s] = key(i, s, "travel")
        elif kind in NEED:
            carried[s] = _links(spec, i, axle, s, out, xs is not None)
        base = carried.get(s, "")
        if xs is not None:
            p, pin = king_pin(axle, s)
            parts, c = list(d.get("knuckle") or []), crab_most(spec)
            out.append(Joint(key(i, s, "steer"), "ROTATE", p, pin, [] if c > 1e-6 else parts, base, "steer", xs,
                             _phi(spec, axle, s, xs), name=f"{wheel_words(spec, i, s)} steer"))
            base = key(i, s, "steer")
            if c > 1e-6:                            # the crab angle comes on top, about the same king pin
                cs = np.linspace(-c, c, STEER_ROWS)
                out.append(Joint(key(i, s, "crab"), "ROTATE", p, pin, parts, base, "crab", cs,
                                 np.array([knuckle_angle(pin, roll_axis(d), v) for v in cs]),
                                 name=f"{wheel_words(spec, i, s)} crab"))
                base = key(i, s, "crab")
        out.append(Joint(key(i, s, "roll"), "ROTATE", centre(d), roll_axis(d), list(d["wheel"]["parts"]), base,
                         name=f"{wheel_words(spec, i, s)} wheel"))
        if d.get("tie_rod") and kind != RIGID and {"tie_in", "tie_out"} <= set(d.get("points", {})):
            _tie_rod(spec, i, axle, s, out, xs)
        if (d.get("ram_barrel") or d.get("ram_rod")) and xs is not None and {"ram_in", "ram_out"} <= set(d.get("points", {})):
            _steering_ram(spec, i, axle, s, out, xs)
    if kind == RIGID and xs is not None and beam.get("track_rod"):
        _track_rod(spec, i, axle, out, xs)


def _corner(d: dict, steers: bool) -> list:
    """What goes up and down with the wheel in the simple suspension: the knuckle (unless the steering takes it)."""
    out = [] if steers else list(d.get("knuckle") or [])
    for r in ("arm", "lower_arm", "upper_arm"):
        out += list(d.get(r) or [])
    return out


def _links(spec, i, axle, s, out, steers: bool) -> str:
    """The arms, the upright, the damper of one wheel; returns the key of what the knuckle rides on."""
    kind, d = axle["suspension"], axle["sides"][s]
    m = moves(axle, s)
    pt, n, t = d["points"], m.plane.n, m.travel
    words, lead = wheel_words(spec, i, s), key(i, s, "travel")
    mid = lambda a, b: (np.asarray(pt[a], float) + np.asarray(pt[b], float)) / 2     # noqa: E731

    def add(what, at, parts, base, ys, name):
        out.append(Joint(key(i, s, what), "ROTATE", np.asarray(at, float), n, list(parts), base, lead, t, _angles(ys),
                         name=f"{words} {name}"))
        return key(i, s, what)
    knuckle = [] if steers else list(d.get("knuckle") or [])
    if kind == TRAILING:
        arm = add("arm", pt["arm_pivot"], list(d.get("arm") or []) + knuckle, "", m.angle(1), "arm")
        on = {"arm": (arm, 1), "knuckle": (arm, 1)}
        carrier = arm
    else:
        low = add("lower_arm", mid("lca_in_f", "lca_in_r"), d.get("lower_arm") or [], "", m.angle(1), "lower arm")
        strut = kind == STRUT
        up = add("upright", pt["lca_out"], knuckle, low, m.angle(2) - m.angle(1), "upright")
        on = {"lower_arm": (low, 1), "knuckle": (up, 2)}
        if strut:
            rod = list(d.get("damper_high") or []) + list(d.get("spring") or [])
            if rod:
                add("strut_rod", pt["strut_top"], rod, "", m.angle(3), "strut rod")
        else:
            on["upper_arm"] = (add("upper_arm", mid("uca_in_f", "uca_in_r"), d.get("upper_arm") or [], "", m.angle(3),
                                   "upper arm"), 3)
        carrier = up
    if kind != STRUT and {"spring_low", "spring_top"} <= set(pt):
        base, link = on.get(d.get("damper_on") or ("arm" if kind == TRAILING else "lower_arm"), (carrier, 1))
        q, top = m.points(link, pt["spring_low"]), np.array(m.plane.at(pt["spring_top"]))
        v = top - q
        aim = _angles(np.arctan2(v[:, 1], v[:, 0]))
        zero = int(np.argmin(np.abs(t)))
        aim = aim - aim[zero]
        high = list(d.get("damper_high") or []) + list(d.get("spring") or [])
        if high:
            add("damper_high", pt["spring_top"], high, "", aim, "damper top")
        if d.get("damper_low"):
            add("damper_low", pt["spring_low"], d["damper_low"], base, aim - m.angle(link), "damper")
    return carrier


def _damper_on_beam(spec, i, axle, s, out) -> None:
    """A rigid axle's damper: its lower part stands on the axle, its upper part keeps aiming at the lower eye."""
    d = axle["sides"][s]
    pt, high = d.get("points", {}), list(d.get("damper_high") or [])
    if not high or not {"spring_low", "spring_top"} <= set(pt):
        return
    low, top = np.asarray(pt["spring_low"], float), np.asarray(pt["spring_top"], float)
    t = np.linspace(*travel_of(axle, s), ROWS)
    aim = _angles(np.arctan2(top[2] - low[2] - t, np.full(len(t), top[1] - low[1])))
    a0 = math.atan2(top[2] - low[2], top[1] - low[1])
    out.append(Joint(key(i, s, "damper_high"), "ROTATE", top, X, high, "", key(i, s, "travel"), t, aim - a0,
                     name=f"{wheel_words(spec, i, s)} damper top"))


def _lifts(axle: dict, y: float) -> tuple:
    """What a point of a rigid axle at ``y`` goes up per metre of the left and of the right wheel's travel."""
    l, r = float(centre(axle["sides"]["L"])[1]), float(centre(axle["sides"]["R"])[1])
    return (y - r) / (l - r), (l - y) / (l - r)


def _shaft(spec, i, h, tag, out):
    """Two sliding halves share the change in pitch. Pivot each on its own
    flange, carried by the frame or the corresponding rigid axle. In particular
    the axle end must follow the actual beam roll, even on crossed wheels.
    """
    a, b = np.asarray(h["at"], float), np.asarray(h["to"], float)
    d = b - a
    axis = np.cross(d, Z)
    if np.linalg.norm(axis) < 1e-6:
        return
    slope = np.linalg.norm(axis) / (d @ d)
    axis = unit(axis)
    other = h.get("on")
    if other is not None and not 0 <= other < len(spec["axles"]):
        return
    pin, parent = (b, i) if h["socket"] else (a, other)
    base = key(parent, "", "axle") if parent is not None else ""
    name = f"{axle_name(spec, i)} propeller shaft"
    if other is not None:
        w = _lifts(spec["axles"][other], a[1])
        out.append(Joint(tag + ".start", "ROTATE", pin, axis, [], base, key(other, "L", "travel"),
                         ratio=-slope * w[0], second=key(other, "R", "travel"), ratio2=-slope * w[1], name=name + " start"))
        base = tag + ".start"
    w = _lifts(spec["axles"][i], b[1])
    out.append(Joint(tag, "ROTATE", pin, axis, list(h["parts"]), base, key(i, "L", "travel"),
                     ratio=slope * w[0], second=key(i, "R", "travel"), ratio2=slope * w[1], name=name))


def _hung(spec, i, axle, out) -> None:
    """What turns on a pin while a rigid axle moves (task 0896b): leaf halves, arms, stays, rods, the last piece of propeller shaft.
    ``at`` = the pin, ``to`` = its point that goes with the axle; ``on`` = the number of the axle the pin itself rides on (a shaft from one
    axle to the next), else the frame. A straight turn by both wheels' travels – at ± 100 mm that is right to a few millimetres."""
    for n, h in enumerate((axle.get("beam") or {}).get("hung") or []):
        if "socket" in h:
            _shaft(spec, i, h, key(i, "", f"hung{n + 1}"), out)
            continue
        a, b, on = np.asarray(h["at"], float), np.asarray(h["to"], float), h.get("on")
        d = b - a
        about, arm = (Y, -d[0]) if abs(d[0]) >= abs(d[1]) else (X, d[1])
        if not h.get("parts") or abs(arm) < 1e-3:
            continue
        name, base = f"{axle_name(spec, i)} {h.get('name') or 'rod'}", ""
        other = spec["axles"][on] if on is not None and 0 <= on < len(spec["axles"]) else None
        if other is not None and other.get("suspension") == RIGID and sides_of(other):
            w, base = _lifts(other, a[1]), key(i, "", f"hung{n + 1}.start")                          # its pin goes up: it turns back
            out.append(Joint(base, "ROTATE", a, about, [], key(on, "", "axle"), key(on, "L", "travel"), ratio=-w[0] / arm, second=key(on, "R", "travel"), ratio2=-w[1] / arm, name=f"{name} start"))
        w = _lifts(axle, b[1])
        out.append(Joint(key(i, "", f"hung{n + 1}"), "ROTATE", a, about, list(h["parts"]), base, key(i, "L", "travel"), ratio=w[0] / arm, second=key(i, "R", "travel"), ratio2=w[1] / arm, name=name))


def rack_shift(spec, i, axle, s, xs) -> np.ndarray:
    """How far (m, + = left) the rack must slide so this side's tie rod keeps its length while the wheel steers."""
    return np.array([_shift_at(axle, s, f) for f in _phi(spec, axle, s, xs)])


def _rack_rows(spec, i, axle, xs) -> np.ndarray:
    got = [rack_shift(spec, i, axle, s, xs) for s in sides_of(axle)
           if {"tie_in", "tie_out"} <= set(axle["sides"][s].get("points", {}))]
    return np.mean(got, 0) if got else np.zeros(len(xs))


def _rack(spec, st, out, xs) -> None:
    for i in st:
        axle = spec["axles"][i]
        ys = _rack_rows(spec, i, axle, xs)
        if axle["suspension"] != RIGID and np.any(np.abs(ys) > 1e-6):
            out.append(Joint("rack", "SLIDE", np.array([axle_x(axle), 0.0, 0.0]), Y, list(spec["rack"]["parts"]), "",
                             "steer", xs, ys, name="Steering rack"))
            return


def _tie_rod(spec, i, axle, s, out, xs) -> None:
    """The tie rod hangs on the knuckle's outer joint and is turned back so its inner end stays at the rack: once for
    the steering, once for the wheel's height."""
    kind, d = axle["suspension"], axle["sides"][s]
    pt, base = d["points"], key(i, s, "steer") if xs is not None else ""
    a, o = np.asarray(pt["tie_in"], float), np.asarray(pt["tie_out"], float)
    words = wheel_words(spec, i, s)
    moving = kind in NEED or kind == SIMPLE
    parts = list(d["tie_rod"])
    if xs is not None:
        p, pin = king_pin(axle, s)
        phi, slide = _phi(spec, axle, s, xs), _rack_rows(spec, i, axle, xs)
        e1 = unit(np.cross(pin, X) if abs(pin @ X) < 0.9 else np.cross(pin, Y))
        e2 = np.cross(pin, e1)
        flat = lambda v: math.atan2(v @ e2, v @ e1)                     # noqa: E731
        yaw = _angles(np.array([flat(a + Y * r - (turn_about(p, pin, f) @ np.append(o, 1.0))[:3])
                                for f, r in zip(phi, slide)]))
        yaw = yaw - yaw[len(xs) // 2]
        out.append(Joint(key(i, s, "tie_rod"), "ROTATE", o, pin, [] if moving else parts, base, "steer", xs, yaw - phi,
                         name=f"{words} tie rod"))
        base = key(i, s, "tie_rod")
    if not moving:
        return
    if kind == SIMPLE:
        plane, t = Plane(X * SIDES[s], Y * SIDES[s]), np.linspace(*travel_of(axle, s), ROWS)
        own, q = np.zeros(len(t)), np.array(plane.at(o)) + np.outer(t, plane.up)
        base = base or key(i, s, "travel")
    else:
        m = moves(axle, s)
        plane, t, link = m.plane, m.travel, 1 if kind == TRAILING else 2
        own, q = m.angle(link), m.points(link, o)
        base = base or key(i, s, "arm" if kind == TRAILING else "upright")
        if kind == TRAILING:                        # its plane runs along the vehicle: the rod swings across it
            return
    v = np.array(plane.at(a)) - q
    aim = _angles(np.arctan2(v[:, 1], v[:, 0]))
    aim = aim - aim[int(np.argmin(np.abs(t)))]
    out.append(Joint(key(i, s, "tie_rod.height"), "ROTATE", o, plane.n, parts, base, key(i, s, "travel"), t, aim - own,
                     name=f"{words} tie rod height"))


def _steering_ram(spec, i, axle, s, out, xs) -> None:
    """A steering cylinder of one wheel (task 0891d): its barrel swings about its pin on the vehicle, its rod about its pin on the knuckle, each towards the other."""
    d = axle["sides"][s]
    a, b = (np.asarray(d["points"][k], float) for k in ("ram_in", "ram_out"))
    p, pin = king_pin(axle, s)
    phi = _phi(spec, axle, s, xs)
    e1 = unit(np.cross(pin, X) if abs(pin @ X) < 0.9 else np.cross(pin, Y))
    e2 = np.cross(pin, e1)
    way = [(turn_about(p, pin, f) @ np.append(b, 1.0))[:3] - a for f in phi]
    yaw = np.unwrap([math.atan2(v @ e2, v @ e1) for v in way]) - math.atan2((b - a) @ e2, (b - a) @ e1)
    yaw = yaw - 2 * math.pi * np.round(yaw[len(yaw) // 2] / (2 * math.pi))
    for role, at, base, turn, w in (("ram_barrel", a, "", yaw, "steering cylinder"), ("ram_rod", b, key(i, s, "steer"), yaw - phi, "steering cylinder's rod")):
        if d.get(role):
            out.append(Joint(key(i, s, role), "ROTATE", at, pin, list(d[role]), base, "steer", xs, turn, name=f"{wheel_words(spec, i, s)} {w}"))


def _track_rod(spec, i, axle, out, xs) -> None:
    """A rigid axle's track rod: carried by its two ends on the steering arms – along, across and a small turn."""
    ends, rows = {}, {}
    for s in ("L", "R"):
        o = axle["sides"][s].get("points", {}).get("tie_out")
        if o is None:
            return
        ends[s] = np.asarray(o, float)
        p, pin = king_pin(axle, s)
        rows[s] = np.array([(turn_about(p, pin, f) @ np.append(ends[s], 1.0))[:3] for f in _phi(spec, axle, s, xs)])
    mid0, mid = (ends["L"] + ends["R"]) / 2, (rows["L"] + rows["R"]) / 2 - (ends["L"] + ends["R"]) / 2
    v = rows["L"] - rows["R"]
    v0 = ends["L"] - ends["R"]
    yaw = np.arctan2(-v[:, 0], v[:, 1]) - math.atan2(-v0[0], v0[1])
    nm, on = f"{axle_name(spec, i)} track rod", key(i, "", "axle")
    parts = list(axle["beam"]["track_rod"])
    out.append(Joint(key(i, "", "track_rod.x"), "SLIDE", mid0, X, [], on, "steer", xs, mid[:, 0], name=f"{nm} along"))
    out.append(Joint(key(i, "", "track_rod.y"), "SLIDE", mid0, Y, [], key(i, "", "track_rod.x"), "steer", xs, mid[:, 1],
                     name=f"{nm} across"))
    out.append(Joint(key(i, "", "track_rod"), "ROTATE", mid0, Z, parts, key(i, "", "track_rod.y"), "steer", xs, yaw,
                     name=nm))


def unusable(joints: list) -> str:
    """Why a plan's tables cannot be made ('' = they can) – asked before anything in the project is touched."""
    for j in joints:
        if j.xs is not None and (len(j.xs) < 2 or len(j.xs) != len(j.ys) or np.any(np.diff(j.xs) <= 0) or
                                 not np.all(np.isfinite(j.ys))):
            return f"{j.name}: its way cannot be worked out. Look at Up and Down and at its parts in step 4"
    return ""


def tidy(joints: list) -> list:
    """The plan without joints that move nothing at all: a follower with no parts and nothing riding on it."""
    out = list(joints)
    while True:
        used = {j.base for j in out}
        keep = [j for j in out if j.parts or j.key in used or not j.leader]
        if len(keep) == len(out):
            return out
        out = keep


def place(joints: list, values: dict) -> dict:
    """Where every joint's parts stand (4 x 4 against the CAD pose, vehicle frame) at the leaders' ``values`` – what
    Blender works out from the same joints; the tests compare the two."""
    out = {"": np.eye(4)}
    for j in joints:
        v = j.value(values)
        out[j.key] = out[j.base] @ (turn_about(j.at, j.axis, v) if j.kind == "ROTATE" else shift(unit(j.axis) * v))
    return out


# ---------------------------------------------------------------------------------------------------- driving on the flat

def roll_step(spec: dict, steer: float, ds: float, crab: float = 0.0) -> tuple:
    """The vehicle drives ``ds`` metres (its turning line's middle) with the steering held: (4 x 4 move in the vehicle
    frame as it stands before, {roll joint's key: how far the wheel turns, rad}). No wheel slides: each rolls its own
    arc. ``crab`` (task 0847b): the way slants by this angle. With steering and crab at once a wheel's angle is the sum of the
    two, a few degrees off its way at the most (``crab_slip``)."""
    c, xc = curve_of(spec, steer), turn_line(spec)
    a = c * ds
    M = np.eye(4)
    M[:3, :3] = turn(Z, a)
    sx, sy = (ds, 0.0) if abs(a) < 1e-12 else (math.sin(a) / c, (1 - math.cos(a)) / c)
    p = np.array([xc, 0.0, 0.0])
    cc, sc = math.cos(crab), math.sin(crab)
    M[:3, 3] = p + np.array([cc * sx - sc * sy, sc * sx + cc * sy, 0.0]) - M[:3, :3] @ p
    st = set(steered(spec))
    rolls = {}
    for i, s, d in stations(spec):
        w, h = centre(d), 0.0
        if i in st:
            _phi_now, h, w = wheel_turn(spec, spec["axles"][i], s, c)
            h += crab
        v = np.array([cc - c * w[1], sc + c * (w[0] - xc)])
        rolls[key(i, s, "roll")] = float(v @ np.array([math.cos(h), math.sin(h)])) * ds / radius(d)
    return M, rolls


def crab_slip(spec: dict, steer: float, crab: float) -> float:
    """The largest angle (rad) between a wheel and the way it goes, steered and crabbing at once (one of the two: 0)."""
    c, xc, st, out = curve_of(spec, steer), turn_line(spec), set(steered(spec)), 0.0
    for i, s, d in stations(spec):
        w = centre(d)
        h = crab + heading(spec, w, c) if i in st else 0.0
        out = max(out, abs(math.remainder(math.atan2(math.sin(crab) + c * (w[0] - xc), math.cos(crab) - c * w[1]) - h, 2 * math.pi)))
    return out


# ---------------------------------------------------------------------------------------------------- the check

@dataclass
class Note:
    """One line of the Check: ``bad`` = the set-up cannot be made as asked."""
    text: str
    bad: bool = False
    axle: int = -1


DRAG = 0.05                     # sideways share of an axle's way at full lock that is worth a word


def check(spec: dict) -> list:
    """What is wrong or worth knowing, in words; empty = all well."""
    out: list = []
    ax = [a for a in spec["axles"] if sides_of(a)]
    if not ax:
        return [Note("No wheels are ticked", True)]
    if len(ax) == 1:
        out.append(Note("Only one axle: the vehicle rolls, but it cannot steer by itself"))
    seen: dict = {}
    for i, a in enumerate(spec["axles"]):
        name, kind = axle_name(spec, i), a.get("suspension", NONE)
        ss = sides_of(a)
        if ss in (["L"], ["R"]):
            out.append(Note(f"{name} axle: no wheel on the {'right' if ss == ['L'] else 'left'}", False, i))
        if kind == RIGID and set(ss) != {"L", "R"}:
            out.append(Note(f"{name} axle: a rigid axle needs a wheel on both sides", True, i))
        elif kind == RIGID and not (a.get("beam") or {}).get("parts"):
            out.append(Note(f"{name} axle: the axle itself was not found. Click it and press Use clicked", True, i))
        if ss and kind != NONE and max(map(abs, travel_of(a, ss[0]))) < 1e-4:
            out.append(Note(f"{name} axle: Up and Down are both 0. Take None as its suspension, or let it go up and down",
                            True, i))
            continue
        for s in ss:
            words = wheel_words(spec, i, s)
            d = a["sides"][s]
            for role, what, need in ROLES[kind]:
                if need and not d.get(role):
                    out.append(Note(f"{words}: no {what}. Click it and press Use clicked, or take another kind", True, i))
                    break
            else:
                if kind in NEED:
                    try:
                        m = moves(a, s)
                        if m.short:
                            out.append(Note(f"{words}: the suspension reaches only {ut.mm(-m.travel[0])} down and "
                                            f"{ut.mm(m.travel[-1])} up", False, i))
                    except NoFit as exc:
                        out.append(Note(f"{words}, {WORDS[kind]} does not fit: {exc}", True, i))
            for part in _all_parts(d):
                if seen.setdefault(part, (i, s)) != (i, s):
                    out.append(Note(f"{words}: a part is used at two wheels", True, i))
                    break
    if spec.get("crab") and not crab_most(spec):
        out.append(Note("It cannot crab: every axle has to steer for that"))
    elif crab_most(spec) and any(a["sides"][s].get("tie_rod") for a in spec["axles"] for s in sides_of(a)) or \
            crab_most(spec) and any((a.get("beam") or {}).get("track_rod") for a in spec["axles"]):
        out.append(Note("Its tie rods stay where they are when it crabs"))
    if not steered(spec):
        out.append(Note("No axle steers: the vehicle drives straight on"))
    elif steer_base(spec) < 0.05:
        out.append(Note("The steered axles stand on the line the vehicle turns about: untick one of them", True))
    elif not any(n.bad for n in out):
        c, xc, st = curve_of(spec, largest_steer(spec)), turn_line(spec), steered(spec)
        for i, a in enumerate(spec["axles"]):
            slip = abs(c * (axle_x(a) - xc)) if i not in st and sides_of(a) else 0.0
            if slip > DRAG:
                out.append(Note(f"{axle_name(spec, i)} axle does not steer: in the tightest curve its tyres slide "
                                f"sideways ({slip * 100:.0f} %)", False, i))
    return out


ROLE_KEYS = ("knuckle", "lower_arm", "upper_arm", "arm", "damper_low", "damper_high", "spring", "tie_rod", "ram_barrel", "ram_rod")


def soften(spec: dict) -> list:
    """After wheels or parts are gone (a model update, a Remove): axles without wheels go, an axle whose suspension does
    not fit any more goes simply up and down, a lone steered axle steers no more. Returns what was changed, in words."""
    out: list = []
    spec["axles"] = [a for a in spec["axles"] if sides_of(a)]
    for n in [n for n in check(spec) if n.bad and n.axle >= 0]:
        a = spec["axles"][n.axle]
        if a.get("suspension", NONE) in (NONE, SIMPLE):
            continue
        a["suspension"] = SIMPLE
        out.append(f"the {axle_name(spec, n.axle).lower()} axle now goes simply up and down ({n.text})")
    if steered(spec) and steer_base(spec) < 0.05:
        for a in spec["axles"]:
            a["steered"] = False
        out.append("it cannot steer any more")
    return out


def _all_parts(d: dict) -> set:
    out = set(d["wheel"]["parts"])
    for r in ROLE_KEYS:
        out.update(d.get(r) or [])
    return out


def part_lists(spec: dict) -> list:
    """Every list of part ids in the spec (the lists themselves: a caller may change them in place)."""
    out = []
    for a in spec["axles"]:
        for r in ("parts", "springs", "track_rod"):
            if (a.get("beam") or {}).get(r):
                out.append(a["beam"][r])
        out += [h["parts"] for h in (a.get("beam") or {}).get("hung") or [] if h.get("parts")]
        if (a.get("rack") or {}).get("parts"):
            out.append(a["rack"]["parts"])
        for s in sides_of(a):
            d = a["sides"][s]
            out.append(d["wheel"]["parts"])
            out += [d[r] for r in ROLE_KEYS if d.get(r)]
    for k in ("steering_wheel", "rack", "dolly", "legs", "plate", "cab"):
        if (spec.get(k) or {}).get("parts"):
            out.append(spec[k]["parts"])
    cab = spec.get("cab") or {}
    out += [d["parts"] for d in ((cab.get("hatch") or {}), *(cab.get("mirrors") or {}).values()) if d.get("parts")]
    if cab.get("links"):
        out.append(cab["links"])
    return out


def springs(spec: dict) -> list:
    """The parts that bend in reality and stay stiff here: coil springs, leaf springs."""
    out = []
    for a in spec["axles"]:
        out += list((a.get("beam") or {}).get("springs") or [])
        out += [p for h in (a.get("beam") or {}).get("hung") or [] if h.get("bends") for p in h.get("parts") or []]
        for s in sides_of(a):
            out += list(a["sides"][s].get("spring") or [])
    return out + list((spec.get("cab") or {}).get("links") or [])      # (they do follow the cab, but the clash check knows them as they were made)


def all_parts(spec: dict) -> set:
    return {p for ps in part_lists(spec) for p in ps}


def problems(spec) -> list:
    """What is wrong with a spec's FORM (a text brought by a library vehicle or a preset), in plain words."""
    if not isinstance(spec, dict):
        return ["This is not a vehicle's text"]
    if spec.get("format") != FORMAT:
        return [f"This vehicle's text is of format {spec.get('format')}; this app reads {FORMAT}"]
    out = []

    def nums(v, n):
        return isinstance(v, (list, tuple)) and len(v) == n and all(
            isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v)

    def ids(v, some=False):
        return isinstance(v, list) and all(isinstance(x, str) for x in v) and (bool(v) or not some)

    def direction(v):
        return nums(v, 3) and sum(x * x for x in v) > 1e-12
    if "frame" in spec:
        if not nums(spec["frame"], 16):
            out.append("frame: 16 numbers are needed")
        elif abs(np.linalg.det(np.reshape(spec["frame"], (4, 4)).astype(float))) < 1e-9:
            out.append("frame: these 16 numbers are not a place")
    for k in ("max_steer", "crab", "turns_about"):
        if spec.get(k) is not None and not nums([spec[k]], 1):
            out.append(f"{k}: a number is needed")
    if not isinstance(spec.get("axles"), list) or not spec["axles"]:
        return out + ["axles: a list with at least one axle is needed"]
    for i, a in enumerate(spec["axles"], 1):
        if not isinstance(a, dict) or not isinstance(a.get("sides"), dict) or not a["sides"]:
            out.append(f"axle {i}: no wheels")
            continue
        if a.get("suspension", NONE) not in KINDS:
            out.append(f"axle {i}: '{a.get('suspension')}' is not a kind of suspension")
        if a.get("travel") and not nums(a["travel"], 2):
            out.append(f"axle {i}: travel needs two numbers (down, up)")
        if "M" in a["sides"] and len(a["sides"]) > 1:
            out.append(f"axle {i}: a middle wheel stands alone")
        beam = a.get("beam")
        if beam is not None and not (isinstance(beam, dict) and all(ids(v) for k, v in beam.items() if k != "hung")):
            out.append(f"axle {i}: beam needs lists of part ids")
        hung = beam.get("hung") if isinstance(beam, dict) else None
        if hung is not None and not (isinstance(hung, list) and all(
                isinstance(h, dict) and ids(h.get("parts"), some=True) and nums(h.get("at"), 3) and nums(h.get("to"), 3)
                and (h.get("on") is None or isinstance(h["on"], int) and not isinstance(h["on"], bool)) for h in hung)):
            out.append(f"axle {i}: what is hung on the beam needs parts, at and to")
        if "rack" in a and not (isinstance(a["rack"], dict) and ids(a["rack"].get("parts", []))):
            out.append(f"axle {i}: rack needs a list of part ids")
        for s, d in a["sides"].items():
            if s not in SIDES:
                out.append(f"axle {i}: side '{s}' is not L, R or M")
                continue
            w = d.get("wheel") if isinstance(d, dict) else None
            if not isinstance(w, dict) or not nums(w.get("at"), 3) or not nums([w.get("r")], 1) or not w["r"] > 0:
                out.append(f"axle {i} {s}: a wheel needs parts, at (3 numbers) and r")
                continue
            if not ids(w.get("parts"), some=True):
                out.append(f"axle {i} {s}: this wheel has no parts")
            if "axis" in w and not direction(w["axis"]):
                out.append(f"axle {i} {s}: the wheel's axis needs 3 numbers")
            if not isinstance(d.get("points", {}), dict):
                out.append(f"axle {i} {s}: points needs names with 3 numbers each")
                continue
            for n, p in d.get("points", {}).items():
                if not (direction(p) if n.endswith("axis") else nums(p, 3)):
                    out.append(f"axle {i} {s}: point {n} needs 3 numbers")
            for n in ROLE_KEYS:
                if d.get(n) is not None and not ids(d[n]):
                    out.append(f"axle {i} {s}: {n} needs a list of part ids")
    sw = spec.get("steering_wheel")
    if sw and not (isinstance(sw, dict) and ids(sw.get("parts"), some=True) and nums(sw.get("at"), 3) and
                   direction(sw.get("axis"))):
        out.append("steering_wheel: parts, at and axis are needed")
    for k, need in (("dolly", ("at",)), ("legs", ("at", "way")), ("plate", ("at",))):
        d = spec.get(k)
        if d and not (isinstance(d, dict) and ids(d.get("parts"), some=True) and all(nums(d.get(n), 3) for n in need)
                      and (k != "legs" or direction(d["way"]))):
            out.append(f"{k}: parts and {' and '.join(need)} are needed")
    cab = spec.get("cab")
    if cab:
        ok = isinstance(cab, dict) and ids(cab.get("parts"), some=True) and ids(cab.get("links", [])) and nums(cab.get("up"), 2) and all(nums(cab.get(n), 3) for n in ("at", "pivot"))
        ok = ok and nums([cab.get(n) for n in ("nod", "lean", "tilt")], 3) and cab["up"][0] <= 0 <= cab["up"][1] and min(cab["nod"], cab["lean"], cab["tilt"]) >= 0
        more = [cab["hatch"]] if ok and cab.get("hatch") else []
        if ok and cab.get("mirrors"):
            ok = isinstance(cab["mirrors"], dict)
            more += list(cab["mirrors"].values()) if ok else []
        if not ok or not all(isinstance(d, dict) and ids(d.get("parts"), some=True) and nums(d.get("at"), 3) for d in more) or cab.get("hatch") and not nums([cab["hatch"].get("far")], 1):
            out.append("cab: parts, at, pivot, up (down, up), nod, lean and tilt are needed; its hatch and mirrors need parts and at")
    if "rack" in spec and not (isinstance(spec["rack"], dict) and ids(spec["rack"].get("parts", []))):
        out.append("rack: parts is needed (leave rack out when there is none)")
    return out
