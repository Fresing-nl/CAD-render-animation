"""The reach stacker's boom (task 0891e): a welded box with wings for its two cylinders, the section that slides out of it, the bent head and what hangs
upright in it by two damping cylinders. Every section is drawn from the boom's pin at 0."""
from __future__ import annotations

import numpy as np

from .. import port_kit as X
from ..kit import FRONT, SIDE, TOP, cross, m3, prism, rbox, solid
from ..port_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from . import stacker_service as service
from ._kit import Arm, Bench, Move, Node, Put, Ram, Rig, Shape, hose

EAR = (2.70, 1.05)                      # the lifting cylinder's upper pin, from the boom's
HEEL = .60                              # inner box starts beyond the pin and doubler at the closed end
HANG = -.43                             # the hanging head's pin over the boom's
DROP = .47                              # from there down to the ring the frame turns on
IN = (.50, 1.20)                        # the inner section's under- and upper side
BLOCK = m3.Manifold.cube


def rig(old):
    def at(v, base):
        (x, _y, z), n = v.arm, dict(v.n)
        L, y = round(v.face - x, 3), n["ram_y"]
        P, tail = x + L, HEEL
        s = {"part": old, "sizes": (L, n["boom_wide"], y)}
        nodes = [Node("boom", "Boom", base, (x, 0.0, z), "y", lambda p, _a: p["raise"]), Node("boom_2", "Boom, second section", "boom", (x + tail, 0.0, z), "slide", lambda p, _a: p["extend"], (1.0, 0.0, 0.0)),
                 Node("hang", "Head that hangs level", "boom_2", (P, 0.0, z + HANG), "y", lambda p, _a: -p["raise"])]
        puts = [Put("port_boom_outer", s, "boom", (x, 0.0, z)), Put("port_boom_inner", s, "boom_2", (x, 0.0, z)), Put("port_boom_head", s, "boom_2", (P, 0.0, z)), Put("port_boom_hang", {"part": old}, "hang", (P, 0.0, z + HANG))]
        rams = [Ram(f"raise_{'l' if q > 0 else 'r'}", f"Lifting cylinder, {'left' if q > 0 else 'right'}", (base, (n["foot_x"], q * y, n["foot_z"])), ("boom", (x + EAR[0], q * y, z + EAR[1])), .145) for q in BOTH]
        rams += [Ram(f"damp_{'l' if q > 0 else 'r'}", f"Damping cylinder, {'left' if q > 0 else 'right'}", ("boom_2", (P + .40, q * .46, z + .98)), ("hang", (P + .60, q * .46, z + HANG - .20)), .055) for q in BOTH]
        lines = [hose(f"boom_hose_{k + 1}", "Hose to the boom", base, (base, (x + .46, -.12 + .08 * k, z - .46)), (.4, 0, .9), ("boom", (x + .42, -.12 + .08 * k, z + .22)), (.3, 0, -.95), .017, 1.10) for k in range(4)]
        lines += [hose(f"head_hose_{k + 1}", "Hose to the frame", "boom_2", ("boom_2", (P + .555, -.20 + .13 * k, z + .02)), (.9, 0, -.3), ("hang", (P + .50, -.20 + .13 * k, z + HANG - .155)), (.6, 0, .8), .014, 1.25) for k in range(4)]
        moves = [Move("raise", "Boom at", 0.0, n["most"], "°", .5, 14.0), Move("extend", "Boom out", 0.0, n["out"], "m", .05)]
        marks = [("boom", (x - .9, 0, z + 1.0)), ("boom", (x + EAR[0], 0, z + 1.32)), ("boom_2", (P + .05, 0, z + 1.22)), ("boom_2", (P + .56, 0, z + .92))]
        r = Rig(moves, nodes, puts, rams, lines, ("hang", (P, 0.0, z + HANG - DROP)), marks)
        if not old:
            service.fit(r, v, base)
        return r
    return at


# --------------------------------------------------------------------------------------------- its shapes
def paint(v):
    return "greypaint" if v.part else "body"


def lines_of(L) -> tuple:
    """The outer section's upper and under side: (x, z) from the rear to its mouth."""
    m = L - .62
    return [(-.95, .90), (-.55, 1.12), (1.0, 1.29), (2.7, 1.32), (4.6, 1.27), (m, 1.27)], [(-.95, .52), (-.62, .30), (.5, .235), (3.0, .235), (4.9, .43), (m, .43)]


