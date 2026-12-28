"""The machine room of a modern electric or diesel locomotive between its two cabs (task 0905b): smooth sides that roll in under the roof, roof hatches in sections clamped along their
lower edge with a dark gap under them, coolers behind louvres, the frame's side with its sockets and marks, what hangs between the bogies. x = 0 its middle, z from the rail."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, Part, rect, revolve, rounded, tube
from ..trains_plain.locos import ASKS
from ..train_frame import Body, Field, Option
from ._kit import sized
from ._look import LIMITS, Look, drawn

DROP = .31                                      # how far the hatches lie below the cabs' roofs: there the pantographs stand


def section(w, z):
    """Half of the roof hatch's outline, from its clamped edge up to the middle: (y, z)."""
    return [(w - .020, z(3.238)), (w - .030, z(3.262)), (w - .330, z(3.500)), (w - .440, z(3.540)), (0, z(3.550))]


@drawn
def body(v):
    return _body(v)


def _body(v):
    s, L, w = Look(v, LIMITS["body"], 0), v.length / 2, v.wide / 2
    a, b = v.floor - 1.30, v.high - 3.86
    z = lambda q: q + (a * (1 - (q - 1.3) / 2.56) + b * (q - 1.3) / 2.56 if q > 1.3 else a)                        # noqa: E731
    n = v.pick(7, 5, 2)
    # ---- the sides: a sheet rolled in at the top
    r = .055
    roll = [(w - r + r * math.cos(t), z(3.115) + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, n)]
    out = [(w - .010, z(1.345)), (w, z(1.355)), *roll, (w - .09, z(3.170)), (w - .09, z(3.155)), (w - .030, z(3.10)), (w - .022, z(1.345))]
    if v.near:
        wall(s, v, L, w, z, roll)
    else:
        s.both(M.slab("BODY SIDE", "body", out, FRONT, -L, L, 0))
    s.skin = None
    s.box("BODY CORE", "dark", (-L + .02, L - .02), (-w + .030, w - .030), (z(1.30), z(3.14)), 0, 0)
    s.boxes += [((2 * L, v.wide, z(3.2) - z(.95)), (0, 0, (z(3.2) + z(.95)) / 2)), ((2 * L, v.wide - .66, z(3.55) - z(3.2)), (0, 0, (z(3.55) + z(3.2)) / 2))]
    roof(s, v, L, w, z)
    frame(s, v, L, w, a, z)
    under(s, v, a)
    if v.near:                                     # a rain gutter's end, the lashing eyes at the top corners
        for x in (-L + .26, L - .26):
            s.both(M.slab("LIFT MARK", "white", [(x - .06, z(1.40)), (x + .06, z(1.40)), (x, z(1.49))], SIDE, w, w + .0012, 0))
    s.logo += [(k, 0.0, z(2.30), min(3.9, L), 1.08, w + .0025) for k in (1, -1)]
    return s.ready()


COVERS = (-.80, -.655, -.51, .44, .655, .80)       # where the small covers sit along the side, as a share of its half length
GRILLES = (-.60, .60)


