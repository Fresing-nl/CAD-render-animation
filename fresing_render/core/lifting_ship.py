"""A crane on a ship's deck (task 0858a, study 0616): the sums, NumPy only, no Blender. How to use it: ``tasks/0858/SHIP-API.md``.

1. ``Deck`` – a ship moving in time (``still``: lying in a sea, ``vessel_motion.Motion``; ``sailing``: a track and its ride,
   task 0839a; ``fixed``: a quay): where a point of her is, how fast it goes, how hard it speeds up;
2. heave compensation – ``active`` (a winch with a rope speed, an acceleration and a reaction time), ``passive`` (a gas
   spring in the rope, with end stops); constant tension is ``active`` against the deck the load stands on;
3. the rope in the crane's own frame – ``swing``, ``rope_in_ship``, ``lead_angles``, ``moment_arm``;
4. ``Slewing`` – the slew range and the areas the boom may not swing over, across 360 degrees;
5. ``work_out`` – all numbers of one moment of a lift; ``rows`` – the six checks C11 – C16 (``core/lifting.py``).

**The rule here:** what a winch cannot keep up with is worked out in time, and what is not known is never filled in: the row
that needs it says "not checked".

**Frames and units.** m, s, kg, N; degrees at the interface. A point of the ship is given in **her own frame**: x to the
stern, y to starboard, z up, from the point her motion turns about (the app's rig: ``vessel_motion.pivot``; at sea level
under her middle). Slew angles: 0 = the boom points to the stern, 90 = to starboard, 180 = to the bow.

**Where the formulas come from.** Those that are plain mechanics are derived here (in the docstring that uses them) and
compared in the tests with hand calculations; no paid standard is quoted. Read at the source: HSE HSG221 paragraphs 23, 25,
79, 189 (see ``core/lifting.py``, C11 – C16).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import lifting as L, lifting_reeve, swing as _spline, vessel_motion as VM

G = L.G
STEP = 0.02                 # s: the sums' step
COARSEST = 0.1              # s: a motion given in larger steps misses its own peaks
STRETCH = 600.0             # s: the peaks a sea state's numbers stand for (``vessel_motion.WINDOW``); less shows less
LEAD = 600.0                # s worked out before the stretch, so a swing has built up when the counting starts
SWING_DAMPING = 0.02        # share of critical: ASSUMED for a load in air (the study's; no source found)
UNIT_DAMPING = 0.15         # share of critical: ASSUMED for a passive unit whose maker gives none (the study's)
CATCH_UP = 4.0              # per second: how a winch that fell behind closes the gap (ASSUMED controller)
OFF, PASSIVE, ACTIVE, TENSION = "off", "passive", "active", "tension"
MODES = {OFF: "Off", PASSIVE: "Passive", ACTIVE: "Active", TENSION: "Constant tension"}


def _number(name: str, v, least: float = 0.0, above: bool = False) -> float:
    if v is None:
        raise ValueError(f"{name} is not entered.")
    return L._given(name, v, least, above)


# =====================================================================================================================
# 1 · a ship and a point that rides on her
# =====================================================================================================================

def turn(roll, pitch) -> np.ndarray:
    """(..., 3, 3): Ry(pitch) · Rx(roll), as the app's rig turns a vessel: roll lifts starboard, pitch lowers the stern."""
    r, p = np.broadcast_arrays(np.asarray(roll, float), np.asarray(pitch, float))
    cr, sr, cp, sp, o = np.cos(r), np.sin(r), np.cos(p), np.sin(p), np.zeros(r.shape)
    return np.stack([np.stack([cp, sp * sr, sp * cr], -1), np.stack([o, cr, -sr], -1),
                     np.stack([-sp, cp * sr, cp * cr], -1)], -2)


def _about_up(a) -> np.ndarray:
    a = np.asarray(a, float)
    c, s, o = np.cos(a), np.sin(a), np.zeros(a.shape)
    return np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, o + 1.0], -1)], -2)


# fourth-order differences: middle, first and second place (the last two mirrored); a sine of w is off by (w dt)^4 / 30
_D1 = (np.array([1, -8, 0, 8, -1]) / 12.0, np.array([-25, 48, -36, 16, -3]) / 12.0, np.array([-3, -10, 18, -6, 1]) / 12.0)
_D2 = (np.array([-1, 16, -30, 16, -1]) / 12.0, np.array([45, -154, 214, -156, 61, -10]) / 12.0,
       np.array([10, -15, -4, 14, -6, 1]) / 12.0)


def rates(v, dt: float) -> tuple[np.ndarray, np.ndarray]:
    """(speed, acceleration) of ``v`` (n, …), one value every ``dt`` s; at least 6 values."""
    v = np.asarray(v, float)
    if len(v) < 6:
        raise ValueError("The motion has too few moments to work out a speed.")
    out = []
    for (mid, first, second), sign, q in ((_D1, -1.0, 1), (_D2, 1.0, 2)):
        d = np.empty_like(v)
        d[2:-2] = sum(c * v[i:len(v) - 4 + i] for i, c in enumerate(mid))
        n = len(first)
        d[0], d[1] = np.tensordot(first, v[:n], 1), np.tensordot(second, v[:n], 1)
        back = v[::-1][:n]
        d[-1], d[-2] = sign * np.tensordot(first, back, 1), sign * np.tensordot(second, back, 1)
        out.append(d / dt ** q)
    return out[0], out[1]


