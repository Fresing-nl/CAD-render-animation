"""The finer sea (task 0404, study 0396's S4): FFT detail tiles on top of the sines of ``core/sea.py``. No Blender.

**What it is.** The 64 rows of a :class:`core.sea.Spec` (``core.sea.sines``) carry the wind sea from 0.6 to 5 x its
peak frequency and the swells: every wave a metre long and longer, exact everywhere, no repeat. The waves shorter than
the rows' last one (``core.sea.detail_from``: 5 x the peak) were the shader's noise ripples until now. Quality Medium
and High draw them as two square **FFT tiles** (Tessendorf 2001, "Simulating Ocean Water"), made from the same
spectrum (``core.sea.density``: JONSWAP / TMA x cos-2s spreading, the same seed), each a seamless loop of
``Level.loop`` seconds, baked frame by frame into half-float EXR images (``blender/sea_detail.py`` writes them):

* R, G = the sideways push towards the crests at the tiles' full chop (``Plan.lam``; the nodes scale it by the sea's
  Sharp crests x ``TILE_PUSH``), B = the height (m), A = the **white water of the squeezed water**: where the tiles'
  surface is squeezed (Jacobian of the push at full chop below ``SQUEEZE[0]``) foam is born, and it fades with the
  sea's Foam fade (``foam_fade`` s: what is left after t seconds is e^(-t / foam_fade)).
* The tiles hold only wave numbers above the rows' last one (``Plan.k_from``): nothing is counted twice, and the
  sea's Hs and Tp stay the rows' (within 1 %: the short waves hold well under 5 % of the energy).
* Tile sizes: the big tile is ``TILE_WAVES`` x the longest wave it holds, the small one ``TILE_RATIO`` times
  smaller (not a whole number: the two repeats never line up). The big tile holds the wave numbers up to half its
  Nyquist, the small one the rest up to its own.
* **The loop**: every frequency is rounded to a whole number of turns per loop, and the phase of frame k is looked
  up as ``e^(-2 pi i m k / N)`` (m the whole number, N frames in the loop) – exact: frame N + 1 is frame 1 to the
  last bit. The foam's fade runs over the loop once before the first frame is kept, so it is seamless too (a
  foam older than one loop is always below one younger with the same birth: the periodic answer is exact).

**Reading it back** (``sample``): the bilinear rule of Blender's Image Texture (Linear, Repeat), whose texel i covers
u in [i / n, (i + 1) / n] with its value at the middle – what the Geometry Nodes and the shader read at a point.

Files: ``t<tile>_<frame:04d>.exr`` (frame 1 … N, frame k = time k / fps, as the scene's own time) and ``bake.json``
(the plan's key, sizes, numbers). ``estimate`` gives the size and time before a bake (measured, see the constants).
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field

import numpy as np

from . import sea as S

VERSION = 1                                # raise when the bake's content changes: older bakes are not used
LEVEL_NAMES = ("LOW", "MEDIUM", "HIGH")
TILE_WAVES = 8.0                           # the big tile is this x the longest wave it holds
TILE_RATIO = 5.75                          # the small tile is this much smaller (not a whole number: no common repeat)
MIN_TILE = 4.0                             # m: the smallest big tile (a glassy sea's short waves)
TILE_PUSH = 0.5                            # the tiles' push at Sharp crests 100 %, x their own no-fold limit (the rows
#                                            squeeze the same crests: the two together must not fold)
SQUEEZE = (0.55, 0.25)                     # Jacobian at full chop: foam is born below 0.55, full white at 0.25
MIN_HS = 0.005                             # m: a sea whose short waves are lower than this gets no tiles (glassy)
SAFETY = 0.85                              # as core.sea.CHOP_SAFETY: the tiles' own push never folds (J >= 0.15)
FILE = "t{tile}_{frame:04d}.exr"
INFO = "bake.json"


@dataclass(frozen=True)
class Level:
    name: str
    n: int                                 # texels a side
    loop: float                            # s
    codec: str                             # Blender's EXR codec
    mb_frame: float                        # MB a frame (both tiles), measured on North Sea / Severe storm (report)
    ms_frame: float                        # ms a frame on one core of the web machine (FFT + the EXR writer)


# Medium: ZIP (lossless: the heights S3 reads; DWAA saved ~40 % of the disk, took twice as long and moved crests 13 %)
# High: DWAA, the owner's pick (512 px x 30 s). Sizes / times: the findings in tasks/0404-sea-detail-tiles.md.
LEVELS = {
    "MEDIUM": Level("MEDIUM", 256, 30.0, "ZIP", 0.86, 32.0),
    "HIGH": Level("HIGH", 512, 30.0, "DWAA", 2.1, 190.0),
}


def sea_key(spec: S.Spec) -> tuple:
    """What of a Spec the tiles depend on (not its colours, ripples, foam amount or Sharp crests: the nodes apply
    those)."""
    return (round(spec.hs, 5), round(spec.tp, 5), round(spec.toward, 4), round(spec.spread, 4), round(spec.gamma, 5),
            tuple((round(w.hs, 5), round(w.tp, 5), round(w.toward, 4), round(w.spread, 4), round(w.gamma, 4))
                  for w in spec.swells),
            round(spec.depth, 4), (round(spec.current[0], 4), round(spec.current[1], 3)), int(spec.seed),
            round(spec.height_scale, 5))


@dataclass(frozen=True)
class Plan:
    """A bake: the Spec, the level, the scene's frame rate and the foam fade. ``key`` names the bake (its folder)."""
    spec: S.Spec
    level: Level
    fps: float
    foam_fade: float
    sizes: tuple                            # m, (big, small)
    k_from: float                           # 1/m: the tiles hold wave numbers from here
    frames: int                             # in the loop
    key: str = field(default="")

    @property
    def n(self) -> int:
        return self.level.n

    @property
    def loop(self) -> float:
        return self.level.loop


