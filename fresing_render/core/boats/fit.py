"""What stands on a boat (task 0837c1; no Blender): rails, fenders, bollards, masts, radars, rafts, a deck crane, engines, propellers,
lamps, letters. Every function gives a list of ``Part``s in the boat's coordinates; what moves names its ``node`` and gives a ``Move``.
"""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from .. import lamps as LA
from ..vehicles.kit import LEVEL, Part, bar, join, part, rbox, revolve, rounded, tube
from .cabin import ccw, plate
from .hull import arrays, solid
from .model import Move

E = np.array


def light() -> bool:
    return LEVEL[0] == "light"


def turned(parts, z=0.0, t=(0, 0, 0), y=0.0, x=0.0, node=None):
    """Parts turned about the origin (degrees: x, then y, then z) and moved."""
    a, b, c = (math.radians(v) for v in (x, y, z))
    X = E([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = E([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = E([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return [p.moved(Z @ Y @ X, t, node=node) for p in parts]


def both(parts):
    """The parts and their mirror images on the other side."""
    return list(parts) + [p.mirrored(node=p.node if p.node == "body" else p.node.replace("_p", "_s")) for p in parts]


def cyl(name, mat, a, b, r, n=16, node="body", r2=None, bevel=0.0):
    """A round bar from a to b with flat ends (r2 at b)."""
    a, b = E(a, float), E(b, float)
    L = np.linalg.norm(b - a)
    r2 = r if r2 is None else r2
    e = min(bevel, r * .4, L * .4)
    prof = [(0, 0), (r - e, 0), (r, e), (r2, L - e), (r2 - e, L), (0, L)] if e else [(0, 0), (r, 0), (r2, L), (0, L)]
    p = revolve(name, mat, prof, n, "z", 30, node)
    z = (b - a) / L
    x = np.cross([0, 1., 0], z) if abs(z[1]) < .9 else np.cross([1., 0, 0], z)
    x /= np.linalg.norm(x)
    q = p.moved(np.stack([x, np.cross(z, x), z], 1), a)
    return q


def outward(p):
    """The same part with its faces turned out (closed pieces)."""
    vol = np.einsum("ij,ij->i", p.V[p.T[:, 0]], np.cross(p.V[p.T[:, 1]], p.V[p.T[:, 2]])).sum()
    if vol < 0:
        p.T, p.N = p.T[:, ::-1], -p.N
    return p


# --------------------------------------------------------------------------------------------- rails and fenders
def along(path, step):
    """Points along a line of points, ``step`` metres apart (ends kept) -> (points, directions)."""
    P = E(path, float)
    d = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.r_[0, np.cumsum(d)]
    n = max(1, int(round(s[-1] / step)))
    t = np.linspace(0, s[-1], n + 1)
    Q = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)
    i = np.clip(np.searchsorted(s, t, side="right") - 1, 0, len(d) - 1)
    return Q, (np.diff(P, axis=0) / d[:, None])[i]


def rail(path, h=1.0, rows=(.35, .68), step=1.25, r=.021, mat="rail", lean=0.0, ends=True):
    """A guard rail: posts, a top rail and knee rails along a path on the deck. ``lean``: metres the top stands towards +y (−: other)."""
    P = E(path, float)
    up = E([0, lean, h])
    n = 6 if light() else 8
    out = [tube("RAIL TOP", mat, _soft(P + up), r, n)]
    if not light():
        out += [tube("RAIL ROW", mat, _soft(P + up * k), r * .7, 6) for k in rows]
    Q, _ = along(P, step * (1.6 if light() else 1))
    for q in Q if ends else Q[1:-1]:
        out.append(tube("RAIL POST", mat, [q, q + up], r * .9, n))
        if not light():
            out.append(cyl("RAIL FOOT", mat, q, q + E([0, 0, .012]), .05, 8))
    return [join([p for p in out if p.name == k]) for k in dict.fromkeys(p.name for p in out)]


def _soft(P, r=.09):
    """A path with rounded corners."""
    P = E(P, float)
    if len(P) < 3 or light():
        return P
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if abs(u @ v / lu / lv + 1) < .003:
            out.append(b)
            continue
        d = min(r, .45 * lu, .45 * lv)
        p, q = b + u / lu * d, b + v / lv * d
        out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in (0, .33, .67, 1)]
    return E(out + [P[-1]])


def deck_run(points, deck=0.):
    """Turn a service line into its deck penetrations, with a swept elbow at each end."""
    a, b = points[0], points[-1]
    path = [(*a[:2], deck), *points, (*b[:2], deck)]
    return _soft(path, .18) if LEVEL[0] == "close" else path


def fender(path, w=.12, h=.22, mat="rubber", out=None, name="FENDER"):
    """A D-shaped rubber along the side: ``path`` its middle on the hull, ``out`` the way it stands off (else level, square to the path)."""
    P = E(path, float)
    a = np.linspace(-math.pi / 2, math.pi / 2, 4 if light() else 9)
    S = [(-.03, -h / 2), *[(w * .35 + w * .65 * math.cos(t), h / 2 * math.sin(t)) for t in a], (-.03, h / 2)]
    if out is None:
        t = np.gradient(P, axis=0)
        s = np.sign(P[:, 1].mean() or 1)
        out = np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], 1) * s
        out *= np.sign(np.einsum("ij,ij->i", out, np.stack([0 * P[:, 0], np.full(len(P), s), 0 * P[:, 0]], 1)).mean() or 1)
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    return [outward(bar(name, mat, P, S, out, angle=40))]


def bow_fender(x, half, z0, z1, deep=.55, ribs=5, mat="rubber"):
    """The big rubber a crew transfer vessel pushes on at a turbine: a block across both hulls, ribbed, with round shoulders."""
    r = min(deep * .55, .3)
    out = rounded([(x, -half), (x + deep, -half), (x + deep, half), (x, half)], [0.02, r, r, .02], 2 if light() else 5)
    M = m3.CrossSection([ccw(out)]).extrude(z1 - z0).translate([0, 0, z0])
    if not light():
        for k in range(1, ribs + 1):                                         # level grooves: it is built of stacked rubber
            z = z0 + (z1 - z0) * k / (ribs + 1)
            M = M - (m3.CrossSection([ccw(out)]) - m3.CrossSection([ccw(out)]).offset(-.035, m3.JoinType.Round)).extrude(.03).translate([0, 0, z - .015])
    V, T = arrays(M)
    return [part("BOW FENDER", mat, V, T, 28)]


def tyre(at, normal, r=.42, w=.24):
    """An old tyre hung over the side as a fender, with its chain."""
    n = 10 if light() else 28
    prof = [(r * .55, -w / 2), (r * .86, -w / 2), (r, -w * .28), (r, w * .28), (r * .86, w / 2), (r * .55, w / 2), (r * .62, w * .3), (r * .62, -w * .3)]
    p = outward(revolve("TYRE", "rubber", prof, n, "y", 40, closed=True))
    a = math.degrees(math.atan2(normal[1], normal[0])) - 90
    got = turned([p], z=a, t=E(at) + E(normal) * w * .52)
    if not light():
        q = E(at) + E(normal) * w * .52 + E([0, 0, r * .56])
        got.append(tube("TYRE CHAIN", "steel", [q, q + E([0, 0, r * .9]) - E(normal) * w * .4], .016, 6))
    return got


# --------------------------------------------------------------------------------------------- deck gear
def bitts(at, turn=0.0, h=.38, r=.075, mat="gear"):
    """Double bollards on a foot plate."""
    out = [rbox("BITTS FOOT", mat, (.74, .26, .03), (0, 0, .015), .01, 1)]
    for x in (-.22, .22):
        out += [cyl("BITTS", mat, (x, 0, .02), (x, 0, h), r, 14), cyl("BITTS", mat, (x, 0, h), (x, 0, h + .025), r * 1.35, 14, bevel=.008)]
    return turned(out, z=turn, t=at)


def tow_post(at, h=.75, r=.09, mat="gear"):
    return turned([cyl("TOW POST", mat, (0, 0, 0), (0, 0, h), r, 16, bevel=.01), cyl("TOW POST BAR", mat, (0, -r * 2.6, h * .72), (0, r * 2.6, h * .72), r * .42, 10),
                   rbox("TOW POST FOOT", mat, (r * 4, r * 4, .02), (0, 0, .01), .005, 1)], t=at)


def cleat(at, turn=0.0, mat="steel"):
    return turned([tube("CLEAT", mat, [(-.13, 0, .055), (-.05, 0, .065), (.05, 0, .065), (.13, 0, .055)], .013, 6),
                   cyl("CLEAT", mat, (-.04, 0, 0), (-.04, 0, .06), .012, 8), cyl("CLEAT", mat, (.04, 0, 0), (.04, 0, .06), .012, 8)], z=turn, t=at)


def hatch(at, w=.62, l=.62, mat="deck", turn=0.0):
    out = [rbox("HATCH", mat, (l, w, .07), (0, 0, .035), .03, 2)]
    if not light():
        out += [cyl("HATCH DOG", "steel", (x, y, .07), (x, y, .09), .03, 10) for x in (-l * .3, l * .3) for y in (-w * .3, w * .3)]
    return turned(out, z=turn, t=at)


def vent(at, h=.55, r=.09, turn=0.0, mat="house"):
    """A gooseneck air pipe."""
    a = np.linspace(0, math.pi, 7)
    P = [(0, 0, 0), (0, 0, h), *[(r * 1.5 - r * 1.5 * math.cos(t), 0, h + r * 1.5 * math.sin(t)) for t in a[1:]], (r * 3, 0, h - .06)]
    return turned([tube("VENT", mat, P, r, 10), cyl("VENT", mat, (r * 3, 0, h - .1), (r * 3, 0, h - .05), r * 1.2, 12)], z=turn, t=at)


def louvre(at, w, h, turn=0.0, n=6, mat="house"):
    """An air grille on a wall."""
    out = [rbox("GRILLE FRAME", mat, (.03, w, h), (.0, 0, h / 2), .008, 1), rbox("GRILLE", "dark", (.03, w - .06, h - .06), (.004, 0, h / 2), .004, 0)]
    if not light():
        for k in range(n):
            z = .06 + (h - .12) * (k + .5) / n
            out += turned([rbox("GRILLE SLAT", mat, (.045, w - .05, .008), (0, 0, 0), .002, 0)], y=35, t=(.018, 0, z))
    return turned(out, z=turn, t=at)


def raft(at, turn=0.0, l=1.25, r=.31):
    """A life raft in its white canister on a cradle."""
    out = [outward(revolve("RAFT", "white", [(0, -l / 2), (r * .85, -l / 2), (r, -l / 2 + .08), (r, -.02), (r * 1.05, -.02), (r * 1.05, .02), (r, .02), (r, l / 2 - .08), (r * .85, l / 2), (0, l / 2)], 20, "x", 30)).moved(t=(0, 0, r + .12))]
    for x in (-l * .3, l * .3):
        out += [rbox("RAFT CRADLE", "alu", (.05, r * 1.9, .12), (x, 0, .06), .01, 1)]
        if not light():
            a = np.linspace(-.1, math.pi + .1, 13)
            out.append(tube("RAFT STRAP", "black", [(x, (r + .008) * math.cos(t), r + .12 + (r + .008) * math.sin(t)) for t in a], .012, 5))
    return turned(out, z=turn, t=at)


def lifebuoy(at, normal, r=.30):
    """An orange ring on a wall or rail; ``at`` its middle."""
    n = 10 if light() else 24
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    out = [tube("LIFEBUOY", "orange", [(0, r * math.cos(t), r * math.sin(t)) for t in a], .055, 6 if light() else 10, closed=True)]
    if not light():
        for k in range(4):
            b = np.linspace(k * math.pi / 2 - .16, k * math.pi / 2 + .16, 4)
            out.append(tube("LIFEBUOY BAND", "white", [(0, r * math.cos(t), r * math.sin(t)) for t in b], .058, 10, caps=False))
    return turned(out, z=math.degrees(math.atan2(normal[1], normal[0])), t=E(at) + E(normal) * .06)


def ladder(foot, top, w=.42, mat="rail", step=.29):
    a, b = E(foot, float), E(top, float)
    d = b - a
    L = np.linalg.norm(d)
    s = np.cross(d / L, [1., 0, 0])
    s = E([0, 1., 0]) if np.linalg.norm(s) < .2 else s / np.linalg.norm(s)
    out = [tube("LADDER SIDE", mat, [a + s * k * w / 2, b + s * k * w / 2], .018, 6) for k in (-1, 1)]
    for k in range(1, int(L / step) + 1):
        q = a + d * (k * step / L)
        out.append(tube("LADDER RUNG", mat, [q - s * w / 2, q + s * w / 2], .013, 6))
    return out


def anchor(at, turn=0.0, k=1.0, mat="steel"):
    """A small plate anchor lying on its roller."""
    P = [(-.05, 0), (.30, .16), (.34, .12), (.08, 0), (.34, -.12), (.30, -.16)]
    V, T = arrays(m3.CrossSection([ccw(E(P) * k)]).extrude(.02 * k).translate([.25 * k, 0, .03 * k]))
    return turned([part("ANCHOR", mat, V, T, 30), rbox("ANCHOR", mat, (.75 * k, .05 * k, .035 * k), (-.02, 0, .06 * k), .008, 1),
                   cyl("ANCHOR ROLLER", "rubber", (-.1, -.07 * k, .03), (-.1, .07 * k, .03), .035 * k, 10)], z=turn, t=at)


def winch(at, turn=0.0, k=1.0, mat="gear", rope="rope"):
    """A small winch: drum with its rope, side plates, motor."""
    out = [cyl("WINCH DRUM", rope, (0, -.30 * k, .34 * k), (0, .30 * k, .34 * k), .20 * k, 20), rbox("WINCH MOTOR", mat, (.26 * k, .22 * k, .26 * k), (0, .56 * k, .34 * k), .03, 2)]
    for y in (-.32, .32):
        out += [cyl("WINCH FLANGE", mat, (0, (y - .015) * k, .34 * k), (0, (y + .015) * k, .34 * k), .30 * k, 22),
                rbox("WINCH STAND", mat, (.40 * k, .03 * k, .36 * k), (0, (y * 1.18) * k, .18 * k), .008, 1)]
    out.append(rbox("WINCH FOOT", mat, (.62 * k, 1.05 * k, .04 * k), (0, .08 * k, .02 * k), .008, 1))
    return turned(out, z=turn, t=at)


def container(at, l=2.99, w=2.44, h=2.59, mat="box", turn=0.0, node="body"):
    """A steel container with pressed walls, corner castings and doors at its rear (−x)."""
    q = .045
    if light():
        out = [rbox("CONTAINER", mat, (l, w, h - .02), (0, 0, h / 2), 0, 0)]
    else:
        n = int(l / .28)
        x = np.linspace(-l / 2 + .12, l / 2 - .12, 4 * n + 1)
        y = np.tile([0, 0, -q, -q], n + 1)[:4 * n + 1]
        up = [(a, w / 2 - .02 + b) for a, b in zip(x, y)]
        V, T = arrays(m3.CrossSection([ccw(up + [(l / 2 - .12, w / 2 - .09), (-l / 2 + .12, w / 2 - .09)])]).extrude(h - .30).translate([0, 0, .16]))
        side = part("CONTAINER SIDE", mat, V, T, 30)
        out = [side, side.mirrored(), rbox("CONTAINER ROOF", mat, (l - .1, w - .1, .04), (0, 0, h - .05), .01, 1), rbox("CONTAINER FRONT", mat, (.05, w - .2, h - .25), (l / 2 - .06, 0, h / 2), .01, 1),
               rbox("CONTAINER FLOOR", "dark", (l - .1, w - .1, .10), (0, 0, .10), .01, 0)]
        for s in (-1, 1):
            out += [rbox("CONTAINER POST", mat, (.12, .12, h - .2), (a * (l / 2 - .06), s * (w / 2 - .06), h / 2), .012, 1) for a in (-1, 1)]
            out += [rbox("CONTAINER RAIL", mat, (l - .2, .08, .13), (0, s * (w / 2 - .04), z), .012, 1) for z in (.08, h - .08)]
            out.append(rbox("CONTAINER DOOR", mat, (.04, w / 2 - .1, h - .28), (-l / 2 + .05, s * (w / 4 - .02), h / 2), .012, 1))
            for y in (.28, .82):
                out += [cyl("CONTAINER BAR", "steel", (-l / 2 + .01, s * y, .12), (-l / 2 + .01, s * y, h - .12), .017, 8)]
        out += [rbox("CONTAINER CASTING", mat, (.178, .162, .118), (a * (l / 2 - .089), b * (w / 2 - .081), c), .015, 1) for a in (-1, 1) for b in (-1, 1) for c in (.059, h - .059)]
        out += [rbox("CONTAINER BEAM", mat, (.12, w - .2, .12), (a * (l / 2 - .06), 0, z), .012, 1) for a in (-1, 1) for z in (.08, h - .08)]
    return turned(out, z=turn, t=at, node=node)


# --------------------------------------------------------------------------------------------- a deck crane
def crane(at, k=1.0, stow=(180.0, 68.0, -148.0), mat="crane", node="crane", post=1.0):
    """A small folding crane on its post: slews about its post, main boom, folding jib with two telescopes, hook. ``stow`` = its rest: slewing
    (degrees from the bow, to port), the boom's rise over level, the jib's angle to the boom. -> (parts, moves, the hook's place)"""
    at = E(at, float)
    n1, n2, n3 = node + "_slew", node + "_boom", node + "_jib"
    fixed = [cyl("CRANE FOOT", mat, (0, 0, 0), (0, 0, .03), .34 * k, 24), cyl("CRANE POST", mat, (0, 0, .02), (0, 0, post * .62), .20 * k, 24, r2=.17 * k)]
    if not light():
        fixed += [cyl("CRANE BOLT", "steel", (.29 * k * math.cos(a), .29 * k * math.sin(a), .03), (.29 * k * math.cos(a), .29 * k * math.sin(a), .055), .016, 6) for a in np.arange(12) * math.pi / 6]
    z0 = post * .62
    top = 1.05 * k                                                                     # the boom's pin over the slewing ring
    col = [cyl("CRANE RING", "black", (0, 0, z0), (0, 0, z0 + .05), .22 * k, 24), cyl("CRANE COLUMN", mat, (0, 0, z0 + .05), (0, 0, z0 + top * .82), .165 * k, 20, r2=.13 * k)]
    col += [rbox("CRANE HEAD", mat, (.30 * k, .035, .34 * k), (0, s * .14 * k, z0 + top * .93), .012, 1) for s in (-1, 1)]
    col += [rbox("CRANE VALVES", "black", (.16 * k, .34 * k, .24 * k), (-.22 * k, 0, z0 + top * .42), .02, 1)]
    L1, L2 = 2.35 * k, 2.05 * k
    boom = [_box_beam("CRANE BOOM", mat, (0, 0, 0), (L1, 0, 0), .20 * k, .27 * k, .17 * k, .21 * k), cyl("CRANE PIN", "steel", (0, -.17 * k, 0), (0, .17 * k, 0), .045 * k, 14)]
    jib = [_box_beam("CRANE JIB", mat, (-.12 * k, 0, 0), (L2, 0, 0), .16 * k, .22 * k, .15 * k, .18 * k), cyl("CRANE PIN", "steel", (0, -.16 * k, 0), (0, .16 * k, 0), .04 * k, 14),
           _box_beam("CRANE TELESCOPE", mat, (L2 - .2 * k, 0, 0), (L2 + .18 * k, 0, 0), .11 * k, .14 * k, .11 * k, .14 * k), _box_beam("CRANE TELESCOPE", "steel", (L2, 0, 0), (L2 + .34 * k, 0, 0), .075 * k, .10 * k, .075 * k, .10 * k)]
    hook = E([L2 + .30 * k, 0, -.07 * k])
    pin1 = E([0, 0, z0 + top])
    a1, a2 = math.radians(stow[1]), math.radians(stow[1] + stow[2])
    e1 = pin1 + E([math.cos(a1), 0, math.sin(a1)]) * L1
    boom = turned(boom, y=-stow[1], t=pin1, node=n2)
    jib = turned(jib, y=-(stow[1] + stow[2]), t=e1, node=n3)
    # rams: column -> boom, boom -> jib
    d1, d2 = E([math.cos(a1), 0, math.sin(a1)]), E([math.cos(a2), 0, math.sin(a2)])
    nrm = E([math.sin(a1), 0, -math.cos(a1)])
    f0, f1 = E([.16 * k, 0, z0 + top * .30]), pin1 + d1 * .85 * k + nrm * .15 * k
    ram = [cyl("CRANE RAM", mat, f0, f0 + (f1 - f0) * .62, .062 * k, 14, n1), cyl("CRANE ROD", "chrome", f0 + (f1 - f0) * .6, f1, .036 * k, 12, n1)]
    g0, g1 = pin1 + d1 * 1.05 * k + nrm * .19 * k, e1 + d2 * .42 * k + nrm * .02
    ram += [cyl("CRANE RAM", mat, g0, g0 + (g1 - g0) * .64, .052 * k, 12, n2), cyl("CRANE ROD", "chrome", g0 + (g1 - g0) * .62, g1, .030 * k, 10, n2)]
    R = e1 + d2 * hook[0]
    hang = [tube("CRANE HOOK", "steel", [R, R - E([0, 0, .16 * k])], .012, 6, n3),
            tube("CRANE HOOK", "steel", [R + E([.07 * math.cos(t), 0, -.24 + .07 * math.sin(t)]) * k for t in np.linspace(math.pi / 2, -math.pi, 9)], .016 * k, 7, n3)]
    hose = [] if light() else [tube("CRANE HOSE", "rubber", [pin1 + d1 * s * L1 - nrm * .16 * k + E([0, y, 0]) for s in (.05, .35, .7, .95)], .012, 6, n2) for y in (-.05 * k, 0, .05 * k)]
    if hose:
        # Hose tails screw into two cross manifolds bolted to the tapered boom.
        for s in (.05, .95):
            centre = pin1 + d1 * s * L1 - nrm * .13 * k
            hose.append(cyl("CRANE MANIFOLD", "steel", centre - [0, .08 * k, 0],
                            centre + [0, .08 * k, 0], .036 * k, 10, n2))
    for p in col:
        p.node = n1
    got = turned(fixed + col + boom + jib + ram + hang + hose, z=stow[0], t=at)
    c, s = math.cos(math.radians(stow[0])), math.sin(math.radians(stow[0]))
    w = lambda q: tuple(at + E([c * q[0] - s * q[1], s * q[0] + c * q[1], q[2]]))                        # noqa: E731
    moves = {n1: Move(tuple(at), (0, 0, 1), "turn", -180, 180, title="Crane: slew"), n2: Move(w(pin1), (s, -c, 0), "turn", -stow[1], 78 - stow[1], on=n1, title="Crane: boom"),
             n3: Move(w(e1), (s, -c, 0), "turn", 0, -stow[2], on=n2, title="Crane: jib")}
    return got, moves, w(R)


def _box_beam(name, mat, a, b, w0, h0, w1, h1, node="body"):
    """A box beam that tapers from (w0, h0) to (w1, h1), its lower edges turned in as pressed booms are."""
    def sec(w, h):
        return E([(-w / 2, h / 2), (-w / 2, -h * .2), (-w * .26, -h / 2), (w * .26, -h / 2), (w / 2, -h * .2), (w / 2, h / 2)])
    a, b = E(a, float), E(b, float)
    along = (b - a) / np.linalg.norm(b - a)
    width = np.cross([0, 0, 1], along) if abs(along[2]) < .999 else np.cross(along, [1, 0, 0])
    width /= np.linalg.norm(width)
    height = np.cross(along, width)
    V = np.concatenate([p + s @ np.stack([width, height]) for p, s in ((a, sec(w0, h0)), (b, sec(w1, h1)))])
    i = np.arange(6)
    j = (i + 1) % 6
    T = np.concatenate([np.stack([i, j, 6 + j], 1), np.stack([i, 6 + j, 6 + i], 1), [(0, 2, 1), (0, 3, 2), (0, 5, 3), (5, 4, 3)], [(6, 7, 8), (6, 8, 9), (6, 9, 11), (11, 9, 10)]])
    return outward(part(name, mat, V, T, 25, node))


# --------------------------------------------------------------------------------------------- mast and electronics
def radar(at, l=1.2, node="radar"):
    """An open radar: gear box and a scanner that goes round."""
    at = E(at, float)
    out = [cyl("RADAR FOOT", "white", at, at + E([0, 0, .10]), .10, 12), rbox("RADAR BOX", "white", (.34, .30, .20), at + E([0, 0, .20]), .05, 2)]
    s = rbox("RADAR SCANNER", "white", (.09, l, .11), at + E([0, 0, .40]), .035, 2, node)
    return out + [cyl("RADAR AXLE", "black", at + E([0, 0, .28]), at + E([0, 0, .36]), .04, 10, node), s], {node: Move(tuple(at), (0, 0, 1), free=True, title="Radar")}


def dome(at, r=.26, h=.24):
    """A closed radar or satellite dome."""
    a = np.linspace(0, math.pi / 2, 4 if light() else 8)
    return [cyl("DOME FOOT", "white", at, E(at) + E([0, 0, .06]), r * .45, 12),
            outward(revolve("DOME", "white", [(0, .05), (r * .93, .05), (r, .09), (r, h * .55), *[(r * math.cos(t), h * .55 + h * .45 * math.sin(t)) for t in a[1:]]], 24, "z", 40)).moved(t=at)]


def whip(at, h=2.4, r=.012, lean=0.0):
    a = E(at, float)
    return [cyl("AERIAL FOOT", "black", a, a + E([0, 0, .10]), .022, 8), tube("AERIAL", "white", [a + E([0, 0, .08]), a + E([-lean, 0, h])], [r, r * .45], 6)]


def horn(at):
    return turned([outward(revolve("HORN", "chrome", [(0, -.30), (.025, -.30), (.03, -.1), (.05, 0), (.085, .06), (.075, .06), (.02, -.1), (0, -.1)], 14, "x", 40))], t=at)


def standing(lamp, parts):
    """A lamp's housing, glass and bulb as ready parts (``core.lamps.shape``)."""
    pts, faces, keys = LA.shape(lamp, "light" if light() else "near")
    V, out = E(pts, float), {}
    for f, k in zip(faces, keys):
        out.setdefault(k, []).extend((f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1))
    for k, T in out.items():
        T = np.asarray(T)
        u, inv = np.unique(T, return_inverse=True)
        p = part("LAMP " + lamp.kind.upper(), "black" if k.endswith("housing") else "white", V[u], inv.reshape(-1, 3), 40)
        p.lamp = k
        parts.append(p)
    return lamp


def nav(parts, name, kind, at, aim=(1, 0, 0), d=.11, h=.15, function="", board=False):
    """A navigation light on its little shelf; ``board`` = the black screen beside a side light."""
    p = LA.Lamp(name, kind, tuple(at), aim, w=d, h=h, function=function)
    standing(p, parts)
    parts.append(cyl("LAMP SHELF", "black", E(at) - E([0, 0, h / 2 + .012]), E(at) - E([0, 0, h / 2]), d * .8, 12))
    if board:
        s = 1 if at[1] > 0 else -1
        parts.append(rbox("LAMP SCREEN", "black", (.42, .012, h * 1.5), (at[0] + .06, at[1] - s * (d * .75), at[2]), .003, 0))
    return p


def flood(parts, name, at, aim, w=.22, h=.16):
    """A deck floodlight on a bracket."""
    p = LA.Lamp(name, "deck_flood", tuple(at), aim, w=w, h=h, round=False)
    standing(p, parts)
    X = LA.frame(aim)[0]
    q = E(at) - E(X) * p.depth
    parts.append(tube("LAMP BRACKET", "black", [q, q - E(X) * .05 - E([0, 0, .12])], .014, 6))
    return p


def search(parts, name, at, r=.13, node="search"):
    """A search light that turns on its foot; -> (lamp, moves)."""
    at = E(at, float)
    c = at + E([0, 0, .16 + r])
    p = LA.Lamp(name, "search", tuple(c + E([.13, 0, 0])), (1, 0, 0), w=2 * r, h=2 * r)
    a = len(parts)
    standing(p, parts)
    parts += [cyl("SEARCH LIGHT", "white", c + E([-.12, 0, 0]), c + E([.12, 0, 0]), r * .75, 18, r2=r * 1.1), tube("SEARCH FORK", "steel", [c + E([0, r * 1.2, 0]), c + E([0, r * 1.2, -r]), c + E([0, 0, -r * 1.3]), c + E([0, -r * 1.2, -r]), c + E([0, -r * 1.2, 0])], .014, 6)]
    for q in parts[a:]:
        q.node = node
    parts.append(cyl("SEARCH FOOT", "white", at, c - E([0, 0, r * 1.3]), .05, 12))
    return p, {node: Move(tuple(at), (0, 0, 1), title="Search light")}


# --------------------------------------------------------------------------------------------- under and behind her
def propeller(at, r=.42, blades=4, node="prop", mat="bronze", pitch=1.0, hand=1):
    """A propeller at ``at``, its axle along x."""
    out = [outward(revolve("PROPELLER HUB", mat, [(0, -.42 * r), (.10 * r, -.38 * r), (.19 * r, -.1 * r), (.21 * r, .2 * r), (0, .2 * r)], 16, "x", 40))]
    R = np.linspace(.16, 1, 4 if light() else 9) * r
    m = 3 if light() else 7
    for b in range(blades):
        rows = []
        for q in R:
            s = q / r
            chord = r * .78 * math.sqrt(max(.02, (1 - ((s - .62) / .42) ** 2 * .9) if s > .62 else (.45 + .55 * s / .62)))
            a = math.atan2(pitch * r * 1.0, math.pi * q) * hand                                     # pitch angle
            t = np.linspace(-.5, .5, m) * chord
            thick = r * .035 * (1.15 - s) + .002
            f = thick * (1 - (np.linspace(-1, 1, m)) ** 2)
            ang = t * math.cos(a) / q + 2 * math.pi * b / blades + .35 * s * s
            ax = t * math.sin(a) - .10 * s * r
            rows.append([np.stack([ax + g * f, q * np.cos(ang), q * np.sin(ang)], 1) for g in (1, -1)])
        A = E(rows)                                                          # rows, 2 faces, m, 3
        k = len(R)
        V = A.reshape(-1, 3)
        ix = lambda i, g, j: i * 2 * m + g * m + j                              # noqa: E731
        T = []
        for i in range(k - 1):
            for j in range(m - 1):
                T += [(ix(i, 0, j), ix(i, 0, j + 1), ix(i + 1, 0, j + 1)), (ix(i, 0, j), ix(i + 1, 0, j + 1), ix(i + 1, 0, j)),
                      (ix(i, 1, j), ix(i + 1, 1, j + 1), ix(i, 1, j + 1)), (ix(i, 1, j), ix(i + 1, 1, j), ix(i + 1, 1, j + 1))]
        out.append(outward(part("PROPELLER BLADE", mat, V, E(T), 50)))
    got = turned(out, t=at, node=node)
    return got, {node: Move(tuple(at), (1, 0, 0), free=True, title="Propeller")}


def nozzle(at, r=.46, l=.42, mat="hull"):
    """The ring round a propeller."""
    P = [(r, -l / 2), (r * 1.10, -l / 2 + .01), (r * 1.17, l * .30), (r * 1.13, l / 2), (r * 1.04, l * .46), (r * .995, l * .1)]
    return [outward(revolve("NOZZLE", mat, P, 40, "x", 35, closed=True)).moved(t=at)]


def rudder(top, h=.95, c=.62, t=.085, node="rudder", mat="hull"):
    """A rudder blade that hangs from its stock at ``top`` (the hull above it)."""
    top = E(top, float)
    x = np.linspace(0, 1, 5 if light() else 9)
    y = t * 1.6 * (1.48 * np.sqrt(x) - .63 * x - 1.76 * x ** 2 + 1.42 * x ** 3 - .51 * x ** 4)
    y[-1] = .004
    P = np.concatenate([np.stack([c * .28 - x * c, y], 1), np.stack([c * .28 - x[::-1][:-1] * c, -y[::-1][:-1]], 1)])
    V, T = arrays(m3.CrossSection([ccw(P[:-1] if np.allclose(P[0], P[-1]) else P)]).extrude(h).translate([0, 0, -h]))
    return turned([part("RUDDER", mat, V, T, 40), cyl("RUDDER STOCK", "steel", (0, 0, -.02), (0, 0, .16), .045, 12)], t=top, node=node), {node: Move(tuple(top), (0, 0, 1), "turn", -35, 35, title="Rudder")}


def shaft(a, b, r=.045, struts=()):
    out = [cyl("SHAFT", "steel", a, b, r, 12)]
    for s, up in struts:
        q = E(a) + (E(b) - E(a)) * s
        out += [cyl("SHAFT BEARING", "hull", q - E([.09, 0, 0]), q + E([.09, 0, 0]), r * 1.9, 12)]
        out += [_fin(q, q + E(u)) for u in up]
    return out


def _fin(a, b, c=.16, t=.028):
    P = [(c * .5, 0), (0, t), (-c * .5, 0), (0, -t)]
    d = E(b, float) - E(a, float)
    V = np.concatenate([E([(x, y, 0) for x, y in P]) + a, E([(x, y, 0) for x, y in P]) + a + d])
    i = np.arange(4)
    j = (i + 1) % 4
    T = np.concatenate([np.stack([i, j, 4 + j], 1), np.stack([i, 4 + j, 4 + i], 1), [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7)]])
    return outward(part("STRUT", "hull", V, T, 30))


def jet(at, r=.24, node="jet", l=.62):
    """A water jet's nozzle on the transom at ``at``: housing, steering nozzle, reversing bucket."""
    at = E(at, float)
    out = [cyl("JET FLANGE", "alu", at, at + E([-.03, 0, 0]), r * 1.45, 24), cyl("JET HOUSING", "alu", at + E([-.02, 0, 0]), at + E([-l * .55, 0, 0]), r * 1.15, 24, r2=r * .88)]
    mv = [outward(revolve("JET NOZZLE", "black", [(r * .72, -.25), (r * .92, -.25), (r * 1.02, .10), (r * .86, .10)], 24, "x", 35, closed=True)).moved(t=at + E([-l * .72, 0, 0])),
          rbox("JET BUCKET", "alu", (max(.34, 1.1 * r), r * 1.9, .05), at + E([-l * .85, 0, r * 1.02]), .02, 1), rbox("JET BUCKET", "alu", (.05, r * 1.9, r * .95), at + E([-l * 1.12, 0, r * .62]), .02, 1)]
    mv += [rbox("JET ARM", "alu", (max(.40, .62 * l), .03, .10), at + E([-l * .80, s * r * 1.0, r * .55]), .01, 1) for s in (-1, 1)]
    for p in mv:
        p.node = node
    rams = [cyl("JET RAM", "steel", at + E([.0, s * r * 1.2, r * .75]), at + E([-l * .62, s * r * 1.05, r * .8]), .022, 8) for s in (-1, 1)]
    return out + mv + rams, {node: Move(tuple(at + E([-l * .5, 0, 0])), (0, 0, 1), "turn", -30, 30, title="Water jet")}


def outboard(at, node="engine", k=1.0, mat="engine"):
    """An outboard engine hung on the transom at ``at`` (the clamp's top): cowl, leg, plate, skeg, propeller; it steers and its propeller turns."""
    at = E(at, float)
    c = at + E([-.33, 0, .0])                                                     # steering axis
    cage = [(-.36, .10), (-.30, .205), (.10, .225), (.30, .20), (.36, .10)]
    pl = [*cage, *[(x, -y) for x, y in cage[::-1]]]
    rings = [(0.10, .80, 0), (.18, .97, 0), (.42, 1.0, -.01), (.60, .96, -.02), (.72, .80, -.03), (.77, .55, -.04)]
    pts = [rounded(E(pl) * k * [s, s] + [dx * k, 0], .09 * k * s, 2 if light() else 4) for _z, s, dx in rings]
    n = len(pts[0])
    V = np.concatenate([np.column_stack([p, np.full(n, z * k + .0)]) for p, (z, _s, _d) in zip(pts, rings)])
    i = np.arange(n)
    j = (i + 1) % n
    T = [t for q in range(len(rings) - 1) for t in (np.stack([q * n + i, q * n + j, q * n + n + j], 1), np.stack([q * n + i, q * n + n + j, q * n + n + i], 1))]
    tt = np.asarray(m3.triangulate([ccw(pts[0])]), int)
    flip = np.sum(pts[0][:, 0] * np.roll(pts[0][:, 1], -1) - np.roll(pts[0][:, 0], -1) * pts[0][:, 1]) < 0
    if flip:
        tt = (n - 1 - tt)
    T += [tt[:, ::-1], tt + (len(rings) - 1) * n]
    cowl = outward(part("ENGINE COWL", mat, V, np.concatenate(T), 45))
    band = [rbox("ENGINE BAND", "alu", (.62 * k, .455 * k, .018), (0, 0, .30 * k), .01, 0)] if light() else [Part("ENGINE BAND", "alu", *_band(rounded(E(pl) * k, .09 * k, 4), .26 * k, .31 * k, .004))]
    leg = [_blade("ENGINE LEG", mat, [(.05, -.60), (.05, .12)], [(.30, .10), (.36, .17)], k), rbox("ENGINE PLATE", mat, (.62 * k, .26 * k, .016), (-.10 * k, 0, -.60 * k), .006, 1),
           _blade("ENGINE FOOT", mat, [(.0, -.86), (.05, -.60)], [(.30, .07), (.30, .10)], k), _blade("ENGINE SKEG", mat, [(-.02, -1.10), (.0, -.86)], [(.12, .015), (.30, .05)], k),
           outward(revolve("ENGINE BULLET", mat, [(0, .34), (.045, .28), (.072, .12), (.072, -.18), (.06, -.24), (0, -.24)], 16, "x", 40)).moved(np.eye(3) * k, (0, 0, -.84 * k))]
    pr, _ = propeller((-.30 * k, 0, -.84 * k), .19 * k, 3, node + "_prop", "steel")
    fix = [rbox("ENGINE CLAMP", "black", (.20, .26, .34), at + E([-.10, 0, -.12]), .03, 1)]
    got = turned([cowl, *band, *leg], t=c, node=node) + turned(pr, t=c)
    return fix + got, {node: Move(tuple(c + E([.18 * k, 0, 0])), (0, 0, 1), "turn", -30, 30, title="Engine"),
                       node + "_prop": Move(tuple(c + E([-.30 * k, 0, -.84 * k])), (1, 0, 0), on=node, free=True, title="Propeller")}


def _band(P, z0, z1, off):
    n = len(P)
    nrm = P / np.linalg.norm(P, axis=1, keepdims=True)
    Q = P + nrm * off
    V = np.concatenate([np.column_stack([Q, np.full(n, z0)]), np.column_stack([Q, np.full(n, z1)])])
    i = np.arange(n)
    j = (i + 1) % n
    T = np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1)])
    if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0:
        T = T[:, ::-1]
    return V, T, np.concatenate([np.column_stack([nrm, np.zeros(n)])] * 2)


