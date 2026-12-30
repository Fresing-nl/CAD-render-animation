"""What every platform that lifts people has (task 0891d): its railing of tube, a gate, the toe board, the floor, the control box, the lower controls, a harness eye.

All of it is drawn onto a ``_lift.Sheet`` (``m``) inside a ``@drawn(…)`` module; metres, x forward, y left, z up. The numbers come from real sheets and EN 280:
top rail 1.10 m over the floor, a middle rail, a toe board of 0.15 m. Where they are used: ``tasks/0891/PEOPLE-KIT.md``."""
from __future__ import annotations

import math

import numpy as np

from . import _lift as L
from ._lift import FLAT, K, SIDE, TOP, against, bent, bolt, circle, cross, few, laid, rbox, rounded, slab, tube, unit  # noqa: F401


def revolve(name, mat, prof, n=48, axis="y", **kw):
    """``_lift.revolve``, whichever way round the outline is given: its skin always looks outwards."""
    r, w = np.asarray(prof, float).T
    turn_ = float(np.sum(r * np.roll(w, -1) - np.roll(r, -1) * w))
    return L.revolve(name, mat, prof if turn_ > 0 else prof[::-1], n, axis, **kw)


HIGH, MID, TOE = 1.10, .56, .15
R_TOP, R_MID = .0195, .0165


def rail(m, pts, r=R_TOP, mat="body", node="body", bend=.06, sides=None):
    """One bent tube."""
    m.add(tube("RAILING", mat, bent(pts, bend, 6) if bend and len(pts) > 2 else pts, r, sides or (12 if m.close else 7), node))


def railing(m, pts, z0=0.0, posts=(), mat="body", node="body", closed=False, high=HIGH, mid=MID, bend=.07, r=R_TOP, feet=True):
    """A run of railing along ``pts`` [(x, y), …] at floor height ``z0``: the top rail with bent corners, the middle rail, posts at ``posts`` [(x, y), …]
    (none = at every corner and end). ``closed`` = all the way round."""
    P = [tuple(map(float, p)) for p in pts]
    loop = [*P, P[0]] if closed else P
    if closed:                                                         # begins in the middle of a side: every corner is bent
        c = tuple((np.array(P[-1]) + P[0]) / 2)
        loop = [c, *P, c]
    for h, q in ((high, r), (mid, min(r, R_MID))):
        if h:
            rail(m, [(*p, z0 + h) for p in loop], q, mat, node, bend)
    for p in posts or P:
        a = np.asarray(p, float)
        if not posts and bend:                                         # a corner's post stands where the bent rail passes it
            i = P.index(tuple(a))
            if closed or 0 < i < len(P) - 1:
                b, c = np.array(P[i - 1]), np.array(P[(i + 1) % len(P)])
                w = unit(*(b - a)) + unit(*(c - a))
                a = a + w * bend * .29
        m.add(tube("RAILING", mat, [(*a, z0), (*a, z0 + high)], r * .95, 12 if m.close else 7, node))
        if feet and m.close:
            m.add(rbox("RAIL FOOT", mat, (.070, .070, .008), (*a, z0 + .004), .002, 1, node))


def toe(m, pts, z0=0.0, mat="body", node="body", closed=False, high=TOE, t=.004):
    """The toe board along the same line: a thin sheet with its upper edge folded."""
    P = [np.asarray(p, float) for p in pts]
    for a, b in zip(P, [*P[1:], P[0]] if closed else P[1:]):
        u, n = b - a, np.linalg.norm(b - a)
        ang = math.atan2(u[1], u[0])
        R = np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1.0]])
        c = (a + b) / 2
        m.add(rbox("TOE BOARD", mat, (n, t, high), (0, 0, high / 2), .0015, 1, node).moved(R, (*c, z0)))


def tread(m, x0, x1, y0, y1, z, node="body", mat="galv", pitch=.055):
    """A floor of ribbed sheet, its top at ``z``: the sheet and, near, its raised lines."""
    m.add(rbox("FLOOR", mat, (x1 - x0, y1 - y0, .004), ((x0 + x1) / 2, (y0 + y1) / 2, z - .002), .001, 0, node))
    if m.light:
        return
    p = pitch * (1 if m.close else 2)
    xs = np.arange(x0 + p, x1 - p * .5, p)
    m.add(*(rbox("FLOOR RIB", mat, (.012, y1 - y0 - .03, .0022), (x, (y0 + y1) / 2, z + .0008), 0, 0, node) for x in xs))


