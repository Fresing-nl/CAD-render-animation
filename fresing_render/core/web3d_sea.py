"""The app's sea on the web 3D page (task 0407): an ocean type's 64 waves as the page draws them. No Blender.

``rows`` turns a :class:`core.sea.Spec` into the page's numbers; ``height`` is the Python twin of
``fresing_render/web/fr_sea.js`` (the same formula and numbers: change both). The page draws what the app's Geometry
Nodes draw (``blender/surroundings._surface_sum``): every wave of 1 m or longer with its own period, faded where the
rings get too coarse for it, pushed towards the crests (``lam``); the shorter waves are only in the water's shading.
A page without a sea, or with the old one (type Custom: Calm / Rough / From the wind), holds none of this.

A row of the page: ``[a, dx, dy, k, phase, omega, e, f0, f1]`` – ``core.sea``'s row, ``e`` = its share of the white
caps' field F, and its fade: 1 within ``f0`` m of the middle, 0 beyond ``f1``; ``f1`` = 0: no fade of its own,
``f1`` < 0: only in the shading (shorter than 1 m). The rows come largest wave first, so a slow machine drops the
smallest ones (``fr_sea.js``: 64, 32, 16).

``detail`` makes the short waves' loop (task 0404's tiles, small enough for a page): one square of slopes, seamless in
place and time, used by the page twice (at its own size and ``sea_detail.TILE_RATIO`` times smaller and faster).
"""

from __future__ import annotations

import math

import numpy as np

from . import sea as S
from . import sea_detail as D
from . import sea_types

NEWTON = 4                            # steps to the rest point (as core.sea.rest_point)
STATE = "TYPE"                        # ``sea["state"]`` of a page that draws the project's own ocean type
SPRAY_FROM = 5.5                      # Beaufort: rain brings spray from here (blender/surroundings.SPRAY_FROM)
LEVEL_ROWS = {"PHONE": 8, "BALANCED": 24, "BEST": 64}    # waves worked out per pixel (the far sea); fr_sea.js has them
FEWER = (64, 32, 16)                  # waves drawn: Auto goes down these on a slow machine

DETAIL_N = 192                        # the loop: texels a side …
DETAIL_FRAMES = 48                    # … moments …
DETAIL_PERIODS = 4                    # … in this many periods of its longest wave
DETAIL_TO = D.TILE_RATIO              # it holds the waves down to this much shorter (the smaller copy goes on there)
DETAIL_COLS = 8                       # squares side by side in its picture
DETAIL_QUALITY = 80                   # JPG
DETAIL_CLIP = 4.0                     # slopes are cut off at this many standard deviations
DETAIL_PICTURE = "sea"                # the picture's id on the page


def _r(v) -> float:
    return float(f"{float(v):.9g}")


def _fade(lam: float, near: float) -> tuple[float, float]:
    """A wave's own fade in the app's mesh (``surroundings._surface_sum``)."""
    if lam < S.DRAWN_FROM:
        return 0.0, -1.0
    return (5.0 * lam, 8.0 * lam) if 5.0 * lam < 1.6 * near else (0.0, 0.0)


def block(spec: S.Spec, near: float, foam: bool = True) -> dict:
    """The page's numbers of an ocean type's sea: what ``settings`` puts under ``sea`` besides the place."""
    d = S.drawn(spec)
    field = S.foam_field(d.rows, S.spec_bft(spec), spec.toward) if d.rows else None
    rows = []
    for i, (a, dx, dy, k, ph, w) in enumerate(d.rows):
        f0, f1 = _fade(2.0 * math.pi / k, near)
        rows.append([_r(v) for v in (a, dx, dy, k, ph, w, field.terms[i].c_sin, f0, f1)])
    rows.sort(key=lambda r: -r[0])
    sigma = math.sqrt(sum(r[0] ** 2 for r in rows) / 2.0) if rows else 0.0
    threshold = sea_types.foam_threshold(spec, d.rows) if (foam and rows) else S.THRESHOLD_MAX
    caps = None
    if threshold < S.THRESHOLD_MAX - 1e-6:
        caps = {"at": _r(threshold), "edge": S.EDGE, "colour": list(S.FOAM),
                "terms": [[_r(v) for v in (t.kx, t.ky, t.wt, t.phase, t.c_cos, t.m_amp, t.m_kx, t.m_ky, t.m_wt,
                                           t.m_phase)] for t in field.terms[len(rows):]]}
    return {"state": STATE, "rows": rows, "lam": _r(d.lam), "near": float(near), "waves": [], "fade": [], "own": 0,
            "sigma": _r(sigma), "amp": _r(2.7 * sigma), "bump": 0.0, "foam": None, "caps": caps,
            "deep": [_r(v) for v in (spec.colours or (S.DEEP, S.SCATTER))[0]],
            "scatter": [_r(v) for v in (spec.colours or (S.DEEP, S.SCATTER))[1]],
            "ripples": _r(spec.ripples), "rough": bool(S.spec_bft(spec) >= SPRAY_FROM)}


def _weights(sea: dict, r):
    """Every row's share at the distance r from the middle (rows first), the whole sea's fade in it."""
    r = np.asarray(r, float)
    x = np.clip((r - sea["near"]) / (0.6 * sea["near"]), 0.0, 1.0)
    whole = 1.0 - x * x * (3.0 - 2.0 * x)
    out = []
    for row in sea["rows"]:
        f0, f1 = row[7], row[8]
        w = 0.0 if f1 < 0.0 else 1.0 if f1 == 0.0 else np.clip((f1 - r) / (f1 - f0), 0.0, 1.0)
        out.append(w * whole)
    return out


