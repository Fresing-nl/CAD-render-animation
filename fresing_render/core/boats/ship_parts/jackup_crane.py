"""Legs, jack houses and the cranes of the jack-ups (task 0892e): a tube with pin holes or a lattice with racks that slides through its jacks, a crawler crane on deck, a crane that turns round a leg."""
import math

import numpy as np

from .. import boat_kit as K, fit as F, harbour_kit as G
from ..boat_kit import by, close, cyl, light
from ..hull import arrays, prism, side_prism
from ..model import Move
from ...vehicles.kit import part, revolve, rounded, tube

E = np.array


def box(name, mat, size, at=(0, 0, 0), r=.01, node="body", seg=None):
    """``boat_kit.box``; twelve triangles from far away."""
    return K.box(name, mat, size, at, 0 if light() else r, node, 0 if light() else seg)


def bars(name, mat, S, r, n=None, node="body", caps=True):
    """Many straight round bars as one part: ``S`` = [(from, to), …], ``r`` one number or one each; ``caps``: their ends shut (not where they end inside another bar)."""
    S = E(S, float)
    a, b = S[:, 0], S[:, 1]
    r = np.broadcast_to(E(r, float), len(S))
    d = b - a
    d = d / np.linalg.norm(d, axis=1)[:, None]
    n = n or by(8, 6, 4)
    u = np.cross(d, np.where(np.abs(d[:, 2:]) > .95, E([[1., 0, 0]]), E([[0, 0, 1.]])))
    u /= np.linalg.norm(u, axis=1)[:, None]
    w = np.cross(d, u)
    t = np.arange(n) * 2 * math.pi / n
    ring = np.cos(t)[None, :, None] * u[:, None] + np.sin(t)[None, :, None] * w[:, None]
    V = np.stack([a[:, None] + ring * r[:, None, None], b[:, None] + ring * r[:, None, None]], 1).reshape(-1, 3)
    i, j = np.arange(n), (np.arange(n) + 1) % n
    T = np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1)] + ([] if light() or not caps else [np.stack([np.zeros(n - 2, int), i[2:], i[1:-1]], 1), np.stack([np.full(n - 2, n), n + i[1:-1], n + i[2:]], 1)]))
    T = (T[None] + (np.arange(len(S)) * 2 * n)[:, None, None]).reshape(-1, 3)
    p = part(name, mat, V, T, 50 if n > 6 else 65, node)
    return p


# --------------------------------------------------------------------------------------------- legs
def leg(parts, moves, node, x, y, z0, T, long, r, down, jack, title, kind="tube", mat="gear", cap="signal", turn=0.0, lean=1, many=False):
    """A leg ``long`` metres, drawn ``down`` metres lower than at sea, where its foot is level with her bottom. ``jack`` = how high its jacks stand on the deck: it slides until 2 m stick out of them. ``many``: she has more than four, each a little plainer."""
    tip = -T - .15 - down
    top = tip + long
    P = []
    if kind == "tube":
        n = by(36, 20, 8)
        low = tip + .42 * long
        P += [cyl("LEG", "black", (0, 0, tip + 1.2 * r), (0, 0, low), r, n), cyl("LEG", mat, (0, 0, low), (0, 0, top - 2.6 * r), r, n), cyl("LEG HEAD", "white", (0, 0, top - 2.6 * r), (0, 0, top - 1.2 * r), r + .003, n), cyl("LEG HEAD", cap, (0, 0, top - 1.2 * r), (0, 0, top), r + .003, n)]
        P += [] if light() else [F.outward(revolve("LEG POINT", "black", [(0, 0), (.45 * r, .12 * r), (r, 1.2 * r)], n, "z", 30)).moved(t=(0, 0, tip))]
        if not light():
            step = (3.0 if K.close() else 6.0) * (2 if many else 1)
            z = np.arange(tip + 3.0, top - 3.2 * r, step)
            P += [cyl("LEG WELD", mat if q > low else "black", (0, 0, q), (0, 0, q + .05), r + .012, n) for q in z]
            Q = np.arange(tip + 4.5, top - 3.2 * r, 6.0 if many else 3.0)
            for a in (0, 90) if K.close() else (0,):
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                P.append(bars("LEG HOLE", "dark", [((-c * (r + .006), -s * (r + .006), q), (c * (r + .006), s * (r + .006), q)) for q in Q], .13 * r + .02, by(14, 8, 4)))
            for q in np.arange(tip + 5, top - 3.2 * r, 5.0):                                        # a mark every five metres, for the man at the jacks
                P += [box("LEG MARK", "mark", (.012, .34 * r, .16), (lean * (r + .004), 0, q), 0, seg=0), box("LEG MARK", "mark", (.34 * r, .012, .16), (0, -np.sign(y) * -(r + .004), q), 0, seg=0)]
            P += [tube("LEG EYE", "steel", [(.55 * r * math.cos(t), 0, top + .55 * r * math.sin(t)) for t in np.linspace(0, math.pi, 9)], .05 * r + .02, 8)]
    else:                                                                                             # three posts with racks, K-bracing between them
        C = [(r * math.cos(t), r * math.sin(t)) for t in (math.radians(turn) + np.arange(3) * 2 * math.pi / 3)]
        foot = 2.2
        rc = .085 * r + .07
        P += [bars("LEG", mat, [((*c, tip + foot * .6), (*c, top)) for c in C], rc, by(16, 9, 5))]
        bay = 1.55 * r * by(1, 1, 6)
        m = max(2, int(round((long - foot) / bay)))
        z = np.linspace(tip + foot, top - .1, m + 1)
        S = []
        for i in range(3):
            p, q = C[i], C[(i + 1) % 3]
            h = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            S += [((*p, a), (*q, a)) for a in z] if not light() else []
            for a, b in zip(z, z[1:]):
                S += [((*p, a), (*h, b)), ((*q, a), (*h, b))]
        P.append(bars("LEG BRACE", mat, S, .42 * rc + .02, by(5, 3, 3), caps=False))
        if not light():
            P += [box("LEG RACK", "steel", (.07, .30, long - foot - .2), (0, 0, 0), 0, seg=0).moved(_rz(math.atan2(c[1], c[0])), (c[0] * (1 + rc / r), c[1] * (1 + rc / r), (tip + foot + top) / 2)) for c in C]
            P += [bars("LEG HEAD", cap, [((*c, top - 3.0), (*c, top + .02)) for c in C], rc + .012, by(16, 9, 5))]
        s = 1.62 * r
        ring = [(-s, -s * .62), (-s * .62, -s), (s * .62, -s), (s, -s * .62), (s, s * .62), (s * .62, s), (-s * .62, s), (-s, s * .62)]
        ring = rounded(ring, .2, 1) if close() else ring if not light() else ring[::2]
        import manifold3d as m3
        foot_ = m3.Manifold.hull_points(np.concatenate([np.column_stack([E(ring) * q, np.full(len(ring), h)]) for q, h in ((.35, tip), (1.0, tip + .7), (1.0, tip + 1.25), (.62, tip + foot))]))
        P.append(part("LEG FOOT", "black", *arrays(foot_), 25))
    parts += [q.moved(t=(x, y, 0), node=node) for q in K.boxed(P)]
    moves[node] = Move((x, y, 0), (0, 0, 1), "slide", min(-.5, z0 + jack + 2.0 - top), max(down, .01), title=title)