@dataclass
class Deck:
    """A ship's places: her frame's origin ``o`` (n, 3) and turn ``R`` (n, 3, 3) at the times ``t`` (n; one step apart).
    Moments before ``start`` are only there to let swings build up: no peak counts them."""
    t: np.ndarray
    o: np.ndarray
    R: np.ndarray
    start: int = 0
    periods: dict = field(default_factory=dict)      # {"roll": s, …}: the motions there are, over the stretch
    moves: bool = True

    def __post_init__(self):
        n = len(self.t)
        if n < 6 or self.o.shape != (n, 3) or self.R.shape != (n, 3, 3) or not 0 <= self.start < n:
            raise ValueError("The ship's motion needs one place and one turn for each of its times (6 or more).")
        if not (np.isfinite(self.t).all() and np.isfinite(self.o).all() and np.isfinite(self.R).all()):
            raise ValueError("The ship's motion has a value that is not a number.")
        step = np.diff(self.t)
        if step.min() <= 0 or np.ptp(step) > 1e-6 + 1e-3 * step.mean():
            raise ValueError("The ship's motion must be given in equal steps of time.")
        if step.mean() > COARSEST + 1e-9:
            raise ValueError(f"The ship's motion must be given at least every {COARSEST:g} s.")

    @property
    def dt(self) -> float:
        return float((self.t[-1] - self.t[0]) / (len(self.t) - 1))

    @property
    def seconds(self) -> float:
        """The stretch that counts."""
        return float(self.t[-1] - self.t[self.start])

    @property
    def lead(self) -> float:
        return float(self.t[self.start] - self.t[0])

    def place(self, p) -> np.ndarray:
        """(n, 3): where her point ``p`` (her frame) is in the world."""
        p = np.asarray(p, float)
        if p.shape != (3,) or not np.isfinite(p).all():
            raise ValueError("A point on the ship needs three numbers: x, y, z.")
        return self.o + self.R @ p

    def rates(self, p) -> tuple[np.ndarray, np.ndarray]:
        """(speed m/s, acceleration m/s²) of her point ``p``, (n, 3) each, in the world."""
        return rates(self.place(p), self.dt)

    def into(self, d) -> np.ndarray:
        """World directions (n, 3) in her own frame."""
        return np.einsum("nji,nj->ni", self.R, np.asarray(d, float))


def _periods(dt: float, start: int, **channels) -> dict:
    """Mean period of each motion that is there (more than 1 mm or 0.005 degrees)."""
    out = {}
    for name, (v, small) in channels.items():
        v = v[start:]
        if VM.peak(v) > small:
            s = VM.mean_period(v, dt)
            out[name] = s if s > 0 else 2.0 * dt * len(v)          # slower than the stretch
    return out


def _deck(t, o, R, start, heave, roll, pitch) -> Deck:
    small = math.radians(0.005)
    d = Deck(t, o, R, start)
    d.periods = _periods(d.dt, start, roll=(roll, small), pitch=(pitch, small), heave=(heave, 1e-3))
    return d


def still(motion: VM.Motion, seconds: float = STRETCH, lead: float = LEAD, begin: float = VM.T0, dt: float = STEP,
          bow_az: float = 180.0, origin=(0.0, 0.0, 0.0)) -> Deck:
    """A ship lying in a sea: ``vessel_motion.motion`` / ``spec_motion``, ``seconds`` long from the motion's own time
    ``begin`` (the film's first second is ``VM.T0``). ``bow_az``: the azimuth the bow points to at rest (180 = -x, as the
    app's hulls; the rig turns her about the world's axes). ``origin``: her motion's pivot in the world."""
    dt = _number("The step", dt, above=True)
    k0 = math.ceil(_number("The time before the stretch", lead) / dt - 1e-9)
    n = k0 + math.ceil(_number("The stretch", seconds, above=True) / dt - 1e-9) + 1
    t = begin + dt * (np.arange(n) - k0)
    s = motion.sample(t)
    o = np.asarray(origin, float) + np.c_[np.zeros(n), np.zeros(n), s["heave"]]
    return _deck(t, o, turn(s["roll"], s["pitch"]) @ _about_up(math.radians(bow_az) - math.pi), k0, s["heave"],
                 s["roll"], s["pitch"])


def sailing(track, ride, counts_from: float | None = None, pivot=(0.0, 0.0, 0.0)) -> Deck:
    """A ship under way: ``vessel_motion.ride_trip`` (``core/vessel_track.Track`` + ``Ride``), in equal steps of at most
    0.1 s. ``counts_from``: the time the stretch begins; what comes before it lets the swing build up. ``pivot``: her
    frame's origin, from her middle at the waterline. World = the sea's own coordinates."""
    t = np.asarray(track.t, float)
    R = _about_up(np.asarray(track.psi, float) - math.pi) @ turn(ride.roll, ride.pitch)
    start = 0 if counts_from is None else int(np.searchsorted(t, counts_from - 1e-9))
    if start >= len(t):
        raise ValueError("The stretch begins after the ship's track has ended.")
    o = np.c_[np.asarray(track.x, float), np.asarray(track.y, float), np.asarray(ride.heave, float)]
    return _deck(t, o + R @ np.asarray(pivot, float), R, start, *(np.asarray(v, float) for v in (ride.heave, ride.roll,
                                                                                                 ride.pitch)))


