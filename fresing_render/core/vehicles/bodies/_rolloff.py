"""Roll-off containers that are no open box (task 0893c; no Blender): flat, tank, workshop or closed box, one with a crane.

All of them stand on the same two runners, 1.06 m apart, with the same bale for the hook (``hook_lift.under`` / ``nose``). Places: d = 0 is the front wall, z = 0
the runners' underside."""
from __future__ import annotations

import numpy as np

from ..trailer_parts import revolve
from ..trailer_walls import ladder, manhole, suitcase, tank
from . import _goods as W, _loads as G
from ._open import HALF, full

F = .20                                     # the floor
Y = HALF - .025                             # half its width
HOOK = 1.57


def flat(s, v, C, crane=False):
    """A flat with a front wall and posts in pockets; loads of all kinds; or a crane behind its front wall."""
    s.box("ROLL SILL", "body", (0, C), (Y - .055, Y - .006), (F - .06, F + .012), .010, both=True)
    s.box("ROLL END", "body", (C - .05, C), (-Y + .056, Y - .056), (F - .10, F + .010), .010)
    z1 = HOOK + .10
    s.box("ROLL FRONT", "body", (0, .010), (-Y + .02, Y - .02), (F, z1 - .02), 0)
    s.box("ROLL FRONT RIM", "body", (-.03, .05), (-Y + .02, Y - .02), (z1 - .08, z1), .014)
    for q in (.24, Y - .06):
        s.box("ROLL FRONT POST", "body", (-.075, -.001), (q - .045, q + .045), (.02, HOOK + .04), .010, both=True)
    d0 = .15
    if crane:
        d0 = 1.35
        folded(s, d0 - .55)
    for d in np.linspace(d0 + .25, C - .25, max(2, round((C - d0) / 1.3))):                         # low posts one can pull out
        s.box("ROLL STAKE", "body", (d - .035, d + .035), (Y - .062, Y - .010), (F, F + .50), .008, both=True)
        if s.near:
            s.tube("LASHING RING", "steel", [(d + .20, Y - .004, F - .02), (d + .19, Y + .012, F - .09), (d + .27, Y + .012, F - .09), (d + .26, Y - .004, F - .02)], .008, 5, both=True)
    if v.cargo in W.GOODS:
        W.GOODS[v.cargo][2](s, d0, d0 + max(1.3, (C - .06 - d0) * full(v)), 2 * Y, F + .001)
    elif v.cargo != "empty":
        G.heap(s, d0, C - .10, Y - .30, F + .02, F + .75 * full(v), v.cargo)


def folded(s, d):
    """A small crane folded across the container: column, two arms, their cylinders, two props."""
    z = F
    s.box("CRANE BASE", "body", (d - .28, d + .28), (-Y + .02, Y - .02), (z + .001, z + .22), .012)
    s.add(revolve("CRANE COLUMN", "body", [(0, 0), (.20, 0), (.20, .10), (.15, .16), (.13, .95), (0, .95)], 28 if s.close else 12, "z").moved(t=(s.x(d), .30, z + .22)))
    s.box("CRANE BOOM", "body", (d - .11, d + .11), (-.92, .42), (z + 1.13, z + 1.36), .016)
    s.box("CRANE BOOM", "body", (d - .085, d + .085), (-.96, .30), (z + .84, z + 1.03), .014)
    s.box("CRANE BOOM INNER", "chassis", (d - .060, d + .060), (.301, .74), (z + .87, z + 1.00), .010)
    s.pin("CRANE PIN", d - .13, (-.93, -.83), z + 1.10, .035)
    s.side_plate("CRANE LINK", "body", [(d - .13, z + .86), (d + .13, z + .86), (d + .13, z + 1.36), (d - .13, z + 1.36)], (-1.02, -.965), both=False)
    s.tube("RAM", "chassis", [(d + .16, .16, z + .52), (d + .14, -.40, z + 1.10)], .055, 16 if s.close else 8)
    s.tube("RAM ROD", "chrome", [(d + .14, -.40, z + 1.10), (d + .13, -.62, z + 1.20)], .030, 12 if s.close else 6)
    s.tube("CRANE HOOK", "steel", [(d, .78, z + .93), (d, .80, z + .74), (d, .74, z + .66), (d, .68, z + .72)], .020, 8 if s.close else 4, spline=3 if s.close else 0)
    for q in (1, -1):
        s.box("CRANE PROP", "body", (d - .07, d + .07), (q * (Y - .12) - .07, q * (Y - .12) + .07), (z + .10, z + .86), .012)
        s.box("CRANE PROP FOOT", "steel", (d - .11, d + .11), (q * (Y - .12) - .10, q * (Y - .12) + .10), (z + .04, z + .09), .006)
    for k in range(5) if s.near else ():                                                            # levers
        s.tube("CRANE LEVER", "black", [(d - .18 + .07 * k, Y - .03, z + .30), (d - .18 + .07 * k, Y - .01, z + .46)], .009, 5)
    s.box("CRANE VALVE", "steel", (d - .22, d + .16), (Y - .14, Y - .03), (z + .22, z + .32), .008)


