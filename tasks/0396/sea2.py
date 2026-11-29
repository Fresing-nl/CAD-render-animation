"""Study 0396 – the sea, round 2: a throw-away prototype of what ``core/sea.py`` could become (no Blender, NumPy).

Not part of the app; nothing imports it. It shows that every control of the study fits in ONE description of the sea
(``Spec``) from which both ways of drawing it come:

* ``sines(spec, n)``  – today's way (a sum of travelling sine waves), with finite depth, current and swells;
* ``Cascades(spec)``  – an FFT ocean: 2–3 square tiles of different sizes, each a seamless loop of ``loop`` seconds,
  baked frame by frame into images (displacement + slopes + foam) that Geometry Nodes and the shader read.

And the checks the study asks for: Hs and Tp measured back from the made sea, the choppiness cap (no loops), wave
groups, the occasional bigger wave, the spatial and temporal repeat.

Formulas (all public, textbook):
* JONSWAP from Hs, Tp, gamma: Goda (1988) beta_J form, then scaled so the spectrum's 4 sqrt(m0) is exactly Hs.
* Wind -> (Hs, Tp, gamma): ``core/sea.peak`` (JONSWAP fetch-limited, Pierson–Moskowitz fully developed) – unchanged.
* Finite depth: omega^2 = g k tanh(k h); TMA (Bouws et al. 1985): S_TMA = S_JONSWAP * phi(omega, h),
  phi = tanh^2(kh) / (1 + 2kh / sinh(2kh)) (Kitaigorodskii et al. 1975).
* Current U: omega_abs = omega(k) + k . U (Doppler; waves on a uniform current, no refraction).
* Spreading: cos-2s (Mitsuyasu 1975) with s at the peak = ``spread`` (10 wind sea … 75 swell), shape as core/sea.
* FFT ocean: Tessendorf (2001) "Simulating Ocean Water": h(k, t) = h0 e^{i w t} + conj(h0(-k)) e^{-i w t},
  displacement D = -i k/|k| h, loop by w rounded to multiples of 2 pi / loop.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

G = 9.81
RHO = 1025.0


# ---------------------------------------------------------------------------
# the one description of a sea
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Swell:
    hs: float                  # m
    tp: float                  # s
    toward: float              # degrees from +x the swell runs towards
    spread: float = 60.0       # cos-2s s: 60–80 = a long-crested swell from a far storm
    gamma: float = 5.0         # a swell's spectrum is narrow


@dataclass(frozen=True)
class Spec:
    """Everything the user can set. ``hs`` / ``tp`` / ``gamma`` of the wind sea; ``hs`` 0 = swell only."""
    hs: float = 1.0
    tp: float = 5.5
    toward: float = 0.0        # degrees from +x the wind sea runs towards
    spread: float = 10.0       # cos-2s s at the peak: 2 = very confused, 10 = wind sea, 25+ = long crests
    gamma: float = 3.3         # JONSWAP peakedness: 1 = PM (broad, little grouping), 3.3 = North Sea, 7 = very grouped
    swells: tuple = ()
    depth: float = 0.0         # m; 0 = deep water
    current: tuple = (0.0, 0.0)  # (m/s, degrees towards)
    chop: float = 0.0          # 0 … 1 = share of the largest crest push that never loops
    seed: int = 107
    height_scale: float = 1.0  # a look: every height x this (the numbers shown stay the real ones)
    ripples: float = 1.0       # the shader's small ripples near the camera (look only)
    foam: float = 1.0          # white caps x this (1 = Monahan's share for the wind)
    wind_bft: float | None = None   # when the sea came from a wind (the foam, the spray)
    rogue: dict | None = None  # {"height": x Hs, "x": m, "y": m, "t": s}: one designed bigger wave


# ---------------------------------------------------------------------------
# the same sea three ways: Beaufort, sea state number, Hs + Tp typed in
# ---------------------------------------------------------------------------

# WMO sea state code (Douglas sea scale, wind sea) – (name, Hs from, Hs to) in m; code 9 has no upper limit
WMO = [("Calm (glassy)", 0.0, 0.0), ("Calm (rippled)", 0.0, 0.1), ("Smooth (wavelets)", 0.1, 0.5),
       ("Slight", 0.5, 1.25), ("Moderate", 1.25, 2.5), ("Rough", 2.5, 4.0), ("Very rough", 4.0, 6.0),
       ("High", 6.0, 9.0), ("Very high", 9.0, 14.0), ("Phenomenal", 14.0, 20.0)]


def bft_to_ms(bft: float) -> float:
    """Beaufort -> m/s at 10 m (the app's core/weather formula: 0.836 B^1.5)."""
    return 0.836 * max(float(bft), 0.0) ** 1.5


def ms_to_bft(u: float) -> float:
    return (max(float(u), 0.0) / 0.836) ** (2.0 / 3.0)


def peak(u10: float, fetch: float | None):
    """(omega_p, alpha, gamma) – a copy of core/sea.peak (the app's wind sea, unchanged)."""
    u = max(float(u10), 0.3)
    wp_pm = 0.877 * G / (1.026 * u)
    if fetch is None:
        return wp_pm, 0.0081, 1.0
    x = G * float(fetch) / (u * u)
    wp_j = 22.0 * G / u * x ** -0.33
    if wp_j <= wp_pm:
        return wp_pm, 0.0081, 1.0
    ease = min(max((wp_j / wp_pm - 1.0) / 0.5, 0.0), 1.0)
    return wp_j, max(0.076 * x ** -0.22, 0.0081), 1.0 + 2.3 * ease


def wind_sea(bft: float, fetch: float | None = 100_000.0) -> tuple[float, float, float]:
    """(Hs, Tp, gamma) of the wind sea at Beaufort ``bft`` over ``fetch`` m (None = fully developed) – the app's
    spectrum integrated numerically (so it equals today's sea at Calm / Rough)."""
    u = max(bft_to_ms(bft), 0.3)
    wp, alpha, gamma = peak(u, fetch)
    w = np.geomspace(0.3 * wp, 40 * wp, 20000)
    sig = np.where(w <= wp, 0.07, 0.09)
    s = alpha * G * G * w ** -5 * np.exp(-1.25 * (wp / w) ** 4) * gamma ** np.exp(-(w - wp) ** 2 / (2 * sig * sig * wp * wp))
    hs = 4.0 * math.sqrt(float(np.trapezoid(s, w)))
    return hs, 2 * math.pi / wp, gamma


def sea_state_code(hs: float) -> int:
    for i, (_n, lo, hi) in enumerate(WMO):
        if hs <= hi:
            return i
    return 9


def tp_typical(hs: float) -> float:
    """A typical peak period for an Hs when only the sea state number is given: between a young North Sea wind sea
    (Tp ~ 4.0 sqrt(Hs)) and a fully developed one (Pierson–Moskowitz: Tp = 4.94 sqrt(Hs)); 4.5 sqrt(Hs) (the
    DNV-RP-C205 range of steepness is 3.6 … 5 sqrt(Hs))."""
    return 4.5 * math.sqrt(max(hs, 0.01))


def from_sea_state(code: int) -> tuple[float, float]:
    """(Hs, Tp) for a WMO / Douglas sea state: the middle of its Hs range, a typical Tp."""
    _n, lo, hi = WMO[int(min(max(code, 0), 9))]
    hs = (lo + hi) / 2.0 if code < 9 else 15.0
    return hs, (tp_typical(hs) if hs > 0 else 1.0)


def steepness_ok(hs: float, tp: float) -> tuple[bool, float]:
    """A typed-in Hs / Tp: the wave steepness Hs / L_p (L_p = g Tp^2 / 2 pi). Seas break above ~1/15 (DNV-RP-C205
    limits Sp = 2 pi Hs / (g Tp^2) to 1/15 at Tp <= 8 s, 1/25 from 15 s); a warning, never a refusal."""
    sp = 2 * math.pi * hs / (G * tp * tp)
    lim = 1 / 15 if tp <= 8 else (1 / 25 if tp >= 15 else 1 / 15 + (1 / 25 - 1 / 15) * (tp - 8) / 7)
    return sp <= lim, sp


# ---------------------------------------------------------------------------
# the spectrum
# ---------------------------------------------------------------------------

def k_of(omega, depth: float):
    """Wave number from the (intrinsic) frequency: deep omega^2/g; finite depth by Newton on omega^2 = g k tanh(kh)."""
    w = np.asarray(omega, float)
    k = w * w / G
    if depth and depth > 0:
        k = np.maximum(k, w / math.sqrt(G * depth))
        for _ in range(30):
            th = np.tanh(k * depth)
            f = G * k * th - w * w
            df = G * th + G * k * depth * (1 - th * th)
            k = k - f / df
    return k


def omega_of(k, depth: float):
    k = np.asarray(k, float)
    return np.sqrt(G * k * (np.tanh(k * depth) if depth and depth > 0 else 1.0))


def tma(omega, depth: float):
    if not depth or depth <= 0:
        return np.ones_like(np.asarray(omega, float))
    kh = k_of(omega, depth) * depth
    return np.tanh(kh) ** 2 / (1.0 + 2.0 * kh / np.sinh(np.minimum(2.0 * kh, 700)))


def jonswap(omega, hs: float, tp: float, gamma: float, depth: float = 0.0, keep_hs: bool = True):
    """S(omega) m^2 s with 4 sqrt(m0) = hs (``keep_hs``: after the depth factor too – a typed-in Hs stays)."""
    w = np.maximum(np.asarray(omega, float), 1e-6)
    wp = 2 * math.pi / tp
    sig = np.where(w <= wp, 0.07, 0.09)
    r = np.exp(-((w - wp) ** 2) / (2 * sig * sig * wp * wp))
    s = w ** -5 * np.exp(-1.25 * (wp / w) ** 4) * gamma ** r * tma(w, depth)
    ww = np.geomspace(0.25 * wp, 30 * wp, 8000)
    sr = np.exp(-((ww - wp) ** 2) / (2 * np.where(ww <= wp, 0.07, 0.09) ** 2 * wp * wp))
    ref = ww ** -5 * np.exp(-1.25 * (wp / ww) ** 4) * gamma ** sr * (tma(ww, depth) if keep_hs else 1.0)
    m0 = float(np.trapezoid(ref, ww))
    return s * (hs / 4.0) ** 2 / m0


def spreading(theta, s: float):
    """cos-2s, normalised to integrate to 1 over -pi … pi."""
    th = np.asarray(theta, float)
    d = np.cos(th / 2.0) ** (2.0 * max(s, 0.05))
    c = math.gamma(s + 1) ** 2 / (2 * math.sqrt(math.pi) * math.gamma(s + 0.5)) * 2 ** (2 * s) / 2 ** (2 * s) \
        if s < 150 else None
    # numerically safe normalisation
    t = np.linspace(-math.pi, math.pi, 4001)
    n = float(np.trapezoid(np.cos(t / 2.0) ** (2.0 * max(s, 0.05)), t))
    del c
    return d / n


def s_of(omega, wp, s_peak):
    r = np.asarray(omega, float) / wp
    return s_peak * np.where(r < 1.0, r ** 5, r ** -2.5)


def systems(spec: Spec):
    """The sea's wave systems: (hs, tp, gamma, toward deg, spread) of the wind sea and each swell."""
    out = []
    if spec.hs > 0:
        out.append((spec.hs, spec.tp, spec.gamma, spec.toward, spec.spread))
    for sw in spec.swells:
        if sw.hs > 0:
            out.append((sw.hs, sw.tp, sw.gamma, sw.toward, sw.spread))
    return out


def current_vec(spec: Spec):
    u, d = spec.current
    return u * math.cos(math.radians(d)), u * math.sin(math.radians(d))


def hs_total(spec: Spec) -> float:
    return math.sqrt(sum(h * h for h, *_ in systems(spec)))


# ---------------------------------------------------------------------------
# way 1: a sum of sines (today's), every control
# ---------------------------------------------------------------------------

def sines(spec: Spec, n: int = 28, lo: float = 0.6, hi: float = 5.0):
    """Components (amp, dx, dy, k, phase, omega) – omega is now part of the row (depth, current: no longer
    sqrt(g k)). The wind sea gets ``n``, each swell n // 4 (at least 6)."""
    rng = np.random.default_rng(spec.seed)
    ux, uy = current_vec(spec)
    rows = []
    for j, (hs, tp, gamma, toward, s_peak) in enumerate(systems(spec)):
        m = n if j == 0 and spec.hs > 0 else max(6, n // 4)
        wp = 2 * math.pi / tp
        w = np.geomspace(lo * wp, hi * wp, 4000)
        S = jonswap(w, hs, tp, gamma, spec.depth)
        d = 0.7 * np.sqrt(S) / np.trapezoid(np.sqrt(S), w) + 0.3 * (1 / w) / np.trapezoid(1 / w, w)
        cdf = np.concatenate([[0.0], np.cumsum((d[1:] + d[:-1]) / 2 * np.diff(w))])
        edges = np.interp(np.linspace(0, 1, m + 1), cdf / cdf[-1], w)
        th = np.linspace(-math.pi, math.pi, 721)
        for i in range(m):
            a, b = edges[i], edges[i + 1]
            wi = a + (b - a) * rng.random()
            amp = math.sqrt(2.0 * float(jonswap(wi, hs, tp, gamma, spec.depth)) * (b - a))
            dd = np.cos(th / 2) ** (2 * max(float(s_of(wi, wp, s_peak)), 0.05))
            c = np.cumsum(dd)
            ang = math.radians(toward) + float(np.interp(rng.random(), c / c[-1], th))
            k = float(k_of(wi, spec.depth))
            dx, dy = math.cos(ang), math.sin(ang)
            om = wi + k * (dx * ux + dy * uy)
            rows.append((amp, dx, dy, k, rng.uniform(0, 2 * math.pi), om))
    if spec.rogue:
        rows += focused_group(spec)
    return rows


def sines_height(x, y, t, rows, scale=1.0):
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    h = np.zeros(np.broadcast(x, y, t).shape)
    for a, dx, dy, k, ph, om in rows:
        h += a * np.sin(k * (dx * x + dy * y) + ph - om * t)
    return h * scale


def sines_chop_limit(rows, samples: int = 20000, seed: int = 3) -> float:
    """The largest crest push (Gerstner: x -= lam sum a d cos p) for which the sines' surface never folds: the
    largest stretch of the push's strain over many random points and moments, Jacobian >= 0.15."""
    if not rows:
        return 0.0
    r = np.random.default_rng(seed)
    x, y, t = r.uniform(0, 3000, samples), r.uniform(0, 3000, samples), r.uniform(0, 600, samples)
    jxx = np.zeros(samples)
    jyy = np.zeros(samples)
    jxy = np.zeros(samples)
    for a, dx, dy, k, ph, om in rows:
        sn = a * k * np.sin(k * (dx * x + dy * y) + ph - om * t)
        jxx += sn * dx * dx
        jyy += sn * dy * dy
        jxy += sn * dx * dy
    tr, disc = (jxx + jyy) / 2, np.sqrt(((jxx - jyy) / 2) ** 2 + jxy ** 2)
    worst = float((tr + disc).max())
    return 0.85 / worst if worst > 0 else 0.0


def sines_push(x, y, t, rows, lam):
    """Sideways push (dx, dy) of the drawn surface at the rest point (x, y): -lam sum a d cos p."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    px = np.zeros(np.broadcast(x, y, t).shape)
    py = np.zeros_like(px)
    for a, dx, dy, k, ph, om in rows:
        c = a * np.cos(k * (dx * x + dy * y) + ph - om * t)
        px -= lam * c * dx
        py -= lam * c * dy
    return px, py


def sines_height_at(x, y, t, rows, lam, iterations: int = 5):
    """The water's height at the WORLD point (x, y) when the crests are pushed: find the rest point whose pushed
    place is (x, y) (fixed point), read its height – exactly the drawn surface."""
    x0, y0 = np.asarray(x, float).copy(), np.asarray(y, float).copy()
    for _ in range(iterations if lam else 0):
        px, py = sines_push(x0, y0, t, rows, lam)
        x0, y0 = x - px, y - py
    return sines_height(x0, y0, t, rows)


def monahan_threshold(bft: float, foam: float = 1.0) -> float:
    """A crest-height threshold (in sigma of the height) whose exceedance share is Monahan's white-cap coverage for
    the wind (x ``foam``): the normal tail – the prototype's shader uses 0.8 x this on its foam field."""
    u = bft_to_ms(bft)
    w = min(3.84e-6 * u ** 3.41 * max(foam, 0.0), 0.5)
    if w <= 1e-7:
        return 9.0
    lo, hi = -5.0, 9.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if 0.5 * math.erfc(mid / math.sqrt(2)) > w:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def sines_hs(rows) -> float:
    return 4.0 * math.sqrt(sum(r[0] ** 2 for r in rows) / 2.0)


def focused_group(spec: Spec, n: int = 40):
    """One designed bigger wave ("NewWave", Tromans et al. 1991): ``n`` extra components of the wind sea's spectrum
    whose crests all meet at (x, y, t) – a crest of ``height`` x Hs there, a low ripple everywhere else
    (it forms over ~3 wave periods and runs apart again). Linear: it adds to the sea, the sea stays as it was."""
    r = spec.rogue
    hs0 = spec.hs if spec.hs > 0 else hs_total(spec)
    crest = float(r.get("height", 2.0)) * hs0 * 0.5 * 1.1  # the group's own wave ~ height x Hs x 0.8 trough to
    #                                                        crest; the sea round it adds or takes the rest
    wp = 2 * math.pi / spec.tp
    w = np.linspace(0.7 * wp, 1.8 * wp, n)
    S = jonswap(w, max(hs0, 0.1), spec.tp, spec.gamma, spec.depth)
    a = S / S.sum() * crest
    th = math.radians(spec.toward)
    ux, uy = current_vec(spec)
    rows = []
    for wi, ai in zip(w, a):
        k = float(k_of(wi, spec.depth))
        om = wi + k * (math.cos(th) * ux + math.sin(th) * uy)
        # sin(k (d.x) + ph - om t) = 1 at x0, t0
        ph = math.pi / 2 - k * (math.cos(th) * r.get("x", 0) + math.sin(th) * r.get("y", 0)) + om * r.get("t", 30)
        rows.append((float(ai), math.cos(th), math.sin(th), k, ph % (2 * math.pi), om))
    return rows


# ---------------------------------------------------------------------------
# way 2: an FFT ocean in cascades, seamless loops
# ---------------------------------------------------------------------------

CASCADE_SIZES = (512.0, 89.0, 17.3)       # m: not multiples of each other (no repeat lines up)
BUDGETS = {                               # resolution, tile sizes, loop seconds
    "LOW": dict(n=128, sizes=(400.0, 61.0), loop=60.0),
    "MEDIUM": dict(n=256, sizes=CASCADE_SIZES, loop=120.0),
    "HIGH": dict(n=512, sizes=CASCADE_SIZES, loop=300.0),
}


def sizes_for(spec: Spec, cascades: int = 3) -> tuple:
    """Tile sizes for a sea: the biggest ~6 x the longest peak wavelength (at least 200 m: a 13 s swell gets a
    1.6 km tile, OceanLab also takes bigger tiles from force 7), then / 5.75 and / 5.15 – ratios that are not whole
    numbers, so no repeat of two tiles ever lines up."""
    tps = [tp for _h, tp, *_r in systems(spec)] or [4.0]
    lp = max(2 * math.pi / float(k_of(2 * math.pi / tp, spec.depth)) for tp in tps)
    big = max(200.0, 6.0 * lp)
    out = [big, big / 5.75, big / 5.75 / 5.15][:cascades]
    return tuple(round(v, 2) for v in out)


@dataclass
class Cascade:
    size: float
    n: int
    kx: np.ndarray
    ky: np.ndarray
    k: np.ndarray
    h0: np.ndarray            # complex (n, n)
    w: np.ndarray             # rad/s (looped)
    band: tuple


class Cascades:
    """The FFT ocean: ``frame(t)`` -> per cascade (dx, dy, dz, sx, sy, jac) images, n x n, float32."""

    def __init__(self, spec: Spec, n: int = 256, sizes=CASCADE_SIZES, loop: float = 120.0, chop: float | None = None,
                 k_from: float = 0.0):
        self.spec, self.n, self.sizes, self.loop = spec, n, tuple(sizes), loop
        self.lam = 0.0
        rng = np.random.default_rng(spec.seed)
        self.cascades = []
        # each cascade keeps the wave numbers between its own lowest and the next one's lowest
        kmin = [2 * math.pi / L for L in self.sizes]
        bounds = []
        for i, L in enumerate(self.sizes):
            lo = 0.0 if i == 0 else math.pi * n / self.sizes[i - 1] * 0.5     # half the coarser tile's Nyquist
            hi = math.pi * n / L * 0.5 if i < len(self.sizes) - 1 else math.pi * n / L
            bounds.append((lo, hi))
        for i, L in enumerate(self.sizes):
            lo, hi = bounds[i]
            if i < len(self.sizes) - 1:
                hi = bounds[i + 1][0]
            m = np.fft.fftfreq(n, 1.0 / n)
            kx, ky = np.meshgrid(2 * math.pi * m / L, 2 * math.pi * m / L, indexing="xy")
            k = np.hypot(kx, ky)
            dk = 2 * math.pi / L
            sel = (k >= max(lo, k_from, 1e-9)) & (k < hi)   # k_from: the mix – longer waves are sines
            F = self._density(kx, ky, k) * sel
            amp = np.sqrt(F * dk * dk / 4.0)          # E|h0|^2 = F dk^2 / 2: the real field's variance = m0
            xi = (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n)))
            h0 = amp * xi
            w = self._omega(kx, ky, k)
            w0 = 2 * math.pi / loop
            w = np.round(w / w0) * w0                     # the seamless loop (Tessendorf's trick)
            self.cascades.append(Cascade(L, n, kx, ky, k, h0, w, (lo, hi)))
            del kmin
            kmin = None
        self.set_chop(spec.chop if chop is None else chop)

    def _density(self, kx, ky, k):
        """F(kx, ky) m^4: S(omega) d omega/dk D(theta) / k for every system."""
        spec = self.spec
        F = np.zeros_like(k)
        kk = np.maximum(k, 1e-9)
        w = omega_of(kk, spec.depth)
        dwdk = np.gradient(w.ravel()).reshape(w.shape) if False else _cg(kk, spec.depth)
        theta = np.arctan2(ky, kx)
        for hs, tp, gamma, toward, s_peak in systems(spec):
            S = jonswap(w, hs, tp, gamma, spec.depth)
            wp = 2 * math.pi / tp
            dth = (theta - math.radians(toward) + math.pi) % (2 * math.pi) - math.pi
            s = s_of(w, wp, s_peak)
            D = _spread_norm(dth, s)
            F += S * dwdk * D / kk
        F[k == 0] = 0.0
        return F

    def _omega(self, kx, ky, k):
        ux, uy = current_vec(self.spec)
        return omega_of(k, self.spec.depth) + kx * ux + ky * uy

    def set_chop(self, share: float):
        """Choppiness as a share of the largest crest push with no loops (Jacobian min stays above 0.15)."""
        if share <= 0:
            self.lam = 0.0
            return
        lam_max = self.chop_limit()
        self.lam = share * lam_max

    def spectra_at(self, t: float, c: Cascade):
        """h(k, t) = h0(k) e^{i w(k) t} + conj(h0(-k)) e^{-i w(-k) t}: with a current w(-k) != w(k) (Doppler), so
        the second half takes the frequency of the wave that really runs the other way (else the field is not real
        and the current's seas lost a quarter of their height – found by the Hs check)."""
        neg = lambda a: np.roll(np.flip(a, (0, 1)), 1, (0, 1))           # a(-k)
        return c.h0 * np.exp(1j * c.w * t) + np.conj(neg(c.h0)) * np.exp(-1j * neg(c.w) * t)

    def frame(self, t: float, want=("disp", "slope", "jac")):
        """Per cascade a dict of float32 images (n x n)."""
        out = []
        for c in self.cascades:
            hk = self.spectra_at(t, c)
            kk = np.where(c.k > 0, c.k, 1.0)
            d = {}
            n2 = c.n * c.n
            f = lambda a: (np.fft.ifft2(a).real * n2).astype(np.float32)
            d["dz"] = f(hk)
            if "disp" in want:
                d["dx"] = f(-1j * c.kx / kk * hk) * self.lam
                d["dy"] = f(-1j * c.ky / kk * hk) * self.lam
            if "slope" in want:
                d["sx"] = f(1j * c.kx * hk)
                d["sy"] = f(1j * c.ky * hk)
            if "jac" in want:
                d["jxx"] = f(c.kx * c.kx / kk * hk)       # -d(dx)/dx / lam
                d["jyy"] = f(c.ky * c.ky / kk * hk)
                d["jxy"] = f(c.kx * c.ky / kk * hk)
            out.append(d)
        return out

    def jacobian(self, imgs, lam=None):
        """J of the summed displacement on the coarsest grid's samples is not defined across sizes: per cascade
        J_i and the total's lower bound (sum of each one's negative parts)."""
        lam = self.lam if lam is None else lam
        jxx = sum(d["jxx"].astype(float).mean() * 0 + d["jxx"] for d in imgs[:1])
        del jxx
        js = []
        for d in imgs:
            a = 1 - lam * d["jxx"]
            b = 1 - lam * d["jyy"]
            js.append(a * b - (lam * d["jxy"]) ** 2)
        return js

    def chop_limit(self, frames: int = 6) -> float:
        """The largest lambda for which the displaced surface never folds over: worst case = the cascades' stretch
        added (their crests can meet), Jacobian >= 0.15 at every sample of a few moments."""
        worst = 0.0
        for t in np.linspace(0, self.loop, frames, endpoint=False):
            imgs = self.frame(t, want=("jac",))
            # stretch of the sum <= sum of each cascade's largest eigenvalue of the strain
            tot = 0.0
            for d in imgs:
                tr = (d["jxx"] + d["jyy"]) / 2
                disc = np.sqrt(((d["jxx"] - d["jyy"]) / 2) ** 2 + d["jxy"] ** 2)
                tot += float((tr + disc).max())
            worst = max(worst, tot)
        return 0.85 / worst if worst > 0 else 0.0

    # --- reading the sea back, exactly as drawn ---------------------------------------------------------------

    def sample(self, imgs, x, y, key="dz"):
        """Bilinear read of each cascade's image at (x, y) (m), summed – what Geometry Nodes' Image Texture (Linear,
        Repeat) gives at a vertex."""
        tot = 0.0
        for c, d in zip(self.cascades, imgs):
            a = d[key]
            u = (np.asarray(x, float) / c.size) * c.n
            v = (np.asarray(y, float) / c.size) * c.n
            i0, j0 = np.floor(u).astype(int), np.floor(v).astype(int)
            fu, fv = u - i0, v - j0
            i0 %= c.n
            j0 %= c.n
            i1, j1 = (i0 + 1) % c.n, (j0 + 1) % c.n
            tot = tot + (a[j0, i0] * (1 - fu) * (1 - fv) + a[j0, i1] * fu * (1 - fv) +
                         a[j1, i0] * (1 - fu) * fv + a[j1, i1] * fu * fv)
        return tot

    def height_at(self, imgs, x, y, iterations: int = 4):
        """The water's height at the world point (x, y): the drawn vertex that lands there was pushed sideways by
        the chop, so find it (fixed point x0 = x - D(x0)) and read its height."""
        x0, y0 = np.asarray(x, float).copy(), np.asarray(y, float).copy()
        if self.lam:
            for _ in range(iterations):
                x0 = x - self.sample(imgs, x0, y0, "dx")
                y0 = y - self.sample(imgs, x0, y0, "dy")
        return self.sample(imgs, x0, y0, "dz")

    def hs_realised(self) -> float:
        m0 = sum(float(np.sum(np.abs(c.h0) ** 2)) * 2 for c in self.cascades)
        return 4 * math.sqrt(m0)


