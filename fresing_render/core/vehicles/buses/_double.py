"""What the ends of both double-deckers share (task 0888d): the floor of the upper deck up to the glass, a board with lamps behind a pane, how heights follow the bus's own."""
from __future__ import annotations

import numpy as np

from ..kit import Part
from ..bus_kit import dress, lamp_over, part, rbox, shoulder, tagged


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
    # The line at the joint is read off every piece that reaches it: the painted panel alone ends above the corner glass, which then moved 5 cm inwards.
    # Only the skin counts (a lining behind it would push it out), and between two points the way to the roof's line is shared out, not the line itself: at the light level there are few.
    V = np.concatenate([p.V for p in e.out if not p.name.endswith("BACK")])
    V = V[(np.abs(V[:, 0]) < .006) & (V[:, 2] > t - .40)]
    c = np.array([v.half - .50, t - .70])
    turn = lambda P: np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])                                               # noqa: E731
    L = shoulder(v.half, t, n=120, inner=0.0)
    L = L[np.argsort(turn(L))]
    far = lambda a: np.interp(a, turn(L), np.hypot(*(L - c).T))                                               # noqa: E731
    Q = np.stack([np.abs(V[:, 1]), V[:, 2]], 1)
    a, off = turn(Q), np.hypot(*(Q - c).T) - far(turn(Q))
    a, off = a[np.abs(off) < .05], off[np.abs(off) < .05]
    if len(a) < 4:
        return
    k = np.floor(a / .06)
    own = np.array([(a[b], off[b]) for n in np.unique(k) for b in [np.flatnonzero(k == n)[np.argmax(off[k == n])]]])
    A = np.linspace(turn(L)[0], turn(L)[-1], 480)
    r = far(A) + np.interp(A, *own.T)
    e.out.append(Part("LINE BACK", "body", np.stack([0 * A, c[0] + r * np.cos(A), c[1] + r * np.sin(A)], 1), np.zeros((0, 3), int), np.zeros((480, 3))))
    e.meet(v.half, t, "LINE BACK")
    e.out.pop()
