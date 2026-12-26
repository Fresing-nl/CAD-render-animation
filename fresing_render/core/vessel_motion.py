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
    m, z = _settled(rows, length, beam, centre, t_roll, t_pitch, g["roll"])
    k = max(0.0, float(strength))
    return Motion(m.heave.scaled(g["heave"] * k, base=set_down(rows, lam) * k).trimmed(),
                  m.roll.scaled(g["roll"] * k).trimmed(), m.pitch.scaled(g["pitch"] * k).trimmed()), z


def _settled(rows, length, beam, centre, t_roll, t_pitch, gain_roll) -> tuple[Motion, float]:
    """(``raw_rows``, the roll damping) where the damping belongs to the roll it gives (fixed-point steps)."""
    z = ROLL_DAMPING
    m = raw_rows(rows, length, beam, centre, t_roll, z, t_pitch)
    for _ in range(30):
        z_new = ROLL_DAMPING + ROLL_GROWTH * two_sigma(m.roll) * gain_roll
        if abs(z_new - z) < 1e-5:
            break
        z = 0.5 * (z + z_new)
        m = raw_rows(rows, length, beam, centre, t_roll, z, t_pitch)
    return m, z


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


# ---- task 0839a: a vessel that sails (study 0597) --------------------------------------------------------------------
#
# The same hull on the same sea, but at another place and heading at every moment: each row's push on the hull is worked
# out where she is and how she lies then, roll and pitch are the same damped oscillators run through in time. So she
# meets the waves sooner in a head sea and later in a following one by herself: on a straight line at one speed it is
# ``steady``, the sum of sines with every row at its **encounter frequency** omega - k (d . V), V over the GROUND (a
# row's omega holds the current's Doppler already, task 0401). A vessel that lies still all the time gets exactly the
# sum of sines of ``spec_motion`` / ``motion``.
#
# **The roll damping** grows with the roll (0403), so it belongs to a moment: the roll this sea gives at that heading and
# speed, averaged over the last ROLL_MEMORY roll periods. It never depends on how long the film is or where it starts.
#
# **The time before the film:** a roll takes minutes to forget. ``ride`` starts at the first moment it is given in the
# steady state of a straight line; for a film that starts in a turn give it her way before that (``before``, or
# ``ride_trip``, which asks the trip itself): without it the roll of the first minute is up to 2 degrees off.
#
# **Far away** (0597, choice 4): the drawn sea leaves waves out with the distance from the scene camera
# (``blender/surroundings._surface_sum``). With ``eye`` and ``near`` she rides on the waves that are drawn at her place
# only: she never bobs on water drawn flat.

ROLL_MEMORY = 4.0                # roll periods
LEAD = 40.0                      # roll periods worked out before a film's first frame (e^-7.5 of the start is left)
LONGEST = 6 * 3600.0             # s: a film and the way before it; more would take minutes to work out
PLANING = 0.6                    # Froude number: above it a boat planes and this motion (a hull in the water) is a guess
_GRID = (0.04, 0.02, 0.01, 0.005)   # s: steps of the roll and pitch sums


def froude(speed: float, length: float) -> float:
    return abs(float(speed)) / math.sqrt(G * max(float(length), 1e-6))


def planing(speed: float, length: float) -> bool:
    """So fast for her length that she rises onto the water (a RIB): ``ride`` still answers, as a hull in the water."""
    return froude(speed, length) > PLANING


@dataclass(frozen=True)
class Response:
    """How a hull answers the waves. Make one with ``response`` (an ocean type) or ``response_custom`` (the tables)."""
    length: float
    beam: float
    roll_period: float           # s: her natural periods as they are used
    pitch_period: float
    gains: dict
    strength: float = 1.0
    lam: float = 0.0             # the sea's crest push (``set_down``)
    growing: bool = True         # the roll damping grows with the roll (0403)


def response(length: float, beam: float, roll_period: float = 11.0, strength: float = 1.0, gains: dict | None = None,
             lam: float = 0.0) -> Response:
    """A hull on an ocean type's sea: the numbers of ``spec_motion``. Rows: the sea's own (``core.sea.sines``)."""
    if not all(math.isfinite(float(v)) for v in (length, beam, roll_period, strength, lam)):
        raise ValueError("The vessel's length, beam, roll period or strength is not a number.")
    if not 0.5 <= float(roll_period) <= 60.0:
        raise ValueError("The vessel's roll period lies between 0.5 and 60 seconds.")
    length, beam = max(float(length), SPEC_MIN[0]), max(float(beam), SPEC_MIN[1])
    t_roll, t_pitch = natural_periods(length, beam, roll_period)
    return Response(length, beam, t_roll, t_pitch, dict(SPEC_GAINS if gains is None else gains),
                    max(0.0, float(strength)), float(lam))


