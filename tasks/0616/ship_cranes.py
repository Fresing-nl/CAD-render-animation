"""Task 0616 (study prototype, not app code): cranes on a ship's deck – no Blender.

A crane or an A-frame standing on a vessel that moves with the app's own vessel motion (``core/vessel_motion.py``):
where its tip goes, what the hook does with heave compensation **off / passive / active** (and constant tension), what
the winch has to do for it, the rope's lean in the crane's own frame (off-lead / side-lead), an invented stern A-frame
(tilt by cylinders, a winch on deck, a sheave at the top) and one load on **two cranes of the same ship** on task
0573's prototype (``tasks/0573/multi_lift.py``).

Layers, each usable alone and each with hand-checkable maths (``test_ship_cranes.py``):

1. ``Ship`` – the vessel's pose at a time, a point riding on it, the small-angle hand form;
2. heave compensation – ``follow`` (a winch with a speed and an acceleration limit and a reaction time),
   ``passive`` (a gas spring in the rope's line), ``transmissibility``, ``gas_spring``, ``taken_out``;
3. the rope in the crane's own frame – ``lead_angles``, ``moment_arm``, ``pendulum_period``, ``swing``;
4. ``DeckCrane`` – a library knuckle-boom crane (SAMPLE KB-200) on a pedestal on the ship; ``AFrame`` – the invented
   stern A-frame;
5. ``two_hooks`` – one load on two hooks that ride one ship (or one ship + the quay), played over time.

Frames and units: the ship's own frame as the app's vessel motion has it – x to the stern, y to starboard, z up, the
origin at the waterline under the middle of the hull (the motion's pivot); m, s, kg, N; angles in radians inside,
degrees in what is printed. Everything here is invented: the vessel "CV-95", the A-frame "AF-25", the loads; the two
cranes are the library's SAMPLE KB-200 (a truck knuckle-boom crane standing in for a marine one).
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
for p in (os.path.join(ROOT, "tasks", "0573"), os.path.join(ROOT, "tasks", "0572")):   # at the end: 0573 has its own
    if p not in sys.path:                                                              # experiments.py / clip.py
        sys.path.append(p)

from fresing_render.core import sea as SEA                    # noqa: E402
from fresing_render.core import vessel_motion as VM           # noqa: E402
from fresing_render.core import lifting_reeve as REEVE         # noqa: E402

G = 9.81


# =====================================================================================================================
# 1 · the ship and a point that rides on it
# =====================================================================================================================

def rot_xy(roll, pitch):
    """R = Ry(pitch) · Rx(roll), as the app's rig turns the vessel (roll about x: starboard up; pitch about y: the
    stern down). ``roll`` / ``pitch`` may be arrays: the result is (..., 3, 3)."""
    r, p = np.asarray(roll, float), np.asarray(pitch, float)
    cr, sr, cp, sp = np.cos(r), np.sin(r), np.cos(p), np.sin(p)
    R = np.empty(np.broadcast(r, p).shape + (3, 3))
    R[..., 0, 0], R[..., 0, 1], R[..., 0, 2] = cp, sp * sr, sp * cr
    R[..., 1, 0], R[..., 1, 1], R[..., 1, 2] = 0.0, cr, -sr
    R[..., 2, 0], R[..., 2, 1], R[..., 2, 2] = -sp, cp * sr, cp * cr
    return R


@dataclass
class Ship:
    """An invented vessel moving with the app's vessel motion (Calm / Rough tables of ``core/vessel_motion.py``)."""
    name: str = "CV-95 (invented construction vessel)"
    length: float = 95.0
    beam: float = 22.0
    deck: float = 5.0                  # m above the waterline
    state: str = "ROUGH"
    heading: str = "BOW"
    strength: float = 1.0
    roll_period: float = 11.0
    centre: tuple = (0.0, 0.0)         # the hull's middle in the sea's coordinates (a second vessel lies elsewhere)

    def __post_init__(self):
        st = VM.Settings(state=self.state, heading=self.heading, strength=self.strength, length=self.length,
                         beam=self.beam, roll_period=self.roll_period, centre=self.centre)
        self.motion = VM.motion(st, VM.waves_from_tuples(SEA.of_state(self.state)))

    def channels(self, t) -> tuple:
        s = self.motion.sample(np.asarray(t, float) + VM.T0)
        return s["heave"], s["roll"], s["pitch"]

    def world(self, p, t):
        """The world place of the ship point ``p`` (x, y, z) at time(s) ``t``: T(heave) · Ry(pitch) · Rx(roll) · p."""
        h, r, pi = self.channels(t)
        q = np.einsum("...ij,j->...i", rot_xy(r, pi), np.asarray(p, float))
        q[..., 2] += h
        return q

    def small(self, p, t):
        """The hand form for small angles: the rise of the point ``p`` = heave − x · pitch + y · roll."""
        h, r, pi = self.channels(t)
        return h - p[0] * pi + p[1] * r

    def terms(self, p) -> list:
        """The same hand form as a list of sines (amp, omega, phase): value = Σ amp · sin(phase − omega · t)."""
        m = self.motion
        return ([(a, w, ph) for a, w, ph in m.heave.terms] + [(-p[0] * a, w, ph) for a, w, ph in m.pitch.terms]
                + [(p[1] * a, w, ph) for a, w, ph in m.roll.terms])

    def gravity(self, t):
        """The direction "down" in the ship's own frame (unit vectors, (..., 3)): Rᵀ · (0, 0, −1)."""
        _h, r, pi = self.channels(t)
        return -rot_xy(r, pi)[..., 2, :]


