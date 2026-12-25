"""What the carriers of blades and towers are drawn with (task 0884n): a ring that is bolted to a root, a saddle cut to a blade, a column that slides up, a turntable, a ram."""
from __future__ import annotations

import math

import numpy as np

from .. import wind_loads as W
from ..kit import FRONT, m3, prism, rbox, solid, weld
from ..trailer_chassis._kit import Bench, Door, revolve                                 # noqa: F401

RIM = .13                                # a clamp's ring stands out beyond the root it holds


def cs_of(outline):
    P = np.asarray(outline, float)
    return m3.CrossSection([P], m3.FillRule.NonZero) if len(P) else m3.CrossSection()


def disc(y, z, r, n):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.stack([y + r * np.cos(a), z + r * np.sin(a)], 1)


def across(s, name, mat, cs, d0, d1, node="body", bevel=0.0):
    """A plate that stands across the trailer: its outline (y, z), from d0 to d1."""
    if cs.is_empty():
        return
    if s.v.level == "light":
        cs = cs.simplify(.03)
    x0, x1 = s.x(max(d0, d1)), s.x(min(d0, d1))
    M = prism(cs, FRONT, x0, x1)
    if bevel and s.near:
        M = prism(cs.offset(-bevel, m3.JoinType.Miter), FRONT, x0, x1) + prism(cs, FRONT, x0 + bevel, x1 - bevel)
    s.add(solid(name, mat, M, 35, node))


def nuts(s, name, mat, n, r, d0, d1, z, size=.022, node="body", y=0.0):
    """A ring of ``n`` six-sided bolts round the axis (y, z), from d0 to d1."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c = np.linspace(0, 2 * math.pi, 6, endpoint=False)
    P = np.stack([np.cos(c) * size, np.sin(c) * size], 1)
    V, T, N, k = [], [], [], 0
    x0, x1 = s.x(d1), s.x(d0)
    i = np.arange(6)
    j = (i + 1) % 6
    for q in a:
        m = P + [y + r * math.sin(q), z + r * math.cos(q)]
        A, B = np.column_stack([np.full(6, x0), m]), np.column_stack([np.full(6, x1), m])
        V += [A, B]
        T += [np.stack([i, j, j + 6], 1) + k, np.stack([i, j + 6, i + 6], 1) + k]
        for base, turn in ((0, -1), (6, 1)):
            f = np.stack([np.zeros(4, int), np.arange(1, 5), np.arange(2, 6)], 1) + base + k
            T.append(f[:, ::-1] if turn < 0 else f)
        k += 12
    from ..kit import part
    s.add(part(name, mat, np.concatenate(V), np.concatenate(T), 20, node))


def turntable(s, v, d, r=.55, z=0.0, node="body", below=.05, h=.10):
    """Two rings on top of each other: the lower one stays, the upper one turns with ``node``."""
    n = v.pick(56, 36, 12)
    if s.v.level != "light":
        s.add(revolve("TURNTABLE", "steel", [(r - .13, 0), (r + .05, 0), (r + .05, below), (r - .13, below)], n, "z", closed=True).moved(t=(s.x(d), 0, z)))
    s.add(revolve("TURNTABLE", "body", [(0, below + .003), (r + .02, below + .003), (r + .02, h), (0, h)], n, "z", node=node).moved(t=(s.x(d), 0, z)))
    if s.near:
        a = np.linspace(0, 2 * math.pi, 16, endpoint=False) + .1
        for q in a:
            s.add(revolve("TURNTABLE BOLT", "steel", [(0, .018), (.018, .018), (.018, 0)], 6, "z", node=node).moved(t=(s.x(d) + (r - .05) * math.cos(q), (r - .05) * math.sin(q), z + h)))


def ring(s, v, what, d, z, node="body", thick=.055, both_faces=False):
    """The ring that is bolted to a blade's root: its face at ``d``, the bolts through it, the ribs behind."""
    r = what.root / 2
    d = d - .004                                                      # (it does not cut into the root)
    n = v.pick(96, 56, 16)
    cs = cs_of(disc(0, z, r + RIM, n)) - cs_of(disc(0, z, r - .30, n))
    across(s, "ROOT CLAMP", "body", cs, d - thick, d, node, .006)
    if s.near:
        k = int(round(r * 2 * math.pi / .16))
        nuts(s, "ROOT NUTS", "steel", k, r - .055, d - thick - .038, d - thick, z, .026, node)
        for q in np.linspace(0, 2 * math.pi, 12, endpoint=False):     # short ribs on the outside
            y, h = (r + RIM - .075) * math.sin(q), z + (r + RIM - .075) * math.cos(q)
            s.box("CLAMP RIB", "body", (d - thick - .10, d - thick), (y - .010, y + .010), (h - .045, h + .045), 0, 0, node=node)


def section(what, hold, n, out=0.0, half=0.0):
    """The blade's outlines where it rests, as it lies on its carrier: at ``hold``, and with ``half`` at both ends of the rest too."""
    got = [p[:, 1:] for p in what.skin([hold - half, hold, hold + half] if half else [hold], n, hold)]
    if out:
        q = [np.roll(p, -1, 0) - np.roll(p, 1, 0) for p in got]
        got = [p + np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9) * out * np.sign(np.sum((p - p.mean(0)) * np.stack([d[:, 1], -d[:, 0]], 1))) for p, d in zip(got, q)]
    return got if half else got[0]


HALF = .36                               # half a saddle's length


def saddle_top(what, hold, half=HALF) -> float:
    """How far a saddle reaches above the blade's axis."""
    P = np.concatenate(section(what, hold, 48, half=half + .05))[:, 1]
    return float(P.min() + .50 * (P.max() - P.min()))