def fixed(like: Deck, origin=(0.0, 0.0, 0.0)) -> Deck:
    """Something that does not move (a quay), at the moments of ``like``."""
    n = len(like.t)
    return Deck(like.t, np.tile(np.asarray(origin, float), (n, 1)), np.tile(np.eye(3), (n, 1, 1)), like.start, {}, False)


def rms(v) -> float:
    v = np.asarray(v, float)
    return float(np.sqrt(np.mean((v - v.mean()) ** 2)))


def taken_out(tip, hook) -> float:
    """The share of the tip's motion that does not reach the hook: 1 − rms(hook) / rms(tip); below 0 = made worse."""
    a = rms(tip)
    return 1.0 - rms(hook) / a if a > 1e-12 else 1.0


# =====================================================================================================================
# 2 · heave compensation
# =====================================================================================================================

@dataclass(frozen=True)
class Winch:
    """The hoist's own numbers from the crane's data; None = not known (then nothing is worked out with it)."""
    speed: float | None = None          # m/s of rope at the drum
    accel: float | None = None          # m/s² of rope
    delay: float | None = None          # s: sensor, controller and drive together
    falls: int | None = None

    def missing(self) -> list[str]:
        return [name for v, name in ((self.speed, "the winch's rope speed"), (self.accel, "the winch's rope acceleration"),
                                     (self.delay, "the winch's reaction time"), (self.falls, "the falls")) if v is None]


@dataclass(frozen=True)
class Unit:
    """A passive unit in the rope's line: its whole stroke (m), its own period with the gas charged for the load (s),
    the loads it is made for (kg)."""
    stroke: float | None = None
    period: float | None = None
    load_min: float | None = None
    load_max: float | None = None
    damping: float = UNIT_DAMPING

    def missing(self) -> list[str]:
        return [name for v, name in ((self.stroke, "the passive unit's stroke"),
                                     (self.period, "the passive unit's own period")) if v is None]


@dataclass
class Held:
    """What a winch or a unit made of the motion, one value per moment. ``left``: the hook's height above where it should
    be (m); ``paid``: how much farther the hook hangs under the tip than in the middle (m); ``speed`` of that; ``accel``: of
    that (a winch) or the load's own (a unit), m/s²;
    ``line``: rope off the drum (m, a winch only); ``left_speed``; ``at_limit``: share of the time at the rope speed or on
    an end stop (a unit)."""
    left: np.ndarray
    paid: np.ndarray
    speed: np.ndarray
    accel: np.ndarray
    left_speed: np.ndarray
    line: np.ndarray | None = None
    at_limit: float = 0.0


def _peak(v) -> float:
    return float(np.abs(v).max(initial=0.0))


def swing_through(v) -> float:
    """The larger way from the mean to an end (± m)."""
    return VM.peak(v)


def _samples(name, v, dt) -> tuple[np.ndarray, float]:
    v, dt = np.asarray(v, float), _number("The step", dt, above=True)
    if v.ndim != 1 or len(v) < 6 or not np.isfinite(v).all():
        raise ValueError(f"{name} must be a row of at least 6 numbers.")
    if dt > COARSEST + 1e-9:
        raise ValueError(f"{name} must be given at least every {COARSEST:g} s.")
    return v, dt


def _at(v, dt, x) -> np.ndarray:
    """``v`` (one every ``dt``) at the times ``x``, by the cubic spline; held at the ends."""
    m = _spline.spline(v[:, None], dt)[:, 0]
    q = np.clip(np.asarray(x, float) / dt, 0.0, len(v) - 1.0)
    i = np.minimum(q.astype(int), len(v) - 2)
    b = q - i
    a = 1.0 - b
    return a * v[i] + b * v[i + 1] + ((a ** 3 - a) * m[i] + (b ** 3 - b) * m[i + 1]) * dt * dt / 6.0


