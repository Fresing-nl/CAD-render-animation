"""The low order picker (task 0891c): the drive with its console in front of him, a low step he stands on, the battery behind his back, the forks behind that.
He looks towards -x: the forks trail. Its step can go up, so he reaches the second shelf."""
from __future__ import annotations

import numpy as np

from ..machine_arm import Move, Node, Put
from ..machine_frame import Arm, Body, Shape
from . import _lift as L
from ._lift import FRONT, SIDE, TOP, circle, drawn, few, rbox, rect, rounded, shell, slab, soft, tube, turned
from .walkie import AA, ASKS, STANDS, buttons, lift_rig

DRIVE, STEP, STEP_Z = .52, .50, .140                          # the cowl's length, the step's, how high he stands


def zones(v):
    """x of the back, of the cowl's end, of the battery's front and end."""
    return v.rear, v.rear + DRIVE, v.rear + DRIVE + STEP, v.nose


@drawn("body")
def picker(m, v):
    X0, X1, X2, X3 = zones(v)
    y, h, x, r = v.width / 2 - .004, v.deck, -v.wheelbase, v.rear_r
    plan = soft([(X0, -y), (X3, -y), (X3, y), (X0, y)], [.20, .02, .02, .20])
    side = soft([(X0, .045), (X3, .045), (X3, .30), (X2 - .004, .30), (X2 - .03, .100), (X1 + .03, .100), (X1 - .03, .30), (X0, .30)], [.02, .01, .02, .02, .03, .03, .05, .03])
    m.add(shell("CHASSIS", "greypaint", [(plan, TOP, 0, 1), (side, SIDE, -2, 2)], .014, holes=[(circle(x, 0, r + .020, 32), TOP, -1, 1.985 * r + .008, .006)]))
    cowl = soft([(X0, .306), (X1 - .02, .306), (X1 - .09, .62), (X1 - .04, h - .07), (X1 - .08, h), (X0 + .19, h), (X0 + .06, h - .20), (X0 + .006, .60)], [.036, .036, .25, .06, .05, .12, .25, .30], 2)
    m.add(shell("DRIVE COVER", "body", [(soft([(X0, -y + .002), (X1, -y + .002), (X1, y - .002), (X0, y - .002)], [.20, .036, .036, .20]), TOP, 0, 2), (cowl, SIDE, -2, 2), (soft([(-y, .2), (y, .2), (y, h - .22), (y - .10, h + .003), (-y + .10, h + .003), (-y, h - .22)], [.01, .01, .25, .08, .08, .25]), FRONT, -9, 9)], .028))
    zb = 1.02
    m.add(shell("BATTERY BOX", "body", [(soft([(X2, -y + .002), (X3, -y + .002), (X3, y - .002), (X2, y - .002)], [.05, .032, .032, .05]), TOP, 0, 2), (soft([(X2, .306), (X3, .306), (X3, zb), (X2, zb)], [.032, .032, .032, .06], 2), SIDE, -2, 2)], .024))
    m.box(X0, X1, y, .05, h), m.box(X2, X3, y, .05, zb), m.box(X1, X2, y, .045, .10)
    if not m.near:
        return
    m.add(slab("KNEE PAD", "vinyl", soft([(-.23, .36), (.23, .36), (.21, .64), (-.21, .64)], .05), FRONT, X1 - .088, X1 - .052, .012).moved(None, (0, 0, 0)))
    m.add(slab("BATTERY LID", "plastic", rounded([(X2 + .07, -y + .05), (X3 - .025, -y + .05), (X3 - .025, y - .05), (X2 + .07, y - .05)], .03, 5), TOP, zb - .010, zb + .008, .005))
    m.two(few([slab("HANDLE POCKET", "dark", rect(X2 + .10, zb - .17, X2 + .21, zb - .13, .018, 4), SIDE, y - .003, y - .0008, 0)]))
    # the console he steers from
    m.add(slab("CONSOLE", "plastic", soft([(X0 + .21, -y + .12), (X1 - .10, -y + .10), (X1 - .10, y - .10), (X0 + .21, y - .12)], [.07, .03, .03, .07]), TOP, h - .010, h + .012, .007))
    buttons(m, X1 - .16, y - .17, h + .012)
    m.add(L.screen((X1 - .15, -y + .18, h + .040), (.55, 0, .83), .15, .095, (X1 - .19, -y + .18, h + .012)))
    m.add(L.post("GRAB BAR", "blackpaint", [(X0 + .155, -y + .15, h - .05), (X0 + .155, -y + .15, h + .13), (X0 + .155, y - .15, h + .13), (X0 + .155, y - .15, h - .05)], .028, .028, (1, 0, 0), .010, .06), slab("LIST HOLDER", "plastic", rounded([(-.12, h + .06), (.12, h + .06), (.12, h + .22), (-.12, h + .22)], .012, 4), FRONT, X0 + .170, X0 + .178, .002))
    # what holds the step: two rails up the battery's box
    for s in L.BOTH:
        m.add(slab("STEP RAIL", "blackpaint", rect(X2 - .012, s * .315 - .020, X2 + .004, s * .315 + .020, .003, 2), TOP, .18, .985, .002))
        m.add(turned("CASTOR", "poly_black", [(0, -.022), (.055, -.022), (.061, -.016), (.061, .016), (.055, .022), (0, .022)], 30).moved(t=(x + .04, s * (y - .085), .061)))
        L.tail(m, f"tail.{'L' if s > 0 else 'R'}", (X3 - .055, s * (y - .0015), .84), (0, s, 0), .035, .10, s, plain=True)
        m.add(L.seam((X0 + .21, s * (y - .002), .40), (X1 - .06, s * (y - .002), .40), (0, s, 0)), L.seam((X2 + .05, s * (y - .002), .40), (X3 - .02, s * (y - .002), .40), (0, s, 0)))
    L.badge(m, (X0 + .030, 0, .73), (-1, 0, .16), .055)
    L.signs(m, [("FR K%d" % round(v.lifts * 10), .052, ((X2 + X3) / 2 + .01, s * (y - .002), .64), (0, s, 0)) for s in L.BOTH] + [("warn", .045, (X3 - .07, y - .002, .47), (0, 1, 0)), ("round", .042, (X3 - .13, y - .002, .47), (0, 1, 0))])