def guides(parts, x, y, z, r, out, turn=0.0):
    """The shoes between which the posts of a lattice leg slide, at the heights ``z``; ``out`` = how far the wall is from the leg's middle."""
    rc = .085 * r + .07
    for t in math.radians(turn) + np.arange(3 if not light() else 0) * 2 * math.pi / 3:
        a, b = r + rc - .02, max(r + rc + .5, out / max(abs(math.cos(t)), abs(math.sin(t))) + .05)
        parts += [box("LEG GUIDE", "gear", (b - a, .9, .8), (0, 0, 0), .02, seg=0).moved(_rz(t), (x + (a + b) / 2 * math.cos(t), y + (a + b) / 2 * math.sin(t), q)) for q in z]


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return E([[c, -s, 0], [s, c, 0], [0, 0, 1.]])


def jack_frame(at, r, h, mat="yellow", turn=0.0):
    """The jacks of a tube leg: a foot ring, two grippers one over the other with rams between, four tapered plates that carry it to the deck."""
    n = by(36, 20, 7)
    ring = lambda q, d, R, m, name: F.outward(revolve(name, m, [(r + .05, q - d), (R, q - d), (R, q + d), (r + .05, q + d)], n, "z", 30, closed=True))                      # noqa: E731
    out = [ring(.10, .10, r * 1.85, mat, "JACK FOOT"), ring(.24 * h, .11 * h, r * 1.42, mat, "JACK GRIPPER"), ring(.78 * h, .09 * h, r * 1.36, mat, "JACK GRIPPER"), ring(.965 * h, .035 * h, r * 1.22, "gear", "JACK GUIDE")]
    for k in range(4 if not light() else 4):
        P = [(r * 1.36, .06), (r * 2.55, .06), (r * 2.50, .16 * h), (r * 1.95, .34 * h), (r * 1.62, .70 * h), (r * 1.40, .93 * h), (r * 1.20, .93 * h)]
        q = [part("JACK FRAME", mat, *arrays(side_prism(P, d - .045, d + .045)), 25) for d in ((-.34 * r, .34 * r) if not light() else (0,))]
        if not light():
            q += [box("JACK FOOT", mat, (r * .95, r * 1.25, .08), (r * 2.12, 0, .04), .01), cyl("JACK PIN", "steel", (r * 2.10, -.42 * r, .17 * h), (r * 2.10, .42 * r, .17 * h), .10 * r, by(16, 9, 5)), box("JACK FRAME", mat, (.06, .68 * r, .34 * h), (r * 1.72, 0, .52 * h), .01, seg=0)]
        out += [e.moved(_rz(math.radians(45 + 90 * k))) for e in q]
        a = math.radians(90 * k)
        for e in (-.26, .26) if not light() else ():                                                                          # the rams
            c = E([math.cos(a + e), math.sin(a + e), 0]) * r * 1.24
            out += [tube("RAM", "gear", [c + [0, 0, .33 * h], c + [0, 0, .58 * h]], .12 * r, by(14, 8, 4)), tube("RAM ROD", "chrome", [c + [0, 0, .57 * h], c + [0, 0, .71 * h]], .07 * r, by(12, 7, 4))]
        if not light():
            c, s = math.cos(a), math.sin(a)
            out += [tube("JACK HOSE", "rubber", F._soft([(c * r * 1.38 - s * w, s * r * 1.38 + c * w, .26 * h), (c * r * 1.95 - s * w, s * r * 1.95 + c * w, .16 * h), (c * r * 2.0 - s * w * 2, s * r * 2.0 + c * w * 2, .02)], .3), .035, by(8, 5, 4)) for w in (-.10, .10)]
    return F.turned(K.boxed(out), z=turn, t=at)