@drawn
def outer(v):
    b, (L, W, y), mat = Bench(v), v.sizes, paint(v)
    m, h = L - .62, W / 2
    top, low = lines_of(L)
    near = X.near()
    b.add(*X.flat(X.box("BOOM", top, low, W, .014, .016, .022, mat, False)))
    if not near:
        b.add(X.slab("BOOM WING", mat, [(1.0, -h), (1.0, h), (2.35, y + .2), (3.05, y + .2), (4.7, h), (4.7, -h), (3.05, -y - .2), (2.35, -y - .2)], TOP, 1.0, 1.32, 0))
        b.boxes = [((m + .95, W, .9), ((m - .95) / 2, 0, .82))]
        return b.done()
    b.add(rbox("HOSE BLOCK", "castiron", (.085, .38, .075), (.415, 0, .250), .006 if K.close() else 0, 1))
    # ---- closed at the back, a frame round its mouth with wear pads
    b.add(X.slab("BOOM", mat, [(-.96, .53), (-.94, .53), (-.94, .89), (-.96, .89)], SIDE, -h + .02, h - .02, 0))
    ring = cross([(-h - .045, .385), (h + .045, .385), (h + .045, 1.315), (-h - .045, 1.315)]) - cross([(-h + .02, .45), (h - .02, .45), (h - .02, 1.25), (-h + .02, 1.25)])
    b.add(*(solid("BOOM COLLAR", mat, prism(ring, FRONT, a, a + .022), 40) for a in (m - .24, m - .022)))
    for q in BOTH:                                                    # ribs between the two rings
        for z in (.42, .85, 1.28):
            b.add(rbox("BOOM COLLAR", mat, (.20, .045 if z == .85 else .018, .018), (m - .13, q * (h + .012), z), 0, 0))
        # 1 mm to the sides and underside, 1.3 mm over the polished tracks.
        for zp in (.62, 1.08):
            b.add(rbox("WEAR PAD", "plastic", (.12, .049, .16), (m-.093, q*(h-.0545), zp), .003 if K.close() else 0, 1))
        for zp, thickness in ((1.226, .044), (.4755, .047)):
            b.add(rbox("WEAR PAD", "plastic", (.12, .16, thickness), (m-.093, q*.22, zp), .003 if K.close() else 0, 1))
    # ---- the eyes it turns on
    o = rounded([(-.60, .33), (-.21, .04), (-.18, -.21), (.18, -.21), (.21, .04), (.75, .26)], [.02, .16, .17, .17, .16, .02], pick(8, 3, 1))
    for q in BOTH:
        b.add(X.slab("BOOM EAR", mat, o, SIDE, *sorted((q * (h - .10), q * (h - .035))), pick(.006, 0, 0), seg=1), *X.boss("BOOM EAR", (0, q * (h - .055), 0), .070, .185, 0, mat))
        b.add(*X.shim((0, 0, 0), .11, .17, *sorted((q * (h + .016), q * (h + .034)))))
    b.add(tube("BOOM TUBE", mat, [(0, -h + .12, 0), (0, h - .12, 0)], .13, pick(24, 9, 5)))
    # ---- the wings with the cylinders' ears
    x, z = EAR
    w = y + .235
    plan = [(.85, h - .03), (2.25, w), (3.15, w), (4.75, h - .03)]
    for q in BOTH:
        o = K._ccw(np.array([(a, q * c) for a, c in plan]))
        b.add(X.slab("BOOM WING", mat, rounded(o, .06, pick(5, 2, 1)), TOP, 1.283, 1.305, pick(.005, 0, 0), seg=1))
        back = prism(cross(o), TOP, .70, 1.284) ^ BLOCK((3, 3, 2)).translate((2.28 - 3, -1.5, 0))          # closed behind the cylinder
        slope = prism(cross([(.80, 1.20), (2.4, .70), (2.4, 1.4), (.80, 1.4)]), SIDE, -3, 3)
        b.add(solid("BOOM WING", mat, back ^ slope, 30))
        ear = rounded([(2.24, 1.285), (2.24, .84), (x - .13, z - .19), (x + .15, z - .19), (3.10, 1.12), (3.55, 1.285)], [0, .10, .14, .14, .12, 0], pick(8, 3, 1))
        for e in BOTH:
            a = q * y + e * .185
            b.add(X.slab("CYLINDER EAR", mat, ear, SIDE, a - .020, a + .020, pick(.005, 0, 0), seg=1), *X.boss("CYLINDER EAR", (x, a, z), .034, .125, 0, mat))
        b.add(*X.pin("CYLINDER PIN", (x, q * y, z), .235, .075, q, 90, side=(q,)))
        r = .10                                                       # what stiffens its front end
        b.add(X.slab("BOOM WING", mat, [(3.10, 1.13), (3.12, 1.13), (3.12, 1.29), (3.10, 1.29)], SIDE, *sorted((q * (h - .02), q * (w - r))), 0))
    # ---- the tray with hoses along the left, pipes on the right, letters
    if L > 8:
        b.add(rbox("HOSE TRAY", "blackpaint", (m - 4.2, .13, .012), ((m + 3.7) / 2, h + .075, .60), 0, 0), rbox("HOSE TRAY", "blackpaint", (m - 4.2, .010, .16), ((m + 3.7) / 2, h + .140, .68), 0, 0))
        n = pick(4, 2, 1)
        for end in (3.75, m-.25):
            b.add(rbox("PIPE UNION", "castiron", (.08, .14, .12), (end, h+.062, .66), .003 if K.close() else 0, 1))
        b.add(*(tube("HOSE", "hose", [(3.75, h + .03 + .025 * k, .625 + .010 * k), (m - .25, h + .03 + .025 * k, .625 + .010 * k)], .012, pick(8, 4, 3)) for k in range(n)))
        b.add(*(rbox("TRAY FOOT", "blackpaint", (.05, .14, .05), (a, h + .06, .575), 0, 0) for a in np.linspace(4.2, m - .5, pick(6, 3, 1))))
    ink = "white" if v.part else "ink"                                # (readable on every paint)
    for q in BOTH:
        b.add(*X.written("FRESING", .30, ((m + 4.4) / 2 + .1, q * (h - .0155), 1.02), (0, q, 0), mat=ink))
    b.boxes = [((m + .95, W, .9), ((m - .95) / 2, 0, .82))]
    return b.done()


