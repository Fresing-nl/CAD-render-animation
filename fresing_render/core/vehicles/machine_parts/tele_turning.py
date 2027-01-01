"""Telehandlers whose upper part turns (task 0891d), after the makers' three views (``tasks/0891/REF-telehandler.md``): a low chassis on two steered axles with
crossed outriggers at each end, a ring, and on it the cab on the left, the boom in the middle between two tall plates, the engine beside it on the right, the
weight behind. The cab, wheels and lamps are the site telehandler's (``telehandler_17.py``): makers use one cab for both."""
from __future__ import annotations

import functools
from dataclasses import replace

import numpy as np

from ..machine_arm import Node, Put, Ram, Rig, hose  # noqa: F401
from ..machine_frame import Legs, Mount, Move, Number, Plan, Shape, Body
from . import telehandler_17 as T17
from ._kit import math
from ._tele import light_tube
from ._lift import FRONT, SIDE, TOP, K, Lamp, badge, bolt, boxy, cover, cross, drawn, few, prism, rect, rounded, seam, signs, solid, tube, turned, vents  # noqa: F401

LOOK = "tele_turning"
UP, AHEAD = .36, 1.48                   # the site cab stands this much higher here; its front is this far ahead of the ring's middle
MOST = {"upper": (32500, 4900, 1350), "lower": (34500, 6400, 1350), "beam": (2600, 1300, 80)}
END0, END1 = .685, 1.105                # the crossed legs' housing: from here to here ahead of the front axle
PIVOT, HIGH0 = .52, .59                 # a leg's pin: this far on the other side, this high
ROOT, BOX = -.20, 1.34                  # its box, from the pin
TUCK, STOWED, FOOT, LIFT = 1.57, 13.0, .145, .20      # the foot's pin from the leg's pin as it drives · that angle · the pin over the sole · how high the legs lift it


def ring_x(v) -> float:
    return -.5 * v.wheelbase


# --------------------------------------------------------------------------------------------- where things go
def plan(g) -> Plan:
    f = Fit(g)
    X = f.one((-1.42, .755, 0))
    c = -.5 * g.wheelbase
    r, e = g.r1, END1 + .02
    b = vars(g)
    x0, x1 = f.one((-2.33, 0, 0))[0], f.one((-.62, 0, 0))[0]
    mounts = {"back": Mount((g.rear - .002, 0.0, 1.86), (-1, 0, 0), .62), "hood": Mount((c - 1.60, -.74, 2.225), (0, 0, 1), .30), "side_l": Mount((c, g.width / 2 - .002, 1.24), (0, 1, 0), .30)}
    return Plan(g.rear, e, .375, 1.165 + UP, 1.60, X[:2], (x1 - x0, .92), (g.rear + b.get("pin", .26), 0.0, b.get("pinz", 2.40)), .45, g.face, ring=(c, 0.0, 1.44), legs=((END0, END1), (-g.wheelbase - END1, -g.wheelbase - END0)), leg_z=HIGH0,
                mounts=mounts, look=LOOK, carriage=1.24, link=T17.steered_by, angle=T17.turns_by(g.wheelbase, (g.width - g.w1) / 2, .935), exhaust=(g.rear + 1.22, -.63, 2.215), solids=((-g.wheelbase - e, e, g.width / 2, 0.0, 1.42, False), (g.rear, c + .9, g.width / 2 - .05, 1.47, 2.1, True), (x0, x1, g.width / 2, 1.47, g.top, True)))


class Fit(T17.Fit):
    """The site telehandler's cab, put on this upper part."""
    def __init__(self, v):
        d = -.5 * v.wheelbase + AHEAD + .62
        self.x = (np.array([-5.0, 2.0]), np.array([-5.0 + d, 2.0 + d]))
        k = v.width / 2 - .285
        self.y = (np.array([-1.72, -1.22, -.285, .285, 1.22, 1.72]), np.array([-.785 - k, -.285 - k, -.285, .285, .285 + k, .785 + k]))
        self.z = (np.array([0.0, 1.72, 2.48, 4.0]), np.array([UP, 1.72 + UP, 2.48 + v.top - T17.TOP, 4.0 + v.top - T17.TOP]))
        self.dx, self.same = d, False


def place(v, sort="cabin"):
    m = T17.place(v, sort, Fit(v), ("FUEL TANK", "SIDE BOX", "CAB SKIRT", "SKIRT LID", "STEP", "CAB MOUNT"))
    m.parts = [p for p in m.parts if not (p.name.startswith("MIRROR") and p.V[:, 1].mean() < .2)]            # (the other machine's right one stands on its bonnet)
    return m


def mounts(v) -> dict:
    return T17.mounts(v, Fit(v))


# --------------------------------------------------------------------------------------------- the chassis
def shell(*args, h=.009, **kw):
    """``_lift.shell``; from some way off its skin is not evened (that took 40 s): its shine is the true one all the same."""
    from . import _lift
    return _lift.shell(*args, h=h, **kw) if K.close() else _lift.shell(*args, h=max(h, .016), even=0, **{"tol": 3.4, **kw})