def _blade(name, mat, line, size, k):
    """A streamlined upright piece between two sections: ``line`` [(x, z) …] their middles, ``size`` [(chord, thickness) …]."""
    a = np.linspace(0, 2 * math.pi, 8 if light() else 16, endpoint=False)
    rows = [np.column_stack([(x + np.cos(a) * c * .5) * k, np.sin(a) * t * .5 * (1 - .35 * np.cos(a)) * k, np.full(len(a), z * k)]) for (x, z), (c, t) in zip(line, size)]
    n = len(a)
    V = np.concatenate(rows)
    i = np.arange(n)
    j = (i + 1) % n
    cap = np.stack([0 * i[1:-1], i[1:-1], i[2:]], 1)
    return outward(part(name, mat, V, np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1), cap[:, ::-1], cap + n]), 45))


# --------------------------------------------------------------------------------------------- inside
def seat(at, turn=0.0, mat="seat", h=.48, k=1.0):
    """A sprung seat with arm rests on its post."""
    out = [cyl("SEAT POST", "black", (0, 0, 0), (0, 0, h - .06), .06, 10), rbox("SEAT", mat, (.48 * k, .50 * k, .12), (0, 0, h), .045, 2)]
    out += turned([rbox("SEAT BACK", mat, (.11, .48 * k, .66), (0, 0, .36), .045, 2), rbox("SEAT HEAD", mat, (.09, .28 * k, .18), (0, 0, .80), .04, 2)], y=-9, t=(-.22 * k, 0, h))
    if not light():
        out += [rbox("SEAT ARM", "black", (.34, .06, .05), (.0, s * .29 * k, h + .24), .02, 1) for s in (-1, 1)]
    return turned(out, z=turn, t=at)


