"""Covers of building-site machines (task 0891g): a pressed hood with even gaps, louvred pockets, letters – one way to draw what nearly all of them have.

No modules here: bulldozer, rollers, paver, rigs, generators … call ``shell``. Metres; x forward, y left, z up.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, cross, m3, prism, rbox, solid
from .loader_bodies import groove, louvres

ROUND = m3.JoinType.Round
UP = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])                 # X.turned draws about y: put it upright
AHEAD = np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])            # … or looking forward


def shell(name, mat, pts, radii, half, e=.04, y=0.0, gaps=(), pockets=(), front=None, back=None, cuts=(), sides=BOTH, top=(), inside="dark") -> list:
    """The outline ``pts`` (x, z) from ``y - half`` to ``y + half``, its rims round with ``e``.

    ``gaps`` = outlines (x, z) of covers in its sides: a groove of 5 mm at Close-up. ``pockets`` = [(x0, x1, z0, z1, slats)]: louvred openings in its sides.
    ``front`` / ``back`` = (half width, z0, z1, bars) of a grille in that end, 0.05 deep. ``top`` = [x, …]: gaps across its top. ``cuts`` = solids taken out.
    ``sides`` = on which sides gaps and pockets are."""
    P = np.asarray(pts, float)
    n, g = pick(9, 4, 1), pick(5, 2, 1)
    radii = [max(r, e * 1.05) for r in (radii if np.ndim(radii) else [radii] * len(P))]        # a corner sharper than its rim makes the light jump
    out = []
    M = X.cushion(P, radii, SIDE, y - half, y + half, e if X.near() else 0, n, g)
    curve = X.Curve(P, radii, SIDE, y - half, y + half, e if X.near() else 1e-4)
    for s in sides if X.near() else ():
        q = y + s * half
        for x0, x1, z0, z1, k in pockets:
            M = M - prism(cross(rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], min(.02, (z1 - z0) / 4), pick(4, 1, 1))), SIDE, *sorted((q - s * .024, q + s * .1)))
            out += louvres("LOUVRE", x0, x1, z0, z1, k, q, s)
        for o in gaps if K.close() else ():
            M = M - prism(groove(np.asarray(o, float)), SIDE, *sorted((q - s * .010, q + s * .1)))
    if K.close():
        zt = P[:, 1].max()
        for x in top:
            M = M - prism(cross([(x, y - half - 1), (x + .005, y - half - 1), (x + .005, y + half + 1), (x, y + half + 1)]), TOP, z_at(P, x) - .010, zt + .1)
    for end, way in ((front, 1), (back, -1)):
        if end is None:
            continue
        w, z0, z1, bars = end
        x = x_at(P, (z0 + z1) / 2, way)
        lean = math.atan2(x_at(P, z1, way) - x_at(P, z0, way), z1 - z0)
        if X.near():
            M = M - prism(cross(rounded([(y - w, z0), (y + w, z0), (y + w, z1), (y - w, z1)], .03, pick(5, 2, 1))), FRONT, *sorted((x - way * (.055 + abs(math.tan(lean)) * (z1 - z0) / 2), x + way * .3)))
        out += mesh(x, y, w, z0, z1, way, lean, bars)
    for c in cuts:
        M = M - c
    return [X.true(solid(name, mat, M, 32), curve), *out]


def z_at(P, x) -> float:
    """The outline's upper side at ``x``."""
    Q, z = np.vstack([P, P[:1]]), []
    for a, b in zip(Q, Q[1:]):
        if min(a[0], b[0]) <= x <= max(a[0], b[0]) and abs(a[0] - b[0]) > 1e-9:
            z.append(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))
    return max(z)


def x_at(P, z, way=1) -> float:
    """The outline's front (``way`` 1) or rear end at the height ``z``."""
    Q, x = np.vstack([P, P[:1]]), []
    for a, b in zip(Q, Q[1:]):
        if min(a[1], b[1]) <= z <= max(a[1], b[1]) and abs(a[1] - b[1]) > 1e-9:
            x.append(a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]))
    return max(x) if way > 0 else min(x)


def mesh(x, y, w, z0, z1, way, lean=0.0, bars=9, mat="blackpaint") -> list:
    """A cooler's grille in an end, before the dark; it leans with its face."""
    h = z1 - z0
    out = [rbox("COOLER", "dark", (.004, 2 * w, h), (-way * .046, 0, 0), 0, 0)]
    if X.near():
        for z in np.linspace(-h / 2, h / 2, pick(2 * bars, max(4, bars // 2), 2) + 1)[1:-1]:
            out.append(rbox("GRILLE", mat, (.010, 2 * w, pick(.007, .018, .02)), (-way * .016, 0, z), 0, 0))
        for q in np.linspace(-w, w, pick(max(3, round(w * 14)), 3, 2) + 1)[1:-1]:
            out.append(rbox("GRILLE", mat, (.008, .010, h), (-way * .024, q, 0), 0, 0))
    a, b = math.cos(lean), math.sin(lean)
    R = np.array([[a, 0, b], [0, 1.0, 0], [-b, 0, a]])
    return [p.moved(R, (x, y, (z0 + z1) / 2)) for p in out]


def letters(text, high, at, to=(0, 1, 0), wide=9.0, mat=None) -> list:
    """Big painted letters in the middle of a place on a side that looks ``to``, smaller where they would be wider than ``wide``. Close-up only."""
    if not K.close():
        return []
    q, w = X.bold(text, high), K.against(at, to)
    a = min(p.V[:, 0].min() for p in q)
    b = max(p.V[:, 0].max() for p in q)
    k = min(1.0, wide / (b - a))
    for p in q:
        p.mat = mat or p.mat
    return [p.moved(t=(-(a + b) / 2, 0, 0)).moved(np.diag([k, k, 1.0])).moved(*w) for p in q]


def latch(x, y, z, s) -> list:
    return few(X.slab("COVER LATCH", "blackpaint", rounded([(x - .022, z - .04), (x + .022, z - .04), (x + .022, z + .04), (x - .022, z + .04)], .010, 3), SIDE, *sorted((y - s * .004, y + s * .006)), .003))


def grip(a, b, out_, r=.011, off=.05) -> list:
    """A handle bent out of a round bar from ``a`` to ``b``, standing ``off`` out."""
    from ..machines import bent
    if not X.near():
        return []
    a, b, o = np.asarray(a, float), np.asarray(b, float), np.asarray(out_, float) * off
    return [tube("GRAB HANDLE", "blackpaint", bent([tuple(a), tuple(a + o), tuple(b + o), tuple(b)], off * .5, pick(6, 5, 1)), r, pick(8, 6, 3))]


def tread(name, mat, x0, x1, y0, y1, z, t=.008) -> list:
    """A walking plate, its pattern of small bars at Close-up."""
    out = [rbox(name, mat, (x1 - x0, y1 - y0, t), ((x0 + x1) / 2, (y0 + y1) / 2, z - t / 2), 0, 0)]
    if K.close():
        nx, ny = max(1, int((x1 - x0) / .075)), max(1, int((y1 - y0) / .075))
        c = math.sqrt(.5)
        for i in range(nx):
            for j in range(ny):
                q = 1 if (i + j) % 2 else -1
                R = np.array([[c, -q * c, 0], [q * c, c, 0], [0, 0, 1.0]])
                p = rbox(name, mat, (.040, .008, .003), (0, 0, .0012), 0, 0)
                p.T = p.T[(p.V[p.T][:, :, 2] > .001).any(1)]
                out.append(p.moved(R, (x0 + (i + .5) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny, z)))
    return out
