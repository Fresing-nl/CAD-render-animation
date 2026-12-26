"""Buffers and a screw coupling (task 0905b): what nearly every wagon and locomotive in Europe ends in. x = 0 the buffers' faces, ``v.reach`` behind them the headstock; z from the rail."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, rounded, tube
from ..train_frame import End
from ._look import LIMITS, Look, detail

APART = .875                                    # from the middle to a buffer's


def screw(v):
    with detail(v):
        return _screw(v)


def _screw(v):
    s, z, X = Look(v, LIMITS["end"]), v.end_z, -v.reach
    n = v.pick(28, 14, 6)
    if not v.near:
        s.box("BUFFER HEAD", "castiron", (-.035, 0), (APART - .225, APART + .225), (z - .17, z + .17), 0, 0, both=True)
        s.both(tube("BUFFER", "chassis", [(X, APART, z), (-.03, APART, z)], .09, 5))
        s.box("DRAW HOOK", "castiron", (X, X + .30), (-.03, .03), (z - .06, z + .06), 0, 0)
        return s.ready()
    buffer(s, v, z, X, n)
    hook(s, v, z, X)
    pipes(s, v, z, X)
    return s.ready()


def buffer(s, v, z, X, n):
    """A flange with four bolts, the casing, the plunger, a head bent a little forward with rounded corners and a greased face."""
    w, h, c = .225, .170, .055
    # the head: a plate bulged towards the other one, thinner to its edges
    m = v.pick(9, 5, 3)
    ring = rounded([(-w, -h), (w, -h), (w, h), (-w, h)], c, v.pick(5, 3, 2))
    face = lambda y, u: -.026 * ((y / w) ** 2 * .8 + (u / h) ** 2 * .2)                                                # noqa: E731
    fr = [np.array([(face(y * k, u * k), APART + y * k, z + u * k) for y, u in ring]) for k in np.linspace(.12, 1, m)]
    rim = [np.array([(face(y, u) - d, APART + y * q, z + u * q) for y, u in ring]) for d, q in ((.006, 1.006), (.020, 1.006), (.026, 1.0))]
    back = [np.array([(-.052 - .010 * (1 - k), APART + y * k, z + u * k) for y, u in ring]) for k in (.92, .30)]
    s.both(M.loft("BUFFER HEAD", "castiron", [*fr, *rim, *back]))
    if v.near:                                                    # the greased patch in the middle, shiny from rubbing
        spot = [np.array([(face(y * k, u * k) + .0012, APART + y * k, z + u * k) for y, u in rounded([(-w * .55, -h * .60), (w * .60, -h * .52), (w * .52, h * .62), (-w * .60, h * .50)], .07, v.pick(5, 3, 2))]) for k in np.linspace(.10, 1, v.pick(6, 3, 2))]
        s.both(M.loft("BUFFER GREASE", "greased", spot))
    prof = [(0, -.05), (.070, -.05), (.082, -.075), (.082, -.27), (0, -.27)]
    s.both(M.turned("BUFFER PLUNGER", "castiron", prof[::-1], n).moved(_x(), (0, APART, z)))
    case = [(0, X), (.128, X), (.128, X + .06), (.118, X + .075), (.112, -.275), (.120, -.262), (.120, -.238), (.112, -.228), (.086, -.228), (.086, -.27), (0, -.27)]
    s.both(M.turned("BUFFER CASE", "chassis", case, n).moved(_x(), (0, APART, z)))
    for k in range(4 if v.close else 0):                         # ribs from the flange to the casing
        a = math.radians(45 + 90 * k)
        s.both(M.slab("BUFFER RIB", "chassis", [(X + .02, .105), (X + .20, .105), (X + .03, .19), (X + .02, .19)], SIDE, -.007, .007, .002, seg=1).moved(np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]), (0, APART, z)))
    fl = rounded([(APART - .205, z - .19), (APART + .205, z - .19), (APART + .205, z + .19), (APART - .205, z + .19)], .045, 4)
    s.both(M.slab("BUFFER FLANGE", "chassis", fl, FRONT, X - .004, X + .026, .005))
    for y in (-.160, .160):
        for q in (-.145, .145):
            s.close(M.bolt((X + .026, APART + y, z + q), (1, 0, 0), .024), both=True)


def _x():
    """y laid along +x: a turned part that looks forward."""
    return np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])


def hook(s, v, z, X):
    """The draw hook, its shackle, the screw with its weighted handle, the link that hangs down."""
    h = [(X - .02, z + .042), (X + .150, z + .042), (X + .185, z + .062), (X + .205, z + .098), (X + .240, z + .120), (X + .285, z + .112), (X + .312, z + .070), (X + .315, z + .010), (X + .292, z - .058), (X + .240, z - .095), (X + .170, z - .095),
         (X + .110, z - .060), (X - .02, z - .042)]
    throat = M.arc(X + .238, z + .040, .034, 0, 360, 24)[:-1]
    slot = [(X + .206, z + .045), (X + .272, z + .045), (X + .262, z + .20), (X + .236, z + .20), (X + .216, z + .095)]
    f = M.less(M.ext(M.soft(h, .022), SIDE, -.029, .029, .013), M.ext(throat, SIDE, -.1, .1, .0), .012)
    f = M.less(f, M.ext(M.soft(slot, .010), SIDE, -.1, .1, .0), .010)
    f = M.less(f, M.rod((X + .150, -.1, z - .040), (X + .150, .1, z - .040), .024, 0), .004)
    s.put(M.cast("DRAW HOOK", "castiron", f, .0085) if v.close else M.slab("DRAW HOOK", "castiron", h, SIDE, -.029, .029, .006, seg=1))
    if v.close:
        s.put(M.slab("HOOK PLATE", "castiron", rounded([(-.105, z - .085), (.105, z - .085), (.105, z + .085), (-.105, z + .085)], .025, 4), FRONT, X, X + .018, .004))
    n = v.pick(12, 7, 5)
    ex, ez = X + .150, z - .040                                   # the eye the coupling hangs in
    t1 = np.array([ex + .030, 0, ez - .245])                     # the upper trunnion
    t2 = t1 + [-.018, 0, -.215]                                  # the lower one
    b1 = t2 + [.020, 0, -.235]                                   # the end of the hanging bow
    s.put(tube("COUPLING PIN", "worn", [(ex, -.085, ez), (ex, .085, ez)], .021, n))
    for k in (1, -1):                                             # two links beside the hook down to the screw's nut
        P = [(ex, k * .062, ez + .008), (ex + .012, k * .064, ez - .09), (t1[0], k * .066, t1[2] - .006)]
        s.put(tube("SHACKLE", "castiron", P, .0165, n, spline=2))
        for q in (P[0], P[-1]):
            s.put(tube("SHACKLE EYE", "castiron", [(q[0], q[1] - .016, q[2]), (q[0], q[1] + .016, q[2])], .034, n + 2))
    for t in (t1, t2):
        s.put(tube("SCREW NUT", "castiron", [(t[0], -.100, t[2]), (t[0], .100, t[2])], .023, n), tube("SCREW NUT", "castiron", [(t[0], -.036, t[2]), (t[0], .036, t[2])], .038, n + 2))
    d = (t2 - t1) / np.linalg.norm(t2 - t1)
    a, b = t1 - d * .050, t2 + d * .055
    s.put(tube("COUPLING SCREW", "greased", [a, b], .0185, n))
    if v.close:                                                   # its thread
        s.put(*[tube("SCREW THREAD", "greased", [a + d * q, a + d * (q + .0045)], .0215, 10) for q in np.arange(.012, np.linalg.norm(b - a) - .01, .0105)])
    m = (t1 + t2) / 2                                             # the handle with its weight, tipped over
    s.put(tube("SCREW HANDLE", "castiron", [m, m + [.040, .060, -.045], m + [.055, .150, -.105]], .0095, n, spline=3))
    s.put(M.cast("HANDLE WEIGHT", "castiron", M.ball_box(m + [.020, .135, -.150], m + [.092, .195, -.085], .026), .012) if v.close else tube("HANDLE WEIGHT", "castiron", [m + [.055, .14, -.10], m + [.057, .18, -.14]], .03, 7))
    s.put(tube("COUPLING COLLAR", "castiron", [m - d * .02, m + d * .02], .032, n))
    w = .066                                                      # the bow at the end
    bow = [(t2[0], w, t2[2]), (t2[0] + .008, w, t2[2] - .10), (b1[0] - .002, w * .96, b1[2] + .055), (b1[0], w * .55, b1[2] + .008), (b1[0], 0, b1[2]), (b1[0], -w * .55, b1[2] + .008), (b1[0] - .002, -w * .96, b1[2] + .055), (t2[0] + .008, -w, t2[2] - .10), (t2[0], -w, t2[2])]
    s.put(tube("COUPLING BOW", "castiron", bow, .0175, n, spline=v.pick(5, 3, 0)))
    for k in (1, -1):
        s.put(tube("SHACKLE EYE", "castiron", [(t2[0], k * w - .016, t2[2]), (t2[0], k * w + .016, t2[2])], .034, n + 2))


def pipes(s, v, z, X):
    """The brake's main pipe: on each side a tap with a red handle on a bent pipe, the hose that hangs in a bow, its coupling head hung up on a blind bracket."""
    for k in (1, -1):
        pipe(s, v, k, k * .315, z - .175, X, "tap_red")


