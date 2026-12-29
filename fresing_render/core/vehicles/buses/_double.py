"""What the ends of both double-deckers share (task 0888d): the floor of the upper deck up to the glass, a board with lamps behind a pane, how heights follow the bus's own."""
from __future__ import annotations

import numpy as np

from ..bus_kit import dress, lamp_over, part, rbox, shoulder, smoothstep, tagged

QUICK = (5e-5, 1.3)                                                  # how these ends are thinned (``End.quick``): half the time of the usual way


def lifted(points, knots, k=1):
    """Heights drawn for one bus, moved to another's: ``knots`` = ((as drawn, …), (as it is, …))."""
    a, b = knots
    if a == b:
        return points
    return [(*p[:k], float(np.interp(p[k], a, b)), *p[k + 1:]) for p in (tuple(q) for q in points)]


def board(e, s, z0, z1, wide, back=.060):
    """The dark board of the sign behind a pane from ``z0`` to ``z1``."""
    a, b = s.line([(0, z0), (0, z1)], "front")[0]
    up = (b - a) / np.linalg.norm(b - a)
    n = np.array([up[2], 0, -up[0]])
    e.out.append(rbox("DESTINATION SIGN", "dark", (.03, wide + .08, z1 - z0 + .03), (-.017, 0, 0), .004, 0).moved(np.stack([n, [0, 1.0, 0], up], 1), (a + b) / 2 - n * back))


def rim(e, r, depth):
    """The turned edge of a pane's black field, for ``Sheet.cut``: from close by only. Thinned with its face at the level "near", a 1.5 mm edge pulled the face's shine askew (dark triangles round the wipers)."""
    return {"r": r, "depth": depth} if e.close else {"lip": False}


def small_lamp(s, L, lamps, nm, kind, mat, y, z, size, r=.003, tag="OUTLINE LAMP", out=.010, fn=""):
    """A lamp stuck on the skin (the left one)."""
    P, N = s.line([(y, z)], "front")
    q = tagged(dress(s.S, tag, mat, P[0] + N[0] * out, N[0], size, r), nm, "face")
    L.append(q), lamps.append(lamp_over(nm, kind, [q], (1, 0, 0), function=fn))


def closed(e, v, name, back):
    """The step down behind an end to the roof between the painted edges; the roof's line exactly that of the tiles."""
    t, r = v.roof_z + v.fairing, 1.050
    q = float(shoulder(v.half, t, inner=r)[-1, 1]) - .002
    e.out.append(part(back, "body", np.array([(.004, r, v.roof_z - .03), (.004, -r, v.roof_z - .03), (.004, -r, q), (.004, 0, t - .006), (.004, r, q)]), np.array([[0, 2, 1], [0, 3, 2], [0, 4, 3]]), 20))
    # ``End.meet`` reads the joint off one piece in 24 directions; here the painted panel ends above the corner glass, which that moved 5 cm inwards. So: every piece that
    # reaches the joint counts, only its skin (what looks outwards; a turned edge or a lining does not), and what is shared out is the way to that line.
    c, low, reach = np.array([v.half - .50, t - .70]), t - .62, .24
    turn = lambda P: np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])                                               # noqa: E731
    L = shoulder(v.half, t, n=120, inner=0.0)
    L = np.concatenate([[(v.half, t - .69)], L[np.argsort(turn(L))]])                                          # (and on straight down)
    L = np.stack([np.interp(np.linspace(0, 120, 2000), np.arange(121), q) for q in L.T], 1)                    # (fine: straight between two points, not round)
    line, far = turn(L), np.hypot(*(L - c).T)
    flat = lambda P: np.stack([np.abs(P[:, 1]), P[:, 2]], 1)                                                   # noqa: E731
    e.out[:] = [p for p in e.out if len(p.T)]                          # (drawn for a bus of another height, a piece may have nothing left)
    skin = [p for p in e.out if not p.name.endswith("BACK") and p.V[:, 0].min() < reach]
    here = [(np.abs(p.V[:, 0]) < .006) & (p.V[:, 2] > low) for p in skin]
    V, N = (np.concatenate([getattr(p, q)[k] for p, k in zip(skin, here)]) for q in "VN")
    a = turn(flat(V))
    off = np.hypot(*(flat(V) - c).T) - np.interp(a, line, far)
    out = np.cos(a) * N[:, 1] * np.sign(V[:, 1]) + np.sin(a) * N[:, 2] > .6                                    # it looks outwards: skin, no turned edge and no lining
    a, off = a[out & (np.abs(off) < .09)], off[out & (np.abs(off) < .09)]
    if not len(a):
        return
    k = np.floor(a / .06)
    own = np.array([(a[b], off[b]) for n in np.unique(k) for b in [np.flatnonzero(k == n)[np.argmax(off[k == n])]]])
    for p in skin:
        on = (p.V[:, 0] < reach) & (p.V[:, 2] > low)
        W = p.V[on]
        a = turn(flat(W))
        d = -np.interp(a, *own.T) * (1 - smoothstep(np.clip(W[:, 0] / reach, 0, 1))) * smoothstep(np.clip((W[:, 2] - low) / .06, 0, 1))
        gap = np.interp(a, line, far) - np.hypot(*(flat(W) - c).T)
        d = np.minimum(d, np.maximum(gap, 0)) * (1 - smoothstep(np.clip((gap - .10) / .12, 0, 1)))              # never past the roof's line, and nothing well inside it: a screen's upper corner came 2 cm in
        p.V = p.V.copy()
        p.V[on] = W + np.stack([0 * d, np.sign(W[:, 1]) * np.cos(a) * d, np.sin(a) * d], 1)
