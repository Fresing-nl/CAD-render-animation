"""Study 0597, piece S: wave rays and an eikonal solve over a depth map (no Blender, no SciPy).

For one wave of frequency omega (rad/s, in the water) the local wave number k(h) follows omega^2 = g k tanh(k h); the
phase speed is c = omega / k, the group speed cg = c (1 + 2kh / sinh 2kh) / 2.

**Rays** (geometric optics, e.g. Mei, "The applied dynamics of ocean surface waves", ch. 3; Dean & Dalrymple, "Water wave
mechanics for engineers and scientists", ch. 4 – the equations from memory, not checked at the source here): with s the
distance along a ray and theta its direction,

    dx/ds = cos theta,  dy/ds = sin theta,  dtheta/ds = (sin theta dc/dx - cos theta dc/dy) / c,  dPhi/ds = k

started on the offshore edge (x = x0) with Snell's law across that line (k_ref sin theta0 = k_edge sin theta), so the
phase is continuous with the open sea there. Between two neighbouring rays the energy flux a^2 cg b stays the same
(b = their distance across the ray): a / a_edge = sqrt(cg_e b0 / (cg b)). Where neighbouring rays cross (b changes
sign: a caustic) the amplitude factor is capped (``B_MIN``: b >= b0 / 4, i.e. refraction x 2 at most) and the samples
after it are marked "crossed". The rays' samples are put on the map grid by a bilinear splat; each sample gives a
node its own phase moved by k . (node - sample) (exact for a plane wave), and where several ray families reach a node
the **first arrival** (the smallest phase = the earliest, Phi = omega x travel time) is kept – so the map is
continuous except where the families meet (marked).

**Eikonal** (the other obvious way): |grad Phi| = k(x, y) solved on the grid by fast sweeping (Zhao 2005, "A fast
sweeping method for Eikonal equations", Math. Comp. 74 – Godunov's upwind update, from memory), vectorised one column
(or one row) at a time; the amplitude from the transport equation along e = grad Phi / |grad Phi|:
e . grad L = -div e, L = ln(a^2 cg) (same sweeping, first-order upwind).
"""

from __future__ import annotations

import math

import numpy as np

G = 9.81
H_STOP = 0.05          # m: a ray stops where the water is this shallow (the waterline)
B_MIN = 0.25           # the ray tube may narrow to this share of its width at the edge (refraction factor <= 2)
PHASE_TOL = 0.6        # rad: estimates of a node within this of the first arrival are averaged


# ---------------------------------------------------------------------------------------------------------------
# dispersion
# ---------------------------------------------------------------------------------------------------------------


def kh_of_q(q):
    """kh from q = omega^2 h / g (kh tanh kh = q): Eckart's guess then Newton (3 steps reach 1e-12)."""
    q = np.maximum(np.asarray(q, float), 1e-12)
    kh = q / np.sqrt(np.tanh(q))
    for _ in range(4):
        th = np.tanh(kh)
        f = kh * th - q
        df = th + kh * (1.0 - th * th)
        kh = kh - f / df
    return kh


def disp(omega, h):
    """k, c, cg and dc/dh at depth h (arrays broadcast)."""
    h = np.maximum(np.asarray(h, float), 1e-4)
    q = omega * omega * h / G
    kh = kh_of_q(q)
    th = np.tanh(kh)
    k = kh / h
    c = omega / k
    n = 0.5 * (1.0 + 2.0 * kh / np.sinh(np.minimum(2.0 * kh, 700.0)))
    n = np.where(kh > 300, 0.5, n)
    cg = c * n
    dkh_dq = 1.0 / (th + kh * (1.0 - th * th))
    dc_dh = omega * (kh - q * dkh_dq) / (kh * kh)
    return k, c, cg, dc_dh


def k_of(omega, h):
    if h is None or h <= 0:
        return omega * omega / G
    return float(disp(omega, h)[0])


