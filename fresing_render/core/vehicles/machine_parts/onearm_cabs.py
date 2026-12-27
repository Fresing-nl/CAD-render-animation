"""The cab of a loader with one arm (task 0891f, round 2): one gets in from the left through a door as large as the whole side, the arm goes by on the right. A round
steel hoop on each side, glass between them all round, a thin roof that reaches back over the hood. Places: ``onearm_arms.geo``; read from the same drawing."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, m3, math, pick, prism, rounded, tube
from ..kit import SIDE, TOP, Door, Model, rbox, solid
from ._kit import Mount, Place, plate
from ._skin import pressed, true
from .onearm_arms import Y, geo
from .onearm_bodies import sill
from .skid_cabs import CLOSED, inside

Y0, Y1 = -.190, .596                                                  # the cab's right and left side
HOOP = [(-.250, .660, 0), (-.302, 1.113, 1.5), (-.462, 1.892, .215), (-.870, 1.975, 1.6), (-1.250, 1.985, 1.5), (-1.462, 1.965, .250), (-1.561, .955, .025)]      # from the side; the first two follow the sill
WIN = [(-.430, 1.065, .060), (-.583, 1.868, .165), (-.880, 1.908, 1.5), (-1.250, 1.917, 1.2), (-1.398, 1.902, .170), (-1.440, 1.330, .070), (-1.270, 1.250, .30)]
ROOF = [(-.338, 1.906, .012), (-.560, 1.944, .8), (-.868, 1.988, 1.5), (-1.224, 1.999, 2.0), (-1.796, 1.990, .036), (-1.829, 1.950, .030), (-1.815, 1.880, .016), (-1.485, 1.836, .05), (-1.440, 1.950, .05), (-.900, 1.962, .8), (-.560, 1.912, .3), (-.452, 1.752, .02), (-.425, 1.752, .01)]
SCREEN = ((-.285, .985), (-.449, 1.800))                              # the windscreen's lower and upper edge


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


def door(m, v, g):
    """The door: the whole left side, on two hinges at its rear edge; a frame pressed round the glass, a handle in a cup below it."""
    k, q = g.k, g.y / Y
    y1 = Y1 * q
    o = K.grown(hoop(v, g), -.004)
    w = rounded(*shape(v, g, WIN), pick(9, 3, 1))
    M = X.cushion(o, 0, SIDE, y1 - .030, y1, (.004, .010 * k), 1, pick(4, 1, 1)) - prism(cross(w), SIDE, y1 - 1, y1 + 1)
    ps = [solid("CAB DOOR", "blackpaint", M, 32)]
    ps += X.pane("DOOR", K._ccw(w * [-1, 1]), (np.stack([[-1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]], 1), np.array([0, y1 - .008, 0])))
    if X.near():
        s = np.array(sill(v, k))                                      # a pressed field in the machine's colour below the glass
        P = g.M([(-.640, float(np.interp(.640, -s[:, 0], s[:, 1])) + .055), (-1.300, s[1][1] + .040), (-1.480, s[1][1] + .040), (-1.455, 1.225), (-1.290, 1.150), (-.820, 1.020)])
        ps.append(pressed("DOOR PANEL", "body", P, [.05 * k, .1 * k, .03 * k, .05 * k, .2 * k, .10 * k], SIDE, y1 - .002, y1 + .007, (0, .005), pick(6, 2, 1), pick(3, 1, 1)))
        x, z = g.S((-.435, .965))
        ps.append(X.slab("DOOR HANDLE", "seal", rounded([(x - .075 * k, z - .034 * k), (x + .075 * k, z - .034 * k), (x + .075 * k, z + .034 * k), (x - .075 * k, z + .034 * k)], .033 * k, pick(9, 3, 1)), SIDE, y1 - .001, y1 + .002, 0))
        ps.append(pressed("DOOR HANDLE", "blackpaint", [(x - .060 * k, z - .012 * k), (x + .060 * k, z - .012 * k), (x + .060 * k, z + .016 * k), (x - .060 * k, z + .016 * k)], .012 * k, SIDE, y1, y1 + .018, (0, .006), pick(5, 2, 1), pick(3, 1, 1)))
        for a in (1.065, 1.700):                                      # hinges
            x, z = g.S((-1.561 + .085 * (a - .955) / .85 * .95 - .012, a))
            ps += [tube("HINGE", "blackpaint", [(x, y1 - .006, z - .045 * k), (x, y1 - .006, z + .045 * k)], .014 * k, pick(16, 7, 4)), X.slab("HINGE", "blackpaint", [(x, z - .034 * k), (x + .085 * k, z - .034 * k), (x + .085 * k, z + .034 * k), (x, z + .034 * k)], SIDE, y1 - .004, y1 + .007, pick(.003, 0, 0), seg=1)]
    hx = g.S((-1.556, 0))[0]
    a = math.radians(88.0 if v.doors == "open" else 0.0)
    Q = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
    hinge = np.array([hx, y1 - .006, g.S((0, 1.0))[1]])
    for p in X.flat(ps):
        if a:
            p = p.moved(Q, hinge - Q @ hinge)
        p.node = "door_fl"
        m.parts.append(p)
    m.doors["door_fl"] = Door(tuple(float(c) for c in hinge), "z", 88.0)


def frame(m, v, g):
    """A hoop on each side, the glass and the panel on the right, the front with its windscreen, the rear with its small pane."""
    k, q = g.k, g.y / Y
    y0, y1 = Y0 * q, Y1 * q - .034
    o = K.grown(hoop(v, g), -.010 * k)
    n = pick(9, 3, 1)
    inner = rounded(*shape(v, g, WIN), n)
    big = K.grown(inner, .022 * k)
    if X.near():
        m.parts.append(X.slab("CAB HOOP", "blackpaint", o, SIDE, y1 - .055 * k, y1, pick(.010, 0, 0), seg=pick(2, 1, 1), holes=[big]))
    M = X.cushion(o, 0, SIDE, y0, y0 + .055 * k, (.012 * k, 0), 1, pick(4, 1, 1)) - prism(cross(inner), SIDE, -2, 2)
    m.parts.append(solid("CAB HOOP", "blackpaint", M, 32))
    m.parts += X.pane("SIDE", inner, (np.stack([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]], 1), np.array([0, y0 + .010, 0])))
    # the front: a plane through the windscreen's edges
    a, b = np.array([g.S(SCREEN[0])[0], 0, g.S(SCREEN[0])[1]]), np.array([g.S(SCREEN[1])[0], 0, g.S(SCREEN[1])[1]])
    u = (b - a) / np.linalg.norm(b - a)
    R = np.stack([[0, 1.0, 0], u, np.cross([0, 1.0, 0], u)], 1)
    long = float(np.linalg.norm(b - a))
    zs = sill(v, k)[0][1] * k
    dn = (zs + .004 - a[2]) / u[2]                                    # its lower edge, along the plane
    w0, w1 = y0 + .004, y1 - .002
    at = a - R[:, 2] * .010
    outer = rounded([(w0, dn), (w1, dn), (w1, long + .075 * k), (w0, long + .075 * k)], [.05 * k, .05 * k, .09 * k, .09 * k], n)
    f = .058 * k
    glass = rounded([(w0 + f + .05 * k, .0), (w1 - f - .05 * k, .0), (w1 - f, .16 * k), (w1 - f, long), (w0 + f, long), (w0 + f, .16 * k)], [.03 * k, .03 * k, .10 * k, .07 * k, .07 * k, .10 * k], n)
    m.parts.append(X.slab("CAB FRONT", "blackpaint", outer, K.FLAT, -.030, .006, pick(.010, 0, 0), seg=pick(3, 1, 1), holes=[glass]).moved(R, at))
    m.parts += [p.moved(R, at + R[:, 2] * .004) for p in X.pane("FRONT", glass, K.plane((0, 0, 0), (1, 0, 0), (0, 1, 0)))]
    mid = (w0 + w1) / 2
    if X.near():
        c = at + R @ np.array([mid, .075 * k, .012])                  # the wiper stands in the middle, its motor below the glass
        e = at + R @ np.array([mid + .16 * k, long * .50, .020])
        m.parts += few(tube("WIPER", "blackpaint", [c, e], .0055, 7), tube("WIPER", "blackpaint", [c + R[:, 0] * .02, e + R[:, 0] * .02], .004, 6), tube("WIPER", "seal", [e + R @ np.array([.03, .22 * k, -.004]), e + R @ np.array([-.01, -.24 * k, -.004])], .006, 6))
        m.parts.append(X.boss("WIPER HUB", tuple(c), .018 * k, .020 * k, mat="plastic")[0])
        h = -dn - .09 * k                                              # the badge below the glass
        if h > .10 * k:
            t = X.bold("FR", min(.085 * k, h * .5))
            if t:
                s_ = min(p.V[:, 0].min() for p in t) + max(p.V[:, 0].max() for p in t)
                for p in t:
                    p.mat = "white"
                m.parts += [p.moved(t=(mid - s_ / 2, dn + h * .40, .0068)).moved(R, at) for p in t]
        for s, y in ((1, w1 - .030 * k), (-1, w0 + .030 * k)):        # grab rails inside the hoops, seen through the glass
            P = [at + R @ np.array([y - s * .012 * k, d, h_]) for d, h_ in ((.16 * k, -.030), (.17 * k, -.075), (.52 * k, -.075), (.53 * k, -.030))]
            m.parts += few(tube("GRAB RAIL", "blackpaint", K.through(P, .02), .010, 9))
    # behind: closed up to the hood, a small pane over it
    P0, P1 = g.S((-1.535, .960)), g.S((-1.470, 1.930))
    d = np.array([P1[0] - P0[0], 0, P1[1] - P0[1]])
    L = float(np.linalg.norm(d))
    u = d / L
    B = np.stack([[0, -1.0, 0], u, np.cross([0, -1.0, 0], u)], 1)
    at = np.array([P0[0] + .010 * k, 0, P0[1]])
    z = .640 * k
    hole = rounded([(-w1 + f, z), (-w0 - f, z), (-w0 - f, L - .10 * k), (-w1 + f, L - .10 * k)], .045 * k, n)
    m.parts.append(X.slab("CAB BACK", "blackpaint", rounded([(-w1, 0), (-w0, 0), (-w0, L), (-w1, L)], [0, 0, .1 * k, .1 * k], n), K.FLAT, -.026, .004, pick(.004, 0, 0), seg=1, holes=[hole]).moved(B, at))
    m.parts += [p.moved(B, at + B[:, 2] * .003) for p in X.pane("REAR", hole, K.plane((0, 0, 0), (1, 0, 0), (0, 1, 0)))]
    if X.near():
        m.parts.append(X.slab("HEADLINER", "headliner", g.M([(-.62, 1.895), (-1.40, 1.915), (-1.40, 1.930), (-.62, 1.912)]), SIDE, y0 + .05 * k, y1 - .05 * k, 0))


def roof(m, v, g):
    """Thin, in the machine's colour, round at its rim, a dark window in it; it reaches over the windscreen and far back over the hood."""
    k, q = g.k, g.y / Y
    y0, y1 = (Y0 - .008) * q, (Y1 - .002) * q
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


