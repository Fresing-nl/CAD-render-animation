"""Rail gear for a vehicle of the road: two small railway axles on arms, one at each end (task 0907a; no Blender).

Numbers and how it stands, nothing drawn (the shapes: ``core/vehicles/rail_parts.py``; the way onto the track: ``core/road_rail.py``; the note:
``tasks/0907/ROADRAIL-API.md``). Vehicle frame: x forward, z up, front axle x = 0, the road z = 0. An ``End`` is a hinge lying across the
vehicle, an arm on it and a wheelset at the arm's end; its angle is counted from level, + = up, and grows as the wheels are lifted. A ram pushes the arm
down. ``Gear`` = both ends, the tyres, and which of them drive on the rail:

* "tyres" – the rear tyres stand on the rail and drive, the rail wheels only guide (vans, pick-ups, most trucks); the front tyres hang free,
* "own"   – the rail wheels carry it and have motors of their own: every tyre hangs free and stands still,
* "press" – the tyres press on the rail wheels and turn them: tyre backwards, rail wheel forwards,
* "towed" – the rail wheels only carry; something pulls it.

Which way of driving is common on what: ``tasks/0907/REF-work.md``, part 1. The sizes marked "estimate" there and here are ours.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, replace

WAYS = {"tyres": "Its rear tyres drive on the rail", "own": "The rail wheels have motors of their own", "press": "Its tyres press on the rail wheels", "towed": "It only rolls, something pulls it"}
RAIL = .7535                       # from the middle of the track to the middle of a rail's head (gauge 1.435, head 72 mm)
HEAD = (.7175, .7895)              # the head from its inner to its outer side
COVERS = .025                      # so much of a tyre at least has to stand on the head (estimate: a van's single tyre covers 0.036)
FLANGE = .028                      # deeper than the tread
FREE = .060                       # m between a hanging tyre and the rail (estimate; 145 mm under an excavator's belly)


@dataclass(frozen=True)
class End:
    """One rail axle. ``hinge`` = (x, z) of its pin, ``way`` 1 = the arm points ahead, -1 = back, ``arm`` m to the wheels' middle, ``r`` the tread's
    radius, ``up`` = its angle on the road (rad). The ram: from ``foot`` (x, z) on the vehicle to ``eye`` = (m along the arm, m above it)."""
    hinge: tuple
    way: int
    arm: float
    r: float
    up: float
    foot: tuple
    eye: tuple

    def at(self, angle: float, along: float | None = None, above: float = 0.0) -> tuple:
        """(x, z) of a place on the arm; left out: the wheels' middle."""
        a = self.arm if along is None else along
        c, s = math.cos(angle), math.sin(angle)
        return self.hinge[0] + self.way * (a * c - above * s), self.hinge[1] + a * s + above * c

    def low(self, angle: float) -> tuple:
        """(x, z) of the wheels' lowest point, the vehicle level."""
        x, z = self.at(angle)
        return x, z - self.r

    def ram(self, angle: float) -> tuple:
        """(length, lean) of the ram: the lean from level, seen from its foot, in the arm's sense (+ = up)."""
        x, z = self.at(angle, *self.eye)
        dx, dz = self.way * (x - self.foot[0]), z - self.foot[1]
        return math.hypot(dx, dz), math.atan2(dz, dx)

    def moved(self, dx: float, dz: float) -> "End":
        return replace(self, hinge=(self.hinge[0] + dx, self.hinge[1] + dz), foot=(self.foot[0] + dx, self.foot[1] + dz))


@dataclass(frozen=True)
class Tyre:
    """The tyres of one axle: ``y`` = the middle of the outer one, ``w`` = one tyre's width, ``inner`` = the middle of a twin's inner one (0: single)."""
    x: float
    r: float
    y: float
    w: float
    inner: float = 0.0
    steered: bool = False

    def on_rail(self) -> float:
        """How much of the rail's head they cover, m."""
        return max(max(0.0, min(HEAD[1], y + self.w / 2) - max(HEAD[0], y - self.w / 2)) for y in ((self.y, self.inner) if self.inner else (self.y,)))


