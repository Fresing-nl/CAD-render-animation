"""What several designs do alike (task 0837c1): paint the names, sort a hull's faces, put her lamps where the rules want them."""
from __future__ import annotations

import numpy as np

from . import fit as F, hull as H

E = np.array


def hull_parts(M, deck, angle=28.0, plain=None, name="HULL") -> list:
    """The hull's solid as painted parts: what looks up at a deck's height or higher is ``deck``, the rest ``hull``. ``plain(middles, normals,
    keys)`` may change the keys."""
    def sort(c, n):
        k = np.where((n[:, 2] > .85) & (c[:, 2] > deck - .06), "deck", "hull").astype(object)
        if plain is not None:
            plain(c, n, k)
        return k
    return H.faces(M, name, sort, angle)


def names(parts, sp, V, T, bow, stern, h=.42, port_h=.18, keel=None, marks=(), top=None):
    """Her name on both bows (``bow`` = (x, z)) and with the home port on the stern (``stern`` = (y, z)), draught figures at ``marks`` = x …"""
    tree = F.tree_of(V, T)
    if not F.light():
        for s in (1, -1):
            if bow:
                parts += F.letters(sp["name"], h, F.on_side(tree, bow[0], bow[1], s), name="NAME")
            for x in marks:
                parts += F.draught_marks(tree, x, keel, (top(x) if top else sp_top(V, x)) - .34, s)
        if stern:
            parts += F.letters(sp["name"], h * .72, F.on_stern(tree, stern[0], stern[1] + port_h * 1.5), name="NAME")
            parts += F.letters(sp["port"], port_h, F.on_stern(tree, stern[0], stern[1]), name="NAME")
    return tree


def offset_line(P, d):
    """A line of points moved sideways (level): + to the left of its way."""
    P = E(P, float)
    t = np.gradient(P, axis=0)
    n = np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], 1)
    return P + n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9) * d


def sp_top(V, x):
    """The hull's highest point about x."""
    near = np.abs(V[:, 0] - x) < 2.0
    return float(V[near, 2].max())


def side_y(lines):
    """Half her breadth at (x, z), read between her lines."""
    def at(x, z):
        P = E([[float(H.curve([p[0] for p in q.pts], [p[k] for p in q.pts], [min(x, q.pts[-1][0])])[0]) for k in (1, 2)] for q in lines])
        return float(np.interp(z, P[:, 1], P[:, 0]))
    return at


def inside(lines, t, z, over=.6):
    """What a bulwark ``t`` thick leaves open above a deck at height ``z``: her own lines moved in and drawn on upwards."""
    def moved(q):
        return H.Line(tuple((x - (t * 1.6 if i == len(q.pts) - 1 else 0), max(y - t, 0.0), h) for i, (x, y, h) in enumerate(q.pts)), q.bulge, q.rows)
    a, b = lines[-2].pts, lines[-1].pts
    up = tuple((q[0] + (q[0] - p[0]) * over, max(q[1] + (q[1] - p[1]) * over, 0), q[2] + (q[2] - p[2]) * over) for p, q in zip(a, b))
    M = H.solid(*H.loft([moved(q) for q in (*lines, H.Line(up))], 0, 1, 24 if F.light() else 46))
    return M ^ box((-99, 99), (-99, 99), (z, 99))


def lights(parts, side, mast, stern, anchor, work=None):
    """Navigation lights: ``side`` (x, y, z) to port, its twin to starboard; masthead, stern and anchor light; ``work`` = the foot of the
    red - white - red lights of a boat that cannot give way while she pushes on or lifts."""
    L = [F.nav(parts, "side.L", "side_red", side, board=True), F.nav(parts, "side.R", "side_green", (side[0], -side[1], side[2]), board=True),
         F.nav(parts, "masthead", "masthead", mast), F.nav(parts, "stern", "stern", stern, (-1, 0, 0)), F.nav(parts, "anchor", "round_white", anchor)]
    if work is not None:
        for k, (kind, n) in enumerate((("round_red", "ram.low"), ("round_white", "ram.mid"), ("round_red", "ram.high"))):
            L.append(F.nav(parts, n, kind, (work[0], work[1], work[2] + .55 * k), function="ram", d=.09, h=.11))
    return L


def box(x, y, z):
    """A plain block as a solid."""
    return H.prism([(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], z[0], z[1])


def catamaran(lines, y0, inner, cross, n=56):
    """Two hulls joined by the deck between them; ``cross`` = its outline from the side [(x, z)]."""
    M = None
    for y in (y0, -y0):
        q = H.solid(*H.loft(lines, y, inner, 26 if F.light() else n))
        M = q if M is None else M + q
    return M + H.side_prism(cross, -y0, y0)


def edge(lines, y0=0.0):
    """Half the deck's breadth at x."""
    P = E(lines[-1].pts, float)
    return lambda x: y0 + float(H.curve(P[:, 0], P[:, 1], [x])[0])


def sheer(lines):
    """The deck edge's height at x."""
    P = E(lines[-1].pts, float)
    return lambda x: float(H.curve(P[:, 0], P[:, 2], [x])[0])


def props(parts, moves, x, y, z, r, top, nozzle=False):
    """A propeller with its shaft and rudder on both sides of the middle (``y`` > 0) or one on it (``y`` = 0); ``top`` = the hull's height
    over the rudder."""
    for s in ((1, -1) if y else (1,)):
        n = {1: "p", -1: "s"}[s] if y else "m"
        got, mv = F.propeller((x, s * y, z), r, 4, "prop_" + n, hand=s)
        parts += got
        moves.update(mv)
        parts += F.shaft((x + .15, s * y, z), (x + 3.4, s * y, z + .46), .045, ((.10, ((0, .14, top - z + .1), (0, -.14, top - z + .1))),))
        got, mv = F.rudder((x - r * 1.35, s * y, top), top - z + r * .85, r * 1.5, r * .2, "rudder_" + n)
        parts += got
        moves.update(mv)
        if nozzle:
            parts += F.nozzle((x, s * y, z), r * 1.06, r * .95)
