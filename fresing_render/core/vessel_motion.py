"""Vessel motion at sea (task 0085): heave, pitch and roll of a vessel from the waves of the sea (no Blender).

The visible sea is a sum of travelling sine waves (``blender/surroundings.py``): each wave has an amplitude ``a``
(m), a direction (dx, dy), a wave number ``k`` (2π / wavelength) and a phase; its height at a point of the sea is

    a * sin(k * (dx * x + dy * y) + phase - omega * t),   omega = sqrt(g * k)  (deep water)

The vessel lies along x (the stern at +x, the bow at -x, as on the Vessel deck) and feels each wave the way a hull
of length L and beam B does (``excitation``):

* **heave** = the wave's height averaged over the hull's rectangle: a sinc factor along and across, so a wave much
  shorter than the vessel averages out (a 124 m vessel ignores 13 m ripples) and a long swell lifts it whole;
* **pitch** = the slope of the best-fitting plane along the hull, **roll** = the same across it; the vessel lies on
  that plane (bow up when the sea rises towards the bow).

Heave and pitch follow the averaged sea directly (the vessel rises when a crest passes under it). Roll is a lightly
damped oscillator with its own natural period (default 11 s): waves near that period rock the vessel much more, so
roll dominates in a beam sea, as on a real vessel. Every channel stays a sum of sines of the sea's own waves, with
the sea's own phases, so the Blender side can play it with built-in sine modifiers (no Python: works with scripts
off and in the render queue).

The sea's own waves (13–55 m at Calm, periods 3–6 s) are too short to move a ship: with vessel motion on, the sea
gets a **long, low swell** (``swell``): eight waves of 6–15 s from the heading's side, spread up to ±70°
(the mix was tuned so the table below holds for a 64 m and a 124 m hull). Without vessel
motion nothing is added, so a project without it looks exactly as before.

**Sea states.** CALM and ROUGH have tables; the sea state WIND (task 0109: the sea follows the wind of Weather & time)
takes its numbers between them by its Beaufort force (``level``: Beaufort 3 = Calm, 6 = Rough, held at the ends).
Since task 0109 the sea's own waves come from a wind-wave spectrum (``core/sea.py``); at Calm and Rough they run
along the vessel from the bow.

**Sizes.** A sea state's numbers (``TARGETS``, peak over ten minutes, at the reference heading Bow quarter) hold for
every vessel: the raw motion of *this* vessel at the reference heading is worked out and each channel is scaled to
the state's number (``scales``). The heading then decides how the motion is shared: a beam sea rolls more, a head sea
pitches more. Calm follows the cable-lay reference study (0083, section 9): roll ±1–1.5° at 10–12 s, pitch
±0.3–0.6° at 6–8 s, heave ±0.2–0.4 m at 7–9 s. Rough is about three times that: roll ±4°, pitch ±1.5°, heave ±1.2 m
(a sea near the working limit of a motion-compensated vessel, Hs about 3.5 m). ``Strength`` scales it all (0–200 %).
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import numpy as np

from . import units_text as ut

G = 9.81
T0 = 10.0                        # s added to the time the Blender driver gives (never a small number)

# heading of the vessel to the waves: (label, direction the swell travels in, degrees from +x, description)
# the bow points to -x, the starboard side to +y; "from the starboard bow" travels towards +x and -y
HEADINGS = {
    "HEAD": ("Head sea", 0.0, "The waves come straight at the bow: the vessel pitches, hardly rolls"),
    "BOW": ("Bow quarter", -45.0, "The waves come in at 45° on the bow: pitch and roll together (the usual "
                                  "working heading)"),
    "BEAM": ("Beam sea", -90.0, "The waves come from the side: the vessel rolls the most"),
    "STERN": ("Stern quarter", -135.0, "The waves come in at 45° on the stern: roll and some pitch"),
    "FOLLOWING": ("Following sea", 180.0, "The waves come from behind: the vessel pitches gently, hardly rolls"),
}
REFERENCE_HEADING = "BOW"

# peak over ten minutes at the reference heading, for every vessel size: degrees, degrees, metres
TARGETS = {
    "CALM": dict(roll=1.25, pitch=0.45, heave=0.30),
    "ROUGH": dict(roll=4.0, pitch=1.5, heave=1.2),
}
# what the motion is checked against (tests, PC check): peak over 120 s and the mean period (zero up-crossings)
TABLE = {
    "CALM": dict(roll=(1.0, 1.5), pitch=(0.3, 0.6), heave=(0.2, 0.4),
                 roll_s=(10.0, 12.0), pitch_s=(6.0, 8.0), heave_s=(7.0, 9.0)),
    "ROUGH": dict(roll=(3.0, 4.2), pitch=(1.0, 1.6), heave=(0.8, 1.3),
                  roll_s=(10.0, 12.0), pitch_s=(6.0, 8.0), heave_s=(7.0, 9.0)),
}
REFERENCE_SIZE = (124.0, 28.0)   # m: the cable-lay vessel of the reference study
MIN_LENGTH, MIN_BEAM = 20.0, 8.0

# the swell added to the sea when vessel motion is on: periods (s), share of the height, spread of the direction
SWELL_PERIODS = (6.3, 7.0, 7.8, 8.7, 9.7, 10.9, 12.4, 14.5)
SWELL_SHARE = (0.06, 1.29, 2.0, 0.30, 0.24, 0.52, 0.10, 0.55)
SWELL_SPREAD = (-50.0, 69.0, -23.0, 51.0, -27.0, -1.0, 25.0, -34.0)   # degrees from the heading's direction
SWELL_HEIGHT = {"CALM": 0.30, "ROUGH": 1.2}       # m: about the largest swell crest above the mean
ROLL_DAMPING = 0.03              # share of critical damping: a lightly damped roll
PITCH_PERIOD, PITCH_DAMPING = 6.5, 0.25   # pitch: a well damped oscillator (a 60-130 m hull)
WINDOW = 600.0                   # s: the peak a sea state's number stands for
SMALL = 0.004                    # a wave whose share of a channel is below this is left out


@dataclass(frozen=True)
class Wave:
    amp: float                   # m
    dx: float
    dy: float
    k: float                     # 1/m
    phase: float                 # rad

    @property
    def omega(self) -> float:
        return math.sqrt(G * self.k)

    @property
    def period(self) -> float:
        return 2 * math.pi / self.omega

    def as_tuple(self) -> tuple:
        return (self.amp, self.dx, self.dy, self.k, self.phase)


@dataclass
class Channel:
    """value(t) = base + sum(amp * sin(phase - omega * t))"""
    base: float = 0.0
    terms: list = field(default_factory=list)      # (amp, omega, phase)

    def value(self, t):
        t = np.asarray(t, float)
        v = np.full(t.shape, self.base, float)
        for a, w, p in self.terms:
            v += a * np.sin(p - w * t)
        return v

    def scaled(self, f: float, base: float | None = None) -> "Channel":
        return Channel(self.base if base is None else base, [(a * f, w, p) for a, w, p in self.terms])

    def trimmed(self, small: float = SMALL) -> "Channel":
        """Leave out waves whose share is too small to see (fewer modifiers in Blender)."""
        total = sum(abs(a) for a, _w, _p in self.terms)
        if total <= 0:
            return Channel(self.base, [])
        return Channel(self.base, [t for t in self.terms if abs(t[0]) >= small * total])


@dataclass
class Motion:
    """Heave (m), roll (rad, about x: starboard up) and pitch (rad, about y: the stern down) over time."""
    heave: Channel
    roll: Channel
    pitch: Channel

    def sample(self, t) -> dict:
        return {"heave": self.heave.value(t), "roll": self.roll.value(t), "pitch": self.pitch.value(t)}


def level(state: str, bft: float | None = None) -> float:
    """0 = Calm, 1 = Rough; the sea state WIND lies between by its Beaufort force (3 -> 0, 6 -> 1, held outside)."""
    if state == "WIND" and bft is not None:
        return min(max((float(bft) - 3.0) / 3.0, 0.0), 1.0)
    return 1.0 if state == "ROUGH" else 0.0


def targets(state: str, bft: float | None = None) -> dict:
    """The peaks the vessel moves with (``TARGETS``; WIND between Calm and Rough)."""
    if state in TARGETS:
        return TARGETS[state]
    f = level(state, bft)
    return {k: TARGETS["CALM"][k] + (TARGETS["ROUGH"][k] - TARGETS["CALM"][k]) * f for k in TARGETS["CALM"]}


def swell_height(state: str, bft: float | None = None) -> float:
    if state in SWELL_HEIGHT:
        return SWELL_HEIGHT[state]
    f = level(state, bft)
    return SWELL_HEIGHT["CALM"] + (SWELL_HEIGHT["ROUGH"] - SWELL_HEIGHT["CALM"]) * f


def waves_from_tuples(rows) -> list[Wave]:
    return [Wave(*map(float, r)) for r in rows]


def swell(state: str, heading: str, bft: float | None = None, bow_az: float = 180.0) -> list[Wave]:
    """The long, low swell that moves the vessel (added to the sea only when vessel motion is on). ``bow_az``: the
    scene azimuth the bow points to (task 0125; the table holds for the bow at -x, 180): the heading turns with it."""
    head = math.radians(HEADINGS.get(heading, HEADINGS[REFERENCE_HEADING])[1] + float(bow_az) - 180.0)
    rng = random.Random(85)
    share = np.array(SWELL_SHARE, float)
    amps = swell_height(state, bft) * share / share.sum() * 2.2
    out = []
    for T, a, spread in zip(SWELL_PERIODS, amps, SWELL_SPREAD):
        w = 2 * math.pi / T
        k = w * w / G
        ang = head + math.radians(spread)
        out.append(Wave(float(a), math.cos(ang), math.sin(ang), k, rng.uniform(0, 2 * math.pi)))
    return out


def _sinc(x):
    x = np.asarray(x, float)
    return np.where(np.abs(x) < 1e-6, 1.0 - x * x / 6.0, np.sin(x) / np.where(np.abs(x) < 1e-6, 1.0, x))


def _slope_fit(u):
    """Slope of the least-squares line through sin(u x / l) on -l … l, as a share of the slope at 0 (1 for u = 0)."""
    u = np.asarray(u, float)
    small = np.abs(u) < 1e-3
    us = np.where(small, 1.0, u)
    return np.where(small, 1.0 - u * u / 10.0, 3.0 * (np.sin(us) - us * np.cos(us)) / us ** 3)


def oscillator(omega: float, period: float, damping: float) -> tuple[float, float]:
    """Gain and phase lag (rad, >= 0) of a damped oscillator with natural ``period`` driven at ``omega``."""
    r = omega * period / (2 * math.pi)
    re, im = 1.0 - r * r, 2.0 * damping * r
    return 1.0 / math.hypot(re, im), math.atan2(im, re)


def raw(waves: list[Wave], length: float, beam: float, centre=(0.0, 0.0), roll_period: float = 11.0) -> Motion:
    """The vessel's motion from the waves, before a sea state's scale. ``centre`` = the hull's middle in the sea's
    own coordinates (x, y), so the phases match what the sea shows there."""
    L, B = max(length, 1.0) / 2, max(beam, 0.5) / 2
    heave, roll, pitch = Channel(), Channel(), Channel()
    cx, cy = centre
    for wv in waves:
        kx, ky = wv.k * wv.dx, wv.k * wv.dy
        phi = kx * cx + ky * cy + wv.phase
        w = wv.omega
        sx, sy = float(_sinc(kx * L)), float(_sinc(ky * B))
        heave.terms.append((wv.amp * sx * sy, w, phi))
        # slopes are cos(phi - w t) = sin(phi + pi/2 - w t)
        slope_x = wv.amp * kx * float(_slope_fit(kx * L)) * sy
        slope_y = wv.amp * ky * float(_slope_fit(ky * B)) * sx
        gain_p, lag_p = oscillator(w, PITCH_PERIOD, PITCH_DAMPING)
        pitch.terms.append((-slope_x * gain_p, w, phi + math.pi / 2 + lag_p))   # sea higher at the stern: it rises
        gain, lag = oscillator(w, roll_period, ROLL_DAMPING)
        roll.terms.append((slope_y * gain, w, phi + math.pi / 2 + lag))
    return Motion(heave, roll, pitch)


def peak(values) -> float:
    v = np.asarray(values, float)
    return float(np.max(np.abs(v - v.mean()))) if v.size else 0.0


def mean_period(values, dt: float) -> float:
    """Mean period from the zero up-crossings (s); 0 when it never crosses."""
    v = np.asarray(values, float)
    v = v - v.mean()
    ups = np.nonzero((v[:-1] < 0) & (v[1:] >= 0))[0]
    if len(ups) < 2:
        return 0.0
    return float((ups[-1] - ups[0]) * dt / (len(ups) - 1))


def measure(motion: Motion, seconds: float = 120.0, dt: float = 0.04, start: float = 0.0) -> dict:
    """Peaks (roll and pitch in degrees, heave in m) and mean periods (s) over ``seconds``."""
    t = start + np.arange(0.0, seconds, dt)
    s = motion.sample(t)
    return {"roll": math.degrees(peak(s["roll"])), "pitch": math.degrees(peak(s["pitch"])), "heave": peak(s["heave"]),
            "roll_s": mean_period(s["roll"], dt), "pitch_s": mean_period(s["pitch"], dt),
            "heave_s": mean_period(s["heave"], dt)}


def scales(state: str, sea_waves: list[Wave], length: float, beam: float, roll_period: float = 11.0,
           bft: float | None = None, bow_az: float = 180.0) -> dict:
    """Factor per channel so that this vessel at the reference heading moves as the state's numbers say."""
    target = targets(state, bft)
    ref = raw(sea_waves + swell(state, REFERENCE_HEADING, bft, bow_az), length, beam, (0.0, 0.0), roll_period)
    m = measure(ref, WINDOW, 0.05)
    return {ch: (target[ch] / m[ch] if m[ch] > 1e-9 else 0.0) for ch in ("roll", "pitch", "heave")}