@drawn
def inner(v):
    """The section that slides, from the heel pads to the head."""
    b, (L, W, _y) = Bench(v), v.sizes
    w = W - .16
    z0, z1 = IN
    x0, x1 = HEEL, L - .60
    if not X.near():
        b.add(rbox("BOOM", "greypaint", (x1 - x0, w, z1 - z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2), 0, 0))
        return b.done()
    b.add(*X.flat(X.box("BOOM", [(x0, z1), (x1, z1)], [(x0, z0), (x1, z0)], w, .012, .014, .018, "greypaint", False)))
    for q in BOTH:
        b.add(rbox("HEEL SHOE", "plastic", (.18, .062, .36), (x0+.11, q*(w/2+.017), .85), .003 if K.close() else 0, 1))
    b.add(*few(*[rbox("SLIDE TRACK", "worn", (x1 - x0 - .4, .09, .003), ((x0 + x1) / 2, q * .24, z1 + .0012), 0, 0) for q in BOTH]))
    return b.done()


@drawn
def head(v):
    """The bent end of the inner section, x = 0 where the frame hangs."""
    b, (_L, W, _y) = Bench(v), v.sizes
    g, w = "greypaint", (W - .16) / 2
    near = X.near()
    o = rounded([(-.66, 1.215), (.14, 1.215), (.54, .93), (.50, .16), (.24, -.36), (.17, -.64), (-.17, -.64), (-.24, -.30), (-.42, .10), (-.66, .485)], [.01, .10, .10, .22, .20, .17, .17, .20, .20, .03], pick(8, 3, 1))
    core = rounded([(-.66, 1.20), (.13, 1.20), (.52, .92), (.48, .18), (.36, -.06), (-.34, -.06), (-.40, .11), (-.66, .50)], [.01, .10, .10, .2, .02, .02, .1, .03], pick(8, 3, 1))
    b.add(X.slab("BOOM HEAD", g, core, SIDE, -w + .03, w - .03, pick(.004, 0, 0), seg=1))
    for q in BOTH:
        b.add(X.slab("BOOM HEAD", g, o, SIDE, *sorted((q * (w - .055), q * (w + .004))), pick(.006, 0, 0), seg=1))
        if near:
            b.add(*X.boss("BOOM HEAD", (0, q * (w - .010), HANG), .055, .165, 0, g), *X.pin("HEAD PIN", (0, q * (w - .02), HANG), .085, .085, q, 100, side=(q,)))
            b.add(tube("DAMPER ARM", g, [(.40, q * (w - .02), .98), (.40, q * .555, .98)], .038, pick(16, 8, 4)), X.slab("DAMPER ARM", g, rounded([(.22, 1.10), (.28, .86), (.40, .90), (.46, .98), (.40, 1.06)], [.02, .02, .06, .06, .06], 4), SIDE, *sorted((q * (w + .002), q * (w + .035))), 0))
    b.boxes = [((1.1, 2 * w, .75), (-.06, 0, .82)), ((.5, 2 * w, .8), (0, 0, 0))]
    if near:
        b.add(rbox("BOOM HEAD PLATE", g, (.40, .34, .016), (-.30, 0, 1.216), .004, 1), *few(*[X.screw((-.30 + a * .16, c * .13, 1.224), (0, 0, 1), .016) for a in BOTH for c in BOTH]))
        b.add(*few(rbox("CAMERA", "plastic", (.12, .08, .07), (.56, 0, .62), .012, 4), X.turned("CAMERA GLASS", "gloss", [(0, 0), (.022, 0), (.022, .004), (0, .004)], 14).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), (.619, 0, .62))))
    b.add(*(rbox("HOSE PLATE", g, (.18, .50, .10), (.46, 0, .02), .008 if K.close() else 0, 1) for _k in (1,)))
    return b.done()


