"""The sea (task 0109): waves from a wind-wave spectrum, white caps from the wind, the water's colours. No Blender.

This is the **one place** the sea is defined: ``blender/surroundings.py`` turns these numbers into Geometry Nodes
(the waves near the machine) and the water shader (normals to the horizon, white caps), the vessel motion of task
0085 reads the same waves, and a later Web 3D task can copy the formulas to the web page. Every function here gives
exactly what the shader computes (apart from the lacy texture inside a white cap, which only changes its brightness).

**Waves.** The sea is a sum of travelling sine waves ("components"), each a tuple ``(amp, dx, dy, k, phase)`` – the
same tuple ``surroundings._waves`` always returned::

    height(x, y, t) = sum  amp * sin(k * (dx * x + dy * y) + phase - omega * t),   omega = sqrt(g * k)  (deep water)

The amplitudes come from a wind-wave **spectrum**:

* JONSWAP (Hasselmann et al. 1973, "Measurements of wind-wave growth and swell decay during the Joint North Sea
  Wave Project", Dt. Hydrogr. Z. A8(12)) for a sea limited by its fetch (``FETCH`` = 100 km, a typical North Sea
  fetch): alpha = 0.076 X^-0.22, omega_p = 22 (g / U10) X^-0.33, X = g F / U10^2, peak enhancement gamma = 3.3;
* Pierson–Moskowitz (Pierson & Moskowitz 1964, J. Geophys. Res. 69(24)) once the sea is fully developed:
  alpha = 0.0081, omega_p = 0.877 g / U19.5, gamma = 1; U19.5 = 1.026 U10 (Stewart 2008, "Introduction to Physical
  Oceanography", ch. 16). Its significant wave height is Hs = 0.21 U19.5^2 / g.

  gamma eases from 3.3 to 1 as the fetch-limited peak approaches the fully developed one (our choice, so the height
  grows smoothly with the wind instead of jumping where the two forms meet).

The directions spread round the wind with the cos-2s law of Mitsuyasu et al. (1975, J. Phys. Oceanogr. 5(4)):
D(theta) ~ cos^(2s)((theta - theta_wind) / 2), s = 10 (omega / omega_p)^5 below the peak and 10 (omega /
omega_p)^-2.5 above it (s_max = 10: wind waves, as Goda recommends) – the waves near the peak run with the wind,
short ones go every way, so crests are short and nothing lines up into stripes. ``N_COMPONENTS`` = 28 frequencies
between 0.6 and 5 times the peak, each at a random place in its band, a random direction drawn from the spreading
law and a random phase (seeded: the same sea every time). The bands follow 70 % sqrt(S) + 30 % even in log: most
components sit near the peak, so no two or three waves carry the height (about 16 equal waves' worth), and the
short ones are close enough together that none carries more than a tenth of the slope (a single short wave showed
as parallel ripples). The field's correlation with itself 124 m or 1 km away stays low (``correlation``); no
visible repeat from any height. Ripples shorter than the shortest component are the shader's (a noise bump near
the camera; not part of the height or the foam).

At Calm (Beaufort 3, 4.4 m/s) this gives Hs 0.43 m and 17 m waves (the sea is fully developed); at Rough
(Beaufort 6, 12.3 m/s) Hs 2.4 m and 66 m waves – today's Rough sea had Hs ~2.3 m and 70 m waves; Beaufort 9 gives
Hs 4.2 m. (The WMO's "probable" heights for open ocean are 0.6, 3 and 7 m: a 100 km fetch is a smaller sea.)

**One description of a sea (task 0401, study 0396's S1).** A :class:`Spec` holds everything a sea can be set to –
the wind sea's significant height ``hs`` (0 … 20 m), peak period ``tp`` and peakedness ``gamma``, its direction and
crest length (``spread``), up to two swells (:class:`Swell`), the water depth, a current, the sharp crests
(``chop``), the seed and the look's numbers. ``sines(spec)`` makes its rows – ``N_SPEC`` = 64 travelling sine waves,
each row ``(amp, dx, dy, k, phase, omega)``: **the row carries its own frequency**, so a row's phase is
``k (dx x + dy y) + phase - omega t``. Today's Calm / Rough / From the wind stay the 28 rows of ``components`` (five
numbers; their omega is sqrt(g k)) – every reader takes both (``row_omega``).

* Spectrum: JONSWAP from Hs, Tp, gamma (the shape above, scaled so 4 sqrt(m0) = Hs exactly), times the TMA factor
  phi = tanh^2(kh) / (1 + 2kh / sinh 2kh) in water of depth h (Bouws et al. 1985, "Similarity of the wind wave
  spectrum in finite depth water", J. Geophys. Res. 90(C1); Kitaigorodskii et al. 1975) – the typed Hs is kept.
  The app's own wind sea typed back as Hs + Tp + gamma (``wind_sea``) is the same spectrum.
* Finite depth: omega^2 = g k tanh(k h) (``k_of`` by Newton, ``omega_of``): in 8 m of water an 8 s wave is ~65 m long
  instead of 100 m.
* Current U: omega = omega(k) + k (d . U) (Doppler; a uniform current, no refraction): a 5.5 s wave seen from a fixed
  point lasts 4.7 s on a 1.5 m/s current with it, 6.7 s against it.
* Swells: their own rows (``SWELL_ROWS`` each), a narrow spectrum (gamma 5) and long crests (cos-2s, s ~ 60).
* Directions: the cos-2s spreading above with ``spread`` as s at the peak (10 = a wind sea, 2 = very confused, 25 and
  more = long crests).

**Sharp crests (the crest push).** The drawn surface moves each point of the still water sideways towards the crests
(Gerstner, Tessendorf 2001): a rest point (x0, y0) is drawn at::

    (x0, y0) + D,  D = +lam sum amp (dx, dy) cos(phase),  height h(x0, y0, t)

(Before task 0404 the sign was minus, which drew sharp troughs and broad crests.) The push squeezes the water
at a crest: its strain dD/dx0 = -lam sum amp k sin(phase) (d d^T) is most negative where sin(phase) = 1. ``lam`` =
``chop`` x ``chop_limit(rows)`` – the largest push for which the surface never folds (the strain's most negative
eigenvalue times lam stays above -0.85 at its worst – the largest of many points and moments, or its mean + 6.5
standard deviations: the Jacobian of the drawn surface stays above 0.15). The FFT detail tiles of the finer sea
(task 0404, ``core/sea_detail.py``) push the same way.

**Height, slope and the water's speed at a world point exactly as drawn** (:class:`Drawn`): the rest point whose
drawn place is (x, y) is found by Newton steps on x0 + D(x0) = x (its 2 x 2 Jacobian I + dD/dx0; 4 steps reach
micrometres), then read there. The slope is the drawn surface's own (the cross product of its two tangents); the
water's speed is the linear orbital velocity (amp omega' cosh(k(z + h)) / sinh(kh), omega' = omega - k (d . U) the
frequency in the water; deep: amp omega' e^(kz)) plus the current. The geometry draws the waves of 1 m and longer
(``DRAWN_FROM``); the shader the rest (millimetres).

**The three ways of naming a sea.** Beaufort (``wind_sea``: Hs, Tp, gamma of the app's wind spectrum over a fetch;
``beaufort_of`` back), the WMO / Douglas sea state 0 … 9 (``WMO``, ``sea_state_code``, ``from_sea_state``: the middle
of its Hs range, Tp = 4.5 sqrt(Hs), DNV-RP-C205's range is 3.6 … 5 sqrt(Hs)), and Hs + Tp typed in. A typed Hs / Tp
steeper than a sea can be (2 pi Hs / (g Tp^2) above 1/15 at Tp <= 8 s … 1/25 from 15 s, DNV-RP-C205) gets a warning
(``steepness_warning``), never a refusal.

**White caps.** The share of the sea covered by white caps follows Monahan & O'Muircheartaigh (1980, "Optimal
power-law description of oceanic whitecap coverage dependence on wind speed", J. Phys. Oceanogr. 10(12),
2094-2099): W = 3.84e-6 U10^3.41 (W as a fraction; about 0.06 % at Beaufort 3, 2 % at Beaufort 6, 16 % at
Beaufort 9). Where on the sea they are is a **foam field** F(x, y, t), roughly a standard normal variable:

    F = (w_q q + w_c c + w_p P + w_s S) / N

* q = height / sigma_height – the crests of the waves;
* c = downward acceleration / sigma (sum amp min(omega, 2.5 omega_p)^2 sin(...)) – steep, sharp crests (a wave
  breaks when its crest accelerates downward faster than a fraction of g: Longuet-Higgins 1969; Snyder & Kennedy
  1983 built whitecap models on it); this term carries the shorter waves riding on the long crests (capped at 2.5 x
  the peak frequency: a ripple's sharpness does not make a white cap, and the shortest waves would draw dashes);
* P = a patch field: six slow cosines of 0.5–1.8 wavelengths that drift with the wind (3 % of the wind speed, the
  foam's drift) and change in 5–10 s – groups of breaking crests appear, live a few seconds and fade;
* S = streaks along the wind (four cosines whose crests lie within ±10° of the wind, 6–27 m apart, each wandering
  sideways – its phase bent by a slow sine along the wind – so the lines meander and break up), weight 0 below
  Beaufort 6.5 rising to 0.6 at Beaufort 8 (wind streaks are a gale's mark on the Beaufort scale);
* N makes F's variance 1 (q and c are correlated: their covariance is in N).

No Blender noise is used in F: Python and the shader give the same numbers. A point is white where
``foam = smoothstep(threshold, threshold + EDGE, F)`` and "covered" where foam >= 0.5;
:func:`foam_threshold` is calibrated by sampling F over 3 km x 3 km and ten minutes so the covered share equals
Monahan's W. The shader multiplies the white by a lacy texture (brightness only).
"""

from __future__ import annotations

import functools
import math
import random
from dataclasses import dataclass

import numpy as np

from . import units_text as ut