# ---------------------------------------------------------------------------------------------------------------
# rays
# ---------------------------------------------------------------------------------------------------------------


class Rays:
    """The rays of several waves at once, as arrays [wave, ray, step]."""

    def __init__(self, xs, ys, phi, kx, ky, cg, alive, b, cross, K, wave_of, edge):
        self.x, self.y, self.phi, self.kx, self.ky = xs, ys, phi, kx, ky
        self.cg, self.alive, self.b, self.cross, self.K = cg, alive, b, cross, K
        self.wave_of = wave_of
        self.edge = edge


def trace(field, omegas, k_refs, thetas, x0=-500.0, y_lo=-700.0, y_hi=700.0, dy=2.0, ds=2.0, n_steps=None,
          x_end=None):
    """Rays of every wave (``omegas`` rad/s, the open sea's ``k_refs`` 1/m, directions ``thetas`` rad from +x) from
    the edge x = x0, ``dy`` m apart along it, stepped ``ds`` m (midpoint rule) until the water is shallower than
    ``H_STOP`` (frozen there) or they leave the grid. Returns :class:`Rays` ([wave, ray, step] arrays)."""
    omegas = np.asarray(omegas, float)
    k_refs = np.asarray(k_refs, float)
    thetas = np.asarray(thetas, float)
    W = len(omegas)
    yy = np.arange(y_lo, y_hi + 1e-9, dy)
    R = len(yy)
    half = field.half
    if n_steps is None:
        n_steps = int(2.2 * (2 * half) / ds)
    if x_end is None:
        x_end = half
    om = np.repeat(omegas, R)
    x = np.full(W * R, float(x0))
    y = np.tile(yy, W)
    h_e, _, _ = field.sample(x, y)
    k_e = disp(om, h_e)[0]
    sin_t = np.repeat(k_refs * np.sin(thetas), R) / k_e          # Snell across the edge line
    ok = np.abs(sin_t) < 0.999
    th = np.arcsin(np.clip(sin_t, -0.999, 0.999))
    th = np.where(np.repeat(np.cos(thetas), R) < 0, math.pi - th, th)   # (waves running out to sea: never used)
    ok &= np.repeat(np.cos(thetas), R) > 0.05
    phi = np.repeat(k_refs * np.cos(thetas), R) * x0 + np.repeat(k_refs * np.sin(thetas), R) * y
    alive = ok.copy()

    shape = (n_steps + 1, W * R)
    X = np.empty(shape, np.float32)
    Y = np.empty(shape, np.float32)
    P = np.empty(shape, np.float64)
    TH = np.empty(shape, np.float32)
    KK = np.empty(shape, np.float32)
    CG = np.empty(shape, np.float32)
    AL = np.empty(shape, bool)

    def rhs(x, y, th):
        h, hx, hy = field.sample(x, y)
        k, c, cg, dc = disp(om, h)
        cx, cy = dc * hx, dc * hy
        dth = (np.sin(th) * cx - np.cos(th) * cy) / c
        return h, k, cg, dth

    h, k, cg, dth = rhs(x, y, th)
    for j in range(n_steps + 1):
        X[j], Y[j], P[j], TH[j], KK[j], CG[j], AL[j] = x, y, phi, th, k, cg, alive
        if j == n_steps:
            break
        # midpoint step
        xm = x + 0.5 * ds * np.cos(th)
        ym = y + 0.5 * ds * np.sin(th)
        thm = th + 0.5 * ds * dth
        hm, km, cgm, dthm = rhs(xm, ym, thm)
        xn = x + ds * np.cos(thm)
        yn = y + ds * np.sin(thm)
        thn = th + ds * dthm
        phin = phi + ds * km
        hn, kn, cgn, dthn = rhs(xn, yn, thn)
        away = (np.abs(yn) > half + 40.0) & (np.sin(thn) * yn > 0)      # off the grid's side and leaving it
        go = alive & (hn > H_STOP) & (xn < x_end) & ~away & (np.abs(yn) < half + 3000.0)
        x = np.where(go, xn, x)
        y = np.where(go, yn, y)
        th = np.where(go, thn, th)
        phi = np.where(go, phin, phi)
        k = np.where(go, kn, k)
        cg = np.where(go, cgn, cg)
        dth = np.where(go, dthn, dth)
        alive = go
        if not alive.any():
            X, Y, P, TH, KK, CG, AL = (a[:j + 2] for a in (X, Y, P, TH, KK, CG, AL))
            for a in (X, Y, P, TH, KK, CG, AL):
                a[j + 1] = a[j]
            AL[j + 1] = False
            break
    S = X.shape[0]

    def wr(a):                                              # [step, wave*ray] -> [wave, ray, step]
        return np.ascontiguousarray(a.reshape(S, W, R).transpose(1, 2, 0))

    X, Y, P, TH, KK, CG, AL = (wr(a) for a in (X, Y, P, TH, KK, CG, AL))
    # the ray tube: signed distance between the neighbours across the ray
    nx, ny = -np.sin(TH), np.cos(TH)
    dX = np.empty_like(X)
    dY = np.empty_like(Y)
    dX[:, 1:-1] = 0.5 * (X[:, 2:] - X[:, :-2])
    dY[:, 1:-1] = 0.5 * (Y[:, 2:] - Y[:, :-2])
    dX[:, 0], dY[:, 0] = X[:, 1] - X[:, 0], Y[:, 1] - Y[:, 0]
    dX[:, -1], dY[:, -1] = X[:, -1] - X[:, -2], Y[:, -1] - Y[:, -2]
    b = dX * nx + dY * ny
    nb_alive = AL.copy()
    nb_alive[:, 1:-1] &= AL[:, 2:] & AL[:, :-2]
    b0 = np.maximum(b[:, :, :1], 1e-9)
    rel = b / b0
    crossed = np.maximum.accumulate((rel < B_MIN) & nb_alive, axis=2)       # once a ray met a caustic it stays marked
    relc = np.clip(rel, B_MIN, None)
    K = np.sqrt(CG[:, :, :1] / CG / relc)
    K = np.where(nb_alive | ~AL, K, np.nan)                 # a ray whose neighbour stopped: its tube is unknown
    wave_of = np.arange(W)
    return Rays(X, Y, P, KK * np.cos(TH), KK * np.sin(TH), CG, AL, b, crossed, K.astype(np.float32), wave_of, x0)