@drawn("arm")
def step(m, v):
    """What he stands on, with the two cheeks that run up the rails. x = 0 its rear edge at the battery, it lies towards -x; z = 0 where his feet are."""
    d, w = v.long, v.wide / 2
    m.add(slab("STEP", "greypaint", rounded([(-d, -w), (0, -w), (0, w), (-d, w)], [.04, .01, .01, .04], 5), TOP, -.034, -.008, .004), slab("STEP MAT", "rubber", rounded([(-d + .018, -w + .018), (-.018, -w + .018), (-.018, w - .018), (-d + .018, w - .018)], [.03, .01, .01, .03], 5), TOP, -.010, .0, .003))
    if m.near:                                                        # the frame at his back, padded; it goes up with him
        m.add(L.post("BACK FRAME", "blackpaint", [(-.022, -.285, -.012), (-.022, -.285, .985), (-.022, .285, .985), (-.022, .285, -.012)], .024, .036, (1, 0, 0), .005, .07),
              shell("BACK PAD", "vinyl", [(soft([(-.25, .60), (.25, .60), (.235, 1.04), (-.235, 1.04)], [.05, .05, .09, .09]), FRONT, -.092, -.030)], .020, h=.008))
        m.two(slab("STEP CHEEK", "blackpaint", rounded([(-.20, -.012), (-.004, -.012), (-.004, .20), (-.045, .20)], [.01, .01, .02, .03], 4), SIDE, .345, .353, .002), rbox("STEP SHOE", "blackpaint", (.036, .012, .15), (.010, .343, .10), .003, 1))
    if m.close:
        m.add(*(rbox("FLOOR MAT RIB", "rubber", (.011, 2 * w - .10, .004), (-.05 - k * .042, 0, .001), .0015, 1) for k in range(int((d - .08) / .042))))
        m.add(*(slab("STEP EDGE", "signal", rect(-d + .06, s * w - .0005, -.03, s * w + .0005, 0, 1) if s < 0 else rect(-d + .06, w - .0005, -.03, w + .0005, 0, 1), TOP, -.028, -.014, 0) for s in L.BOTH))
    m.box(-d, 0, w, -.034, 0)


@drawn("arm")
def yoke(m, v):
    """The small handle he steers with, on its post; it looks at him (+x). 0 = where the post leaves the console."""
    if m.near:
        m.add(turned("YOKE POST", "plastic", [(0, .055), (.034, .055), (.040, .045), (.055, 0), (0, 0)], 30 if m.close else 14).moved(L.UP), tube("YOKE POST", "blackpaint", [(0, 0, .03), (.012, 0, .10)], .020, 14))
    if m.light:
        m.add(rbox("YOKE POST", "plastic", (.05, .06, .12), (0, 0, .05), 0, 0))
    a = np.radians(32)
    Z, X = np.array([np.sin(a), 0, np.cos(a)]), np.array([-np.cos(a), 0, np.sin(a)])
    m.add([p.moved(np.stack([Z, np.cross(X, Z), X], 1), (.012, 0, .10)) for p in L.tiller_head()])


def rig(v, b):
    r = lift_rig(v, b, frame="pallet_heel")
    X0, X1, X2, X3 = zones(v)
    r.nodes["step"] = Node("step", "Step", b, (X2 - .032, 0.0, STEP_Z), "slide", lambda p, at: p["step"])
    r.puts.append(Put("picker_step", {"long": round(STEP - .066, 3), "wide": round(v.width - .03, 3)}, "step", (X2 - .032, 0.0, STEP_Z), "arm"))
    at = (X1 - .215, 0.0, v.deck + .010)
    r.nodes["yoke"] = Node("yoke", "Steering handle", b, at, "z", lambda p, q: .72 * p.get("steer", 0.0))
    r.puts.append(Put("picker_yoke", {"r": .05}, "yoke", at, "arm"))
    r.marks += [("step", (X2 - .3, 0.0, STEP_Z)), (b, (X0 + .16, 0.0, 1.39))]
    r.moves = list(MOVES)
    return r


MOVES = (Move("lift", "Forks up", 0.0, .125, "m", .005, .04), Move("step", "Step up", 0.0, .80, "m", .01))
MODULES = (
    Body("picker", "Order picker", picker, asks=ASKS), Shape("picker_step", "Step he stands on", step, asks=("long", "wide")), Shape("picker_yoke", "Steering handle", yoke, asks=("r",)),
    Arm("picker_lift", "Lifts a hand's width, a step that goes up", None, asks=(*AA, "rear"), rig=rig, moves=MOVES, high=lambda v: 1.36, wide=.30, gives=("lifts_forks",), stands={**STANDS, "out": {"lift": 1.0, "step": 1.0}}))
