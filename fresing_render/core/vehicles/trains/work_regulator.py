"""The ballast regulator (task 0907b): two axles, the engine in a hood in front, a cab of glass on top in the middle, under it the middle plough, folded up beside it the two side ploughs, a brush
of rubber hoses at the rear. x = 0 the body's middle, z from the rail.

What moves: ``plough`` (down) · ``arm_l`` / ``arm_r`` (a side plough's arm swings out), on it ``blade_l`` (its plate stays upright), on that ``wing_l1``, ``wing_l2`` · ``brush_box`` (down), in it
``brush`` (turns). How: ``core/track_work.py``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ... import track_work as W
from ..kit import FRONT, SIDE, TOP, rbox, rect, revolve, rounded, tube
from ..train_frame import Body, Field, Option
from ._kit import sized
from ._look import LIMITS, drawn
from ._works import RAIL_MAT, RAIL_Y, Works, cabin, front_grille
from .work_tamper import hatch

COLOURS = (("yellow", "Yellow"), ("red", "Red"), ("green", "Green"), ("grey", "Grey"), ("body", "As the body"))
COLOUR = {"yellow": "tap_yellow", "red": "tap_red", "green": "mark_green", "grey": "bogiegrey", "body": "body"}
UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)                # what is turned about y, set upright


@drawn
def regulator(v):
    s = Works(v, LIMITS["body"], 1, drop=("BOLT", "GREASE", "STICKER", "HOSE END", "PIN HEAD"))
    L, w, f, h = v.length / 2, v.wide / 2, v.floor, v.high
    unit, now = COLOUR[v.units], W.REGULATOR.pose(v.pose)
    c1 = v.front_x - 1.70
    c0 = c1 - 3.05
    s.boxes += [((L - c1, 2.1, 1.7), ((L + c1) / 2, 0, f + .85)), ((3.0, 2 * w - .1, h - f), ((c0 + c1) / 2, 0, (h + f) / 2)), ((2 * L, 2 * w, .3), (0, 0, f - .15))]
    frame(s, v, L, w, f, c0, c1)
    hood(s, v, c1 + .35, L - .55, f, h)
    house(s, v, c0, c1, w, f, h)
    rear(s, v, c0, L, w, f, h, unit)
    middle_plough(s, v, (c0 + c1) / 2 + .35, f, unit, now)
    side_ploughs(s, v, c0 - .12, w, f, unit, now)
    if v.brush == "yes":
        brush(s, v, -L + 1.05, w, f, unit, now)
    return s.ready()


def frame(s, v, L, w, f, c0, c1):
    """Two deep beams, a deck of grating on brackets, a railing round it, tanks between the axles' guides."""
    y, r = .92, v.pick(.004, 0, 0)
    a, b = v.rear_x, v.front_x
    s.slab("MAIN BEAM", "body", rounded([(-L, .99), (a - .8, .97), (a + .9, .97), (a + 1.2, .90), (b - 1.2, .90), (b - .9, .97), (b + .8, .97), (L, .99), (L, f - .02), (-L, f - .02)], .02, 1), SIDE, y - .012, y + .012, 0, both=True)
    for z in (.905, f - .03) if v.near else ():
        s.slab("BEAM FLANGE", "body", rect((a + 1.2 if z < 1 else -L), y - .07, (b - 1.2 if z < 1 else L), y + .07, 0), TOP, z - .010, z + .010, 0, both=True)
    g0, g1 = plough_place(v, c0 - .12)                                # here the side ploughs' arms go down: no deck
    runs = ((-L, g0 - .12), (g1 + .12, L))
    for p, q in runs:
        s.box("DECK EDGE", "body", (p, q), (w - .035, w - .02), (f - .10, f), 0, 0, both=True)
        s.box("DECK EDGE", "body", (p, q), (w - .09, w - .02), (f - .10, f - .09), 0, 0, both=True)
    for x in (g0 - .12, g1 + .12):
        s.box("DECK EDGE", "body", (x - .006, x + .006), (y, w - .02), (f - .10, f), 0, 0, both=True)
    if not v.near:
        for p, q in runs:
            s.box("WALKWAY", "galv", (p, q), (y, w - .03), (f - .035, f), 0, 0, both=True)
        s.box("DECK SHEET", "castiron", (-L, L), (-y, y), (f - .035, f - .004), 0, 0)
        return
    for x in np.arange(-L + .4, L, .95):
        if not g0 - .15 < x < g1 + .15:
            s.box("DECK BRACKET", "body", (x - .006, x + .006), (y, w - .03), (f - .10, f - .04), 0, 0, both=True)
        s.box("CROSS BEAM", "chassis", (x - .04, x + .04), (-y, y), (1.0, f - .05), 0, 0)
    s.box("DECK SHEET", "castiron", (-L + .02, L - .02), (-y, y), (f - .02, f - .004), 0, 0)
    for k in (1, -1):
        for p, q in runs:
            s.grating(p + .02, q - .02, *sorted((k * (y + .01), k * (w - .035))), f)
    for k in (1, -1):
        s.rails([(c1 + 1.15, k * (w - .06), f), (L - .62, k * (w - .06), f)], posts=1.3, high=1.0)
    # under the deck: fuel, air, a box of tools, the pipes along the beam
    s.both(M.slab("FUEL TANK", "chassis", rounded([(b + .95, .46), (b + 1.95, .46), (b + 1.95, .96), (b + .95, .96)], .07, v.pick(4, 2, 1)), SIDE, .30, 1.12, v.pick(.02, 0, 0)), tube("TANK CAP", "tap_red", [(b + 1.2, 1.10, .82), (b + 1.2, 1.17, .85)], .045, v.pick(14, 8, 5)))
    s.both(rbox("TOOL BOX", "body", (.62, .34, .40), (a + 1.32, 1.16, .74), .012, 1), M.slab("TOOL BOX DOOR", "body", rect(a + 1.05, .57, a + 1.59, .91, .012, 2), SIDE, 1.328, 1.338, r))
    for z in (1.08, 1.13, 1.18):
        s.both(tube("PIPE", "zinc", [(a - .5, y + .03, z), (b + .6, y + .03, z)], .010, v.pick(8, 5, 3)))
    s.both(*[rbox("PIPE CLIP", "blackpaint", (.03, .03, .16), (x, y + .03, 1.13), 0, 0) for x in np.arange(a, b, 1.2)])
    for k in (1, -1):
        s.ladder(c1 + .82, w, .42, f - .06, k=k, wide=.46, step=.26, grab=.92)
        s.put(words.strip("number", .15, 1.3, (c1 + 2.9, k * (y + .0125), 1.10), (0, k, 0), name="SIDE NUMBER", lift=.002))