def plan(spec: S.Spec | None, level: str, fps: float = 24.0, foam_fade: float = 4.0) -> Plan | None:
    """The bake of a Spec at a level, or None: Low, type Custom (no Spec), a sea of swells only, or one whose short
    waves are lower than ``MIN_HS`` (a glassy sea: nothing to draw finer)."""
    if spec is None or level not in LEVELS:
        return None
    w = S.detail_from(spec)
    if w <= 0.0:
        return None
    lv = LEVELS[level]
    k_from = float(S.k_of(w, spec.depth))
    big = max(TILE_WAVES * 2.0 * math.pi / k_from, MIN_TILE)
    sizes = (round(big, 3), round(big / TILE_RATIO, 3))
    if short_hs(spec, k_from, math.pi * lv.n / sizes[1]) < MIN_HS:
        return None
    fps = float(fps)
    frames = max(int(round(lv.loop * fps)), 1)
    ff = round(min(max(float(foam_fade), 0.1), 60.0), 2)
    text = json.dumps([VERSION, sea_key(spec), lv.name, lv.n, lv.loop, lv.codec, round(fps, 4), frames, ff, sizes])
    key = hashlib.md5(text.encode()).hexdigest()[:12]
    return Plan(spec, lv, fps, ff, sizes, k_from, frames, key)


def estimate(p: Plan) -> tuple[float, float]:
    """(MB on disk, seconds on one core) of a bake – from the level's measured numbers per frame."""
    return p.level.mb_frame * p.frames, p.level.ms_frame * p.frames / 1000.0


# ---------------------------------------------------------------------------
# the tiles
# ---------------------------------------------------------------------------

def _neg(a):
    """a(-k) on an FFT grid."""
    return np.roll(np.flip(a, (0, 1)), 1, (0, 1))


class _Tile:
    def __init__(self, p: Plan, i: int, lo: float, hi: float):
        n, L = p.n, p.sizes[i]
        self.size, self.n = L, n
        m = np.fft.fftfreq(n, 1.0 / n)
        kx, ky = np.meshgrid(2.0 * math.pi * m / L, 2.0 * math.pi * m / L, indexing="xy")
        k = np.hypot(kx, ky)
        dk = 2.0 * math.pi / L
        sel = (k >= lo) & (k < hi)
        F = np.where(sel, S.density(p.spec, kx, ky), 0.0)
        rng = np.random.default_rng([int(p.spec.seed), 404, i])
        xi = rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n))
        self.h0 = np.sqrt(F * dk * dk / 4.0) * xi                 # E|h0|^2 = F dk^2 / 2: the field's variance = m0
        ux, uy = S.current_vector(p.spec)
        w = np.asarray(S.omega_of(np.maximum(k, 1e-12), p.spec.depth), float) + kx * ux + ky * uy
        w0 = 2.0 * math.pi / p.loop
        self.m = np.round(w / w0).astype(np.int64)                  # whole turns per loop: the seamless loop
        self.m_neg = _neg(self.m)
        self.h0_neg = np.conj(_neg(self.h0))
        kk = np.where(k > 0, k, 1.0)
        self.ux, self.uy = (kx / kk).astype(np.complex64), (ky / kk).astype(np.complex64)
        self.kxx = (kx * kx / kk).astype(np.complex64)
        self.kyy = (ky * ky / kk).astype(np.complex64)
        self.kxy = (kx * ky / kk).astype(np.complex64)
        self.modes = int(sel.sum())
        self.m0 = float(np.sum(F) * dk * dk)

    def spectrum(self, k: int, N: int, table):
        """h(k, t_k) = h0 e^(-i w t) + conj(h0(-k)) e^(+i w(-k) t), t = k / fps: the phase looked up exactly."""
        a = table[(self.m * k) % N]
        b = np.conj(table[(self.m_neg * k) % N])
        return (self.h0 * a + self.h0_neg * b).astype(np.complex64)


