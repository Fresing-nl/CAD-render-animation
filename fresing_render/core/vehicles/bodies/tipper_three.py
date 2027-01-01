"""Three-way tipper (task 0883h): to the rear and to both sides, on a ram under its floor; every wall can open."""
import numpy as np

from ..kit import FRONT, Door, plate
from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import BARE, HALF, OVER_THE_REAR, SUB, Bed, arms, cargo, headboard, ram, revolve, side_panel, subframe, tipped
from .tipper import gate

TILT, SIDE_TILT = 48.0, 40.0
BALL = (.80, SUB + .12)                    # (on a truck) the four ball sockets: y, z
FLOOR = SUB + .30
W = 2 * HALF


def ball(half):
    return half - .475, SUB + .12


def make(v, W=W, h=None, FLOOR=FLOOR, more=None, equipment=None):
    """``W``, ``h``, ``FLOOR``: a van's is narrower and lower; ``more(s)`` draws what else stands on it (task 0887e)."""
    s, L, h, HALF = Bed(v), v.length, h or v.height or .80, W / 2
    BALL = ball(HALF)
    side = {"left": 1, "right": -1}.get(v.pose, 0)
    subframe(s, .05, L - .06)
    arms(s, L, y=HALF - .145)
    ends = (.35, L - .35)
    if equipment:
        equipment.pivots(s, HALF, FLOOR)
    for d in (() if equipment else ends):                                                                 # a cross tube with a ball on each end
        s.pin("BALL TUBE", d, (-BALL[0], BALL[0]), BALL[1], .045)
        s.add(revolve("TIP BALL", "steel", [(0, -.06), (.04, -.048), (.06, -.015), (.06, .015), (.04, .048), (0, .06)], 18, "z").moved(t=(s.x(d), BALL[0], BALL[1])), both=True)
        s.side_plate("BALL BRACKET", "chassis", [(d - .10, .01), (d + .10, .01), (d + .06, BALL[1]), (d - .06, BALL[1])], (BALL[0] - .36, BALL[0] - .10))
        s.box("BALL SOCKET", "body", (d - .085, d + .085), (BALL[0] - .085, BALL[0] + .085), (BALL[1] + .015, FLOOR - .10), .012, both=True, node="tip")
    # the bridge: a frame of two long beams with cross beams
    y = HALF
    s.box("BRIDGE BEAM", "body", (.06, L - .06), (BALL[0] - .06, BALL[0] + .06), (FLOOR - .10, FLOOR - .013), .008, both=True, node="tip")
    for d in np.arange(.22, L - .1, .40 if s.near else 1.5):
        s.box("BRIDGE BEARER", "body", (d - .03, d + .03), (-y + .06, y - .06), (FLOOR - .085, FLOOR - .013), .004, node="tip")
    s.box("TIPPER FLOOR", "body", (.04, L - .02), (-y + .05, y - .05), (FLOOR - .012, FLOOR), 0, node="tip")
    s.box("BRIDGE SILL", "body", (.02, L), (y - .06, y - .004), (FLOOR - .12, FLOOR + .004), .012, both=True, node="tip")
    s.box("BRIDGE END", "body", (L - .05, L), (-y + .061, y - .061), (FLOOR - .12, FLOOR + .004), .010, node="tip")
    n0 = s.count
    if not equipment:
        headboard(s, W, FLOOR, max(h + .35, 1.1), mat="body", post="body")
    for p in s.m.parts[n0:]:
        p.node = "tip"
    # corner posts, a middle post on long ones
    n = 1 if L < 5.6 else 2
    at = np.linspace(.10, L - .06, n + 1)
    z, mat = FLOOR + .012, {"steel": "body", "alu": "alu"}[v.look]
    for d in at[1:]:
        s.box("CORNER POST", "body", (d - .05, d + .05), (y - .085, y - .005), (z, z + h + .10), .012, both=True, node="tip")
    for k in range(n):
        a, b = float(at[k]) + (.012 if k == 0 else .06), float(at[k + 1]) - .06
        for q in (1, -1):
            since = s.count
            if v.look == "alu":
                side_panel(s, a, b, y - (.008 if equipment else .028), z, h, mat, "tip", side=q)
            else:
                f = lambda u, w: (q * u, q * w)                                       # noqa: E731
                s.box("STEEL SIDE", mat, (a, b), f(y - .030, y - .020), (z, z + h), 0, node="tip")
                s.box("STEEL SIDE RIM", mat, (a, b), f(y - .062, y - .006), (z + h - .07, z + h), .014, node="tip")
                s.box("STEEL SIDE FOOT", mat, (a, b), f(y - .040, y - .008), (z, z + .06), .008, node="tip")
                for d in np.linspace(a + .04, b - .04, max(3, round((b - a) / (.6 if s.near else 2)))):
                    s.box("STEEL SIDE POST", mat, (d - .035, d + .035), f(y - .021, y + .008), (z + .02, z + h - .04), .010, node="tip")
                    if s.near:
                        s.pin("SIDE HINGE", d, (min(f(y - .03, y + .012)), max(f(y - .03, y + .012))), z - .02, .018, node="tip")
            if equipment:
                equipment.leaf(s, since, q, y, z - .012)
            elif v.pose != "rest" and (q == side):
                s.turned(since, "x", (q * (y - .004), z - .012), -q * 94.0)
    top = FLOOR + .56 if equipment else z + h - .02
    since = gate(s, L, W - (.04 if equipment else .20), FLOOR, top)
    if equipment:
        equipment.tail(s, since, W, FLOOR, top)
    elif v.pose == "rear":
        s.turned(since, "y", (L - .07, z + h + .075), -TILT * .92)
    if v.cargo != "empty" and equipment:
        equipment.load(s, y, FLOOR)
    elif v.cargo != "empty":
        a = L * .45 if v.pose == "rear" else .12
        G.heap(s, a, L - .03, y - .075, FLOOR + h * (.03 if v.pose != "rest" else .72), FLOOR + h * (.55 if v.pose != "rest" else .75) + .20, v.cargo, "tip", peaks=2 if L > 5 and v.pose == "rest" else 1)
    if more:
        more(s)
    if equipment:
        shares = equipment.build(s, W, FLOOR)
        return s.finish([(0, L, .45, 0, SUB)], shares)
    foot, head = (L * .44, -.20), (L * .44 - .05, FLOOR - .06)
    s.box("RAM CRADLE", "chassis", (foot[0] - .22, foot[0] + .22), (-.355, .355), (-.24, -.10), .012)
    shares = {"tip": 1.0}
    if side:
        s.m.doors["tip"] = Door((s.x(ends[0]), side * BALL[0], BALL[1]), "x", -SIDE_TILT * side)
        a = np.radians(-SIDE_TILT * side)
        dy, dz = -side * BALL[0], head[1] - BALL[1]
        to = (dy * np.cos(a) - dz * np.sin(a) + side * BALL[0], dy * np.sin(a) + dz * np.cos(a) + BALL[1])
        ram(s, foot, (head[0], float(to[1])), .085, 4, .34, bend=float(to[0]))
    else:
        s.m.doors["tip"] = Door((s.x(ends[1]), 0.0, BALL[1]), "y", TILT)
        ram(s, foot, tipped(head, (ends[1], BALL[1]), TILT), .085, 4, .28) if v.pose == "rear" else ram(s, foot, head, .085, 1, .9)
        shares = {"tip": 1.0} if v.pose == "rear" else {}
    far = [plate("w", "body", [(-y, z + h), (-y, FLOOR), (y, FLOOR), (y, z + h)], FRONT, s.x(L), s.x(.02), node="tip")]
    return s.finish([(0, L, .45, 0, SUB)], shares, far)