def hood(s, v, x0, x1, f, h):
    """The engine's hood: doors with air slats along it, the cooler behind slats in front, exhaust and air filter on top."""
    w, top = 1.0, min(f + 1.78, h - .85)
    s.shell("HOOD", rounded([(-w, f), (w, f), (w, top - .16), (w - .16, top), (-w + .16, top), (-w, top - .16)], [0, 0, .06, .06, .06, .06], v.pick(4, 2, 1)), x0, x1, lining="", wall=.03)
    n = max(3, round((x1 - x0) / .95))
    e = np.linspace(x0 + .06, x1 - .06, n + 1)
    for i, (a, b) in enumerate(zip(e[:-1], e[1:])):
        hatch(s, v, a + .03, b - .03, f + .08, top - .20, w)
        s.louvre(a + .13, b - .13, f + (.75 if i % 2 else .95), top - .32, w + .007, pitch=.05)
    front_grille(s, x1, (-.74, f + .20, .74, top - .30))
    front_grille(s, x0, (-.60, f + .9, .60, top - .30), -1)
    if not v.near:
        s.box("EXHAUST", "castiron", (x0 + .9, x0 + 1.1), (.35, .55), (top, top + .5), 0, 0)
        return
    m = v.pick(26, 14, 6)
    s.put(M.turned("EXHAUST", "castiron", [(0, 0), (.13, 0), (.13, .42), (.10, .47), (.060, .47), (.060, .70), (.052, .70), (.052, .44), (0, .44)][::-1], m).moved(UP, (x0 + 1.15, .45, top - .01)),
          M.turned("EXHAUST GUARD", "galv", [(.145, .05), (.150, .05), (.150, .40), (.145, .40)][::-1], m).moved(UP, (x0 + 1.15, .45, top)),
          M.turned("AIR FILTER", "blackpaint", [(0, 0), (.05, 0), (.05, .22), (.16, .24), (.17, .27), (.17, .42), (.15, .46), (0, .48)][::-1], m).moved(UP, (x0 + 1.9, -.45, top - .01)))
    s.box("HOOD HATCH", "body", (x1 - 1.7, x1 - .4), (-.55, .55), (top - .01, top + .03), .01, 1)
    for x in (x0 + .5, x1 - .3):
        s.both(tube("LIFT EYE", "zinc", [(x - .05, .62, top - .01), (x - .05, .62, top + .06), (x + .05, .62, top + .06), (x + .05, .62, top - .01)], .011, 8, spline=2))
    s.sign("warn", .13, x0 + .30, f + .55, w + .008)
    s.work_lamp("ahead", (x1 - .06, .62, top + .10), (1, 0, -.2))