def response_custom(st: Settings, sea_waves: list[Wave]) -> Response:
    """A hull on Calm / Rough / From the wind: the numbers of ``motion``. Rows: ``custom_rows``."""
    length, beam = max(st.length, MIN_LENGTH), max(st.beam, MIN_BEAM)
    return Response(length, beam, float(st.roll_period), PITCH_PERIOD,
                    scales(st.state, sea_waves, length, beam, st.roll_period, st.bft, st.bow_az),
                    max(0.0, float(st.strength)), 0.0, False)


def custom_rows(st: Settings, sea_waves: list[Wave]) -> list[tuple]:
    """The rows ``motion`` moves a vessel with: the sea's own waves and the swell. The swell runs as ``st.bow_az`` and
    the heading say and stays so while she turns."""
    return [w.as_tuple() for w in sea_waves + swell(st.state, st.heading, st.bft, st.bow_az)]


@dataclass
class Ride:
    """One row per time: ``heave`` (m), ``roll`` (rad, starboard up), ``pitch`` (rad, the stern down); ``zeta`` the roll
    damping. Turn her with Rz(psi - pi) . Ry(pitch) . Rx(roll): the hull lies along x with the stern at +x."""
    heave: np.ndarray
    roll: np.ndarray
    pitch: np.ndarray
    zeta: np.ndarray


def _columns(rows) -> tuple:
    a = np.array([(*map(float, r[:5]), float(r[5]) if len(r) > 5 else math.sqrt(G * float(r[3]))) for r in rows],
                 float).reshape(-1, 6)
    if not np.isfinite(a).all():
        raise ValueError("A wave of the sea is not a number.")
    a = a[(a[:, 0] != 0.0) & (a[:, 3] > 0.0) & (a[:, 5] > 1e-9)]   # (as ``raw_rows``)
    return tuple(a.T)


def hull_rows(rows, x: float, y: float, psi: float, vel=(0.0, 0.0), t: float = 0.0) -> list[tuple]:
    """The rows as a vessel meets them that is at (x, y) at the time ``t``, heads ``psi`` and goes on at ``vel`` (m/s
    over the ground): directions in her own frame, phases at her place, omega = the encounter frequency. A wave she
    overtakes comes from the other side (omega stays positive)."""
    out = []
    c, s = math.cos(psi), math.sin(psi)
    for r in zip(*_columns(rows)):
        a, dx, dy, k, ph, w = (float(v) for v in r)
        dv = k * (dx * vel[0] + dy * vel[1])
        hx, hy, p, we = -(dx * c + dy * s), dx * s - dy * c, ph + k * (dx * x + dy * y) - dv * t, w - dv
        if we < 0.0:
            hx, hy, p, we = -hx, -hy, math.pi - p, -we
        out.append((a, hx, hy, k, p, max(we, 2e-9)))
    return out


def steady(rows, resp: Response, x: float, y: float, psi: float, vel=(0.0, 0.0), t: float = 0.0,
           whole: bool = False) -> tuple[Motion, float]:
    """(motion, roll damping) on a straight line at one speed, as a sum of sines; ``vel`` (0, 0) = lying still there,
    today's motion. ``x``, ``y`` = her middle at the time ``t``. ``whole``: also the waves too small to see, which
    today's motion leaves out (``Channel.trimmed``) and ``ride`` keeps."""
    own = hull_rows(rows, x, y, psi, vel, t)
    g, k = resp.gains, resp.strength
    if resp.growing:
        m, z = _settled(own, resp.length, resp.beam, (0.0, 0.0), resp.roll_period, resp.pitch_period, g["roll"])
    else:
        z = ROLL_DAMPING
        m = raw_rows(own, resp.length, resp.beam, (0.0, 0.0), resp.roll_period, z, resp.pitch_period)
    m = Motion(m.heave.scaled(g["heave"] * k, base=set_down(rows, resp.lam) * k), m.roll.scaled(g["roll"] * k),
               m.pitch.scaled(g["pitch"] * k))
    return (m if whole else Motion(m.heave.trimmed(), m.roll.trimmed(), m.pitch.trimmed())), z