@dataclass
class Settings:
    state: str = "CALM"
    heading: str = REFERENCE_HEADING
    strength: float = 1.0        # 0 … 2
    length: float = REFERENCE_SIZE[0]
    beam: float = REFERENCE_SIZE[1]
    roll_period: float = 11.0
    centre: tuple = (0.0, 0.0)   # the hull's middle in the sea's coordinates
    bft: float | None = None     # the wind's Beaufort force (sea state WIND only)
    bow_az: float = 180.0        # scene azimuth of the bow (task 0125: 180 = -x as the table, 0 = +x)
    sea: str = ""                # task 0403: ``core.sea.motion_key`` of an ocean type's Spec; '' = Custom (the tables)


def motion(st: Settings, sea_waves: list[Wave]) -> Motion:
    """The vessel's motion in a sea state: the sea's own waves + the swell, scaled to the state's numbers."""
    length, beam = max(st.length, MIN_LENGTH), max(st.beam, MIN_BEAM)
    f = scales(st.state, sea_waves, length, beam, st.roll_period, st.bft, st.bow_az)
    m = raw(sea_waves + swell(st.state, st.heading, st.bft, st.bow_az), length, beam, st.centre, st.roll_period)
    k = max(0.0, float(st.strength))
    return Motion(m.heave.scaled(f["heave"] * k).trimmed(), m.roll.scaled(f["roll"] * k).trimmed(),
                  m.pitch.scaled(f["pitch"] * k).trimmed())