def _cg(k, depth):
    """d omega / d k (group velocity) for the density's change of variables."""
    if not depth or depth <= 0:
        return 0.5 * np.sqrt(G / k)
    kh = k * depth
    w = np.sqrt(G * k * np.tanh(kh))
    return 0.5 * w / k * (1 + 2 * kh / np.sinh(np.minimum(2 * kh, 700)))


_SPREAD_CACHE: dict = {}


def _spread_norm(dth, s):
    """cos-2s with s per sample (array), normalised per s."""
    s = np.maximum(np.asarray(s, float), 0.05)
    # normalisation N(s) = int cos^(2s)(t/2) dt over -pi..pi = 2 sqrt(pi) Gamma(s+1/2) / Gamma(s+1)
    from math import lgamma
    lg = np.vectorize(lambda v: lgamma(v + 0.5) - lgamma(v + 1.0))(np.round(s, 3))
    norm = 2 * math.sqrt(math.pi) * np.exp(lg)
    return np.abs(np.cos(dth / 2)) ** (2 * s) / norm


# ---------------------------------------------------------------------------
# measuring back
# ---------------------------------------------------------------------------

def measure_series(series: np.ndarray, dt: float) -> dict:
    """Hs = 4 std and Tp = the peak of the averaged periodogram (smoothed over 5 bins) of time series (points x
    samples); Tz from zero up-crossings."""
    s = series - series.mean(axis=1, keepdims=True)
    hs = 4 * float(s.std())
    n = s.shape[1]
    P = (np.abs(np.fft.rfft(s * np.hanning(n), axis=1)) ** 2).mean(axis=0)
    f = np.fft.rfftfreq(n, dt)
    P = np.convolve(P, np.ones(5) / 5, mode="same")
    i = int(np.argmax(P[1:]) + 1)
    tp = 1.0 / f[i]
    ups = np.sum((s[:, :-1] < 0) & (s[:, 1:] >= 0), axis=1)
    tz = float(n * dt / max(ups.mean(), 1))
    return dict(hs=round(hs, 3), tp=round(tp, 2), tz=round(tz, 2))