def drawn_share(rows, dist, near: float) -> np.ndarray:
    """(distances, rows): how much of each wave the sea draws ``dist`` metres from the middle of the drawn waves (the
    same fades as ``blender/surroundings._surface_sum``). ``near``: the reach the sea was made with."""
    from .sea import DRAWN_FROM
    d = np.atleast_1d(np.asarray(dist, float))[:, None]
    lam = 2 * math.pi / _columns(rows)[3]
    own = np.where(5.0 * lam < 1.6 * near, np.clip((8.0 * lam - d) / (3.0 * lam), 0.0, 1.0), 1.0)
    f = np.clip((1.6 * near - d) / (0.6 * near), 0.0, 1.0)
    return np.where(lam < DRAWN_FROM, 0.0, own) * (f * f * (3.0 - 2.0 * f))


def _pushes(cols, resp: Response, t, x, y, psi, share, want_heave: bool, chunk: int = 2048):
    """What the waves ask of her at every moment: heave (m), or (pitch, roll) as slopes (rad), before the gains."""
    amp, dx, dy, k, ph, om = cols
    L, B = resp.length / 2, resp.beam / 2
    out = np.zeros((1 if want_heave else 2, len(t)))
    for a in range(0, len(t), chunk):
        q = slice(a, a + chunk)
        c, s = np.cos(psi[q])[:, None], np.sin(psi[q])[:, None]
        kx, ky = -k * (dx * c + dy * s), k * (dx * s - dy * c)
        A = amp if share is None else amp * share(q)
        phi = k * (dx * x[q, None] + dy * y[q, None]) + ph - om * t[q, None]
        if want_heave:
            out[0, q] = (A * _sinc(kx * L) * _sinc(ky * B) * np.sin(phi)).sum(1)
        else:
            cp = A * np.cos(phi)
            out[0, q] = -(cp * kx * _slope_fit(kx * L) * _sinc(ky * B)).sum(1)
            out[1, q] = (cp * ky * _slope_fit(ky * B) * _sinc(kx * L)).sum(1)
    return out


def _run(f, h: float, period: float, zeta, x0: float, v0: float):
    """(value, rate) of x'' + 2 zeta w x' + w^2 x = w^2 f through the moments ``h`` apart: exact while f goes straight from
    one to the next. ``zeta``: one per moment (used from it to the next)."""
    w = 2 * math.pi / period
    n = len(f)
    X, V = np.empty(n), np.empty(n)
    X[0], V[0] = x0, v0
    if n > 1:
        z = np.broadcast_to(np.asarray(zeta, float), (n,))[:-1]
        wd = w * np.sqrt(1.0 - z * z)
        E, c, s = np.exp(-z * w * h), np.cos(wd * h), np.sin(wd * h)
        r = z * w / wd
        p00, p01, p10, p11 = E * (c + r * s), E * s / wd, -w * w * E * s / wd, E * (c - r * s)
        g = np.diff(f) / h
        a0 = f[:-1] - 2 * z * g / w                          # the straight line's own answer: a0 + g tau
        q0 = a0 + g * h - p00 * a0 - p01 * g
        q1 = g - p10 * a0 - p11 * g
        a, b = float(x0), float(v0)
        xs, vs = [0.0] * (n - 1), [0.0] * (n - 1)
        for i, (A, B, C, D, u, v) in enumerate(zip(p00.tolist(), p01.tolist(), p10.tolist(), p11.tolist(), q0.tolist(),
                                                   q1.tolist())):
            a, b = A * a + B * b + u, C * a + D * b + v
            xs[i], vs[i] = a, b
        X[1:], V[1:] = xs, vs
    return X, V


def _hermite(t, T, Y, D):
    """The values at ``t`` of a table (T, Y, slopes D); beyond its ends straight on."""
    if len(T) == 1:
        return Y[0] + D[0] * (t - T[0])
    i = np.clip(np.searchsorted(T, t, side="right") - 1, 0, len(T) - 2)
    h = T[i + 1] - T[i]
    f = np.clip((t - T[i]) / h, 0.0, 1.0)
    d = Y[i + 1] - Y[i]
    m0, m1 = D[i] * h, D[i + 1] * h
    y = Y[i] + f * (m0 + f * (3 * d - 2 * m0 - m1 + f * (m0 + m1 - 2 * d)))
    return y + np.where(t < T[0], (t - T[0]) * D[0], 0.0) + np.where(t > T[-1], (t - T[-1]) * D[-1], 0.0)