def grid(rays, step=4.0, half=500.0, wave=None, only_first=True):
    """Put one wave's ray samples on a map grid (nodes ``step`` m apart over -half … half).

    Returns phi (rad, the full phase without the row's own phase and time), K (amplitude factor), cover (the weight of
    the samples that reached a node: 0 = a hole – a shadow), multi (True where another ray family arrived later than
    the first: a caustic / crossing)."""
    n = int(round(2 * half / step)) + 1
    sel = slice(None) if wave is None else wave
    X = rays.x[sel].ravel().astype(float)
    Y = rays.y[sel].ravel().astype(float)
    P = rays.phi[sel].ravel()
    KX = rays.kx[sel].ravel().astype(float)
    KY = rays.ky[sel].ravel().astype(float)
    K = rays.K[sel].ravel().astype(float)
    A = rays.alive[sel].ravel()
    m = A & np.isfinite(K) & (np.abs(X) <= half) & (np.abs(Y) <= half)
    X, Y, P, KX, KY, K = X[m], Y[m], P[m], KX[m], KY[m], K[m]
    fx = (X + half) / step
    fy = (Y + half) / step
    j0 = np.clip(np.floor(fx).astype(np.int64), 0, n - 2)
    i0 = np.clip(np.floor(fy).astype(np.int64), 0, n - 2)
    u, v = fx - j0, fy - i0
    idx, est, wts, kk = [], [], [], []
    for di, dj, w in ((0, 0, (1 - u) * (1 - v)), (0, 1, u * (1 - v)), (1, 0, (1 - u) * v), (1, 1, u * v)):
        ii, jj = i0 + di, j0 + dj
        xn = -half + jj * step
        yn = -half + ii * step
        idx.append(ii * n + jj)
        est.append(P + KX * (xn - X) + KY * (yn - Y))
        wts.append(w)
        kk.append(K)
    idx = np.concatenate(idx)
    est = np.concatenate(est)
    wts = np.concatenate(wts)
    kk = np.concatenate(kk)
    first = np.full(n * n, np.inf)
    np.minimum.at(first, idx, est)
    take = est <= first[idx] + PHASE_TOL
    late = ~take & (wts > 0.05)
    sw = np.bincount(idx[take], wts[take], n * n)
    sp = np.bincount(idx[take], (wts * est)[take], n * n)
    sk = np.bincount(idx[take], (wts * kk)[take], n * n)
    multi = np.bincount(idx[late], wts[late], n * n) > 0.2
    with np.errstate(invalid="ignore", divide="ignore"):
        phi = np.where(sw > 1e-6, sp / sw, np.nan)
        Km = np.where(sw > 1e-6, sk / sw, 0.0)
    return phi.reshape(n, n), Km.reshape(n, n), sw.reshape(n, n), multi.reshape(n, n)