def pinions(parts, x, y, z, r, turn=0.0, out=.95, mat="yellow"):
    """The upper guides of a lattice leg: at each post a shoe close round its rack, a motor on both sides of it that drives the pinions."""
    rc = .085 * r + .07
    for t in math.radians(turn) + np.arange(3 if not light() else 0) * 2 * math.pi / 3:
        a = r + rc + .03
        q = [box("LEG GUIDE", mat, (out, .62, 1.15), (a + out / 2, 0, .56), .03, seg=0), box("LEG GUIDE", mat, (rc * 2 + .42, .26, .95), (a - rc - .10, rc + .20, .46), .02, seg=0), box("LEG GUIDE", mat, (rc * 2 + .42, .26, .95), (a - rc - .10, -rc - .20, .46), .02, seg=0)]
        q += [cyl("PINION MOTOR", "gear", (a + .42, s * .28, .62), (a + .42, s * .92, .62), .21, by(14, 7, 5)) for s in (1, -1)]
        parts += [e.moved(_rz(t), (x, y, z)) for e in q]


def jack_tower(at, r, h, inward, mat="house", turn=0.0):
    """The jack house of a lattice leg: a square tower whose roof closes round the three posts, drives with their motors on its sides, a walk with rails on top, a ladder. ``inward`` = 1: to starboard."""
    s, w = 1.30 * r + .55, 1.30 * r + 1.35
    out = [box("JACK HOUSE", mat, *q, .06, seg=1) for q in (((2 * w, w - s, h), (0, (w + s) / 2, h / 2)), ((2 * w, w - s, h), (0, -(w + s) / 2, h / 2)), ((w - s, 2 * s + .02, h), ((w + s) / 2, 0, h / 2)), ((w - s, 2 * s + .02, h), (-(w + s) / 2, 0, h / 2)))] if not light() else [box("JACK HOUSE", mat, (2 * w, 2 * w, h), (0, 0, h / 2), 0, seg=0)]
    if light():
        return F.turned(out, t=at)
    z = [h * q for q in (.24, .62)]
    for k in range(4):                                                                                 # drives: gear box, motor, a lid
        q = []
        for a in (-.52, .52):
            for u in z:
                q += [box("JACK DRIVE", "gear", (.34, .92, .72), (w + .20, a * w, u), .05, seg=by(1, 0, 0)), cyl("JACK MOTOR", "gear", (w + .35, a * w + .18, u), (w + .78, a * w + .18, u), .21, by(12, 7, 5)), box("JACK BOX", "white", (.16, .30, .34), (w + .06, a * w - .78, u), .02, seg=0)]
            q.append(box("JACK COLUMN", mat, (.12, 1.20, h - .1), (w + .05, a * w, h / 2), .01, seg=0))                    # (the thick plate they are bolted to)
        q += [box("JACK RIB", mat, (.10, .10, h - .3), (w + .04, a * w, h / 2), .0, seg=0) for a in (-.98, -.12, .12, .98)] + [box("JACK RIB", mat, (.08, 1.9 * w, .10), (w + .035, 0, u + .55), 0, seg=0) for u in z]
        q += [part("JACK STAY", mat, *arrays(side_prism([(w, h - .06), (w + .75, h - .06), (w, h - .85)], a * w - .02, a * w + .02)), 25) for a in (-.9, -.3, .3, .9)]
        q += K.rail([(w + .78, a * (w + .78), h) for a in (-1, 1)], 1.05, (.5,), by(1.8, 3.6, 5), .022, low=False, feet=False)
        out += [e.moved(_rz(k * math.pi / 2)) for e in q]
    e = w + .825                                                                                       # her roof and the walk round it, open where the leg goes through
    rc, m = .085 * r + .07, by(9, 5, 3)                                                                   # (the hole follows the leg: a triangle, round at its posts)
    P = [(r * math.cos(t) + (rc + .20) * math.cos(u), r * math.sin(t) + (rc + .20) * math.sin(u)) for t in math.radians(turn) + np.arange(3) * 2 * math.pi / 3 for u in t + np.linspace(-math.pi / 3, math.pi / 3, m)]
    out.append(part("JACK ROOF", mat, *arrays(prism([(-e, -e), (e, -e), (e, e), (-e, e)], h - .06, h + .02) - prism(P, h - .3, h + .3)), 25))
    y = -inward * (w + .22)
    out += [box("JACK DOOR", mat, (.85, .06, 1.95), (1.35, y + inward * .20, 1.15), .03), box("DOOR HANDLE", "steel", (.14, .05, .03), (1.62, y + inward * .16, 1.15), .006)]
    out += F.ladder((.0, y, 0), (.0, y, h - .1), .42, step=by(.34, .8, 1)) + [box("LADDER FOOT", mat, (.05, .24, .05), (d, y + inward * .12, h * q), 0, seg=0) for d in (-.2, .2) for q in (.3, .6, .9)]
    return F.turned(K.boxed(out), t=at)