G = 9.81
# task 0405: the drawn sea's rings follow the scene camera (its place on the water snapped to FOLLOW_SNAP, so the points
# do not swim), and the far sea bends down by the earth's curve: z = -max(0, d - flat)^2 / (2 EARTH_RADIUS), d from the
# rings' centre, flat = the centre's distance from the machine + 1.6 x the waves' reach (machine and camera on flat
# water). The world's sky goes on SKY_BELOW under the horizontal (its ground only below that), so it meets the curved
# sea at the true horizon, sqrt(2 h / R) under the eye – 0.25° at 60 m, up to 0.5° at 240 m. (The old rim rose 400 m: a
# camera saw it above its eye, and reflected there the world's grey ground – the grey band of study 0396.)
EARTH_RADIUS = 6_371_000.0                  # m
FOLLOW_SNAP = 0.5                           # m
SKY_BELOW = math.sin(math.radians(0.5))     # the world's ground starts this far (z of a unit direction) below 0
STATES = {"CALM": 3.0, "ROUGH": 6.0}       # the sea's two quick choices as Beaufort forces
DEFAULT_TOWARD = 0.0                       # degrees from +x the wind sea runs towards at Calm / Rough: from the bow
#                                            (a working vessel keeps its bow into the weather; the vessel lies along x)
FETCH = 100_000.0                          # m
N_COMPONENTS = 28
SEED = 107                                  # (the vessel motion tables of task 0085 hold with it: tests)
OMEGA_LO, OMEGA_HI = 0.6, 5.0              # the components' range, x the peak frequency
EVEN_SHARE = 0.3                           # share of the bands spread evenly in log (the rest follows sqrt(S))
S_MAX = 10.0                               # cos-2s spreading at the peak
U195 = 1.026                               # U19.5 / U10
ALPHA_PM = 0.0081
GAMMA_J = 3.3

# white caps
MONAHAN_A, MONAHAN_B = 3.84e-6, 3.41
EDGE = 0.35                                # soft edge of a white cap, in units of F
W_Q, W_C, W_P = 0.75, 0.6, 0.8             # weights of crest height, crest sharpness, patches
CREST_CAP = 2.5                            # crest sharpness counts waves up to this x the peak frequency
PATCH_N = 6
PATCH_LENGTHS = (0.5, 0.65, 0.85, 1.1, 1.4, 1.8)     # x the peak wavelength
PATCH_PERIODS = (5.0, 6.3, 7.1, 8.2, 9.0, 10.0)      # s: how fast a patch changes
DRIFT = 0.03                               # foam drifts at 3 % of the wind speed
STREAK_SPACING = (6.0, 10.0, 17.0, 27.0)   # m between wind streaks
STREAK_MEANDER = (45.0, 90.0)              # m: a streak wanders sideways over this length along the wind
STREAK_MAX = 0.6                           # the streaks' weight in F at full strength
STREAK_FROM, STREAK_FULL = 6.5, 8.0        # Beaufort
THRESHOLD_MAX = 8.0                        # no white caps at all

# one description of a sea (task 0401)
N_SPEC = 64                                # rows of a Spec's sea (the wind sea + its swells)
SWELL_ROWS = 12                            # rows per swell (a narrow spectrum: 12 carry it within 5 %)
HS_MAX = 20.0                              # m: WMO sea state 9 "Phenomenal" (14–20 m), Beaufort 12
TP_RANGE = (0.5, 25.0)                     # s
DRAWN_FROM = 1.0                           # m: the geometry draws waves this long and longer (the shader the rest)
SWELL_RANGE = (0.7, 2.5)                   # a swell's rows: x its peak frequency
JITTER = (0.4, 0.6)                        # a Spec's wave sits in the middle fifth of its band (its band's energy)
MEASURE_SMOOTH = 0.06                      # measuring Tp back: the spectrum smoothed over 6 % of the frequency
CHOP_SIGMAS = 6.5                          # … or its mean + this many standard deviations, if larger
CHOP_SAFETY = 0.85                         # the push's largest strain at full chop (Jacobian >= 0.15: no fold)

# colours (linear RGB)
DEEP = (0.0045, 0.020, 0.028)              # deep water seen from above: dark blue-green (the North Sea)
SCATTER = (0.016, 0.085, 0.075)            # light through the thin top of a crest (added, scaled by the crest)
FOAM = (0.80, 0.83, 0.85)                  # white caps, hull foam and the wake
ROUGHNESS = (0.02, 0.09)                   # the water's gloss near the camera … at 3 km (smaller waves average out)


# ---------------------------------------------------------------------------
# wind
# ---------------------------------------------------------------------------

def bft_to_ms(bft: float) -> float:
    from .weather import bft_to_ms as f
    return f(bft)


# ---------------------------------------------------------------------------
# the spectrum
# ---------------------------------------------------------------------------

def peak(u10: float, fetch: float | None = FETCH) -> tuple[float, float, float]:
    """(omega_p rad/s, alpha, gamma) of the sea in a wind of ``u10`` m/s; ``fetch`` None: fully developed."""
    u = max(float(u10), 0.3)
    wp_pm = 0.877 * G / (U195 * u)
    if fetch is None:
        return wp_pm, ALPHA_PM, 1.0
    x = G * float(fetch) / (u * u)
    wp_j = 22.0 * G / u * x ** -0.33
    if wp_j <= wp_pm:
        return wp_pm, ALPHA_PM, 1.0
    alpha = max(0.076 * x ** -0.22, ALPHA_PM)
    ease = min(max((wp_j / wp_pm - 1.0) / 0.5, 0.0), 1.0)
    return wp_j, alpha, 1.0 + (GAMMA_J - 1.0) * ease


def spectrum(omega, u10: float, fetch: float | None = FETCH):
    """Energy spectrum S(omega) (m^2 s) of the sea in a wind of ``u10`` m/s."""
    w = np.maximum(np.asarray(omega, float), 1e-6)
    wp, alpha, gamma = peak(u10, fetch)
    sig = np.where(w <= wp, 0.07, 0.09)
    r = np.exp(-((w - wp) ** 2) / (2.0 * sig * sig * wp * wp))
    return alpha * G * G * w ** -5 * np.exp(-1.25 * (wp / w) ** 4) * gamma ** r


def hs_pm(u10: float) -> float:
    """Significant wave height of a fully developed sea (Pierson–Moskowitz): 0.21 U19.5^2 / g."""
    return 4.0 * math.sqrt(ALPHA_PM / 1.25 / 4.0 / 0.877 ** 4) * (U195 * u10) ** 2 / G


def hs_spectrum(u10: float, fetch: float | None = FETCH) -> float:
    """Hs = 4 sqrt(m0) of the continuous spectrum."""
    wp = peak(u10, fetch)[0]
    w = np.geomspace(0.3 * wp, 40.0 * wp, 20000)
    return 4.0 * math.sqrt(float(np.trapezoid(spectrum(w, u10, fetch), w)))


def spreading_s(omega: float, wp: float) -> float:
    r = omega / wp
    return S_MAX * (r ** 5 if r < 1.0 else r ** -2.5)


def _draw_direction(rng: random.Random, s: float) -> float:
    """An angle (rad, from the mean direction) drawn from cos^(2s)(theta / 2) by its inverse cumulative sum."""
    th = np.linspace(-math.pi, math.pi, 721)
    d = np.cos(th / 2.0) ** (2.0 * max(s, 0.05))
    cdf = np.cumsum(d)
    cdf /= cdf[-1]
    return float(np.interp(rng.random(), cdf, th))


def _bands(u: float, fetch: float | None, n: int) -> np.ndarray:
    """Band edges between 0.6 and 5 x the peak: each holds the same share of a density that is 70 % sqrt(S) and
    30 % even in log (most bands near the peak, yet short waves close enough together)."""
    wp = peak(u, fetch)[0]
    w = np.geomspace(OMEGA_LO * wp, OMEGA_HI * wp, 4000)
    d1 = np.sqrt(spectrum(w, u, fetch))
    d2 = 1.0 / w
    d = (1.0 - EVEN_SHARE) * d1 / np.trapezoid(d1, w) + EVEN_SHARE * d2 / np.trapezoid(d2, w)
    cdf = np.concatenate([[0.0], np.cumsum((d[1:] + d[:-1]) / 2.0 * np.diff(w))])
    return np.interp(np.linspace(0.0, 1.0, n + 1), cdf / cdf[-1], w)


@functools.lru_cache(maxsize=64)
def _components(wind_bft: float, toward_deg: float, seed: int, n: int, fetch: float | None) -> tuple:
    u = bft_to_ms(wind_bft)
    if u <= 0.05:
        return ()
    wp, _alpha, _gamma = peak(u, fetch)
    rng = random.Random(seed)
    edges = _bands(u, fetch, n)
    base = math.radians(toward_deg)
    out = []
    for i in range(n):
        lo, hi = edges[i], edges[i + 1]
        w = lo + (hi - lo) * rng.random()
        amp = math.sqrt(2.0 * float(spectrum(w, u, fetch)) * (hi - lo))
        ang = base + _draw_direction(rng, spreading_s(w, wp))
        ph = rng.uniform(0.0, 2.0 * math.pi)
        out.append((amp, math.cos(ang), math.sin(ang), w * w / G, ph))
    return tuple(out)


def components(wind_bft: float, toward_deg: float = DEFAULT_TOWARD, seed: int = SEED, n: int = N_COMPONENTS,
               fetch: float | None = FETCH) -> list[tuple[float, float, float, float, float]]:
    """The sea's waves in a wind of Beaufort ``wind_bft`` blowing towards ``toward_deg`` (degrees from +x):
    ``n`` tuples (amp m, dx, dy, k 1/m, phase rad), longest first. The same arguments give the same sea."""
    return list(_components(round(float(wind_bft), 4), round(float(toward_deg), 4) % 360.0, int(seed), int(n),
                            None if fetch is None else float(fetch)))


def of_state(state: str, wind_bft: float | None = None, toward_deg: float | None = None) -> list[tuple]:
    """The waves of a sea state: CALM / ROUGH (fixed: Beaufort 3 / 6, the default direction) or WIND (the given
    strength and direction)."""
    if state == "WIND" and wind_bft is not None:
        return components(wind_bft, DEFAULT_TOWARD if toward_deg is None else toward_deg)
    return components(STATES.get(state, STATES["CALM"]), DEFAULT_TOWARD)


def correlation(comps, lag_x: float, lag_y: float) -> float:
    """The sea's height correlated with itself ``(lag_x, lag_y)`` metres away (same moment): 1 = the same."""
    e = sum(c[0] * c[0] for c in comps)
    if e <= 0.0:
        return 0.0
    return sum(c[0] * c[0] * math.cos(c[3] * (c[1] * lag_x + c[2] * lag_y)) for c in comps) / e