def tanked(s, v, C, h):
    """A tank with dished ends in a frame, a manhole, a walkway, a valve at the rear."""
    top = F + .10 + max(1.20, h + .30)
    n = 48 if s.close else 24 if s.near else 12
    o = suitcase(2.28, F + .08, top, n, 2.6)
    tank(s, [(.34, o), (C - .36, o)], .24)
    for d in np.linspace(.75, C - .75, 3):
        s.end_plate("TANK SADDLE", "body", [(-Y + .05, F), (Y - .05, F), (Y - .12, F + .42), (.62, F + .11), (-.62, F + .11), (-Y + .12, F + .42)], (d - .05, d + .05))
    for q in (.24, Y - .06):
        s.box("ROLL FRONT POST", "body", (-.075, -.001), (q - .045, q + .045), (.02, HOOK + .04), .010, both=True)
    s.box("ROLL FRONT", "body", (0, .012), (-Y + .02, Y - .02), (F, HOOK + .05), 0)
    manhole(s, C * .45, top - .05, .27)
    s.box("TANK WALK", "alu", (.55, C - .55), (.36, .72), (top - .010, top + .012), .004)
    ladder(s, C - .06, .55, F + .02, top + .02, .36)
    s.pin("TANK VALVE", C - .05, (-.09, .09), F + .22, .085, "steel")
    s.tube("TANK OUTLET", "steel", [(C - .20, 0, F + .30), (C + .0, 0, F + .22), (C + .06, 0, F + .22)], .055, 14 if s.close else 7)
    s.tube("TANK OUTLET CAP", "chrome", [(C + .06, 0, F + .22), (C + .085, 0, F + .22)], .070, 14 if s.close else 7)
    return top


def boxed(s, v, C, h, workshop):
    """A closed box of pressed sheet with two doors; as a workshop with a door, windows and a lamp on each side."""
    from ..trailer_walls import ribbed
    z1 = F + max(2.05, h)
    s.box("ROLL SILL", "body", (0, C), (Y - .055, Y - .006), (F - .05, F + .06), .010, both=True)
    s.box("ROLL RIM", "body", (0, C), (Y - .060, Y), (z1 - .09, z1), .012, both=True)
    for d in (.035, C - .035):
        s.box("ROLL POST", "body", (d - .035, d + .035), (Y - .075, Y - .001), (F + .04, z1 - .06), .012, both=True)
    a, b, lo, hi = (C * .40, C * .40 + .90, F + .06, F + 1.98) if workshop else (0, 0, 0, 0)
    for q in (1, -1):
        parts = [(.07, C - .07)] if not workshop or q < 0 else [(.07, a - .05), (b + .05, C - .07)]
        for u, w in parts:
            ribbed(s, "BOX WALL", "body", u, w, q * (Y - .012), F + .06, z1 - .07, both=False)
    if workshop:
        s.box("WORKSHOP DOOR", "body", (a, b), (Y - .055, Y - .015), (lo, hi), .006)
        s.box("DOOR FRAME", "alu", (a - .05, a), (Y - .060, Y - .004), (lo, hi), .004), s.box("DOOR FRAME", "alu", (b, b + .05), (Y - .060, Y - .004), (lo, hi), .004)
        s.box("DOOR FRAME", "alu", (a - .05, b + .05), (Y - .060, Y - .004), (hi, z1 - .07), .004)
        s.box("DOOR HANDLE", "steel", (a + .06, a + .20), (Y - .014, Y + .015), (F + 1.0, F + 1.03), .006)
        for u, side in ((C * .17, 1), (C * .82, 1), (C * .25, -1), (C * .70, -1)):                    # windows with a frame on the ribs
            f = lambda p, q_: tuple(sorted((side * p, side * q_)))                                 # noqa: E731
            s.box("WINDOW FRAME", "alu", (u - .42, u + .42), f(Y - .030, Y + .012), (F + 1.12, F + 1.72), .010)
            s.box("WINDOW GLASS", "glass", (u - .37, u + .37), f(Y + .012, Y + .0145), (F + 1.17, F + 1.67), 0)
            s.box("WINDOW BAR", "alu", (u - .012, u + .012), f(Y + .014, Y + .022), (F + 1.17, F + 1.67), 0)
        s.box("WORK LAMP", "black", (b + .25, b + .42), (Y - .01, Y + .07), (z1 - .24, z1 - .12), .010)
        s.box("STEP TREAD", "galv", (a + .12, b - .12), (Y - .02, Y + .20), (F - .13, F - .10), .004) if s.near else None
    s.box("ROLL FRONT", "body", (0, .012), (-Y + .05, Y - .05), (F, z1 - .02), 0)
    for q in (.24, Y - .10):
        s.box("ROLL FRONT POST", "body", (-.075, -.001), (q - .045, q + .045), (.02, z1 - .05), .010, both=True)
    s.box("ROLL ROOF", "body", (.0, C), (-Y + .055, Y - .055), (z1 - .035, z1 - .010), .006)
    for d in np.linspace(.4, C - .4, max(3, round(C / .7))) if s.near else ():
        s.box("ROOF RIB", "body", (d - .03, d + .03), (-Y + .10, Y - .10), (z1 - .010, z1 + .008), .004)
    return z1


def top_of(v):
    """How high it is above the runners' underside."""
    h = v.height or 1.5
    if v.kind in ("flat", "crane"):
        more = W.GOODS[v.cargo][1] if v.cargo in W.GOODS else 0
        return max(HOOK + .11, F + more + .02, F + 1.42 if v.kind == "crane" else 0, F + .92 if v.cargo not in W.GOODS and v.cargo != "empty" else 0)
    if v.kind == "tank":
        return F + .10 + max(1.20, h + .30) + .16
    return max(HOOK + .15, F + max(2.05, h) + .03)
