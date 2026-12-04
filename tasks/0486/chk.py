"""Task 0486: my own checks of a wound rope's middle line (pure NumPy, written from the briefs, not from the code)."""
import math
import numpy as np


def sample(S, path, step=None, lo=0.0, hi=None):
    d = path.spool.d
    hi = path.total if hi is None else hi
    step = step or d / 8
    L = np.arange(lo, hi, step)
    phi, a, r, k = S.at(path, L)
    return L, np.asarray(phi, float), np.asarray(a, float), np.asarray(r, float), np.asarray(k)


def closest(P, turns, d, apart=0.75):
    """smallest distance from each point to any point >= apart turn further/earlier (grid hash, cell d)."""
    cell = d * 1.01
    keys = np.floor(P / cell).astype(np.int64)
    from collections import defaultdict
    grid = defaultdict(list)
    for i, kk in enumerate(map(tuple, keys)):
        grid[kk].append(i)
    best = np.full(len(P), np.inf)
    offs = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]
    for kk, idx in grid.items():
        idx = np.array(idx)
        cand = []
        for o in offs:
            c = grid.get((kk[0] + o[0], kk[1] + o[1], kk[2] + o[2]))
            if c:
                cand.extend(c)
        cand = np.array(cand)
        D = np.linalg.norm(P[idx][:, None, :] - P[cand][None, :, :], axis=2)
        far = np.abs(turns[idx][:, None] - turns[cand][None, :]) >= apart
        D[~far] = np.inf
        best[idx] = np.minimum(best[idx], D.min(axis=1))
    return best


def check(S, path, step=None, lo=0.0, hi=None):
    """dict: min gap / d (and where), the largest corner beyond the curve's own turn, radius below the first layer,
    axial overrun past the flanges."""
    sp = path.spool
    d = sp.d
    L, phi, a, r, k = sample(S, path, step, lo, hi)
    P = np.asarray(S.xyz(phi, a, r), float)
    turns = np.cumsum(np.r_[0.0, np.abs(np.diff(phi))]) / (2 * math.pi)
    g = closest(P, turns, d)
    i = int(np.argmin(g))
    out = dict(n=len(L), gap_min_d=float(g[i] / d), gap_at_L=float(L[i]), gap_layer=int(k[i]))
    # corners: angle between successive chords minus what a smooth curve of radius >= ~r would give
    v = np.diff(P, axis=0)
    ln = np.linalg.norm(v, axis=1)
    ok = ln > 1e-9
    u = v[ok] / ln[ok, None]
    ang = np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1)))
    rr = r[1:][ok][1:]
    own = np.degrees(ln[ok][1:] / np.maximum(rr, 1e-9))
    exc = ang - own
    j = int(np.argmax(exc))
    out.update(corner_deg=float(ang[j]), corner_excess_deg=float(exc[j]), corner_at_L=float(L[1:][ok][j]))
    if sp.kind == "DRUM":
        out.update(r_below_r1=float(sp.r1 - r.min()), a_min=float(a.min()), a_max=float(a.max()),
                   a_lo=float(sp.a_lo), a_hi=float(sp.a_hi),
                   flange_overrun=float(max(sp.a_lo + d / 2 - a.min(), a.max() - (sp.a_hi - d / 2))))
    return out