def omega(k: float) -> float:
    return math.sqrt(G * k)


def row_omega(row) -> float:
    """The frequency (rad/s) a row's phase turns at: its own (a ``Spec``'s rows: depth, current) or, for the five
    numbers of ``components``, deep water's sqrt(g k) – the same expression as always (Calm / Rough unchanged)."""
    return float(row[5]) if len(row) > 5 else math.sqrt(G * row[3])


def hs(comps) -> float:
    """Significant wave height 4 sigma of a set of components."""
    return 4.0 * math.sqrt(sum(a * a for a, *_ in comps) / 2.0)


def peak_wavelength(comps) -> float:
    """Wavelength (m) of the component with the most energy."""
    if not comps:
        return 0.0
    k = max(comps, key=lambda c: c[0] * c[0] / max(c[3], 1e-9) ** 0.5)[3]
    return 2.0 * math.pi / k


def mean_direction(comps) -> tuple[float, float]:
    """Energy-weighted direction the waves run in (unit x, y); +x without waves."""
    vx = sum(c[0] * c[0] * c[1] for c in comps)
    vy = sum(c[0] * c[0] * c[2] for c in comps)
    n = math.hypot(vx, vy)
    return (vx / n, vy / n) if n > 1e-12 else (1.0, 0.0)


# ---------------------------------------------------------------------------
# height and slope
# ---------------------------------------------------------------------------

def _phase(x, y, t, c):
    return c[3] * (c[1] * x + c[2] * y) + c[4] - row_omega(c) * t


def height(x, y, t, comps):
    """Height of the sea (m) at (x, y) (m, the sea's own coordinates) and time t (s)."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    h = np.zeros(np.broadcast(x, y, t).shape)
    for c in comps:
        h += c[0] * np.sin(_phase(x, y, t, c))
    return h


def slope(x, y, t, comps):
    """(dh/dx, dh/dy) at (x, y, t). The water's normal is (-dh/dx, -dh/dy, 1) normalised."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    sx = np.zeros(np.broadcast(x, y, t).shape)
    sy = np.zeros_like(sx)
    for c in comps:
        cs = c[0] * c[3] * np.cos(_phase(x, y, t, c))
        sx += cs * c[1]
        sy += cs * c[2]
    return sx, sy


def acceleration(x, y, t, comps):
    """Downward acceleration of the surface (m/s^2): positive at crests, large at sharp ones (every wave; the foam
    field caps it, see ``foam_field``)."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    out = np.zeros(np.broadcast(x, y, t).shape)
    for c in comps:
        w2 = c[5] * c[5] if len(c) > 5 else G * c[3]
        out += c[0] * w2 * np.sin(_phase(x, y, t, c))
    return out


# ---------------------------------------------------------------------------
# one description of a sea (task 0401): Spec -> rows that carry omega, the crest push, the sea as drawn
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Swell:
    """A swell from a far storm: its own rows, a narrow spectrum and long crests."""
    hs: float                                  # m
    tp: float                                  # s
    toward: float                              # degrees from +x the swell runs towards
    spread: float = 60.0                       # cos-2s s at the peak: 60–80 = long crests
    gamma: float = 5.0                         # a swell's spectrum is narrow


@dataclass(frozen=True)
class Spec:
    """Everything a sea can be set to (study 0396's controls). ``hs`` / ``tp`` / ``gamma`` / ``toward`` / ``spread``:
    the wind sea (``hs`` 0 = swell only); ``swells``: up to two :class:`Swell`; ``depth`` m (0 = deep water);
    ``current`` (m/s, degrees from +x it flows towards); ``chop`` 0 … 1 = the share of the largest crest push that
    never folds; ``height_scale`` a look (every drawn height x this; the numbers shown stay the real ones); ``ripples``
    and ``foam`` the shader's small ripples and white caps x this; ``wind_bft`` the wind the sea came from (the white
    caps, the spray; None = worked out from Hs); ``rogue`` stays None (one bigger wave: task 0406); ``colours`` the
    water's deep and crest colours of an ocean type (task 0402, ``core/sea_types.py``; None = the North Sea's). Hs past
    ``HS_MAX`` or a period outside ``TP_RANGE`` is brought into range (``warnings`` says so); a steep Hs / Tp is
    kept and warned about."""
    hs: float = 1.0
    tp: float = 5.5
    toward: float = DEFAULT_TOWARD
    spread: float = S_MAX
    gamma: float = GAMMA_J
    swells: tuple = ()
    depth: float = 0.0
    current: tuple = (0.0, 0.0)
    chop: float = 0.0
    seed: int = SEED
    height_scale: float = 1.0
    ripples: float = 1.0
    foam: float = 1.0
    wind_bft: float | None = None
    rogue: tuple | None = None
    colours: tuple | None = None               # task 0402: ((deep r, g, b), (scatter r, g, b)) of an ocean type; None =
    #                                            DEEP / SCATTER (the North Sea)

    def __post_init__(self):
        put = object.__setattr__
        put(self, "hs", min(max(float(self.hs), 0.0), HS_MAX))
        put(self, "tp", min(max(float(self.tp), TP_RANGE[0]), TP_RANGE[1]))
        put(self, "gamma", min(max(float(self.gamma), 1.0), 10.0))
        put(self, "spread", min(max(float(self.spread), 0.5), 150.0))
        put(self, "depth", max(float(self.depth), 0.0))
        put(self, "chop", min(max(float(self.chop), 0.0), 1.0))
        put(self, "swells", tuple(self.swells)[:2])
        put(self, "current", (float(self.current[0]), float(self.current[1])))


def systems(spec: Spec) -> list[tuple[float, float, float, float, float]]:
    """The sea's wave systems: (hs, tp, gamma, toward deg, spread) of the wind sea and each swell."""
    out = []
    if spec.hs > 0.0:
        out.append((spec.hs, spec.tp, spec.gamma, spec.toward, spec.spread))
    for sw in spec.swells:
        if sw.hs > 0.0:
            out.append((min(float(sw.hs), HS_MAX), min(max(float(sw.tp), *TP_RANGE[:1]), TP_RANGE[1]),
                        float(sw.gamma), float(sw.toward), float(sw.spread)))
    return out


def hs_total(spec: Spec) -> float:
    """Significant wave height of the whole sea (wind sea and swells): sqrt of the sum of squares."""
    return math.sqrt(sum(h * h for h, *_ in systems(spec)))


def current_vector(spec: Spec) -> tuple[float, float]:
    u, d = spec.current
    return u * math.cos(math.radians(d)), u * math.sin(math.radians(d))


def _wrap_deg(d: float) -> float:
    d = (float(d) + 180.0) % 360.0 - 180.0
    return 180.0 if d == -180.0 else d


def turned(spec: Spec, deg: float) -> Spec:
    """The same sea turned by ``deg`` degrees about the vertical (task 0403): the wind sea, both swells and the current
    (each direction + deg). 0 gives the same object. Used to put "Waves from 0°" on the bow whichever way it points."""
    deg = float(deg)
    if abs(_wrap_deg(deg)) < 1e-12:
        return spec
    from dataclasses import replace
    swells = tuple(replace(sw, toward=_wrap_deg(sw.toward + deg)) for sw in spec.swells)
    return replace(spec, toward=_wrap_deg(spec.toward + deg), swells=swells,
                   current=(spec.current[0], _wrap_deg(spec.current[1] + deg)))


MOTION_FIELDS = ("hs", "tp", "gamma", "toward", "spread", "swells", "depth", "current", "seed", "height_scale", "chop")


def motion_key(spec: Spec | None) -> str:
    """A short hash of what in a Spec moves things – the vessel, the sea cables (task 0403): the wave systems, their
    directions, depth, current, seed, the picture's height scale and the crest push (chop: it lowers the mean water
    the hull rides on, ``vessel_motion.set_down`` – found by the independent tester). Not the looks (ripples, foam,
    colours, the wind of the white caps): changing those rebuilds no rig and re-bakes no cable. '' for None (Custom)."""
    if spec is None:
        return ""
    import hashlib
    parts = []
    for f in MOTION_FIELDS:
        v = getattr(spec, f)
        if f == "swells":
            v = tuple((round(sw.hs, 6), round(sw.tp, 6), round(sw.toward, 6), round(sw.spread, 6), round(sw.gamma, 6))
                      for sw in v)
        elif f == "current":
            v = (round(v[0], 6), round(v[1], 6))
        elif isinstance(v, float):
            v = round(v, 6)
        parts.append(f"{f}={v!r}")
    return hashlib.md5("|".join(parts).encode()).hexdigest()[:8]


def k_of(omega_, depth: float = 0.0):
    """Wave number (1/m) of a wave of frequency ``omega_`` (rad/s, in the water) in water ``depth`` m deep (0: deep):
    omega^2 = g k tanh(k h), solved by Newton from the larger of the deep and the shallow answer."""
    w = np.asarray(omega_, float)
    k = w * w / G
    if depth and depth > 0.0:
        k = np.maximum(k, w / math.sqrt(G * depth))
        for _ in range(40):
            th = np.tanh(k * depth)
            f = G * k * th - w * w
            df = G * th + G * k * depth * (1.0 - th * th)
            step = f / df
            k = k - step
            if np.all(np.abs(step) <= 1e-13 * np.maximum(k, 1e-12)):
                break
    return k if k.ndim else float(k)


def omega_of(k, depth: float = 0.0):
    """Frequency (rad/s, in the water) of a wave of wave number ``k`` in water ``depth`` m deep (0: deep)."""
    k = np.asarray(k, float)
    w = np.sqrt(G * k * (np.tanh(k * depth) if depth and depth > 0.0 else 1.0))
    return w if w.ndim else float(w)


def wavelength(tp: float, depth: float = 0.0) -> float:
    """Length (m) of a wave of period ``tp`` s in water ``depth`` m deep."""
    return 2.0 * math.pi / float(k_of(2.0 * math.pi / float(tp), depth))


def tma(omega_, depth: float):
    """The TMA factor phi(omega, h) = tanh^2(kh) / (1 + 2kh / sinh 2kh): 1 in deep water."""
    w = np.asarray(omega_, float)
    if not depth or depth <= 0.0:
        return np.ones_like(w)
    kh = np.asarray(k_of(w, depth), float) * depth
    return np.tanh(kh) ** 2 / (1.0 + 2.0 * kh / np.sinh(np.minimum(2.0 * kh, 700.0)))