def slab(name, mat, outline, frame, w0, w1, r=.003, holes=(), **kw):
    """``machine_kit.slab``; from some way off without the rounding of its edges, its bends in steps of 2 mm: then nothing has to be thinned, which spoils a thin plate."""
    if K.close() or K.light():
        return K.slab(name, mat, outline, frame, w0, w1, r, holes=holes, **kw)
    plain = lambda o: max(cross(o).simplify(.0022).to_polygons(), key=len)                                                    # noqa: E731
    return K.slab(name, mat, plain(outline), frame, w0, w1, 0, holes=[plain(h)[::-1] for h in holes], **kw)


def rbox(name, mat, size, at=(0, 0, 0), r=.01, seg=2, **kw):
    return K.rbox(name, mat, size, at, *((r, seg) if K.close() or K.light() else (0, 0)), **kw)


SKINS = ("FUEL TANK", "FENDER", "SIDE BOX", "FRAME", "COUNTERWEIGHT", "HOOD", "COOLER COVER", "LETTERS", "VENT FRAME", "BADGE", "STICKER")


def leaned(kind):
    """The drawing close up, each large piece without the triangles that neither its shape nor its shine needs; from some way off the large skins alone give way until
    the whole is within its limit (thinned too, a thin plate moves by more than its own thickness and what is bolted to it hangs in the air)."""
    def wrap(fn):
        @functools.wraps(fn)
        def draw(m, v):
            fn(m, v)
            if m.close:
                m.parts = [T17.drawn().lean(p, 250, (.00028, 3.5), (.0005, 5.0)) for p in m.parts]
            elif m.near:
                parts = [p for p in m.parts if p is not None]
                skin = [p for p in parts if p.name in SKINS]
                n, rest = K.triangles(skin), K.triangles(parts) - K.triangles(skin)
                f = (MOST[kind][1] - rest) / max(n, 1) * .97
                ids = {id(p) for p in skin}
                m.parts = [K.thinned(p, max(f, .12)) if id(p) in ids and f < 1 else p for p in parts]
        return draw
    return wrap


def _n(m):
    return 9 if m.close else 5


def fender(m, v, x, s, front):
    """A wheel's cover, flat on top, its lamps in the end that looks outwards. ``s`` = +1: that end looks forward."""
    r, W = v.tyre_r + .085, v.width / 2 - .003
    y0 = W - v.tyre_w - .075
    top = 1.405
    z = v.tyre_r * .985
    P = lambda q: [(x + s * a, b) for a, b in q]                                                    # noqa: E731
    o = P([(END0 - .012, 1.09), (END0 - .012, 1.31), (.52, top), (-.44, top), (-.70, 1.35), (-.70, 1.02)])
    if s < 0:
        o = o[::-1]
    o = rounded(o, [.012, .055, .10, .10, .05, .012] if s > 0 else [.012, .05, .10, .10, .055, .012], _n(m))
    arch = K.circle(x, z, r, 48 if m.close else 30)
    end = [(o, SIDE, y0, W, .014)]
    m.two(shell("FENDER", "blackpaint", end, .014, holes=[(arch, SIDE, y0 - .1, W + .1, .008)], h=.012))
    m.two(rbox("FENDER BRACKET", "chassis", (.50, y0 - .42, .05), (x, (y0 + .46) / 2, 1.315), .006, 1))
    if not m.near:
        return
    xe, to = x + s * (END0 - .012), (s, 0, 0)
    for q in (1, -1):
        y = q * (W - .20)
        for k, (dy, mat, kind) in enumerate(((-.065, "clear", "head"), (.070, "lens_amber" if s > 0 else "lens_red", "turn" if s > 0 else "tail"))):
            o = rect(-.055 if k == 0 else -.035, -.045, .055 if k == 0 else .035, .045, .016, 4)
            a, b = sorted((xe, xe + s * .010))
            m.add(slab("LAMP HOUSING", "black", K.grown(o, .010) + np.array([y + q * dy, 1.205]), FRONT, *sorted((xe - s * .006, xe + s * .004)), .002),
                  slab("LAMP LENS", mat if k else "chrome", o + np.array([y + q * dy, 1.205]), FRONT, a, b, .003))
            if k:
                m.lamps.append(Lamp(f"{'indicator' if s > 0 else 'tail'}.{'L' if q > 0 else 'R'}", "indicator" if s > 0 else "tail", (xe + s * .012, y + q * dy, 1.205), to, .07, .09, function=("left" if q > 0 else "right") if s > 0 else ""))
            elif s > 0:
                m.add(slab("LAMP GLASS", "clear", o + np.array([y + q * dy, 1.205]), FRONT, b + .001, b + .005, .001))
                m.lamps.append(Lamp(f"dipped.{'L' if q > 0 else 'R'}", "dipped", (b + .008, y + q * dy, 1.205), to, .11, .09))


