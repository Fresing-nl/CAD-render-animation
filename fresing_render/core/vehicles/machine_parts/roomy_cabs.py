"""The large closed cab of a loader (task 0891f, round 2): between the two arms, a round steel hoop on each side, glass between them all round, the whole front
a door that turns to the left, a thin roof that reaches back over the hood. Places: ``roomy_arms.geo``; read from the same drawing."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, m3, math, pick, prism, rounded, tube
from ..kit import SIDE, TOP, Door, Model, rbox, solid
from ._kit import Mount, Place, plate
from ._skin import pressed, true
from .roomy_arms import Y, geo
from .roomy_bodies import sill
from .skid_cabs import CLOSED, inside

W = .464                                                              # half as wide
HOOP = [(-.250, .660, 0), (-.302, 1.113, 1.5), (-.462, 1.892, .215), (-.870, 1.975, 1.6), (-1.250, 1.985, 1.5), (-1.462, 1.965, .250), (-1.561, .955, .025)]      # from the side; the first two follow the sill
WIN = [(-.430, 1.065, .060), (-.583, 1.868, .165), (-.880, 1.908, 1.5), (-1.250, 1.917, 1.2), (-1.398, 1.902, .170), (-1.440, 1.330, .070), (-1.270, 1.250, .30)]
ROOF = [(-.338, 1.906, .012), (-.560, 1.944, .8), (-.868, 1.988, 1.5), (-1.224, 1.999, 2.0), (-1.796, 1.990, .036), (-1.829, 1.950, .030), (-1.815, 1.880, .016), (-1.485, 1.836, .05), (-1.440, 1.950, .05), (-.900, 1.962, .8), (-.560, 1.912, .3), (-.452, 1.752, .02), (-.425, 1.752, .01)]
SCREEN = ((-.285, .985), (-.4366, 1.738))                              # the windscreen's lower and upper edge


def shape(v, g, P, lift=False):
    """An outline on this machine; its lower front corner follows the sill."""
    P = np.array(P, float)
    if lift:
        s = sill(v, g.k)
        P[0, 1] = s[0][1]
        P[0, 0] = float(np.interp(P[0, 1], [.660, 1.113], [-.250, -.302]))
    return g.M(P), P[:, 2] * g.k


def hoop(v, g):
    C, R = shape(v, g, HOOP, True)
    C = np.concatenate([C, g.M([sill(v, g.k)[1]])])
    return rounded(C, [*R, .2 * g.k], pick(9, 3, 1))


def sides(m, v, g):
    """A hoop on each side round its glass, and below that a pressed field in the machine's colour."""
    k, w = g.k, W * g.y / Y
    o = K.grown(hoop(v, g), -.004)
    n = pick(9, 3, 1)
    win = rounded(*shape(v, g, WIN), n)
    for s in BOTH:
        e = (0, .012 * k) if s > 0 else (.012 * k, 0)
        M = X.cushion(o, 0, SIDE, *sorted((s * (w - .055 * k), s * w)), e, 1, pick(4, 1, 1)) - prism(cross(win), SIDE, -2, 2)
        m.parts.append(solid("CAB HOOP", "blackpaint", M, 32))
        F = np.stack([[-s, 0, 0], [0, 0, 1.0], [0, s, 0]], 1).astype(float)
        m.parts += X.pane("SIDE", K._ccw(win * [-1, 1]) if s > 0 else win, (F, np.array([0, s * (w - .010), 0])))
        if X.near():
            c = np.array(sill(v, k))
            P = g.M([(-.640, float(np.interp(.640, -c[:, 0], c[:, 1])) + .055), (-1.300, c[1][1] + .040), (-1.480, c[1][1] + .040), (-1.455, 1.225), (-1.290, 1.150), (-.820, 1.020)])
            m.parts.append(pressed("CAB PANEL", "body", P, [.05 * k, .1 * k, .03 * k, .05 * k, .2 * k, .10 * k], SIDE, *sorted((s * (w - .002), s * (w + .006))), (0, .005) if s > 0 else (.005, 0), pick(6, 2, 1), pick(3, 1, 1)))