def active(rise, dt: float, winch: Winch, start: int = 0) -> Held:
    """A winch that pays rope out and in so the hook keeps its height while the tip rises by ``rise`` (m, one value every
    ``dt`` s; against a moving deck: the tip's rise − that deck's: wave following / constant tension).

    The hook goes at most rope speed ÷ falls (rope = falls × hook travel, ``lifting_reeve.payout``), its speed changes by
    at most rope acceleration ÷ falls, and it follows where the tip was ``delay`` ago. Worked out step by step (``STEP`` or
    finer, whatever ``dt`` is): the wanted speed is fed forward; what the limits held back is caught up at ``CATCH_UP`` per
    second, never faster than it can still stop for. Inside its limits and without a delay nothing is left; a delay τ
    leaves 2 a · sin(ω τ / 2) of a sine a · sin(ω t) (the difference of two sines)."""
    gone = winch.missing()
    if gone:
        raise ValueError(f"Not entered: {', '.join(gone)}.")
    u, dt = _samples("The tip's rise", rise, dt)
    falls = _number("The number of falls", winch.falls, 1.0)
    if falls != int(falls):
        raise ValueError("The number of falls must be a whole number.")
    vmax = _number("The winch's rope speed", winch.speed, above=True) / falls
    amax = _number("The winch's rope acceleration", winch.accel, above=True) / falls
    delay = _number("The winch's reaction time", winch.delay)
    u = u - u[start:].mean()
    sub = max(1, math.ceil(dt / STEP - 1e-6))
    h = dt / sub
    seen = _at(u, dt, h * np.arange((len(u) - 1) * sub + 1) - delay)
    go = np.diff(seen) / h
    go = np.append(go, go[-1]).tolist()                    # (the last moment goes on as the one before)
    seen = seen.tolist()
    y, v = seen[0], min(max(go[0], -vmax), vmax)
    ys, vs = [0.0] * len(seen), [0.0] * len(seen)
    dv, two = amax * h, 2.0 * amax
    for i, (s, g) in enumerate(zip(seen, go)):
        ys[i] = y
        gap = s - y
        lim = math.sqrt(two * abs(gap))
        want = min(max(g + min(max(CATCH_UP * gap, -lim), lim), -vmax), vmax)
        v += min(max(want - v, -dv), dv)
        vs[i] = v
        y += v * h
    ys, fine = np.array(ys), np.array(vs)
    paid, speed = ys[::sub], fine[::sub]
    acc = np.diff(fine) / h
    if sub > 1:                                            # the largest within each step
        acc = acc.reshape(-1, sub)
        acc = acc[np.arange(len(acc)), np.abs(acc).argmax(1)]
    acc = np.append(acc, acc[-1])
    return Held(u - paid, paid, speed, acc, rates(u, dt)[0] - speed, paid * lifting_reeve.payout(int(falls), 1.0),
                float(np.mean(np.abs(fine[start * sub:]) >= vmax * (1 - 1e-9))))


def _oscillator(f, h: float, period: float, zeta: float, d0: float, v0: float, half: float = math.inf):
    """(d, d', share on a stop) of d'' + 2 ζ ω d' + ω² d = f, exact while f runs straight from one moment to the next.
    ``half``: stops at ± half (no bounce)."""
    w = 2 * math.pi / period
    wd = w * math.sqrt(1.0 - zeta * zeta)
    E, c, s = math.exp(-zeta * w * h), math.cos(wd * h), math.sin(wd * h)
    r = zeta * w / wd
    A, B, C, D = E * (c + r * s), E * s / wd, -w * w * E * s / wd, E * (c - r * s)
    f = np.asarray(f, float) / (w * w)
    g = np.diff(f) / h
    a0 = f[:-1] - 2 * zeta * g / w
    q0, q1 = (a0 + g * h - A * a0 - B * g).tolist(), (g - C * a0 - D * g).tolist()
    n = len(f)
    ds, vs, on = [d0] + [0.0] * (n - 1), [v0] + [0.0] * (n - 1), np.zeros(n, bool)
    d, v = d0, v0
    for i in range(1, n):
        d, v = A * d + B * v + q0[i - 1], C * d + D * v + q1[i - 1]
        if d > half or d < -half:
            d, v, on[i] = (half if d > 0 else -half), 0.0, True
        ds[i], vs[i] = d, v
    return np.array(ds), np.array(vs), on


def passive(rise, dt: float, unit: Unit, start: int = 0) -> Held:
    """A passive unit: the load hangs on a gas spring with damping in the rope's line under a tip that rises by ``rise``.

    With d = the load's height above the middle of the unit's stroke, Newton for the load gives d'' + 2 ζ ω d' + ω² d =
    −rise'', ω = 2π / the unit's period. For a steady sine that leaves the share ``transmissibility``. ``stroke``: at an end
    the unit is solid and the load goes with the tip (the jerk of it is not worked out). It starts in the middle, at rest
    in the unit; ``start``: only the moments from there count."""
    gone = unit.missing()
    if gone:
        raise ValueError(f"Not entered: {', '.join(gone)}.")
    u, dt = _samples("The tip's rise", rise, dt)
    period = _number("The passive unit's own period", unit.period, above=True)
    stroke = _number("The passive unit's stroke", unit.stroke, above=True)
    zeta = _number("The passive unit's damping", unit.damping, above=True)
    if zeta >= 1.0:
        raise ValueError("The passive unit's damping is a share of critical damping, below 1.")
    u = u - u[start:].mean()
    sub = max(1, math.ceil(dt / STEP - 1e-6))
    h = dt / sub
    du, ddu = rates(u, dt)
    f = -(ddu if sub == 1 else _at(ddu, dt, h * np.arange((len(u) - 1) * sub + 1)))
    d, v, on = _oscillator(f, h, period, zeta, 0.0, 0.0, stroke / 2)
    own = -(2 * zeta * (2 * math.pi / period) * v + (2 * math.pi / period) ** 2 * d)       # the load's own acceleration
    own[on] = -f[on]
    d, v, own = d[::sub], v[::sub], own[::sub]
    left = u + d
    return Held(left - left[start:].mean(), -d, -v, own, du + v, None, float(on[start * sub:].mean()))


def transmissibility(r: float, zeta: float) -> float:
    """The share of a steady sine that comes through a spring + damper, r = the sine's frequency / the spring's own:
    √((1 + (2ζr)²) / ((1 − r²)² + (2ζr)²)). From x'' + 2ζω(x' − u') + ω²(x − u) = 0 with u = e^{iΩt}:
    x / u = (1 + 2iζr) / (1 − r² + 2iζr). Less than 1 only above r = √2."""
    a = (2 * zeta * r) ** 2
    return math.sqrt((1 + a) / ((1 - r * r) ** 2 + a))