@drawn
def hang(v):
    """What stays level: the cross-block on the pin, the ring's housing with its two motors. 0 = the pin."""
    b, g = Bench(v), "greypaint"
    near = X.near()
    o = rounded([(-.13, .13), (.13, .13), (.20, -.10), (.44, -.24), (.44, -.36), (-.44, -.36), (-.44, -.24), (-.20, -.10)], [.12, .12, .06, .03, .01, .01, .03, .06], pick(8, 3, 1))
    b.add(X.slab("HANGING HEAD", g, o, SIDE, -.24, .24, pick(.008, 0, 0), seg=1))
    R = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])                 # what is turned about y stands about z
    prof = [(0, -DROP + .0015), (.60, -DROP + .0015), (.60, -DROP + .06), (.52, -DROP + .075), (.52, -.33), (0, -.33)]
    b.add(X.turned("RING HOUSING", g, prof, pick(48, 18, 8)).moved(R))
    if not near:
        return b.done()
    b.add(*few(*[X.screw((.56 * math.cos(a), .56 * math.sin(a), -DROP + .06), (0, 0, 1), .018) for a in np.radians(np.arange(0, 360, 15))]))
    for q in BOTH:                                                    # the motors with their gearboxes, the dampers' arms
        m = [(0, -.36), (.105, -.36), (.105, -.20), (.12, -.19), (.12, -.15), (.095, -.14), (.095, -.03), (.07, -.02), (.07, .08), (.055, .095), (0, .095)]
        b.add(X.turned("SLEW MOTOR", "blackpaint", m, pick(28, 12, 6)).moved(R, (-.22, q * .53, 0)))
        b.add(X.slab("DAMPER ARM", g, rounded([(.30, -.36), (.30, -.24), (.54, -.12), (.67, -.14), (.67, -.27), (.52, -.35)], [.01, .03, .06, .06, .06, .05], pick(6, 2, 1)), SIDE, *sorted((q * .33, q * .385)), pick(.005, 0, 0), seg=1))
        b.add(tube("DAMPER PIN", "castiron", [(.60, q * .36, -.20), (.60, q * .54, -.20)], .034, pick(14, 7, 4)))
    b.add(rbox("RING BRIDGE", g, (.30, .90, .04), (.30, 0, -.335), 0, 0), rbox("VALVE BLOCK", "blackpaint", (.16, .40, .14), (.50, 0, -.28), .008 if K.close() else 0, 1), *few(*[rbox("SOLENOID", "plastic", (.05, .05, .09), (.455, -.14 + .07 * k, -.19), .006, 1) for k in range(5)]))
    b.add(*few(*[tube("HOSE END", "zinc", [(.50, -.20 + .13 * k, -.215), (.50, -.20 + .13 * k, -.155)], .02, 6) for k in range(4)]))
    return b.done()


ASKS = ("part", "sizes")
MOVES = (Move("raise", "Boom at", 0.0, 65.0, "°", .5, 14.0), Move("extend", "Boom out", 0.0, 8.0, "m", .05))
STANDS = {"half": {"raise": .55, "extend": .25}, "up": {"raise": 1.0, "extend": 1.0}, "out": {"raise": .45, "extend": 1.0}}
WANTS = ("n", "arm", "face", "seat", "wheelbase", "floor", "rear_r", "rear_w", "tyre_r")
MODULES = (Arm("port_boom", "Boom of two sections", None, weight=5, asks=WANTS, rig=rig(0), moves=MOVES + service.MOVES, head="frame", high=lambda v: v.arm[2] + 1.32, stands=STANDS),
           Arm("port_boom_old", "Boom of two sections, dark", None, weight=1, asks=WANTS, rig=rig(1), moves=MOVES, head="frame", high=lambda v: v.arm[2] + 1.32, stands=STANDS),
           Shape("port_boom_outer", "Boom, first section", outer, asks=ASKS, budget=(11000, 1950, 280)), Shape("port_boom_inner", "Boom, second section", inner, asks=ASKS), Shape("port_boom_head", "Boom's head", head, asks=ASKS), Shape("port_boom_hang", "Hanging head", hang, asks=("part",)))