@dataclass(frozen=True)
class Stand:
    """How the vehicle stands: ``pitch`` rad (+ = nose up), ``z`` = how high its zero is (front axle, road) above the rails, ``on`` = what carries its
    front and its rear: "tyres" or "gear"; ``rest`` = the x of these two places in the vehicle's frame, z beside it."""
    pitch: float
    z: float
    on: tuple
    rest: tuple

    def height(self, x: float, z: float) -> float:
        return self.z + x * math.sin(self.pitch) + z * math.cos(self.pitch)

    def ahead(self, x: float, z: float) -> float:
        """How far a place is ahead of the vehicle's zero, along the track."""
        return x * math.cos(self.pitch) - z * math.sin(self.pitch)


@dataclass(frozen=True)
class Gear:
    front: End
    rear: End
    tyres: tuple                    # of Tyre, front to rear
    way: str = "tyres"
    free: float = FREE              # m the hanging tyres stand above the rail
    droop: float = 0.0              # m a wheel sinks on its springs when nothing holds it up
    gauge: float = 1.435
    name: str = ""

    def __post_init__(self):
        if self.way not in WAYS:
            raise ValueError("Rail gear drives in one of four ways: " + ", ".join(WAYS) + ".")
        if len(self.tyres) < 2:
            raise ValueError("Rail gear needs a vehicle with two axles or more.")
        if self.front.at(self.front.up)[0] <= self.rear.at(self.rear.up)[0]:
            raise ValueError("The front rail axle has to stand ahead of the rear one.")

    @property
    def driving(self) -> tuple:
        """The numbers of the axles whose tyres stand on the rail."""
        return tuple(i for i, t in enumerate(self.tyres) if not t.steered) if self.way == "tyres" else ()

    def why_not(self) -> str:
        """Why it cannot drive on rails, in words for the user; "" = it can."""
        name = self.name or "This vehicle"
        if self.way == "tyres":
            on = self.driving
            if not on:
                return f"All axles of {name} steer: its tyres cannot hold the rail. Take rail wheels with motors of their own."
            i = min(on, key=lambda k: self.tyres[k].on_rail())
            if self.tyres[i].on_rail() < COVERS - 1e-9:
                q = self.tyres[i]
                return (f"The tyres of {name} stand {2 * q.y:.2f} m apart and do not reach the rails, which lie {2 * RAIL:.2f} m apart. "
                        "Take rail wheels with motors of their own.")
        got = self._ends()
        if got is None:
            return f"The arms of the rail gear are too short to lift the tyres of {name} {self.free * 1000:.0f} mm off the rail."
        return ""

    # ------------------------------------------------------------------ how it stands
    def hangs(self, i: int, stand: Stand) -> float:
        """How far the tyre of axle ``i`` has sunk on its springs, m (0: it carries)."""
        t = self.tyres[i]
        return min(self.droop, max(0.0, stand.height(t.x, 0.0)))

    def stand(self, front: float, rear: float) -> Stand:
        """The arms at these angles: how the vehicle stands on level ground with the rails in it. Continuous in both."""
        mid = 0.5 * (self.tyres[0].x + self.tyres[-1].x)
        A = [("tyres", t.x, 0.0) for t in self.tyres if t.x >= mid] + [("gear", *self.front.low(front))]
        B = [("tyres", t.x, 0.0) for t in self.tyres if t.x < mid] + [("gear", *self.rear.low(rear))]
        best = None
        for a in A:
            for b in B:
                dx, dz = a[1] - b[1], a[2] - b[2]
                p = -math.atan2(dz, dx)                       # both at one height
                s = Stand(p, -(a[1] * math.sin(p) + a[2] * math.cos(p)), (a[0], b[0]), (a[1:], b[1:]))
                worst = min(s.height(x, z) for _n, x, z in (*A, *B))
                if best is None or worst > best[0] + 1e-12:
                    best = (worst, s)
        return best[1]

    def _down(self, end: End, height: float, x_slope: float) -> float | None:
        """The angle at which the wheels' lowest point lies on the rail when the vehicle's zero stands ``height`` over it, leaning ``x_slope`` (rad)."""
        def f(a):
            x, z = end.low(a)
            return height + x * math.sin(x_slope) + z * math.cos(x_slope)
        lo, hi = -math.pi / 2, end.up
        if f(lo) > 0.0 or f(hi) < 0.0:
            return None
        for _ in range(60):
            m = 0.5 * (lo + hi)
            lo, hi = (lo, m) if f(m) > 0.0 else (m, hi)
        return 0.5 * (lo + hi)

    def _ends(self) -> tuple | None:
        t0, t1 = self.tyres[0], self.tyres[-1]
        lift = self.free + self.droop
        if self.way == "tyres":                                 # the rear tyres stay down: it leans back on them
            k = self.driving[-1] if self.driving else len(self.tyres) - 1
            p = math.asin(min(.5, lift / (t0.x - self.tyres[k].x)))
            z = -self.tyres[k].x * math.sin(p)
        elif self.way == "press":                               # the tyres lie on top of the rail wheels: the same lift all round
            p, z = 0.0, lift
        else:
            p, z = 0.0, lift
        _ = t1
        a, b = self._down(self.front, z, p), self._down(self.rear, z, p)
        return None if a is None or b is None else (a, b)

    def down(self) -> tuple:
        """The angles (front, rear) on the track. ValueError in words when it cannot be."""
        got = self._ends()
        if got is None:
            raise ValueError(self.why_not())
        return got

    @property
    def up(self) -> tuple:
        return self.front.up, self.rear.up

    def on_track(self) -> Stand:
        return self.stand(*self.down())

    def axles(self) -> tuple:
        """Where the front and the rear rail axle stand along the track, m ahead of the vehicle's zero, on the track."""
        s, (a, b) = self.on_track(), self.down()
        return s.ahead(*self.front.low(a)), s.ahead(*self.rear.low(b))

    # ------------------------------------------------------------------ saved
    def to_data(self) -> dict:
        return asdict(self)