def grating(m, x0, x1, y0, y1, z, node="body", mat="galv"):
    """An open floor of bars, as boom lifts have: one sees through it from below."""
    if m.light:
        m.add(rbox("FLOOR", mat, (x1 - x0, y1 - y0, .02), ((x0 + x1) / 2, (y0 + y1) / 2, z - .01), 0, 0, node))
        return
    n, k = max(4, round((y1 - y0) / (.045 if m.close else .09))), max(3, round((x1 - x0) / (.10 if m.close else .2)))
    m.add(*(rbox("GRATING", mat, (x1 - x0, .004, .025), ((x0 + x1) / 2, y, z - .0125), 0, 0, node) for y in np.linspace(y0 + .02, y1 - .02, n)))
    m.add(*(rbox("GRATING", mat, (.005, y1 - y0, .010), (x, (y0 + y1) / 2, z - .005), 0, 0, node) for x in np.linspace(x0 + .03, x1 - .03, k)))


def control_box(m, at, turn=0.0, w=.38, d=.22, h=.17, sticks=2, node="body", mat="plastic", guard="body", feet=True, pendant=False):
    """The driver's box on the rail: ``at`` = the middle of its underside, ``turn`` = degrees to the left it is turned (0 = the driver looks along +x, stands
    behind it). A slanting face with levers in rubber boots, a red button, switches, a bow that keeps the levers from being pushed. ``pendant`` = a small lift's: one stick
    with a trigger before it and a rocker for the thumb, a turning switch between two arrows, keys with their pictures, the charge as a row of lights."""
    a = math.radians(turn)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
    n0 = len(m.parts)
    o = [(-d / 2, 0), (d / 2, 0), (d / 2, h), (d / 2 - .05, h), (-d / 2, h * .62)]
    if m.light:
        m.add(rbox("CONTROL BOX", mat, (d, w, h * .85), (0, 0, h * .43), 0, 0, node))
        m.parts[n0:] = [p.moved(R, at) for p in m.parts[n0:]]
        return
    m.add(slab("CONTROL BOX", mat, rounded(o, .018, 4), SIDE, -w / 2, w / 2, .006, node))
    s0, s1 = np.array([-d / 2, h * .62]), np.array([d / 2 - .05, h])          # the face, from the driver's edge up
    along = unit(*(s1 - s0))
    up = np.array([-along[1], along[0]])
    face = (np.stack([[0, -1.0, 0], [along[0], 0, along[1]], [up[0], 0, up[1]]], 1), np.array([(s0[0] + s1[0]) / 2, 0, (s0[1] + s1[1]) / 2]))
    long = float(np.linalg.norm(s1 - s0))
    m.add(laid(slab("CONTROL FACE", "ink", rounded([(-w / 2 + .012, -long / 2 + .010), (w / 2 - .012, -long / 2 + .010), (w / 2 - .012, long / 2 - .010), (-w / 2 + .012, long / 2 - .010)], .010, 3), FLAT, -.001, .0012, 0, node), face))
    q = lambda u, v, w_=0.0: face[0] @ np.array([u, v, w_]) + face[1]                                                   # noqa: E731
    for k in range(sticks):
        u = (-.32 + .64 * k / max(sticks - 1, 1)) * w if sticks > 1 else -.28 * w
        stand = lambda p: p.moved(face[0], q(u, .012))                                                       # noqa: E731,B023
        m.add(stand(revolve("LEVER BOOT", "rubber", [(0, 0), (.026, 0), (.024, .006), (.017, .012), (.018, .017), (.012, .024), (.012, .030), (0, .030)], 20, "z", node=node)),
              stand(revolve("LEVER", "plastic", [(0, .028), (.0085, .028), (.0085, .060), (.014, .068), (.016, .092), (.012, .104), (0, .107)], 16, "z", node=node)))
    m.add(revolve("STOP BUTTON", "gasred", [(0, 0), (.010, 0), (.010, .010), (.019, .012), (.020, .019), (.014, .024), (0, .025)], 20, "z", node=node).moved(face[0], q(.02 * w, .020)))
    if pendant:
        keys(m, face, w, long, node)
    m.add(*(p for k in range(0 if pendant else 5) for p in few(revolve("SWITCH", "zinc" if k % 2 else "plastic", [(0, 0), (.007, 0), (.007, .004), (.0035, .006), (.003, .018), (0, .020)], 10, "z", node=node).moved(face[0], q((-.18 + .09 * k) * w, -.052)))))
    if guard:
        g = [q(-w / 2 + .03, .062, -.02), q(-w / 2 + .03, .070, .125), q(w / 2 - .03, .070, .125), q(w / 2 - .03, .062, -.02)]
        m.add(tube("LEVER GUARD", guard, bent(g, .045, 5), .008, 10 if m.close else 6, node))
    m.parts[n0:] = [p.moved(R, at) for p in m.parts[n0:]]