# ---- task 0403: the vessel on an ocean type's sea (a Spec, task 0401) ------------------------------------------------
#
# A Spec's sea is its own rows (amp, dx, dy, k, phase, omega): omega per row (depth, the current's Doppler), the type's
# swells among them. Nothing is added and nothing is scaled to a table: ``raw`` is already a linear response (heave =
# the sea averaged over the hull, pitch / roll = the best-fit plane's slopes through damped oscillators), and one set
# of hull gains (``SPEC_GAINS``) gives today's two tables back on the 124 m reference hull (prep 0403). Roll damping
# grows with the roll (``ROLL_GROWTH``: zeta = ROLL_DAMPING + ROLL_GROWTH x the roll's 2-sigma in rad, the equivalent
# linear damping of bilge keels and eddies), so a storm's beam sea rolls ~17°, not 34°.
#
# **The hull's size** (owner, 11 Dec 2026: "depending on vessel size, if it's a large ship or a small boat"): besides
# the averaging over the hull (a long hull ignores short waves), a small hull rocks quicker – its natural roll period
# goes with the square root of its beam (the Roll period setting is for a work vessel of the reference beam, 28 m; a
# 3.5 m wide boat rolls in ~3.9 s), its pitch period with the square root of its length below 60 m
# (``natural_periods``). So in a harbour a 124 m ship lies still (~0.01°) while a 10 m boat rolls ~1° in the waves
# that come into the basin. Custom (Calm / Rough / From the wind) keeps ``motion`` and its tables.