def peak(v) -> float:
    v = np.asarray(v, float)
    return float(np.max(np.abs(v - v.mean())))


def rms(v) -> float:
    v = np.asarray(v, float)
    return float(np.sqrt(np.mean((v - v.mean()) ** 2)))


def mean_period(v, dt: float) -> float:
    return VM.mean_period(v, dt)


# =====================================================================================================================
# 2 · heave compensation
# =====================================================================================================================

def sine_needs(amp: float, period: float) -> tuple:
    """What following a sine of amplitude ``amp`` (m) and ``period`` (s) asks of a winch: (peak speed m/s, peak
    acceleration m/s²) = (2π a / T, 4π² a / T²)."""
    w = 2 * math.pi / period
    return amp * w, amp * w * w


def follow(u, dt: float, v_max: float = math.inf, a_max: float = math.inf, delay: float = 0.0, gain: float = 4.0):
    """A winch that tries to pay out / haul in ``u(t)`` (m of hook travel wanted, an array every ``dt`` s) with a
    speed limit ``v_max`` (m/s), an acceleration limit ``a_max`` (m/s²) and a reaction time ``delay`` (s: the motion
    sensor, the controller and the drive together – it follows where the tip was ``delay`` ago).

    Returns (y, v): what it really paid out and its speed. Inside its limits and with no delay y = u exactly (the
    wanted speed is fed forward); at a limit it lags and catches up at ``gain`` per second of the gap."""
    u = np.asarray(u, float)
    n = len(u)
    k = int(round(delay / dt))
    ud = np.concatenate([np.full(k, u[0]), u[:n - k]]) if k else u
    y, v = np.empty(n), np.empty(n)
    yc, vc = float(ud[0]), 0.0
    first = True
    for i in range(n):
        y[i] = yc
        nxt = ud[i + 1] if i + 1 < n else ud[i]
        gap = ud[i] - yc
        catch = gain * gap                      # close a gap, but never faster than it can still stop for
        if math.isfinite(a_max):
            lim = math.sqrt(2 * a_max * abs(gap))
            catch = min(max(catch, -lim), lim)
        want = (nxt - ud[i]) / dt + catch
        want = min(max(want, -v_max), v_max)
        if first:                               # it starts in step with the motion (running already)
            vc, first = want, False
        else:
            vc += min(max(want - vc, -a_max * dt), a_max * dt)
        v[i] = vc
        yc += vc * dt
    return y, v