# --------------------------------------------------------------------------------------------- cranes
def over_deck(g, at, t, x):
    """Whether something ``x`` metres before a crane at ``at`` that is turned by ``t`` hangs over her deck (with 2.5 m to spare)."""
    a, b = at[0] + x * math.cos(t), at[1] + x * math.sin(t)
    return abs(b) < g.b + 2.5 and g.x0 - 2.5 < a < g.x1 + 2.5


def hook_and_load(P, hang, low, kind, q, over=lambda x: True, sea=2.0, falls=4, gate=None):
    """The ropes down to ``low``, block and hook, what hangs on it: over the deck (``over``) it hangs clear of it – the hook goes up for that –, over the side it may reach the water, ``sea`` metres down."""
    x, y, _ = hang
    k = max(.55, q)
    high = hang[2] - 2.6 * q
    gap = {"pile": 2.82 * k, "tower": 3.2 + .42 * k, "box": 4.8 + .42 * k}.get(kind, 0.0)                    # from the hook to the load's top (a box: to its bottom)
    long = {"pile": min(24.0 * min(1.2, q), .52 * high), "tower": min(16.0, .5 * high)}.get(kind, 0.0)
    if kind == "pile" and gate is not None:                                                                  # it stands in the frame over the stern, its foot ``gate`` metres below the deck
        long = min(22.0 * min(1.2, q), high - gap + gate)
        low = gap + long - gate
    elif kind != "none":
        low = min(high, max(low, gap + long + (1.2 if over(x) else 1.2 - sea)))
    P.append(bars("HOIST ROPE", "gear", [((x + a * .20 * k, y + b * .10 * k, hang[2]), (x + a * .20 * k, y + b * .10 * k, low + 1.05 * k)) for a, b in ((-1, -1), (1, 1), (-1, 1), (1, -1))[:falls]], .020, 4))
    P += [box("HOOK BLOCK", "signal", (.95 * k, .46 * k, 1.05 * k), (x, y, low + .85 * k), .10 * k), cyl("HOOK SHEAVE", "gear", (x, y - .26 * k, low + 1.05 * k), (x, y + .26 * k, low + 1.05 * k), .36 * k, by(26, 14, 7)), cyl("HOOK SHANK", "gear", (x, y, low + .05 * k), (x, y, low + .40 * k), .09 * k, by(14, 8, 5))]
    if not light():
        P.append(tube("HOOK", "gear", [(x + a * k, y, low + b * k) for a, b in ((0, .16), (0, .0), (.20, -.12), (.24, -.34), (.06, -.50), (-.17, -.42), (-.22, -.22))], [.09 * k] * 4 + [.10 * k, .07 * k, .03 * k], by(12, 8, 5)))
    s = low - .42 * k
    if kind == "pile":
        L, r = long, .75 * min(1.3, q)
        top = s - 2.4 * k
        P += [cyl("PILE", "rusty", (x, y, top - L), (x, y, top), r, by(36, 20, 9)), cyl("PILE MOUTH", "dark", (x, y, top), (x, y, top + .004), r * .94, by(36, 20, 9))] + [tube("SLING", "gear", [(x, y, s), (x, y + a * r, top - .5)], .03, 5) for a in (-1, 1)]
    elif kind == "box":
        h = 2.6
        P += K.blocky(F.container((x, y, s - 2.2 - h), 6.06, 2.44, h, "box"), "CONTAINER CASTING", "CONTAINER POST", "CONTAINER RAIL", "CONTAINER BEAM", "CONTAINER DOOR", "CONTAINER ROOF", "CONTAINER FRONT")
        P += [tube("SLING", "gear", [(x, y, s), (x + a * 2.95, y + b * 1.15, s - 2.2)], .02, 5) for a in (-1, 1) for b in (-1, 1)]
    elif kind == "tower":                                                                                # a length of a turbine's tower, upright under its beam
        L, r = long, 2.1
        top = s - 3.2
        P += [cyl("TOWER SECTION", "white", (x, y, top - L), (x, y, top), r, by(56, 28, 10), r2=.94 * r), cyl("TOWER MOUTH", "dark", (x, y, top), (x, y, top + .004), .90 * r, by(56, 28, 10)), box("LIFTING BEAM", "yellow", (3.9, .3, .45), (x, y, s - 1.2), .03), tube("SLING", "gear", [(x, y, s), (x, y, s - 1.0)], .05, 6)] + [tube("SLING", "gear", [(x + a * 1.85, y, s - 1.3), (x + a * 1.85, y, top - .1)], .04, 6) for a in (-1, 1)]