def door(m, v, g):
    """The door: the whole front before the two hoops, a frame round one large pane, on two hinges at its left edge, a handle on the right, the wiper from above."""
    k, w = g.k, W * g.y / Y - .010
    a, b = np.array([g.S(SCREEN[0])[0], 0, g.S(SCREEN[0])[1]]), np.array([g.S(SCREEN[1])[0], 0, g.S(SCREEN[1])[1]])
    u = (b - a) / np.linalg.norm(b - a)
    R = np.stack([[0, 1.0, 0], u, np.cross([0, 1.0, 0], u)], 1)
    long = float(np.linalg.norm(b - a))
    dn = (sill(v, k)[0][1] * k + .012 - a[2]) / u[2]                  # its lower edge, along the plane
    at = a + R[:, 2] * .004
    n, f = pick(9, 3, 1), .052 * k
    glass = rounded([(-w + f + .04 * k, dn + .19 * k), (w - f - .04 * k, dn + .19 * k), (w - f, dn + .30 * k), (w - f, long - f), (-w + f, long - f), (-w + f, dn + .30 * k)], [.05 * k, .05 * k, .08 * k, .07 * k, .07 * k, .08 * k], n)
    ps = [X.slab("CAB DOOR", "blackpaint", rounded([(-w, dn), (w, dn), (w, long), (-w, long)], [.05 * k, .05 * k, .09 * k, .09 * k], n), K.FLAT, 0, .034, pick(.010, 0, 0), seg=pick(3, 1, 1), holes=[glass])]
    ps += X.pane("DOOR", glass, K.plane((0, 0, .026), (1, 0, 0), (0, 1, 0)))
    if X.near():
        c, e = np.array([0, long - .030 * k, .042]), np.array([.20 * k, long * .50, .044])
        ps += few(tube("WIPER", "blackpaint", [c, e], .0055, 7), tube("WIPER", "blackpaint", [c + [.02, 0, 0], e + [.02, 0, 0]], .004, 6), tube("WIPER", "seal", [e + [.03, .22 * k, -.006], e + [-.01, -.24 * k, -.006]], .006, 6))
        ps.append(rbox("WIPER MOTOR", "plastic", (.10 * k, .040 * k, .020), (0, long - .028 * k, .038), .006, 1 if K.close() else 0))
        ps.append(X.slab("DOOR HANDLE", "plastic", rounded([(-.020 * k, -.075 * k), (.020 * k, -.075 * k), (.020 * k, .075 * k), (-.020 * k, .075 * k)], .018 * k, pick(6, 2, 1)), K.FLAT, .030, .058, pick(.007, 0, 0), seg=pick(3, 1, 1)).moved(t=(-w + .028 * k, long * .34, 0)))
        for z in (.12 * k, long - .16 * k):
            ps.append(tube("HINGE", "blackpaint", [(w + .002, z - .05 * k, .026), (w + .002, z + .05 * k, .026)], .012 * k, pick(14, 6, 4)))
        t = X.bold("FR", .080 * k)                                    # the badge below the glass
        if t:
            mid = min(p.V[:, 0].min() for p in t) + max(p.V[:, 0].max() for p in t)
            for p in t:
                p.mat = "white"
            ps += [p.moved(t=(-mid / 2, dn + .065 * k, .0348)) for p in t]
    foot = at + R @ np.array([0, dn, .034])
    hinge = np.array([foot[0], w + .004, foot[2]])                    # before its foot: hung further back the foot would swing into the arm
    t = math.radians(75.0 if v.doors == "open" else 0.0)
    Q = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1.0]])
    for p in X.flat(ps):
        p = p.moved(R, at)
        if t:
            p = p.moved(Q, hinge - Q @ hinge)
        p.node = "door_fl"
        m.parts.append(p)
    m.doors["door_fl"] = Door(tuple(float(c) for c in hinge), "z", 75.0)
    if X.near():                                                      # rails to pull oneself in by, inside the hoops, seen through the glass
        for s in BOTH:
            P = [at + R @ np.array([s * (w - .036 * k), d, h]) for d, h in ((.16 * k, -.045), (.17 * k, -.085), (.52 * k, -.085), (.53 * k, -.045))]
            m.parts += few(tube("GRAB RAIL", "blackpaint", K.through(P, .02), .010, 9))


