"""Soft parts (prep P0648, from study 0300): read a spring, a bellows or a rubber block from its mesh alone, and the
axial deformer's formula in plain NumPy. No Blender.

* ``classify(v, f)`` -> "spring" | "bellows" | "block" | "" – what the shape is (the build's Find springs and rubber
  asks it after the part type / name said "Springs" or "Rubber parts").
* ``spring(v, f)`` -> a dict of the spring's numbers: axis, the bottom seat's centre (``origin``), outer Ø (bottom and
  top: conical), wire (round, or rectangular: axial ``wire`` x radial ``radial``), length as drawn (``free``), turns,
  active / dead turns, pitch, hand, kind (compression | extension), ends (closed | ground | open | open_ground | hooks),
  the coil body (``body0`` / ``body1``: outside it hooks ride rigid with their seat), the solid length worked out from
  the drawn shape, and the numbers the deformer needs (``z1``, ``z2``, ``phi1``).
* ``bellows(v, f)`` -> axis, origin, OD / ID, length, folds, the plain cuffs at both ends (``z1``, ``z2``), the shortest
  and longest length worked out from the folds' flanks.
* ``axial(v, spec, L, lateral)`` – the new place of every point when the seats are ``L`` apart along the axis (and
  ``lateral`` apart across it): exactly what the Geometry Nodes group "FR soft axial" does (the tests compare the two),
  and what the web 3D model's morph target is made from (0651: the map is linear in ``L``).

Units: whatever the mesh is in (the app: metres, the part's own coordinates). The prep's widened test set is
``tools/make_test_soft.py`` (ground ends, conical, rectangular wire, drawn squeezed, extension hooks, left hand).
"""

from __future__ import annotations

import math

import numpy as np

TWO_PI = 2.0 * math.pi


class SoftError(ValueError):
    """The shape is not what was asked for; the text says why in plain words."""


# ---------------------------------------------------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------------------------------------------------

def volume(v: np.ndarray, f: np.ndarray) -> float:
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(abs(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) / 6.0)