def ahc(z_tip, dt: float, line_speed: float, line_accel: float, delay: float = 0.0, falls: int = 1,
        drum_radius: float = 0.6) -> dict:
    """Active heave compensation at the winch: the hook is to stay at one height while the tip rises and falls by
    ``z_tip``. The rope the winch moves is ``falls`` × the hook's travel (``lifting_reeve.payout``), so the hook can go
    at most ``line_speed / falls``.

    Returns: ``hook`` (what is left of the motion at the hook), ``paid`` (hook travel paid out, + = out), ``line``
    (rope over the drum, m), ``speed`` (rope speed at the drum, m/s), ``drum`` (the drum's turn, degrees),
    ``taken_out`` (0 … 1), ``at_limit`` (share of the time at the speed limit)."""
    z = np.asarray(z_tip, float)
    u = z - z.mean()
    y, v = follow(u, dt, line_speed / falls, line_accel / falls, delay)
    hook = u - y
    line = np.array([REEVE.payout(falls, float(d)) for d in (y[0], y[-1])])   # the app's own rule, at the ends
    assert abs(line[1] - falls * y[-1]) < 1e-9
    speed = v * falls
    return {"hook": hook, "paid": y, "line": y * falls, "speed": speed,
            "drum": np.degrees(y * falls / drum_radius), "taken_out": taken_out(u, hook),
            "at_limit": float(np.mean(np.abs(speed) >= line_speed * (1 - 1e-9))) if math.isfinite(line_speed) else 0.0}


def taken_out(tip, hook) -> float:
    """The share of the tip's motion that does not reach the hook: 1 − rms(hook) / rms(tip)."""
    a = rms(tip)
    return 1.0 - rms(hook) / a if a > 1e-12 else 1.0


def gas_spring(pressure: float, area: float, volume: float, n: float = 1.4) -> float:
    """The stiffness (N/m) of a gas spring: a piston of ``area`` (m²) on ``volume`` (m³) of gas at ``pressure`` (Pa),
    polytropic exponent ``n`` (1.4 for quick strokes of nitrogen, 1.0 for slow ones): k = n · p · A² / V."""
    return n * pressure * area * area / volume


def gas_period(mass: float, pressure: float, volume: float, n: float = 1.4) -> float:
    """The natural period (s) of a load of ``mass`` hanging on a gas spring that carries it (p · A = m · g):
    k = n · m · g · A / V, so T = 2π · sqrt(V / (A · n · g)) – it depends only on the gas column's length V / A."""
    area = mass * G / pressure
    return 2 * math.pi * math.sqrt(mass / gas_spring(pressure, area, volume, n))


def gas_volume(mass: float, pressure: float, period: float, n: float = 1.4) -> float:
    """The gas volume (m³) a passive compensator needs for a natural period: V = A · n · g · (T / 2π)²."""
    return mass * G / pressure * n * G * (period / (2 * math.pi)) ** 2


def transmissibility(r: float, zeta: float) -> float:
    """How much of the tip's motion reaches a load on a spring + damper, at r = wave frequency / natural frequency:
    sqrt((1 + (2ζr)²) / ((1 − r²)² + (2ζr)²)). 1 at r = 0, a peak near r = 1, below 1 only above r = √2."""
    a = (2 * zeta * r) ** 2
    return math.sqrt((1 + a) / ((1 - r * r) ** 2 + a))


def passive(z_tip, dt: float, period: float, zeta: float = 0.15, stroke: float = math.inf) -> dict:
    """Passive heave compensation: the load hangs on a gas spring + damper in the rope's line (natural ``period`` s,
    damping ``zeta`` of critical) under a tip that moves by ``z_tip``. ``stroke``: the unit's whole travel (m); at an
    end it is solid (the load goes with the tip again).

    Returns: ``hook`` (the load's motion about its mean), ``travel`` (the unit's travel about its middle),
    ``taken_out``, ``at_end`` (share of the time on an end stop)."""
    z = np.asarray(z_tip, float)
    u = z - z.mean()
    du = np.gradient(u, dt)
    wn = 2 * math.pi / period
    n = len(u)
    x, v = float(u[0]), float(du[0])
    hook, hits = np.empty(n), 0
    half = stroke / 2
    for i in range(n):
        if abs(x - u[i]) > half:                                   # on an end stop: solid, it goes with the tip
            x = u[i] + math.copysign(half, x - u[i])
            v = float(du[i])
            hits += 1
        hook[i] = x
        for _ in range(4):                                         # 4 small steps a sample (symplectic Euler)
            a = -wn * wn * (x - u[i]) - 2 * zeta * wn * (v - du[i])
            v += a * dt / 4
            x += v * dt / 4
    return {"hook": hook - hook.mean(), "travel": hook - u, "taken_out": taken_out(u, hook - hook.mean()),
            "at_end": hits / n}


def rope_period(mass: float, ea: float, length: float, added: float = 0.0) -> float:
    """The period (s) at which a load bounces on its rope: T = 2π · sqrt((M + added mass) · L / EA)."""
    return 2 * math.pi * math.sqrt((mass + added) * length / ea)