def _jonswap_shape(w, wp: float, gamma: float):
    sig = np.where(w <= wp, 0.07, 0.09)
    return w ** -5 * np.exp(-1.25 * (wp / w) ** 4) * gamma ** np.exp(-((w - wp) ** 2) / (2.0 * sig * sig * wp * wp))


@functools.lru_cache(maxsize=256)
def _jonswap_m0(tp: float, gamma: float, depth: float) -> float:
    wp = 2.0 * math.pi / tp
    ww = np.geomspace(0.25 * wp, 30.0 * wp, 8000)
    return float(np.trapezoid(_jonswap_shape(ww, wp, gamma) * tma(ww, depth), ww))


def jonswap(omega_, hs: float, tp: float, gamma: float = GAMMA_J, depth: float = 0.0):
    """S(omega) m^2 s: JONSWAP with peak period ``tp`` and peakedness ``gamma``, times the TMA factor in water
    ``depth`` m deep, scaled so that 4 sqrt(m0) = ``hs`` (a typed Hs stays the sea's Hs in any depth)."""
    w = np.maximum(np.asarray(omega_, float), 1e-6)
    wp = 2.0 * math.pi / float(tp)
    s = _jonswap_shape(w, wp, float(gamma)) * tma(w, depth)
    return s * (float(hs) / 4.0) ** 2 / _jonswap_m0(round(float(tp), 9), round(float(gamma), 9),
                                                   round(float(depth), 9))


def _s_at(omega_: float, wp: float, s_peak: float) -> float:
    r = omega_ / wp
    return s_peak * (r ** 5 if r < 1.0 else r ** -2.5)


def _cumulative(y, w):
    return np.concatenate([[0.0], np.cumsum((y[1:] + y[:-1]) / 2.0 * np.diff(w))])


def _system_rows(rng: random.Random, n: int, hs: float, tp: float, gamma: float, toward: float, s_peak: float,
                 depth: float, ux: float, uy: float, scale: float, swell: bool = False) -> list[tuple]:
    """``n`` rows of one wave system. A wind sea: bands between 0.6 and 5 x its peak frequency (70 % sqrt(S), 30 % even
    in log, as ``_bands``: short waves for the slopes); a swell: between 0.7 and 2.5 x (sqrt(S) only: its narrow peak
    gets the rows). Each band's wave carries the band's whole energy (amp = sqrt(2 x the band's integral of S): the
    rows' Hs is the spectrum's) and sits in the middle fifth of its band at random (so the rows' spectrum has its peak
    where the typed one has it); a direction from cos-2s, a random
    phase."""
    wp = 2.0 * math.pi / tp
    lo_f, hi_f, even = (SWELL_RANGE[0], SWELL_RANGE[1], 0.0) if swell else (OMEGA_LO, OMEGA_HI, EVEN_SHARE)
    w = np.geomspace(lo_f * wp, hi_f * wp, 6000)
    spec_w = jonswap(w, hs, tp, gamma, depth)
    d1 = np.sqrt(spec_w)
    d2 = 1.0 / w
    d = (1.0 - even) * d1 / np.trapezoid(d1, w) + even * d2 / np.trapezoid(d2, w)
    cdf = _cumulative(d, w)
    edges = np.interp(np.linspace(0.0, 1.0, n + 1), cdf / cdf[-1], w)
    energy = np.interp(edges, w, _cumulative(spec_w, w))
    base = math.radians(toward)
    rows = []
    for i in range(n):
        lo, hi = float(edges[i]), float(edges[i + 1])
        wi = lo + (hi - lo) * (JITTER[0] + (JITTER[1] - JITTER[0]) * rng.random())
        amp = math.sqrt(2.0 * max(float(energy[i + 1] - energy[i]), 0.0)) * scale
        ang = base + _draw_direction(rng, _s_at(wi, wp, s_peak))
        ph = rng.uniform(0.0, 2.0 * math.pi)
        k = float(k_of(wi, depth))
        dx, dy = math.cos(ang), math.sin(ang)
        rows.append((amp, dx, dy, k, ph, wi + k * (dx * ux + dy * uy)))
    return rows