def high(v, HALF=HALF, h=None, FLOOR=FLOOR, least=0.0):
    h, L, BALL = h or v.height or .80, v.length, ball(HALF)
    top = max(FLOOR + max(h + .37, 1.12), least)
    if v.pose == "rear":
        return tipped((0, top), (L - .35, BALL[1]), TILT)[1] + .1
    if v.pose != "rest":
        return BALL[1] + (HALF + BALL[0]) * .643 + (top - BALL[1]) * .766 + .05
    return max(top, FLOOR + h * .75 + .30)


MODULE = Body("tipper_three", "Three-way tipper", make, weight=3, length=(3.4, 6.4, .05, 5.0), asks=("bed",), usual=BARE, needs=OVER_THE_REAR, gives=("open", "tips"),
              fields=(Field("look", "Look", (Option("steel", "Steel", 3), Option("alu", "Aluminium sides", 2))), Number("height", "Side height", .60, 1.20, .10),
                      Field("pose", "Position", (Option("rest", "Down", 1), Option("rear", "Tipped to the rear", 0), Option("left", "Tipped to the left", 0), Option("right", "Tipped to the right", 0))),
                      cargo(("sand", "Sand"), ("gravel", "Gravel"), ("soil", "Soil"))),
              high=high, width=lambda v: 2.55 if v.pose in ("rest", "rear") else 4.1, mass=lambda v: 1.0 + .33 * v.bed, least=lambda v: 4.0, standing=lambda v: v.pose != "rest",
              reach=lambda v: .10 if v.pose != "rear" else 1.7)
