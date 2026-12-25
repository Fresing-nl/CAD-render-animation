"""A tipper to three sides, and the two houses of an inloader (task 0884f). x = 0 the bed's front edge, z = 0 its top (an inloader's: the floor of its well)."""
from __future__ import annotations

import math

import numpy as np

from ..kit import FRONT
from ..spec import Field, Option
from ..trailer_chassis._kit import Bench, Door, plate, rbox, revolve
from ..trailer_chassis.frames_bulk import IN, LEDGE, PLATFORM
from ..trailer_frame import Body
from . import _tools as G

REAR_TILT, SIDE_TILT = 48.0, 45.0
BALL = (.98, .14)                        # the ball sockets: y, z


def _turned(p, pivot, deg):
    """(y, z) turned about a hinge along the trailer."""
    a, y, z = math.radians(deg), p[0] - pivot[0], p[1] - pivot[1]
    return pivot[0] + y * math.cos(a) - z * math.sin(a), pivot[1] + y * math.sin(a) + z * math.cos(a)


def _ram(s, foot, head, stages, up):
    P, Q = np.array([foot[0], 0.0, foot[1]]), np.array(head, float)
    L = np.linalg.norm(Q - P)
    one = min(.34, L - .06)
    at = lambda f: tuple(P + (Q - P) * f)                                   # noqa: E731
    n = s.v.pick(28, 18, 8)
    s.tube("RAM", "chassis", [at(0), at(one / L)], .125, n)
    for k in range(stages if up else 1):
        s.tube("RAM STAGE", "chrome", [at((one + (L - one) * k / (stages if up else 1)) / L), at((one + (L - one) * (k + 1) / (stages if up else 1)) / L)], .110 - .014 * (k if up else 0), n)