def _sum(sea: dict, x, y, t):
    """(height, push x, push y, jxx, jxy, jyy) at the rest point (x, y)."""
    h = px = py = jxx = jxy = jyy = 0.0
    for row, w in zip(sea["rows"], _weights(sea, np.hypot(x, y))):
        a, dx, dy, k, ph, om = row[:6]
        p = k * (dx * x + dy * y) + ph - om * t
        s, c = a * w * np.sin(p), a * w * np.cos(p) * sea["lam"]
        h, px, py = h + s, px + dx * c, py + dy * c
        j = -sea["lam"] * k * s
        jxx, jxy, jyy = jxx + dx * dx * j, jxy + dx * dy * j, jyy + dy * dy * j
    return h, px, py, jxx, jxy, jyy


def surface(sea: dict, x, y, t):
    """(x, y, z) where the water that rests at (x, y) is at ``t`` (the page's vertex shader), metres from the sea's
    origin and level."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    h, px, py = _sum(sea, x, y, t)[:3]
    return x + px, y + py, h


def height(sea: dict, x, y, t):
    """The water's height above its level at the place (x, y) – ``fr_sea.js`` ``height``."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    x0, y0 = x + 0.0, y + 0.0
    if sea["lam"]:
        for _ in range(NEWTON):
            _h, px, py, jxx, jxy, jyy = _sum(sea, x0, y0, t)
            ex, ey = x0 + px - x, y0 + py - y
            a, d = 1.0 + jxx, 1.0 + jyy
            det = a * d - jxy * jxy
            x0, y0 = x0 - (d * ex - jxy * ey) / det, y0 - (a * ey - jxy * ex) / det
    return _sum(sea, x0, y0, t)[0]


def white(sea: dict, x, y, t):
    """The white caps' field F at the rest point (x, y): white above ``caps["at"]`` (``core.sea.foam_value``)."""
    x, y, t = (np.asarray(v, float) for v in (x, y, t))
    f = 0.0
    for a, dx, dy, k, ph, om, e, _f0, _f1 in sea["rows"]:
        f = f + e * np.sin(k * (dx * x + dy * y) + ph - om * t)
    for kx, ky, wt, ph, c, ma, mkx, mky, mwt, mph in (sea["caps"] or {}).get("terms", []):
        p = kx * x + ky * y + wt * t + ph
        if ma:
            p = p + ma * np.sin(mkx * x + mky * y + mwt * t + mph)
        f = f + c * np.cos(p)
    return f


# ---------------------------------------------------------------------------
# the short waves' loop
# ---------------------------------------------------------------------------

def detail(spec: S.Spec) -> tuple[dict, np.ndarray] | None:
    """The loop of the waves shorter than the rows' last one: ({size m, loop s, ratio, n, frames, cols, scale, drift},
    the picture: (h, w) bytes, the squares' x slopes first, then their y slopes, row 0 = y 0 of the first square).
    A slope = (byte - 127.5) / 127.5 x ``scale``. None for a sea without short waves worth drawing."""
    w = S.detail_from(spec)
    if w <= 0.0:
        return None
    k0 = float(S.k_of(w, spec.depth))
    if D.short_hs(spec, k0, k0 * DETAIL_TO ** 2) < D.MIN_HS:
        return None
    n, N = DETAIL_N, DETAIL_FRAMES
    size = D.TILE_WAVES * 2.0 * math.pi / k0
    m = np.fft.fftfreq(n, 1.0 / n)
    kx, ky = np.meshgrid(2.0 * math.pi * m / size, 2.0 * math.pi * m / size, indexing="xy")
    k = np.hypot(kx, ky)
    dk = 2.0 * math.pi / size
    F = np.where((k >= k0) & (k < k0 * DETAIL_TO), S.density(spec, kx, ky), 0.0)
    rng = np.random.default_rng([int(spec.seed), 407])
    h0 = np.sqrt(F * dk * dk / 4.0) * (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n)))
    om = np.asarray(S.omega_of(np.maximum(k, 1e-12), spec.depth), float)     # (in the water: the page adds the current)
    loop = DETAIL_PERIODS * 2.0 * math.pi / float(S.omega_of(k0, spec.depth))
    turns = np.round(om * loop / (2.0 * math.pi)).astype(np.int64)             # whole turns: a seamless loop
    table = np.exp(-2j * math.pi * np.arange(N) / N)
    sx, sy = np.empty((N, n, n), np.float32), np.empty((N, n, n), np.float32)
    for i in range(N):
        hk = h0 * table[(turns * i) % N]
        sx[i] = np.fft.ifft2(1j * kx * hk).real * (n * n) * 2.0
        sy[i] = np.fft.ifft2(1j * ky * hk).real * (n * n) * 2.0
    sigma = float(np.sqrt((sx ** 2 + sy ** 2).mean() / 2.0))
    if sigma <= 0.0:
        return None
    scale = DETAIL_CLIP * sigma
    cells = np.concatenate([sx, sy])
    cells = np.clip(np.rint(cells / scale * 127.5 + 127.5), 0, 255).astype(np.uint8)
    rows = -(-len(cells) // DETAIL_COLS)
    sheet = np.full((rows * n, DETAIL_COLS * n), 128, np.uint8)
    for i, c in enumerate(cells):
        r, q = divmod(i, DETAIL_COLS)
        sheet[r * n:(r + 1) * n, q * n:(q + 1) * n] = c
    ux, uy = S.current_vector(spec)
    return ({"size": _r(size), "loop": _r(loop), "ratio": D.TILE_RATIO, "n": n, "frames": N, "cols": DETAIL_COLS,
             "scale": _r(scale), "drift": [_r(ux), _r(uy)]}, sheet)
