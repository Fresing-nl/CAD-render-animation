"""Study 0597 piece T: a vessel that really travels, on today's sea (a ``core/sea.Spec``'s rows). No Blender.

Built on 0403's prototype (``vm0403.py`` = ``fresing_render/core/vessel_motion.py`` of branch ``prep/0403-sea-s3``):
the same hull filter (heave = the sea averaged over the waterline rectangle, pitch / roll = the slopes of the plane
fitted along / across it – ``_sinc``, ``_slope_fit``), the same natural periods and dampings (roll ``roll_period``,
ζ = 0.03 + ``ROLL_GROWTH`` x the roll's 2σ; pitch 6.5 s, ζ 0.25), the same hull gains ``SPEC_GAINS``.

What is new: the excitation is read **at the vessel's place and heading at every frame** (each row's direction turned
into the hull's frame at that moment, its phase taken at the hull's place: k (d·p(t)) + phase − ω t), and roll and
pitch are **oscillators integrated in time** (an exact step for a linear oscillator whose input is a straight line
between frames – first-order hold), started in the steady state of the first frame's speed and heading (no start-up
swing). On a straight track at constant speed this is the prototype's sum of sines with every row at its **encounter
frequency** ω_e = ω − k (d·V) (``closed_form``); ``test_travel.py`` checks it.

Hull frame (as 0085 / 0403): x towards the stern, y to starboard; roll = starboard up, pitch = stern down (the
prototype's signs). A track's ``psi`` is the bow's direction, so hull x = −(cos ψ, sin ψ), hull y = (sin ψ, −cos ψ).

**The growing roll damping in time.** ζ depends on the roll's 2σ. Four ways (``zeta=``):
* ``"sea"`` (default): ONE ζ per Build, the fixed point of ζ = 0.03 + ``ROLL_GROWTH`` x 2σ, where 2σ is the roll the
  SEA gives along the track – the closed form's variance (each row at its encounter frequency) at the track's speed
  and heading every 2 s, averaged. Deterministic, independent of the run's length and of where a clip starts, and on a
  straight track exactly the prototype's ζ. Keeps the oscillator linear and time-invariant. Weak point: a run that is
  half head sea, half beam sea gets one ζ for both halves.
* ``"run"``: the same fixed point with 2σ = 2 x the run's own standard deviation of roll. Measured: a 300 s run's ζ
  lands up to 23 % off the prototype's (a lightly damped 11 s roll has only ~27 cycles in it); a 60 s clip worse.
  Not recommended.
* ``"sliding"``: ζ from the sea's 2σ at each moment (as "sea", but per 2 s sample), smoothed over 3 roll periods and
  quantised to 0.002 (matrices cached) – follows a turn into a beam sea; the oscillator becomes slowly time-varying.
  Compared in ``turning.png``.
* a number: that ζ (tests).

**Speed.** Roll damping grows with forward speed (lift on the hull and the bilge keels; Ikeda, Himeno & Tanaka 1978):
``roll_speed_zeta`` adds ζ per unit of the hull's Froude number Fn = U / sqrt(g L); default 0 (no number of ours is
measured; an expectation). Above Fn ≈ 0.6 (a RIB / crew boat planing) this model does not apply: ``planing`` says so and
``PLANING_TRIM`` gives a trim-by-speed table instead.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))

import vm0403 as V  # noqa: E402

G = 9.81
PLANING_FN = 0.6                 # hull Froude number above which a fast boat rises onto its planing surface
# trim (bow up, degrees) and rise of the hull's middle (m per m of length) by hull Froude number: typical values for a
# hard-chine planing hull (Savitsky 1964's trend; an expectation, not a measurement): the hump near Fn 0.5, then the
# boat rises onto the plane and the trim falls back to 3–4°
PLANING_TRIM = ((0.0, 0.0, 0.0), (0.3, 1.0, -0.004), (0.5, 4.5, -0.006), (0.7, 5.0, 0.002), (1.0, 4.0, 0.010),
                (1.5, 3.5, 0.014), (2.5, 3.0, 0.016))


def froude(speed: float, length: float) -> float:
    return abs(speed) / math.sqrt(G * max(length, 1e-6))


def planing(speed: float, length: float) -> bool:
    """True when the hull runs above Fn 0.6: this model (wave-following displacement hull) does not apply."""
    return froude(speed, length) > PLANING_FN


def planing_trim(speed, length):
    """(trim degrees, rise m) by speed from ``PLANING_TRIM`` (linear between rows)."""
    fn = np.asarray(speed, float) / math.sqrt(G * length)
    tab = np.array(PLANING_TRIM)
    return np.interp(fn, tab[:, 0], tab[:, 1]), np.interp(fn, tab[:, 0], tab[:, 2]) * length


# ---- the excitation along a track ---------------------------------------------------------------------------------

def _rows_array(rows):
    a = np.array([tuple(r[:5]) + ((float(r[5]),) if len(r) > 5 else (math.sqrt(G * float(r[3])),)) for r in rows],
                 float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3], a[:, 4], a[:, 5]


def excitation(rows, track, length: float, beam: float, chunk: int = 2048):
    """Heave (m), pitch forcing (−slope along, rad) and roll forcing (slope across, rad) at every frame: the hull
    rectangle at the track's place and heading. Vectorised over rows and frames (in chunks of frames)."""
    amp, dx, dy, k, ph, om = _rows_array(rows)
    L, B = max(length, 1.0) / 2, max(beam, 0.5) / 2
    n = len(track.t)
    heave, fp, fr = np.empty(n), np.empty(n), np.empty(n)
    for a in range(0, n, chunk):
        b = min(n, a + chunk)
        c, s = np.cos(track.psi[a:b])[:, None], np.sin(track.psi[a:b])[:, None]
        dxh = -(dx * c + dy * s)
        dyh = dx * s - dy * c
        kx, ky = k * dxh, k * dyh
        sx, sy = V._sinc(kx * L), V._sinc(ky * B)
        phi = k * (dx * track.x[a:b, None] + dy * track.y[a:b, None]) + ph - om * track.t[a:b, None]
        sp, cp = np.sin(phi), np.cos(phi)
        heave[a:b] = (amp * sx * sy * sp).sum(1)
        fp[a:b] = -(amp * kx * V._slope_fit(kx * L) * sy * cp).sum(1)
        fr[a:b] = (amp * ky * V._slope_fit(ky * B) * sx * cp).sum(1)
    return heave, fp, fr