def keys(m, face, w, long, node="body"):
    """What a small lift's box has on its face (``face`` = how it lies) besides the stick and the red button."""
    s = lambda p, u, v, z=.0012: laid(p.moved(t=(u, v, z)), face).moved(node=node)                                            # noqa: E731
    mark = lambda o, u, v, mat="white": s(slab("KEY MARK", mat, o, FLAT, 0, .0004, 0), u, v)                                  # noqa: E731
    u0 = -.28 * w
    m.add(*(s(revolve("STICK BELLOWS", "rubber", [(0, z), (r_, z), (r_ + .0035, z + .003), (r_, z + .006), (0, z + .006)], 18 if m.close else 9, "z"), u0, .012) for z, r_ in ((0, .024), (.006, .020), (.012, .016))),
          s(rbox("STICK TRIGGER", "gasred", (.012, .007, .055), (0, -.0165, .070), .003, 1), u0, .012), few(s(rbox("THUMB ROCKER", "signal", (.016, .009, .005), (0, 0, .1085), .002, 1), u0, .012)))
    x1, y1 = .34 * w, long * .24
    m.add(few([s(revolve("SELECTOR", "black", [(0, .012), (.009, .012), (.011, .009), (.011, 0), (0, 0)], 18, "z"), x1, y1), s(rbox("SELECTOR", "white", (.002, .016, .001), (0, 0, .0124), 0, 0), x1, y1),
               mark([(-.005, 0), (.005, 0), (0, .009)], x1 - .020, y1 + .006), mark([(-.0017, -.010), (.0017, -.010), (.0017, .001), (-.0017, .001)], x1 - .020, y1 + .006),                                 # up
               mark([(0, -.005), (.009, 0), (0, .005)], x1 + .018, y1 - .002), mark([(-.008, -.0017), (.001, -.0017), (.001, .0017), (-.008, .0017)], x1 + .018, y1 - .002)]))                             # and along
    for k in range(3):
        u, v = (.02 + .16 * k) * w, -long * .28
        m.add(few([s(rbox("KEY PAD", "greypaint", (.019, .019, .004), (0, 0, .002), .002, 1), u, v)]))
        if k == 0:                                                     # the horn
            m.add(few([mark([(-.006, -.002), (-.002, -.002), (.003, -.006), (.003, .006), (-.002, .002), (-.006, .002)], u, v + .017)]))
        elif k == 1:                                                   # slowly
            m.add(few([mark(K.arc(0, 0, .006, 10, 170, 9), u, v + .013), mark([(.005, 0), (.010, 0), (.010, .004), (.006, .003)], u, v + .013)]))
        else:                                                          # the lamp
            m.add(few([mark(circle(0, 0, .0045, 12), u, v + .017)]))
    m.add(few([s(slab("CHARGE LIGHT", "ink", rounded([(-.026, -.005), (.026, -.005), (.026, .005), (-.026, .005)], .002, 2), FLAT, 0, .0015, 0), .18 * w, -.001 - long * .02 - .010),
               *(s(rbox("CHARGE LIGHT", "signal" if k < 4 else "greypaint", (.0075, .006, .0006), (-.0195 + .0098 * k, 0, .0017), 0, 0), .18 * w, -.001 - long * .02 - .010) for k in range(5))]))