def house(s, v, c0, c1, w, f, h):
    """The cab: up on a base, so that they see over the hood and down on the ploughs."""
    z0 = f + .52
    k = w - .10
    s.box("CAB BASE", "body", (c0 + .12, c1 - .12), (-k + .08, k - .08), (f, z0 + .01), 0, 0)
    s.logo += [(q, (c0 + c1) / 2, z0 + .42, 1.0, .40, k + .001) for q in (1, -1)]
    cabin(s, c0, c1, .30, .34, k, z0, h - .07, z0 + .92, panes=(2, 2), sides=((c0 + .42, c0 + 1.42),), doors=((1, c1 - 1.32, c1 - .55), (-1, c1 - 1.32, c1 - .55)), roof={"grey": "roofgrey", "white": "plate_white", "body": "body"}[v.roof],
          over=.22, seats=((c1 - 1.05, .55, 1), (c0 + 1.0, -.55, -1)))
    if not v.near:
        return
    s.louvre(c0 + .3, c0 + 1.2, f + .08, f + .44, k - .08, pitch=.05)
    for q in (1, -1):                                                 # up to the cab's door: two steps, a platform, bars
        s.grating(c1 - 1.40, c1 - .45, *sorted((q * (k - .01), q * (w - .02))), z0 - .26)
        for u in (c1 - 1.50, c1 - .42):
            s.bar("GRAB RAIL", RAIL_MAT, [(u, q * k, z0 + .2), (u, q * (k + .07), z0 + .24), (u, q * (k + .07), z0 + 1.35), (u, q * k, z0 + 1.39)], .015, spline=2)
    s.beacon((c1 - .55, .75, h - .02), "beacon_1")
    s.beacon((c0 + .50, -.75, h - .02), "beacon_2")
    s.box("AIR CONDITION", "plate_white", ((c0 + c1) / 2 - .5, (c0 + c1) / 2 + .45), (-.48, .48), (h - .02, h + .14), .05, 2)
    for x, d in ((c1 - .18, 1), (c0 + .14, -1)):
        s.work_lamp(f"work_{'a' if d > 0 else 'b'}", (x, w - .30, h - .16), (d, 0, -.8))