def hull_rows(rows, x0: float, y0: float, psi: float, vel=(0.0, 0.0), t0: float = 0.0):
    """The rows as a vessel at (x0, y0) at time t0, heading ``psi``, moving at ``vel`` meets them: directions in the
    hull's frame, phase at its place, omega = the encounter frequency ω − k (d·V). Feed to ``vm0403.raw_rows``."""
    out = []
    c, s = math.cos(psi), math.sin(psi)
    for r in rows:
        amp, dx, dy, k, ph = (float(v) for v in r[:5])
        om = float(r[5]) if len(r) > 5 else math.sqrt(G * k)
        dv = dx * vel[0] + dy * vel[1]
        out.append((amp, -(dx * c + dy * s), dx * s - dy * c, k, ph + k * (dx * (x0 - vel[0] * t0) + dy * (y0 - vel[1] * t0)),
                    om - k * dv))
    return out


def closed_form(rows, x0, y0, psi, vel, length, beam, roll_period=11.0, zeta=V.ROLL_DAMPING, gains=None,
                strength=1.0):
    """The prototype's sum of sines for a straight track at constant velocity (untrimmed): a ``vm0403.Motion``."""
    g = V.SPEC_GAINS if gains is None else gains
    length, beam = max(length, V.MIN_LENGTH), max(beam, V.MIN_BEAM)
    m = V.raw_rows(hull_rows(rows, x0, y0, psi, vel), length, beam, (0.0, 0.0), roll_period, zeta)
    k = max(0.0, float(strength))
    return V.Motion(m.heave.scaled(g["heave"] * k), m.roll.scaled(g["roll"] * k), m.pitch.scaled(g["pitch"] * k))


def _roll_terms(rows, track, length, beam, period, every: float = 2.0):
    """Per sample every ``every`` s: the roll forcing's amplitude per row and its encounter frequency (S x R)."""
    amp, dx, dy, k, ph, om = _rows_array(rows)
    L, B = max(length, 1.0) / 2, max(beam, 0.5) / 2
    h = float(track.t[1] - track.t[0]) if len(track.t) > 1 else 1.0
    idx = np.arange(0, len(track.t), max(1, int(round(every / h))))
    vx, vy = track.velocity()
    c, s = np.cos(track.psi[idx])[:, None], np.sin(track.psi[idx])[:, None]
    dxh, dyh = -(dx * c + dy * s), dx * s - dy * c
    kx, ky = k * dxh, k * dyh
    a = amp * ky * V._slope_fit(ky * B) * V._sinc(kx * L)
    we = om - k * (dx * vx[idx, None] + dy * vy[idx, None])
    r = we * period / (2 * math.pi)
    return idx, a, r