ROLL_GROWTH = 1.0
# roll and pitch: prep 0403's calibration (Rough + its swell, 124 m, Bow quarter, to its table: ``spec_gains``); heave
# 1.0: the hull rides the drawn water (the brief: within 10 % rms of the drawn sea averaged over the waterline – with
# the table's 0.892 it was 12–13 % off; the tables still hold: Rough 1.34 m, Calm 0.31 m)
SPEC_GAINS = dict(roll=0.727, pitch=0.473, heave=1.0)
SPEC_MIN = (5.0, 2.0)            # m: the smallest hull on a Spec (the panel's own limits)
PITCH_FROM = 60.0                # m: hulls this long and longer pitch with PITCH_PERIOD


def natural_periods(length: float, beam: float, roll_period: float = 11.0) -> tuple[float, float]:
    """(roll, pitch) natural periods (s) of a hull on a Spec: the roll period as set for a hull of the reference beam
    or wider, quicker by sqrt(beam / 28 m) for a narrower one; the pitch period quicker by sqrt(length / 60 m) below
    60 m."""
    roll = float(roll_period) * min(1.0, math.sqrt(max(beam, 0.1) / REFERENCE_SIZE[1]))
    pitch = PITCH_PERIOD * min(1.0, math.sqrt(max(length, 0.1) / PITCH_FROM))
    return roll, pitch