def housing(m, v, s, wb):
    """What the crossed legs hang in: an inner and an outer plate, a cover on top, the grille; ``s`` = +1 in front."""
    X = lambda a: a if s > 0 else -wb - a                                                         # noqa: E731
    n = _n(m)
    o = rounded([(-.60, .385), (.60, .385), (.66, .62), (.655, 1.13), (.50, 1.375), (-.50, 1.375), (-.655, 1.13), (-.66, .62)], [.05, .05, .08, .10, .09, .09, .10, .08], n)
    grille = rect(-.36, 1.02, .36, 1.23, .03, n)
    window = rounded([(-.30, .42), (.30, .42), (.24, .50), (-.24, .50)], .02, n)
    for a, b, h in ((END0, END0 + .022, [window]), (END1 - .025, END1, [grille, window])):
        a, b = sorted((X(a), X(b)))
        m.add(slab("LEG HOUSING", "body", o, FRONT, a, b, .005, holes=h if m.near else ()))
    top = [(-.50, 1.372), (.50, 1.372), (.50, 1.352), (-.50, 1.352)]
    a, b = sorted((X(END0 + .010), X(END1 - .010)))
    m.add(slab("LEG HOUSING", "body", top, FRONT, a, b, .003))
    if not m.near:
        return
    # each leg's pin ends between the two legs, in a plate that hangs from the cover: the other leg swings past its end
    a, b = sorted((X(MID - .010), X(MID + .010)))
    hang = rounded([(-.565, .555), (.565, .555), (.565, .628), (.14, .70), (.12, 1.362), (-.12, 1.362), (-.14, .70), (-.565, .628)], [.03, .03, .03, .04, 0, 0, .04, .03], 4 if m.close else 1)
    m.add(slab("LEG HOUSING", "body", hang, FRONT, a, b, .003))
    m.add(tube("LEG PIVOT PIN", "castiron", [(X(MID - .010), -s * PIVOT, HIGH0), (X(END1 + .018), -s * PIVOT, HIGH0)], .040, 24 if m.close else 12),
          tube("LEG PIVOT PIN", "castiron", [(X(END0 - .015), s * PIVOT, HIGH0), (X(MID + .010), s * PIVOT, HIGH0)], .040, 24 if m.close else 12))
    m.two(tube("LEG CYLINDER PIN", "castiron", [(X(END0 - .010), RAM[0], RAM[1]), (X(END1 + .014), RAM[0], RAM[1])], .022, 18 if m.close else 10))
    xo, to = X(END1), (s, 0, 0)
    m.add([p for p in vents((X(END1 - .018), 0, 1.125), to, (0, 1, 0), .70, .19, 9 if m.close else 5)])
    for y, z, r in ((PIVOT, HIGH0, .072), (RAM[0], RAM[1], .042))[:2 if m.close else 1]:
        for q in (1, -1) if r < .05 else (-s,):
            ring = turned("PIVOT BOSS", "body", [(.040 if r > .05 else .022, 0), (.040 if r > .05 else .022, .012), (r - .005, .012), (r, .007), (r, 0)] if m.close else [(.040, .012), (r, .012), (r, 0)], 32 if m.close else 18)
            m.add(ring.moved(np.array([[0, s, 0], [-s, 0, 0], [0, 0, 1.0]]), (xo - s * .001, q * y, z)))
    for q in (1, -1):                                                  # eyes to tie it down on a lorry, marked yellow
        e = rounded([(-.035, 0), (.035, 0), (.035, .05), (0, .085), (-.035, .05)], [.004, .004, .03, .03, .03], 4)
        ps = slab("TIE EYE", "signal", e, SIDE, -.009, .009, .003, holes=[K.circle(0, .046, .018, 20 if m.close else 8)])
        m.add(ps.moved(np.array([[0, 0, s], [0, 1.0, 0], [-s, 0, 0]]), (xo - s * .002, q * .46, .93)))
    ear = rounded([(0, -.06), (.09, -.045), (.12, 0), (.09, .045), (0, .06)], .03, 4)            # the towing eye
    for z in (.76, .86):
        m.add(slab("TOW EYE", "body", ear * [s, 1] + [xo - s * .002, 0], TOP, z - .009, z + .009, .003, holes=[K.circle(xo + s * .066, 0, .019, 20 if m.close else 8)]))
    m.add(tube("TOW PIN", "zinc", [(xo + s * .066, 0, .725), (xo + s * .066, 0, .915)], .017, 14 if m.close else 6), tube("TOW PIN", "zinc", [(xo + s * .066, -.03, .912), (xo + s * .066, .03, .912)], .007, 8))