# =====================================================================================================================
# 3 · the rope in the crane's own frame: off-lead, side-lead, the lever arm, the swing
# =====================================================================================================================

def lead_angles(down, slew_deg: float) -> tuple:
    """Off-lead and side-lead (degrees) of a rope that hangs plumb in the world, seen by a crane whose own "up" is the
    ship's: ``down`` = the direction down in the ship's frame (``Ship.gravity``), ``slew_deg`` = where the boom
    points in the ship's frame (0 = to the stern, 90 = to starboard).

    Off-lead: the rope leans **in the boom's plane** (+ = away from the crane: the load pulls the boom out);
    side-lead: it leans **across the boom's plane** (+ = to the left of the boom seen from the crane)."""
    d = np.asarray(down, float)
    s = math.radians(slew_deg)
    out = d[..., 0] * math.cos(s) + d[..., 1] * math.sin(s)
    side = -d[..., 0] * math.sin(s) + d[..., 1] * math.cos(s)
    return np.degrees(np.arctan2(out, -d[..., 2])), np.degrees(np.arctan2(side, -d[..., 2]))


def moment_arm(radius: float, tip_height: float, off_lead_deg: float) -> float:
    """The lever arm (m) of a plumb load about the slew bearing when the crane leans ``off_lead_deg`` towards the
    load: radius · cos(a) + tip height above the bearing · sin(a). On even keel it is the radius."""
    a = math.radians(off_lead_deg)
    return radius * math.cos(a) + tip_height * math.sin(a)


def pendulum_period(rope: float) -> float:
    """The swing period (s) of a load on ``rope`` m in air: T = 2π · sqrt(L / g)."""
    return 2 * math.pi * math.sqrt(rope / G)


def pendulum_length(period: float) -> float:
    """The rope length (m) that swings at ``period`` s: L = g · (T / 2π)²."""
    return G * (period / (2 * math.pi)) ** 2


def swing(tip, dt: float, rope: float, zeta: float = 0.02) -> np.ndarray:
    """A load on a rope of ``rope`` m in air under a tip that moves sideways by ``tip`` (m, one direction): its place
    relative to under the tip (small swings): x'' = −(g / L) x − 2 ζ ω x' − tip''. Lightly damped (``zeta``)."""
    u = np.asarray(tip, float)
    acc = np.gradient(np.gradient(u, dt), dt)
    w = math.sqrt(G / rope)
    x = v = 0.0
    out = np.empty(len(u))
    for i in range(len(u)):
        out[i] = x
        for _ in range(4):
            a = -w * w * x - 2 * zeta * w * v - acc[i]
            v += a * dt / 4
            x += v * dt / 4
    return out


# =====================================================================================================================
# 4 · an invented stern A-frame, and a library crane on a pedestal
# =====================================================================================================================