def jockey(at, mat="seat", l=.92):
    """A seat one straddles on a RIB, with a back rest and a grab bar."""
    out = [_box_beam("JOCKEY FOOT", "white", (-l / 2 + .06, 0, .27), (l / 2 - .08, 0, .27), .30, .54, .26, .54), rbox("JOCKEY SEAT", mat, (l - .06, .36, .13), (-.02, 0, .60), .05, 2),
           rbox("JOCKEY BACK", mat, (.10, .36, .34), (-l / 2 + .04, 0, .84), .04, 2)]
    out.append(tube("JOCKEY BAR", "rail", [(-l / 2 - .02, -.16, .62), (-l / 2 - .05, -.16, 1.08), (-l / 2 - .05, .16, 1.08), (-l / 2 - .02, .16, .62)], .016, 7))
    return turned(out, t=at)


def wheel(at, r=.19, tilt=35.0):
    n = 10 if light() else 22
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    out = [tube("WHEEL", "black", [(0, r * math.cos(t), r * math.sin(t)) for t in a], .015, 7, closed=True), cyl("WHEEL HUB", "steel", (-.02, 0, 0), (.10, 0, 0), .03, 10)]
    out += [tube("WHEEL SPOKE", "steel", [(0, 0, 0), (0, r * math.cos(t), r * math.sin(t))], .009, 5) for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
    return turned(out, y=-tilt, t=at)


def helm(x, y, z, w=2.0, seats=(0.0,), back=.95):
    """A wheelhouse inside: console with screens, wheel, seats. ``x`` = the console's front, ``z`` the floor."""
    V = [(x, -w / 2, z), (x - .62, -w / 2, z), (x - .62, -w / 2, z + .78), (x - .30, -w / 2, z + 1.02), (x, -w / 2, z + 1.02)]
    M = m3.CrossSection([ccw([(q[0], q[2]) for q in V])]).extrude(w).transform(np.array([[1., 0, 0, 0], [0, 0, -1, y + w / 2], [0, 1, 0, 0]]))
    out = [part("CONSOLE", "black", *arrays(M), 25)]
    n = max(2, int(w / .55))
    for k in range(n):
        yy = y - w / 2 + (k + .5) * w / n
        out += turned([rbox("SCREEN", "screen", (.02, w / n * .82, .27), (0, 0, 0), .008, 1)], y=-53, t=(x - .47, yy, z + .915))
    for s in seats:
        out += wheel((x - .66, y + s, z + .84), .17) if s == seats[0] else []
        out += seat((x - .62 - back * .8, y + s, z), 0)
    return out


# --------------------------------------------------------------------------------------------- letters
def strokes(text, h):
    """[(x, z) polylines] of a text ``h`` high, and its width (the stencil letters of the app's ship)."""
    from ..ship_hull import _STROKES
    out, x = [], 0.0
    for ch in text:
        g = _STROKES.get(ch, "")
        thin = ch in "I'." and min((int(a[0]) for q in g.split(",") for a in q.split()), default=0) - .6        # a narrow letter stands in the middle of its room, not in the next one's
        for s in g.split(","):
            P = [(x + (int(a[0]) - thin) / 10 * h, int(a[1]) / 9 * h) for a in s.split()]
            if len(P) > 1:
                out.append(P)
        x += h * (.42 if ch in "I'.-1" else .55 if ch == " " else .86)
    return out, x - h * .22


def letters(text, h, place, mat="mark", name="LETTERS", bold=.15):
    """A text painted on a surface: ``place(s, t)`` -> (point, normal) for ``s`` metres to the right of its middle and ``t`` up; None = there is no
    surface: nothing is painted, a torn text least of all. Nor over a step in it."""
    L, w = strokes(text, h)
    V, T, N = [], [], []
    for P in L:
        P = E(P) - [w / 2, 0]
        for a, b in zip(P, P[1:]):
            d = b - a
            q = np.linalg.norm(d)
            u = d / q * h * bold / 2
            v = E([-u[1], u[0]])
            m = max(1, int(q / .25))
            n = sum(map(len, V))
            rows = []
            for k in range(m + 1):
                c = a - u * .9 + (d + u * 1.8) * k / m
                for s in (v, -v):
                    at = place(*(c + s))
                    if at is None or len(rows) > 1 and np.linalg.norm(E(at[0]) - rows[-2]) > .15 * h + 4 * np.linalg.norm(d) * 1.2 / m:
                        return []
                    p, nn = at
                    rows.append(E(p) + E(nn) * .004)
                    N.append(nn)
            V.append(E(rows))
            for k in range(m):
                i = n + 2 * k
                T += [(i, i + 1, i + 3), (i, i + 3, i + 2)]
    if not T:
        return []
    V, T, N = np.concatenate(V), E(T), E(N, float)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    bad = np.einsum("ij,ij->i", f, N[T[:, 0]]) < 0
    T[bad] = T[bad][:, ::-1]
    return [Part(name, mat, V, T, N)]


def on_side(tree, x, z, side):
    """``place`` for letters on the ship's side about (x, z): a ray from outside meets the hull. ``tree`` = its BVHTree; +1 port, −1
    starboard. Read from outside, so to port the text runs towards the stern."""
    from mathutils import Vector

    def place(s, t):
        o = Vector((x - side * s, side * 60.0, z + t))
        co, no, _i, _d = tree.ray_cast(o, Vector((0, -side, 0)))
        if co is None or co[1] * side <= 0:
            return None
        return tuple(co), tuple(no if no[1] * side > 0 else -no)
    return place


def on_stern(tree, y, z):
    from mathutils import Vector

    def place(s, t):
        co, no, _i, _d = tree.ray_cast(Vector((-400.0, y - s, z + t)), Vector((1, 0, 0)))
        return (tuple(co), tuple(no)) if co is not None and co[0] < 0 else None
    return place


def tree_of(V, T):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(np.asarray(V).tolist(), np.asarray(T).tolist())


def draught_marks(tree, x, z0, z1, side, h=.10, name="DRAUGHT MARKS"):
    """Figures every 0.2 m of depth: ``z0`` = the keel's height."""
    out, d = [], .2
    while z0 + d < z1:
        if z0 + d > -.6:
            out += letters(f"{d:.1f}", h, on_side(tree, x, z0 + d, side), name=name)
        d += .2
    return [join(out)] if out else []