def paper_mark(m, at, to, w=.065, h=.095):
    """The sign for the papers on the lid of their box: a white sheet with lines on a dark film."""
    if not m.close:
        return
    F = against(at, to)
    box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]                                                      # noqa: E731
    put = lambda o, mat, a: laid(slab("PAPER MARK", mat, o, FLAT, a, a + .0004, 0), F)                                         # noqa: E731
    a, b = w * .30, h * .36
    m.add(put(rounded(box(-w / 2, -h / 2, w / 2, h / 2), .006, 3), "ink", 0), put([(-a, -b), (a, -b), (a, b - a * .7), (a * .3, b), (-a, b)], "white", .0004), *(put(box(-a * .7, y, a * (.7 if k else .2), y + .0035), "ink", .0008) for k, y in enumerate((-b * .75, -b * .35, b * .05, b * .45))))


def lower_controls(m, at, to, w=.30, h=.22, node="body"):
    """The controls on the ground: a recessed plate with a key, a red button, a row of rocker switches, a small display. ``at`` on the body, ``to`` = the way it looks."""
    if m.light:
        return
    F = against(at, to)
    m.add(laid(slab("GROUND CONTROLS", "ink", rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .012, 3), FLAT, -.004, .003, .001, node), F))
    put = lambda p, u, v: p.moved(F[0], F[0] @ np.array([u, v, .003]) + F[1])                               # noqa: E731
    m.add(put(revolve("STOP BUTTON", "gasred", [(0, 0), (.010, 0), (.010, .010), (.019, .012), (.020, .019), (.014, .024), (0, .025)], 20, "z", node=node), -w * .34, h * .20),
          put(revolve("KEY SWITCH", "zinc", [(0, 0), (.013, 0), (.013, .006), (.010, .008), (0, .008)], 16, "z", node=node), -w * .34, -h * .22),
          put(rbox("DISPLAY", "led", (w * .30, h * .22, .002), (0, 0, .001), 0, 0, node), .02 * w, h * .24))
    m.add(*(p for k in range(5) for p in few(put(rbox("SWITCH", "plastic", (.018, .030, .010), (0, 0, .005), .003, 1, node), w * (-.12 + .13 * k), -h * .20))))


def eye(m, at, along=(1, 0, 0), mat="signal", node="body"):
    """Where a harness hooks on: a small ring on its plate; ``along`` = the way the ring's plane runs."""
    if not m.close:
        return
    a = unit(*along)
    P = [np.asarray(at, float) + .024 * (math.cos(t) * a + math.sin(t) * np.array([0, 0, 1.0])) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]
    m.add(tube("HARNESS EYE", mat, P, .0055, 8, node, closed=True), rbox("EYE PLATE", mat, (.05, .05, .006), np.asarray(at, float) - [0, 0, .027], .001, 1, node))


def anchor(m, at, along=(1, 0, 0), under=.0, back=.012, mat="signal", node="body", deep=.055, up=(0, 0, 1)):
    """Where a harness hooks on, on a floor or a plate whose outer face is at ``at``: a strap 6 mm thick bent up like a saddle, its eye rubbed bright, on two feet with a bolt
    each; the bolts go through (``back`` = how thick what it stands on is) into a strip behind, ``under`` = how deep that strip sits, against the bar it is to hold on.
    ``along`` = the way it runs, in the plate; ``up`` = the way the plate looks."""
    if m.light:
        return
    n0 = len(m.parts)
    o = [(-.052, 0), (-.052, .006), (-.030, .006), (-.018, deep * .72), (-.010, deep - .004), (0, deep), (.010, deep - .004), (.018, deep * .72), (.030, .006), (.052, .006), (.052, 0)]
    o = K.soft(o, [0, .002, .006, .012, .008, .010, .008, .012, .006, .002, 0], 8.0 if m.close else 24.0)
    m.add(slab("HARNESS EYE", mat, o, SIDE, -.003, .003, .001, holes=[circle(0, deep - .0245, .0155, 20 if m.close else 10)]), *(rbox("HARNESS EYE", mat, (.030, .044, .006), (q * .040, 0, .003), .0015, 1) for q in (1, -1)))
    m.add(few(revolve("EYE WEAR", "worn", [(.0148, -.0035), (.0172, -.0035), (.0172, .0035), (.0148, .0035)], 20, "z", closed=True).moved([[1, 0, 0], [0, 0, 1], [0, -1, 0]], (0, 0, deep - .0245))))
    m.add(few([bolt((q * .043, 0, .006), (0, 0, 1), .010) for q in (1, -1)]), rbox("EYE STRIP", "zinc", (.110, .040, .005), (0, 0, -back - under - .0025), .001, 1), *(tube("EYE BOLT", "zinc", [(q * .043, 0, 0), (q * .043, 0, -back - under - .0055)], .005, 8 if m.close else 5) for q in (1, -1)))
    a, w = unit(*along), unit(*up)
    m.parts[n0:] = [p.moved(np.stack([a, np.cross(w, a), w], 1), at, node=node) for p in m.parts[n0:]]