def fill_holes(phi, wet, iters=400):
    """Holes in a phase map (shadows behind an island) filled from their neighbours (Jacobi smoothing) so the phase
    stays continuous; the amplitude there is 0 anyway."""
    phi = phi.copy()
    hole = ~np.isfinite(phi)
    if not hole.any():
        return phi
    known = ~hole
    base = np.where(known, phi, 0.0)
    cur = base.copy()
    mean = np.nanmean(phi)
    cur[hole] = mean
    for _ in range(iters):
        p = np.pad(cur, 1, mode="edge")
        avg = 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
        cur = np.where(known, base, avg)
    return cur


# ---------------------------------------------------------------------------------------------------------------
# eikonal by fast sweeping + transport
# ---------------------------------------------------------------------------------------------------------------


def eikonal(kmap, step, phi_left, sweeps=12, tol=1e-6):
    """|grad Phi| = kmap on a grid [row = y, col = x] (kmap = inf: land), Phi given on the left column (the edge).
    Fast sweeping (Gauss–Seidel in the four diagonal orders), Godunov's update; the nodes of one anti-diagonal do not
    depend on each other in a sweep, so each diagonal is one vector step. Returns Phi and the number of sweeps run.
    The sides of the grid are open: waves coming in through them are not known – make the grid wider than the area
    you need by (its length across the shore) x tan(the waves' angle)."""
    ny, nx = kmap.shape
    INF = 1e30
    phi = np.full((ny + 2, nx + 2), INF)                    # a frame of INF round the grid
    fixed = np.zeros((ny + 2, nx + 2), bool)
    phi[1:-1, 1] = phi_left
    fixed[1:-1, 1] = True
    f = np.full((ny + 2, nx + 2), INF)
    f[1:-1, 1:-1] = np.where(np.isfinite(kmap), kmap * step, INF)
    ii, jj = np.indices((ny, nx))
    diag = ii + jj
    order = np.argsort(diag.ravel(), kind="stable")
    bounds = np.searchsorted(diag.ravel()[order], np.arange(nx + ny))
    bounds = np.append(bounds, ny * nx)
    lists = [(ii.ravel()[order[bounds[d]:bounds[d + 1]]], jj.ravel()[order[bounds[d]:bounds[d + 1]]])
             for d in range(nx + ny - 1)]
    done = 0
    for it in range(sweeps):
        change = 0.0
        for sy, sx in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            P = phi[::sy, ::sx]
            Fv = f[::sy, ::sx]
            Fx = fixed[::sy, ::sx]
            for (ri, rj) in lists:
                i = ri + 1
                j = rj + 1
                pl, pr, pd, pu = P[i, j - 1], P[i, j + 1], P[i - 1, j], P[i + 1, j]
                xl = pl <= pr
                yl = pd <= pu
                a = np.where(xl, pl, pr)
                b = np.where(yl, pd, pu)
                fv = Fv[i, j]
                # the slowness half-way to the upwind neighbour (second order along a ray; plain Godunov takes the
                # node's own and drifts by about (k_shore - k_edge) x step / 2)
                fa = np.where(xl, Fv[i, j - 1], Fv[i, j + 1])
                fb = np.where(yl, Fv[i - 1, j], Fv[i + 1, j])
                fa = np.where(fa >= INF * 0.5, fv, fa)
                fb = np.where(fb >= INF * 0.5, fv, fb)
                old = P[i, j]
                lo = np.minimum(a, b)
                f1 = 0.5 * (fv + np.where(a <= b, fa, fb))
                f2 = 0.5 * fv + 0.25 * (fa + fb)
                dd = np.abs(a - b)
                two = 0.5 * (a + b + np.sqrt(np.maximum(2 * f2 * f2 - dd * dd, 0.0)))
                new = np.where(dd >= f2, lo + f1, two)
                new = np.where((fv >= INF * 0.5) | Fx[i, j], old, np.minimum(old, new))
                fin = new < INF * 0.5
                if fin.any():
                    change = max(change, float(np.max(np.where(fin, old - new, 0.0), initial=0.0)))
                P[i, j] = new
        done = it + 1
        if change < tol and it > 0:
            break
    out = phi[1:-1, 1:-1]
    return np.where(out < INF * 0.5, out, np.nan), done