@dataclass
class AFrame:
    """AF-25 (invented): two legs on hinges across the stern, tilted by two cylinders; a sheave at the top beam; its
    winch stands on deck. All in the ship's x–z plane (x to the stern), m. ``tilt``: degrees from upright, + = over the
    stern (outboard), − = over the deck (inboard)."""
    hinge: tuple = (46.5, 5.0)             # x, z of the legs' hinge line (1 m inside the stern at x = 47.5)
    leg: float = 10.0                      # hinge to the sheave's axle
    cyl_base: tuple = (41.0, 5.4)          # the cylinders' pins on deck
    cyl_on_leg: float = 4.5                # the rod pins on the legs, from the hinge
    winch: tuple = (30.0, 6.2)             # where the rope leaves the drum
    limits: tuple = (-20.0, 45.0)          # tilt
    bore: float = 0.14                     # m, each of the two cylinders
    rod: float = 0.09
    pressure: float = 210e5                # Pa
    stern: float = 47.5
    swl: float = 25_000.0                  # kg at the sheave, on paper (static)

    def sheave(self, tilt: float) -> np.ndarray:
        a = math.radians(tilt)
        return np.array([self.hinge[0] + self.leg * math.sin(a), self.hinge[1] + self.leg * math.cos(a)])

    def rod_pin(self, tilt: float) -> np.ndarray:
        a = math.radians(tilt)
        return np.array([self.hinge[0] + self.cyl_on_leg * math.sin(a), self.hinge[1] + self.cyl_on_leg * math.cos(a)])

    def outreach(self, tilt: float) -> float:
        """How far the rope hangs behind the stern (m; negative = over the deck)."""
        return float(self.sheave(tilt)[0] - self.stern)

    def cyl_length(self, tilt: float) -> float:
        return float(np.hypot(*(self.rod_pin(tilt) - np.asarray(self.cyl_base))))

    def tilt_for(self, length: float) -> float:
        """The tilt (degrees) at a cylinder length – the law of cosines the other way round."""
        b = np.asarray(self.cyl_base) - np.asarray(self.hinge)
        c = float(np.hypot(*b))
        cosg = (c * c + self.cyl_on_leg ** 2 - length ** 2) / (2 * c * self.cyl_on_leg)
        gam = math.acos(min(1.0, max(-1.0, cosg)))                # angle at the hinge between the base pin and the leg
        base_dir = math.atan2(b[0], b[1])                         # measured like the tilt: from up towards the stern
        return math.degrees(base_dir + gam)

    def rope_to_sheave(self, tilt: float) -> float:
        """The rope between the winch and the sheave (m): it changes when the frame tilts, so the hook moves unless
        the winch pays out."""
        return float(np.hypot(*(self.sheave(tilt) - np.asarray(self.winch))))

    def hook_drop(self, tilt_from: float, tilt_to: float) -> float:
        """How far the hook goes DOWN (m, in the ship's frame) when the frame tilts with the winch standing still:
        the sheave's fall plus the rope the tilt gives back."""
        s0, s1 = self.sheave(tilt_from), self.sheave(tilt_to)
        return float((s0[1] - s1[1]) - (self.rope_to_sheave(tilt_to) - self.rope_to_sheave(tilt_from)))

    def cyl_force(self, tilt: float, load_kg: float, down=(0.0, -1.0)) -> float:
        """The force (N, + = pushing) in EACH of the two cylinders that holds the frame with ``load_kg`` on the rope
        (one fall; the rope's pull is the same on both sides of the sheave): moments about the hinge of the rope's two
        pulls at the sheave = the moment of the cylinders. ``down``: the direction the load hangs in (x, z) – plumb
        on even keel, leaning when the ship pitches."""
        T = load_kg * G
        S, H = self.sheave(tilt), np.asarray(self.hinge)
        d = np.asarray(down, float)
        d = d / np.hypot(*d)
        w = np.asarray(self.winch) - S
        w = w / np.hypot(*w)
        F = T * (d + w)                                             # the two pulls on the sheave
        r = S - H
        M = r[1] * F[0] - r[0] * F[1]                               # moment turning the frame towards the stern (+)
        P, B = self.rod_pin(tilt), np.asarray(self.cyl_base)
        c = (P - B) / np.hypot(*(P - B))                            # a pushing cylinder pushes the leg along c
        rp = P - H
        arm = rp[1] * c[0] - rp[0] * c[1]
        return float(-M / arm / 2)

    def cyl_capacity(self) -> tuple:
        """(push, pull) of one cylinder, N: pressure × the piston's area / the ring's area."""
        full = math.pi * self.bore ** 2 / 4
        ring = full - math.pi * self.rod ** 2 / 4
        return self.pressure * full, self.pressure * ring

    def swl_at(self, tilt: float, down=(0.0, -1.0)) -> float:
        """The load (kg) at which the cylinders reach their push or pull at this tilt (never above the paper SWL)."""
        f = self.cyl_force(tilt, 1000.0, down)
        push, pull = self.cyl_capacity()
        cap = push if f > 0 else pull
        return self.swl if abs(f) < 1e-9 else min(self.swl, 1000.0 * cap / abs(f))

    def tip(self, tilt: float) -> tuple:
        s = self.sheave(tilt)
        return (float(s[0]), 0.0, float(s[1]))