def hook_mark(m, at, to, size=.050):
    """The small dark film with a white hook that says where to hook on."""
    if not m.close:
        return
    F = against(at, to)
    t = lambda o, mat, a, b: laid(slab("STICKER", mat, np.asarray(o) * size, FLAT, a, b, 0), F)                          # noqa: E731
    m.add(t(rounded([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], .08, 3), "ink", 0, .0006), t(K.arc(0, -.08, .27, -200, 60, 16).tolist() + K.arc(0, -.08, .17, 60, -200, 16).tolist(), "white", .0006, .0009),
          t([(-.05, .12), (.05, .12), (.05, .40), (-.05, .40)], "white", .0006, .0009))


def hazard(m, at, to, w=.065, h=.045, up=(0, 0, 1)):
    """A small block of slanting yellow and black stripes, where something could be pinched."""
    if m.light:
        return
    F = against(at, to, up)
    k, d = h * .5, (w - h * .5) / 5
    m.add(laid(slab("HAZARD BLOCK", "signal", [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], FLAT, 0, .0007, 0), F),
          *(laid(slab("HAZARD BLOCK", "ink", [(x, -h / 2), (x + d, -h / 2), (x + d + k, h / 2), (x + k, h / 2)], FLAT, .0006, .0010, 0), F) for x in (-w / 2 + 2 * d * q for q in range(3))))


def fleet_plate(m, at, to, text, w=.180, h=.110):
    """The hirer's own plain number plate: white, a thin dark frame, the machine's name small in dark letters."""
    if m.light:
        return
    F = against(at, to)
    o = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .010, 3)
    m.add(laid(slab("FLEET PLATE", "white", o, FLAT, -.001, .0009, .0004), F), few(laid(slab("FLEET PLATE", "ink", K.grown(o, -.005), FLAT, .0009, .0011, 0, holes=[K.grown(o, -.0072)]), F)))
    s = min(.42 * h, (w - .040) / K.wide(text, 1.0))
    m.add(few([laid(p.moved(t=(-K.wide(text, s) / 2, -s / 2 + .11 * h, .0009)), F) for p in K.letters(text, s, "ink", .16, .0004)]), few(laid(slab("FLEET PLATE", "ink", [(-w * .30, -h * .32), (w * .30, -h * .32), (w * .30, -h * .28), (-w * .30, -h * .28)], FLAT, .0009, .0011, 0), F)))