def boom(P, pin, a, L, foot, wide, q, mast, hook, load, jib=0.0, mat="crane", over=lambda x: True, sea=2.0, gate=None, rest=False):
    """A lattice boom from ``pin`` at ``a`` radians: ``foot`` metres wide there, ``wide`` over its length, pendants from ``mast`` to its head, blocks. In the crane's own coordinates."""
    d, n = E([math.cos(a), 0, math.sin(a)]), E([-math.sin(a), 0, math.cos(a)])
    at = lambda s, y=0.0, u=0.0: pin + d * s + n * u + E([0, y, 0])                                        # noqa: E731
    a0, a1 = .16 * L, .84 * L
    sec = lambda s: (np.interp(s, [0, a0, a1, L], [foot, wide, wide, .50 * wide]), np.interp(s, [0, a0, a1, L], [.35 * q, wide, wide, .45 * wide]))              # noqa: E731
    r = .040 * wide + .018
    chords = [(at(s, i * sec(s)[0] / 2, k * sec(s)[1] / 2), at(t, i * sec(t)[0] / 2, k * sec(t)[1] / 2)) for i in (-1, 1) for k in (-1, 1) for s, t in ((0, a0), (a0, a1), (a1, L))]
    P.append(bars("BOOM", mat, chords, r, by(12, 7, 4)))
    step = wide * by(.95, 1.05, 4.0)
    m = max(4, int(round(L / step)))
    s = np.linspace(0, L, m + 1)
    B = []
    for j, (p, t) in enumerate(zip(s, s[1:])):
        f = 1 if j % 2 else -1
        for i in (-1, 1):
            B += [(at(p, i * sec(p)[0] / 2, -f * sec(p)[1] / 2), at(t, i * sec(t)[0] / 2, f * sec(t)[1] / 2)), (at(p, -f * sec(p)[0] / 2, i * sec(p)[1] / 2), at(t, f * sec(t)[0] / 2, i * sec(t)[1] / 2))]
    P.append(bars("BOOM", mat, B, r * .52, by(5, 3, 3), caps=False))
    if not light():                                                                                        # the walk along it, the section joints
        P += [box("BOOM WALK", "gear", (a1 - a0, .45, .04), (0, 0, 0), 0, seg=0).moved(np.stack([d, E([0, 1., 0]), n], 1), tuple(at((a0 + a1) / 2, 0, -.5 * wide + .1 * r)))]
        P.append(bars("BOOM JOINT", "gear", [(at(t - .16, i * sec(t)[0] / 2, k * sec(t)[1] / 2), at(t + .16, i * sec(t)[0] / 2, k * sec(t)[1] / 2)) for t in np.linspace(a0, a1, max(3, int(L / 9))) for i in (-1, 1) for k in (-1, 1)], r * 1.5, by(12, 7, 4)))
    tip = at(L)
    R = np.stack([d, E([0, 1., 0]), n], 1)
    P += [box("BOOM HEAD", mat, (1.1 * q, .56 * wide, .50 * wide), (0, 0, 0), .04).moved(R, tuple(at(L - .2 * q))), cyl("BOOM SHEAVE", "gear", tuple(tip + E([0, -.24 * wide, 0])), tuple(tip + E([0, .24 * wide, 0])), .42 * q, by(30, 16, 8))]
    P += [cyl("BOOM PIN", "gear", tuple(pin + E([0, i * foot / 2 - .22 * q, 0])), tuple(pin + E([0, i * foot / 2 + .22 * q, 0])), .20 * q, by(18, 10, 6)) for i in (-1, 1)]
    w = .22 * wide
    P.append(bars("PENDANT", "gear", [(mast + E([0, i * .55 * wide, 0]), at(.93 * L, i * w, .30 * wide)) for i in (-1, 1)], .030 * q + .01, by(6, 5, 4)))
    P.append(bars("HOIST ROPE", "gear", [(mast + E([0, y * q, .1]), at(L, y * q, .42 * q)) for y in (-.12, .12)], .016, 4))
    hang = tip + E([.40 * q * (1 if a < 1.45 else 1), 0, -.1])
    low = hang[2] - 2.6 * q
    hook_and_load(P, hang, low if rest else min(hook, low), load, q, over, sea, gate=gate)
    if rest:                                                                                                # hauled up tight and lashed back to the boom
        k = max(.55, q)
        P.append(bars("HOOK LASHING", "signal", [((hang[0], 0, low - .36 * k), at(L - 5.5 * q, i * .5 * wide, -.5 * wide)) for i in (-1, 1)], .035, 5))
    ball = 2.0 if rest else 5.4
    if jib:                                                                                                 # a second, light hook on a short jib
        e = at(L + jib, 0, .20 * jib)
        P.append(bars("JIB", mat, [(at(L, i * .22 * wide, k * .16 * wide), e) for i in (-1, 1) for k in (-1, 1)], r * .8, by(9, 6, 4)))
        P += [cyl("BOOM SHEAVE", "gear", tuple(e + E([0, -.12, 0])), tuple(e + E([0, .12, 0])), .28 * q, by(24, 13, 7)), bars("HOIST ROPE", "gear", [(e + E([.25 * q, 0, 0]), e + E([.25 * q, 0, (.4 - ball) * q]))], .018, 4), cyl("HOOK BALL", "signal", tuple(e + E([.25 * q, 0, -ball * q])), tuple(e + E([.25 * q, 0, (.6 - ball) * q])), .20 * q, by(18, 10, 6))]
        P.append(tube("HOOK", "gear", [tuple(e + E([.25 * q + u * q, 0, (b - ball) * q])) for u, b in ((0, .1), (0, -.05), (.12, -.13), (.13, -.26), (.02, -.34), (-.10, -.27))], .05 * q, by(8, 6, 4)))
    return tip