def rear(s, v, c0, L, w, f, h, unit):
    """The deck behind the cab: a small hopper for stones or oil tank and valves, a railing, a ladder."""
    a, b = -L + .35, c0 - .30
    if v.hopper == "yes":
        x0, x1, top = a + .55, b - .55, min(h - .55, f + 1.75)
        for k in (1, -1):
            s.put(M.slab("HOPPER WALL", "body", [(k * .55, f + .30), (k * .60, f + .30), (k * 1.18, f + .85), (k * 1.18, top), (k * 1.13, top), (k * 1.13, f + .87)][::k], FRONT, x0, x1, 0))
            e = (x1, x1 - .05) if k > 0 else (x0, x0 + .05)
            s.put(M.slab("HOPPER END", "body", [(-.60, f + .30), (.60, f + .30), (1.16, f + .85), (1.16, top), (-1.16, top), (-1.16, f + .85)], FRONT, *sorted(e), 0))
        s.put(M.slab("HOPPER FLOOR", "hopper_steel", rect(x0, -.60, x1, .60, 0), TOP, f + .28, f + .31, 0))
        if v.near:
            for x in np.linspace(x0 + .06, x1 - .06, 5):
                s.both(M.slab("HOPPER RIB", "body", [(.58, f + .28), (.68, f + .28), (1.25, f + .82), (1.25, top), (1.17, top), (1.17, f + .86)], FRONT, x - .02, x + .02, 0))
            s.bar("HOPPER RIM", "body", [(x0, 1.19, top), (x1, 1.19, top)], .035, both=True, n=(10, 6, 4))
            s.box("HOPPER BELT", "rubber", (x0 - .1, x1 + .1), (-.40, .40), (f + .12, f + .20), 0, 0)
            for x in (x0 + .1, x1 - .1):
                s.both(rbox("HOPPER LEG", "body", (.08, .08, .60), (x, .62, f + .30), .006, 1))
            from ._wagon_goods import stones
            s.put(stones(v, x0 + .06, x1 - .06, 1.12, f + .9, top - .22, seed=4))
    elif v.near:
        m = (a + b) / 2
        s.put(M.slab("OIL TANK", "body", rect(m - .2, f, m + 1.1, f + 1.05, .05, 3), SIDE, -.85, .10, v.pick(.03, 0, 0)), M.slab("OIL COOLER", "black", rect(m - 1.35, f + .05, m - .45, f + 1.15, .02, 2), SIDE, -.75, -.45, 0), rbox("VALVE BLOCK", "zinc", (.95, .30, .26), (m - .4, .55, f + .48), .01, 1), rbox("VALVE FRAME", "blackpaint", (.9, .26, .35), (m - .4, .55, f + .17), .01, 1))
        for i in range(v.pick(7, 4, 0)):
            x = m - .78 + i * .76 / v.pick(6, 3, 1)
            s.put(rbox("VALVE", "blackpaint", (.06, .10, .15), (x, .55, f + .68), .008, 1), M.hose([(x, .70, f + .50), (x, .84, f + .40), (x - .1, .90, f + .15), (x - .2, .90, f - .05)], .014, ends=v.close))
        s.put(tube("OIL FILTER", "blackpaint", [(m + .2, -.4, f + 1.05), (m + .2, -.4, f + 1.28)], .07, v.pick(18, 10, 5)), tube("OIL FILTER", "blackpaint", [(m + .6, -.4, f + 1.05), (m + .6, -.4, f + 1.28)], .07, v.pick(18, 10, 5)))
    if v.near:
        for k in (1, -1):
            s.rails([(-L + .04, k * (w - .06), f), (-L + 1.5, k * (w - .06), f)], posts=.9, high=1.0)
            s.work_lamp(f"rear_{k}", (-L + .10, k * .9, f + 1.10), (-1, 0, -.5), both=False)