def gas_spring(pressure: float, area: float, volume: float, n: float = 1.4) -> float:
    """Stiffness (N/m) of a piston of ``area`` (m²) on ``volume`` (m³) of gas at ``pressure`` (Pa, absolute): p·Vⁿ stays the
    same, so dF/dx = A · dp/dx = n · p · A² / V. n = 1.4 for quick strokes (no heat lost, two-atom gases as nitrogen), 1.0 for
    very slow ones. For small strokes against V / A."""
    return n * _number("The pressure", pressure, above=True) * area * area / _number("The gas volume", volume, above=True)


def gas_period(mass: float, pressure: float, volume: float, n: float = 1.4) -> float:
    """The period (s) of ``mass`` on a gas spring that carries it (p · A = m · g): 2π·√(V / (A · n · g))."""
    area = _number("The load", mass, above=True) * G / _number("The pressure", pressure, above=True)
    return 2 * math.pi * math.sqrt(mass / gas_spring(pressure, area, volume, n))


def gas_volume(mass: float, pressure: float, period: float, n: float = 1.4) -> float:
    """The gas (m³) a passive unit needs for its own ``period``: A · n · g · (T / 2π)², A = m · g / p."""
    return mass * G / _number("The pressure", pressure, above=True) * n * G * (period / (2 * math.pi)) ** 2


def rope_period(mass: float, ea: float, length: float, added: float = 0.0) -> float:
    """The period (s) at which a load bounces on its rope (stiffness EA / L; ``ea`` N, ``added`` = the water it takes along,
    kg): 2π·√((m + added) · L / EA)."""
    return 2 * math.pi * math.sqrt((mass + added) * length / _number("The rope's stiffness EA", ea, above=True))


def pick_up_factor(mass: float, stiffness: float, speed: float) -> float:
    """The load's weight for a moment when it is lifted off something that moves ``speed`` m/s against the hook, on a crane +
    rope of ``stiffness`` N/m: 1 + v·√(K · m) / (m · g). The load stands still at the moment its whole weight hangs in the rope
    and the hook goes on at v; the spring then takes up ½ · m · v² on top of the weight: ½ · K · x² = ½ · m · v²."""
    m, k = _number("The load", mass, above=True), _number("The stiffness of crane and rope", stiffness, above=True)
    return 1.0 + _number("The speed", speed) * math.sqrt(k * m) / (m * G)


# =====================================================================================================================
# 3 · the rope in the crane's own frame
# =====================================================================================================================

def pendulum_period(rope: float) -> float:
    """2π·√(L / g) (small swings; ``rope`` = from the tip to the load's centre of gravity, m)."""
    return 2 * math.pi * math.sqrt(_number("The rope's length", rope, above=True) / G)


def pendulum_length(period: float) -> float:
    return G * (period / (2 * math.pi)) ** 2


def swing(tip_xy, dt: float, rope: float, damping: float = SWING_DAMPING) -> np.ndarray:
    """(n, 2): how far the load hangs beside the point under the tip (m) while the tip moves sideways by ``tip_xy``
    (n, 2): s'' + 2 ζ ω s' + ω² s = −tip'', ω² = g / rope (the pendulum for small swings, seen from the tip). Near the ship's
    own periods it grows large: then the angle is no forecast, only a warning."""
    p = np.asarray(tip_xy, float)
    acc = rates(p, dt)[1]
    T = pendulum_period(rope)
    return np.stack([_oscillator(-acc[:, k], dt, T, damping, 0.0, 0.0)[0] for k in range(p.shape[1])], -1)


def swing_lead(rope: float, damping: float = SWING_DAMPING) -> float:
    """How long (s) a swing needs to have built up to 95 %: 3 / (ζ ω). Ropes over 100 m swing slower than any wave: they
    count as 100 m."""
    return 3.0 / (damping * math.sqrt(G / min(_number("The rope's length", rope, above=True), 100.0)))


def lead_angles(rope, slew: float) -> tuple[np.ndarray, np.ndarray]:
    """(off-lead, side-lead) in degrees of a rope hanging along ``rope`` ((…, 3), the ship's frame, tip to load) for a boom
    that points to ``slew``. Off-lead: in the boom's plane, + = the load pulls the boom out; side-lead: across it, + = to the
    left of the boom seen from the crane."""
    d = np.asarray(rope, float)
    s = math.radians(slew)
    out = d[..., 0] * math.cos(s) + d[..., 1] * math.sin(s)
    side = -d[..., 0] * math.sin(s) + d[..., 1] * math.cos(s)
    return np.degrees(np.arctan2(out, -d[..., 2])), np.degrees(np.arctan2(side, -d[..., 2]))


def moment_arm(radius: float, height: float, off_lead):
    """The lever arm (m) of the rope's pull about the slew bearing: the tip ``radius`` out and ``height`` above it, the
    rope ``off_lead`` degrees out: radius · cos(a) + height · sin(a) (the distance of a line from a point)."""
    a = np.radians(off_lead)
    return radius * np.cos(a) + height * np.sin(a)