@drawn("body", limits=MOST["lower"])
@leaned("lower")
def chassis(m, v):
    """The lower part: a frame of plates between the axles, tank and tool box at its sides with the way up to the cab, covers over the wheels, the legs' housings."""
    wb, W, r = v.wheelbase, v.width / 2 - .003, v.tyre_r
    c, z = ring_x(v), r * .985
    n = _n(m)
    # ---- the frame: arched over both axles
    e = END0 + .004
    o = [(e, 1.30), (-wb - e, 1.30), (-wb - e, .74), (-wb - .30, .76), (-wb - .17, .90), (-wb + .17, .90), (-wb + .42, .46), (-.42, .46), (-.17, .90), (.17, .90), (.30, .76), (e, .74)]
    m.add(shell("FRAME", "chassis", [(rounded(o[::-1], .05, n), SIDE, -.40, .40, .012)], .012, h=.014))
    m.add(slab("FRAME DECK", "chassis", rounded([(e, -.50), (e, .50), (.30, .60), (-wb - .30, .60), (-wb - e, .50), (-wb - e, -.50), (-wb - .30, -.60), (.30, -.60)][::-1], .04, n), TOP, 1.285, 1.345, .006))
    k = 72 if m.close else 40                                          # the ring: a race on the frame, one under the floor, the seal between them, grease pressed out below it
    m.add(turned("SLEW RING", "greypaint", [(.55, 1.34), (.70, 1.34), (.70, 1.392), (.694, 1.396), (.55, 1.396)], k).moved(UPRIGHT, (c, 0, 0)), *([turned("SLEW SEAL", "seal", [(.60, 1.394), (.684, 1.394), (.687, 1.401), (.684, 1.410), (.60, 1.410)], k).moved(UPRIGHT, (c, 0, 0))] if m.near else ()),
          turned("SLEW RING", "steel", [(.55, 1.408), (.660, 1.408), (.665, 1.412), (.665, 1.458), (.55, 1.458)], k).moved(UPRIGHT, (c, 0, 0)) if m.near else None)
    if m.near:
        # over the pinion that turns it: a guard bent round the ring, bolted to the frame
        for q in (1, -1):
            u = np.radians(np.linspace(-16, 16, 9 if m.close else 5) + 90 * q)
            ring = lambda r: [(c + r * math.cos(t), r * math.sin(t)) for t in u]                      # noqa: E731,B023
            m.add(slab("SLEW GUARD", "blackpaint", ring(.795) + ring(.712)[::-1], TOP, 1.352, 1.440, .003 if m.close else 0, seg=1))
            m.add(slab("SLEW GUARD", "blackpaint", ring(.830) + ring(.712)[::-1], TOP, 1.374, 1.380, 0), *(p for t in (u[1], u[-2]) for p in few(bolt((c + .812 * math.cos(t), .812 * math.sin(t), 1.380), (0, 0, 1), .013))))
        m.add(*(p for k in range(20 if m.close else 0) for p in bolt((c + .683 * math.cos(k * math.pi / 10), .683 * math.sin(k * math.pi / 10), 1.396), (0, 0, 1), .016)))
    # ---- what stands at the sides between the wheels
    x0, x1 = -wb + .705, -.705
    y0 = W - v.tyre_w - .16
    side = rounded([(x0, 1.02), (x0 + .10, .40), (x1 - .10, .40), (x1, 1.02), (x1, 1.375), (x0, 1.375)], [.05, .05, .05, .05, .03, .03], n)
    steps = rect(x1 - .62, .30, x1 - .20, 1.02, .04, n)
    m.add(shell("FUEL TANK", "body", [(side, SIDE, y0, W, .035)], .035, holes=[(steps, SIDE, W - .20, W + .1, .012)]),
          shell("SIDE BOX", "body", [(side, SIDE, -W, -y0, .035)], .035))
    for q in (1, -1):
        m.add(rbox("TANK BRACKET", "chassis", (x1 - x0 - .30, y0 - .39, .10), ((x0 + x1) / 2, q * (y0 + .41) / 2, 1.20), .006, 1))
    if m.near:
        for k, h in enumerate((.42, .70)):
            m.add(rbox("STEP", "zinc", (.424, .165, .020), (x1 - .41, W - .098, h), .004, 1), *few([rbox("STEP EDGE", "zinc", (.38, .008, .030), (x1 - .41, W - y, h), .002, 1) for y in (.022, .175)]))
        xs = x0 + .13
        m.add(tube("FILLER CAP", "black", [(x0 + .17, W - .014, .98), (x0 + .17, W + .020, .98)], [.052, .046], 28 if m.close else 14))
        lid = rounded([(xs, .50), (x1 - .16, .50), (x1 - .075, 1.02), (x1 - .075, 1.27), (xs - .055, 1.27), (xs - .055, 1.02)], .03, n)
        m.add(cover("SIDE LID", "body", lid, W, -1, .007, .003))
        for h in (.62, 1.10):
            m.add(*few(K.hinge((xs - .055 + .004, -W - .004, h), (0, 0, 1), (0, -1, 0))))
        m.add(slab("LATCH", "black", rect(-.03, -.045, .03, .045, .012, 4) + [x1 - .17, 1.12], SIDE, -W - .012, -W + .002, .003))
        signs(m, [(f"FR {code(v)}", .115, ((x0 + x1) / 2 + .02, W, 1.19), (0, 1, 0)), (f"FR {code(v)}", .115, ((x0 + x1) / 2, -W - .008, 1.17), (0, -1, 0)), ("warn", .085, (x0 + .30, W, .80), (0, 1, 0))])
    for x, s in ((0.0, 1), (-wb, -1)):
        m.add(rbox("AXLE CRADLE", "chassis", (.216, .34, .29), (x - s * .132, 0, .785), .02, 1))                   # behind the steering cylinder
        fender(m, v, x, s, s > 0)
        housing(m, v, s, wb)
    m.box(-wb - END1, END1, .60, .42, 1.40)
    m.box(-wb + r + .1, -r - .1, W, .40, 1.38)
    for x in (0.0, -wb):
        m.box(x - .70, x + .70, W, 1.22, 1.40)


UPRIGHT = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])


def code(v) -> int:
    """4025 = 4.0 t, 25 m."""
    return int(round(v.lifts * 10)) * 100 + int(round(dict(v.n).get("lift", 0)))