def crutch(parts, at, turn, z, top, wide, mat="yellow", spread=1.35):
    """What a boom lies on at sea: two leaning posts with braces from the deck (``z``) up to ``top``, a padded beam ``wide`` metres broad with cheeks, across the boom's way (``turn`` radians)."""
    h, w = top - z, wide / 2 + .35
    r = by(.15, .15, .17)
    f = lambda s, u, d=0: (d * (1.5 * (1 - u) + .28 * u), s * (w * spread * (1 - u) + w * u), z + u * (h - .30))            # noqa: E731
    P = [bars("BOOM REST", mat, [(f(s, 0, d), f(s, 1, d)) for s in (1, -1) for d in (1, -1)], r, by(14, 8, 4)), box("BOOM REST", mat, (.80, 2 * w + .5, .34), (0, 0, top - .30), .03, seg=0), box("BOOM REST PAD", "timber", (.70, wide + .2, .14), (0, 0, top - .07), .02, seg=0)]
    P += [box("BOOM REST", mat, (.70, .16, 1.0), (0, s * (wide / 2 + .22), top + .22), .02, seg=0) for s in (1, -1)]
    if not light():
        n = max(2, int(round(h / 3.0)))
        u = np.linspace(0, 1, n + 1)
        P.append(bars("BOOM REST", mat, [e for a, b in zip(u, u[1:]) for e in ((f(1, b, 1), f(-1, b, 1)), (f(1, b, -1), f(-1, b, -1)), (f(1, a, 1), f(-1, b, 1)), (f(-1, a, -1), f(1, b, -1)), *((f(s, a, s), f(s, b, -s)) for s in (1, -1)))], .07, by(8, 5, 4)))
        P += [box("BOOM REST FOOT", mat, (.62, .62, .06), (*f(s, 0, d)[:2], z + .02), .01, seg=0) for s in (1, -1) for d in (1, -1)]
    parts += [e.moved(_rz(turn), (at[0], at[1], 0)) for e in K.boxed(P)]


def reach(at, pin, a, t, L, tail, jib=0.0):
    """The box a crane takes up: its boom's end, its foot and tail when it stands so. -> (x0, x1, y0, y1, top)"""
    s = L + jib + .8
    d, h = pin[0] + s * math.cos(a), pin[1] + s * math.sin(a) + .4 * jib + .8
    P = E([(d, 0), (-tail, .3 * tail), (-tail, -.3 * tail)]) @ E([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]])
    m = 3.5
    return at[0] + P[:, 0].min() - m, at[0] + P[:, 0].max() + m, at[1] + P[:, 1].min() - m, at[1] + P[:, 1].max() + m, max(h, pin[1] + 9)


def _house(P, x0, x1, y0, y1, z0, z1, mat, grilles):
    """A machine house with louvres in both sides."""
    def work(k):
        for s in (1, -1):
            u = k.wall(0, G.facing(k, (0, s)))
            n = max(1, int(u.w / 2.6))
            if s in grilles:
                for j in range(n):
                    k.bits += K.louvre(u, u.w * (j + .12) / n, .30 * (z1 - z0), u.w / n * .76, .52 * (z1 - z0), mat if j % 3 == 1 else "louvre", 9)
    got, _mv = G.deckhouse([(x1, y0), (x1, y1), (x0, y1), (x0, y0)], z0, z1, work, mat=mat, roof=mat, edge=.04, rim=False)
    P += got
    if not light():
        P += K.rail([(x1 - .1, y0 + .1, z1), (x0 + .1, y0 + .1, z1), (x0 + .1, y1 - .1, z1), (x1 - .1, y1 - .1, z1)], 1.0, (.5,), 1.6, .020, low=False)


def _cab(P, x, y, z, q, helm, mat):
    """The driver's cab: glass all round, someone in it."""
    half = [(1.05 * q, .55 * q), (.95 * q, .62 * q), (-.75 * q, .62 * q), (-.82 * q, .55 * q)]
    p, _m, _r, _T = G.bridge(half, z, z + .55 * q, z + 2.15 * q, .06, .0, .04, "", panes=1.4 * q, over=.05, mat=mat, fascia=mat, helm=helm, chairs=1, desk=.7 * q, floor=z + .05, wipers=False)
    P += [e.moved(t=(x, y, 0), node=e.node) for e in p]


