"""Study 0597, piece S: today's sea (``core/sea.Spec``) breaking on a curved coast – the maps a shore band would need.

For every row of the sea that runs towards the land (and is long enough to feel the bottom) two maps over the shore
area, made once from rays over the depth map (``rays.py``):

* ``dphi`` – the phase so far **minus the open sea's plane** k (dx x + dy y): 0 where the water is as deep as the
  Spec's own depth, so the row is drawn as ``amp K sin(k (d . x) + dphi + phase - omega t)`` and the maps do nothing
  in deep water; small numbers, fine for a 16-bit picture;
* ``K`` – the amplitude factor (shoaling x refraction, from the edge of the band, 1 there).

Then, from all rows together: the unbroken Hs map, the **breaking** (Hs <= GAMMA h, carried along the rays: a wave
that broke on the bar stays smaller behind it – the saturated bore of the surf zone), the white water (a brightness map
x a fade in time from the peak group's phase: no picture sequence), the run-up (Stockdon et al. 2006) and the wet sand.

Rows are **grouped** by period and direction (``group_rows``): a group's maps serve each of its rows with the row's own
plane, phase and frequency, its residual phase scaled by the frequency ratio (``scale``) and its shoaling corrected
(``shoal``) – both from the depth at the point, cheap enough for Geometry Nodes and a shader.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import rays as RY  # noqa: E402
from fresing_render.core import sea as S  # noqa: E402

G = 9.81
GAMMA = 0.78           # breaking: Hs at most GAMMA x depth (McCowan 1894's 0.78, as 0312; study 0396: h ~ 1.3 H)
FOAM_FADE = 4.0        # s: the app's sea "Foam fade" default
DRY_FADE = 40.0        # s: wet sand dries (shine fades) – a look, not a measurement
SWASH_CRESTS = 8       # the wet-sand formula looks back over this many swash crests


# ---------------------------------------------------------------------------------------------------------------
# rows
# ---------------------------------------------------------------------------------------------------------------


def rows_of(spec_or_rows, depth=None, current=(0.0, 0.0)):
    """The sea's rows as arrays: amp, theta (rad from +x), k_ref (the row's own k in the Spec's water), phase,
    omega (seen from a fixed point – the row's own), omega_w (in the water: the current taken off; the shore band
    uses it for the depth), L0 (deep-water length of omega_w, m)."""
    if isinstance(spec_or_rows, S.Spec):
        d = S.drawn(spec_or_rows)
        rows, depth, current = d.rows, d.depth, d.current
    else:
        rows = spec_or_rows
    a = np.array([r[0] for r in rows])
    dx = np.array([r[1] for r in rows])
    dy = np.array([r[2] for r in rows])
    k = np.array([r[3] for r in rows])
    ph = np.array([r[4] for r in rows])
    om = np.array([S.row_omega(r) for r in rows])
    ow = om - k * (dx * current[0] + dy * current[1])
    return dict(amp=a, dx=dx, dy=dy, theta=np.arctan2(dy, dx), k_ref=k, phase=ph, omega=om, omega_w=ow,
                L0=2 * math.pi * G / ow ** 2, depth=float(depth or 0.0))


def shoreward(rows, min_cos=0.05):
    """Rows that run towards the land (+x)."""
    return rows["dx"] > min_cos


# ---------------------------------------------------------------------------------------------------------------
# maps
# ---------------------------------------------------------------------------------------------------------------


class Maps:
    """Per wave: dphi, K (float arrays [wave, ny, nx]), multi (caustic / crossing), cover; the grid; the rays of
    ``keep`` waves (for breaking along the rays)."""

    def __init__(self, step, half, omegas, k_refs, thetas, dphi, K, multi, cover, kept, times):
        self.step, self.half = step, half
        self.omegas, self.k_refs, self.thetas = omegas, k_refs, thetas
        self.dphi, self.K, self.multi, self.cover = dphi, K, multi, cover
        self.kept = kept
        self.times = times
        n = dphi.shape[-1]
        self.g = np.linspace(-half, half, n)
        self.X, self.Y = np.meshgrid(self.g, self.g)


def _y_range(theta, half, x0, x_far):
    t = math.tan(theta)
    span = (x_far - x0) * 0.9
    lo = -half - 40 - max(t, 0) * span
    hi = half + 40 - min(t, 0) * span
    return lo, hi


def make_maps(field, omegas, k_refs, thetas, step=4.0, dy=2.0, ds=4.0, keep=(), x_far=300.0, wet=None,
              batch=1):
    """Trace every wave (rows or group centres) and grid its rays. ``keep`` = indices of waves whose rays are kept."""
    import time
    half = field.half
    x0 = -half
    omegas, k_refs, thetas = (np.asarray(v, float) for v in (omegas, k_refs, thetas))
    W = len(omegas)
    n = int(round(2 * half / step)) + 1
    dphi = np.zeros((W, n, n), np.float32)
    K = np.zeros((W, n, n), np.float32)
    multi = np.zeros((W, n, n), bool)
    cover = np.zeros((W, n, n), np.float32)
    kept = {}
    g = np.linspace(-half, half, n)
    X, Y = np.meshgrid(g, g)
    order = np.argsort(thetas)
    t_trace = t_grid = 0.0
    for b0 in range(0, W, batch):
        idx = order[b0:b0 + batch]
        los, his = zip(*(_y_range(thetas[i], half, x0, x_far) for i in idx))
        t0 = time.perf_counter()
        R = RY.trace(field, omegas[idx], k_refs[idx], thetas[idx], x0=x0, y_lo=min(los), y_hi=max(his), dy=dy, ds=ds)
        t1 = time.perf_counter()
        for m, i in enumerate(idx):
            phi, Km, cov, mul = RY.grid(R, step=step, half=half, wave=m)
            plane = k_refs[i] * (np.cos(thetas[i]) * X + np.sin(thetas[i]) * Y)
            d = phi - plane
            if wet is not None:
                d = np.where(wet, d, np.nan)
            d = _fill(d, wet)
            dphi[i] = d
            K[i] = _fill_gaps(Km, cov)
            multi[i] = mul
            cover[i] = cov
            if i in keep:
                kept[int(i)] = _subset(R, m)
        t_trace += t1 - t0
        t_grid += time.perf_counter() - t1
    out = Maps(step, half, omegas, k_refs, thetas, dphi, K, multi, cover, kept, dict(trace_s=t_trace, grid_s=t_grid))
    out.edge_depth = float(np.mean(field.depth_at(np.full(21, x0), np.linspace(-half, half, 21))))
    return out


def _fill_gaps(K, cover, reach=3):
    """Small gaps between diverging rays (no sample within a node's cell) take their neighbours' mean; a gap wider
    than ``reach`` nodes stays 0 (a shadow)."""
    have = cover > 1e-6
    if have.all():
        return K
    val = np.where(have, K, 0.0)
    w = have.astype(float)
    for _ in range(reach):
        pv = np.pad(val, 1)
        pw = np.pad(w, 1)
        sv = pv[:-2, 1:-1] + pv[2:, 1:-1] + pv[1:-1, :-2] + pv[1:-1, 2:]
        sw = pw[:-2, 1:-1] + pw[2:, 1:-1] + pw[1:-1, :-2] + pw[1:-1, 2:]
        new = ~(w > 0) & (sw > 0)
        val = np.where(new, sv / np.maximum(sw, 1e-9), val)
        w = np.where(new, 1.0, w)
    return val


def _subset(R, m):
    return RY.Rays(R.x[m:m + 1], R.y[m:m + 1], R.phi[m:m + 1], R.kx[m:m + 1], R.ky[m:m + 1], R.cg[m:m + 1],
                   R.alive[m:m + 1], R.b[m:m + 1], R.cross[m:m + 1], R.K[m:m + 1], np.array([0]), R.edge)


def _fill(d, wet=None):
    """Phase residual where no ray came (shadows, land): carried along each row of the grid (towards +x, the last
    value), then a short smoothing so it stays continuous; on land it only feeds the swash's phase."""
    out = d.copy()
    bad = ~np.isfinite(out)
    if not bad.any():
        return out
    # forward fill along +x
    idx = np.where(~bad, np.arange(out.shape[1])[None, :], 0)
    np.maximum.accumulate(idx, axis=1, out=idx)
    filled = np.take_along_axis(np.nan_to_num(out, nan=0.0), idx, axis=1)
    first_ok = (~bad).argmax(axis=1)
    still = bad & (np.arange(out.shape[1])[None, :] < first_ok[:, None])
    filled = np.where(still, np.nan, filled)
    filled = RY.fill_holes(filled, None, iters=60) if np.isnan(filled).any() else filled
    # smooth what was filled (the wet values stay as they are): no steps from one grid row to the next on the beach
    cur = np.where(bad, filled, out)
    for _ in range(150):
        p = np.pad(cur, 1, mode="edge")
        avg = 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
        cur = np.where(bad, avg, out)
    return cur


def sample(arr, half, step, x, y):
    """Bilinear read of a map (or a stack [w, ny, nx]) at points."""
    n = arr.shape[-1]
    fx = np.clip((np.asarray(x, float) + half) / step, 0, n - 1.000001)
    fy = np.clip((np.asarray(y, float) + half) / step, 0, n - 1.000001)
    j, i = fx.astype(np.int64), fy.astype(np.int64)
    u, v = fx - j, fy - i
    return (arr[..., i, j] * (1 - u) + arr[..., i, j + 1] * u) * (1 - v) + \
        (arr[..., i + 1, j] * (1 - u) + arr[..., i + 1, j + 1] * u) * v


# ---------------------------------------------------------------------------------------------------------------
# breaking
# ---------------------------------------------------------------------------------------------------------------


def hs_unbroken(amps, K):
    """Significant height per node if nothing broke: 4 sqrt(sum (a K)^2 / 2)."""
    return 4.0 * np.sqrt(0.5 * np.einsum("w,wij->ij", amps ** 2, K.astype(float) ** 2))


def saturation(depth, hs_unb, rays_peak, step, half, gamma=GAMMA):
    """The share of the wave height left after breaking, per node: along each of the peak wave's rays the running
    minimum of GAMMA h / Hs_unbroken (energy lost stays lost; behind a bar the waves re-form smaller), gridded.
    Also the distance (m) each node lies past the ray's breaking point (0 before it). Nodes no ray reached:
    min(1, GAMMA h / Hs) on the spot."""
    ratio = np.where(hs_unb > 1e-6, gamma * np.maximum(depth, 0.0) / np.maximum(hs_unb, 1e-9), 10.0)
    ratio = np.minimum(ratio, 1.0)
    R = rays_peak
    x, y, al = R.x[0].astype(float), R.y[0].astype(float), R.alive[0]
    r = sample(ratio, half, step, x, y)
    r = np.where(al, r, 1.0)
    run = np.minimum.accumulate(r, axis=1)
    broke = run < 0.999
    seg = np.hypot(np.diff(x, axis=1), np.diff(y, axis=1))
    seg = np.concatenate([np.zeros((x.shape[0], 1)), seg], axis=1)
    s_past = np.cumsum(np.where(broke, seg, 0.0), axis=1)
    n = ratio.shape[0]
    m = al & (np.abs(x) <= half) & (np.abs(y) <= half)
    fx = (x[m] + half) / step
    fy = (y[m] + half) / step
    j0 = np.clip(np.floor(fx).astype(np.int64), 0, n - 2)
    i0 = np.clip(np.floor(fy).astype(np.int64), 0, n - 2)
    u, v = fx - j0, fy - i0
    cnt = np.zeros(n * n)
    sat = np.zeros(n * n)
    sp = np.zeros(n * n)
    for di, dj, w in ((0, 0, (1 - u) * (1 - v)), (0, 1, u * (1 - v)), (1, 0, (1 - u) * v), (1, 1, u * v)):
        idx = (i0 + di) * n + j0 + dj
        cnt += np.bincount(idx, w, n * n)
        sat += np.bincount(idx, w * run[m], n * n)
        sp += np.bincount(idx, w * s_past[m], n * n)
    with np.errstate(invalid="ignore", divide="ignore"):
        sat = np.where(cnt > 1e-3, sat / np.maximum(cnt, 1e-9), np.nan).reshape(n, n)
        sp = np.where(cnt > 1e-3, sp / np.maximum(cnt, 1e-9), np.nan).reshape(n, n)
    sat = np.where(np.isfinite(sat), np.minimum(sat, ratio), ratio)
    sp = np.where(np.isfinite(sp), sp, 0.0)
    return sat, sp


def white_brightness(sat, s_past, scale=60.0):
    """White water's brightness per node (0 … 1): strongest at the breaking line, fading shoreward to the bore's
    thinner foam (0.35) over ``scale`` m; 0 where nothing broke."""
    broke = sat < 0.999
    return np.where(broke, 0.35 + 0.65 * np.exp(-s_past / scale), 0.0) * np.clip((1 - sat) * 8, 0, 1)


def foam_now(bright, phase_peak, omega_peak, t, fade=FOAM_FADE):
    """White water at time t: the brightness x exp(-age / fade), age = the time since the peak group's last crest
    passed (its phase from the map) – the foam lies behind each breaking crest and fades. A formula of the map and t
    only (a shader can do it)."""
    p = phase_peak - omega_peak * t
    age = np.mod(0.5 * math.pi - p, 2 * math.pi) / omega_peak
    return bright * np.exp(-age / fade)


# ---------------------------------------------------------------------------------------------------------------
# run-up and wet sand
# ---------------------------------------------------------------------------------------------------------------


def stockdon(H0, Tp, beta):
    """Run-up (Stockdon, Holman, Howd & Sallenger 2006, Coastal Engineering 53, eq. 19 – the formula from memory, not
    checked at the source here): setup = 0.35 beta sqrt(H0 L0), swash S = sqrt(H0 L0 (0.563 beta^2 + 0.004)),
    R2% = 1.1 (setup + S / 2). H0 deep-water Hs, L0 = g Tp^2 / 2 pi, beta the foreshore slope."""
    L0 = G * Tp * Tp / (2 * math.pi)
    setup = 0.35 * beta * math.sqrt(H0 * L0)
    swash = math.sqrt(H0 * L0 * (0.563 * beta * beta + 0.004))
    return dict(setup=1.1 * setup, swash=1.1 * swash, r2=1.1 * (setup + 0.5 * swash), L0=L0,
                iribarren=beta / math.sqrt(H0 / L0))


def hunt(H0, Tp, beta):
    """Hunt (1959) for regular waves on a smooth slope: R = H0 xi, xi = beta / sqrt(H0 / L0) (from memory)."""
    L0 = G * Tp * Tp / (2 * math.pi)
    return H0 * beta / math.sqrt(H0 / L0)


def swash_level(setup, swash, psi, group=None):
    """The waterline's height at swash phase psi (rad, = omega_p t - phi): setup + swash/2 x cos psi, the swash
    modulated by wave groups (``group`` = the group's phase; None: no groups)."""
    a = 0.5 * swash * (1.0 if group is None else (0.6 + 0.4 * np.cos(group)))
    return setup + a * np.cos(psi)


def wetness(z, setup, swash, phi_map, omega_p, t, omega_g=None, dry_fade=DRY_FADE, crests=SWASH_CRESTS):
    """Wet sand (0 … 1) at ground height z and time t, with no Python at playback: the swash's crests reach
    setup + a(t_n) where t_n are the last ``crests`` crest times at this point (from the peak phase map); the newest
    crest that reached z gives the age, wetness = exp(-age / dry_fade). Under the water now: 1. A loop of 8 in a
    shader."""
    psi = omega_p * t - phi_map
    now = swash_level(setup, swash, psi, None if omega_g is None else omega_g * t - phi_map * (omega_g / omega_p))
    wet_now = z <= now
    t_last = t - np.mod(psi, 2 * math.pi) / omega_p          # the newest crest at or before t
    age = np.full(np.broadcast(z, t_last).shape, np.inf)
    Tp = 2 * math.pi / omega_p
    for n in range(crests - 1, -1, -1):                       # oldest first; a newer reach overwrites
        tn = t_last - n * Tp
        grp = None if omega_g is None else omega_g * tn - phi_map * (omega_g / omega_p)
        top = swash_level(setup, swash, 0.0, grp)
        reached = z <= top
        age = np.where(reached, t - tn, age)
    w = np.where(np.isfinite(age), np.exp(-age / dry_fade), 0.0)
    return np.where(wet_now, 1.0, w)


# ---------------------------------------------------------------------------------------------------------------
# groups of rows
# ---------------------------------------------------------------------------------------------------------------


def group_rows(rows, sel, G_n, seed=0, iters=40, w_period=0.12, w_dir=math.radians(12)):
    """Group the selected rows by period and direction: weighted k-means on (ln T / w_period, theta / w_dir), weights
    = energy (amp^2). Returns labels (-1 = not selected) and the centres (omega, theta) – the energy-weighted means."""
    idx = np.where(sel)[0]
    T = 2 * math.pi / rows["omega_w"][idx]
    f = np.stack([np.log(T) / w_period, rows["theta"][idx] / w_dir], 1)
    w = rows["amp"][idx] ** 2
    G_n = max(1, min(G_n, len(idx)))
    # deterministic start: the G_n most energetic rows spread out (farthest-point)
    c = [f[np.argmax(w)]]
    for _ in range(G_n - 1):
        d = np.min([np.sum((f - cc) ** 2, 1) for cc in c], 0) * w
        c.append(f[np.argmax(d)])
    c = np.array(c)
    lab = np.zeros(len(idx), int)
    for _ in range(iters):
        d = ((f[:, None, :] - c[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for g in range(G_n):
            m = lab == g
            if m.any():
                c[g] = (f[m] * w[m, None]).sum(0) / w[m].sum()
    labels = np.full(len(rows["amp"]), -1)
    labels[idx] = lab
    om = np.exp(c[:, 0] * w_period)
    om = 2 * math.pi / om
    th = c[:, 1] * w_dir
    return labels, om, th


# ---------------------------------------------------------------------------------------------------------------
# the surface
# ---------------------------------------------------------------------------------------------------------------


def row_maps_from_group(rows, r, gmaps, g, depth, how="local"):
    """dphi and K of row r from group g's maps (``gmaps``): the residual phase scaled by the ratio of the row's to
    the group's residual wave number at the local depth (``how`` = 'local'), or by the frequency ratio ('omega'), or
    not at all ('none'); the shoaling put right by sqrt(cg_g / cg_r) at the local depth, relative to the edge."""
    om_r, om_g = rows["omega_w"][r], gmaps.omegas[g]
    kr_ref, kg_ref = rows["k_ref"][r], gmaps.k_refs[g]
    h = np.maximum(depth, 0.05)
    kr, _, cgr, _ = RY.disp(om_r, h)
    kg, _, cgg, _ = RY.disp(om_g, h)
    if how == "local":
        # dphi grows by (k - k_ref) per metre; the row's growth over the group's at the local depth
        den = kg - kg_ref
        s = np.where(np.abs(den) > 1e-6, (kr - kr_ref) / np.where(np.abs(den) > 1e-6, den, 1.0), om_r / om_g)
        s = np.clip(s, 0.0, 6.0)
    elif how == "omega":
        s = om_r / om_g
    else:
        s = 1.0
    dphi = gmaps.dphi[g] * s
    he = gmaps.edge_depth
    _, _, cgr_e, _ = RY.disp(om_r, he)
    _, _, cgg_e, _ = RY.disp(om_g, he)
    K = gmaps.K[g] * np.sqrt((cgg / cgg_e) / (cgr / cgr_e))
    return dphi, K


def surface(rows, use, X, Y, t, dphi, K, sat=None):
    """eta at the points: sum over the rows ``use`` of amp K sat sin(k_ref (d . x) + dphi + phase - omega t)."""
    eta = np.zeros(np.broadcast(X, Y).shape)
    for n, r in enumerate(use):
        p = rows["k_ref"][r] * (rows["dx"][r] * X + rows["dy"][r] * Y) + dphi[n] + rows["phase"][r] - rows["omega"][r] * t
        eta += rows["amp"][r] * K[n] * np.sin(p)
    if sat is not None:
        eta *= sat
    return eta


# ---------------------------------------------------------------------------------------------------------------
# a lattice of maps in (period, direction): each row reads its four neighbours
# ---------------------------------------------------------------------------------------------------------------


def lattice(rows, sel, n_t, n_th, q=(0.02, 0.98)):
    """Nodes of a lattice in (ln T, theta) over the selected rows (energy quantiles ``q`` of each): returns the
    lattice's periods, directions and every node's (omega, theta)."""
    idx = np.where(sel)[0]
    T = 2 * math.pi / rows["omega_w"][idx]
    th = rows["theta"][idx]
    w = rows["amp"][idx] ** 2

    def wq(v, p):
        o = np.argsort(v)
        c = np.cumsum(w[o]) / w.sum()
        return float(np.interp(p, c, v[o]))
    lt = np.linspace(math.log(wq(T, q[0])), math.log(wq(T, q[1])), n_t) if n_t > 1 else \
        np.array([math.log(wq(T, 0.5))])
    la = np.linspace(wq(th, q[0]), wq(th, q[1]), n_th) if n_th > 1 else np.array([wq(th, 0.5)])
    TT, AA = np.meshgrid(lt, la, indexing="ij")
    return lt, la, 2 * math.pi / np.exp(TT.ravel()), AA.ravel()


def lattice_weights(lt, la, T_row, th_row):
    """The four lattice nodes of a row and their bilinear weights (clamped at the lattice's edges)."""
    def one(axis, v):
        if len(axis) == 1:
            return (0, 0, 1.0)
        f = np.clip((v - axis[0]) / (axis[1] - axis[0]), 0, len(axis) - 1 - 1e-9)
        i = int(f)
        return (i, i + 1, 1.0 - (f - i))
    i0, i1, wi = one(lt, math.log(T_row))
    j0, j1, wj = one(la, th_row)
    n_th = len(la)
    return [(i0 * n_th + j0, wi * wj), (i0 * n_th + j1, wi * (1 - wj)), (i1 * n_th + j0, (1 - wi) * wj),
            (i1 * n_th + j1, (1 - wi) * (1 - wj))]


def row_maps_from_lattice(rows, r, maps, lt, la):
    """dphi and K of row r: the bilinear mix of its four lattice nodes' maps (the row's own plane, phase and
    frequency stay its own)."""
    d = 0.0
    K = 0.0
    for node, w in lattice_weights(lt, la, 2 * math.pi / rows["omega_w"][r], rows["theta"][r]):
        if w == 0:
            continue
        d = d + w * maps.dphi[node]
        K = K + w * maps.K[node]
    return d, K
