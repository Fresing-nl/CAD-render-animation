"""The cab of a loader on steel tracks (task 0891f, round 2): tall, narrow at the foot before its door, one bent windscreen from the arms' towers to the roof, large
panes all round, the roof standing over behind with the air conditioning in it. Places: ``crawler_arms.geo``; read from the same drawing."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, m3, math, pick, prism, rounded, tube
from ..kit import FRONT, SIDE, TOP, Door, Model, rbox, solid
from ._kit import Mount, Place, plate
from ._skin import bent, pressed, true
from .crawler_arms import geo
from .earth_cabs import driver, screen

SHELL = [(-1.375, 1.662, .02), (-1.215, 2.080, .50), (-1.165, 2.500, 1.0), (-1.207, 2.740, .90), (-1.365, 3.060, .45), (-1.490, 3.225, .05), (-2.655, 3.225, .04), (-2.715, 2.700, .30), (-2.585, 2.440, .14), (-2.150, 2.300, .10), (-2.095, 2.220, .06), (-2.095, 1.662, .02)]
DOOR = [(-1.425, 1.700, .03), (-1.285, 2.080, .50), (-1.245, 2.500, 1.0), (-1.287, 2.720, .80), (-1.425, 3.020, .20), (-1.500, 3.170, .08), (-2.030, 3.170, .04), (-2.030, 1.700, .04)]
PANE = [(-1.485, 1.765, .06), (-1.345, 2.100, .50), (-1.302, 2.500, 1.0), (-1.337, 2.705, .70), (-1.465, 2.985, .14), (-1.540, 3.125, .07), (-1.975, 3.125, .05), (-1.975, 1.765, .05)]
BACK = [(-2.125, 2.375, .07), (-2.565, 2.505, .08), (-2.657, 2.720, .25), (-2.620, 3.145, .06), (-2.125, 3.145, .06)]
OVER = [(-1.390, 3.272), (-1.600, 3.320), (-1.900, 3.330), (-2.600, 3.326), (-2.900, 3.312), (-3.020, 3.285)]
UNDER = [(-1.390, 3.190), (-2.645, 3.195), (-2.735, 2.985), (-3.030, 3.010)]
W = .790                                                              # half as wide


def lines(g, P, n=None):
    P = np.array(P)
    return rounded(g.M(P), P[:, 2] * g.k, n or pick(8, 3, 1))


def band(name, mat, C, t0, t1, w, cut, r=0.0):
    """A thin skin along the outline ``C`` between ``t0`` and ``t1`` inside it, ``w`` to each side, only within ``cut``."""
    c = cross(K.grown(C, -t0)) - cross(K.grown(C, -t1))
    return solid(name, mat, prism(c, SIDE, -w, w) ^ cut, 32)


@drawn
def cab(v):
    m, g = Model([]), geo(v)
    k = g.k
    w = W * k
    n = pick(8, 3, 1)
    C = lines(g, SHELL)
    P = np.array(SHELL)
    if not X.near():
        m.parts += [X.slab("CAB GLASS", "pane", C, SIDE, -w + .02, w - .02, 0)]
        for a, b in (((-1.375, 1.67), (-1.19, 2.3)), ((-1.19, 2.3), (-1.40, 3.2)), ((-2.06, 1.67), (-2.06, 3.2)), ((-2.70, 2.7), (-2.655, 3.2))):
            a, b = np.array(g.S(a)), np.array(g.S(b))
            for s in BOTH:
                m.parts.append(X.slab("CAB FRAME", "blackpaint", [(a[0] - .04, a[1]), (a[0] + .04, a[1]), (b[0] + .04, b[1]), (b[0] - .04, b[1])], SIDE, *sorted((s * w, s * (w - .04))), 0))
        m.parts.append(rbox("CAB FOOT", "blackpaint", (.70 * k, 2 * w + .004, .36 * k), (g.S((-1.72, 0))[0], 0, 1.85 * k), 0, 0))
        roof(m, v, g)
        m.far = [rbox("ROOF", "body", (1.6 * k, 2 * w, .12 * k), (g.S((-2.2, 0))[0], 0, 3.26 * k), 0, 0), rbox("CAB GLASS", "pane", (1.0 * k, 2 * w, 1.55 * k), (g.S((-1.75, 0))[0], 0, 2.44 * k), 0, 0)]
        return m
    e = .040 * k
    skin = X.cushion(g.M(P), P[:, 2] * k, SIDE, -w, w, e, n, pick(4, 2, 1))
    curve = X.Curve(g.M(P), P[:, 2] * k, SIDE, -w, w, e)
    hollow = K.grown(C, -.050 * k)
    shell = skin - prism(cross(hollow), SIDE, -w + .050 * k, w - .050 * k)
    door, pane, back = lines(g, DOOR), lines(g, PANE), lines(g, BACK)
    push = lambda o, s: prism(cross(o), SIDE, *sorted((s * (w - .075 * k), s * (w + .1))))      # noqa: E731
    frame = shell - push(K.grown(door, .004), 1) - push(pane, -1)
    for s in BOTH:
        frame = frame - push(back, s)
    # the windscreen: one bent pane from post to post; its opening is cut from the front
    hw, z0, z1 = w - .085 * k, 2.055 * k, 3.085 * k
    see = lambda a: prism(cross(rounded([(-hw + a, z0 + a), (hw - a, z0 + a), (hw - a, z1 - a), (-hw + a, z1 - a)], .07 * k - a, pick(8, 3, 1))), FRONT, g.S((-1.75, 0))[0], g.S((-1.0, 0))[0])      # noqa: E731
    frame = frame - see(0)
    foot = prism(cross(rounded([(-hw, 1.73 * k), (hw, 1.73 * k), (hw, 1.99 * k), (-hw, 1.99 * k)], .05 * k, pick(6, 2, 1))), FRONT, g.S((-1.75, 0))[0], g.S((-1.0, 0))[0])
    frame = frame - foot
    # behind: a pane over the hood
    zb0, zb1 = 2.640 * k, 2.965 * k
    rear = lambda a: prism(cross(rounded([(-hw + a, zb0 + a), (hw - a, zb0 + a), (hw - a, zb1 - a), (-hw + a, zb1 - a)], .06 * k - a, pick(6, 2, 1))), FRONT, g.S((-3.0, 0))[0], g.S((-2.50, 0))[0])      # noqa: E731
    frame = frame - rear(0)
    m.parts.append(true(solid("CAB FRAME", "greypaint", frame, 32), curve))
    wide = hw + .02
    for nm, cut in (("FRONT", see), ("REAR", rear)):
        m.parts += [band(nm + " GLASS", "pane", C, .010 * k, .016 * k, wide, cut(.002)), solid(nm + " FRIT", "frit", (prism(cross(K.grown(C, -.0098 * k)) - cross(K.grown(C, -.0115 * k)), SIDE, -wide, wide) ^ cut(.001)) - cut(.026 * k), 32)]
    m.parts.append(band("FRONT GLASS", "pane", C, .010 * k, .016 * k, wide, foot))
    # panes in the sides, the door
    pl = lambda s: K.plane((0, s * (w - .004), 0), (-s, 0, 0), (0, 0, 1.0))      # noqa: E731
    m.parts += X.pane("SIDE", K._ccw(pane * [1, 1]), pl(-1)) + [p for s in BOTH for p in X.pane("SIDE", K._ccw(back * [-s, 1]), pl(s))]
    leaf = (shell ^ push(K.grown(door, -.004), 1)) - push(pane, 1)
    ps = [true(solid("CAB DOOR", "blackpaint", leaf, 32), curve)] + X.pane("DOOR", K._ccw(pane * [-1, 1]), pl(1))
    x, z = g.S((-1.420, 2.050))
    ps.append(pressed("DOOR HANDLE", "plastic", [(x - .015, z - .09), (x + .025, z - .09), (x + .025, z + .09), (x - .015, z + .09)], .015, SIDE, w - .001, w + .026, (0, .010), pick(5, 2, 1), pick(3, 1, 1)))
    hx = g.S((-2.058, 0))[0]
    if K.close():
        for q in (1.86, 2.45, 2.98):
            m.parts += X.hinge((hx, w, q * k), (0, 0, 1), (0, 1, 0), .10, .012, .036)
    a = math.radians(100.0 if v.doors == "open" else 0.0)
    Q = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
    at = np.array([hx, w, 2.3 * k])
    for p in ps:
        p = p.moved(Q, at - Q @ at) if a else p
        p.node = "door_fl"
        m.parts.append(p)
    m.doors["door_fl"] = Door(tuple(float(c) for c in at), "z", 100.0)
    roof(m, v, g)
    outside(m, g, w, hw)
    inside(m, v, g, w)
    return m


def roof(m, v, g):
    """A cap round at its rim, wider than the cab in front where the lamps hang, with the air conditioning's grille behind."""
    k = g.k
    y = (W + .020) * k
    X_ = lambda x: g.S((x, 0))[0]                                     # noqa: E731
    P, R = [(X_(-3.025), -y + .05 * k), (X_(-2.75), -y), (X_(-1.39), -y), (X_(-1.39), y), (X_(-2.75), y), (X_(-3.025), y - .05 * k)], np.array([.07, .3, .13, .13, .3, .07]) * k
    if K.light():
        m.parts.append(X.slab("ROOF", "body", g.M([(-1.40, 3.195), (-1.40, 3.28), (-1.62, 3.325), (-2.90, 3.315), (-3.02, 3.28), (-3.0, 3.0), (-2.72, 2.985), (-2.69, 3.195)]), SIDE, -y, y, 0))
    else:
        m.parts.append(bent("ROOF", "body", P, R, .100 * k, .035 * k, g.M(UNDER), g.M(OVER), pick(5, 3, 1), pick(4, 3, 1), pick(13, 9, 1)))
    for s in BOTH:
        d = "l" if s > 0 else "r"
        x, z = g.S((-1.405, 3.155))
        for i, yy in enumerate((.90, .56)):
            with X.level("light" if not K.close() else "near" if i else "close"):
                K.work_lamp(m, f"work_front{i + 1}.{d.upper()}", (x + .02 * k, s * yy * k, z), (1, s * .12 * (1 - i), -.22), (.150 * k, .115 * k, .055), bow=False)
        x, z = g.S((-3.015, 3.215))
        with X.level("near" if K.close() else "light"):
            K.work_lamp(m, f"work_rear.{d.upper()}", (x - .035 * k, s * .60 * k, z), (-1, 0, -.25), (.140 * k, .100 * k, .055), bow=False)
        if X.near():
            x, z = g.S((-1.425, 3.225))
            m.parts.append(X.slab("LAMP ARM", "blackpaint", rounded([(x - .05 * k, s * .50 * k), (x + .035 * k, s * .50 * k), (x + .035 * k, s * .97 * k), (x - .05 * k, s * .97 * k)], .012, pick(4, 1, 1)), TOP, z - .008, z + .012, pick(.003, 0, 0), seg=1))
            m.parts.append(rbox("LAMP FOOT", "blackpaint", (.03, .04, .04), (g.S((-3.018, 0))[0], s * .60 * k, 3.215 * k), 0, 0))
    if X.near():
        x = g.S((-3.012, 0))[0]
        for i in range(pick(6, 4, 1)):
            m.parts.append(rbox("ROOF GRILLE", "dark", (.012, .80 * k, .012), (x, 0, (3.070 + .026 * i * (6 / pick(6, 4, 1))) * k), 0, 0))
        m.parts.append(X.slab("ROOF HATCH", "gloss", rounded([(g.S((-1.72, 0))[0], -.40 * k), (g.S((-2.42, 0))[0], -.40 * k), (g.S((-2.42, 0))[0], .40 * k), (g.S((-1.72, 0))[0], .40 * k)], .06 * k, pick(6, 2, 1)), TOP, 3.318 * k, 3.338 * k, pick(.004, 0, 0), seg=1))