def service_panel(m, at, to, w=.245, h=.145, node="body"):
    """The controls for the ground on a compact lift: a black panel sunk under a steel eyebrow, the key that says who drives, a red mushroom, a round meter, two rockers."""
    if m.light:
        return
    F = against(at, to)
    o = lambda a, b, r=.008: rounded([(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)], r, 3)                  # noqa: E731
    ps = [slab("GROUND CONTROLS", "ink", o(w - .012, h - .012), FLAT, -.004, .0012, 0), slab("GROUND CONTROLS", "blackpaint", o(w, h, .012), FLAT, -.004, .010, .002, holes=[o(w - .016, h - .016, .006)]),
          slab("PANEL EYEBROW", "blackpaint", [(h / 2 - .004, .0), (h / 2 + .004, .0), (h / 2 - .004, .036), (h / 2 - .008, .036)], [[0, 0, 1], [1, 0, 0], [0, 1, 0]], -w / 2, w / 2, .0008)]
    put = lambda p, u, v, z=.0012: p.moved(t=(u, v, z))                                                                       # noqa: E731
    ps += [put(revolve("STOP BUTTON", "gasred", [(0, .032), (.015, .031), (.021, .025), (.021, .019), (.013, .015), (.012, 0), (0, 0)], 26 if m.close else 12, "z"), w * .33, -h * .06), put(revolve("STOP RING", "signal", [(.012, .002), (.030, .002), (.030, 0), (.012, 0)], 26 if m.close else 12, "z", closed=True), w * .33, -h * .06),
           put(revolve("PANEL METER", "blackpaint", [(0, .003), (.029, .003), (.030, .008), (.034, .008), (.035, .004), (.035, 0), (0, 0)], 28 if m.close else 14, "z"), 0, h * .04), put(slab("PANEL METER", "white", circle(0, 0, .0285, 26), FLAT, .003, .0036, 0), 0, h * .04)]
    ps += few([put(slab("PANEL METER", "ink", [(-.014, -.010), (.014, -.010), (.014, -.002), (-.014, -.002)], FLAT, .0036, .0040, 0), 0, h * .04), put(slab("PANEL METER", "gasred", [(-.0008, -.004), (.0008, -.004), (.011, .020), (.0095, .021)], FLAT, .0036, .0042, 0), 0, h * .04),
               put(revolve("KEY SWITCH", "zinc", [(0, .008), (.010, .008), (.013, .006), (.013, 0), (0, 0)], 18, "z"), -w * .33, h * .14), put(slab("KEY PLATE", "worn", circle(0, 0, .021, 20), FLAT, 0, .0008, 0), -w * .33, h * .14),
               put(rbox("KEY", "zinc", (.0025, .016, .022), (0, 0, .018), .001, 1), -w * .33, h * .14), put(rbox("KEY", "black", (.006, .022, .018), (0, 0, .036), .002, 1), -w * .33, h * .14),
               *(put(slab("KEY MARK", "white", circle(x, y, .0022, 8), FLAT, 0, .0005, 0), -w * .33, h * .14) for x, y in ((-.022, .016), (.022, .016), (0, .027))),
               *(put(rbox("SWITCH", "plastic", (.018, .028, .009), (0, 0, .004), .003, 1), x * w, -h * .29) for x in (-.40, -.27)), *(put(slab("SWITCH MARK", "white", [(-.004, .020 * q), (.004, .020 * q), (0, .027 * q)][::q], FLAT, 0, .0005, 0), -.27 * w, -h * .29) for q in (1,)),
               *(bolt((a * (w / 2 - .007), b * (h / 2 - .007), .010), (0, 0, 1), .005, washer=False) for a in (1, -1) for b in (1, -1))])
    flat = []
    for p in ps:
        flat += p if isinstance(p, list) else [p]
    m.add(*(laid(p, F).moved(node=node) for p in flat))