# --------------------------------------------------------------------------------------------- the upper part
@drawn("body", limits=MOST["upper"])
@leaned("upper")
def upper(m, v):
    """Floor, the two tall plates the boom hangs between, the weight round their foot, the engine's hood on the right, a cooler's cover behind the cab."""
    c, W, n = ring_x(v), v.width / 2 - .02, _n(m)
    px, pz, x0 = v.arm[0], v.arm[2], v.rear
    z0, z1 = 1.462, 1.545
    xc = c + AHEAD                                                    # the cab's front
    y = .25                                                           # the plates' inner side
    # ---- the floor
    floor = [(xc - .16, .27), (xc - .16, W - .05), (xc - .30, W), (x0 + .74, W), (x0 + .60, .60), (x0 + .60, -.60), (x0 + .74, -W), (c + .70, -W), (c + .95, -W + .22), (c + .95, .27)]
    b = dict(v.n)
    if m.near:                                                        # the lifting cylinder lies in a slot that runs out through the front edge
        floor[-1:] = [(c + .95, -.142), (px + 1.86, -.142), (px + 1.80, -.105), (px + 1.42, -.105), (px + 1.42, .105), (px + 1.80, .105), (px + 1.86, .142), (c + .95, .142), (c + .95, .27)]           # (wider where the ears on the boom come down)
    m.add(slab("TURNTABLE", "chassis", rounded(floor[::-1], .05, n), TOP, z0, z1, .008))
    # ---- the tower
    R = .17
    o = rounded([(c + .92, z0 + .03), (c + .92, z1 + .07), (c - .35, z1 + .15), (px + .62, pz - .16), (px + R * .85, pz + R * .8), (px, pz + R), (px - R * .9, pz + R * .7), (x0 + .02, pz - .20), (x0 + .02, z0 + .16), (x0 + .16, z0 + .03)][::-1],
                [.10, .10, .08, .09, .10, .09, .35, .35, .03, .03], n)
    slot = K.circle(px + .75, z1 + .33, .10, 28)
    m.two(slab("TOWER", "body", o, SIDE, y, y + .028, .005, holes=[slot] if m.near and px + .9 < c - .4 else ()))
    if m.near:
        m.two(turned("PIN BOSS", "body", [(0, 0), (0, .020), (.080, .020), (.090, .012), (.090, 0)], 36 if m.close else 18).moved(t=(px, y + .027, pz)))
        m.add(*(tube("SUPPLY PIPE", "steel", [(px + .10, -(.333 + .03 * k), z1 - .004), (px + .10, -(.333 + .03 * k), pz - .331)], .010, 10 if m.close else 3) for k in range(2)))          # to the boom's two hoses
        m.two(*(p for a in (30, 150, 270) for p in few(bolt((px + .060 * math.cos(math.radians(a)), y + .047, pz + .060 * math.sin(math.radians(a))), (0, 1, 0), .012))))
    xr, zr, rr = px + b.get("bfx", 1.6), pz + b.get("bfz", -.73), b.get("br", .085)                 # the lifting cylinder's foot
    ear = rounded([(xr - .16, z1 - .01), (xr + .16, z1 - .01), (xr + .055, zr + .03), (xr, zr + .062), (xr - .055, zr + .03)], [0, 0, .04, .04, .04], n)
    # Continue the boom pin from the end of its shaft, which follows the section width.
    shaft = b["bw"] / 2 + .050
    m.two(slab("CYLINDER EAR", "body", ear, SIDE, rr * 1.30, .150, .004), tube("TOWER PIN", "castiron", [(px, shaft, pz), (px, y + .030, pz)], .046, 20 if m.close else 10))
    m.add(tube("CYLINDER PIN", "castiron", [(xr, -.168, zr), (xr, .168, zr)], .036, 20 if m.close else 10))
    m.add(rbox("TOWER WEB", "body", (.030, 2 * y + .004, .26), (x0 + .16, 0, z1 + .12), .004, 1))
    # ---- the weight: one casting round the tower's foot
    side = rounded([(x0, 1.62), (x0, 2.02), (x0 + .10, 2.13), (x0 + .74, 2.13), (x0 + .74, 1.53), (x0 + .12, 1.53)][::-1], [.05, .02, .02, .09, .08, .07], n)
    top = rounded([(x0 + .74, -.90), (x0 + .74, .90), (x0 + .24, .90), (x0, .56), (x0, -.56), (x0 + .24, -.90)][::-1], [.16, .16, .16, .16, .02, .02], n)
    way = rect(x0 - .2, -y - .032, x0 + 1.0, y + .032, .01, 2)
    hoses = rect(px - .20, .278, x0 + 1.0, .50, .03, 3)
    m.add(shell("COUNTERWEIGHT", "body", [(side, SIDE, -.90, .90, .045), (top, TOP, 1.4, 2.3, .045)], .045, holes=[(way, TOP, 1.0, 2.6, .010), (hoses, TOP, 1.0, 2.6, .010), ((hoses * [1, -1])[::-1], TOP, 1.0, 2.6, .010)], h=.011))
    # ---- the hood on the right
    h0, h1 = x0 + .80, c + .62
    zh = 2.215
    y0, yh = .46, W
    hs = rounded([(h0, 1.54), (h0, zh - .04), (h0 + .06, zh), (h1 - .55, zh), (h1 - .06, zh - .20), (h1, zh - .34), (h1, 1.54)][::-1], [.03, .12, .10, .35, .06, .06, .03], n)
    hf = rounded([(-yh, 1.54), (-yh, zh - .14), (-yh + .16, zh), (-y0, zh), (-y0, 1.54)][::-1], [.02, .03, .14, .14, .03], n)
    m.add(shell("HOOD", "body", [(hs, SIDE, -yh, -y0, .03), (hf, FRONT, h0 - .1, h1 + .1, .03)], .03))
    # ---- behind the cab: the oil tank's and cooler's cover
    k0, k1 = x0 + .80, c + AHEAD - 1.71 - .075
    zk = 2.10
    ks = rounded([(k0, 1.54), (k0, zk - .03), (k0 + .05, zk), (k1, zk + .02), (k1, 1.54)][::-1], [.03, .03, .12, .08, .03], n)
    kf = rounded([(.46, 1.54), (.46, zk + .05), (yh - .16, zk + .05), (yh, zk - .12), (yh, 1.54)][::-1], [.02, .14, .14, .03, .03], n)
    if k1 - k0 > .30:
        m.add(shell("COOLER COVER", "body", [(ks, SIDE, .46, yh, .03), (kf, FRONT, k0 - .1, k1 + .1, .03)], .03))
    # ---- what one sees on and beside them
    if m.near:
        yr = -(y0 + yh) / 2
        L = h1 - .62 - (h0 + .66)
        m.add(vents(((h1 - .62 + h0 + .66) / 2, yr, zh), (0, 0, 1), (1, 0, 0), L, .42, 13 if m.close else 7))
        m.add(vents((h0 + .40, -yh, 1.86), (0, -1, 0), (1, 0, 0), .50, .30, 9 if m.close else 5), vents((h1 - .52, -yh, 1.80), (0, -1, 0), (1, 0, 0), .62, .20, 7 if m.close else 4))
        for x in (h0 + .78, h1 - .95):
            m.add(seam((x, -yh - .0006, 1.58), (x, -yh - .0006, zh - .17), (0, -1, 0)))
        for x in (h0 + .74, h1 - .99):
            m.add(slab("LATCH", "black", rect(-.028, -.04, .028, .04, .012, 4) + [x + .085, 1.72], SIDE, -yh - .010, -yh + .002, .003))
        m.add(tube("GRAB RAIL", "blackpaint", [(h1 - .05, -y0 - .06, 1.60), (h1 + .075, -y0 - .06, 1.64), (h1 + .075, -y0 - .06, 2.10), (h1 - .20, -y0 - .06, zh - .10)], .015, 10))
        if k1 - k0 > .30:
            m.add(vents(((k0 + k1) / 2, yh, 1.80), (0, 1, 0), (1, 0, 0), min(k1 - k0 - .20, .70), .32, 9 if m.close else 5))
            m.add(tube("FILLER CAP", "black", [(k0 + .20, .66, zk - .01), (k0 + .20, .66, zk + .055)], [.050, .044], 24 if m.close else 12))
        badge(m, (h1 - .30, -yh, 2.02), (0, -1, 0), .07)
        signs(m, [("warn", .075, (x0 + .40, .90, 1.84), (0, 1, 0)), ("warn", .075, (x0 + .40, -.90, 1.84), (0, -1, 0)), ("round", .10, (x0, .45, 1.80), (-1, 0, 0))])
        for q in (1, -1):                                              # tail lamps in the weight
            m.add(slab("TAIL LAMP", "lens_red", rect(-.055, -.028, .055, .028, .010, 4) + [q * .37, 1.96], FRONT, x0 - .006, x0 + .02, .003))
            m.lamps.append(Lamp(f"tail_high.{'L' if q > 0 else 'R'}", "tail", (x0 - .010, q * .37, 1.96), (-1.0, 0, 0), .11, .056))
    m.box(x0, x0 + .74, .88, 1.55, 2.12)
    m.box(h0, h1, (yh - y0) / 2, 1.56, zh, -(yh + y0) / 2)
    m.box(px - .15, px + .9, y + .03, 1.55, pz + .10)