def back(m, v, g):
    """Closed up to the hood, a pane above it."""
    k, w = g.k, W * g.y / Y - .004
    n, f = pick(9, 3, 1), .058 * k
    P0, P1 = g.S((-1.535, .960)), g.S((-1.470, 1.930))
    d = np.array([P1[0] - P0[0], 0, P1[1] - P0[1]])
    L = float(np.linalg.norm(d))
    u = d / L
    B = np.stack([[0, -1.0, 0], u, np.cross([0, -1.0, 0], u)], 1)
    at = np.array([P0[0] + .010 * k, 0, P0[1]])
    z = .640 * k
    hole = rounded([(-w + f, z), (w - f, z), (w - f, L - .10 * k), (-w + f, L - .10 * k)], .045 * k, n)
    m.parts.append(X.slab("CAB BACK", "blackpaint", rounded([(-w, 0), (w, 0), (w, L), (-w, L)], [0, 0, .1 * k, .1 * k], n), K.FLAT, -.026, .004, pick(.004, 0, 0), seg=1, holes=[hole]).moved(B, at))
    m.parts += [p.moved(B, at + B[:, 2] * .003) for p in X.pane("REAR", hole, K.plane((0, 0, 0), (1, 0, 0), (0, 1, 0)))]
    if X.near():
        m.parts.append(X.slab("HEADLINER", "headliner", g.M([(-.62, 1.895), (-1.40, 1.915), (-1.40, 1.930), (-.62, 1.912)]), SIDE, -w + .05 * k, w - .05 * k, 0))


def roof(m, v, g):
    """Thin, in the machine's colour, round at its rim, a dark window in it; it reaches over the windscreen and far back over the hood."""
    k, q = g.k, g.y / Y
    y1 = (W + .006) * q
    y0 = -y1
    C, R = shape(v, g, ROOF)
    if K.light():
        m.parts.append(X.slab("ROOF", "body", g.M([(-.34, 1.90), (-.56, 1.95), (-1.2, 1.999), (-1.82, 1.99), (-1.82, 1.88), (-1.48, 1.84), (-1.44, 1.95), (-.90, 1.96), (-.45, 1.75)]), SIDE, y0, y1, 0))
    e = .030 * k
    M = X.cushion(C, R, SIDE, y0, y1, e, pick(8, 3, 1), pick(6, 2, 1))
    xa, xb = C[:, 0].min(), C[:, 0].max()
    r = .085 * k
    M = M ^ prism(cross(rounded([(xa, y0), (xb, y0 + .035 * k), (xb, y1 - .035 * k), (xa, y1)], [r, r * .7, r * .7, r], pick(9, 3, 1))), TOP, 0, 4)
    if not K.light():
        m.parts.append(true(solid("ROOF", "body", M, 32), X.Curve(C, R, SIDE, y0, y1, e)))
    top = K._ccw(rounded(C, R, 24))
    up = lambda x: float(max(z for a, b in zip(top, np.roll(top, -1, 0)) for z in [np.interp(x, sorted((a[0], b[0])), [a[1], b[1]] if a[0] <= b[0] else [b[1], a[1]])] if min(a[0], b[0]) - 1e-9 <= x <= max(a[0], b[0]) + 1e-9))      # noqa: E731
    if X.near():
        x, y = g.S((-1.70, 0))[0], y0 + .07 * k
        m.parts += X.flat([tube("AERIAL", "blackpaint", [(x, y, up(x) - .004), (x, y, up(x) + .03), (x - .05, y, up(x) + .26)], [.011, .007, .0025], pick(8, 4, 4))])       # near too: it is the highest point
        x0, x1, ya, yb = g.S((-1.10, 0))[0], g.S((-.500, 0))[0], y0 + .085 * k, y1 - .085 * k
        for mat, d, a, c in (("seal", 0, -.004, .003), ("gloss", .014, .001, .0045)):
            xs = np.linspace(x0 - .05, x1 + .05, pick(14, 5, 2))
            o = [(x, up(x) + a) for x in xs] + [(x, up(x) + c) for x in xs[::-1]]
            m.parts.append(solid("ROOF WINDOW", mat, prism(cross(o), SIDE, ya, yb) ^ prism(cross(rounded([(x0 + d, ya + d), (x1 - d, ya + d + .02 * k), (x1 - d, yb - d - .02 * k), (x0 + d, yb - d)], .045 * k, pick(6, 2, 1))), TOP, 0, 4), 32))
        xs = np.linspace(g.S((-1.74, 0))[0], g.S((-1.18, 0))[0], pick(10, 4, 2))      # two ribs behind it
        for y in (y0 + .20 * k, (y0 + y1) / 2, y1 - .20 * k):
            o = [(x, up(x) - .004) for x in xs] + [(x, up(x) + .009) for x in xs[::-1]]
            m.parts.append(solid("ROOF RIB", "body", prism(cross(o), SIDE, y - .030 * k, y + .030 * k) ^ prism(cross(rounded([(xs[0], y - .03 * k), (xs[-1], y - .03 * k), (xs[-1], y + .03 * k), (xs[0], y + .03 * k)], .028 * k, pick(6, 2, 1))), TOP, 0, 4), 32))
    for s, y in ((1, y1 - .115 * k), (-1, y0 + .115 * k)):
        d = "L" if s > 0 else "R"
        with X.level("light" if K.light() else "near" if not K.close() else "close"):
            x, z = g.S((-.345, 1.835))
            K.work_lamp(m, f"work_front.{d}", (x + .040 * k, y, z), (1, 0, -.22), (.120 * k, .100 * k, .050), bow=False)
        with X.level("close" if K.close() else "light"):
            x, z = g.S((-1.795, 1.822))
            K.work_lamp(m, f"work_rear.{d}", (x - .030 * k, y, z), (-1, 0, -.30), (.110 * k, .085 * k, .050), bow=False)
        if X.near():
            x, z = g.S((-.375, 1.835))
            m.parts.append(rbox("LAMP FOOT", "blackpaint", (.070 * k, .050 * k, .045 * k), (x - .010 * k, y, z), .006, 1 if K.close() else 0))
            x, z = g.S((-1.780, 1.862))
            m.parts.append(rbox("LAMP FOOT", "blackpaint", (.030 * k, .040 * k, .050 * k), (x, y, z), 0, 0))