def _row_counts(spec: Spec, n: int) -> list[int]:
    sy = systems(spec)
    if not sy:
        return []
    if spec.hs <= 0.0:                         # swell only: the rows shared between the swells
        return [n // len(sy) + (1 if i < n % len(sy) else 0) for i in range(len(sy))]
    m = min(SWELL_ROWS, max(n // 4, 1))
    return [n - m * (len(sy) - 1)] + [m] * (len(sy) - 1)


@functools.lru_cache(maxsize=64)
def _sines(spec: Spec, n: int) -> tuple:
    rng = random.Random(spec.seed)
    ux, uy = current_vector(spec)
    rows = []
    for j, ((hs_, tp_, gamma, toward, s_peak), m) in enumerate(zip(systems(spec), _row_counts(spec, n))):
        rows += _system_rows(rng, m, hs_, tp_, gamma, toward, s_peak, spec.depth, ux, uy, spec.height_scale,
                             swell=j > 0 or spec.hs <= 0.0)
    return tuple(rows)


def sines(spec: Spec, n: int | None = None) -> list[tuple[float, float, float, float, float, float]]:
    """The rows of a sea: ``n`` tuples (amp m, dx, dy, k 1/m, phase rad, omega rad/s) – the wind sea's first (longest
    first), then each swell's (``SWELL_ROWS`` each). omega is the frequency seen from a fixed point (depth and the
    current in it). Amplitudes include ``height_scale``. The same Spec gives the same rows."""
    return list(_sines(spec, N_SPEC if n is None else int(n)))


def rows_by_system(spec: Spec, n: int | None = None) -> list[list[tuple]]:
    """``sines(spec, n)`` split per wave system (wind sea first, then each swell), in the order of ``systems``."""
    n = N_SPEC if n is None else int(n)
    rows, out, i = sines(spec, n), [], 0
    for m in _row_counts(spec, n):
        out.append(rows[i:i + m])
        i += m
    return out


def seen_period(spec: Spec, tp: float, toward: float) -> float:
    """The period (s) a wave system of peak period ``tp`` running towards ``toward`` shows at a fixed point: its peak
    wave's frequency plus k (d . U) of the current (Doppler)."""
    w = 2.0 * math.pi / float(tp)
    k = float(k_of(w, spec.depth))
    ux, uy = current_vector(spec)
    d = math.radians(toward)
    return 2.0 * math.pi / (w + k * (math.cos(d) * ux + math.sin(d) * uy))


# ---- the finer sea's short waves (task 0404, ``core/sea_detail.py``) -----------------------------------------------

def detail_from(spec: Spec) -> float:
    """The frequency (rad/s, in the water) where the rows of the wind sea stop (``OMEGA_HI`` x its peak): the finer
    sea's FFT tiles hold the waves above it, so nothing is counted twice. 0 for a sea of swells only (no short wind
    waves: no tiles)."""
    if spec.hs <= 0.0:
        return 0.0
    return OMEGA_HI * 2.0 * math.pi / spec.tp


def group_speed(k, depth: float = 0.0):
    """d omega / d k (m/s) of waves of wave number ``k`` in water ``depth`` m deep (0: deep)."""
    k = np.maximum(np.asarray(k, float), 1e-12)
    if not depth or depth <= 0.0:
        return 0.5 * np.sqrt(G / k)
    kh = np.minimum(k * depth, 350.0)
    w = np.sqrt(G * k * np.tanh(kh))
    return 0.5 * w / k * (1.0 + 2.0 * kh / np.sinh(np.minimum(2.0 * kh, 700.0)))


def _spread_norm(s):
    """1 / the integral of cos^(2s)(theta / 2) over a turn: Gamma(s + 1) / (2 sqrt(pi) Gamma(s + 1/2))."""
    s = np.maximum(np.asarray(s, float), 0.05)
    lg = np.vectorize(math.lgamma)
    return np.exp(lg(s + 1.0) - lg(s + 0.5)) / (2.0 * math.sqrt(math.pi))


def density(spec: Spec, kx, ky):
    """The sea's directional wave-number spectrum F(kx, ky) (m^4): for every wave system S(omega) d omega/dk
    D(theta) / k – the same JONSWAP (TMA in shallow water) and cos-2s spreading the rows are drawn from, x
    ``height_scale`` squared – so the integral of F over the wave numbers is the sea's m0 = (Hs / 4)^2."""
    kx, ky = np.asarray(kx, float), np.asarray(ky, float)
    k = np.hypot(kx, ky)
    kk = np.maximum(k, 1e-12)
    w = np.asarray(omega_of(kk, spec.depth), float)
    cg = group_speed(kk, spec.depth)
    theta = np.arctan2(ky, kx)
    out = np.zeros_like(kk)
    for hs_, tp_, gamma, toward, s_peak in systems(spec):
        wp = 2.0 * math.pi / tp_
        r = w / wp
        sv = s_peak * np.where(r < 1.0, r ** 5, r ** -2.5)
        dth = (theta - math.radians(toward) + math.pi) % (2.0 * math.pi) - math.pi
        dd = np.cos(dth / 2.0) ** (2.0 * np.maximum(sv, 0.05)) * _spread_norm(sv)
        out += jonswap(w, hs_, tp_, gamma, spec.depth) * cg * dd / kk
    out[k <= 1e-12] = 0.0
    return out * spec.height_scale ** 2


# ---- the crest push ------------------------------------------------------------------------------------------------

def _strain(x, y, t, rows):
    """The push's strain per unit lam: -sum amp k sin(phase) (dx dx, dx dy, dy dy) – negative (squeezed) at a crest."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    jxx = np.zeros(np.broadcast(x, y, t).shape)
    jxy, jyy = np.zeros_like(jxx), np.zeros_like(jxx)
    for c in rows:
        sn = -c[0] * c[3] * np.sin(_phase(x, y, t, c))
        jxx += sn * c[1] * c[1]
        jxy += sn * c[1] * c[2]
        jyy += sn * c[2] * c[2]
    return jxx, jxy, jyy


def _chop_limit(rows: tuple, samples: int = 50000, seed: int = 3) -> float:
    if not rows:
        return 0.0
    r = np.random.default_rng(seed)
    x, y, t = r.uniform(0.0, 3000.0, samples), r.uniform(0.0, 3000.0, samples), r.uniform(0.0, 600.0, samples)
    jxx, jxy, jyy = _strain(x, y, t, rows)
    eig = -(jxx + jyy) / 2.0 + np.sqrt(((jxx - jyy) / 2.0) ** 2 + jxy * jxy)      # minus the most squeezing eigenvalue
    worst = max(float(eig.max()), float(eig.mean() + CHOP_SIGMAS * eig.std()))
    return CHOP_SAFETY / worst if worst > 0.0 else 0.0


@functools.lru_cache(maxsize=64)
def _chop_limit_cached(rows: tuple) -> float:
    return _chop_limit(rows)


def chop_limit(rows) -> float:
    """The largest crest push lam for which the drawn surface never folds: the push's largest stretch – the larger of
    its largest over 50,000 random points and moments (3 km x 3 km, 10 minutes) and its mean + ``CHOP_SIGMAS``
    standard deviations (a sea's rare worst moment lies beyond any sample: 300,000 other points went 33 % past the
    sample's largest on the Lake) – times lam stays at ``CHOP_SAFETY`` (Jacobian >= 0.15)."""
    return _chop_limit_cached(tuple(tuple(float(v) for v in r) for r in rows))


def push(x, y, t, rows, lam: float):
    """The sideways push (m) of the drawn surface at the rest point (x, y): +lam sum amp (dx, dy) cos(phase) – towards
    the crests (task 0404: the sign was minus before)."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    px = np.zeros(np.broadcast(x, y, t).shape)
    py = np.zeros_like(px)
    if lam:
        for c in rows:
            cs = c[0] * np.cos(_phase(x, y, t, c))
            px += lam * cs * c[1]
            py += lam * cs * c[2]
    return px, py


def rest_point(x, y, t, rows, lam: float, steps: int = 4):
    """The rest point (x0, y0) whose drawn place is the world point (x, y) at time t: Newton on x0 + D(x0) = x with
    the 2 x 2 Jacobian I + lam * strain (never singular: the push stays below the fold)."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    shape = np.broadcast(x, y, t).shape
    x0, y0 = np.broadcast_to(x, shape).copy(), np.broadcast_to(y, shape).copy()
    if not lam:
        return x0, y0
    for _ in range(steps):
        px, py = push(x0, y0, t, rows, lam)
        jxx, jxy, jyy = _strain(x0, y0, t, rows)
        a, b, d = 1.0 + lam * jxx, lam * jxy, 1.0 + lam * jyy
        rx, ry = x0 + px - x, y0 + py - y
        det = a * d - b * b
        x0 = x0 - (d * rx - b * ry) / det
        y0 = y0 - (a * ry - b * rx) / det
    return x0, y0


@dataclass(frozen=True)
class Drawn:
    """A sea as it is drawn: its rows, the crest push ``lam``, the depth and the current. Every reader of the water
    (floaters, vessel motion, cables, the PC check) asks one of these at a world point (x, y) in the sea's own
    coordinates (m) and a time t (s): the answers are the drawn surface's own."""
    rows: tuple
    lam: float = 0.0
    depth: float = 0.0
    current: tuple = (0.0, 0.0)              # (ux, uy) m/s

    def rest(self, x, y, t, steps: int = 4):
        return rest_point(x, y, t, self.rows, self.lam, steps)

    def height(self, x, y, t):
        """The water's height (m) at the world point (x, y) at time t, exactly as drawn."""
        x0, y0 = self.rest(x, y, t)
        return height(x0, y0, t, self.rows)

    def slope(self, x, y, t):
        """(dh/dx, dh/dy) of the drawn surface at the world point (x, y): from its two tangents (the push sharpens the
        crests and flattens the troughs)."""
        x0, y0 = self.rest(x, y, t)
        sx, sy = slope(x0, y0, t, self.rows)
        if not self.lam:
            return sx, sy
        jxx, jxy, jyy = (self.lam * v for v in _strain(x0, y0, t, self.rows))
        a, b, d = 1.0 + jxx, jxy, 1.0 + jyy
        det = a * d - b * b                  # the drawn slope = J^-T (sx, sy)
        return (d * sx - b * sy) / det, (a * sy - b * sx) / det

    def normal(self, x, y, t):
        """Unit normal (nx, ny, nz) of the drawn surface at the world point (x, y)."""
        sx, sy = self.slope(x, y, t)
        n = np.sqrt(sx * sx + sy * sy + 1.0)
        return -sx / n, -sy / n, 1.0 / n

    def velocity(self, x, y, t, z: float = 0.0):
        """The water's velocity (u, v, w) m/s at the world point (x, y), ``z`` m below the still water's level (z <= 0;
        0 = at the surface): linear orbital velocity of every row (finite depth: cosh / sinh; deep: e^(kz)) at the
        drawn surface's rest point, plus the current."""
        x0, y0 = self.rest(x, y, t)
        x0, y0, tt = (np.asarray(v, float) for v in (x0, y0, t))
        u = np.zeros(np.broadcast(x0, y0, tt).shape) + self.current[0]
        v = np.zeros_like(u) + self.current[1]
        w = np.zeros_like(u)
        z = min(float(z), 0.0)
        for c in self.rows:
            amp, dx, dy, k = c[:4]
            wi = row_omega(c) - k * (dx * self.current[0] + dy * self.current[1])      # in the water
            if self.depth and self.depth > 0.0:
                kh = min(k * self.depth, 350.0)
                kz = k * min(z + self.depth, self.depth)
                horiz = math.cosh(min(kz, 350.0)) / math.sinh(kh) if kh > 1e-9 else 0.0
                vert = math.sinh(min(kz, 350.0)) / math.sinh(kh) if kh > 1e-9 else 0.0
            else:
                horiz = vert = math.exp(k * z)
            p = _phase(x0, y0, tt, c)
            sn, cs = np.sin(p), np.cos(p)
            u += amp * wi * horiz * dx * sn
            v += amp * wi * horiz * dy * sn
            w += -amp * wi * vert * cs
        return u, v, w


def as_drawn(rows, lam: float = 0.0, depth: float = 0.0, current=(0.0, 0.0)) -> Drawn:
    """A :class:`Drawn` of given rows (today's Calm / Rough / From the wind: ``as_drawn(of_state(...))``)."""
    return Drawn(tuple(tuple(float(v) for v in r) for r in rows), float(lam), float(depth),
                 (float(current[0]), float(current[1])))


@functools.lru_cache(maxsize=64)
def _drawn(spec: Spec, n: int) -> Drawn:
    rows = _sines(spec, n)
    lam = spec.chop * chop_limit(rows) if spec.chop > 0.0 else 0.0
    return Drawn(rows, lam, spec.depth, current_vector(spec))


def drawn(spec: Spec, n: int | None = None) -> Drawn:
    """The sea of a Spec as it is drawn: ``sines(spec, n)`` and the crest push ``chop x chop_limit``."""
    return _drawn(spec, N_SPEC if n is None else int(n))


def geometry_rows(rows) -> list:
    """The rows the geometry draws (``DRAWN_FROM`` and longer; the shader draws the shorter ones as normals)."""
    return [r for r in rows if 2.0 * math.pi / r[3] >= DRAWN_FROM]


# ---- the three ways of naming a sea: Beaufort, sea state, Hs + Tp ----------------------------------------------

# WMO sea state code (Douglas sea scale): (name, Hs from, Hs to) m
WMO = (("Calm (glassy)", 0.0, 0.0), ("Calm (rippled)", 0.0, 0.1), ("Smooth (wavelets)", 0.1, 0.5),
       ("Slight", 0.5, 1.25), ("Moderate", 1.25, 2.5), ("Rough", 2.5, 4.0), ("Very rough", 4.0, 6.0),
       ("High", 6.0, 9.0), ("Very high", 9.0, 14.0), ("Phenomenal", 14.0, HS_MAX))
STEEP_SHORT, STEEP_LONG = 1.0 / 15.0, 1.0 / 25.0     # DNV-RP-C205: the steepest seas at Tp <= 8 s / >= 15 s


@functools.lru_cache(maxsize=512)
def _wind_sea(bft: float, fetch: float | None) -> tuple[float, float, float]:
    u = max(bft_to_ms(bft), 0.3)
    wp, _alpha, gamma = peak(u, fetch)
    return hs_spectrum(u, fetch), 2.0 * math.pi / wp, gamma


def wind_sea(bft: float, fetch: float | None = FETCH) -> tuple[float, float, float]:
    """(Hs m, Tp s, gamma) of the app's wind sea at Beaufort ``bft`` over ``fetch`` m (None = fully developed): the
    spectrum of ``peak`` / ``spectrum`` – typed back in as Hs + Tp + gamma it is the same spectrum."""
    b = round(min(max(float(bft), 0.0), 12.0), 4)
    if b <= 0.0:
        return 0.0, TP_RANGE[0], 1.0
    return _wind_sea(b, None if fetch is None else float(fetch))


def beaufort_of(hs: float, fetch: float | None = FETCH) -> float:
    """The Beaufort force whose wind sea over ``fetch`` has this Hs (0 … 12; a sea higher than Beaufort 12's: 12)."""
    hs = max(float(hs), 0.0)
    if hs <= 0.0:
        return 0.0
    if hs >= wind_sea(12.0, fetch)[0]:
        return 12.0
    lo, hi = 0.0, 12.0
    for _ in range(40):
        mid = (lo + hi) / 2.0
        if wind_sea(mid, fetch)[0] < hs:
            lo = mid
        else:
            hi = mid
    return round((lo + hi) / 2.0, 3)


def sea_state_code(hs: float) -> int:
    """WMO sea state 0 … 9 of a sea with this Hs (m)."""
    hs = max(float(hs), 0.0)
    for i, (_n, _lo, hi) in enumerate(WMO):
        if hs <= hi:
            return i
    return len(WMO) - 1


def sea_state_name(code: int) -> str:
    return WMO[int(min(max(int(code), 0), len(WMO) - 1))][0]


def tp_typical(hs: float) -> float:
    """A typical peak period (s) for an Hs when only the sea state is given: 4.5 sqrt(Hs) (between a young North Sea
    wind sea, ~4.0 sqrt(Hs), and a fully developed one, 4.94 sqrt(Hs))."""
    return min(max(4.5 * math.sqrt(max(float(hs), 0.0)), TP_RANGE[0]), TP_RANGE[1])


def from_sea_state(code: int) -> tuple[float, float]:
    """(Hs, Tp) of a WMO sea state: the middle of its Hs range, a typical Tp."""
    _n, lo, hi = WMO[int(min(max(int(code), 0), len(WMO) - 1))]
    hs_ = (lo + hi) / 2.0
    return hs_, tp_typical(hs_)


def sea_state_words(code: int) -> str:
    """'Rough – Hs 2.5–4 m, Tp 8 s' (task 0531): a sea state's name with its Hs range (the WMO sea state code 3700 /
    Douglas sea scale, ``WMO``) and the typical peak period of the middle of that range (``tp_typical``, 4.5 sqrt(Hs)).
    Units from ``core/offshore_units.py``."""
    from . import offshore_units as U
    code = int(min(max(int(code), 0), len(WMO) - 1))
    name, lo, hi = WMO[code]
    if hi <= 0.0:
        return f"{name} – Hs {ut.m(0.0, 0)}"
    hs_text = (f"Hs over {U.show('hs', lo, 2)}" if code == len(WMO) - 1 else f"Hs {U.span('hs', lo, hi)}")
    return f"{name} – {hs_text}, Tp {U.show('tp', from_sea_state(code)[1])}"


def hs_tp_words(hs: float, tp: float) -> str:
    """'Hs 3.2 m, Tp 8 s' (task 0531): the numbers of a sea as drawn."""
    from . import offshore_units as U
    return f"Hs {U.show('hs', hs)}, Tp {U.show('tp', tp)}"


def sea_state_of_beaufort(bft: float, fetch: float | None = FETCH) -> int:
    return sea_state_code(wind_sea(bft, fetch)[0])


def beaufort_of_sea_state(code: int, fetch: float | None = FETCH) -> float:
    return beaufort_of(from_sea_state(code)[0], fetch)


def steepness(hs: float, tp: float) -> float:
    """The sea's steepness 2 pi Hs / (g Tp^2) = Hs / its peak wavelength in deep water."""
    return 2.0 * math.pi * max(float(hs), 0.0) / (G * max(float(tp), 1e-3) ** 2)


def steepness_limit(tp: float) -> float:
    """The steepest a sea of peak period ``tp`` can be (DNV-RP-C205): 1/15 at Tp <= 8 s, 1/25 from 15 s, straight
    between."""
    tp = float(tp)
    if tp <= 8.0:
        return STEEP_SHORT
    if tp >= 15.0:
        return STEEP_LONG
    return STEEP_SHORT + (STEEP_LONG - STEEP_SHORT) * (tp - 8.0) / 7.0


def steepness_warning(hs: float, tp: float) -> str | None:
    """A plain line when a typed Hs / Tp is steeper than a sea can be (the panel shows it; nothing is refused), else
    None."""
    sp, lim = steepness(hs, tp), steepness_limit(tp)
    if sp <= lim + 1e-12:
        return None
    return (f"Hs {ut.m(float(hs), 1)} with Tp {float(tp):.1f} s is steeper than a real sea (1/{1 / sp:.0f}; waves break "
            f"from about 1/{1 / lim:.0f}) – the sea is drawn as typed")


def warnings(spec: Spec, typed_hs: float | None = None, typed_tp: float | None = None) -> list[str]:
    """Plain lines about a Spec the panel can show: a typed Hs or Tp brought into range, a sea too steep."""
    out = []
    if typed_hs is not None and float(typed_hs) > HS_MAX:
        out.append(f"Hs {ut.m(float(typed_hs), 1)} is higher than the highest sea (WMO 9, {ut.m(HS_MAX, 0)}): "
                   f"{ut.m(HS_MAX, 0)} is used")
    if typed_tp is not None and not TP_RANGE[0] <= float(typed_tp) <= TP_RANGE[1]:
        out.append(f"Tp {float(typed_tp):.1f} s is outside {TP_RANGE[0]:g} … {TP_RANGE[1]:g} s: "
                   f"{spec.tp:.1f} s is used")
    for hs_, tp_, *_r in systems(spec):
        w = steepness_warning(hs_, tp_)
        if w:
            out.append(w)
    return out


def from_wind(bft: float, fetch: float | None = FETCH, **kw) -> Spec:
    """A Spec of the app's wind sea at Beaufort ``bft`` over ``fetch`` (its Hs, Tp, gamma) with ``wind_bft`` set;
    ``kw``: any other field."""
    hs_, tp_, gamma = wind_sea(bft, fetch)
    kw.setdefault("wind_bft", float(bft))
    return Spec(hs=hs_, tp=tp_, gamma=gamma, **kw)


def from_beaufort_scale(bft: float, fetch: float | None = FETCH) -> tuple[float, float, int]:
    """Beaufort -> (Hs, Tp, WMO sea state)."""
    hs_, tp_, _g = wind_sea(bft, fetch)
    return hs_, tp_, sea_state_code(hs_)


def spec_bft(spec: Spec) -> float:
    """The wind of a Spec's sea for its white caps and spray: ``wind_bft`` or the Beaufort of its Hs."""
    if spec.wind_bft is not None:
        return float(spec.wind_bft)
    return beaufort_of(spec.hs if spec.hs > 0.0 else 0.0)


def peak_period(spec: Spec) -> float:
    """Tp of the whole sea: the period of the highest point of the summed spectra (wind sea and swells)."""
    w = np.linspace(0.15, 12.0, 30000)
    tot = np.zeros_like(w)
    for hs_, tp_, gamma, *_r in systems(spec):
        tot += jonswap(w, hs_, tp_, gamma, spec.depth)
    return float(2.0 * math.pi / w[int(np.argmax(tot))]) if tot.any() else 0.0


def measure(drawn_: Drawn, points=16, seconds: float = 1800.0, dt: float | None = None, seed: int = 3,
            drift: bool = True) -> dict:
    """Hs and Tp measured back from the drawn sea, as a wave buoy would: the height at ``points`` points over
    ``seconds`` (every ``dt``; None: 0.2 s, or a quarter of the shortest wave's period); Hs = 4 x the standard
    deviation, Tp = the peak of the averaged periodogram (Hann window) smoothed over ``MEASURE_SMOOTH`` of the
    frequency (a sum of sines is a spectrum of lines: its highest line alone wanders ±10 % round a broad peak).
    ``drift``: the buoys drift with the current – they read the periods
    in the water, the typed Tp; moored (False) they read the period the current's Doppler gives at a fixed point,
    which with a spread sea differs from row to row (a few rows near the peak: ±8 % on 0.6 m/s)."""
    r = np.random.default_rng(seed)
    pts = r.uniform(0.0, 3000.0, (int(points), 2))
    rows = drawn_.rows
    if dt is None:
        fastest = max((abs(row_omega(c)) for c in rows), default=1.0)
        dt = min(0.2, 2.0 * math.pi / fastest / 4.0)
    t = np.arange(0.0, float(seconds), float(dt))
    ux, uy = drawn_.current if drift else (0.0, 0.0)
    ser = np.array([height(px + ux * t, py + uy * t, t, rows) if not drawn_.lam else
                    drawn_.height(px + ux * t, py + uy * t, t) for px, py in pts])
    s = ser - ser.mean(axis=1, keepdims=True)
    n = s.shape[1]
    p = (np.abs(np.fft.rfft(s * np.hanning(n), axis=1)) ** 2).mean(axis=0)
    f = np.fft.rfftfreq(n, dt)
    f, p = f[1:], p[1:]
    lf = np.log(f)
    g = np.linspace(lf[0], lf[-1], 2000)
    kern = np.exp(-0.5 * ((g[:, None] - lf[None, :]) / MEASURE_SMOOTH) ** 2)
    sm = (kern @ p) / np.maximum(kern.sum(axis=1), 1e-300)        # the periodogram's average round each frequency
    return {"hs": 4.0 * float(s.std()), "tp": float(np.exp(-g[int(np.argmax(sm))]))}


def expected_tp(spec: Spec, system: int = 0, drift: bool = True) -> float:
    """The Tp :func:`measure` reads from a sea with the typed spectrum of wave system ``system`` (0 = the wind sea, or
    the first swell when there is none): the spectrum spread over its directions (cos-2s) – moored buoys
    (``drift`` False): moved by the current's Doppler to the frequency seen at a fixed point – and smoothed as
    ``measure`` smooths: the typed Tp as a buoy reads it."""
    hs_, tp_, gamma, toward, s_peak = systems(spec)[system]
    wp = 2.0 * math.pi / tp_
    w = np.geomspace(0.3 * wp, 6.0 * wp, 1200)
    th = np.linspace(-math.pi, math.pi, 181)
    ux, uy = (0.0, 0.0) if drift else current_vector(spec)
    k = np.asarray(k_of(w, spec.depth), float)
    e = jonswap(w, hs_, tp_, gamma, spec.depth) * np.gradient(w)
    s_w = np.array([max(_s_at(float(v), wp, s_peak), 0.05) for v in w])
    d = np.cos(th[None, :] / 2.0) ** (2.0 * s_w[:, None])
    d /= d.sum(axis=1, keepdims=True)
    ang = math.radians(toward) + th
    wa = w[:, None] + k[:, None] * (np.cos(ang) * ux + np.sin(ang) * uy)[None, :]
    wt = e[:, None] * d
    ok = wa > 1e-3
    lf = np.log(wa[ok] / (2.0 * math.pi))
    step = MEASURE_SMOOTH / 20.0
    edges = np.arange(lf.min() - 4 * MEASURE_SMOOTH, lf.max() + 4 * MEASURE_SMOOTH + step, step)
    hist, _ = np.histogram(lf, edges, weights=wt[ok])
    g = (edges[:-1] + edges[1:]) / 2.0
    kern = np.exp(-0.5 * (np.arange(-80, 81) * step / MEASURE_SMOOTH) ** 2)
    sm = np.convolve(hist / np.exp(g), kern, mode="same")      # energy per log f -> per f (a periodogram), smoothed
    return float(np.exp(-g[int(np.argmax(sm))]))


# the ten seas the owner picked in study 0396 (29 Nov 2026) in numbers: task 0402 makes them the ocean types (with their
# look, clarity and weather); here they are the test seas. (Beaufort, fetch m, swells, depth m, current, spread, chop)
STUDY_SEAS = {
    "NORTH_SEA": (5, 150_000, (Swell(0.6, 9.0, -60.0, 40),), 35.0, (0.6, 30.0), 10, 0.5),
    "ATLANTIC": (4, 200_000, (Swell(2.5, 13.0, 20.0, 60), Swell(0.8, 9.5, -50.0, 35)), 120.0, (0.0, 0.0), 10, 0.4),
    "BALTIC": (5, 60_000, (), 25.0, (0.0, 0.0), 8, 0.6),
    "HARBOUR": (3, 1_500, (Swell(0.08, 6.0, 90.0, 4),), 12.0, (0.0, 0.0), 2, 0.3),
    "FJORD": (2, 4_000, (), 200.0, (0.0, 0.0), 6, 0.2),
    "TROPICAL": (4, 300_000, (Swell(1.0, 11.0, 30.0, 50),), 30.0, (0.0, 0.0), 10, 0.4),
    "STORM": (9, 200_000, (Swell(2.0, 12.0, -30.0, 40),), 45.0, (0.8, 10.0), 8, 0.9),
    "GLASSY": (1, 10_000, (Swell(1.4, 12.0, 0.0, 75),), 80.0, (0.0, 0.0), 10, 0.2),
    "LAKE": (3, 3_000, (), 15.0, (0.0, 0.0), 8, 0.4),
    "SHALLOW": (5, 80_000, (Swell(0.6, 9.0, -60.0, 40),), 8.0, (0.4, 90.0), 8, 0.6),
}


def study_sea(name: str, **kw) -> Spec:
    """One of ``STUDY_SEAS`` as a Spec (``kw``: change any field)."""
    bft, fetch, swells, depth, current, spread, chop = STUDY_SEAS[name]
    base = dict(swells=swells, depth=depth, current=current, spread=spread, chop=chop)
    base.update(kw)
    return from_wind(bft, fetch, **base)


# ---------------------------------------------------------------------------
# white caps
# ---------------------------------------------------------------------------

def whitecap_coverage(u10: float) -> float:
    """Share of the sea covered by white caps (0 … 1) in a wind of ``u10`` m/s at 10 m: Monahan &
    O'Muircheartaigh (1980), W = 3.84e-6 U10^3.41."""
    u = max(float(u10), 0.0)
    return min(MONAHAN_A * u ** MONAHAN_B, 1.0)


def streak_weight(bft: float) -> float:
    b = (float(bft) - STREAK_FROM) / (STREAK_FULL - STREAK_FROM)
    b = min(max(b, 0.0), 1.0)
    return STREAK_MAX * b * b * (3.0 - 2.0 * b)


@dataclass(frozen=True)
class Term:
    """value = c_sin * sin(p) + c_cos * cos(p),  p = kx x + ky y + wt t + phase
    + m_amp * sin(m_kx x + m_ky y + m_wt t + m_phase)   (a streak's meander; 0 for the rest)"""
    kx: float
    ky: float
    wt: float
    phase: float
    c_sin: float
    c_cos: float
    m_amp: float = 0.0
    m_kx: float = 0.0
    m_ky: float = 0.0
    m_wt: float = 0.0
    m_phase: float = 0.0

    def angle(self, x, y, t):
        p = self.kx * x + self.ky * y + self.wt * t + self.phase
        if self.m_amp:
            p = p + self.m_amp * np.sin(self.m_kx * x + self.m_ky * y + self.m_wt * t + self.m_phase)
        return p


@dataclass(frozen=True)
class FoamField:
    terms: tuple            # Term rows: the sea's components first (sin), then patches and streaks (cos)
    sigma: float            # sigma of the height
    sigma_acc: float
    norm: float
    toward: tuple           # unit (x, y) the wind blows towards
    bft: float


def foam_field(comps, wind_bft: float, toward=None, seed: int = SEED) -> FoamField:
    """The foam field F of a sea (its terms; see the module's text). ``toward``: unit (x, y) of the wind, or a
    direction in degrees; None = the waves' own mean direction."""
    comps = list(comps)
    if toward is None:
        tx, ty = mean_direction(comps)
    elif isinstance(toward, (int, float)):
        tx, ty = math.cos(math.radians(toward)), math.sin(math.radians(toward))
    else:
        n = math.hypot(*toward) or 1.0
        tx, ty = toward[0] / n, toward[1] / n
    sig = math.sqrt(sum(a * a for a, *_ in comps) / 2.0) or 1.0
    k_cap = (CREST_CAP ** 2) * 2.0 * math.pi / max(peak_wavelength(comps), 0.1)      # (2.5 omega_p)^2 / g
    sharp = [G * min(c[3], k_cap) for c in comps]                                         # omega^2, capped
    sig_c = math.sqrt(sum((c[0] * w2) ** 2 for c, w2 in zip(comps, sharp)) / 2.0) or 1.0
    cov = sum(c[0] * c[0] * w2 for c, w2 in zip(comps, sharp)) / 2.0 / (sig * sig_c)
    ws = streak_weight(wind_bft)
    norm = math.sqrt(W_Q * W_Q + W_C * W_C + 2.0 * W_Q * W_C * cov + W_P * W_P + ws * ws)
    terms = []
    for c, w2 in zip(comps, sharp):
        a, dx, dy, k, ph = c[:5]
        e = a * (W_Q / sig + W_C * w2 / sig_c) / norm
        terms.append(Term(k * dx, k * dy, -row_omega(c), ph, e, 0.0))
    u = bft_to_ms(wind_bft)
    vx, vy = DRIFT * u * tx, DRIFT * u * ty
    lam = max(peak_wavelength(comps), 4.0)
    rng = random.Random(seed + 1)
    cp = W_P * math.sqrt(2.0 / PATCH_N) / norm
    for i in range(PATCH_N):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        kk = 2.0 * math.pi / (PATCH_LENGTHS[i] * lam)
        kx, ky = kk * math.cos(ang), kk * math.sin(ang)
        nu = 2.0 * math.pi / PATCH_PERIODS[i] * (1.0 if rng.random() < 0.5 else -1.0)
        terms.append(Term(kx, ky, -(kx * vx + ky * vy) - nu, rng.uniform(0.0, 2.0 * math.pi), 0.0, cp))
    if ws > 0.0:
        cs = ws * math.sqrt(2.0 / len(STREAK_SPACING)) / norm
        for d in STREAK_SPACING:
            ang = math.atan2(ty, tx) + math.pi / 2.0 + math.radians(rng.uniform(-10.0, 10.0))
            kk = 2.0 * math.pi / d
            kx, ky = kk * math.cos(ang), kk * math.sin(ang)
            km = 2.0 * math.pi / rng.uniform(*STREAK_MEANDER)
            mx, my = km * tx, km * ty
            terms.append(Term(kx, ky, -(kx * vx + ky * vy), rng.uniform(0.0, 2.0 * math.pi), 0.0, cs,
                              rng.uniform(1.2, 2.2), mx, my, -(mx * vx + my * vy), rng.uniform(0.0, 2.0 * math.pi)))
    return FoamField(tuple(terms), sig, sig_c, norm, (tx, ty), float(wind_bft))


def foam_value(x, y, t, field: FoamField):
    """F at (x, y, t): about a standard normal variable; high on steep crests in a patch."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    f = np.zeros(np.broadcast(x, y, t).shape)
    for tm in field.terms:
        p = tm.angle(x, y, t)
        if tm.c_sin:
            f += tm.c_sin * np.sin(p)
        if tm.c_cos:
            f += tm.c_cos * np.cos(p)
    return f


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def foam(x, y, t, wind_bft: float, comps, toward=None, threshold: float | None = None):
    """White caps 0 … 1 at (x, y, t) – exactly the shader's coverage (before its lacy texture)."""
    field = foam_field(comps, wind_bft, toward)
    th = foam_threshold(wind_bft) if threshold is None else threshold
    return smoothstep(th, th + EDGE, foam_value(x, y, t, field))


def _sample_points(n: int, seed: int, size: float = 3000.0, seconds: float = 600.0):
    r = np.random.default_rng(seed)
    return r.uniform(0.0, size, n), r.uniform(0.0, size, n), r.uniform(0.0, seconds, n)


def _normal_quantile(p: float) -> float:
    """x with P(Z > x) = p for a standard normal Z (bisection on erfc: no SciPy)."""
    lo, hi = -10.0, 40.0
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if 0.5 * math.erfc(mid / math.sqrt(2.0)) > p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


CALIBRATION_SAMPLES = 120_000


@functools.lru_cache(maxsize=256)
def _threshold(bft: float) -> float:
    w = whitecap_coverage(bft_to_ms(bft))
    if w <= 0.0:
        return THRESHOLD_MAX
    comps = components(bft)
    if not comps:
        return THRESHOLD_MAX
    field = foam_field(comps, bft)
    f = np.sort(foam_value(*_sample_points(CALIBRATION_SAMPLES, 7), field))
    n = len(f)
    floor = 30.0 / n                         # below this the sample's tail is too thin: go on as a normal tail
    if w >= floor:
        q = float(np.quantile(f, 1.0 - w))
    else:
        q = float(np.quantile(f, 1.0 - floor)) + _normal_quantile(w) - _normal_quantile(floor)
    return min(q - EDGE / 2.0, THRESHOLD_MAX)


def foam_threshold(bft: float) -> float:
    """The foam field's threshold at Beaufort ``bft``: the share of the sea with foam >= 0.5 is Monahan's
    coverage. Lower = more foam (``core/weather.derive`` writes it into the ``foam`` channel)."""
    return _threshold(round(min(max(float(bft), 0.0), 12.0), 2))


def coverage(bft: float, comps=None, threshold: float | None = None, n: int = 60_000, seed: int = 21) -> float:
    """The share of the sea with foam >= 0.5, measured on ``n`` random points (other points than the calibration's)."""
    comps = components(bft) if comps is None else comps
    if not comps:
        return 0.0
    field = foam_field(comps, bft)
    th = foam_threshold(bft) if threshold is None else threshold
    f = foam_value(*_sample_points(n, seed, 2500.0, 900.0), field)
    return float(np.mean(f >= th + EDGE / 2.0))


# ---------------------------------------------------------------------------
# hull foam and the wake (the shader's rules, for the web page and the tests)
# ---------------------------------------------------------------------------

KNOT = 0.514444                            # m/s
KELVIN = math.radians(19.47)               # half angle of a ship's wave pattern
ARMS = 0.22                                # how white the Kelvin arms are (the turbulent wake: 1)


HULL_FOAM_FULL = 49.0                      # m: sqrt(length x beam) of a hull with the full belt (120 x 20 m)
HULL_FOAM_POWER = 0.75                     # how the belt shrinks with a smaller hull (by eye: ~1.3 m round a RIB at 20 kn)


def hull_foam_share(length: float, beam: float) -> float:
    """The share (0 … 1) of ``hull_foam_width`` a hull of this length and beam at the waterline (m) makes (task 0804):
    1 from about 120 x 20 m, 0.15 for a 9 m boat – before, a boat of any size had a big ship's belt."""
    size = math.sqrt(max(float(length), 0.0) * max(float(beam), 0.0))
    return min((size / HULL_FOAM_FULL) ** HULL_FOAM_POWER, 1.0)


def hull_foam_width(bft: float, speed_knots: float = 0.0) -> float:
    """How far (m) foam reaches out from a big ship's hull at the waterline: a little in a calm sea, more in wind and
    at speed. A smaller hull: x ``hull_foam_share``."""
    return 0.6 + 0.55 * max(float(bft), 0.0) + 0.35 * max(float(speed_knots), 0.0)


def hull_foam_strength(bft: float, speed_knots: float = 0.0) -> float:
    """How white the hull foam is (0 … 1): faint in a calm sea, full from Beaufort 7 or at 6 knots."""
    return float(0.3 + 0.7 * max(smoothstep(1.5, 7.0, bft), smoothstep(0.0, 6.0, speed_knots)))


def wake(xb, y, half_beam: float, speed_knots: float):
    """Foam of the wake (0 … 1, before the texture) at ``xb`` metres behind the stern and ``y`` from the middle
    line: a turbulent band as wide as the hull that spreads and fades, and faint Kelvin arms at 19.5°."""
    xb, y = np.asarray(xb, float), np.abs(np.asarray(y, float))
    v = max(float(speed_knots), 0.0)
    if v <= 0.0:
        return np.zeros(np.broadcast(xb, y).shape)
    length = 12.0 * v + 20.0
    behind = xb > 0.0
    xp = np.maximum(xb, 0.0)
    w = half_beam * (0.85 + 0.09 * np.sqrt(xp))
    band = (1.0 - smoothstep(0.55 * w, w, y)) * np.exp(-xp / length)
    arm_d = np.abs(y - (half_beam + xp * math.tan(KELVIN)))
    arms = ARMS * (1.0 - smoothstep(0.0, 1.5 + 0.03 * xp, arm_d)) * np.exp(-xp / (0.7 * length))
    on = smoothstep(0.0, 2.0, v)
    return np.where(behind, np.maximum(band, arms) * on, 0.0)


# ---------------------------------------------------------------------------
# under the water (task 0081): the seabed, the water's clarity, the cut-away behind the stern
# ---------------------------------------------------------------------------
#
# The cut-away takes a box of water away behind the stern (air: the camera sees the cable and the seabed clearly).
# Round it lies a ring of water as a volume: whatever is seen through one of the box's walls – the hull below the
# waterline, the seabed further away, the cable beyond the box – fades into the water's own colour with its distance
# behind the wall. The volume only absorbs and glows (no scattering): a homogeneous medium, which Cycles works out in
# one step (no ray marching, no noise):
#
#     seen = behind * T + colour * (1 - T),   T = exp(-sigma * d),   sigma = 3 / clarity
#
# "Clarity" is the distance at which a thing behind water has faded to 5 % (e^-3) – roughly how far a diver sees.

CLARITY_RANGE = (2.0, 40.0)                # m: very murky … very clear (the slider's range)
CLARITY_FADED = 3.0                        # sigma * clarity: 5 % left at the clarity's distance
CUT_GROW = 4.0                             # the water ring reaches this x the clarity out from the box (e^-12: gone)
CUT_TOP = 0.08                             # m: the ring's top lies this much under the water's surface
CUT_EDGE = 0.12                            # m: the bright line along the top of the box's walls
CUT_DARK = (0.35, 40.0)                    # the box's walls darken with depth: this much at this depth (m)
SEABED_EXTENT = 1000.0                     # m round the model
SEABED_SINK = 0.06                         # m: in Detailed the plain seabed lies this much under the rippled patch
# the water's colour under water in full daylight (linear RGB, radiance): what a thing far behind a wall turns into.
# A North Sea green-blue; lighter than DEEP (the sea seen from above, mostly the sky's reflection on dark water).
UNDERWATER = (0.028, 0.115, 0.125)        # (task 0081, after the first demo pictures: clearer than the sea seen from
#                                           above – a cut-away shows the water as an illustration does)
NIGHT_LIGHT = 0.003                        # what is left of the light at night (the moon; the camera opens up)
OVERCAST_LIGHT = 0.45                      # a grey sky gives this share of a clear day's light
SAND = ((0.21, 0.175, 0.12), (0.11, 0.10, 0.075))   # the seabed: wet sand … silt (linear RGB)
RIPPLE_LENGTH = 0.9                        # m between sand ripples
RIPPLE_HEIGHT = 0.03                       # m: their amplitude (Detailed: real geometry; Simple: only the shading)


def absorption(clarity: float) -> float:
    """Absorption sigma (per metre) of water with this clarity (m): a thing at the clarity's distance has 5 % left."""
    c = min(max(float(clarity), 0.1), 1000.0)
    return CLARITY_FADED / c


def transmittance(distance, clarity: float):
    """What is left of a thing ``distance`` metres behind water: e^(-sigma d)."""
    return np.exp(-absorption(clarity) * np.maximum(np.asarray(distance, float), 0.0))


def fade(distance, clarity: float):
    """How far a thing ``distance`` metres behind water has faded into the water's colour: 1 - e^(-sigma d)."""
    return 1.0 - transmittance(distance, clarity)


def light_level(day: float = 1.0, clouds: float = 0.0) -> float:
    """The light under water, 1 = a clear day: ``day`` 0 (night) … 1 and the cloud cover (Weather & time's channels
    ``day`` and ``clouds``; the material works out the same formula from them)."""
    day = min(max(float(day), 0.0), 1.0)
    clouds = min(max(float(clouds), 0.0), 1.0)
    return day * (1.0 - (1.0 - OVERCAST_LIGHT) * clouds) + NIGHT_LIGHT


def sky_light(strength: float = 1.0, overcast: bool = False, elevation_deg: float = 45.0) -> float:
    """The same without Weather & time: the panel's Light strength, Sun or Overcast and the sun's height."""
    el = math.radians(min(max(float(elevation_deg), 0.0), 90.0))
    return max(float(strength), 0.0) * (OVERCAST_LIGHT if overcast else 1.0) * (0.3 + 0.7 * math.sin(el)) / (
        0.3 + 0.7 * math.sin(math.radians(45.0)))


def underwater_colour(light: float = 1.0) -> tuple[float, float, float]:
    """The water's colour (linear radiance) at this light level: dark at night."""
    return tuple(c * max(float(light), 0.0) for c in UNDERWATER)


def seen_through(behind, distance, clarity: float, light: float = 1.0):
    """What the camera sees of a thing (its own radiance ``behind``, RGB) ``distance`` metres behind a wall of the
    cut-away: behind * T + the water's colour * (1 - T)."""
    t = transmittance(distance, clarity)
    behind = np.asarray(behind, float)
    return behind * t + np.asarray(underwater_colour(light)) * (1.0 - t)


def seabed_ripples(x, y):
    """Height (m) of the sand ripples at (x, y) in the seabed's own coordinates (the shader's and the Detailed mesh's
    formula): crests across the current, slightly bent, longer swells of sand under them."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    k = 2 * math.pi / RIPPLE_LENGTH
    bend = 0.9 * np.sin(0.21 * y + 0.4) + 0.5 * np.sin(0.13 * x - 0.07 * y)
    r = np.sin(k * (0.96 * x + 0.28 * y) + bend)
    swell = 0.12 * np.sin(0.23 * x + 0.9) * np.sin(0.17 * y + 0.3)
    return RIPPLE_HEIGHT * r + swell


# ---- the ground in the cut-away (task 0148) -------------------------------------
# The soil section the cut-away shows under the seabed: layers from sand to clay, a look, not a soil report.
# ``(depth below the seabed where the layer starts (m), linear RGB)``.
SOIL_LAYERS = ((0.0, (0.21, 0.175, 0.12)),        # wet sand (the seabed's own colour)
               (4.0, (0.16, 0.135, 0.095)),       # dense sand
               (10.0, (0.095, 0.09, 0.075)),      # silt
               (18.0, (0.060, 0.068, 0.072)),     # soft grey clay
               (30.0, (0.115, 0.080, 0.058)))     # stiff brown clay
SOIL_WOBBLE = 1.2                                 # m: the layer boundaries wander up and down by this much (noise)
GROUND_MARGIN = 5.0                               # m of soil shown under the lowest part
GROUND_MIN = 8.0                                  # m: the least soil the cut shows
GROUND_MAX = 300.0
GROUND_TOP = 0.15                                 # m: the section's walls reach this far over the flat seabed
#                                                   (its ripples and swell, so no gap shows at the box's rim)


def soil_layer(depth, wobble=0.0) -> int:
    """Index of the layer at ``depth`` m under the seabed (``wobble`` m: the noise moving the boundary)."""
    d = float(depth) + float(wobble)
    return sum(1 for start, _c in SOIL_LAYERS[1:] if d > start)


def soil_colour(depth, wobble=0.0) -> tuple:
    """The soil's colour (linear RGB) at ``depth`` under the seabed: the shader's steps in plain Python."""
    return SOIL_LAYERS[soil_layer(depth, wobble)][1]


def ground_depth(lowest_z: float, seabed_z: float) -> float:
    """How deep the cut shows the ground (m under the seabed): to ``GROUND_MARGIN`` under the lowest point of the
    model, at least ``GROUND_MIN``, at most ``GROUND_MAX``."""
    return float(min(max(float(seabed_z) - float(lowest_z) + GROUND_MARGIN, GROUND_MIN), GROUND_MAX))


def reaches_ground(lowest_z: float, seabed_z: float) -> bool:
    """A part reaches below the seabed (more than 5 cm: the ripples are not a pile)."""
    return float(lowest_z) < float(seabed_z) - 0.05