def mirror(m, v, g):
    """One on the left front post, clear of the door."""
    if not X.near():
        return
    k, q = g.k, g.y / Y
    x, z = g.S((-.372, 1.480))
    y = Y1 * q - .085 * k
    m.parts += [tube("MIRROR ARM", "blackpaint", K.through([(x - .02 * k, y, z), (x + .080 * k, y + .015 * k, z + .010 * k), (x + .110 * k, y + .150 * k, z + .010 * k), (x + .110 * k, y + .200 * k, z - .02 * k)], pick(.02, .06, 1)), .0085 * k, pick(10, 6, 4))]
    w = K.against((x + .095 * k, y + .215 * k, z - .06 * k), (-1, -.30, 0))
    o = [(-.062 * k, -.115 * k), (.062 * k, -.115 * k), (.062 * k, .115 * k), (-.062 * k, .115 * k)]
    m.parts += [K.laid(pressed("MIRROR", "plastic", o, .030 * k, K.FLAT, -.040 * k, 0, (.020 * k, .003), pick(7, 3, 1), pick(5, 2, 1)), w), K.laid(X.slab("MIRROR GLASS", "mirror", K.grown(rounded(o, .030 * k, pick(6, 2, 1)), -.006), K.FLAT, 0, .001, 0), w)]