def drive(v, sort="diesel"):
    """The exhaust on the hood, or the plug to charge it with."""
    return (_exhaust if sort == "diesel" else _plug)(v)


@drawn("drive")
def _exhaust(m, v):
    x, y, z = v.exhaust
    m.add(tube("EXHAUST", "blackpaint", [(x, y, z - .02), (x, y, z + .30), (x - .04, y, z + .37), (x - .13, y, z + .40)], .045, 24 if m.close else 12 if m.near else 6))
    if m.near:
        m.add(slab("EXHAUST SHIELD", "zinc", K.circle(x, y, .075, 28), TOP, z - .004, z + .008, .002))


@drawn("drive")
def _plug(m, v):
    x, y = v.exhaust[0] + .53, -v.width / 2 + .02
    m.add(rbox("CHARGING PLUG", "black", (.17, .030, .13), (x, y - .004, 1.74), .014, 2 if m.near else 0))
    if m.near:
        m.add(rbox("CHARGE LAMP", "mark_green", (.06, .008, .012), (x, y - .021, 1.785), .002, 1))


# --------------------------------------------------------------------------------------------- the crossed legs
MOVES = (Move("legs", "Legs down", 0.0, 100.0, "%", 5.0),)
RAM = (.42, 1.30)                       # where a leg's cylinder hangs: across, up
EYE = (1.30, -.045)                     # … and where it holds the box: along it, across it


def ease(t) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def apart(v) -> float:
    return v.out if v.out is not None else dict(v.n).get("feet", 5.14)