def from_data(d: dict) -> Gear:
    """``Gear.to_data``'s dict back; words a newer version adds are left out."""
    def pick(cls, q):
        return cls(**{k: tuple(v) if isinstance(v, list) else v for k, v in q.items() if k in cls.__dataclass_fields__})
    try:
        rest = {k: v for k, v in d.items() if k in Gear.__dataclass_fields__ and k not in ("front", "rear", "tyres")}
        return Gear(pick(End, d["front"]), pick(End, d["rear"]), tuple(pick(Tyre, t) for t in d["tyres"]), **rest)
    except (KeyError, TypeError, AttributeError):
        raise ValueError("This is no rail gear.") from None


# --------------------------------------------------------------------------------------------- the ends that are drawn
def end(x: float, z: float, way: int, arm: float, r: float, up: float, foot: tuple, eye: tuple) -> End:
    """An End from what is easily said: ``foot`` = (m outwards, m up) from the hinge, ``up`` in degrees."""
    return End((x, z), way, arm, r, math.radians(up), (x + way * foot[0], z + foot[1]), eye)


#  the hinge outwards of the place it hangs on, above the road; arm; tread radius; raised (degrees); the ram's foot from the hinge; its eye on the arm
SIZES = {
    "truck_front": dict(out=.09, z=.47, arm=.41, r=.215, up=12.0, foot=(-.02, .30), eye=(.20, .055)),      # estimates, after photos of trucks with gear
    "truck_rear": dict(out=-.90, z=.58, arm=.45, r=.235, up=2.0, foot=(-.42, .03), eye=(.03, .15)),
    "van_front": dict(out=.08, z=.40, arm=.35, r=.178, up=14.0, foot=(-.02, .22), eye=(.15, .045)),        # guide wheels about 406 mm over the flange (REF-work)
    "van_rear": dict(out=.09, z=.40, arm=.35, r=.178, up=14.0, foot=(-.02, .22), eye=(.15, .045)),
}
INSIDE = 1.00                      # m before the end of a truck's frame that its rear gear needs on both sides


def size(which: str, at: float, way: int) -> End:
    """One of the ends that are drawn, on a place at x = ``at`` of the vehicle."""
    q = SIZES[which]
    return end(at + way * q["out"], q["z"], way, q["arm"], q["r"], q["up"], q["foot"], q["eye"])