def outside(m, g, w, hw):
    k = g.k
    # the wiper stands on its motor below the glass
    F = lambda z: float(np.interp(z, [1.662, 2.08, 2.5, 2.76, 3.11], [-1.375, -1.219, -1.176, -1.205, -1.390]))      # noqa: E731
    at = lambda y, z, out: (g.S((F(z), 0))[0] + out, y * k, z * k)    # noqa: E731
    m.parts += few(X.boss("WIPER HUB", at(.10, 2.07, .012), .022, .022, mat="plastic"), tube("WIPER", "blackpaint", [at(.10, 2.07, .020), at(.03, 2.30, .034), at(-.04, 2.52, .034)], .007, 7), tube("WIPER BLADE", "seal", [at(-.04 + q * .012, 2.52 + q * .30, .014) for q in np.linspace(-1, 1, 7)], .007, 6))
    for s in BOTH:                                                    # mirrors at the front posts, rails beside the doors
        a = np.array([g.S((-1.385, 0))[0], s * (w - .01), 2.98 * k])
        m.parts.append(tube("MIRROR ARM", "blackpaint", K.through([a, a + [.06 * k, s * .10 * k, .02 * k], a + [.10 * k, s * .22 * k, .0], a + [.10 * k, s * .24 * k, -.36 * k]], pick(.02, .06, 1)), .012, pick(10, 5, 3)))
        o = [(-.085 * k, -.15 * k), (.085 * k, -.15 * k), (.085 * k, .15 * k), (-.085 * k, .15 * k)]
        z = K.against(a + [.045 * k, s * .255 * k, -.20 * k], (-1.0, -.32 * s, 0))
        m.parts += [K.laid(pressed("MIRROR", "plastic", o, .035 * k, K.FLAT, -.05 * k, 0, (.024 * k, .004), pick(7, 3, 1), pick(4, 2, 1)), z), K.laid(X.slab("MIRROR GLASS", "mirror", K.grown(rounded(o, .035 * k, pick(6, 2, 1)), -.007), K.FLAT, 0, .001, 0), z)]
        a = [(-2.115, 1.76), (-2.120, 1.80), (-2.120, 2.16), (-2.115, 2.20)]
        P = [(g.S(q)[0], s * (w + (.0 if i in (0, 3) else .055)), g.S(q)[1]) for i, q in enumerate(a)]
        P = [(p[0] + .05 * k, p[1] - (s * .012 if i in (0, 3) else 0), p[2]) for i, p in enumerate(P)]
        m.parts.append(tube("CAB RAIL", "blackpaint", K.through(P, pick(.02, .06, 1)), .014, pick(10, 5, 3)))