def three_way(v):
    """A flat steel bridge on four balls; pull two pins and it tips to the rear, the left or the right."""
    s = Bench(v, zone=1)
    L, y, h, z = v.long, v.wide / 2, v.height, .36
    N = "tip_r"                                                             # everything on the bridge sits on the last of its three hinges
    s.box("BRIDGE BEAM", "body", (.10, L - .10), (.55, .67), (z - .13, z - .012), .008, both=True, node=N)
    for d in np.arange(.25, L - .1, .40 if s.near else 1.6):
        s.box("BRIDGE BEARER", "body", (d - .035, d + .035), (-y + .06, y - .06), (z - .10, z - .012), .004, node=N)
    s.box("BRIDGE FLOOR", "steel", (.05, L - .04), (-y + .05, y - .05), (z - .012, z), 0, 0, node=N)
    s.box("BRIDGE SILL", "body", (.02, L), (y - .06, y - .004), (z - .15, z + .006), .012, both=True, node=N)
    for d in (.02, L - .06):
        s.box("BRIDGE SILL", "body", (d, d + .06), (-y + .061, y - .061), (z - .15, z + .006), .010, node=N)
    ends = (.45, L - .55)
    for d in ends:
        s.add(revolve("TIP BALL", "steel", [(0, -.055), (.035, -.045), (.055, -.015), (.055, .015), (.035, .045), (0, .055)], 18, "z").moved(t=(s.x(d), BALL[0], BALL[1])), both=True)
        s.box("BALL SEAT", "chassis", (d - .05, d + .05), (BALL[0] - .05, BALL[0] + .05), (.07, BALL[1] - .03), .006, both=True)
        s.box("BALL SOCKET", "body", (d - .085, d + .085), (BALL[0] - .085, BALL[0] + .085), (BALL[1] + .005, z - .012), .012, both=True, node=N)
        s.tube("TIP PIN", "yellow_hose", [(d + .02, BALL[0] - .13, BALL[1] + .05), (d + .02, BALL[0] + .17, BALL[1] + .05)], .013, 8, both=True, node=N)
    # the front wall, corner posts, boards
    s.box("FRONT WALL", "body", (.03, .06), (-y + .05, y - .05), (z, z + h + .30), .004, node=N)
    for q in np.linspace(-y + .06, y - .06, 6 if s.near else 3):
        s.box("FRONT WALL POST", "body", (.0, .075), (q - .035, q + .035), (z - .05, z + h + .30), .008, node=N)
    s.box("BODY RIM", "body", (-.01, .09), (-y + .01, y - .01), (z + h + .26, z + h + .34), .015, node=N)
    n = 1 if L < 5.2 else 2
    at = np.linspace(.12, L - .08, n + 1)
    for d in at[1:]:
        s.box("CORNER POST", "body", (d - .05, d + .05), (y - .09, y - .006), (z, z + h + .06), .012, both=True, node=N)
    look, planks = ("body", 1) if v.look == "steel" else ("alu", max(3, round(h / .2)))
    for k in range(n):
        a, b = float(at[k]) + (.0 if k == 0 else .055), float(at[k + 1]) - .055
        for q, t in ((y, "l"), (-y, "r")):
            nd = f"board_{k + 1}{t}"
            G.board(s, nd, a, b, q, z + .012, h, look, planks, on=N)
            if look == "body" and s.near:
                for d in np.arange(a + .25, b - .1, .55):
                    s.box("BOARD RIB", "body", (d - .04, d + .04), (q - .004, q + .010) if q > 0 else (q - .010, q + .004), (z + .06, z + h - .05), .006, node=nd)
    G.end_board(s, "board_rear", L, 2 * y - .19, z + .012, h, look, planks, on=N, far=-REAR_TILT, top=True)
    if v.filled != "none":
        still = v.tip3 == "level"
        G.heap(s, .10 if still else L * .45, L - .06, y - .06, z + h * (.55 if still else .02), z + h * (.95 if still else .45), v.filled, N, peaks=2 if still else 1)
    s.m.doors["tip"] = Door((s.x(ends[1]), 0.0, BALL[1]), "y", REAR_TILT)
    s.m.doors["tip_l"] = Door((s.x(0), BALL[0], BALL[1]), "x", -SIDE_TILT, "tip")
    s.m.doors["tip_r"] = Door((s.x(0), -BALL[0], BALL[1]), "x", SIDE_TILT, "tip_l")
    s.zone = 0
    foot, zh, side = (L * .5, -.22), z - .10, {"left": 1, "right": -1}.get(v.tip3, 0)
    head = (foot[0], 0.0, zh)
    if v.tip3 == "rear":
        a, d0, z0 = math.radians(REAR_TILT), foot[0] - ends[1], zh - BALL[1]
        head = (ends[1] + d0 * math.cos(a) + z0 * math.sin(a), 0.0, BALL[1] - d0 * math.sin(a) + z0 * math.cos(a))
    elif side:
        yy, zz = _turned((0.0, zh), (side * BALL[0], BALL[1]), -side * SIDE_TILT)
        head = (foot[0], yy, zz)
    _ram(s, foot, head, 4, v.tip3 != "level")
    far = [rbox("w", "body", (L, 2 * y, h + .15), (s.x(L / 2), 0, z + h / 2 - .07), 0, 0, N)]
    return s.ready((), far)


def _three_high(v):
    h, z = v.height, .36
    if v.tip3 == "level":
        return z + h + .35
    if v.tip3 == "rear":
        a, d = math.radians(REAR_TILT), v.long - .55
        return BALL[1] + (d + .02) * math.sin(a) + (z + h + .36 - BALL[1]) * math.cos(a)
    return _turned((-v.wide / 2 - .02, z + h + .35), (BALL[0], BALL[1]), -SIDE_TILT)[1] + .02


# --------------------------------------------------------------------------------------------- the inloader's houses
def _tops(v):
    """Its beams and the deck over the neck, above the well's floor."""
    return round(LEDGE - v.floor, 4), round(PLATFORM - v.floor, 4)