def _damping(cols, resp: Response, T, psi, vx, vy, share_at):
    """The roll damping at the moments ``T``: that of the roll the sea gives at each heading and speed (rows' phases
    independent, as ``two_sigma``)."""
    amp, dx, dy, k, _ph, om = cols
    c, s = np.cos(psi)[:, None], np.sin(psi)[:, None]
    kx, ky = -k * (dx * c + dy * s), k * (dx * s - dy * c)
    a = amp * ky * _slope_fit(ky * resp.beam / 2) * _sinc(kx * resp.length / 2)
    if share_at is not None:
        a = a * share_at(T)
    r2 = ((om - k * (dx * vx[:, None] + dy * vy[:, None])) * resp.roll_period / (2 * math.pi)) ** 2
    z = np.full(len(T), ROLL_DAMPING)
    for _ in range(60):
        var = 0.5 * (a * a / ((1.0 - r2) ** 2 + 4.0 * z[:, None] ** 2 * r2)).sum(1)
        new = np.minimum(ROLL_DAMPING + ROLL_GROWTH * 2.0 * np.sqrt(var) * resp.gains["roll"], 0.9)
        if np.abs(new - z).max() < 1e-7:
            break
        z = 0.5 * (z + new)
    return z


def ride(rows, track, resp: Response, before=None, eye=None, near: float | None = None) -> Ride:
    """Heave, roll and pitch at every time of ``track`` (``core.vessel_track.Track``: t in the sea's seconds, x, y her
    middle in the sea's coordinates). ``before``: her track before the first of them. ``eye`` ((x, y), or one per time)
    and ``near``: she rides on the waves drawn there only."""
    t = np.asarray(track.t, float)
    if not len(t):
        return Ride(*(np.zeros(0) for _ in range(4)))
    have = before is not None and len(before.t) > 0
    want = ("t", "x", "y", "psi", "ug", "vg", "r")
    own = {k: np.asarray(getattr(track, k), float) for k in want}
    if have:
        early = np.asarray(before.t, float) < t[0] - 1e-9
        full = {k: np.concatenate([np.asarray(getattr(before, k), float)[early], own[k]]) for k in want}
        turn = 2 * math.pi * round((own["psi"][0] - full["psi"][max(early.sum() - 1, 0)]) / (2 * math.pi))
        full["psi"][:early.sum()] += turn                     # (two tracks may count whole turns differently)
    else:
        full = own
    if not all(np.isfinite(v).all() for v in full.values()):
        raise ValueError("The vessel's track has a place that is not a number.")
    if (np.diff(full["t"]) <= 0).any():
        raise ValueError("The vessel's track does not go on in time from row to row.")
    if (eye is None) != (near is None):
        raise ValueError("The drawn waves need both their middle and their reach.")
    if near is not None and not (math.isfinite(near) and near > 0.0):
        raise ValueError("The reach of the drawn waves is not a number.")
    cols = _columns(rows)
    g, strength = resp.gains, resp.strength
    if not len(cols[0]) or strength == 0.0:
        return Ride(np.zeros(len(t)), np.zeros(len(t)), np.zeros(len(t)), np.full(len(t), ROLL_DAMPING))
    if near is None and not any(np.ptp(full[k]) for k in ("x", "y", "psi")) \
            and not any(full[k].any() for k in ("ug", "vg", "r")):
        m, z = steady(rows, resp, full["x"][0], full["y"][0], full["psi"][0])
        v = m.sample(t)
        return Ride(v["heave"], v["roll"], v["pitch"], np.full(len(t), z))

    F, P = full, full["psi"]
    vx, vy = F["ug"] * np.cos(P) - F["vg"] * np.sin(P), F["ug"] * np.sin(P) + F["vg"] * np.cos(P)
    share_at = None
    if near is not None:
        e = np.asarray(eye, float)
        e = np.broadcast_to(e[None, :2] if e.ndim == 1 else e[:, :2], (len(t), 2))
        if not np.isfinite(e).all():
            raise ValueError("The middle of the drawn waves is not a number.")

        def share_at(T):
            px, py = _hermite(T, F["t"], F["x"], vx), _hermite(T, F["t"], F["y"], vy)
            return drawn_share(rows, np.hypot(px - np.interp(T, t, e[:, 0]), py - np.interp(T, t, e[:, 1])), near)

    if F["t"][-1] - F["t"][0] > LONGEST:
        raise ValueError("The film and the way before it last more than 6 hours: too long for the vessel's motion.")
    # the moments of the roll and pitch sums: multiples of one step, so they are the same whatever the film's frames are
    amp, dx, dy, k, _ph, om = cols
    fast = float(np.hypot(vx, vy).max())
    we = om + k * fast
    weight = amp * k / (1.0 + k * resp.beam / 4) / (1.0 + (we * resp.roll_period / (2 * math.pi)) ** 2)
    top = float(we[weight > 0.01 * weight.sum()].max(initial=0.0))
    h = next((q for q in _GRID if q * top <= 0.12), _GRID[-1])
    n0, n1 = math.floor(F["t"][0] / h + 1e-6), math.ceil(F["t"][-1] / h - 1e-6)
    T = h * np.arange(n0, max(n1, n0) + 1)
    X, Y = _hermite(T, F["t"], F["x"], vx), _hermite(T, F["t"], F["y"], vy)
    H = _hermite(T, F["t"], P, F["r"])
    fp, fr = _pushes(cols, resp, T, X, Y, H, None if share_at is None else lambda q: share_at(T[q]), False)

    # the roll damping of each moment, every 2 s (at whole multiples), then the average over the roll's memory
    if resp.growing:
        Z = 2.0 * np.arange(math.floor(T[0] / 2.0), math.ceil(T[-1] / 2.0) + 1)
        near_t = np.clip(Z, F["t"][0], F["t"][-1])
        z = _damping(cols, resp, near_t, _hermite(near_t, F["t"], P, F["r"]), np.interp(near_t, F["t"], vx),
                     np.interp(near_t, F["t"], vy), share_at)
        m = max(int(round(ROLL_MEMORY * resp.roll_period / 2.0)), 1)
        c = np.cumsum(np.concatenate([np.full(m, z[0]), z]))
        z = (c[m:] - np.concatenate([[0.0], c[:-m - 1]]) if len(c) > m else c[-1:]) / (m + 1)
        zeta = np.interp(T, Z, z)
    else:
        zeta = np.full(len(T), ROLL_DAMPING)

    # she starts as on a straight line at her first speed and heading
    first = hull_rows(rows, X[0], Y[0], H[0], (vx[0], vy[0]), T[0])
    if share_at is not None:
        q = share_at(T[:1])[0]
        first = [(r[0] * f, *r[1:]) for r, f in zip(first, q)]
    m0 = raw_rows(first, resp.length, resp.beam, (0.0, 0.0), resp.roll_period, float(zeta[0]), resp.pitch_period)

    def begin(ch):
        return float(ch.value(T[0])), -sum(a * w * math.cos(p - w * T[0]) for a, w, p in ch.terms)

    roll = _hermite(t, T, *_run(fr, h, resp.roll_period, zeta, *begin(m0.roll)))
    pitch = _hermite(t, T, *_run(fp, h, resp.pitch_period, PITCH_DAMPING, *begin(m0.pitch)))
    heave = _pushes(cols, resp, t, own["x"], own["y"], own["psi"],
                    None if share_at is None else lambda q: share_at(t[q]), True)[0]
    down = set_down(rows, resp.lam)
    if share_at is not None and resp.lam:
        down = -resp.lam * (cols[3] * (cols[0] * share_at(t)) ** 2).sum(1) / 2.0
    return Ride((heave * g["heave"] + down) * strength, roll * g["roll"] * strength, pitch * g["pitch"] * strength,
                np.interp(t, T, zeta))


def ride_trip(rows, trip, times, resp: Response, eye=None, near: float | None = None):
    """(track, ride) of a ``core.vessel_track.Trip`` at a film's ``times`` (s, in order), the way before them worked out
    as well. The trip's times are the sea's seconds."""
    tr = trip.track(times)
    if len(tr) < 2 or not (np.diff(tr.t) > 0).all() or np.diff(tr.t).max() <= 0.25 or tr.t[-1] - tr.t[0] > LONGEST:
        early = trip.before(float(tr.t[0]), LEAD * resp.roll_period) if len(tr) else None
        return tr, ride(rows, tr, resp, early, eye, near)
    # pictures far apart: her way between them counts as well
    t = np.union1d(tr.t, np.arange(tr.t[0], tr.t[-1], 0.2))
    if eye is not None and np.ndim(eye) == 2:
        e = np.asarray(eye, float)
        eye = np.column_stack([np.interp(t, tr.t, e[:, 0]), np.interp(t, tr.t, e[:, 1])])
    got = ride(rows, trip.track(t), resp, trip.before(float(t[0]), LEAD * resp.roll_period), eye, near)
    at = np.searchsorted(t, tr.t)
    return tr, Ride(got.heave[at], got.roll[at], got.pitch[at], got.zeta[at])