def _over(P):
    """The points a tight belt touches, from the leftmost to the rightmost one: the upper side of what is round them all."""
    out = []
    for p in P[np.lexsort((P[:, 1], P[:, 0]))]:
        while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) >= 0:
            out.pop()
        out.append(p)
    return np.array(out)


def saddle(s, v, what, hold, d, z, base, node="body", half=HALF):
    """Two cut plates lined with foam that the leading edge lies in, side walls that clamp it, a belt over it. ``z`` = the blade's axis, ``base`` = what it stands on."""
    P = section(what, hold, 48, half=half + .05)                      # (all it touches: a blade gets narrower along its rest)
    lo, hi = np.min([p.min(0) for p in P], 0), np.max([p.max(0) for p in P], 0)
    skin = cs_of(P[0] + [0, z]) + cs_of(P[1] + [0, z]) + cs_of(P[2] + [0, z])
    if s.v.level == "light":
        skin = skin.simplify(.02)
    w = max(-lo[0], hi[0]) + .26
    top = saddle_top(what, hold, half)
    hole = skin.offset(.045, m3.JoinType.Round, 2.0, 24)
    body = m3.CrossSection([np.array([[-w, base], [w, base], [w, z + top - .12], [w - .10, z + top], [-w + .10, z + top], [-w, z + top - .12]])])
    foam = (skin.offset(.044, m3.JoinType.Round, 2.0, 24) - skin.offset(.008, m3.JoinType.Round, 2.0, 24)) ^ m3.CrossSection([np.array([[-w, base], [w, base], [w, z + top], [-w, z + top]])])
    for q in (d - half, d + half - .05):
        across(s, "SADDLE PLATE", "body", body - hole, q, q + .05, node, .006)
    if s.v.level != "light":
        across(s, "SADDLE FOAM", "dark", foam, d - half - .03, d + half + .03, node)
    for y in (w - .012, -w):                                          # the walls between the two plates
        s.box("SADDLE WALL", "body", (d - half + .05, d + half - .05), (y, y + .012), (base, z + top - .13), 0, 0, node=node)
    s.box("SADDLE FLOOR", "body", (d - half + .05, d + half - .05), (-w + .012, w - .012), (base + .05, base + .065), 0, 0, node=node)
    if s.near and v.laden:
        for q in (d - .17, d + .17):                                  # belts over the blade, tight from wall to wall, down to a ratchet on each
            B = np.concatenate(section(what, hold + q - d, 72, .012, half=.035))
            up = _over(np.concatenate([[[-w - .008, top - .10], [w + .008, top - .10]], B[B[:, 1] > top - .12]]))
            path = [(q, -w - .008, z + top - .45), *[(q, y, z + h) for y, h in up], (q, w + .008, z + top - .45)]
            belt(s, "BELT", "yellow_hose", path, .05, node)
            for y in (w + .02, -w - .02):
                s.box("RATCHET", "steel", (q - .04, q + .04), (y - .018, y + .018), (z + top - .52, z + top - .36), .006, node=node)
    return w, z + top


def belt(s, name, mat, path, wide, node="body", thick=.005):
    """A flat strap along points (d, y, z) that lie in one plane across the trailer."""
    from ..kit import bar
    P = np.array([(s.x(d), y, z) for d, y, z in path], float)
    keep = np.concatenate([[True], np.linalg.norm(np.diff(P, axis=0), axis=1) > .012])
    P = P[keep]
    t = np.gradient(P, axis=0)
    out = np.stack([np.zeros(len(P)), -t[:, 2], t[:, 1]], 1)
    s.add(bar(name, mat, P, [(-thick / 2, -wide / 2), (thick / 2, -wide / 2), (thick / 2, wide / 2), (-thick / 2, wide / 2)], out, node=node, angle=30))


def column(s, name, d, y, z0, z1, size, up_node, node="body", collar=True):
    """A square tube with a second one in it that slides up: from z0 to z1; ``size`` = half its width (along, across)."""
    a, b = size
    s.box(name, "body", (d - a, d + a), (y - b, y + b), (z0, z1 - .10), .012, 1, node=node)
    if collar and s.v.level != "light":
        s.box(name + " COLLAR", "body", (d - a - .03, d + a + .03), (y - b - .03, y + b + .03), (z1 - .22, z1 - .10), .010, node=node)
    s.box(name + " INNER", "steel", (d - a + .03, d + a - .03), (y - b + .03, y + b - .03), (z0 + .06, z1), .006, node=up_node)


def ram(s, a, b, r=.10, mat="chrome", node="body", share=.55, rod_node=None):
    """A ram from eye to eye (points (d, y, z)): barrel, rod, a head at each end."""
    A, B = np.array(a, float), np.array(b, float)
    m, n = A + (B - A) * share, s.v.pick(24, 18, 6)
    s.tube("RAM BARREL", "black", [tuple(A + (B - A) * .04), tuple(m)], r, n, node=node)
    s.tube("RAM ROD", "chrome", [tuple(A + (B - A) * max(.12, share - .42)), tuple(B)], r * .66, n, node=rod_node or node)
    if s.v.level != "light":
        s.tube("RAM COLLAR", "black", [tuple(m - (B - A) / np.linalg.norm(B - A) * .10), tuple(m)], r * 1.14, n, node=node)
        for P, nd in ((A, node), (B, rod_node or node)):
            s.add(revolve("RAM EYE", "castiron", [(0, -r * .7), (r * .95, -r * .7), (r * .95, r * .7), (0, r * .7)], n, node=nd).moved(t=(s.x(P[0]), P[1], P[2])))