def leg_at(far, p) -> tuple:
    """(the foot's pin from the leg's pin, the leg's angle in degrees, how high the machine is lifted) at ``p`` % down. The foot comes down on its place and
    stays there: while it carries, the leg grows by just what the machine rises, so its sole never rubs over the ground."""
    side, up = far / 2 + PIVOT, LIFT * lifted(p)
    if p >= TOUCH:
        down = HIGH0 + up - FOOT
        return math.hypot(side, down), -math.degrees(math.atan2(down, side)), up
    L = TUCK + (math.hypot(side, HIGH0 - FOOT) - TUCK) * ease((p - 5) / 65)
    stowed = HIGH0 + TUCK * math.sin(math.radians(STOWED))
    return L, math.degrees(math.asin((stowed + (FOOT - stowed) * ease(p / TOUCH) - HIGH0) / L)), 0.0


TOUCH = 78.0                            # at so many % its foot stands on the ground: from there on the legs lift


def lifted(p) -> float:
    return min(1.0, max(0.0, (p - TOUCH) / (100 - TOUCH)))


def rig(v, base) -> Rig:
    far = apart(v)
    nodes, puts, rams, marks = [], [], [], []
    half = lambda p: (leg_at(far, p["legs"])[0] - TUCK) / 2                                        # noqa: E731
    for k, e in enumerate(("front", "rear")):
        for s, t in ((1, "left"), (-1, "right")):
            i, end = f"{e[0]}{t[0]}", 1 if k == 0 else -1
            lane = (LANES[0] if s * end > 0 else LANES[1])
            X = lambda a: a if end > 0 else -v.wheelbase - a                                      # noqa: E731,B023
            x, at = X(lane[0]), (X(lane[0]), -s * PIVOT, HIGH0)
            nodes += [Node(f"leg_{i}", f"Outrigger, {e} {t}", base, at, "x", lambda p, at, s=s: s * leg_at(far, p["legs"])[1]),
                      Node(f"leg_{i}_2", f"Outrigger, {e} {t}, middle part", f"leg_{i}", at, "slide", lambda p, at: half(p), (0.0, float(s), 0.0)),
                      Node(f"leg_{i}_3", f"Outrigger, {e} {t}, inner part", f"leg_{i}_2", at, "slide", lambda p, at: half(p), (0.0, float(s), 0.0)),
                      Node(f"foot_{i}", f"Foot, {e} {t}", f"leg_{i}_3", (x, s * (TUCK - PIVOT), HIGH0), "x", lambda p, at, s=s: -s * leg_at(far, p["legs"])[1])]
            way = 1 if lane[1] > lane[0] else -1
            puts += [Put("cross_leg", {"part": 0, "ahead": round(abs(lane[1] - lane[0]), 4), "side": way * end * s}, f"leg_{i}", at, "leg", (1, s)), Put("cross_leg", {"part": 1, "ahead": 0.0, "side": 1}, f"leg_{i}_2", at, "leg", (1, s)),
                     Put("cross_leg", {"part": 2, "ahead": 0.0, "side": 1}, f"leg_{i}_3", at, "leg", (1, s)), Put("cross_foot", {}, f"foot_{i}", (x, s * (TUCK - PIVOT), HIGH0), "leg", (1, s))]
            rams.append(Ram(f"leg_{i}", f"Leg cylinder, {e} {t}", (base, (X(lane[1]), s * RAM[0], RAM[1])), (f"leg_{i}", (X(lane[1]), s * (EYE[0] - PIVOT), HIGH0 + EYE[1])), .031, (1.0, 0.0, 0.0)))
            marks += [(f"foot_{i}", (x + dx, s * (TUCK - PIVOT) + dy, HIGH0 - FOOT)) for dx in (-.17, .17) for dy in (-.16, .16)]
    return Rig([MOVES[0]], nodes, puts, rams, marks=marks)


LANES, MID = ((.948, 1.040), (.762, .854)), .855   # the two legs lie one behind the other: each one's middle, its cylinder's middle


def fits(v) -> list:
    most, least = 5.9, round(2 * (TUCK - PIVOT) + .8, 1)
    far = apart(v)
    return [(f"These legs put their feet {least:g} to {most:g} m apart, not {far:g}", ("out",))] if not least - 1e-6 <= far <= most + 1e-6 else []