def crawler_crane(v, g, parts, moves, at, q, L, mat="yellow"):
    """A lattice crane on its crawler tracks, at work on deck. Drawn in the pose asked for: ``v.up``, ``v.turn``, ``v.hook``."""
    x, y, z0 = at
    a, t = math.radians(v.up), math.radians(v.turn)
    U = []
    for s in (1, -1):
        c, w, l, h = s * 2.35 * q, .46 * q, 3.4 * q, 1.12 * q
        O = [(-l, .05), (l, .05), (l + .45 * q, .32 * h), (l + .45 * q, .68 * h), (l, h), (-l, h), (-l - .45 * q, .68 * h), (-l - .45 * q, .32 * h)]
        U += [part("TRACK", "gear", *arrays(side_prism(O, c - w, c + w)), 25), part("TRACK FRAME", "black", *arrays(side_prism([(-l * .97, .3 * h), (l * .97, .3 * h), (l * .97, .72 * h), (-l * .97, .72 * h)], c - w - .04, c + w + .04)), 25)]
        if not light():
            n = int(2 * l / (.34 if K.close() else .68))
            U += [box("TRACK SHOE", "gear", (.22 if K.close() else .40, 2 * w + .10, .07), (u, c, e), 0, seg=0) for u in np.linspace(-l + .1, l - .1, n) for e in (.035, h + .02)]
            U += [cyl("TRACK WHEEL", "gear", (u, c - w - .08, .5 * h), (u, c + w + .08, .5 * h), .40 * h, by(24, 13, 6)) for u in (-l, l)] + [cyl("TRACK WHEEL", "gear", (u, c - w - .07, .26 * h), (u, c + w + .07, .26 * h), .17 * h, by(16, 9, 5)) for u in np.linspace(-.8 * l, .8 * l, 7)]
    U += [box("CAR BODY", "gear", (2.9 * q, 4.6 * q, .70 * q), (0, 0, .78 * q), .06), cyl("SLEW RING", "gear", (0, 0, 1.0 * q), (0, 0, 1.42 * q), 1.25 * q, by(44, 22, 9))]
    U += [box("DECK MAT", "timber", (1.15, 6.6 * q, .14), (u, 0, -.07), .015, seg=0) for u in (np.arange(-4.4 * q, 4.5 * q, 1.2) if not light() else ())] + ([box("DECK MAT", "timber", (9.6 * q, 6.6 * q, .14), (0, 0, -.07), 0, seg=0)] if light() else [])
    parts += F.turned(K.boxed(U), t=(x, y, z0 + .14))
    h = 1.40 * q
    P = [box("CRANE BED", mat, (7.6 * q, 2.4 * q, .55 * q), (-1.35 * q, 0, h + .27 * q), .04)]
    _house(P, -4.0 * q, .6 * q, -.50 * q, 1.65 * q, h + .55 * q, h + 2.45 * q, mat, (1,))
    P += [box("COUNTERWEIGHT", "gear", (1.25 * q, 4.3 * q, .56 * q), (-4.95 * q, 0, h + (.62 + .60 * k) * q), .06) for k in range(4)] + [box("COUNTERWEIGHT", "gear", (1.5 * q, 3.2 * q, .34 * q), (-4.85 * q, 0, h + .20 * q), .04)]
    _cab(P, 1.25 * q, -1.60 * q, h + .20 * q, max(.85, q * .95), v.helm == "yes", mat)
    P += [box("CAB SEAT PLATE", mat, (2.2 * q, 1.5 * q, .12), (1.15 * q, -1.45 * q, h + .16 * q), .02)]
    # drums, gantry, back stays
    P += [q_ for k, u in enumerate((-.35, -1.75)) for q_ in (cyl("HOIST DRUM", "steel", (u * q, -1.35 * q, h + 1.0 * q), (u * q, -.60 * q, h + 1.0 * q), .46 * q, by(24, 13, 6)),)]
    head = E([-3.4 * q, 0, h + 6.2 * q])
    P.append(bars("GANTRY", mat, [e for s in (-1, 1) for e in (((.9 * q, s * 1.05 * q, h + .5 * q), (head[0], s * .7 * q, head[2])), ((-4.1 * q, s * 1.05 * q, h + .5 * q), (head[0], s * .7 * q, head[2])))], .11 * q, by(14, 8, 4)))
    P += [cyl("GANTRY HEAD", "gear", (head[0], -.95 * q, head[2]), (head[0], .95 * q, head[2]), .20 * q, by(20, 11, 6)), bars("LUFFING WIRE", "gear", [((head[0] - .1, s * q, head[2]), (-3.0 * q, s * q, h + 2.4 * q)) for s in (-.35, -.2, .2, .35)], .014, 4)]
    pin = E([1.75 * q, 0, h + .75 * q])
    P.append(box("BOOM SEAT", mat, (.9 * q, 1.9 * q, .5 * q), (1.75 * q, 0, h + .50 * q), .04))
    boom(P, pin, a, L, 1.6 * q, 1.55 * q, q, head, v.hook - .14, v.load, jib=4.2 * q, mat=mat, over=lambda d: over_deck(g, at, t, d), sea=g.main, gate=v.gated, rest=v.rests)
    parts += [e.moved(_rz(t), (x, y, z0 + .14), node="crane") for e in K.boxed(P)]
    moves["crane"] = Move((x, y, z0), (0, 0, 1), "turn", -180, 180, title="Crane, round")


def crawler_reach(v, at, q, L):
    return reach(at, (1.75 * q, 2.15 * q + .14), math.radians(v.up), math.radians(v.turn), L, 5.7 * q, 4.2 * q)