@dataclass
class DeckCrane:
    """A library knuckle-boom crane (SAMPLE, a truck crane standing in for a marine one) on a pedestal: its model's
    ground at ``foot`` (ship x, y, z), its model +x turned ``heading`` degrees from the ship's +x (90 = to starboard)."""
    key: str = "Crane 1"
    item: str = "KB-200"
    foot: tuple = (18.0, 8.0, 7.0)
    heading: float = 90.0

    def __post_init__(self):
        import multi_lift as M                                  # task 0573's prototype (the app's lifting core)
        self.M = M
        self.crane = M.Crane(self.key, self.item, (0.0, 0.0))
        h = math.radians(self.heading)
        self.R = np.array([[math.cos(h), -math.sin(h), 0.0], [math.sin(h), math.cos(h), 0.0], [0.0, 0.0, 1.0]])
        self.t = np.asarray(self.foot, float)
        self.values = dict(self.crane.start)

    def to_ship(self, q_model_m):
        return self.R @ np.asarray(q_model_m, float) + self.t

    def reach(self, target_ship, load_kg: float = 0.0):
        """Put the boom head over ``target_ship`` (x, y) – the hook asked 1 m under the head; the rope below is ours
        (a marine crane has hundreds of metres on its drum, the truck crane's file 23 m)."""
        c = self.crane
        head0 = c.boom(self.values)[1]
        want = np.array([target_ship[0], target_ship[1], self.t[2] + head0[2] - 1.5])
        local = self.R.T @ (want - self.t)
        self.values = c.hook_to(local, self.values, load_kg=load_kg)
        return self.values

    def head(self) -> np.ndarray:
        """The boom head (where the rope leaves the crane) in the ship's frame."""
        return self.to_ship(self.crane.boom(self.values)[1])

    def boom_foot(self) -> np.ndarray:
        return self.to_ship(self.crane.boom(self.values)[0])

    def slew_deg(self) -> float:
        """Where the boom points in the ship's frame (0 = stern, 90 = starboard)."""
        d = self.head() - self.t
        return math.degrees(math.atan2(d[1], d[0]))

    def radius(self) -> float:
        d = self.head() - self.t
        return float(math.hypot(d[0], d[1]))

    def use(self, share_kg: float) -> float:
        """Crane use (C1) with its share of the load – the app's own check (0348's ``Checks.at``)."""
        rows = self.crane.rows(self.values, share_kg)
        return float(next(r for r in rows if r.id == "C1").use or 0.0)


# =====================================================================================================================
# 5 · one load on two hooks that ride one ship (or one on the ship, one on the quay)
# =====================================================================================================================

@dataclass
class Spool:
    """Spool S-16 (invented): a 16 m pipe spool, 12 t, a lug near each end on top."""
    mass: float = 12_000.0
    lugs: float = 14.0                 # m between the two lugs
    above: float = 0.8                 # the lugs above the centre of gravity (m)
    rope: float = 6.0                  # each hook's sling (m)

    def body(self):
        """(cog, lug a, lug b) as (along, up) in the load."""
        return (0.0, 0.0), (-self.lugs / 2, self.above), (self.lugs / 2, self.above)


def share_shift(above: float, lugs: float, tilt_deg: float) -> float:
    """Hand form: two plumb ropes, the lugs ``lugs`` apart and ``above`` the centre of gravity, the load turned by
    ``tilt_deg`` with the hook line – the centre of gravity swings towards the HIGHER hook, whose share grows by
    (above / lugs) · tan(tilt) of the weight (lugs under the centre of gravity: the lower hook's)."""
    return above / lugs * math.tan(math.radians(tilt_deg))


def two_hooks(spool: Spool, ha, hb, planar_hang) -> dict:
    """The spool on two hooks at world points ``ha`` / ``hb`` (3-D): hung in the vertical plane through both (task
    0573's ``planar_hang``). Returns the shares (kg, vertical), the rope angles and the load's tilt."""
    ha, hb = np.asarray(ha, float), np.asarray(hb, float)
    d = hb - ha
    s = math.hypot(d[0], d[1])
    cog, pa, pb = spool.body()
    th, _t, Ta, Tb, aa, ab = planar_hang(spool.mass, cog, pa, spool.rope, (0.0, ha[2]), pb, spool.rope, (s, hb[2]),
                                         math.degrees(math.atan2(d[2], s)), span=20.0, n=161)
    return {"share": (Ta * math.cos(math.radians(aa)), Tb * math.cos(math.radians(ab))), "angle": (aa, ab), "tilt": th,
            "tension": (Ta, Tb)}


def vertical_factor(z, dt: float) -> float:
    """1 + the largest upward acceleration of a point / g – what the ship's own motion adds to a load it carries
    rigidly (no rope stretch, no snatch: the least a dynamic factor can be)."""
    acc = np.gradient(np.gradient(np.asarray(z, float), dt), dt)
    return 1.0 + float(np.max(np.abs(acc[5:-5]))) / G