def raw_rows(rows, length: float, beam: float, centre=(0.0, 0.0), roll_period: float = 11.0,
             roll_damping: float = ROLL_DAMPING, pitch_period: float = PITCH_PERIOD) -> Motion:
    """``raw`` for a Spec's rows: each row's own omega (the frequency seen at the hull; 5-number rows: deep water)."""
    L, B = max(length, 1.0) / 2, max(beam, 0.5) / 2
    heave, roll, pitch = Channel(), Channel(), Channel()
    cx, cy = centre
    for r in rows:
        amp, dx, dy, k, ph = (float(v) for v in r[:5])
        w = float(r[5]) if len(r) > 5 else math.sqrt(G * k)
        if w <= 1e-9 or amp == 0.0:
            continue
        kx, ky = k * dx, k * dy
        phi = kx * cx + ky * cy + ph
        sx, sy = float(_sinc(kx * L)), float(_sinc(ky * B))
        heave.terms.append((amp * sx * sy, w, phi))
        slope_x = amp * kx * float(_slope_fit(kx * L)) * sy
        slope_y = amp * ky * float(_slope_fit(ky * B)) * sx
        gain_p, lag_p = oscillator(w, pitch_period, PITCH_DAMPING)
        pitch.terms.append((-slope_x * gain_p, w, phi + math.pi / 2 + lag_p))
        gain, lag = oscillator(w, roll_period, roll_damping)
        roll.terms.append((slope_y * gain, w, phi + math.pi / 2 + lag))
    return Motion(heave, roll, pitch)


def two_sigma(ch: Channel) -> float:
    """2 x the standard deviation of a channel (its terms' phases are independent)."""
    return 2.0 * math.sqrt(sum(a * a for a, _w, _p in ch.terms) / 2.0)


def set_down(rows, lam: float) -> float:
    """The drawn sea's mean level (m) where the crest push ``lam`` sharpens the crests: -lam x sum(k a^2) / 2 (a pushed
    surface stands that much lower on average; the North Sea type 4 cm, Storm 22 cm, measured the same)."""
    if not lam:
        return 0.0
    return -float(lam) * sum(float(r[3]) * float(r[0]) ** 2 for r in rows) / 2.0