def middle_plough(s, v, x, f, unit, now):
    """Four blades that cross over the rails like an X, tunnels over the rails between them, a frame with two posts that a ram pushes down."""
    d = W.REGULATOR.plough
    z = d + .02                                                      # the blades' lower edge when it is up; at work just above the rails
    if v.near:
        s.both(tube("PLOUGH POST", "chrome", [(x, .42, .55), (x, .42, f - .04)], .045, v.pick(20, 10, 5)), rbox("PLOUGH GUIDE", "chassis", (.20, .22, .34), (x, .42, f - .20), .01, 1))
        s.put(M.ram("PLOUGH RAM", (x, 0, f - .06), (x, 0, z + .42 - d * now["plough"]), .055, d + .05, mat="blackpaint"))
    with s.move("plough", (x, 0, z), "slide", (0, 0, -d), now["plough"]):
        s.box("PLOUGH FRAME", unit, (x - .95, x + .95), (-.10, .10), (z + .30, z + .46), .012, 1)
        s.box("PLOUGH FRAME", unit, (x - .10, x + .10), (-1.22, 1.22), (z + .32, z + .48), .012, 1)
        for k in (1, -1):
            for j in (1, -1):                                         # a blade from the middle out to the side, slanting forwards or back
                a, b = np.array([x + j * .16, k * .06]), np.array([x + j * 1.02, k * 1.30])
                u = np.append((b - a) / np.linalg.norm(b - a), 0)
                N = np.cross(u, [0, 0, 1.0])
                F, L = np.stack([u, [0, 0, 1.0], N], 1), float(np.linalg.norm(b - a))
                at = lambda y: (y - .06) / 1.24 * L                                                                     # noqa: E731
                q0, q1 = at(RAIL_Y - .10), at(RAIL_Y + .10)
                o = [(0, -.16), (q0, -.16), (q0, .11), (q1, .11), (q1, -.16), (L, -.20), (L, .46), (L - .10, .54), (.10, .54), (0, .46)]
                s.put(M.slab("PLOUGH BLADE", unit, o, F, -.012, .012, v.pick(.004, 0, 0)).moved(t=(*a, z)))
                if v.near:                                             # the lower edge is worn bright, on both faces
                    for lo, hi in ((0, q0 - .004), (q1 + .004, L)):
                        s.put(M.slab("PLOUGH EDGE", "worn", rect(lo, -.165 if hi < L else -.205, hi, .02, 0), F, -.017, .017, v.pick(.003, 0, 0)).moved(t=(*a, z)))
                    s.bolts([np.array([*a, z]) + F @ np.array([t, -.05, side * .017]) for t in np.linspace(.08, L - .08, 6) if not q0 - .03 < t < q1 + .03 for side in (1, -1)], (*(N[:2]), 0), .018)
            s.box("RAIL TUNNEL", unit, (x - .62, x + .62), (k * RAIL_Y - .105, k * RAIL_Y + .105), (z + .10, z + .125), 0, 0)
            for y in (-.10, .10):
                s.box("RAIL TUNNEL", unit, (x - .62, x + .62), (k * RAIL_Y + y - .008, k * RAIL_Y + y + .008), (z - .12, z + .12), 0, 0)


def plough_place(v, x1):
    """From where to where the side ploughs' two arms are."""
    x0 = max(v.rear_x + .95, x1 - 3.7)
    m, half = (x0 + x1) / 2, (x1 - x0) / 2 * .56
    return m - half * .62, m + half * .62