# =====================================================================================================================
# 4 · slewing: the range and the areas the boom may not swing over
# =====================================================================================================================

FULL = 360.0
_TINY = 1e-6                # degrees


def _arc(name: str, a, b) -> tuple[float, float]:
    """(start 0 … 360, width 0 … 360] of the arc from ``a`` on to ``b``, the way the angles rise (stern, starboard, bow,
    port). 350 to 20 = 30 degrees across the stern; 0 to 360 = all round."""
    a, b = _number(f"{name}: the first angle", a, -math.inf), _number(f"{name}: the last angle", b, -math.inf)
    if abs(b - a) <= _TINY:
        raise ValueError(f"{name}: the first and the last angle are the same.")
    w = (b - a) % FULL
    if w <= _TINY or FULL - w <= _TINY:
        w = FULL                                           # a whole number of turns
    return a % FULL, w


@dataclass(frozen=True)
class Area:
    """A no-go area: the boom may not point between ``first`` and ``last`` (degrees, the way the angles rise)."""
    name: str
    first: float
    last: float


@dataclass
class Slewing:
    """Where a crane may point its boom: from ``first`` to ``last`` the way the angles rise (None, None = all round),
    outside every area. An area's edge belongs to the area; the range's ends are allowed."""
    first: float | None = None
    last: float | None = None
    areas: list = field(default_factory=list)

    def __post_init__(self):
        if (self.first is None) != (self.last is None):
            raise ValueError("The slew range needs both its angles.")
        self._range = None if self.first is None else _arc("The slew range", self.first, self.last)
        self._areas = [(a.name, *_arc(a.name or "A no-go area", a.first, a.last)) for a in self.areas]

    def blocked(self, slew: float) -> list[str]:
        """Why the boom may not point to ``slew``: names of areas, "outside the slew range"; empty = it may."""
        return self.crossed(slew, slew)

    def crossed(self, a: float, b: float) -> list[str]:
        """What the boom touches on its way from ``a`` to ``b``, straight on in numbers: 350 to 370 goes 20 degrees across the
        stern, 350 to 10 goes 340 back round. In the order it is met."""
        a, b = _number("The slew angle", a, -math.inf), _number("The slew angle", b, -math.inf)
        met = []
        for name, first, width in self._areas:
            d = _until(a, b, first, width)
            if d is not None:
                met.append((d, name))
        if self._range is not None and self._range[1] < FULL:
            first, width = self._range
            d = _until(a, b, first + width, FULL - width, open_ends=True)
            if d is not None:
                met.append((d, "outside the slew range"))
        return [name for _d, name in sorted(met, key=lambda m: m[0])]

    def way(self, a: float, b: float) -> float | None:
        """The turn (degrees, + = the way the angles rise) that brings the boom from ``a`` to ``b`` clear of everything, the
        shorter one first; None = there is none."""
        up = (_number("The slew angle", b, -math.inf) - _number("The slew angle", a, -math.inf)) % FULL
        if min(up, FULL - up) <= _TINY:
            return None if self.blocked(a) else 0.0
        for d in sorted((up, up - FULL), key=abs):
            if not self.crossed(a, a + d):
                return d
        return None


def _until(a: float, b: float, first: float, width: float, open_ends: bool = False) -> float | None:
    """How far (degrees) from ``a`` towards ``b`` the arc is met; None = not on the way."""
    e = -_TINY if open_ends else _TINY
    lo, hi = min(a, b), max(a, b)
    if width >= FULL:
        return 0.0
    best = None
    k = math.floor((lo - first - width) / FULL) - 1
    while first + k * FULL - e <= hi:
        s0, s1 = first + k * FULL - e, first + k * FULL + width + e
        if s1 >= lo and s1 >= s0:
            d = 0.0 if s0 <= a <= s1 else (s0 - a if b >= a else a - s1)
            if d >= 0.0 and (best is None or d < best):
                best = d
        k += 1
    return best


def area_round(name: str, foot, corners, margin: float = 0.0) -> Area:
    """The smallest area that holds everything at ``corners`` ((x, y) in the ship's frame) seen from a crane at ``foot``,
    ``margin`` degrees wider on both sides (the load's width). A crane that stands among them has none: a sentence."""
    q = np.asarray(corners, float).reshape(-1, np.shape(corners)[-1])[:, :2] - np.asarray(foot, float)[:2]
    if not len(q) or not np.isfinite(q).all() or np.hypot(*q.T).min() < 1e-6:
        raise ValueError(f"{name}: the crane stands on it.")
    a = np.sort(np.degrees(np.arctan2(q[:, 1], q[:, 0])) % FULL)
    gaps = np.diff(a, append=a[0] + FULL)
    i = int(gaps.argmax())
    if gaps[i] < 180.0 - 1e-9:
        raise ValueError(f"{name}: the crane stands in the middle of it.")
    m = _number("The margin", margin)
    width = FULL - gaps[i] + 2 * m
    first = a[(i + 1) % len(a)] - m
    if width <= _TINY:
        raise ValueError(f"{name}: give it a width.")
    return Area(name, float(first % FULL), float(first % FULL + min(width, FULL)))


# =====================================================================================================================
# 5 · one moment of a lift: the numbers and the six rows
# =====================================================================================================================