def _gate(s, L, Z0):
    """The door that shuts the well behind the rack: two leaves with a strong frame."""
    for q, n in ((1, "gate_l"), (-1, "gate_r")):
        f = lambda a, b: tuple(sorted((q * a, q * b)))                      # noqa: E731
        s.box("WELL GATE", "body", (L - .075, L - .035), f(.004, IN - .012), (.02, Z0 - .02), .008, node=n)
        for z in (.10, Z0 * .55, Z0 - .10):
            s.box("GATE RIB", "body", (L - .036, L - .008), f(.03, IN - .03), (z - .045, z + .045), .008, node=n)
        s.tube("LOCK BAR", "galv", [(L + .012, q * .12, .03), (L + .012, q * .12, Z0 - .03)], .017, s.v.pick(12, 8, 4), node=n)
        s.box("LOCK HANDLE", "galv", (L + .018, L + .032), f(.11, .42), (Z0 * .36, Z0 * .36 + .035), .005, node=n)
        s.m.doors[n] = Door((s.x(L - .02), q * (IN + .004), 0.0), "z", -q * 170.0)


def _front_wall(s, top, w, ZP):
    s.box("HOUSE FRONT", "body", (.02, .06), (-w / 2 + .04, w / 2 - .04), (ZP, top), .006, zone=1)
    for y in np.linspace(-w / 2 + .06, w / 2 - .06, 7 if s.near else 3):
        s.box("HOUSE FRONT POST", "body", (.06, .11), (y - .03, y + .03), (ZP, top - .02), .004)


HOODS = 5


def closed_house(v):
    """A hood in five parts on rails: each slides over the one before it until the load lies free."""
    s = Bench(v, "body", zone=1)
    L, w, top = v.long - .036, 2.55, v.height
    Z0, ZP = _tops(v)
    _front_wall(s, top - .10, w - .10, ZP)
    at = np.linspace(.03, L - .05, HOODS + 1)
    corner = .16
    for k in range(HOODS):
        nd = "body" if k == 0 else f"hood_{k + 1}"
        a, b, y, t = at[k] - (.05 if k else 0), at[k + 1], w / 2 - .003 - .010 * (HOODS - 1 - k), top - .010 * (HOODS - 1 - k)
        arc = [(y - corner + corner * math.sin(q), t - corner + corner * math.cos(q)) for q in np.linspace(math.pi / 2, 0, v.pick(8, 5, 2))]
        low = Z0 - .02
        out = [(y, low), *arc, *[(-p, z) for p, z in arc[::-1]], (-y, low)]
        P = np.stack([np.column_stack([np.full(len(out), s.x(d)), np.array(out)]) for d in (a, b)])
        for shift, up in ((0, True), (.006, False)) if s.near else ((0, True),):       # seen from inside too
            Q = P.copy()
            Q[:, :, 1] -= np.sign(Q[:, :, 1]) * shift
            Q[:, :, 2] -= shift
            m = G.sheet("HOOD", "body", Q.reshape(-1, 3), 2, len(out), nd)
            C = m.V[m.T]
            nr = np.cross(C[:, 1] - C[:, 0], C[:, 2] - C[:, 0])
            turn = ((nr * (C.mean(1) - [0, 0, 1.6]) * [0, 1, 1]).sum() < 0) == up
            if turn:
                m = G.Part(m.name, m.mat, m.V, m.T[:, ::-1], G.vertex_normals(m.V, m.T[:, ::-1]), nd)
            m.zone = 1
            s.m.parts.append(m)
        n = max(2, round((b - a) / .62)) if s.near else 0
        for d in np.linspace(a + .03, b - .03, n + 1) if n else ():          # hoops inside
            s.tube("HOOD HOOP", "alu", [(d, y - .025, low), (d, y - .025, t - corner), (d, y - corner, t - .03), (d, -y + corner, t - .03), (d, -y + .025, t - corner), (d, -y + .025, low)], .017, 6, node=nd)
        s.box("HOOD FOOT", "alu", (a, b), (y - .035, y + .001), (low - .012, low + .05), .004, both=True, node=nd, zone=0)
        s.box("HOOD SEAM", "black", (b - .04, b), (y - .002, y + .003), (low + .05, t - corner), .001, 0, both=True, node=nd, zone=0) if s.near else None
        for d in (a + .3, b - .3) if v.close else ():
            s.box("HOOD ROLLER", "black", (d - .03, d + .03), (y - .05, y - .02), (low - .03, low + .012), .006, both=True, node=nd, zone=0)
        if k:
            s.m.doors[nd] = Door((s.x((a + b) / 2), 0.0, Z0), "slide", (round(float(at[k] - at[0]) * .985, 3), 0.0, 0.0))
    b, nd = L - .05, f"hood_{HOODS}"
    s.box("HOOD REAR", "body", (b - .03, b), (-w / 2 + .012, w / 2 - .012), (Z0 - .02, top - .14), .006, node=nd)
    s.box("HOOD REAR", "body", (b - .03, b), (-w / 2 + .15, w / 2 - .15), (top - .141, top - .012), .006, node=nd)
    s.zone = 0
    _gate(s, L, Z0)
    far = [rbox("w", "body", (L, w, top - Z0), (s.x(L / 2), 0, (top + Z0) / 2), 0, 0)]
    return s.ready((), far)


