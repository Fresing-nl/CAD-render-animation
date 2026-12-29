"""Three-way tipper (task 0883h): to the rear and to both sides, on a ram under its floor; every wall can open."""
import numpy as np

from ..kit import FRONT, Door, plate
from ..truck_frame import Body, Field, Number, Option
from . import _loads as G
from ._open import BARE, FILL, HALF, MORE, OVER_THE_REAR, SUB, Bed, arms, cargo, full, headboard, holds, loose, ram, rear_lid, revolve, side_panel, subframe, tipped
from .tipper import GATE, tailgate

TILT, SIDE_TILT = 48.0, 40.0
BALL = (.80, SUB + .12)                    # the four ball sockets: y, z
FLOOR = SUB + .30
W = 2 * HALF


def tilts(v):
    """How far to the rear, to a side."""
    return v.tilt or TILT, min(v.tilt or SIDE_TILT, 45.0)


def make(v):
    TILT, SIDE_TILT = tilts(v)
    s, L, h = Bed(v), v.length, v.height or .80
    side = {"left": 1, "right": -1}.get(v.pose, 0)
    subframe(s, .05, L - .06)
    arms(s, L)
    ends = (.35, L - .35)
    for d in ends:                                                                 # a cross tube with a ball on each end
        s.pin("BALL TUBE", d, (-BALL[0], BALL[0]), BALL[1], .045)
        s.add(revolve("TIP BALL", "steel", [(0, -.06), (.04, -.048), (.06, -.015), (.06, .015), (.04, .048), (0, .06)], 18, "z").moved(t=(s.x(d), BALL[0], BALL[1])), both=True)
        s.side_plate("BALL BRACKET", "chassis", [(d - .10, .01), (d + .10, .01), (d + .06, BALL[1]), (d - .06, BALL[1])], (.44, .70))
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
                side_panel(s, a, b, y - .028, z, h, mat, "tip", side=q)
            else:
                f = lambda u, w: (q * u, q * w)                                       # noqa: E731
                s.box("STEEL SIDE", mat, (a, b), f(y - .030, y - .020), (z, z + h), 0, node="tip")
                s.box("STEEL SIDE RIM", mat, (a, b), f(y - .062, y - .006), (z + h - .07, z + h), .014, node="tip")
                s.box("STEEL SIDE FOOT", mat, (a, b), f(y - .040, y - .008), (z, z + .06), .008, node="tip")
                for d in np.linspace(a + .04, b - .04, max(3, round((b - a) / (.6 if s.near else 2)))):
                    s.box("STEEL SIDE POST", mat, (d - .035, d + .035), f(y - .021, y + .008), (z + .02, z + h - .04), .010, node="tip")
                    if s.near:
                        s.pin("SIDE HINGE", d, (min(f(y - .03, y + .012)), max(f(y - .03, y + .012))), z - .02, .018, node="tip")
            if v.pose != "rest" and (q == side):
                s.turned(since, "x", (q * (y - .004), z - .012), -q * 94.0) if v.hang == "below" else s.turned(since, "x", (q * (y - .02), z + h + .02), q * SIDE_TILT * .95)
        if v.hang == "above" and s.near:                                              # its pins stand above, on the posts
            for d in (a + .10, b - .10):
                s.box("SIDE ARM", mat, (d - .03, d + .03), (y - .050, y - .004), (z + h - .05, z + h + .05), .008, both=True, node="tip")
                s.pin("SIDE PIN", d, (y - .060, y + .008), z + h + .02, .018, node="tip", both=True)
    tailgate(s, v, L, W - .20, FLOOR, z + h - .02, None, TILT if v.pose == "rear" else 0.0)
    f = full(v)
    if v.cargo != "empty":
        a = L * .45 if v.pose == "rear" else .12
        G.heap(s, a, L - .03, y - .075, FLOOR + h * (.03 if v.pose != "rest" else .72 * f), FLOOR + (h * (.55 if v.pose != "rest" else .75) + .20) * f, v.cargo, "tip", peaks=2 if L > 5 and v.pose == "rest" else 1)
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


def high(v):
    TILT, SIDE_TILT = tilts(v)
    h, L = v.height or .80, v.length
    top = FLOOR + max(h + .37, 1.12)
    if v.pose == "rear":
        return max(top, tipped((0, top), (L - .35, BALL[1]), TILT)[1] + .1)
    if v.pose != "rest":
        a = np.radians(SIDE_TILT)
        return float(BALL[1] + (HALF + BALL[0]) * np.sin(a) + (top - BALL[1]) * np.cos(a) + .05)
    return max(top, FLOOR + h * .75 + .30)


def reach(v):
    more = {"bottom": (v.height or .80) + .1, "chute": .40, "doors": .15, "top": 0.0}[v.tailgate]
    return .10 + (.36 if v.tailgate == "chute" else 0) if v.pose != "rear" else 1.7 + more


def inside(v):
    """Its inside for loose material (0898): the tailgate and both sides open."""
    from ... import carried_marks as cm
    h, half = v.height or .80, HALF - .07
    z1 = FLOOR + h
    by = {"top": "bottom", "bottom": "top", "doors": "side", "chute": "bottom"}[v.tailgate]
    lids = [rear_lid(-v.length, half - .05 if v.tailgate != "chute" else .27, FLOOR, z1 if v.tailgate != "chute" else FLOOR + .46, "Tailgate", by)]
    for q, name in ((1, "Left side"), (-1, "Right side")):
        lids.append(cm.lid([(-.12, q * half, FLOOR), (-v.length + .06, q * half, FLOOR), (-v.length + .06, q * half, z1), (-.12, q * half, z1)], "top" if v.hang == "below" else "bottom", name, 90 if v.hang == "below" else 40))
    return holds(-v.length, -.10, half, FLOOR, z1, v, lids)


MODULE = Body("tipper_three", "Three-way tipper", make, weight=3, length=(3.4, 6.4, .05, 5.0), asks=("bed", "frame_z"), usual=BARE, needs=OVER_THE_REAR, gives=("open", "tips"),
              fields=(Field("look", "Look", (Option("steel", "Steel", 3), Option("alu", "Aluminium sides", 2))), Number("height", "Side height", .60, 1.20, .10),
                      Field("pose", "Position", (Option("rest", "Down", 1), Option("rear", "Tipped to the rear", 0), Option("left", "Tipped to the left", 0), Option("right", "Tipped to the right", 0))),
                      cargo(*loose("sand", "gravel", "soil")), FILL,
                      Field("hang", "Sides open", (Option("below", "Fold down", 4), Option("above", "Hang from above", 1))), GATE,
                      Number("tilt", "Tipped by", 5, 50, 5, "°", group=MORE)), holds=inside, says=lambda v: {"fill": 100, "tilt": 48 if v.pose != "left" and v.pose != "right" else 40},
              high=high, width=lambda v: 2.55 if v.pose == "rest" else (3.05 if v.tailgate == "doors" else 2.55) if v.pose == "rear" else max(4.2, 2.62 + 2 * (v.height or .8)), mass=lambda v: 1.0 + .33 * v.bed, least=lambda v: 4.0, standing=lambda v: v.pose != "rest",
              reach=reach)