class Tiles:
    """The two tiles of a plan. ``fields(k)``: per tile (dx, dy, dz) at full chop; ``squeeze(k)``: per tile the
    Jacobian of the tiles' push at full chop; ``frames()``: the baked images."""

    def __init__(self, p: Plan):
        self.plan = p
        n, (big, small) = p.n, p.sizes
        split = math.pi * n / big * 0.5                     # half the big tile's Nyquist
        top = math.pi * n / small
        self.tiles = [_Tile(p, 0, p.k_from, split), _Tile(p, 1, max(split, p.k_from), top)]
        N = p.frames
        self.table = np.exp(-2j * math.pi * np.arange(N) / N)
        self.lams = [self._limit([t]) for t in self.tiles]      # each tile's own no-fold push (its foam's squeeze)
        self.lam = self._limit(self.tiles)                      # both together (the drawn push)

    # --- one moment ---------------------------------------------------------------------------------------------

    def _ifft(self, t: _Tile, a, b):
        """Two real fields from one complex inverse FFT (both spectra are Hermitian): (ifft(a), ifft(b))."""
        z = np.fft.ifft2(a + 1j * b) * (t.n * t.n)
        return z.real.astype(np.float32), z.imag.astype(np.float32)

    def _strain(self, t: _Tile, hk):
        """(jxx, jyy, jxy) of the push per unit lam: -(k k^T / |k|) h – negative (squeezed) at a crest."""
        jxx, jyy = self._ifft(t, -t.kxx * hk, -t.kyy * hk)
        jxy = self._ifft(t, -t.kxy * hk, np.zeros_like(hk))[0]
        return jxx, jyy, jxy

    def fields(self, k: int):
        """Per tile (dx, dy, dz) float32 at frame k (time k / fps); the push at the tiles' full chop ``lam``."""
        out = []
        for t in self.tiles:
            hk = t.spectrum(k, self.plan.frames, self.table)
            dz, dx = self._ifft(t, hk, 1j * t.ux * hk)            # D = +i k/|k| h: towards the crests
            dy = self._ifft(t, 1j * t.uy * hk, np.zeros_like(hk))[0]
            out.append((dx * self.lam, dy * self.lam, dz))
        return out

    def squeeze(self, k: int):
        """Per tile the Jacobian of its own push at its own full chop at frame k (1 = flat, about 0.15 at the
        sharpest crest of the loop)."""
        out = []
        for t, lam in zip(self.tiles, self.lams):
            jxx, jyy, jxy = self._strain(t, t.spectrum(k, self.plan.frames, self.table))
            out.append((1.0 + lam * jxx) * (1.0 + lam * jyy) - (lam * jxy) ** 2)
        return out

    def _limit(self, tiles, moments: int = 8) -> float:
        """The largest push that never folds: the tiles' worst squeeze added (their crests can meet), at a few
        moments of the loop, x ``SAFETY``."""
        worst = 0.0
        N = self.plan.frames
        for k in np.linspace(0, N, moments, endpoint=False).astype(int):
            tot = 0.0
            for t in tiles:
                if not t.modes:
                    continue
                jxx, jyy, jxy = self._strain(t, t.spectrum(int(k), N, self.table))
                most = -(jxx + jyy) / 2.0 + np.sqrt(((jxx - jyy) / 2.0) ** 2 + jxy * jxy)
                tot += float(most.max())
            worst = max(worst, tot)
        return SAFETY / worst if worst > 0.0 else 0.0

    # --- the bake -----------------------------------------------------------------------------------------------

    def born(self, k: int):
        """Per tile the new foam at frame k: 0 … 1 where the water is squeezed (``SQUEEZE``)."""
        a, b = SQUEEZE
        out = []
        for j in self.squeeze(k):
            x = np.clip((a - j) / (a - b), 0.0, 1.0)
            out.append((x * x * (3.0 - 2.0 * x)).astype(np.float32))
        return out

    def frames(self, start: int = 1):
        """(frame k, [RGBA float32 (n, n, 4) per tile]) for k = start … N: R, G = push, B = height, A = foam. The
        foam runs over the loop once first (k = 1 … N, nothing kept), so frame N + 1 = frame 1 exactly."""
        p = self.plan
        N = p.frames
        keep = math.exp(-1.0 / (p.fps * max(p.foam_fade, 1e-3)))
        foam = [np.zeros((p.n, p.n), np.float32) for _ in self.tiles]
        for k in range(1, N + 1):                           # the warm-up loop
            foam = [np.maximum(b, f * keep) for b, f in zip(self.born(k), foam)]
        for k in range(1, N + 1):
            foam = [np.maximum(b, f * keep) for b, f in zip(self.born(k), foam)]
            if k < start:
                continue
            imgs = []
            for (dx, dy, dz), f in zip(self.fields(k), foam):
                imgs.append(np.stack([dx, dy, dz, f], axis=-1))
            yield k, imgs

    # --- numbers ------------------------------------------------------------------------------------------------

    def hs(self) -> float:
        """Hs of the tiles' waves as made (their modes' energy)."""
        m0 = sum(float(np.sum(np.abs(t.h0) ** 2)) * 2.0 for t in self.tiles)
        return 4.0 * math.sqrt(m0)

    def hs_wanted(self) -> float:
        """Hs of the spectrum's share the tiles hold (the density summed over the tiles' wave numbers)."""
        return 4.0 * math.sqrt(sum(t.m0 for t in self.tiles))

    def info(self) -> dict:
        p = self.plan
        return {"version": VERSION, "key": p.key, "level": p.level.name, "n": p.n, "sizes": list(p.sizes),
                "loop": p.loop, "fps": p.fps, "frames": p.frames, "codec": p.level.codec, "foam_fade": p.foam_fade,
                "lam": self.lam, "k_from": p.k_from, "hs": round(self.hs(), 5)}