def side_ploughs(s, v, x1, w, f, unit, now):
    """On each side an arm of two bars with the plate at its end: folded up beside the deck; out and down on the slope of the ballast at work."""
    G = W.REGULATOR
    x0 = max(v.rear_x + .95, x1 - 3.7)
    m, half = (x0 + x1) / 2, (x1 - x0) / 2 * .56
    zp, yp, arm = f - .12, w - .37, 1.16
    ye, ze = w - .30, zp + arm                                        # the arm's end when folded: upright, just inside the plate
    n = v.pick(18, 10, 5)
    for k, side in ((1, "l"), (-1, "r")):
        put = lambda *ps: s.put([q if k > 0 else q.mirrored() for p in ps for q in ([p] if not isinstance(p, (list, tuple)) else p)])      # noqa: B023,E731
        with s.move(f"arm_{side}", (m, k * yp, zp), "x", -k * G.arm, now["arm"]):
            for q in (-half * .62, half * .62):
                put(M.slab("PLOUGH ARM", unit, rounded([(yp - .07, zp - .08), (yp + .07, zp - .08), (ye + .055, ze + .06), (ye - .055, ze + .06)], .05, v.pick(4, 2, 1)), FRONT, m + q - .055, m + q + .055, v.pick(.008, 0, 0)))
            put(tube("PLOUGH ARM TUBE", unit, [(m - half * .62, (yp + ye) / 2, zp + .55), (m + half * .62, (yp + ye) / 2, zp + .55)], .055, n))
            with s.move(f"blade_{side}", (m, k * ye, ze), "x", -k * G.blade, now["blade"]):
                yb = ye + .13
                o = rounded([(m - half, ze - .98), (m + half, ze - .98), (m + half, ze + .02), (m - half, ze + .02)], .03, 2)
                put(M.slab("SIDE BLADE", unit, o, SIDE, yb - .010, yb + .010, v.pick(.004, 0, 0)))
                if v.near:
                    put(M.slab("SIDE BLADE EDGE", "worn", rect(m - half, ze - 1.00, m + half, ze - .86, 0), SIDE, yb - .016, yb + .016, v.pick(.003, 0, 0)))
                    for q in np.linspace(-half + .1, half - .1, 5):
                        put(M.slab("BLADE RIB", unit, [(yb, ze - .84), (yb - .07, ze - .74), (yb - .07, ze - .10), (yb, ze - .02)], FRONT, m + q - .008, m + q + .008, 0))
                    put(rbox("BLADE BAR", unit, (2 * half - .1, .06, .09), (m, yb - .05, ze - .02), .008, 1), rbox("BLADE BAR", unit, (2 * half - .1, .06, .09), (m, yb - .05, ze - .62), .008, 1))
                    s.striped(np.asarray(rect(m - half + .04, ze - .13, m + half - .04, ze - .02, 0)), SIDE, k * (yb + .0105), .10)
                for j, e in ((1, 1), (2, -1)):
                    xh = m + e * (half + .02)
                    with s.move(f"wing_{side}{j}", (xh, k * yb, ze), "z", -k * e * G.wing if e > 0 else k * G.wing, now["wing"]):
                        lw = (x1 - x0) / 2 - half - .02
                        o = rounded([(xh, ze - .98), (xh + e * lw, ze - .90), (xh + e * lw, ze - .22), (xh, ze + .02)][::e], .03, 2)
                        put(M.slab("PLOUGH WING", unit, o, SIDE, yb - .010, yb + .010, v.pick(.004, 0, 0)))
                        if v.near:
                            put(M.slab("PLOUGH WING EDGE", "worn", [(xh, ze - 1.00), (xh + e * lw, ze - .92), (xh + e * lw, ze - .78), (xh, ze - .86)][::e], SIDE, yb - .016, yb + .016, v.pick(.003, 0, 0)), *[tube("WING HINGE", "castiron", [(xh, yb - .02, ze + a), (xh, yb - .02, ze + a + .14)], .022, n) for a in (-.20, -.55, -.90)])
        if v.near:                                                     # its bearing on the beam, the ram that swings it
            put(tube("ARM SHAFT", "castiron", [(m - half * .62 - .12, yp, zp), (m + half * .62 + .12, yp, zp)], .045, n))
            for q in (-half * .62, half * .62):
                for d in (-.10, .10):
                    put(M.slab("ARM BRACKET", "body", [(.90, zp - .10), (yp + .06, zp - .07), (yp + .06, zp + .06), (.90, zp + .10)], FRONT, m + q + d - .012, m + q + d + .012, 0))