def inside(m, v, g, w):
    k = g.k
    x0, x1, z = g.S((-2.07, 0))[0], g.S((-1.42, 0))[0], v.floor
    m.parts.append(X.slab("CAB FLOOR", "rubber", rounded([(x0, -w + .06), (x1, -w + .06), (x1, w - .06), (x0, w - .06)], .03, 2), TOP, z - .012, z + .010, 0))
    m.parts.append(pressed("REAR SHELF", "plastic", g.M([(-2.075, 1.74), (-2.075, 2.33), (-2.12, 2.38), (-2.52, 2.51), (-2.52, 2.47), (-2.13, 2.33)]), .01, SIDE, -w + .07, w - .07, .006, 2, 1))
    x = g.S((-1.900, 0))[0]
    driver(m, x, 0.0, z + .010, lever=True, console=-1, wheel=False, foot=.30, high=.50 * k)
    for s in BOTH:                                                    # the second lever drives the tracks
        if s < 0:
            continue
        zz = z + .51 * k
        m.parts.append(pressed("CONSOLE", "plastic", [(x + .34, zz + .17), (x + .33, zz + .245), (x + .20, zz + .285), (x - .20, zz + .235), (x - .28, zz + .20), (x - .26, zz - .10), (x + .02, zz - .10), (x + .16, zz + .13)], .02, SIDE, .285, .405, .012, pick(4, 1, 1), pick(3, 1, 1)))
        m.parts += few(X.revolve("LEVER BOOT", "rubber", [(0, .062), (.014, .060), (.028, .046), (.037, .030), (.047, .012), (.049, 0), (0, 0)], 16, "z", 50).moved(t=(x + .205, .345, zz + .270)), tube("LEVER", "plastic", [(x + .21, .345, zz + .27), (x + .222, .345, zz + .40), (x + .232, .345, zz + .47)], [.010, .020, .012], 12))
    xs, zs = g.S((-1.360, 2.36))
    screen(m, (xs - .04, -w + .19 * k, zs), (-1, .55, .08))
    m.parts.append(tube("SCREEN ARM", "blackpaint", [(xs, -w + .15 * k, zs), (xs + .03, -w + .05 * k, zs + .01)], .013, pick(8, 4, 3)))
    m.parts.append(X.slab("ROOF LINING", "headliner", g.M([(-1.55, 3.135), (-2.60, 3.135), (-2.60, 3.155), (-1.55, 3.155)]), SIDE, -w + .06 * k, w - .06 * k, 0))


def mounts(v):
    g = geo(v)
    k = g.k
    a, b = g.S((-1.60, 3.319)), g.S((-2.60, 3.320))
    return {"roof_front": Mount((a[0], 0.0, a[1]), (0, 0, 1), .50 * k), "roof_rear": Mount((b[0], 0.0, b[1]), (0, 0, 1), .50 * k), "post_l": Mount((g.S((-2.115, 0))[0], W * k, 2.62 * k), (0, 1, 0), .10)}


MODULES = (Place("crawler_cab", "Closed", cab, weight=1, asks=("floor", "top", "seat", "room", "deck", "nose", "doors", "arm", "arm_wide"), mounts=mounts, gives=("roof", "door")),)