def short_hs(spec: S.Spec, k_from: float, k_to: float) -> float:
    """Hs of a Spec's waves with wave numbers between ``k_from`` and ``k_to`` (1/m), from the 1-D spectra: the
    tiles' share checked another way than the 2-D density."""
    w0, w1 = float(S.omega_of(k_from, spec.depth)), float(S.omega_of(k_to, spec.depth))
    ww = np.geomspace(w0, w1, 20000)
    m0 = sum(float(np.trapezoid(S.jonswap(ww, h, tp, g, spec.depth), ww)) for h, tp, g, _t, _s in S.systems(spec))
    return 4.0 * math.sqrt(m0) * spec.height_scale


# ---------------------------------------------------------------------------
# reading it back as Blender does
# ---------------------------------------------------------------------------

def sample(img, size: float, x, y):
    """Bilinear read of one tile's image (n, n[, c]; row 0 = v 0) at world (x, y) m – Blender's Image Texture
    (Linear, Repeat) at the vector (x / size, y / size): texel i's value sits at u = (i + 0.5) / n."""
    n = img.shape[0]
    u = np.asarray(x, float) / size * n - 0.5
    v = np.asarray(y, float) / size * n - 0.5
    i0, j0 = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - i0, v - j0
    if img.ndim == 3:
        fu, fv = fu[..., None], fv[..., None]
    i0, j0 = i0 % n, j0 % n
    i1, j1 = (i0 + 1) % n, (j0 + 1) % n
    return (img[j0, i0] * (1 - fu) * (1 - fv) + img[j0, i1] * fu * (1 - fv) +
            img[j1, i0] * (1 - fu) * fv + img[j1, i1] * fu * fv)


def height(imgs, sizes, x, y, push: float = 0.0, steps: int = 4):
    """The tiles' height (m) at the world point (x, y) as drawn: the rest point whose pushed place is (x, y) found
    by fixed-point steps (``push`` = the drawn share of the images' push), then the two tiles' heights added."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    x0, y0 = x.copy(), y.copy()
    if push:
        for _ in range(steps):
            dx = sum(sample(im[..., 0], L, x0, y0) for im, L in zip(imgs, sizes)) * push
            dy = sum(sample(im[..., 1], L, x0, y0) for im, L in zip(imgs, sizes)) * push
            x0, y0 = x - dx, y - dy
    return sum(sample(im[..., 2], L, x0, y0) for im, L in zip(imgs, sizes))