def transport(phi, cg, step, L_left, sweeps=6, div_cap=None):
    """L = ln(a^2 cg) from e . grad L = -div e (e = the unit direction of grad phi), first-order upwind, swept like the
    eikonal; L given on the left column. Returns L (nan on land)."""
    ny, nx = phi.shape
    gy, gx = np.gradient(np.where(np.isfinite(phi), phi, np.nan), step)
    nrm = np.hypot(gx, gy)
    ex = np.where(nrm > 0, gx / nrm, 1.0)
    ey = np.where(nrm > 0, gy / nrm, 0.0)
    ex = np.nan_to_num(ex, nan=1.0)
    ey = np.nan_to_num(ey, nan=0.0)
    dey, _ = np.gradient(ey, step)
    _, dex = np.gradient(ex, step)
    div = dex + dey
    if div_cap is not None:
        div = np.clip(div, -div_cap, div_cap)
    wet = np.isfinite(phi)
    L = np.full((ny, nx), np.nan)
    L[:, 0] = L_left
    axx, ayy = np.abs(ex), np.abs(ey)
    for _ in range(sweeps):
        for j in range(1, nx):                               # waves run towards +x: one pass left to right …
            up_x = L[:, j - 1]
            col = L[:, j]
            prev = np.concatenate([[np.nan], col[:-1]])
            nxt = np.concatenate([col[1:], [np.nan]])
            up_y = np.where(ey[:, j] > 0, prev, nxt)
            ux = np.nan_to_num(up_x, nan=0.0)
            uy = np.nan_to_num(up_y, nan=0.0)
            wx = np.where(np.isfinite(up_x), axx[:, j], 0.0)
            wy = np.where(np.isfinite(up_y), ayy[:, j], 0.0)
            den = wx + wy
            new = (wx * ux + wy * uy - step * div[:, j]) / np.maximum(den, 1e-9)
            L[:, j] = np.where(wet[:, j] & (den > 1e-6), new, np.nan)
        # … and the y-coupling settles over the sweeps (a column's neighbours use the previous sweep's values)
    return L