def open_house(v):
    """No roof: a wall at the front, on each side arms that press the load upright; concrete stands in the rain."""
    s = Bench(v, "body", zone=0)
    L, w = v.long - .036, 2.55
    Z0, ZP = _tops(v)
    _front_wall(s, ZP + 1.35, w - .20, ZP)
    a, b = v.seat[0] + v.ahead, v.seat[1] + v.ahead
    m = max(3, round((b - a) / 2.2))
    for d in np.linspace(a + .7, b - .7, m):
        s.box("PRESS FOOT", "body", (d - .14, d + .14), (IN + .03, IN + .32), (Z0, Z0 + .05), .008, both=True)
        s.side_plate("PRESS POST", "body", [(d - .10, Z0 + .05), (d + .10, Z0 + .05), (d + .06, Z0 + 1.00), (d - .06, Z0 + 1.00)], (IN + .22, IN + .28), bevel=.006)
        for q, n in ((1, "press_l"), (-1, "press_r")):                        # a boom that swings up, a round pad on a ram
            f = lambda c, e: tuple(sorted((q * c, q * e)))                    # noqa: E731
            s.box("PRESS ARM", "body", (d - .05, d + .05), f(.60, IN + .30), (Z0 + .90, Z0 + 1.02), .012, node=n)
            s.tube("PRESS RAM", "chrome", [(d, q * .62, Z0 + .96), (d, q * .50, Z0 + .96)], .035, v.pick(18, 10, 6), node=n)
            s.box("PRESS PAD", "rubber", (d - .15, d + .15), f(.46, .50), (Z0 + .84, Z0 + 1.08), .012, node=n)
    for q, n in ((1, "press_l"), (-1, "press_r")):
        s.m.doors[n] = Door((s.x((a + b) / 2), q * (IN + .25), Z0 + .96), "x", -q * 100.0)
    s.box("SIDE RAIL TOP", "yellow_hose", (.10, L - .05), (w / 2 - .09, w / 2 - .05), (Z0 + .012, Z0 + .05), .008, both=True)
    _gate(s, L, Z0)
    return s.ready([(0, .1, w / 2 - .1, ZP, ZP + 1.35)])


_THREE = {("tip3", "rear"): {"tip": 1.0, "board_rear": 1.0},
          ("tip3", "left"): {"tip_l": 1.0, "board_1l": .74, "board_2l": .74}, ("tip3", "right"): {"tip_r": 1.0, "board_1r": .74, "board_2r": .74},
          ("tip3", "boards"): {"board_1l": 1.0, "board_2l": 1.0, "board_1r": 1.0, "board_2r": 1.0}}