def brush(s, v, x, w, f, unit, now):
    """A box as wide as the track with a turning shaft full of thick rubber hoses that sweeps the sleepers clean; the belt behind it throws the stones aside."""
    d, r = W.REGULATOR.brush, .44
    z = r - .13 + d                                                   # the shaft when it is up
    a, wide = .56, w - .12
    n = v.pick(24, 12, 6)
    if v.near:
        for k in (1, -1):
            s.put(M.ram("BRUSH RAM", (x + .05, k * 1.0, f - .02), (x + .05, k * 1.0, z + .42 - d * now["brush_box"]), .045, d + .05), M.slab("BRUSH LINK", unit, rounded([(x + .45, z + .10), (x + 1.35, .86), (x + 1.40, .98), (x + .45, z + .24)], .04, 3), SIDE, *sorted((k * .82, k * .86)), 0) if now["brush_box"] == 0 else [])
    with s.move("brush_box", (x, 0, z), "slide", (0, 0, -d), now["brush_box"]):
        hood_ = [(x - a, z - .10), (x - a, z + .22), (x - a + .22, z + .44), (x + a - .22, z + .44), (x + a, z + .22), (x + a, z - .10)]
        inner = [(x + a - .012, z - .10), (x + a - .012, z + .215), (x + a - .225, z + .428), (x - a + .225, z + .428), (x - a + .012, z + .215), (x - a + .012, z - .10)]
        s.slab("BRUSH BOX", unit, hood_ + inner, SIDE, -wide, wide, 0)
        for k in (1, -1):
            s.slab("BRUSH BOX END", unit, hood_, SIDE, k * wide, k * (wide - .012), 0)
            if v.near:
                s.put(M.turned("BRUSH MOTOR", "blackpaint", [(0, 0), (.09, 0), (.09, .10), (.06, .13), (.06, .16), (0, .16)][::-1], n).moved(np.diag([1.0, k, 1.0]), (x, k * wide, z)))
                s.bolts([(x + .13 * np.cos(q), k * (wide + .001), z + .13 * np.sin(q)) for q in np.arange(6) * np.pi / 3], (0, k, 0), .016)
                s.striped(np.asarray([(x - a + .03, z - .08), (x - a + .15, z - .08), (x - a + .15, z + .20), (x - a + .03, z + .20)]), SIDE, k * (wide + .0008), .07)
        if v.near:
            for q in np.linspace(-wide + .3, wide - .3, 5):
                s.box("BRUSH BOX RIB", unit, (x - a + .20, x + a - .20), (q - .01, q + .01), (z + .43, z + .50), 0, 0)
            s.box("BRUSH APRON", "rubber", (x + a - .006, x + a + .006), (-wide + .02, wide - .02), (z - .38, z - .06), 0, 0)
        with s.move("brush", (x, 0, z), "y", 360.0):
            s.put(tube("BRUSH SHAFT", "castiron", [(x, -wide + .03, z), (x, wide - .03, z)], .11, n))
            g = np.random.default_rng(6)
            rows, across = v.pick(10, 8, 6), v.pick(30, 16, 5)
            m = v.pick(6, 4, 3)
            for i in range(rows):
                for j in range(across):
                    y = -wide + .10 + (2 * wide - .20) * (j + .5 * (i % 2)) / (across - .5)
                    if abs(abs(y) - RAIL_Y) < .05 and v.near:            # (over the rails they are shorter)
                        q = r - .15
                    else:
                        q = r
                    t = 2 * np.pi * i / rows + g.normal(0, .05)
                    e = np.array([np.cos(t), g.normal(0, .02), np.sin(t)])
                    s.put(tube("BRUSH HOSE", "hose", [np.array([x, y, z]) + e * .09, np.array([x, y, z]) + e * q], v.pick(.019, .026, .06), m))


FIELDS = (
    Field("pose", "Its tools", (Option("travel", "Up, for travelling", 5), Option("work", "Down on the ballast", 1)), True), Field("brush", "Brush at the rear", (Option("yes", "Yes", 5), Option("no", "No", 1)), True),
    Field("hopper", "On the deck behind", (Option("no", "Oil tank and valves", 3), Option("yes", "Hopper for stones", 3)), True), Field("units", "Colour of ploughs and brush", tuple(Option(*q) for q in COLOURS), False),
    Field("roof", "Cab's roof", (Option("white", "White"), Option("grey", "Dark grey"), Option("body", "As the body")), False))
MOVING = {"plough": "Middle plough", "brush_box": "Brush, down", "brush": "Brush, turning",
          **{f"{a}_{k}": f"{b}, {c}" for k, c in (("l", "left"), ("r", "right")) for a, b in (("arm", "Side plough"), ("blade", "Side plough's plate"))}, **{f"wing_{k}{i}": f"Side plough's {a} wing, {c}" for k, c in (("l", "left"), ("r", "right")) for i, a in ((1, "front"), (2, "rear"))}}
ASKS = ("length", "wide", "floor", "high", "front_x", "rear_x")
MODULES = (
    Body("regulator", "Ballast regulator", regulator, version=1, weight=4, kinds=("rail_work",), length=(15.0, 20.0, .1, 17.2), over=4.1, says=("number", "mark"), mass=lambda v: 1.6 * v.length, moving=MOVING, zone=1,
         above=lambda v: 0.16, usual={"gear": "works_axle", "head": "rail_end", "tail": "rail_end", "body_across": 2.95, "body_bed": 1.24, "body_top": 3.95}, waist=lambda v: v.bed + .6,
         **{**sized(ASKS, across=(2.6, 3.1), bed=(1.15, 1.4), top=(3.6, 4.25), fields=FIELDS), "close": True}),
)