def _var(a, r, z):
    """Variance of the oscillator's response per sample (rows' phases independent)."""
    z = np.asarray(z, float)
    zz = z[:, None] if z.ndim else z
    g2 = 1.0 / ((1.0 - r * r) ** 2 + (2.0 * zz * r) ** 2)
    return 0.5 * np.sum(a * a * g2, 1)


def sea_zeta(rows, track, length, beam, period, gain_roll, z_speed=0.0, per_sample=False):
    """The roll damping the sea gives along the track (fixed point, as the prototype's): one number, or per sample."""
    idx, a, r = _roll_terms(rows, track, length, beam, period)
    z = np.full(len(idx), V.ROLL_DAMPING + z_speed) if per_sample else V.ROLL_DAMPING + z_speed
    for _ in range(60):
        v = _var(a, r, z)
        two_s = 2.0 * np.sqrt(v if per_sample else np.mean(v))
        z_new = V.ROLL_DAMPING + z_speed + V.ROLL_GROWTH * two_s * gain_roll
        if np.max(np.abs(z_new - z)) < 1e-6:
            break
        z = 0.5 * (z + z_new)
    return (idx, z) if per_sample else float(z)


# ---- an exact step for a linear oscillator -----------------------------------------------------------------------

def _expm(M):
    """Matrix exponential (scaling and squaring + Taylor; the matrices here are 4 x 4 and small)."""
    nrm = np.max(np.sum(np.abs(M), 1))
    j = max(0, int(math.ceil(math.log2(nrm))) + 1) if nrm > 0.5 else 0
    A = M / (2 ** j)
    E, term = np.eye(len(M)), np.eye(len(M))
    for i in range(1, 20):
        term = term @ A / i
        E = E + term
    for _ in range(j):
        E = E @ E
    return E


_STEP = {}


def step_matrices(period: float, zeta: float, h: float):
    """x_{k+1} = Phi x_k + G1 f_k + G2 (f_{k+1} − f_k) for x'' + 2ζω x' + ω² x = ω² f, f linear over the step."""
    key = (round(period, 9), round(zeta, 9), round(h, 12))
    got = _STEP.get(key)
    if got is None:
        w = 2 * math.pi / period
        M = np.zeros((4, 4))
        M[0, 1] = 1.0
        M[1, 0], M[1, 1], M[1, 2] = -w * w, -2 * zeta * w, w * w
        M[2, 3] = 1.0
        E = _expm(M * h)
        got = (E[:2, :2].copy(), E[:2, 2].copy(), E[:2, 3].copy() / h)
        if len(_STEP) > 4096:
            _STEP.clear()
        _STEP[key] = got
    return got


def _steady_start(rows, track, length, beam, period, damping, which):
    """Value and rate at frame 0 of the steady response to the first frame's speed and heading (no start-up swing)."""
    vx, vy = track.velocity()
    hr = hull_rows(rows, float(track.x[0]), float(track.y[0]), float(track.psi[0]), (float(vx[0]), float(vy[0])),
                   float(track.t[0]))
    L, B = max(length, 1.0) / 2, max(beam, 0.5) / 2
    t0 = float(track.t[0])
    val = rate = 0.0
    for amp, dx, dy, k, ph, we in hr:
        kx, ky = k * dx, k * dy
        sx, sy = float(V._sinc(kx * L)), float(V._sinc(ky * B))
        if which == "pitch":
            a = -amp * kx * float(V._slope_fit(kx * L)) * sy
        else:
            a = amp * ky * float(V._slope_fit(ky * B)) * sx
        gain, lag = V.oscillator(we, period, damping)
        c = ph + lag - we * t0                  # response a G cos(ph + lag − we t)
        val += a * gain * math.cos(c)
        rate += a * gain * we * math.sin(c)
    return np.array([val, rate])