_BOARDS = {"board_1l": "Left board, front", "board_2l": "Left board, rear", "board_1r": "Right board, front", "board_2r": "Right board, rear", "board_rear": "Board at the rear"}
_GATE = Field("well_gate", "Gate behind the well", (Option("closed", "Closed", 1), Option("open", "Open", 0)))
_G = {("well_gate", "open"): {"gate_l": 1.0, "gate_r": 1.0}}
_HOOD = {("hood", "back"): {f"hood_{k + 1}": 1.0 for k in range(1, HOODS)}, **_G}
_PRESS = {("presses", "back"): {"press_l": 1.0, "press_r": 1.0}, **_G}
_WELL = (("well", "This body stands beside a well"),)
_GATES = {"gate_l": "Gate, left leaf", "gate_r": "Gate, right leaf"}
MODULES = (
    Body("tipper_three", "Tipper to three sides", G.opens(_THREE)(three_way), weight=2, asks=("long", "wide", "height"), fields=(Field("look", "Boards", (Option("steel", "Steel", 2), Option("alu", "Aluminium", 1))), Field("filled", "Loaded with", tuple(Option(*o) for o in G.FILLED))),
         height=(.40, 1.20, .05, .60), dense=4.0, mass=2.0, high=_three_high, width=2.55, back=lambda v: {"rear": 1.0, "level": .02}.get(v.tip3, .02), aside=lambda v: .36 + .55 * v.height if v.tip3 in ("left", "right") else .25 if v.tip3 == "boards" else 0.0,
         out=lambda v: .01, states=(Field("tip3", "The body", (Option("level", "Down", 1), Option("rear", "Tipped to the rear", 0), Option("left", "Tipped to the left", 0), Option("right", "Tipped to the right", 0), Option("boards", "Down, boards open", 0))),),
         away=_THREE, special=lambda v: v.tip3 != "level", needs=(("tips_three", "It needs the short frame made for it"),), usual={"left": ("side_guard",), "right": ("side_guard",)},
         moving={"tip": "The body, to the rear", "tip_l": "The body, to the left", "tip_r": "The body, to the right", **_BOARDS}, close=True),
    Body("inloader_closed", "Hood that slides open, for glass", G.opens(_HOOD)(closed_house), weight=1.5, asks=("long", "height", "floor"), height=(3.0, 3.70, .01, 3.615), high=lambda v: v.height, room=lambda v: v.height - .12, width=2.55, dense=2.2, mass=1.6, closed=True,
         states=(Field("hood", "The hood", (Option("shut", "Closed", 1), Option("back", "Slid to the front", 0))), _GATE), away=_HOOD, special=lambda v: v.hood == "back" or v.well_gate == "open", back=lambda v: .72 if v.well_gate == "open" else 0.0, aside=lambda v: .12 if v.well_gate == "open" else 0.0,
         gives=("upright",), needs=_WELL, moving={**{f"hood_{k + 1}": f"Hood, part {k + 1}" for k in range(1, HOODS)}, **_GATES}, usual={"left": (), "right": ()}, close=True),
    Body("inloader_open", "Open, with arms that press on concrete walls", G.opens(_PRESS)(open_house), weight=1, asks=("long", "ahead", "seat", "floor"), closed=False, high=lambda v: _tops(v)[1] + 1.36, dense=2.2, mass=1.4,
         states=(Field("presses", "The arms", (Option("on", "On the load", 1), Option("back", "Swung away", 0))), _GATE), away=_PRESS, special=lambda v: v.presses == "back" or v.well_gate == "open", back=lambda v: .72 if v.well_gate == "open" else 0.0, aside=lambda v: .12 if v.well_gate == "open" else 0.0,
         gives=("upright",), needs=_WELL, moving={"press_l": "Arms on the left", "press_r": "Arms on the right", **_GATES}, usual={"left": (), "right": ()}, close=True),
)