def diagonal(m, a, b, mat="body", w=.030, t=.020):
    """A brace of flat tube between two rails, a sleeve with a bolt at each end where the railing folds."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = unit(*(b - a))
    side = np.array([0, 1.0, 0])
    R = np.stack([np.cross(side, u), side, u], 1)
    n = float(np.linalg.norm(b - a))
    m.add(rbox("RAIL DIAGONAL", mat, (w, t, n), (0, 0, n / 2), .003, 1 if m.near else 0).moved(R, a))
    if m.near:
        m.add(*(rbox("DIAGONAL SLEEVE", mat, (w + .008, t + .008, .050), (0, 0, z), .003, 1).moved(R, a) for z in (.034, n - .034)), few([bolt(a + u * z + side * q * (t / 2 + .004), side * q, .008, washer=False) for z in (.034, n - .034) for q in (1, -1)]))


def lift_bar(m, s0, s1, y, z, node="body"):
    """The bar across a way in, 45 mm inside its posts at ``s0`` and ``s1`` (x) of the side ``y``: it slides up on two bright rods, 400 long, held to the posts top and bottom;
    black bushes, a rubber under each; one ducks in under the top rail."""
    yi, n = y - .045, 12 if m.close else 7
    xs = (s0 + .036, s1 - .036)
    m.add(tube("BASKET GATE", "signal", [(xs[0], yi, z), (xs[1], yi, z)], R_MID * .95, n, node), few(tube("GATE GRIP", "black", [((s0 + s1) / 2 - .07, yi, z), ((s0 + s1) / 2 + .07, yi, z)], R_MID * .95 + .003, 14, node)))
    for x, p in zip(xs, (s0, s1)):
        m.add(tube("GATE ROD", "stainless", [(x, yi, z - .070), (x, yi, z + .330)], .008, n, node), tube("GATE BUSH", "black", [(x, yi, z - .026), (x, yi, z + .026)], .0195, n, node),
              *(rbox("ROD CLAMP", "zinc", (.040, .058, .022), ((x + p) / 2, y - .029, h), .003, 1, node) for h in (z - .062, z + .322)), few([tube("GATE RUBBER", "rubber", [(x, yi, h), (x, yi, h + .016)], .0135, 14, node) for h in (z - .050, z + .294)]),
              few([p_.moved(node=node) for h in (z - .062, z + .322) for p_ in bolt(((x + p) / 2, y - .058, h), (0, -1, 0), .007, washer=False)]))


def swing_gate(m, s0, s1, y, z0, z1, open_=0.0, mat="body", node="body"):
    """A small door in a side, between the posts at ``s0`` and ``s1`` (x) of the side ``y``: a frame of tube on two hinges, a toe plate, a coloured handle on a sprung catch. It opens inwards only."""
    c, n = R_TOP + .012, 12 if m.close else 7
    xh, x1, n0, r = s0 + c, s1 - c - .004, len(m.parts), R_MID
    a, b, lo = xh + .016, x1, z0 + .13
    ps = bent([(a, y, (lo + z1) / 2), (a, y, z1), (b, y, z1), (b, y, lo), (a, y, lo), (a, y, (lo + z1) / 2)], .050, 5)
    zm = z0 + (z1 - z0) * .5
    m.add(tube("BASKET GATE", mat, ps, r, n, node), tube("BASKET GATE", mat, [(a, y, zm), (b, y, zm)], r * .85, n, node), rbox("GATE TOE PLATE", mat, (b - a + .024, .004, .110), ((a + b) / 2, y - .008, z0 + .062), .001, 1, node), *(rbox("GATE TOE PLATE", mat, (.024, .004, .090), (x, y - .006, z0 + .135), .001, 0, node) for x in (a + .02, b - .02)),
          tube("GATE HANDLE", "signal", bent([(b - .005, y - .010, zm + .15), (b - .005, y - .055, zm + .16), (b - .005, y - .055, zm + .27), (b - .005, y - .010, zm + .28)], .02, 4), .008, n, node), few(tube("GATE HANDLE", "worn", [(b - .005, y - .055, zm + .19), (b - .005, y - .055, zm + .24)], .0083, 12, node)),
          rbox("GATE CATCH", "zinc", (.034, .012, .030), (b + .012, y - .012, zm + .10), .002, 1, node))
    if open_:
        t = -math.radians(open_)
        m.parts[n0:] = [p.moved(np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1.0]]), np.array([xh, y, 0]) - np.array([math.cos(t) * xh - math.sin(t) * y, math.sin(t) * xh + math.cos(t) * y, 0]), node=node) for p in m.parts[n0:]]
    m.add(*(tube("GATE HINGE", "zinc", [(xh, y, z - .035), (xh, y, z + .035)], .011, n, node) for z in (z0 + .24, z1 - .16)), *(rbox("GATE HINGE", "zinc", (.022, .005, .050), (xh - .010, y, z), .001, 0, node) for z in (z0 + .24, z1 - .16)),
          rbox("CATCH PLATE", "zinc", (.020, .006, .070), (s1 - .012, y + .002, zm + .10), .001, 0, node), few(tube("GATE SPRING", "zinc", [(xh, y, z0 + .28), (xh, y, z0 + .40)], .0125, 14, node)))


def basket(m, W, D, node="body", mat="body", floor="galv", gate="side", box=True, sticks=2, high=HIGH, x0=0.0, z0=0.0, eyes="ring", open_=0.0):
    """A boom lift's basket, 0 = the middle of its rear edge at the floor's underside: ``W`` across, ``D`` forward. The floor's frame, a grating, the railing all
    round with its toe board, a way in (``gate`` "side" = on the left under a sliding bar, "rear" = a small door), the control box on the front rail, two eyes.
    Ways in that work (0891d, round 2): "bar" = on the left under a bar that slides up two rods inside the unbroken top rail; "swing" = on the left through a small door on hinges,
    the top rail ends at its posts; ``open_`` = degrees it stands open, inwards. ``eyes`` "saddle" = eyes bolted through the floor to the frame's rear tube."""
    f, y = z0 + .055, W / 2 - .022
    a, b = x0 + .022, x0 + D - .022
    frame = [(x0 + .02, -y), (x0 + D - .02, -y), (x0 + D - .02, y), (x0 + .02, y)]
    m.add(*(rbox("BASKET FRAME", mat, (D, .045, .045), (x0 + D / 2, q * y, z0 + .0225), .004, 1, node) for q in (1, -1)), *(rbox("BASKET FRAME", mat, (.045, W - .089, .045), (x, 0, z0 + .0225), .004, 1, node) for x in (a, x0 + D / 2, b)))
    grating(m, x0 + .02, x0 + D - .02, -y, y, f + .012, node, floor)
    corners = [(a, -y), (b, -y), (b, y), (a, y)]
    if m.light:
        railing(m, corners, z0 + .04, mat=mat, node=node, closed=True, high=high, mid=high * .5, bend=0)
        return
    inner = [(a, y * .33), (a, -y * .33), (b, y * .33), (b, -y * .33)] if W > 1.4 else [(b, 0)]
    side = gate in ("side", "bar", "swing")
    if side:                                                          # the opening in the left side, a bar that slides up across it
        s0, s1 = x0 + D * .5 - min(.30, D * .36), x0 + D * .5 + min(.30, D * .36)
        ends = ((s0, y), (s1, y)) if gate == "swing" else (((a + b) / 2, y),) * 2
        rail(m, [(*p, z0 + .04 + high) for p in (ends[0], corners[3], corners[0], corners[1], corners[2], ends[1])], R_TOP, mat, node, .07)
        rail(m, [(*p, z0 + .04 + high * .5) for p in ((s0, y), corners[3], corners[0], corners[1], corners[2], (s1, y))], R_MID, mat, node, .07)
        if gate == "bar":
            lift_bar(m, s0, s1, y, z0 + .04 + high * .5, node)
        elif gate == "swing":
            swing_gate(m, s0, s1, y, z0 + .058, z0 + .04 + high, open_, mat, node)
        else:
            m.add(tube("BASKET GATE", "signal", [(s0 - .02, y, z0 + .04 + high * .5), (s1 + .02, y, z0 + .04 + high * .5)], R_MID * .8, 10, node))
        inner += [(s0, y), (s1, y)]
    else:                                                             # a small door in the rear, on the left
        g0, g1 = y - .06, y - .62
        for h, r in ((high, R_TOP), (high * .5, R_MID)):
            rail(m, [(*p, z0 + .04 + h) for p in ((a, g1), corners[0], corners[1], corners[2], corners[3], (a, g0))], r, mat, node, .07 if g0 < y - .09 else .05)
        ps = bent([(a, g0 - .03, z0 + .12), (a, g0 - .03, z0 + .02 + high), (a, g1 + .03, z0 + .02 + high), (a, g1 + .03, z0 + .12)], .06, 5)
        m.add(tube("BASKET GATE", mat, [*ps, ps[0]], R_MID, 10, node), tube("BASKET GATE", mat, [(a, g0 - .03, z0 + high * .55), (a, g1 + .03, z0 + high * .55)], R_MID * .85, 10, node))
        inner = [q for q in inner if not (q[0] == a and g1 - .05 < q[1])] + [(a, g1)]
    for p in [(x + (.02 if x == a else -.02), q - math.copysign(.02, q)) for x, q in corners] + inner:
        m.add(tube("RAILING", mat, [(*p, z0 + .04), (*p, z0 + .04 + high)], R_TOP * .92, 12 if m.close else 7, node))
    line = [(s0, y), corners[3], corners[0], corners[1], corners[2], (s1, y)] if side else [(a, y - .66), corners[0], corners[1], corners[2], corners[3]]
    t = .024                                                          # the toe board stands just inside the posts
    mid = np.array([(a + b) / 2, 0.0])
    toe(m, [mid + (np.array(p) - mid) * [1 - t / (D / 2), 1 - t / (W / 2)] for p in line], z0 + .058, mat, node)
    if box:
        control_box(m, (b - .125, -y * .30, z0 + .04 + high - .10), 0, min(.42, W * .4), node=node, sticks=sticks, guard=mat)
        m.add(*(rbox("BOX BRACKET", "blackpaint", (.10, .030, .008), (b - .035, -y * .30 + e, z0 + .04 + high + .012), .002, 1, node) for e in (-.10, .10)))
    if eyes == "saddle":
        for q in (1, -1):
            anchor(m, (a + .062, q * (y - .10), f + .0125), (1, 0, 0), back=.0255, node=node)
        return
    eye(m, (a + .05, y - .10, z0 + .10), (1, 0, 0), node=node)
    eye(m, (a + .05, -y + .10, z0 + .10), (1, 0, 0), node=node)