def zero_up_waves(h: np.ndarray, dt: float):
    """Heights and periods of single waves (zero up-crossing) of one time series."""
    s = h - h.mean()
    ups = np.where((s[:-1] < 0) & (s[1:] >= 0))[0]
    H = np.array([s[a:b].max() - s[a:b].min() for a, b in zip(ups[:-1], ups[1:])])
    T = np.diff(ups) * dt
    return H, T


def groupiness(h: np.ndarray, dt: float) -> dict:
    """Mean run length of waves higher than H1/3 (Goda's measure of wave groups) and the groupiness factor
    (std / mean of the wave envelope's energy, Funke & Mansard 1980, smoothed over Tp)."""
    H, T = zero_up_waves(h, dt)
    h13 = np.sort(H)[-max(len(H) // 3, 1):].mean()
    big = H > h13 * 0.999
    runs, r = [], 0
    for b in big:
        if b:
            r += 1
        elif r:
            runs.append(r)
            r = 0
    from numpy.fft import fft, ifft
    s = h - h.mean()
    n = len(s)
    spec = fft(s)
    spec[n // 2 + 1:] = 0
    spec[1:n // 2] *= 2
    env = np.abs(ifft(spec)) ** 2
    tp = float(np.median(T)) * 1.2
    k = max(int(tp / dt), 1)
    env = np.convolve(env, np.ones(k) / k, mode="valid")
    return dict(run_length=round(float(np.mean(runs)) if runs else 0.0, 2),
                groupiness_factor=round(float(env.std() / env.mean()), 3),
                waves=int(len(H)), h_max_over_hs=round(float(H.max() / (4 * s.std())), 2))


def rayleigh(hs: float, n_waves: int) -> dict:
    """Linear (Rayleigh) statistics of single wave heights: P(H > x Hs) = exp(-2 x^2); the most likely highest of N
    waves ~ Hs sqrt(ln N / 2)."""
    return dict(p_over_2hs=math.exp(-8.0), one_in=round(math.exp(8.0)),
                h_max_likely=round(hs * math.sqrt(math.log(max(n_waves, 2)) / 2), 2))