# --------------------------------------------------------------------------------------------- for a vehicle that has none: by numbers
def fit(tyres, nose: float, tail: float, clear: float, way: str = "", r: float = 0.0, name: str = "", droop: float = 0.0, free: float = FREE) -> Gear:
    """Rail gear for any vehicle of the road, from its numbers: ``tyres`` (``Tyre``, front to rear), x of its ``nose`` and its ``tail`` at bumper height,
    ``clear`` = m under both. Both axles hang outside the vehicle. ``way`` "" = the rear tyres when they reach the rail, else motors of its own. ValueError in words."""
    tyres = tuple(sorted(tyres, key=lambda t: -t.x))
    if len(tyres) < 2:
        raise ValueError("Rail gear needs a vehicle with two axles or more.")
    if not (nose > tyres[0].x and tail < tyres[-1].x):
        raise ValueError("The nose has to lie ahead of the front axle and the tail behind the last one.")
    big = tyres[0].r
    r = r or round(min(.28, max(.16, .43 * big)), 3)                   # 0.215 under a truck, 0.28 under an excavator (REF-work), estimate between
    z = max(clear + .06, r + free + .12)
    arm = max(z - r + free + droop + .06, 1.35 * r) / math.sin(math.radians(74.0))
    f = (-.02, .62 * arm + .06), (.55 * arm, .055)
    ends = [end(x + s * .09, z, s, arm, r, 14.0, *f) for x, s in ((nose, 1), (tail, -1))]
    if not way:
        way = "tyres" if any(not t.steered for t in tyres) and all(t.on_rail() >= COVERS for t in tyres if not t.steered) else "own"
    g = Gear(ends[0], ends[1], tyres, way, free, droop, name=name)
    why = g.why_not()
    if why:
        raise ValueError(why)
    return g


def digger(tracked: bool = False) -> Gear:
    """The rail gear of an excavator, by the numbers of ``REF-work.md`` part 1 (for 0908d; x = 0 its front axle, on tracks the front end of the
    track's flat). Rail wheels 0.56 m, motors of their own."""
    if tracked:                                                        # the flat of a 3.0 m track stands on its two ends
        t = (Tyre(0.0, .36, 1.0, .50), Tyre(-3.0, .36, 1.0, .50))
        reach, raised, lift = (.815, .735), (.885, .815), .230
    else:
        t = (Tyre(0.0, .50, .9865 + .15, .27, .84), Tyre(-2.5, .50, .9865 + .15, .27, .84))
        reach, raised, lift = (.730, .730), (1.125, 1.125), .190
    ends = []
    for x, s, d, u in ((t[0].x, 1, reach[0], raised[0]), (t[1].x, -1, reach[1], raised[1])):
        z1, z0 = .725 if not tracked else .28 + .47, .28 - lift        # the wheels' middle raised and lowered, above the ground its wheels stand on
        # the hinge: as far from both places, ``arm`` m, on the vehicle's side
        m, h = ((d + u) / 2, (z0 + z1) / 2), math.hypot(u - d, z1 - z0) / 2
        arm = max(.52, h + .06)
        q = math.sqrt(arm * arm - h * h)
        n = (-(z1 - z0) / (2 * h), (u - d) / (2 * h))
        hx, hz = m[0] + n[0] * q, m[1] + n[1] * q
        up = math.atan2(z1 - hz, u - hx)
        ends.append(End((x + s * hx, hz), s, arm, .28, up, (x + s * (hx - .05), hz + .34), (.24, .07)))
    return Gear(ends[0], ends[1], t, "own", free=lift, name="The excavator")


def platform(wheelbase: float = 3.0, tyre: float = .50, width: float = 2.3, nose: float = .75, tail: float = .75, clear: float = .35) -> Gear:
    """The rail gear of a platform on wheels (0891d): fixed axles outside its frame, motors of their own. All numbers are estimates."""
    y = width / 2 - .17
    return fit((Tyre(0.0, tyre, y, .34, steered=True), Tyre(-wheelbase, tyre, y, .34)), nose, -wheelbase - tail, clear, "own", name="The platform")


def reach(which: str) -> float:
    """How far a drawn end stands out beyond the place it hangs on, raised."""
    q = SIZES[which]
    return q["out"] + q["arm"] * math.cos(math.radians(q["up"])) + q["r"] + FLANGE