def ring_crane(v, g, parts, moves, at, R, h, q, L, mat="house"):
    """The big crane: a tub round a leg (``R`` = its free radius inside, ``h`` = where its ring lies over the deck), machine houses on both sides of the leg, a gantry behind it, a lattice boom."""
    x, y, z0 = at
    a, t = math.radians(v.up), math.radians(v.turn)
    n = by(64, 32, 12)
    rev = lambda name, m, P: F.outward(revolve(name, m, P, n, "z", 30, closed=True))                     # noqa: E731
    U = [rev("CRANE TUB", mat, [(R + .5, 0), (R + .95, 0), (R + .95, h - 1.4), (R + 1.5, h - .55), (R + 1.5, h - .3), (R + .5, h - .3)]), rev("SLEW RING", "steel", [(R + .45, h - .32), (R + 1.38, h - .32), (R + 1.38, h + .05), (R + .45, h + .05)])]
    if not light():
        U += [part("TUB RIB", mat, *arrays(side_prism([(R + .9, 0), (R + 1.6, 0), (R + .97, 1.6)], -.03, .03)), 25).moved(_rz(k * math.pi / 8)) for k in range(by(16, 8, 1))] + [bars("SLEW BOLT", "gear", [(((R + 1.2) * math.cos(u), (R + 1.2) * math.sin(u), h + .02), ((R + 1.2) * math.cos(u), (R + 1.2) * math.sin(u), h + .12)) for u in np.arange(by(48, 24, 1)) * 2 * math.pi / by(48, 24, 1)], .05, 4, caps=False)]
        U += [box("TUB DOOR", mat, (.95, .06, 1.95), (0, 0, 1.15), .03).moved(_rz(math.radians(-90 if y > 0 else 90) + math.pi / 2), (0, -(R + .96) if y > 0 else R + .96, 0))]
    parts += F.turned(K.boxed(U), t=(x, y, z0))
    z = h + .05
    w = R + 1.5                                                                                            # half the breadth of the hole's frame
    P = [rev("CRANE BED", "crane", [(R + .35, z), (R + 1.65, z), (R + 1.65, z + .9), (R + .35, z + .9)])]
    P += [box("CRANE BED", "crane", (2 * w + 4.4 * q, 1.5, .85), (-1.3 * q, s * (R + 1.05), z + .45), .05) for s in (1, -1)] + [box("CRANE BED", "crane", (1.5, 2 * w + .6, .85), (-(w + 1.6 * q), 0, z + .45), .05)]
    top = z + 3.6
    for s in (1, -1):
        y0, y1 = sorted((s * (R + .45), s * (R + 3.3)))
        _house(P, -(w + 2.6 * q), w * .55, y0, y1, z + .88, top, "crane", (s,))
        P.append(box("CRANE BED", "crane", (w * 1.55 + 2.6 * q, 3.2, .16), (-(w * .225 + 1.3 * q), s * (R + 1.8), z + .82), .03))
    P += [box("COUNTERWEIGHT", "gear", (1.5 * q, 2 * w + 2.2, 2.7), (-(w + 3.3 * q), 0, z + 1.6), .12)]
    P += [cyl("HOIST DRUM", "steel", (-(w + 1.35 * q), s * .4, z + 1.7), (-(w + 1.35 * q), s * (R * .95), z + 1.7), .75, by(30, 16, 8)) for s in (1, -1)]
    _cab(P, w + .9, -(R + 2.3), z + .95, 1.15, v.helm == "yes", "house")
    P += [box("CAB SEAT PLATE", "crane", (3.6, 2.0, .16), (w * .55 + .8, -(R + 2.3), z + .86), .03)]
    head = E([-(w + .4), 0, z + 13.5 * q])
    foot = R + 1.05
    P.append(bars("GANTRY", "crane", [e for s in (-1, 1) for e in (((w * .62, s * foot, z + .8), (head[0], s * 1.5 * q, head[2])), ((-(w + 1.9 * q), s * foot, z + .8), (head[0] - .3, s * 1.5 * q, head[2])))], [.36 * q, .26 * q] * 2, by(20, 11, 5)))
    if not light():
        f = lambda s, u: E([w * .62, s * foot, z + .8]) * (1 - u) + E([head[0], s * 1.5 * q, head[2]]) * u    # noqa: E731
        b = lambda s, u: E([-(w + 1.9 * q), s * foot, z + .8]) * (1 - u) + E([head[0] - .3, s * 1.5 * q, head[2]]) * u                     # noqa: E731
        P.append(bars("GANTRY", "crane", [e for u in (.45, .72) for e in ((b(-1, u), b(1, u)), *((f(s, u), b(s, u)) for s in (-1, 1)), *((f(s, u), b(s, u - .27)) for s in (-1, 1)))], .13 * q, by(12, 7, 4)))
        P += F.ladder(tuple(b(1, .06) + [-.45, 0, 0]), tuple(b(1, .97) + [-.45, 0, 0]), .45, step=by(.34, .8, 1))
        P += [box("GANTRY WALK", "crane", (1.8 * q, 3.9 * q, .10), (head[0], 0, head[2] + .45 * q), .02)] + K.rail([(head[0] + u * .85 * q, e * 1.9 * q, head[2] + .45 * q + .05) for u, e in ((1, -1), (1, 1), (-1, 1), (-1, -1), (1, -1))], 1.0, (.5,), 1.4, .022, low=False, feet=False)
    P += [cyl("GANTRY HEAD", "gear", (head[0], -1.9 * q, head[2]), (head[0], 1.9 * q, head[2]), .42 * q, by(24, 13, 7)), bars("LUFFING WIRE", "gear", [((head[0] - .2, s, head[2]), (-(w + 1.35 * q), s, z + 2.3)) for s in (-1.1, -.9, -.7, .7, .9, 1.1)], .022, 4)]
    pin = E([w + .5, 0, z + 1.55])
    P += [box("BOOM SEAT", "crane", (2.2, .9, 1.5), (w - .3, s * (R + 1.05), z + 1.0), .05) for s in (1, -1)]
    boom(P, pin, a, L, 2 * (R + 1.05), 2.45 * q, 1.35 * q, head, v.hook, v.load, jib=6.5 * q, over=lambda d: over_deck(g, at, t, d), sea=g.main, rest=v.rests)
    parts += [e.moved(_rz(t), (x, y, z0), node="crane") for e in K.boxed(P)]
    moves["crane"] = Move((x, y, z0), (0, 0, 1), "turn", -180, 180, title="Crane, round")


def ring_reach(v, at, R, h, q, L):
    w = R + 1.5
    c = reach(at, (w + .5, h + 1.6), math.radians(v.up), math.radians(v.turn), L, w + 4.2 * q, 6.5 * q)
    return (*c[:4], max(c[4], h + 16.0 * q))