@drawn("leg", limits=MOST["beam"])
@leaned("beam")
def leg(m, v):
    """The left leg lying to the left from its pin at 0. ``part`` 0 = the box with its cylinder's ear, 1 and 2 = what slides out."""
    n = 6 if m.close else 1
    h, w = ((.215, .105), (.170, .080), (.128, .056))[v.part]
    a, b = ((ROOT, BOX), (.08, BOX + .035), (.13, TUCK - .055))[v.part]
    mat = "body" if v.part == 0 else "blackpaint"
    o = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .012, n)
    co = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .012, 4 if m.close else 1)          # the collars' own, coarser
    t = .010
    ring = [rounded([(-w / 2 + t, -h / 2 + t), (w / 2 - t, -h / 2 + t), (w / 2 - t, h / 2 - t), (-w / 2 + t, h / 2 - t)], .006, 2)]
    if m.light and v.part < 2:
        m.add(light_tube("LEG BOX" if v.part == 0 else "LEG BEAM", mat, a, b, h, w, t, frame=XZ))
    elif v.part == 0 and m.near:                                      # hollow, bored through for its pin
        M = prism(cross(o), XZ, a, b) - prism(cross(ring[0]), XZ, a - .01, b + .01)
        m.add(solid("LEG BOX", mat, M - prism(cross(K.circle(0, 0, .041, 32 if m.close else 10)), YZ, -w, w), 24))
    else:
        m.add(slab("LEG BOX" if v.part == 0 else "LEG BEAM", mat, o, XZ, a, b, .003, holes=ring if m.near and v.part < 2 else ()))
    if v.part == 0:
        # The housing plate leaves only 2.5 mm on the inner pair of legs.
        lo, hi = -w / 2 - .001, w / 2 + .001
        m.add(turned("LEG BOSS", mat, [(.041, lo), (.041, hi), (.088, hi), (.088, lo), (.041, lo)], 32 if m.close else 10 if m.near else 6).moved(ACROSS))
        if m.near:
            c = slab("LEG COLLAR", mat, K.grown(co, .010), XZ, b - .10, b, .003 if m.close else 0, holes=[K.grown(co, -.002)] if m.close else (), seg=1)
            m.add(c)
            q = v.side                                               # the cylinder's fork stands out on this side
            y0, z0 = EYE
            m.add(tube("LEG EAR PIN", "castiron", [(q * (w / 2 - .004), y0, z0), (q * (v.ahead + .040), y0, z0)], .020, 18 if m.close else 10),
                  slab("LEG EAR", mat, K.circle(y0, z0, .042, 24 if m.close else 12), YZ, *sorted((q * (w / 2 - .002), q * (w / 2 + .008))), .002))
    elif v.part == 1 and m.near:
        m.add(slab("LEG COLLAR", mat, K.grown(co, .006), XZ, b - .03, b, .002 if m.close else 0, holes=[K.grown(co, -.002)] if m.close else (), seg=1))
    if m.near:                                                        # its end marked, and what stops it: a plate bolted over the mouth
        if v.part:
            g = -.0009
            m.add(slab("LEG BAND", "signal", K.grown(co, -g), XZ, b - .105 if v.part == 1 else b - .20, b - .040 if v.part == 1 else b - .135, 0, holes=[K.grown(co, -.002)]))
        else:
            m.add(slab("LEG STOP", "steel", rect(-.034, h / 2 + .008, .034, h / 2 + .030, .004, 1), XZ, b - .012, b, 0), *(p for x in (-.020, .020) for p in few(bolt((x, b, h / 2 + .019), (0, 1, 0), .010, washer=False))))
    if v.part == 2:                                                   # its end: two cheeks round the foot's pin
        for q in (1, -1):
            e = rounded([(b - .12, -h / 2), (TUCK, -.050), (TUCK + .045, 0), (TUCK, .050), (b - .12, h / 2)], [.004, .05, .045, .05, .004], 4 if m.close else 1)
            m.add(slab("LEG CHEEK", mat, e, YZ, *sorted((q * .016, q * .030)), .003 if m.close else 0))
        m.add(tube("FOOT PIN", "castiron", [(-.075, TUCK, 0), (.075, TUCK, 0)], .022, 18 if m.close else 8 if m.near else 5))


XZ = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1.0, 0]])         # u = x, v = z, depth = y
YZ = np.array([[0.0, 0, 1], [1, 0, 0], [0, 1, 0]])           # u = y, v = z, depth = x
ACROSS = np.array([[0.0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])


@drawn("leg", limits=MOST["beam"])
@leaned("beam")
def foot(m, v):
    """The foot under its pin at 0: a steel shoe on a rubber sole, two slanting ears."""
    n = 3 if m.close else 1
    m.add(slab("FOOT PLATE", "body", rect(-.17, -.16, .17, .16, .03, n), TOP, -FOOT + (.015 if m.near else 0), -FOOT + .033, .005))
    if m.near:
        m.add(slab("FOOT SOLE", "rubber", rect(-.164, -.154, .164, .154, .028, n), TOP, -FOOT, -FOOT + .016, 0))
    e = rounded([(-.135, -FOOT + .031), (-.045, .020), (0, .040), (.045, .020), (.135, -FOOT + .031)], [.004, .03, .035, .03, .004], n)
    for q in (1, -1) if m.near else ():
        m.add(slab("FOOT EAR", "body", e, YZ, *sorted((q * .040, q * .056)), .003 if m.close else 0))
    if m.near:
        for q in (1, -1):
            m.add(rbox("FOOT RIB", "body", (.085, .012, .024), (q * .098, 0, -FOOT + .044), .003, 1 if m.close else 0))


SIZES = ("wheelbase", "width", "tyre_r", "tyre_w", "rear", "arm", "n", "lifts")
MODULES = (
    Body("turret", "Upper part that turns", upper, budget=MOST["upper"], asks=SIZES, base="cross_chassis"), Shape("cross_chassis", "Frame under the ring", chassis, budget=MOST["lower"], asks=SIZES),
    Legs("cross", "Four crossed outriggers", None, asks=("legs", "leg_z", "width", "wheelbase", "n"), room=lambda v: .40, pairs=2, rig=rig, fits=fits, moves=MOVES, gives=("legs",), raises=lambda v: (LIFT, lambda p: lifted(p["legs"])),
         fields=(Number("out", "Feet apart", 3.0, 6.0, .05),)),
    Shape("cross_leg", "Outrigger", leg, budget=MOST["beam"], asks=("part", "ahead", "side")), Shape("cross_foot", "Foot", foot, budget=MOST["beam"], asks=()))