@drawn
def cab(v):
    m, g = Model([]), geo(v)
    k, q = g.k, g.y / Y
    frame(m, v, g)
    door(m, v, g)
    roof(m, v, g)
    mirror(m, v, g)
    # what is inside is drawn round y = 0 and put into its place
    y = (Y0 + Y1) / 2 * q - .012
    x0, x1 = g.S((-1.480, 0))[0], g.S((-.290, 0))[0]
    z0, zr = .70 * k, 1.90 * k
    F = lambda z: float(np.interp(z, [.66 * k, 1.8 * k], [g.S((-.290, 0))[0], g.S((-.470, 0))[0]]))      # noqa: E731
    c = SimpleNamespace(k=CLOSED, x0=x0, x1=x1, w=(Y1 - Y0) / 2 * q - .030 * k, z0=z0, zf=v.floor, zr=zr, front=F, back=lambda z: x0 + .02)
    n = Model([])
    if K.light():
        n.parts.append(rbox("SEAT", "vinyl", (.14, .46, .80), ((x0 + x1) / 2 - .18, 0, v.floor + .62), 0, 0))
    else:
        inside(n, c, v)
    m.parts += [p.moved(t=(0, y, 0)) for p in n.parts]
    for i, d in n.doors.items():
        m.doors[i] = Door((d.pivot[0], d.pivot[1] + y, d.pivot[2]), d.how, d.far)
    a, b = g.S((-1.82, 0))[0], g.S((-.36, 0))[0]
    m.far = [rbox("ROOF", "body", (b - a, (Y1 - Y0) * q, .07), ((a + b) / 2, (Y0 + Y1) / 2 * q, 1.955 * k), 0, 0), *[plate("CAB HOOP", "blackpaint", g.M([(-.25, .70), (-.30, 1.08), (-1.44, 1.30), (-1.543, .955)]), SIDE, *sorted((e, e + .02)), 0) for e in (Y0 * q, Y1 * q - .02)]]
    return m


def mounts(v):
    g = geo(v)
    k, q = g.k, g.y / Y
    y = (Y0 + Y1) / 2 * q
    f, r = g.S((-1.12, 1.997)), g.S((-1.62, 1.992))
    return {"roof_front": Mount((f[0], y, f[1]), (0, 0, 1), .25 * q), "roof_rear": Mount((r[0], y, r[1]), (0, 0, 1), .25 * q), "post_l": Mount((g.S((-1.49, 0))[0], Y1 * q, 1.45 * k), (0, 1, 0), .10)}


MODULES = (Place("onearm_cab", "Closed: a door on the left", cab, weight=1, asks=("floor", "top", "seat", "room", "deck", "nose", "doors", "arm", "arm_wide", "run", "wheelbase", "tyre_r"), mounts=mounts, gives=("roof", "door")),)