@dataclass
class Lift:
    """One moment of a lift: the crane stands as it stands and holds its load. None = not entered: never guessed."""
    tip: tuple                              # where the rope leaves the boom (the ship's frame, m)
    foot: tuple                             # the middle of the slew bearing (the ship's frame, m)
    load: float                             # kg on the hook
    rigging: float = 0.0
    hook_block: float = 0.0
    rope: float | None = None               # m from the tip to the load's centre of gravity
    ropes: tuple | None = None              # (shortest, longest) over the lift, for the swing's warning
    mode: str = OFF
    winch: Winch = Winch()
    unit: Unit = Unit()
    hoisting: float = 0.0                   # m/s of the hook, up or down, while it is held
    against: Deck | None = None             # the deck the load stands on or comes down to; None = the seabed / the world
    at: tuple = (0.0, 0.0, 0.0)             # the place there, in that deck's own frame
    stiffness: float | None = None          # N/m of crane + rope at the hook: for lifting off a deck that moves
    charts: list = field(default_factory=list)
    hs: float | None = None                 # m: the wave height of the sea the Deck was made with
    boom: float | None = None
    config: dict = field(default_factory=dict)
    off_limit: float | None = None          # degrees, the crane's own
    side_limit: float | None = None
    allowed: float | None = None            # ± m the hook may still move
    daf: float | None = None                # the rigging's dynamic factor (typed)


@dataclass
class Numbers:
    """What ``work_out`` found, over the stretch: peaks; ``series``: the rows of numbers behind them for a drawing or keys."""
    slew: float
    radius: float
    rise: float                             # ± m of the tip, up and down
    speed: float                            # m/s, up and down
    accel: float                            # m/s², up and down
    asked_speed: float                      # against ``against``: what following asks at the hook
    asked_accel: float
    off_lead: float                         # degrees, the largest either way
    side_lead: float
    arm: float                              # m: the largest lever arm, never less than the radius
    left: float | None                      # ± m at the hook in the chosen mode
    travel: float | None                    # ± m of a passive unit
    at_limit: float
    factor: float | None                    # the load's weight for a moment
    missing: list                           # what ``left`` and ``factor`` wait for
    pick_up: float | None                   # the part of ``factor`` from lifting off a moving deck
    why: list                               # reasons why nothing here can be judged (too short a stretch …)
    swing_why: list
    unit_why: list
    held: Held | None = None
    series: dict = field(default_factory=dict)


def work_out(deck: Deck, lift: Lift) -> Numbers:
    """The numbers of one moment of a lift from a ship's motion."""
    if lift.mode not in MODES:
        raise ValueError(f"Unknown winch mode {lift.mode!r}: use one of {', '.join(MODES)}.")
    dt, q = deck.dt, slice(deck.start, None)
    tip, foot = np.asarray(lift.tip, float), np.asarray(lift.foot, float)
    P = deck.place(tip)
    V, A = rates(P, dt)
    out, side = tip[0] - foot[0], tip[1] - foot[1]
    radius = math.hypot(out, side)
    if not radius > 1e-6:
        raise ValueError("The boom's tip is straight above the crane's foot: it points nowhere.")
    slew = math.degrees(math.atan2(side, out)) % FULL
    why, swing_why, unit_why = [], [], []
    other = lift.against
    moving = deck.moves or (other is not None and other.moves)
    if moving and deck.seconds < STRETCH - 1.0:
        why.append(f"Only {deck.seconds:.0f} s of the sea were looked at: a shorter stretch shows smaller peaks "
                   f"({STRETCH:.0f} s are needed).")
    target = None
    if other is not None:
        if len(other.t) != len(deck.t) or np.abs(other.t - deck.t).max() > 1e-6 or other.start != deck.start:
            raise ValueError("The two decks' motions must have the same times.")
        target = other.place(lift.at)

    # what the hook has to follow
    asked = P[:, 2] - (0.0 if target is None else target[:, 2])
    ask_v, ask_a = rates(asked, dt)
    middle = asked[q].mean()

    held, missing, travel = None, [], None
    if lift.mode == PASSIVE:
        missing = lift.unit.missing()
        if not missing:
            held = passive(P[:, 2], dt, lift.unit, deck.start)       # (it hangs from the tip, whatever is below it)
            travel = _peak(held.paid[q])
            need = 3.0 / (lift.unit.damping * 2 * math.pi / lift.unit.period)
            if moving and deck.lead < need - 1.0:
                unit_why.append(f"The passive unit needs {need:.0f} s before the stretch to settle, there are {deck.lead:.0f}.")
    elif lift.mode in (ACTIVE, TENSION):
        missing = lift.winch.missing()
        if not missing:
            held = active(asked, dt, lift.winch, deck.start)
    if lift.mode == TENSION and target is None:
        missing = missing + ["the deck the load stands on"]
    if missing:
        left = left_v = own = None
    elif held is None:
        left, left_v, own = asked - middle, ask_v, A[:, 2]
    else:
        left, left_v = held.left, held.left_speed
        if lift.mode == PASSIVE:
            own = held.accel                                # from its spring
            if target is not None:
                left, left_v = left - target[:, 2] + target[q, 2].mean(), left_v - rates(target[:, 2], dt)[0]
        else:
            own = A[:, 2] - held.accel                      # the tip's, less what the rope pays out

    # the rope: hanging free and swinging, and (a load that stands on a deck) held at the place there
    series = {"t": deck.t[q], "tip": P[q], "asked": (asked - middle)[q]}
    ropes = []
    down = np.tile([0.0, 0.0, -1.0], (len(P), 1))
    if lift.rope is not None:
        s = swing(P[:, :2], dt, lift.rope)
        need = swing_lead(lift.rope)
        if deck.moves and deck.lead < need - 1.0:
            swing_why.append(f"The swing needs {need:.0f} s before the stretch to build up, there are {deck.lead:.0f}.")
        ropes.append(np.c_[s, np.full(len(s), -float(lift.rope))])
        series["swing"] = s[q]
        if target is not None:
            beside = target[:, :2] - P[:, :2]
            ropes.append(np.c_[beside - beside[q].mean(0), np.full(len(s), -float(lift.rope))])
    else:
        ropes.append(down)
    leads = [lead_angles(deck.into(r)[q], slew) for r in ropes]
    off = np.concatenate([v[0] for v in leads])
    across = np.concatenate([v[1] for v in leads])
    arm = max(radius, float(moment_arm(radius, tip[2] - foot[2], off).max()))
    series.update(off_lead=leads[0][0], side_lead=leads[0][1])

    # the weight for a moment: never less than the tip's own motion gives (the compensation may stop), and the jerk of
    # lifting off a deck that moves against the hook
    factor = pick = None
    lost = list(missing)
    if own is not None:
        factor = 1.0 + max(_peak(A[q, 2]), _peak(own[q])) / G
        series["left"] = left[q]
        against = _peak(left_v[q])
        if target is not None and against + lift.hoisting > 1e-3:
            if lift.stiffness is None:
                lost.append("the stiffness of crane and rope, for lifting off a deck that moves")
            else:
                pick = pick_up_factor(lift.load + lift.rigging + lift.hook_block, lift.stiffness, against + lift.hoisting)
                factor = max(factor, pick)
    return Numbers(slew=slew, radius=radius, rise=swing_through(P[q, 2]), speed=_peak(V[q, 2]), accel=_peak(A[q, 2]),
                   asked_speed=_peak(ask_v[q]), asked_accel=_peak(ask_a[q]), off_lead=_peak(off), side_lead=_peak(across),
                   arm=arm, left=None if left is None else swing_through(left[q]), travel=travel,
                   at_limit=0.0 if held is None else held.at_limit, factor=factor, missing=lost, pick_up=pick, why=why,
                   swing_why=swing_why, unit_why=unit_why, held=held, series=series)