def integrate(force, h: float, period: float, zeta, x0):
    """Run the oscillator over the forcing (per frame). ``zeta`` a number or an array per step (time-varying)."""
    n = len(force)
    out = np.empty(n)
    x = np.array(x0, float)
    out[0] = x[0]
    df = np.diff(force)
    if np.ndim(zeta) == 0:
        P, G1, G2 = step_matrices(period, float(zeta), h)
        c = G1[:, None] * force[None, :-1] + G2[:, None] * df[None, :]      # (2, n-1)
        p00, p01, p10, p11 = P[0, 0], P[0, 1], P[1, 0], P[1, 1]
        a, b = float(x[0]), float(x[1])
        c0, c1 = c[0].tolist(), c[1].tolist()
        res = [0.0] * (n - 1)
        for i in range(n - 1):
            a, b = p00 * a + p01 * b + c0[i], p10 * a + p11 * b + c1[i]
            res[i] = a
        out[1:] = res
    else:
        f, d = force.tolist(), df.tolist()
        a, b = float(x[0]), float(x[1])
        for i in range(n - 1):
            P, G1, G2 = step_matrices(period, float(zeta[i]), h)
            a, b = (P[0, 0] * a + P[0, 1] * b + G1[0] * f[i] + G2[0] * d[i],
                    P[1, 0] * a + P[1, 1] * b + G1[1] * f[i] + G2[1] * d[i])
            out[i + 1] = a
    return out


# ---- the motion along a track ------------------------------------------------------------------------------------

def motion(rows, track, length: float, beam: float, roll_period: float = 11.0, gains=None, strength: float = 1.0,
           zeta="sea", roll_speed_zeta: float = 0.0, info: dict | None = None):
    """heave (m), roll (rad), pitch (rad) per frame of ``track`` (arrays). ``info`` (a dict) gets the ζ used."""
    g = V.SPEC_GAINS if gains is None else gains
    length, beam = max(length, V.MIN_LENGTH), max(beam, V.MIN_BEAM)
    h = float(track.t[1] - track.t[0])
    heave, fp, fr = excitation(rows, track, length, beam)
    sp = np.hypot(track.u, track.v)
    z_speed = roll_speed_zeta * float(np.mean(sp)) / math.sqrt(G * length)
    pitch = integrate(fp, h, V.PITCH_PERIOD, V.PITCH_DAMPING,
                      _steady_start(rows, track, length, beam, V.PITCH_PERIOD, V.PITCH_DAMPING, "pitch"))

    def run_roll(z):
        z0 = float(z if np.ndim(z) == 0 else z[0])
        return integrate(fr, h, roll_period, z, _steady_start(rows, track, length, beam, roll_period, z0, "roll"))

    steps = 0
    if zeta == "sea":
        z = sea_zeta(rows, track, length, beam, roll_period, g["roll"], z_speed)
        roll = run_roll(z)
    elif zeta == "sliding":
        idx, zs = sea_zeta(rows, track, length, beam, roll_period, g["roll"], z_speed, per_sample=True)
        win = max(1, int(round(3.0 * roll_period / 2.0)))              # 3 roll periods of 2 s samples
        pad = np.concatenate([np.full(win, zs[0]), zs, np.full(win, zs[-1])])
        sm = np.convolve(pad, np.ones(2 * win + 1) / (2 * win + 1), mode="same")[win:-win]
        z = np.round(np.interp(track.t, track.t[idx], sm) / 0.002) * 0.002
        roll = run_roll(z)
    elif zeta == "run":
        z = V.ROLL_DAMPING + z_speed
        roll = run_roll(z)
        for steps in range(1, 31):
            z_new = V.ROLL_DAMPING + z_speed + V.ROLL_GROWTH * 2.0 * float(np.std(roll)) * g["roll"]
            if abs(z_new - z) < 1e-5:
                break
            z = 0.5 * (z + z_new)
            roll = run_roll(z)
    else:
        z = float(zeta)
        roll = run_roll(z)
    if info is not None:
        info["zeta"] = z if np.ndim(z) == 0 else np.asarray(z)
        info["steps"] = steps
    k = max(0.0, float(strength))
    return heave * g["heave"] * k, roll * g["roll"] * k, pitch * g["pitch"] * k


def encounter_period(omega: float, k: float, dot_dv: float) -> float:
    we = omega - k * dot_dv
    return 2 * math.pi / abs(we) if abs(we) > 1e-12 else math.inf