def pipe(s, v, k, y, q, X, colour, name="BRAKE"):
    """One of them. ``k`` = the side its hose swings to, ``y``, ``q`` = where it comes out of the headstock at ``X``."""
    n = v.pick(12, 7, 4)
    if v.near:
        s.put(tube("BRAKE PIPE END", "chassis", [(X - .02, y, q + .045), (X + .060, y, q + .045), (X + .098, y, q + .020)], .0205, n, spline=3))
        c = np.array([X + .112, y, q + .002])
        s.put(M.cast("BRAKE TAP", "castiron", M.join(M.ball_box(c - [.034, .030, .036], c + [.034, .030, .036], .022), M.rod(c + [0, 0, .02], c + [0, 0, .062], .016, .003), .012), .010) if v.close else tube("BRAKE TAP", "castiron", [c - [0, 0, .04], c + [0, 0, .05]], .035, 7))
        s.put(tube("TAP HANDLE", colour, [c + [0, 0, .062], c + [.020, k * .028, .075], c + [.040, k * .090, .092], c + [.046, k * .130, .094]], .0088, n, spline=2))
        s.close(tube("TAP HANDLE", colour, [c + [.044, k * .118, .093], c + [.050, k * .152, .095]], .0145, 10))
        e = c + [.040, 0, -.030]
        x1, zz = e[0], e[2]
        P = [e, (x1 + .055, y, zz - .055), (x1 + .080, y + k * .010, zz - .185), (x1 + .055, y + k * .045, zz - .320), (x1 + .010, y + k * .105, zz - .385), (x1 - .030, y + k * .165, zz - .335), (x1 - .050, y + k * .185, zz - .235)]
        s.put(tube("BRAKE HOSE", "hose", P, .0225, n, spline=v.pick(5, 3, 0)))
        for i, j in ((0, 1), (-1, -2)):
            a, b = np.array(P[i], float), np.array(P[j], float)
            t = (b - a) / np.linalg.norm(b - a)
            s.put(tube("HOSE CLAMP", "zinc", [a + t * .012, a + t * .042], .0265, n))
        a = np.array(P[-1], float)
        s.put(M.cast("HOSE COUPLING", "castiron", M.join(M.rod(a + [0, 0, -.012], a + [0, 0, .045], .024, .004), M.join(M.ball_box(a + [-.040, -.030, .035], a + [.020, .030, .095], .018), M.ball_box(a + [-.030, -.016 - .030, .080], a + [.012, .046, .108], .010), .010), .012), .010)
              if v.close else tube("HOSE COUPLING", "castiron", [a, a + [-.01, 0, .10]], .034, 7))
        s.put(M.slab("HOSE BRACKET", "chassis", rounded([(X, a[2] + .040), (a[0] - .020, a[2] + .060), (a[0] - .020, a[2] + .085), (X, a[2] + .120)], .006, 2), SIDE, a[1] - .005, a[1] + .005, .001, seg=1))


MODULES = (
    End("screw", "Buffers and screw coupling", screw, version=2, weight=9, kinds=("rail_loco", "rail_wagon", "rail_coach"), joins=("screw",), heads=.45, mass=.55, asks=("end_z", "reach")),
)