@drawn
def cab(v):
    m, g = Model([]), geo(v)
    k, q = g.k, g.y / Y
    sides(m, v, g)
    door(m, v, g)
    back(m, v, g)
    roof(m, v, g)
    x0, x1 = g.S((-1.480, 0))[0], g.S((-.290, 0))[0]
    z0, zr = .70 * k, 1.90 * k
    F = lambda z: float(np.interp(z, [.66 * k, 1.8 * k], [g.S((-.290, 0))[0], g.S((-.470, 0))[0]]))      # noqa: E731
    c = SimpleNamespace(k=CLOSED, x0=x0, x1=x1, w=W * q - .030 * k, z0=z0, zf=v.floor, zr=zr, front=F, back=lambda z: x0 + .02)
    if K.light():
        m.parts.append(rbox("SEAT", "vinyl", (.14, .46, .80), ((x0 + x1) / 2 - .18, 0, v.floor + .62), 0, 0))
    else:
        inside(m, c, v)
    a, b = g.S((-1.82, 0))[0], g.S((-.36, 0))[0]
    m.far = [rbox("ROOF", "body", (b - a, 2 * W * q, .07), ((a + b) / 2, 0, 1.955 * k), 0, 0), *[plate("CAB HOOP", "blackpaint", g.M([(-.25, .70), (-.30, 1.08), (-1.44, 1.30), (-1.543, .955)]), SIDE, *sorted((e, e + .02)), 0) for e in (-W * q, W * q - .02)]]
    return m


def mounts(v):
    g = geo(v)
    k, q = g.k, g.y / Y
    f, r = g.S((-1.12, 1.997)), g.S((-1.62, 1.992))
    return {"roof_front": Mount((f[0], 0.0, f[1]), (0, 0, 1), .25 * q), "roof_rear": Mount((r[0], 0.0, r[1]), (0, 0, 1), .25 * q), "post_l": Mount((g.S((-1.49, 0))[0], W * q, 1.45 * k), (0, 1, 0), .10)}


MODULES = (Place("roomy_cab", "Closed: glass all round, the door in front", cab, weight=1, asks=("floor", "top", "seat", "room", "deck", "nose", "doors", "arm", "arm_wide", "run", "wheelbase", "tyre_r"), mounts=mounts, gives=("roof", "door", "door_front")),)