def wall(s, v, L, w, z, roll):
    """The painted side: sheets on ribs, each a millimetre in or out between them, a joint every two metres and a half; small covers, or air grilles."""
    plain = v.side == "plain"
    k = 1 if plain else max(3, 2 * round(2 * L / 5.4) + 1)              # an odd number: no joint through the emblem
    cuts = np.linspace(-L, L, k + 1)
    rows = np.linspace(z(1.355), z(3.115), v.pick(10, 5, 2))
    line = [(w - .022, z(1.345)), (w - .010, z(1.345)), *((w, h) for h in rows), *roll[1:], (w - .09, z(3.170)), (w - .09, z(3.155))]
    Y, Z = np.array(line).T
    free = np.isin(Z, rows[1:-1]) * 1.0
    for p, q in zip(cuts[:-1], cuts[1:]):
        p, q = p + .003 * (p > -L), q - .003 * (q < L)
        n = max(2, round((q - p) / v.pick(.155, .42, 1)))
        x = np.r_[p, np.linspace(p + .002, q - .002, n + 1), q]
        X = np.repeat(x[:, None], len(Y), 1)
        ends = np.minimum(np.minimum(x - p, q - x) / .12, 1)[:, None]
        bow = (.0009 * np.cos(2 * np.pi * X / .62) * np.cos(2 * np.pi * (Z - z(1.35)) / .88) + .0007 * np.sin(1.9 * X + 2.3 * Z) + .0006 * np.sin(5.3 * X - 1.7 * Z)) * free * ends
        P = np.stack([X, Y + bow - .010 * ((np.arange(len(x)) == 0) | (np.arange(len(x)) == len(x) - 1))[:, None], np.repeat(Z[None], len(x), 0)], -1).reshape(-1, 3)
        m = len(Y)
        i = (np.arange(len(x) - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
        s.both(M.part("BODY SIDE", "body", P, np.concatenate([np.stack([i, i + m + 1, i + m], 1), np.stack([i, i + 1, i + m + 1], 1)]), 35))
    s.close(M.slab("BODY SIDE BACK", "dark", [(w - .024, z(1.36)), (w - .023, z(1.36)), (w - .023, z(3.10)), (w - .024, z(3.10))], FRONT, -L, L, 0), both=True)
    if plain:
        return
    for t in COVERS:
        cover(s, v, t * L, z(1.60), w, .17 if abs(t) > .6 else .13)
    if v.side == "grilles":
        for t in GRILLES:
            grille(s, v, t * L, z(2.62), w, min(.80, .17 * L), .27)


def cover(s, v, x, h, w, half):
    """A small cover with a dark joint round it, a lock and two hinges."""
    out = lambda e: rect(x - half - e, h - .11 - e, x + half + e, h + .11 + e, .018 + e, v.pick(4, 2, 0))                                                      # noqa: E731
    s.both(M.slab("SIDE COVER GAP", "dark", out(.005), SIDE, w, w + .0022, 0), M.slab("SIDE COVER", "body", out(0), SIDE, w, w + .006, v.pick(.0025, 0, 0), seg=1))
    s.close(revolve("SIDE COVER LOCK", "zinc", [(0, .004), (.009, .004), (.013, .0015), (.014, 0)], 16, "y").moved(t=(x + half - .035, w + .006, h)), both=True)
    s.close(*[M.slab("SIDE COVER HINGE", "body", rect(x - half - .008, h + e - .022, x - half + .014, h + e + .022, .003, 1), SIDE, w, w + .010, .002, seg=1) for e in (-.06, .06)], both=True)


def grille(s, v, x, h, w, a, b):
    """An air inlet in the side: a frame, blades that point down and out, a dark net behind."""
    s.both(M.slab("SIDE GRILLE NET", "dark", rect(x - a, h - b, x + a, h + b, .02, 2), SIDE, w, w + .0025, 0),
           M.slab("SIDE GRILLE FRAME", "body", rect(x - a - .03, h - b - .03, x + a + .03, h + b + .03, .035, v.pick(4, 2, 0)), SIDE, w, w + .016, v.pick(.003, 0, 0), seg=1, holes=[rect(x - a, h - b, x + a, h + b, .012, v.pick(3, 1, 0))]))
    n = v.pick(15, 9, 3)
    for t in np.linspace(h - b, h + b, n + 2)[1:-1]:
        s.both(M.slab("SIDE GRILLE BLADE", "greypaint", [(w + .003, t + .014), (w + .013, t - .010), (w + .0145, t - .008), (w + .0045, t + .016)], FRONT, x - a, x + a, 0))
    for u in (-a / 3, a / 3):
        s.both(M.slab("SIDE GRILLE POST", "body", rect(x + u - .012, h - b, x + u + .012, h + b, 0), SIDE, w + .002, w + .015, 0))


def roof(s, v, L, w, z):
    half = section(w, z)
    top = z(3.550)
    k = max(2, round(2 * L / 3.95))
    cuts = np.linspace(-L + .030, L - .030, k + 1)
    ring = lambda q: rounded([*q, *((-y, h) for y, h in reversed(q[:-1])), (-q[0][0], q[0][1] - .02), (q[0][0], q[0][1] - .02)],
                             [.004, .02, .05, .08, 0, .08, .05, .02, .004, 0, 0], v.pick(5, 3, 1))                                               # noqa: E731
    e = v.pick(.007, .005, 0)
    grills = 1.32
    h1, h2 = np.array(half[1]), np.array(half[2])                # behind a louvre: a pocket in the slope, the edges above and below as elsewhere
    along = (h2 - h1) / np.linalg.norm(h2 - h1)
    deep = np.array([-along[1], along[0]]) * (.055 if along[0] > 0 else -.055)
    deep = deep if deep[1] < 0 else -deep
    p0, p1 = h1 + along * .010, h2 - along * .006
    half7 = [half[0], half[1], tuple(p0), tuple(p0 + deep), tuple(p1 + deep), tuple(p1), half[2], half[3], half[4]]
    pocket = rounded([*half7, *((-y, h) for y, h in reversed(half7[:-1])), (-half[0][0], half[0][1] - .02), (half[0][0], half[0][1] - .02)], [0] * 7 + [.08, 0, .08] + [0] * 9, v.pick(5, 3, 1))
    plain = ring(half)
    for i, (p, q) in enumerate(zip(cuts[:-1], cuts[1:])):
        p, q = p + .009, q - .009
        side = 1 if i == k - 1 else -1 if i == 0 else 0
        if not side or not v.near:
            s.put(M.slab("ROOF HATCH", "roofgrey", plain, FRONT, p, q, e))
            if side:                               # from further off: the louvres as a dark field
                g0, g1 = (q - .14 - grills, q - .14) if side > 0 else (p + .14, p + .14 + grills)
                y0, z0, y1, z1 = half[1][0] - .02, half[1][1] + .025, half[2][0] + .02, half[2][1] - .01
                s.both(slope_plate("ROOF GRILLE", "dark", g0, g1, (y0, z0), (y1, z1), .010, 0))
            continue
        g0, g1 = (q - .14 - grills, q - .14) if side > 0 else (p + .14, p + .14 + grills)
        s.put(M.slab("ROOF HATCH", "roofgrey", plain, FRONT, p, g0, e), M.slab("ROOF HATCH", "roofgrey", plain, FRONT, g1, q, e), M.slab("ROOF HATCH", "roofgrey", pocket, FRONT, g0 - .002, g1 + .002, 0))
        louvre(s, v, half, g0, g1)
    # ---- what clamps them: a flat strip in the gap, a clamp every half foot, its bolt
    s.both(M.slab("ROOF GAP", "dark", [(w - .15, z(3.150)), (w - .115, z(3.150)), (w - .115, z(3.255)), (w - .15, z(3.255))], FRONT, -L + .02, L - .02, 0),
           M.slab("ROOF GUTTER", "chassis", [(w - .13, z(3.158)), (w - .020, z(3.158)), (w - .020, z(3.172)), (w - .13, z(3.172))], FRONT, -L + .02, L - .02, 0))
    if v.near:
        step = v.pick(.37, .37, 1)
        for x in np.arange(-L + .10, L - .05, step):
            s.both(M.slab("ROOF CLAMP", "roofgrey", [(w - .125, z(3.170)), (w - .014, z(3.170)), (w - .014, z(3.186)), (w - .050, z(3.242)), (w - .125, z(3.242))], FRONT, x - .024, x + .024, .002, seg=1))
            s.close(M.bolt((x, w - .032, z(3.214)), (0, .8, .6), .013), both=True)
        # ---- on top: two gratings to walk on, eyes to lift the hatches by, cross seams
        for y in (.62, -.62):
            for p, q in zip(cuts[:-1], cuts[1:]):
                walk(s, v, p + .16, q - .16, y, top - .004)
        for p, q in zip(cuts[:-1], cuts[1:]):
            for x in (p + .13, q - .13):
                for y in (.93, -.93):
                    s.put(tube("LIFTING EYE", "roofgrey", [(x - .035, y, top - .03), (x - .035, y, top + .025), (x, y, top + .052), (x + .035, y, top + .025), (x + .035, y, top - .03)], .009, v.pick(10, 6, 4), spline=v.pick(4, 2, 0)))
        for x in cuts[1:-1]:
            s.put(M.slab("ROOF SEAM", "dark", ring([(y - .012 * (y > 0), h - .014) for y, h in half]), FRONT, x - .010, x + .010, 0))


def slope_plate(name, mat, x0, x1, a, b, thick, r=.002, node="body"):
    """A plate on the slope from ``a`` to ``b`` (both (y, z)), standing ``thick`` out of it."""
    a, b = np.array(a), np.array(b)
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([-t[1], t[0]])
    n = n if n[1] > 0 else -n
    return M.slab(name, mat, [tuple(a), tuple(b), tuple(b + n * thick), tuple(a + n * thick)], FRONT, x0, x1, r, seg=1)


def louvre(s, v, half, x0, x1):
    """A cooler's inlet on the slope: a frame, blades along it, two posts, a coarse net behind."""
    a, b = np.array(half[1]) + [-.010, .015], np.array(half[2]) + [.018, -.012]
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([t[1], -t[0]]) if t[1] > 0 and -t[0] > 0 else np.array([-t[1], t[0]])
    n = n if n[1] > 0 else -n
    H = np.linalg.norm(b - a)
    at = lambda u, h: tuple(a + t * u + n * h)                                                                      # noqa: E731
    for u0, u1 in ((0, .030), (H - .030, H)):
        s.both(M.slab("LOUVRE FRAME", "roofgrey", [at(u0, -.050), at(u1, -.050), at(u1, .008), at(u0, .008)], FRONT, x0 + .002, x1 - .002, .003, seg=1))
    for x in (x0, (2 * x0 + x1) / 3 - .012, (x0 + 2 * x1) / 3 - .012, x1 - .026):
        s.both(M.slab("LOUVRE POST", "roofgrey", [at(0, -.048), at(H, -.048), at(H, .007), at(0, .007)], FRONT, x, x + .026, .003, seg=1))
    k = v.pick(11, 7, 3)
    for u in np.linspace(.030, H - .030, k + 2)[1:-1]:
        s.both(M.slab("LOUVRE BLADE", "greypaint", [at(u - .013, -.034), at(u - .010, -.034), at(u + .014, .002), at(u + .011, .004)], FRONT, x0 + .01, x1 - .01, 0))
    s.close(M.bolt(((x0 + x1) / 2, *at(H + .012, .002)), (0, *n), .010), both=True)


def walk(s, v, x0, x1, y, z):
    """A walkway of raised studs on the roof."""
    s.put(M.slab("ROOF WALK", "blackpaint", rect(x0, y - .14, x1, y + .14, .02, 2), TOP, z, z + .006, .001, seg=1))
    if v.close:
        P = [M.slab("ROOF WALK", "blackpaint", M.arc(0, 0, .009, 0, 360, 6)[:-1], TOP, 0, .005, .0, both=False)]
        xs, ys = np.arange(x0 + .05, x1 - .03, .085), np.arange(y - .105, y + .12, .070)
        s.put(*[P[0].moved(t=(q, h, z + .006)) for i, q in enumerate(xs) for h in ys + (.0175 if i % 2 else -.0175)])


def frame(s, v, L, w, a, z):
    """The frame's side under the skin: a deep channel with a lip, sockets in rings, brackets for the jacks, what is written on it."""
    y, top = w - .014, z(1.345) - .012
    s.both(M.slab("FRAME SIDE", "chassis", [(-L, .95 + a), (L, .95 + a), (L, top), (-L, top)], SIDE, y - .016, y, .003, seg=1))
    s.both(M.slab("FRAME LIP", "chassis", [(-L, .95 + a), (L, .95 + a), (L, .962 + a), (-L, .962 + a)], SIDE, y - .10, y - .010, .002, seg=1))
    s.box("FRAME FLOOR", "dark", (-L, L), (-w + .03, w - .03), (1.215 + a, 1.225 + a), 0, 0)
    if not v.near:
        return
    s.box("FRAME JOINT", "dark", (-L, L), (y - .03, y - .012), (top - .004, top + .018), 0, 0, both=True)
    for x in (-L * .80, -L * .42, L * .42, L * .80):
        s.both(revolve("FRAME SOCKET", "greypaint", [(.0, .004), (.030, .004), (.034, .016), (.050, .016), (.066, .006), (.072, 0), (.072, -.02), (.052, -.05), (0, -.05)], v.pick(32, 16, 8), "y").moved(t=(x, y, 1.145 + a)),
               revolve("FRAME SOCKET CAP", "black", [(0, .030), (.018, .028), (.024, .016), (.024, 0)], v.pick(20, 12, 6), "y").moved(t=(x, y, 1.145 + a)))
    for x in (v.front_x, v.rear_x):                          # where a jack or a crane takes hold: a thick plate with an eye
        s.both(M.slab("JACK PLATE", "chassis", rounded([(x - .19, .925 + a), (x + .19, .925 + a), (x + .13, 1.075 + a), (x - .13, 1.075 + a)], .02, 3), SIDE, y - .002, y + .016, .004,
                      holes=[M.arc(x, .995 + a, .030, 0, 360, 20)[:-1]]))
        for q in (-.11, .11):
            s.close(M.bolt((x + q, y + .016, .975 + a), (0, 1, 0), .018), both=True)
    for x in np.arange(-L + .55, L - .3, 1.45):              # welded ribs under the lip
        s.both(M.slab("FRAME RIB", "chassis", [(y - .10, .962 + a), (y - .016, .962 + a), (y - .016, 1.20 + a), (y - .05, 1.20 + a)], FRONT, x - .005, x + .005, .001, seg=1))
    # ---- written on it
    def put(ps, x, h):
        for sgn in (1, -1):
            R = np.stack([np.array([-sgn, 0, 0.]), np.array([0, 0, 1.]), np.array([0, sgn, 0.])], 1)
            s.put([p.moved(R, (sgn * x, sgn * (y + .0005), h)) for p in ps])
    s.put(*[words.strip("number", .070, 1.0, (sgn * .02 * L, sgn * y, 1.150 + a), (0, sgn, 0), "white", name="FRAME NUMBER") for sgn in (1, -1)])
    for text, share, high in (("18,98 M", -.50, .034), ("9,50 M", -.60, .034), ("88 T", -.70, .034), ("P 88 T", .66, .034)):
        put(M.letters(text, high, "white", weight=.13), share * L, 1.115 + a if high > .05 else 1.135 + a)
    if v.close:                                               # three short lines about power, brakes and wires, as every locomotive has them
        for i, line in enumerate(("25 KV 6400 KW", "R+E 160", "G 100")):
            put(M.letters(line, .022, "white", weight=.15), -.335 * L, 1.185 + a - .036 * i)
                                                              # the brake's table: a frame with lines, small plates beside it
        put([M.slab("SIGN", "white", rect(0, 0, .46, .115, .004, 1), M.TOP, 0, .0008, 0, holes=[rect(.008, .008, .10, .107, 0), *[rect(.108 + .087 * i, .008 + .034 * j, .108 + .087 * i + .080, .008 + .034 * j + .028, 0) for i in range(4) for j in range(3)]])],
            -.19 * L, 1.09 + a)
        for x in (.52, .55, .58, .27, .74):
            put([M.slab("SIGN", "white", rect(0, 0, .055, .075, .003, 1), M.TOP, 0, .0008, 0), M.slab("SIGN", "ink", rect(.012, .034, .043, .040, 0), M.TOP, .0008, .0012, 0), M.slab("SIGN", "ink", rect(.012, .018, .036, .024, 0), M.TOP, .0008, .0012, 0)], x * L, 1.02 + a)
        for x in (-.75, .20, .70):
            put([M.slab("SIGN", "tap_yellow", [(-.03, 0), (.03, 0), (0, -.045)], M.TOP, 0, .0008, 0)], x * L, 1.0 + a)


def under(s, v, a):
    """Between the bogies: the transformer with its ribs, the air's two tanks, pipes along the frame. The boxes at the sides are things of their own (``battery`` …)."""
    m, h = (v.front_x + v.rear_x) / 2, v.low / 2 - .12
    if h < .8:
        return
    q = min(h * .74, 1.9)
    s.box("TRANSFORMER", "greypaint", (m - q, m + q), (-.86, .86), (.40 + a, 1.215 + a), .03, 2)
    if not v.near:
        return
    for x in np.linspace(m - q + .12, m + q - .12, v.pick(13, 7, 2)):
        s.both(M.slab("TRANSFORMER RIB", "greypaint", [(x - .007, .46 + a), (x + .007, .46 + a), (x + .007, 1.18 + a), (x - .007, 1.18 + a)], SIDE, .85, .925, .002, seg=1))
    s.both(M.slab("TRANSFORMER RIM", "greypaint", [(m - q - .02, .56 + a), (m + q + .02, .56 + a), (m + q + .02, .585 + a), (m - q - .02, .585 + a)], SIDE, .80, .935, .003, seg=1))
    # ---- the air tanks, across, at both ends
    for sgn in (1, -1):
        x = m + sgn * (q + (h - q) * .52)
        r = min(.17, (h - q) * .36)
        if r < .08:
            continue
        s.put(revolve("AIR TANK", "blackpaint", [(0, -1.10), (r * .55, -1.085), (r * .9, -1.04), (r, -.98), (r, .98), (r * .9, 1.04), (r * .55, 1.085), (0, 1.10)], v.pick(32, 18, 8), "y").moved(t=(x, 0, .93 + a)))
        for y in (-.70, .70):
            s.put(tube("TANK STRAP", "galv", [(x + (r + .003) * math.cos(t), y, .93 + a + (r + .003) * math.sin(t)) for t in np.linspace(math.radians(-200), math.radians(20), v.pick(18, 9, 5))] , .008, 6),
                  M.slab("TANK BRACKET", "chassis", [(x - r - .03, 1.02 + a), (x + r + .03, 1.02 + a), (x + r + .03, 1.215 + a), (x - r - .03, 1.215 + a)], SIDE, y - .02, y + .02, .003))
        s.close(revolve("TANK DRAIN", "brass", [(0, .05), (.012, .05), (.012, .02), (.020, .02), (.020, 0), (0, 0)], 12, "z").moved(np.diag([1., -1, -1]), (x, .55, .93 + a - r)))
        s.close(M.hose([(x, .55, .93 + a + r * .7), (x + sgn * .10, .75, 1.10 + a), (x + sgn * .22, 1.02, 1.12 + a), (x + sgn * .42, 1.10, 1.10 + a)], .011, mat="hose"))
    # ---- pipes and the cable trunk along both sides, held every metre
    for y, zz, r, mat in ((1.235, 1.13, .013, "galv"), (1.275, 1.13, .010, "copper"), (1.31, 1.13, .013, "galv")):
        s.both(tube("PIPE", mat, [(m - h, y, zz + a), (m + h, y, zz + a)], r, v.pick(10, 6, 4)))
    for x in np.arange(m - h + .15, m + h, .95):
        s.both(M.slab("PIPE CLIP", "zinc", [(1.20, 1.10 + a), (1.34, 1.10 + a), (1.34, 1.115 + a), (1.20, 1.115 + a)], FRONT, x - .015, x + .015, .001, seg=1))


SIDES = Field("side", "Its sides", (Option("covers", "Sheets with small covers"), Option("grilles", "Sheets, covers and air grilles"), Option("plain", "One smooth sheet")))
MODULES = (
    Body("loco_box", "One long box", body, version=3, says=("number", "mark"), weight=6, kinds=("rail_loco",), length=(10.0, 25.0, .01, 18.98), over=4.6, clear=lambda v: v.bed - .1, belly=lambda v: v.bed - .75, waist=lambda v: v.bed + .75, gives=("box",),
         roof=lambda v: ((v.length / 2 - .1, -v.length / 2 + .1),), stand=lambda v: v.top - DROP, mass=lambda v: 2.4 * v.length,
         usual={"body_across": 2.9, "body_bed": 1.3, "body_top": 3.86, "gear": "electric", "head": "loco_cab", "tail": "loco_cab"}, **{**sized(ASKS, fields=(SIDES,)), "close": True}),
)