def rows(deck: Deck, lift: Lift, numbers: Numbers | None = None, limits: L.Limits = L.DEFAULT_LIMITS) -> list[L.Result]:
    """The six rows C11 – C16 of a crane on a ship, in that order. ``numbers``: from ``work_out``, when it is there already."""
    n = work_out(deck, lift) if numbers is None else numbers
    follows = lift.mode in (ACTIVE, TENSION)
    first = L.chart_at_sea(lift.load, n.radius, lift.charts, lift.hs, lift.rigging, lift.hook_block, factor=n.factor,
                           daf=lift.daf, arm=n.arm, boom=lift.boom, why=(), limits=limits, **lift.config)
    lean = L.rope_lean(n.off_lead, n.side_lead, lift.off_limit, lift.side_limit, lift.rope, why=n.why + n.swing_why,
                       limits=limits)
    if follows:
        w = lift.winch
        speed = L.winch_speed(n.asked_speed, n.asked_accel, w.falls, w.speed, w.accel, lift.hoisting, why=n.why, limits=limits)
    else:
        speed = L._result("C13", "Winch speed", "–", dict(mode=lift.mode), floor=L.NOT_CHECKED, notes=n.why,
                          what=f"Compensation {MODES[lift.mode].lower()}: the winch does not follow the motion")
    u = lift.unit
    # (what stands in the way of ``left`` alone: the pick-up's stiffness belongs to C15)
    lost = lift.winch.missing() if follows else lift.unit.missing() if lift.mode == PASSIVE else []
    if lift.mode == TENSION and lift.against is None:
        lost = lost + ["the deck the load stands on"]
    left = L.left_at_hook(n.left, lift.allowed, swing_through(n.series["asked"]),
                          travel=n.travel, stroke=u.stroke, at_end=n.at_limit if lift.mode == PASSIVE else 0.0,
                          passive=lift.mode == PASSIVE, load=lift.load + lift.rigging + lift.hook_block,
                          load_range=(u.load_min, u.load_max), missing=lost, why=n.why + n.unit_why, limits=limits)
    hs_chart = any(L._finite(c.config.get("hs")) for c in lift.charts)
    weight_why = n.why + n.unit_why
    if lift.mode == PASSIVE and n.at_limit > 0:
        weight_why = weight_why + ["The passive unit runs onto its end stops: the jerk of that is not worked out."]
    weight = L.moment_weight(n.factor, lift.daf, hs_chart, missing=n.missing, why=weight_why, limits=limits)
    turns = L.swing_in_step(lift.ropes if lift.ropes is not None else lift.rope, deck.periods if deck.moves else {}, why=n.why)
    return [first, lean, speed, left, weight, turns]