def _faces(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(n, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        n = n / (2.0 * area[:, None])
    n[~np.isfinite(n)] = 0.0
    return (a + b + c) / 3.0, n, area


def _frame(u):
    a = np.array([1.0, 0, 0]) if abs(u[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = np.cross(u, a)
    e1 /= np.linalg.norm(e1)
    return e1, np.cross(u, e1)


def _nelder_mead(fn, x0, step, n=300):
    pts = [np.asarray(x0, float)] + [np.asarray(x0, float) + np.eye(len(x0))[i] * step[i] for i in range(len(x0))]
    val = [fn(p) for p in pts]
    for _ in range(n):
        o = np.argsort(val)
        pts = [pts[i] for i in o]
        val = [val[i] for i in o]
        c = np.mean(pts[:-1], 0)
        xr = c + (c - pts[-1])
        fr = fn(xr)
        if fr < val[0]:
            xe = c + 2 * (c - pts[-1])
            fe = fn(xe)
            pts[-1], val[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < val[-2]:
            pts[-1], val[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c)
            fc = fn(xc)
            if fc < val[-1]:
                pts[-1], val[-1] = xc, fc
            else:
                pts = [pts[0] + 0.5 * (p - pts[0]) for p in pts]
                val = [fn(p) for p in pts]
    return pts[int(np.argmin(val))]


def _revolution_residual(x, pts, u0, e1, e2, size: float, bins: int = 64):
    """How far the points are from being a solid of revolution about the line given by x (tilt 2 + offset 2): the
    spread of their distance to the line within thin slices along it (any profile: a coil, a cone, a bellows), over the
    part's size (a fixed scale: a far-away line must not look good)."""
    u = u0 + x[0] * e1 + x[1] * e2
    u = u / np.linalg.norm(u)
    c = x[2] * e1 + x[3] * e2
    q = pts - c
    h = q @ u
    r = np.linalg.norm(q - np.outer(h, u), axis=1)
    off = r > 0.2 * float(r.max())                  # not the middle of a flat end face (a fan's centre point)
    h, r = h[off], r[off]
    lo, hi = float(h.min()), float(h.max())
    k = np.clip(((h - lo) / max(hi - lo, 1e-12) * bins).astype(int), 0, bins - 1)
    cnt = np.bincount(k, minlength=bins)
    mean = np.bincount(k, weights=r, minlength=bins) / np.maximum(cnt, 1)
    res = r - mean[k]
    return float(np.sqrt(np.mean(res * res))) / size, u, c


def symmetry_axis(v: np.ndarray):
    """The axis of a round part (a coil, a cone-shaped coil, a bellows, a buffer): the line about which the points'
    distance to it depends least on anything but the height along it. Started from each of the three main directions
    (SVD), refined by a 4-number search. Returns (u, c): the direction and a point on the line."""
    c0 = v.mean(0)
    pts = v[:: max(1, len(v) // 3000)] - c0
    _, s, vt = np.linalg.svd(pts, full_matrices=False)
    size = float(np.ptp(pts, 0).max()) or 1.0
    best = None
    for u0 in vt:
        e1, e2 = _frame(u0)
        x = _nelder_mead(lambda x: _revolution_residual(x, pts, u0, e1, e2, size)[0], [0, 0, 0, 0],
                         [0.05, 0.05, size / 20, size / 20], n=400)
        score, u, c = _revolution_residual(x, pts, u0, e1, e2, size)
        if best is None or score < best[0]:
            best = (score, u, c + c0)
    return best[1], best[2]


def _cyl(v, u, c):
    q = v - c
    h = q @ u
    rv = q - np.outer(h, u)
    r = np.linalg.norm(rv, axis=1)
    return h, rv, r


# ---------------------------------------------------------------------------------------------------------------------
# springs
# ---------------------------------------------------------------------------------------------------------------------

def _refine_axis(v, u, c, keep):
    """The axis again, from the points ``keep`` only (the coil without its hooks), started from (u, c)."""
    pts = v[keep]
    pts = pts[:: max(1, len(pts) // 3000)]
    c0 = pts.mean(0)
    pts = pts - c0
    size = float(np.ptp(pts, 0).max()) or 1.0
    e1, e2 = _frame(u)
    p0 = (c - c0) - u * ((c - c0) @ u)
    x0 = [0.0, 0.0, float(p0 @ e1), float(p0 @ e2)]
    x = _nelder_mead(lambda x: _revolution_residual(x, pts, u, e1, e2, size)[0], x0,
                     [0.01, 0.01, size / 200, size / 200], n=300)
    _s, u2, c2 = _revolution_residual(x, pts, u, e1, e2, size)
    return u2, c2 + c0


def _welded(v, decimals: int = 7):
    """A group number per vertex: vertices at the same place (the import splits them per CAD face) share it."""
    _, inv = np.unique(np.round(v, decimals), axis=0, return_inverse=True)
    return inv.reshape(-1)


def _follow(h, th, step: float):
    """The wire's angle along the coil from the outer line's points: started in the middle of the coil (only coil
    there) and followed up and down, each point taken only where the coil's local trend says it should be – a hook's or
    a loop's points beside the end turns are left out. ``step``: about one wire. Returns (h, angle, index) sorted."""
    order = np.argsort(h, kind="stable")
    hs, ts = h[order], th[order]
    n = len(hs)
    lo, hi = float(hs[0]), float(hs[-1])
    mid = np.nonzero((hs > lo + 0.4 * (hi - lo)) & (hs < lo + 0.6 * (hi - lo)))[0]
    if len(mid) < 4:
        mid = np.arange(max(0, n // 2 - 2), min(n, n // 2 + 2))
    ang = np.full(n, np.nan)
    ang[mid] = np.unwrap(ts[mid])
    s_mid = float(np.polyfit(hs[mid], ang[mid], 1)[0]) if np.ptp(hs[mid]) > 1e-12 else 0.0
    tol = 1.2                                            # a hook's far side is pi away

    def walk(idx):
        took = list(mid) if idx[0] > mid[-1] else list(mid[::-1])
        for j in idx:
            # the local trend: the accepted points of the last step (about a wire) of height
            near = [i for i in took[-60:] if abs(hs[i] - hs[j]) < 0.6 * step]
            if len(near) < 3:
                near = took[-6:]
            x, y = hs[near], ang[near]
            if np.ptp(x) > 1e-12:
                sl, ic = np.polyfit(x, y, 1)
                # the coil never turns slower than in its middle (closed end turns turn faster): a hook's loop that
                # stands still in angle as it rises is not followed
                if s_mid > 0 and sl < 0.7 * s_mid or s_mid < 0 and sl > 0.7 * s_mid:
                    sl = 0.7 * s_mid
                    ic = y[-1] - sl * x[-1]
                pred = sl * hs[j] + ic
            else:
                pred = y[-1]
            d = math.remainder(ts[j] - pred, TWO_PI)
            if abs(d) < tol:
                ang[j] = pred + d
                took.append(j)

    walk(np.arange(mid[-1] + 1, n))
    walk(np.arange(mid[0] - 1, -1, -1))
    keep = np.isfinite(ang)
    return hs[keep], ang[keep], order[keep]


def _poly_rel(h, r, deg: int = 3):
    """The coil's radius as a smooth curve of the height (a cone's bends at its closed ends too), fitted with the points
    far from it (hooks, loops) left out. Returns (r minus the curve, the points kept)."""
    x = (h - h.mean()) / (float(np.ptp(h)) or 1.0)
    A = np.stack([x ** k for k in range(deg + 1)], 1)
    ok = np.ones(len(h), bool)
    for _ in range(4):
        coef, *_ = np.linalg.lstsq(A[ok], r[ok], rcond=None)
        rel = r - A @ coef
        ok = np.abs(rel) < np.percentile(np.abs(rel), 75) * 2.0 + 1e-12
    return r - A @ coef, ok


def _slice_top(h, r, width: float):
    """How far each point lies inside the outermost point of its thin slice along the axis (0 = it is the outermost):
    the outer line of a coil whatever its radius does from turn to turn (a cone, closed ends)."""
    lo = float(h.min())
    k = ((h - lo) / max(width, 1e-12)).astype(int)
    n = int(k.max()) + 1
    top = np.full(n, -np.inf)
    np.maximum.at(top, k, r)
    return r - top[k]


def _is_helix(h, th, wire: float) -> bool:
    """The outer line follows ONE angle per height (a coil), not every angle at once (a ring of a solid of revolution:
    a bellows, a buffer): in thin slices along the axis the angles must bunch."""
    bins = max(8, int(float(np.ptp(h)) / max(wire / 8, 1e-12)))
    k = np.clip(((h - h.min()) / max(float(np.ptp(h)), 1e-12) * bins).astype(int), 0, bins - 1)
    cnt = np.bincount(k, minlength=bins)
    cs = np.bincount(k, weights=np.cos(th), minlength=bins)
    sn = np.bincount(k, weights=np.sin(th), minlength=bins)
    full = cnt >= 2
    if full.sum() < 4:
        return False
    rbar = np.hypot(cs[full], sn[full]) / cnt[full]
    return float(np.mean(rbar > 0.5)) > 0.6          # a ring gives ~0; a coil's slice +-60 deg gives ~0.8


def spring(v: np.ndarray, f: np.ndarray) -> dict:
    """A coil spring read from its mesh alone, in any placement. Raises SoftError when it is no coil spring."""
    v = np.asarray(v, float)
    f = np.asarray(f, np.int64)
    u, c = symmetry_axis(v)
    h, rv, r = _cyl(v, u, c)
    # 1. the coil's radius as a smooth curve of h; the points far from it (hooks, loops) left out; the axis once more
    rel, ok = _poly_rel(h, r)
    if (~ok).mean() > 0.02:
        u, c = _refine_axis(v, u, c, ok)
        h, rv, r = _cyl(v, u, c)
    lo, hi = float(h.min()), float(h.max())
    if hi - lo < 1e-9:
        raise SoftError("it is flat: not a coil spring")
    origin = c + u * lo
    h = h - lo
    free = hi - lo
    ref = rv[np.argmax(r)] / max(float(r.max()), 1e-12)
    side = np.cross(u, ref)
    th = np.arctan2(rv @ side, rv @ ref)
    rel, ok = _poly_rel(h, r)
    middle = ok & (h > 0.25 * free) & (h < 0.75 * free)      # only coil there
    if middle.sum() < 16:
        raise SoftError("no coil in the middle: not a coil spring")
    radial0 = 2.0 * float(np.percentile(rel[middle], 99.5))  # the outer half (hooks lie inside the coil)
    if radial0 <= 0.0:
        raise SoftError("no wire found: not a coil spring")
    # 2. round or rectangular wire: a rectangular one's faces look straight out or straight along the axis
    cen, nrm, area = _faces(v, f)
    hc, rvc, rc = _cyl(cen, u, c)
    er = rvc / np.maximum(rc, 1e-12)[:, None]
    nr = np.einsum("ij,ij->i", nrm, er)
    nu = nrm @ u
    square = (np.abs(nr) > 0.97) | (np.abs(nu) > 0.97)
    rect = float(area[square].sum() / max(area.sum(), 1e-30)) > 0.8
    # 3. the outer line of the wire: round – the outermost points (their height is the centre line's); rectangular –
    #    the top outer edge (an outer face and a top face meet there; the centre line is half the wire lower)
    if not rect:
        band = ok & (rel > 0.47 * radial0)          # the outermost row only (16 sides: the next row is at 0.462)
        if band.sum() < 0.5 * (ok & (_slice_top(h, r, radial0 / 8) > -0.03 * radial0)).sum():
            band = ok & (_slice_top(h, r, radial0 / 8) > -0.03 * radial0)     # a cone: the slices' outermost
    else:
        g = _welded(v)
        ng = int(g.max()) + 1
        outer_g = np.zeros(ng, bool)
        top_g = np.zeros(ng, bool)
        fo = nr > 0.9
        ft = nu > 0.9
        outer_g[g[f[fo].reshape(-1)]] = True
        top_g[g[f[ft].reshape(-1)]] = True
        band = ok & outer_g[g] & top_g[g] & (rel > 0.3 * radial0)
    if band.sum() < 20:
        raise SoftError("no coils found: not a coil spring")
    if not _is_helix(h[band], th[band], radial0):
        raise SoftError("its outside runs round, not along a coil: not a coil spring")
    hg, ang, idx = _follow(h[band], th[band], radial0)
    # the coil body: where the outer line has its steady number of points per wire of height (a hook's loop has few)
    nb = max(1, int(math.ceil((hg.max() - hg.min()) / radial0)))
    kb = np.clip(((hg - hg.min()) / radial0).astype(int), 0, nb - 1)
    cnt = np.bincount(kb, minlength=nb)
    dense = cnt >= 0.4 * float(np.median(cnt[cnt > 0]))
    if dense.any():                                      # only sparse ends are cut off (a sparse middle stays)
        a_ = int(np.argmax(dense))
        b_ = nb - int(np.argmax(dense[::-1]))
        sel = (kb >= a_) & (kb < b_)
        if sel.sum() >= 20:
            hg, ang, idx = hg[sel], ang[sel], idx[sel]
    sign = 1.0 if ang[-1] >= ang[0] else -1.0
    ang = ang * sign
    hand = "right" if sign > 0 else "left"
    turns = float(ang.max() - ang.min()) / TWO_PI
    if turns < 1.0:
        raise SoftError("less than one turn: not a coil spring")
    # 4. every point's angle along the wire (its turn from the outer line's height), then the radius along the wire:
    #    a conical spring's radius changes with the turn, not with the height
    phi_h = np.interp(h, hg, ang)
    kk = np.round((phi_h - sign * th) / TWO_PI)
    phi = sign * th + kk * TWO_PI
    B = np.stack([np.ones_like(phi), phi], 1)
    cr, *_ = np.linalg.lstsq(B[ok], r[ok], rcond=None)
    for _ in range(2):
        relp = r - B @ cr
        ok2 = ok & (np.abs(relp) < np.percentile(np.abs(relp[ok]), 75) * 2.0 + 1e-12)
        cr, *_ = np.linalg.lstsq(B[ok2], r[ok2], rcond=None)
    relp = r - B @ cr
    radial = 2.0 * float(np.percentile(relp[ok2], 99.5))   # the outer half: hooks and loops lie inside
    a_lo, a_hi = float(ang.min()), float(ang.max())
    R_bottom, R_top = float(cr[0] + cr[1] * a_lo), float(cr[0] + cr[1] * a_hi)
    if R_bottom > R_top:                                   # the coil's start is at the bottom (h = 0)
        pass
    # 5. the wire's size along the axis: round = its Ø; rectangular = volume / (radial size x the wire's length)
    if rect:
        pitch_rough = (hg[-1] - hg[0]) / max(turns, 1e-9)
        Rm = 0.5 * (R_bottom + R_top)
        length_c = turns * math.hypot(TWO_PI * Rm, pitch_rough)
        b0 = volume(v, f) / (radial * length_c)             # a first guess (ground ends make it a little small)
        bot = ok & outer_g[g] & np.zeros(ng, bool)[g]
        bot_g = np.zeros(ng, bool)
        bot_g[g[f[nu < -0.9].reshape(-1)]] = True
        bot = ok & outer_g[g] & bot_g[g] & (rel > 0.3 * radial0)
        if bot.sum() >= 20:
            ph = np.interp(h[bot] + b0, hg, ang)            # the bottom edge's turn, from the top edge b0 higher
            tb = sign * th[bot]
            pb = tb + np.round((ph - tb) / TWO_PI) * TWO_PI
            inside = (pb > ang.min()) & (pb < ang.max())
            gap = np.interp(pb[inside], ang, hg) - h[bot][inside]
            wire = float(np.median(gap)) if inside.sum() >= 10 else b0
        else:
            wire = b0
        hg = hg - wire / 2                                  # the top edge -> the centre line
    else:
        wire = radial
    # 6. ground ends: flat faces square to the axis at the two ends
    hc = hc - lo
    ring = TWO_PI * 0.5 * (R_bottom + R_top) * radial
    flat0 = float(area[(np.abs(nu) > 0.98) & (hc < 0.02 * wire)].sum())
    flat1 = float(area[(np.abs(nu) > 0.98) & (hc > free - 0.02 * wire)].sum())
    ground = flat0 > 0.05 * ring and flat1 > 0.05 * ring
    # 7. local pitch over about one wire: closed (dead) turns have pitch ~ wire, active ones more
    w = max(3, len(hg) // 150)
    ker = np.ones(w) / w
    hs = np.convolve(hg, ker, "valid")
    as_ = np.convolve(ang, ker, "valid")
    k = max(2, int(np.searchsorted(hs, hs[0] + wire)))
    k = min(k, max(2, len(hs) // 3))
    lp = np.full(len(hs), np.nan)
    for i in range(len(hs)):
        j0, j1 = max(0, i - k), min(len(hs) - 1, i + k)
        if as_[j1] > as_[j0]:
            lp[i] = TWO_PI * (hs[j1] - hs[j0]) / (as_[j1] - as_[j0])
    n = len(lp)
    mid = lp[n // 5: max(n // 5 + 1, 4 * n // 5)]
    med = float(np.nanmedian(mid))
    closed_body = med < 1.15 * wire
    body0, body1 = float(hg.min()) - wire / 2, float(hg.max()) + wire / 2
    hooks = body0 > 1.5 * wire or body1 < free - 1.5 * wire
    if closed_body:                                        # an extension spring: a closed body that opens evenly
        turns = max(turns, (body1 - body0) / wire - 1.0)
        z1, z2 = body0 + wire / 2, body1 - wire / 2
        pitch = (z2 - z1) / max(turns, 1e-9)
        active, dead = turns, 0.0
        phi1 = sign * a_lo
    else:
        act = lp > (wire + med) / 2
        if act.sum() < 3:
            act[:] = True
        ia = np.where(act)[0]
        core = ia[k:len(ia) - k] if len(ia) > 2 * k + 3 else ia     # the active turns away from their ends
        slope, icpt = np.polyfit(hs[core], as_[core], 1)
        pitch = TWO_PI / slope
        # where the closed end turns meet the active ones: the active line met by a line of pitch = wire through
        # each end of the wire (exact for a pitch that changes at a point; a smooth change gets its middle)
        sd = TWO_PI / wire
        i0, i1 = int(np.argmin(ang)), int(np.argmax(ang))

        def corner(h0, a0):
            return (a0 - icpt - sd * h0) / (slope - sd) if abs(slope - sd) > 1e-9 else h0

        z1 = float(np.clip(corner(hg[i0], ang[i0]), hg.min(), hg.max())) if not act[0] else float(hs[0])
        z2 = float(np.clip(corner(hg[i1], ang[i1]), hg.min(), hg.max())) if not act[-1] else float(hs[-1])
        active = (z2 - z1) / pitch
        dead = max(0.0, (turns - active) / 2)
        phi1 = sign * (slope * z1 + icpt)
    kind = "extension" if (closed_body or hooks) else "compression"
    if hooks:
        ends = "hooks"
    elif ground:
        ends = "ground" if dead > 0.4 else "open_ground"
    else:
        ends = "closed" if dead > 0.4 else "open"
    # 8. the solid length worked out from the drawn shape: every active turn closed up to the wire
    if kind == "extension":
        solid = free
    else:
        solid = free - active * max(pitch - wire, 0.0)
        if abs(R_top - R_bottom) / max(turns, 1e-9) > radial:   # a conical spring whose turns go inside each other
            solid = wire * (2.0 * dead + 1.0)
    return dict(kind=kind, ends=ends, section="rect" if rect else "round", hand=hand,
                axis=u.tolist(), origin=origin.tolist(), ref=ref.tolist(),
                od=2 * R_bottom + radial, od_top=2 * R_top + radial, wire=float(wire), radial=radial,
                free=free, turns=float(turns), active=float(active), dead=float(dead), pitch=float(pitch),
                body0=max(0.0, body0), body1=min(free, body1), z1=float(z1), z2=float(z2),
                phi1=float(math.remainder(phi1, TWO_PI)) % TWO_PI, solid=float(solid))


# ---------------------------------------------------------------------------------------------------------------------
# bellows and blocks
# ---------------------------------------------------------------------------------------------------------------------

def _profile(h, r, bins: int):
    """The outer radius in ``bins`` slices along h: (slice middles, largest r per slice; NaN where empty)."""
    edges = np.linspace(h.min(), h.max(), bins + 1)
    k = np.clip(np.searchsorted(edges, h, side="right") - 1, 0, bins - 1)
    rmax = np.full(bins, np.nan)
    np.fmax.at(rmax, k, r)
    return 0.5 * (edges[1:] + edges[:-1]), rmax


def _peaks(x, prominence: float):
    """Indices of the crests of a curve: local maxima that stand ``prominence`` above the lowest point between them
    and the crest before (slicing makes small zig-zags on a flank; those are no crests)."""
    x = np.asarray(x, float)
    cand = [i for i in range(1, len(x) - 1) if x[i] >= x[i - 1] and x[i] > x[i + 1]]
    out = []
    for i in cand:
        if not out:
            if x[i] - x[:i + 1].min() >= prominence:
                out.append(i)
            continue
        j = out[-1]
        if x[i] - x[j:i + 1].min() >= prominence and x[j] - x[j:i + 1].min() >= prominence:
            out.append(i)
        elif x[i] > x[j]:
            out[-1] = i                                  # the same crest, a higher point of it
    return out


def bellows(v: np.ndarray, f: np.ndarray | None = None) -> dict:
    """A bellows / folding boot read from its mesh: the axis, OD / ID, length, the number of folds and the plain cuffs
    at both ends (what keeps its size). Raises SoftError when it has no folds."""
    v = np.asarray(v, float)
    u, c = symmetry_axis(v)
    h, rv, r = _cyl(v, u, c)
    lo = float(h.min())
    h = h - lo
    L = float(h.max())
    mids, rmax = _profile(h, r, 240)
    good = np.isfinite(rmax)
    rm = np.interp(mids, mids[good], rmax[good])
    od, idia = 2 * float(rm.max()), 2 * float(np.percentile(rm, 3))
    depth = od / 2 - idia / 2
    if depth < 0.05 * od / 2:
        raise SoftError("no folds: not a bellows")
    # folds: the crests standing out more than half the fold depth
    pk = [i for i in _peaks(rm, 0.5 * depth) if rm[i] > idia / 2 + 0.5 * depth]
    if len(pk) < 2:
        raise SoftError("fewer than two folds: not a bellows")
    # the cuffs: from each end to where the first fold starts rising (a tenth of the depth over the ID)
    rising = np.nonzero(rm > idia / 2 + 0.1 * depth)[0]
    z1 = float(mids[rising[0]] - (mids[1] - mids[0]))
    z2 = float(mids[rising[-1]] + (mids[1] - mids[0]))
    pitch = (mids[pk[-1]] - mids[pk[0]]) / max(len(pk) - 1, 1)
    flank = math.hypot(pitch / 2, depth)
    body = z2 - z1
    longest = z1 + (L - z2) + 0.85 * 2 * flank * len(pk)
    shortest = z1 + (L - z2) + 0.25 * body
    ref = rv[np.argmax(r)] / max(float(r.max()), 1e-12)
    return dict(kind="bellows", axis=u.tolist(), origin=(c + u * lo).tolist(), ref=ref.tolist(), od=od, id=idia,
                free=L, folds=len(pk), pitch=float(pitch), z1=max(z1, 0.0), z2=min(z2, L),
                shortest=float(shortest), longest=float(longest))


def classify(v: np.ndarray, f: np.ndarray) -> str:
    """'spring', 'bellows', 'block' (a rubber buffer, mount, foot: squeezed as a whole) or '' (none of these)."""
    try:
        s = spring(v, f)
        if s["turns"] >= 1.5:
            return "spring"
    except (SoftError, np.linalg.LinAlgError, ValueError, FloatingPointError):
        pass
    try:
        bellows(v, f)
        return "bellows"
    except (SoftError, np.linalg.LinAlgError, ValueError):
        pass
    return "block" if len(v) >= 4 else ""


# ---------------------------------------------------------------------------------------------------------------------
# the axial deformer in plain NumPy (what "FR soft axial" does)
# ---------------------------------------------------------------------------------------------------------------------

def axial(v: np.ndarray, spec: dict, L: float, lateral=(0.0, 0.0, 0.0), helix: bool | None = None) -> np.ndarray:
    """Every point's new place (the part's coordinates) when the two seats are ``L`` apart along the axis, the top
    seat moved ``lateral`` across it. ``spec``: a reader's dict (spring or bellows). Springs follow the wire (it stays
    round, closed end turns keep their size, hooks ride with their seat); a bellows' folds get flatter or deeper.
    Never shorter than ``spec['solid']`` / ``spec['shortest']``."""
    v = np.asarray(v, float)
    u = np.asarray(spec["axis"], float)
    org = np.asarray(spec["origin"], float)
    ref = np.asarray(spec["ref"], float)
    is_spring = spec.get("kind") in ("compression", "extension") if helix is None else helix
    sgn = 1.0 if spec.get("hand", "right") == "right" else -1.0
    side = np.cross(u, ref) * sgn
    L0 = float(spec["free"])
    z1, z2 = float(spec["z1"]), float(spec["z2"])
    shortest = float(spec.get("solid", spec.get("shortest", 0.0)))
    L = max(float(L), shortest)
    q = v - org
    h = q @ u
    rv = q - np.outer(h, u)
    if is_spring:
        pitch, wire, phi1 = float(spec["pitch"]), float(spec["wire"]), float(spec["phi1"])
        b0, b1 = float(spec.get("body0", 0.0)), float(spec.get("body1", L0))
        th = np.arctan2(rv @ side, rv @ ref)
        span = z2 - z1
        phi2 = phi1 + span / pitch * TWO_PI
        k_dead = TWO_PI / wire
        below = np.minimum(h - z1, 0.0)
        above = np.maximum(h - z2, 0.0)
        phi_est = phi1 + np.clip((h - z1) / max(span, 1e-12), 0, 1) * (phi2 - phi1) + (below + above) * k_dead
        kk = np.round((phi_est - th) / TWO_PI)

        def zc_of(dk):
            phi = th + (kk + dk) * TWO_PI
            b2 = np.minimum(phi - phi1, 0.0)
            a2 = np.maximum(phi - phi2, 0.0)
            return z1 + np.clip((phi - phi1) / max(phi2 - phi1, 1e-12), 0, 1) * span + (b2 + a2) / k_dead

        zc = zc_of(0.0)
        for dk in (-1.0, 1.0):
            other = zc_of(dk)
            nearer = np.abs(h - other) < np.abs(h - zc)
            zc = np.where(nearer, other, zc)
        in_body = (h >= b0) & (h <= b1)                  # hooks and loops: the point itself (rides with its seat)
        zc = np.where(in_body, zc, h)
    else:
        zc = h
    dz = h - zc
    grow = L - L0
    m = zc + grow * np.clip((zc - z1) / max(z2 - z1, 1e-12), 0.0, 1.0)
    h2 = m + dz
    frac = np.clip(h / max(L0, 1e-12), 0.0, 1.0)
    lat = np.asarray(lateral, float)
    lat = lat - u * (lat @ u)
    return org + np.outer(h2, u) + rv + np.outer(frac, lat)


def wire_roundness(v_before: np.ndarray, v_after: np.ndarray, spec: dict, centre_before, centre_after) -> float:
    """Test helper: the largest change of a point's distance to the wire's centre line (round wire kept round = 0)."""
    d0 = np.linalg.norm(v_before - centre_before, axis=1)
    d1 = np.linalg.norm(v_after - centre_after, axis=1)
    return float(np.abs(d1 - d0).max())