def spec_motion(rows, length: float, beam: float, centre=(0.0, 0.0), roll_period: float = 11.0,
                strength: float = 1.0, gains: dict | None = None, lam: float = 0.0) -> tuple[Motion, float]:
    """The vessel on a Spec's sea: (motion, the roll damping used). The roll damping is found by fixed-point steps;
    the natural periods follow the hull's size (``natural_periods``); ``lam`` = the sea's crest push: the heave's
    middle is the drawn water's mean level (``set_down``)."""
    g = SPEC_GAINS if gains is None else gains
    length, beam = max(float(length), SPEC_MIN[0]), max(float(beam), SPEC_MIN[1])
    t_roll, t_pitch = natural_periods(length, beam, roll_period)
    z = ROLL_DAMPING
    m = raw_rows(rows, length, beam, centre, t_roll, z, t_pitch)
    for _ in range(30):
        z_new = ROLL_DAMPING + ROLL_GROWTH * two_sigma(m.roll) * g["roll"]
        if abs(z_new - z) < 1e-5:
            break
        z = 0.5 * (z + z_new)
        m = raw_rows(rows, length, beam, centre, t_roll, z, t_pitch)
    k = max(0.0, float(strength))
    return Motion(m.heave.scaled(g["heave"] * k, base=set_down(rows, lam) * k).trimmed(),
                  m.roll.scaled(g["roll"] * k).trimmed(), m.pitch.scaled(g["pitch"] * k).trimmed()), z


def spec_gains(length: float = REFERENCE_SIZE[0], beam: float = REFERENCE_SIZE[1]) -> dict:
    """How ``SPEC_GAINS`` were found: today's Rough (its sea + its swell) on the reference hull at the reference heading
    scaled to its table, with the growing roll damping (tests compare)."""
    rows = [w.as_tuple() for w in waves_from_tuples(_sea_of("ROUGH")) + swell("ROUGH", REFERENCE_HEADING)]
    g = dict(scales("ROUGH", waves_from_tuples(_sea_of("ROUGH")), length, beam))
    for _ in range(8):
        m, _z = spec_motion(rows, length, beam, gains=dict(g, roll=g["roll"]))
        got = measure(m, WINDOW, 0.05)["roll"]
        g["roll"] *= TARGETS["ROUGH"]["roll"] / got
    return g


def _sea_of(state: str):
    from . import sea
    return sea.of_state(state)


def spec_summary(title: str, strength: float, roll_deg: float) -> str:
    """Panel header on an ocean type: 'North Sea · roll ±2.1°'."""
    return summary(title, strength, roll_deg)


def summary(state: str, strength: float, roll_deg: float) -> str:
    """Panel header: 'Calm · roll ±1.2°'."""
    name = {"CALM": "Calm", "ROUGH": "Rough", "WIND": "From the wind"}.get(state, state.title())
    if strength <= 0:
        return f"{name} · still"
    return f"{name} · roll ±{ut.deg(roll_deg, 1)}"


KEY_VERSION = 2              # of the motion's maths: 2 = the waves of task 0109 (an older rig is built again, 0121)


def key(st: Settings) -> str:
    """What the motion depends on (rebuild when it changes)."""
    k = (f"v{KEY_VERSION}|{st.state}|{st.heading}|{st.strength:.4f}|{st.length:.3f}|{st.beam:.3f}|{st.roll_period:.3f}|"
         f"{st.centre[0]:.3f}|{st.centre[1]:.3f}")
    k += f"|{st.bft:.3f}" if st.state == "WIND" and st.bft is not None else ""
    k += f"|bow{st.bow_az:.0f}" if st.bow_az != 180.0 else ""       # (an older rig's key stays the same)
    if st.sea:                   # task 0403: an ocean type's sea (Custom's keys stay byte for byte as they were)
        k += f"|sea{st.sea}|v{SPEC_KEY_VERSION}"
    return k


SPEC_KEY_VERSION = 3         # of the motion on a Spec (task 0403)

# task 0403: on an ocean type the Heading row shows / sets the sea's "Waves from" (degrees seen from the vessel)
HEADING_DEG = {"HEAD": 0.0, "BOW": 45.0, "BEAM": 90.0, "STERN": 135.0, "FOLLOWING": 180.0}


def heading_of_deg(deg: float, tol: float = 0.5) -> str | None:
    """The Heading whose "Waves from" is ``deg`` (either side: -45 = Bow quarter from port), or None ("own angle")."""
    a = abs((float(deg) + 180.0) % 360.0 - 180.0)
    for h, d in HEADING_DEG.items():
        if abs(a - d) <= tol:
            return h
    return None
